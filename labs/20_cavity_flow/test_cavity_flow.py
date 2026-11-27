"""项目 20 验收断言：Ghia 基准误差、散度残差、流线图产物。起步档 65、主档 129。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from cavity_flow import IMG_DIR, MACSolver, profile_error


def test_cavity_coarse():
    """起步档：65×65，t=60 收敛态，Ghia u/v 误差 <10%，散度 <1e-6。"""
    s = MACSolver(65)
    steps = int(round(60.0 / s.dt))
    div_max = 0.0
    for _ in range(steps):
        s.step()
        div_max = max(div_max, s.divergence())
    u_line, v_line = s.centerline_profiles()
    errs = profile_error(u_line, v_line, 65)
    assert div_max < 1e-6, f"散度超阈 {div_max:.2e}"
    assert errs["err_u"] < 0.10, f"65 档 u 误差 {errs['err_u']:.4f} 超 10%"
    assert errs["err_v"] < 0.10, f"65 档 v 误差 {errs['err_v']:.4f} 超 10%"


def test_cavity_fine():
    """主档：129×129，t=60 收敛态，Ghia u/v 误差 <5%，散度 <1e-6。"""
    s = MACSolver(129)
    steps = int(round(60.0 / s.dt))
    div_max = 0.0
    for _ in range(steps):
        s.step()
        div_max = max(div_max, s.divergence())
    u_line, v_line = s.centerline_profiles()
    errs = profile_error(u_line, v_line, 129)
    assert div_max < 1e-6, f"散度超阈 {div_max:.2e}"
    assert errs["err_u"] < 0.05, f"129 档 u 误差 {errs['err_u']:.4f} 超 5%"
    assert errs["err_v"] < 0.05, f"129 档 v 误差 {errs['err_v']:.4f} 超 5%"


def test_visuals_exist():
    """验收 3：Ghia 对照曲线 PNG 存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "cavity_ghia.png"
    assert p.exists(), "cavity_ghia.png 不存在（先运行 ./cavity_flow.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节"
