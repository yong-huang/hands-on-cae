"""项目 18 验收断言：扩散 CFL 两面、中心差分不稳定、迎风过冲、理论对照、产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from convection_cfl import (  # noqa: E402
    IMG_DIR,
    growth_factor_measured,
    growth_factor_theory,
    run_centered_advection,
    run_diffusion,
    run_upwind,
)


def test_diffusion_cfl_two_sides():
    """验收 1：μ=0.6 发散（幅值 >1e3）、μ=0.4 衰减（幅值 <1）。"""
    div6, m6, _ = run_diffusion(0.6)
    div4, m4, _ = run_diffusion(0.4)
    assert div6 and m6 > 1e3, f"μ=0.6 未发散（max={m6:.3g}）"
    assert not div4 and m4 < 1.0, f"μ=0.4 应衰减（max={m4:.3g}）"


def test_centered_advection_unstable():
    """验收 2：纯对流中心差分 + 显式积分幅值增长 >10×。"""
    growth, _ = run_centered_advection()
    assert growth > 10.0, f"增长 {growth:.1f}× 未超 10×"


def test_upwind_cfl_08():
    """验收 3：迎风 CFL=0.8 有界且不产生超解过冲（允许数值耗散）。"""
    u_u, overshoot, exact = run_upwind(0.8)
    assert np.max(u_u) < 1.2, "波形应有界"
    assert np.max(u_u) <= 1.05 * np.max(exact), \
        f"峰值超解 {overshoot:.2%}，迎风 CFL≤1 不应过冲"
    assert 0.8 < np.max(u_u) / np.max(exact), "数值耗散不应把峰吃掉 20% 以上"


def test_von_neumann_theory_match():
    """验收 4：三种格式的实测放大因子与 von Neumann 理论差 <3%。"""
    thetas = np.array([0.5, 1.2, 2.0, 2.8])
    cases = {
        "diffusion": dict(nu=1.0, dt=0.4 * (2 * np.pi / 128) ** 2, dx=2 * np.pi / 128),
        "centered": dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128),
        "upwind": dict(c=1.0, dt=0.8 * (2 * np.pi / 128), dx=2 * np.pi / 128),
    }
    steps = {
        "diffusion": lambda u, **k: __import__("convection_cfl").step_diffusion_ftcs(u, **k),
        "centered": lambda u, **k: __import__("convection_cfl").step_advection_centered(u, **k),
        "upwind": lambda u, **k: __import__("convection_cfl").step_advection_upwind(u, **k),
    }
    import convection_cfl as cc
    for scheme, kw in cases.items():
        errs = []
        for th in thetas:
            gm, th_eff = growth_factor_measured(
                lambda u, s=steps[scheme], k=kw: s(u, **k), th)
            gt = growth_factor_theory(scheme, th_eff, **kw)
            errs.append(abs(gm - gt) / max(gt, 1e-12))
        assert max(errs) < 0.03, f"{scheme} 理论偏差 {max(errs):.2%} 超 3%"


def test_visuals_exist():
    """验收 5：实验图与理论对照图存在且 >10KB（由 demo run 生成）。"""
    for name in ("cfl_experiment.png", "von_neumann.png"):
        p = IMG_DIR / name
        assert p.exists(), f"{name} 不存在（先运行 ./convection_cfl.sh run）"
        assert p.stat().st_size > 10_000, f"{name} 仅 {p.stat().st_size} 字节"
