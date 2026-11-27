"""项目 22 验收断言：收敛阶拟合、Richardson 外推、GCI 报告、产物。"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))

from mms_richardson import IMG_DIR, main  # noqa: E402


@pytest.fixture(scope="session")
def results():
    return main()                                            # (rows, slope, rich)


def test_convergence_order(results):
    """三套网格 log-log 拟合斜率 ∈ [1.8, 2.2]（P1 元 L2 阶 2）。"""
    _, slope, _ = results
    assert 1.8 <= slope <= 2.2, f"拟合斜率 {slope:.3f} 超出 [1.8, 2.2]"


def test_richardson_limit(results):
    """Richardson 外推极限与解析解相对误差 <1%。"""
    _, _, rich = results
    assert rich["err"] < 0.01, \
        f"外推极限误差 {rich['err']:.3%} 超 1%（φ_ext={rich['phi_ext']:.8f}）"
    # 强自检：外推极限应比最细网格解至少准一个量级
    rows, _, _ = results
    err_fine = abs(rows[-1]["u_c"] - rich["exact"])
    err_ext = abs(rich["phi_ext"] - rich["exact"])
    assert err_ext < 0.1 * err_fine, \
        f"外推未显著改善：ext={err_ext:.3e} vs fine={err_fine:.3e}"


def test_gci_monotone(results):
    """GCI 报告：有限值且随加密单调下降（渐近区间内）。"""
    rows, _, _ = results
    gcis = [r["gci"] for r in rows[:-1]]                     # 最细档无 GCI
    assert all(np.isfinite(g) for g in gcis), f"GCI 出现非有限值 {gcis}"
    assert all(g2 < g1 for g1, g2 in zip(gcis, gcis[1:])), \
        f"GCI 未单调下降 {gcis}"
    # r=2、二阶收敛的渐近区间里 GCI 比值应≈1/4
    ratio = gcis[-1] / gcis[0]
    assert 0.2 < ratio < 0.3, f"GCI 比值 {ratio:.3f} 偏离 1/4 过远"


def test_visuals_exist():
    """验收 4：收敛/外推图 PNG 存在且 >10KB（由 run 生成）。"""
    p = IMG_DIR / "mms_richardson.png"
    assert p.exists(), "mms_richardson.png 不存在（先运行 ./mms_richardson.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节"
