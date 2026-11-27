"""项目 23 验收断言：二次收敛、塑性残留、屈服平台、产物。"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))

from newton_plasticity import IMG_DIR, main  # noqa: E402


@pytest.fixture(scope="session")
def out():
    return main()


def test_newton_quadratic_convergence(out):
    """验收 1：塑性步内 Newton 末两步残差下降比 ≥10×（一致切线二次收敛）。"""
    best = 1.0
    for hist in out["history"]:
        if len(hist) >= 4:                                   # 塑性步（弹性步 2 次收敛）
            ratio = hist[-1] / hist[-2]
            best = min(best, ratio)
    assert best <= 0.1, f"最佳残差比 {best:.2e} 未达二次收敛特征（≥10× 下降）"


def test_plastic_residue(out):
    """验收 2：双轴拉伸-卸载后塑性应变残留 >0，且存在残余位移。"""
    alpha_max = float(out["state"]["alpha"].max())
    assert alpha_max > 0.1, f"累积塑性应变 α_max={alpha_max:.4f} 过小"
    u_res = out["curve"][-1][1]
    assert u_res > 0.01, f"卸载后残余位移 {u_res:.4f} 过小（应残留）"


def test_yield_plateau(out):
    """验收 3：屈服后切线斜率远小于弹性斜率（载荷-位移曲线出现平台）。"""
    curve = out["curve"]
    p = np.array([c[0] for c in curve])
    u = np.array([c[1] for c in curve])
    slope_el = (p[3] - p[0]) / (u[3] - u[0])                 # 纯弹性段
    k_y = int(np.argmax(p > 50.0))                           # 首个越过 σ_y 的步
    k_last = 19                                              # 峰值载荷步
    slope_hard = (p[k_last] - p[k_y]) / (u[k_last] - u[k_y])
    ratio = slope_hard / slope_el
    assert ratio < 0.05, f"平台斜率比 {ratio:.3f} 不够平（应 <0.05）"


def test_visuals_exist():
    """验收 4：载荷-位移曲线 PNG 存在且 >10KB（由 run 生成）。"""
    p = IMG_DIR / "plasticity_curve.png"
    assert p.exists(), "plasticity_curve.png 不存在（先运行 ./newton_plasticity.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节"
