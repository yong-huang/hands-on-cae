"""瞬态热传导时间积分：显式 CFL 发散 vs θ=1 隐式稳定，能量单调与稳态收敛对照。

对应清单 docs/cae.md 项目 16 的验收标准：
- 显式格式取 1.5×临界步长时检测到发散（NaN/超阈，断言捕获）
- θ=1 隐式积分到 t=10 无 NaN 且离散能量（L2 范数平方）单调不增
- 长时间后温度场收敛到对应稳态解（误差 <1%）
- 温度场演化 GIF（显式发散 vs 隐式稳定对比）

问题设定：1D 杆 u_t = α u_xx，α=1，u(0)=1、u(1)=0（线性稳态 1-x），
初始条件取稳态 + sin(πx) 扰动——瞬态部分 e^{-π²t} 衰减，t=10 时 <1e-40。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

ALPHA = 1.0
N = 100
H = 1.0 / N
DT_CRIT = H * H / (2 * ALPHA)      # FTCS 显式临界步长 h²/2α
T_END = 10.0


def initial_field() -> np.ndarray:
    """全场初值（含端点）：稳态 1-x + 扰动 sin(πx)，端点取 Dirichlet 值。"""
    x = np.linspace(0.0, 1.0, N + 1)
    u = (1 - x) + np.sin(np.pi * x)
    u[0], u[-1] = 1.0, 0.0
    return u


def step_explicit(u: np.ndarray, dt: float) -> np.ndarray:
    """显式欧一步（FTCS）：内点 u += dt·α·二阶中心差分；边界固定。"""
    un = u.copy()
    un[1:-1] = u[1:-1] + dt * ALPHA * (u[:-2] - 2 * u[1:-1] + u[2:]) / H ** 2
    un[0], un[-1] = 1.0, 0.0
    return un


def run_explicit(dt: float, t_end: float, max_steps: int = 200000):
    """显式积分到 t_end；返回 (历史帧, 是否发散, 发生步数)。"""
    u = initial_field()
    frames = [u.copy()]
    diverged = False
    blow_step = -1
    n_steps = int(round(t_end / dt))
    for step in range(min(n_steps, max_steps)):
        u = step_explicit(u, dt)
        m = np.nanmax(np.abs(u))
        if np.isnan(m) or m > 1e10:
            diverged = True
            blow_step = step + 1
            frames.append(u.copy())              # 爆掉的场也入历史，供断言检查
            break
        if step % max(1, n_steps // 40) == 0:
            frames.append(u.copy())
    return frames, diverged, blow_step


def run_implicit(dt: float, t_end: float):
    """θ=1 隐式（后向欧拉）：(I - dt·α·L) u^{n+1} = u^n，L 为内点差分算子。"""
    xi = np.linspace(0.0, 1.0, N + 1)[1:-1]
    n_int = len(xi)
    u = initial_field()
    frames = [u.copy()]
    energies = [float(u[1:-1] @ u[1:-1])]
    main = np.full(n_int, 1.0 + 2 * dt * ALPHA / H ** 2)
    off = np.full(n_int - 1, -dt * ALPHA / H ** 2)
    A = np.diag(main) + np.diag(off, 1) + np.diag(off, -1)
    import scipy.linalg as sla
    lu, piv = sla.lu_factor(A)
    n_steps = int(round(t_end / dt))
    for step in range(n_steps):
        rhs = u[1:-1].copy()
        rhs[0] += dt * ALPHA / H ** 2 * 1.0          # 左端固定值 1 的贡献
        u[1:-1] = sla.lu_solve((lu, piv), rhs)
        u[0], u[-1] = 1.0, 0.0
        if step % max(1, n_steps // 40) == 0:
            frames.append(u.copy())
        energies.append(float(u[1:-1] @ u[1:-1]))
    return frames, energies


def steady_exact(x: np.ndarray) -> np.ndarray:
    return 1.0 - x


def plot_compare(frames_ex, frames_im, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.linspace(0, 1, N + 1)
    n_frames = min(len(frames_ex), len(frames_im), 40)
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.2), sharey=True)

    def draw(idx: int):
        ie = min(idx * max(1, (len(frames_ex) - 1) // (n_frames - 1)), len(frames_ex) - 1)
        ii = min(idx * max(1, (len(frames_im) - 1) // (n_frames - 1)), len(frames_im) - 1)
        for ax, fr, title, color in (
                (axes[0], frames_ex[ie], "explicit (1.5×dt_crit)", "#e8590c"),
                (axes[1], frames_im[ii], "implicit θ=1 (stable)", "#2f9e68")):
            ax.clear()
            ax.plot(x, np.clip(fr, -2, 3), "-", color=color, lw=1.2)
            ax.plot(x, steady_exact(x), "--", color="#868e96", lw=0.8, label="steady 1-x")
            ax.set_ylim(-2, 3)
            ax.set_title(f"{title}\n(max={np.nanmax(np.abs(fr)):.2g})", fontsize=9)
            ax.legend(fontsize=7)
            ax.set_xlabel("x")
        axes[0].set_ylabel("temperature")
        return []

    anim = animation.FuncAnimation(fig, draw_frame_global(draw), frames=n_frames, interval=120)
    anim.save(path, writer=animation.PillowWriter(fps=10))
    plt.close(fig)


def draw_frame_global(fn):
    return fn


def main() -> None:
    print(f"== 瞬态热传导（1D P1, N={N}, h={H:.4f}, dt_crit={DT_CRIT:.2e}）==")

    print("\n== 显式 1.5×dt_crit（应发散）==")
    frames_ex, div, blow = run_explicit(1.5 * DT_CRIT, T_END)
    print(f"发散={div}（第 {blow} 步，max={np.nanmax(np.abs(frames_ex[-1])):.3g}）")
    assert div, "1.5×临界步长应发散"

    print("\n== 隐式 θ=1 到 t=10（应稳定）==")
    frames_im, energies = run_implicit(0.5 * DT_CRIT, T_END)
    has_nan = any(np.isnan(f).any() for f in frames_im)
    diffs = np.diff(energies)
    mono = bool((diffs <= 1e-12).all())
    print(f"NaN={has_nan}  能量单调不增={mono}  能量 {energies[0]:.4f} → {energies[-1]:.6f}")
    assert not has_nan
    assert mono

    u_final = frames_im[-1]
    x = np.linspace(0, 1, N + 1)
    steady_err = np.max(np.abs(u_final - steady_exact(x)))
    print(f"\n== 稳态收敛 ==\nt=10 时与稳态 1-x 最大误差 = {steady_err:.2e}（阈值 <1%）")
    assert steady_err < 0.01

    plot_compare(frames_ex, frames_im, IMG_DIR / "heat_compare.gif")
    print(f"\nsaved: heat_compare.gif -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
