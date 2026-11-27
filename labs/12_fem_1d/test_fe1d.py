"""项目 12 验收断言：梁端部 PL³/3EI 精确性、杆收敛斜率 ∈[1.8,2.2]、产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from fe1d import (  # noqa: E402
    IMG_DIR,
    beam_solve,
    beam_tip_analytic,
    rod_convergence_slope,
)


def test_beam_tip_exactness():
    """验收 1：5 单元等直悬臂梁端部挠度与 PL³/3EI 误差 <0.1%。"""
    L, EI, P = 1.0, 1.0, 1.0
    w, _, _ = beam_solve(5, L, EI, P)
    exact = beam_tip_analytic(L, EI, P)
    rel = abs(w[-1] - exact) / exact
    assert rel < 1e-3, f"端部挠度相对误差 {rel:.2e} 超阈"


def test_beam_160_elements_still_exact():
    """验收 1 补充：加密到 160 单元误差保持 <1e-6（K~h⁻³ 条件数使误差略升）。"""
    L, EI, P = 1.0, 1.0, 1.0
    w, _, _ = beam_solve(160, L, EI, P)
    exact = beam_tip_analytic(L, EI, P)
    rel = abs(w[-1] - exact) / exact
    assert rel < 1e-6, f"160 单元误差 {rel:.2e} 超阈"


def test_rod_convergence_slope():
    """验收 2：变截面杆 5→160 加密，端部位移 log-log 收敛斜率 ∈[1.8, 2.2]。"""
    conv, slope = rod_convergence_slope()
    assert 1.8 <= slope <= 2.2, f"收敛斜率 {slope:.3f} 超出 [1.8, 2.2]"
    errs = [e for _, e in conv]
    assert all(errs[i + 1] < errs[i] for i in range(len(errs) - 1)), "误差未单调下降"


def test_visuals_exist():
    """验收 3：对比曲线图存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "fem1d_report.png"
    assert p.exists(), "fem1d_report.png 不存在（先运行 ./fe1d.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
