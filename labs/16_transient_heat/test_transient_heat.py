"""项目 16 验收断言：显式发散、隐式稳定+能量单调、稳态收敛、GIF 产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from transient_heat import (  # noqa: E402
    DT_CRIT,
    IMG_DIR,
    run_explicit,
    run_implicit,
    steady_exact,
)


def test_explicit_diverges():
    """验收 1：显式 1.5×临界步长发散（NaN 或幅值爆炸），断言捕获。"""
    frames, div, blow = run_explicit(1.5 * DT_CRIT, 10.0)
    assert div, "1.5×dt_crit 应发散"
    assert blow > 0, "应记录发散步数"
    m = np.nanmax(np.abs(frames[-1]))
    assert np.isnan(m) or m > 1e10


def test_explicit_stable_below_crit():
    """验收 1 补充：显式 0.9×临界步长稳定且向稳态衰减（CFL 边界两面验证）。"""
    frames, div, _ = run_explicit(0.9 * DT_CRIT, 1.0)
    assert not div, "0.9×dt_crit 不应发散"
    u = frames[-1]
    assert np.nanmax(np.abs(u)) <= 1.5, "稳定解幅值应有界"


def test_implicit_stable_monotone_steady():
    """验收 2+3：隐式积分到 t=10 无 NaN、能量单调不增、稳态误差 <1%。"""
    frames, energies = run_implicit(0.5 * DT_CRIT, 10.0)
    assert not any(np.isnan(f).any() for f in frames), "隐式不应出现 NaN"
    assert (np.diff(energies) <= 1e-12).all(), "能量应单调不增"
    u_final = frames[-1]
    err = np.max(np.abs(u_final - steady_exact(np.linspace(0, 1, len(u_final)))))
    assert err < 0.01, f"稳态误差 {err:.2e} 超 1%"


def test_visuals_exist():
    """验收 4：对比 GIF 存在且 >20KB（由 demo run 生成）。"""
    p = IMG_DIR / "heat_compare.gif"
    assert p.exists(), "heat_compare.gif 不存在（先运行 ./transient_heat.sh run）"
    assert p.stat().st_size > 20_000, f"仅 {p.stat().st_size} 字节"
