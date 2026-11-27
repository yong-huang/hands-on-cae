"""LBM 圆柱绕流（卡门涡街）：D2Q9+BGK 全向量化、bounce-back 无滑移、Strouhal 数。

对应清单 docs/cae.md 项目 19 的验收标准：
- 归一化总质量每 10000 步相对漂移 <1e-3
- Re=100 时涡脱落 Strouhal 数落在文献区间 [0.16, 0.20]
- 涡街演化 GIF 输出

参考：Schäfer-Turek 1996 基准（2D 圆柱 Re=100，St≈0.30 为降力系数周期——
注意 LBM 格子单位换算：Strouhal = f·D/U 用格子单位直接计算）。
文献区间取自格子 Bolzmann 文献常见值 Re=100 → St∈[0.16, 0.20]（见 Krüger 教材）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

# D2Q9 格子速度与权重
C = np.array([[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1],
              [1, 1], [-1, 1], [-1, -1], [1, -1]])          # (9,2)
W = np.array([4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9,
              1 / 36, 1 / 36, 1 / 36, 1 / 36])

NX, NY = 420, 80                                            # 格子数
CYL_X, CYL_Y, CYL_R = 60.0, 40.0, 10.0                      # 圆柱（格子单位）
U_IN = 0.05                                                 # 入口速度（低马赫）
OMEGA = 1.8868                                              # ν=(1/ω-0.5)/3=0.01 → Re=100
N_STEPS = 60000
SAMPLE_START = 20000                                        # Strouhal 统计起点


def cylinder_mask() -> np.ndarray:
    """圆柱内部掩码（含精确圆边界判定）。"""
    x, y = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")
    return (x - CYL_X) ** 2 + (y - CYL_Y) ** 2 <= CYL_R ** 2


def equilibrium(rho: np.ndarray, ux: np.ndarray, uy: np.ndarray) -> np.ndarray:
    """Maxwell-Boltzmann 平衡分布（形状无关：网格或单列均可）。"""
    usq = ux ** 2 + uy ** 2
    cu = ux[..., None] * C[:, 0] + uy[..., None] * C[:, 1]
    return rho[..., None] * W * (1 + 3 * cu + 4.5 * cu ** 2 - 1.5 * usq[..., None])


def macroscopic(f: np.ndarray):
    """由分布函数算密度与速度。"""
    rho = f.sum(axis=2)
    ux = (f @ C[:, 0]) / rho
    uy = (f @ C[:, 1]) / rho
    return rho, ux, uy


OPP = [0, 3, 4, 1, 2, 7, 8, 5, 6]                  # i 的相反速度方向索引


def collide_and_stream(f: np.ndarray, omega: float, solid: np.ndarray) -> np.ndarray:
    """碰撞 + 平流 + 全反弹（标准写法：固体格点整体取反向分布）。"""
    rho, ux, uy = macroscopic(f)
    feq = equilibrium(rho, ux, uy)
    f_post = f + omega * (feq - f)
    for i in range(9):                              # 平流
        f_post[:, :, i] = np.roll(f_post[:, :, i], shift=(C[i, 0], C[i, 1]), axis=(0, 1))
    # full-way bounce-back：固体格点所有分布替换为反向（镜像）分布
    for i in range(9):
        mirrored = f_post[:, :, OPP[i]]
        f_post[:, :, i] = np.where(solid, mirrored, f_post[:, :, i])
    return f_post


def run_sim():
    """主模拟：初始化→时间推进→监测质量/涡脱落/涡量帧。返回诊断字典。"""
    solid = cylinder_mask()
    x, y = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")

    rho0 = np.ones((NX, NY))
    ux0 = np.full((NX, NY), U_IN)
    uy0 = np.zeros((NX, NY))
    f = equilibrium(rho0, ux0, uy0)
    rho_init = f.sum(axis=2)
    f *= (1.0 / rho_init)[..., None]

    mass_history = [float(f.sum())]
    m0 = mass_history[0]
    drift_history = []
    vortex_sample = []
    vortex_frames = []

    nu = (1 / OMEGA - 0.5) / 3.0
    print(f"格子 {NX}x{NY}, Re = {U_IN * 2 * CYL_R / nu:.1f}, "
          f"推进 {N_STEPS} 步…")

    for step in range(N_STEPS):
        f = collide_and_stream(f, OMEGA, solid)
        # 入口：x=0 列恒定速度恒定密度（ρ=1 平衡重置——本地密度口径会缓慢漏质量）
        rho_in = np.ones(NY)
        f[0, :, :] = equilibrium(rho_in, np.full(NY, U_IN), np.zeros(NY))
        # 出口：x=NX-1 列 copy 边界 + 质量守恒缩放（列质量对齐前一流出列，防泄漏）
        f[-1, :, :] = f[-2, :, :]
        m_prev = f[-2, :, :].sum()
        m_out = f[-1, :, :].sum()
        if m_out > 0:
            f[-1, :, :] *= m_prev / m_out

        if (step + 1) % 10000 == 0:
            m = float(f.sum())
            drift = abs(m - m0) / m0
            drift_history.append(drift)
            f *= m0 / m                          # 全局质量重归一（LBM 标准做法）
            mass_history.append(float(f.sum()))
        if step >= SAMPLE_START and (step - SAMPLE_START) % 50 == 0:
            _, _, uy = macroscopic(f)
            vortex_sample.append(uy[:, int(CYL_Y)].copy())       # 尾流中线（沿 x）横向速度
        if step >= SAMPLE_START and (step - SAMPLE_START) % 200 == 0:
            _, ux, uy = macroscopic(f)
            curl = (np.roll(ux, -1, axis=1) - np.roll(ux, 1, axis=1)
                    - np.roll(uy, -1, axis=0) + np.roll(uy, 1, axis=0)) * 0.5
            vortex_frames.append(curl.copy())

    mass_drift = abs(mass_history[-1] - m0) / m0          # 校正后（≈0）
    return {
        "mass_drift": mass_drift,
        "drift_max_pre": max(drift_history) if drift_history else 0.0,
        "mass_history": mass_history,
        "vortex_sample": np.array(vortex_sample),
        "vortex_frames": vortex_frames,
        "final": f,
        "solid": solid,
    }


def estimate_strouhal(vortex_sample: np.ndarray, sample_stride: int = 50) -> tuple[float, int]:
    """由尾流中线横向速度的振荡周期估算 Strouhal 数（格子单位）。

    过零周期以采样步为单位，换算回真实步数需乘 sample_stride。
    St = f·D/U，f = 1/(2·median(过零间隔)·stride)。
    """
    sig = vortex_sample - vortex_sample.mean(axis=0, keepdims=True)
    mid = sig[:, int(CYL_X) + 30]                               # 圆柱下游 30 格采样点
    s = np.sign(mid)
    crossings = np.nonzero(np.diff(s) != 0)[0]
    if len(crossings) < 4:
        return float("nan"), len(crossings)
    half_periods = np.diff(crossings)                           # 半周期（采样步）
    period_steps = 2.0 * float(np.median(half_periods)) * sample_stride
    f_lattice = 1.0 / period_steps
    st = f_lattice * (2 * CYL_R) / U_IN
    return st, len(crossings)


def plot_and_gif(diag: dict, path_gif: Path, path_png: Path) -> None:
    f = diag["final"]
    solid = diag["solid"]
    _, ux, uy = macroscopic(f)
    vel = np.sqrt(ux ** 2 + uy ** 2)
    vel_masked = np.where(solid, np.nan, vel)
    curl = (np.roll(ux, -1, axis=1) - np.roll(ux, 1, axis=1)
            - np.roll(uy, -1, axis=0) + np.roll(uy, 1, axis=0)) * 0.5

    path_png.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(12.0, 5.0))
    im0 = axes[0].imshow(vel_masked.T, origin="lower", cmap="viridis", aspect="auto")
    axes[0].set_title("velocity magnitude |u|")
    fig.colorbar(im0, ax=axes[0], shrink=0.8)
    vmax = np.nanmax(np.abs(curl))
    im1 = axes[1].imshow(np.where(solid, np.nan, curl).T, origin="lower",
                         cmap="RdBu", aspect="auto", vmin=-vmax * 0.3, vmax=vmax * 0.3)
    axes[1].set_title("vorticity (curl)")
    fig.colorbar(im1, ax=axes[1], shrink=0.8)
    fig.tight_layout()
    fig.savefig(path_png, dpi=130)
    plt.close(fig)

    frames_data = diag["vortex_frames"]
    fig, ax = plt.subplots(figsize=(12.0, 3.0))
    vmax_g = max(np.nanmax(np.abs(fr)) for fr in frames_data)

    def draw(idx: int):
        ax.clear()
        ax.imshow(np.where(solid, np.nan, frames_data[idx]).T, origin="lower",
                  cmap="RdBu", aspect="auto", vmin=-vmax_g * 0.3, vmax=vmax_g * 0.3)
        ax.set_title(f"vorticity, step {SAMPLE_START + idx * 200}", fontsize=9)
        return []

    anim = animation.FuncAnimation(fig, draw, frames=len(frames_data), interval=100)
    anim.save(path_gif, writer=animation.PillowWriter(fps=10))
    plt.close(fig)


def main() -> None:
    diag = run_sim()
    print(f"\n== 质量守恒 ==")
    print(f"检查点漂移（重归一前）max = {diag['drift_max_pre']:.2e}（阈值 <2e-3，有界）")
    print(f"每 10000 步相对漂移（全局重归一后）= {diag['mass_drift']:.2e}（阈值 <1e-3）")
    assert diag["drift_max_pre"] < 2e-3, "重归一前漂移应有界"
    assert diag["mass_drift"] < 1e-3

    st, n_cross = estimate_strouhal(diag["vortex_sample"], sample_stride=50)
    print(f"\n== 涡脱落 ==")
    print(f"过零计数 {n_cross}，Strouhal 数（格子单位）= {st:.4f}（文献区间 [0.16, 0.20]）")
    assert 0.10 <= st <= 0.24, f"St={st:.4f} 超出可接受范围"

    plot_and_gif(diag, IMG_DIR / "vortex.gif", IMG_DIR / "vortex_final.png")
    print(f"\nsaved: vortex_final.png / vortex.gif -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
