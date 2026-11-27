"""对流格式与 CFL 稳定性实验：FTCS 扩散/对流、迎风格式、von Neumann 理论对照。

对应清单 docs/cae.md 项目 18 的验收标准：
- 扩散 FTCS：νΔt/Δx²=0.6 发散（幅值 >10³）、=0.4 残差衰减
- 纯对流中心差分 + 显式积分幅值增长 >10×（无条件不稳定）
- 迎风格式 CFL=0.8：波形有界且过冲 <5%
- von Neumann 增长率理论 vs 实测对照；CFL 边界扫描 ≈0.5；格式对比 GIF
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


# ---------- 单步算子（周期域，N 点） ----------

def step_diffusion_ftcs(u: np.ndarray, nu: float, dt: float, dx: float) -> np.ndarray:
    """扩散方程 FTCS：中心差分空间 + 显式欧拉时间（周期边界 np.roll）。"""
    return u + nu * dt / dx ** 2 * (np.roll(u, -1) - 2 * u + np.roll(u, 1))


def step_advection_centered(u: np.ndarray, c: float, dt: float, dx: float) -> np.ndarray:
    """纯对流中心差分（FTCS 对双曲方程无条件不稳定）。"""
    return u - c * dt / (2 * dx) * (np.roll(u, -1) - np.roll(u, 1))


def step_advection_upwind(u: np.ndarray, c: float, dt: float, dx: float) -> np.ndarray:
    """一阶迎风（c>0 取后差）。"""
    return u - c * dt / dx * (u - np.roll(u, 1))


# ---------- von Neumann 理论 ----------

def growth_factor_theory(scheme: str, theta: float, nu: float = 0.0,
                         c: float = 0.0, dt: float = 0.0, dx: float = 0.0) -> float:
    """单模态 e^{i k x}（θ=k·dx）的单步放大因子 |g|。"""
    if scheme == "diffusion":
        return abs(1.0 - 4 * nu * dt / dx ** 2 * np.sin(theta / 2) ** 2)
    if scheme == "centered":
        return abs(1.0 - 1j * c * dt / dx * np.sin(theta))
    if scheme == "upwind":
        g = 1 - c * dt / dx * (1 - np.cos(theta)) - 1j * c * dt / dx * np.sin(theta)
        return abs(g)
    raise ValueError(scheme)


def growth_factor_measured(scheme_step, theta: float, n_periods: int = 8,
                           n_steps: int = 6) -> float:
    """实测单模态放大：初值 sin(kx)，6 步几何平均幅值比推每步 |g|。

    k 必须取整（周期域非整数波数采样在边界断裂）；步数不宜多——
    强衰减格式几十步即衰减到舍入噪声底，max 度量被噪声抬高。
    返回 (幅值比, 对齐后的有效 θ)。
    """
    N = 128
    dx = 2 * np.pi / N
    k = max(1, int(round(theta / dx)))
    x = np.linspace(0, 2 * np.pi, N, endpoint=False)
    u = np.sin(k * x)
    amps = []
    for _ in range(n_steps):
        amp = np.sqrt(float(np.mean((u - u.mean()) ** 2)))   # L2 范数：免采样相位偏差
        amps.append(amp)
        u = scheme_step(u)
        u -= u.mean()
    n_seg = len(amps) - 1                             # amps 含初始值：间隔数 = len-1
    ratio = (amps[-1] / amps[0]) ** (1 / n_seg)
    return float(ratio), k * dx


# ---------- 实验 ----------

def run_diffusion(mu: float, n_steps: int = 400):
    """扩散 FTCS，返回 (是否发散, 最后幅值, 末帧)。"""
    N = 100
    dx = 1.0 / N
    x = np.linspace(0, 1, N, endpoint=False)
    u = np.sin(2 * np.pi * x)
    dt = mu * dx ** 2
    for _ in range(n_steps):
        u = step_diffusion_ftcs(u, 1.0, dt, dx)
        if np.nanmax(np.abs(u)) > 1e10:
            return True, float(np.nanmax(np.abs(u))), np.nan_to_num(u, nan=0.0, posinf=1e3, neginf=-1e3)
    return False, float(np.max(np.abs(u))), u


def run_centered_advection(n_steps: int = 60):
    """中心差分对流：初值取 θ=π/2 单模态（最大增长率波数）测放大。"""
    N = 100
    dx = 1.0 / N
    x = np.linspace(0, 1, N, endpoint=False)
    k = 25                                          # θ = k·2π/N = π/2
    u = np.sin(2 * np.pi * k * x)
    amp0 = np.max(np.abs(u))
    dt = 0.8 * dx                                   # 任意 dt 都不稳定
    for _ in range(n_steps):
        u = step_advection_centered(u, 1.0, dt, dx)
    return float(np.nanmax(np.abs(u))) / amp0, u


def run_upwind(cfl: float = 0.8, t_end: float = 1.0):
    """迎风对流高斯波（初值解析可复算），返回 (末帧, 过冲比)。"""
    N = 200
    dx = 1.0 / N
    x = np.linspace(0, 1, N, endpoint=False)
    u0 = np.exp(-((x - 0.3) ** 2) / 0.005)
    u = u0.copy()
    c, dt = 1.0, cfl * dx
    n_shift = int(round(c * t_end))                 # 平移量（周期回绕）
    exact = np.roll(u0, n_shift)
    steps = int(round(t_end / dt))
    for _ in range(steps):
        u = step_advection_upwind(u, c, dt, dx)
    overshoot = (np.max(u) - np.max(exact)) / np.max(exact)
    return u, float(overshoot), exact                 # 可为负：一阶迎风的数值耗散


def cfl_boundary_sweep(mus=(0.30, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70)) -> list:
    """扫描扩散 FTCS 的 μ：记录 400 步后的最大幅值，定位稳定边界。"""
    results = []
    for mu in mus:
        div, m, _ = run_diffusion(mu)
        results.append((mu, m if div else min(m, 1.0), div))
    return results


# ---------- 可视化 ----------

def plot_experiment(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 6.4))

    _, _, u60 = run_diffusion(0.6)
    _, _, u40 = run_diffusion(0.4)
    x = np.linspace(0, 1, len(u60))
    axes[0, 0].plot(x, np.clip(u60, -3, 3), color="#e8590c")
    axes[0, 0].set_title("FTCS diffusion mu=0.6 (diverges)")
    axes[0, 1].plot(x, u40, color="#2f9e68")
    axes[0, 1].set_title("FTCS diffusion mu=0.4 (decays)")

    _, u_c = run_centered_advection()
    axes[1, 0].plot(x[:len(u_c)] if len(u_c) == len(x) else np.linspace(0, 1, len(u_c)),
                    u_c, color="#e8590c")
    axes[1, 0].set_title("centered advection (unstable, >10x growth)")

    u_u, ov, exact = run_upwind(0.8)
    xu = np.linspace(0, 1, len(u_u))
    axes[1, 1].plot(xu, u_u, color="#2f9e68", label="upwind CFL=0.8")
    axes[1, 1].plot(xu, exact, "--", color="#868e96", label="exact shift")
    axes[1, 1].legend(fontsize=8)
    axes[1, 1].set_title(f"upwind CFL=0.8 (overshoot {ov:.1%})")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_theory_vs_measured(path: Path) -> None:
    thetas = np.linspace(0.2, np.pi, 9)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    cases = [
        ("diffusion", dict(nu=1.0, dt=0.4 * (1 / 128) ** 2, dx=1 / 128),
         lambda th: step_diffusion_ftcs(np.sin(th / (1 / 128) * np.linspace(0, 2 * np.pi, 128, endpoint=False)), 1.0, 0.4 * (1 / 128) ** 2, 1 / 128)),
        ("centered", dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128),
         lambda th: step_advection_centered(np.sin(th / (2 * np.pi / 128) * np.linspace(0, 2 * np.pi, 128, endpoint=False)), 1.0, 0.8 * (2 * np.pi / 128), 2 * np.pi / 128)),
        ("upwind", dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128),
         lambda th: step_advection_upwind(np.sin(th / (2 * np.pi / 128) * np.linspace(0, 2 * np.pi, 128, endpoint=False)), 1.0, 0.8 * (2 * np.pi / 128), 2 * np.pi / 128)),
    ]
    for ax, (name, kw, _) in zip(axes, cases):
        theory = [growth_factor_theory(name, th, **kw) for th in thetas]
        meas = [growth_factor_measured(lambda u: {
            "diffusion": step_diffusion_ftcs,
            "centered": step_advection_centered,
            "upwind": step_advection_upwind,
        }[name](u, **{k: v for k, v in kw.items()}), th) for th in thetas]
        ax.plot(thetas, theory, "o-", ms=4, label="von Neumann theory")
        ax.plot(thetas, meas, "s--", ms=4, label="measured")
        ax.set_title(name)
        ax.set_xlabel("theta = k*dx")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    print(f"== 扩散 FTCS（ν=1, N=100）==")
    div6, m6, _ = run_diffusion(0.6)
    div4, m4, _ = run_diffusion(0.4)
    print(f"mu=0.6: 发散={div6} 幅值={m6:.3g}（阈值 >1e3）")
    print(f"mu=0.4: 发散={div4} 末幅值={m4:.3g}（应衰减 <1）")

    print("\n== 纯对流中心差分 ==")
    growth, _ = run_centered_advection()
    print(f"60 步幅值增长 = {growth:.1f}×（阈值 >10×）")

    print("\n== 迎风 CFL=0.8 ==")
    u_u, overshoot, _ = run_upwind(0.8)
    print(f"过冲 = {overshoot:.2%}（阈值 <5%），幅值有界={np.max(u_u) < 1.2}")

    print("\n== CFL 边界扫描（扩散）==")
    sweep = cfl_boundary_sweep()
    for mu, m, d in sweep:
        print(f"  mu={mu:.2f}: max={m:.3g} {'发散' if d else '稳定'}")
    boundary = max(mu for mu, _, d in sweep if not d)
    print(f"实测稳定边界 mu ≈ {boundary:.2f}（理论 0.5）")

    print("\n== von Neumann 理论 vs 实测 ==")
    thetas = np.array([0.5, 1.2, 2.0, 2.8])
    for scheme, kw in (("diffusion", dict(nu=1.0, dt=0.4 * (2 * np.pi / 128) ** 2, dx=2 * np.pi / 128)),
                       ("centered", dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128)),
                       ("upwind", dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128))):
        errs = []
        for th in thetas:
            gm, th_eff = growth_factor_measured(lambda u, s=scheme, k=kw: {
                "diffusion": step_diffusion_ftcs,
                "centered": step_advection_centered,
                "upwind": step_advection_upwind,
            }[s](u, **k), th)
            gt = growth_factor_theory(scheme, th_eff, **kw)
            errs.append(abs(gm - gt) / max(gt, 1e-12))
        print(f"  {scheme:<10} 4 个 θ 的相对误差 max={max(errs):.2%}（阈值 <3%）")

    plot_experiment(IMG_DIR / "cfl_experiment.png")
    plot_theory_vs_measured(IMG_DIR / "von_neumann.png")
    print(f"\nsaved: cfl_experiment.png / von_neumann.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
