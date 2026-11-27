"""项目 14 验收断言：EB 挠度 <5%、反力平衡 <1%、云图产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from elastic_beam import (  # noqa: E402
    IMG_DIR,
    L,
    H,
    E,
    P_LOAD,
    reaction_residual,
    solve_beam,
    tip_deflection,
)


def test_tip_deflection_vs_eb():
    """验收 1：细长悬臂梁端部挠度与 PL³/3EI 误差 <5%。"""
    basis, uh, _ = solve_beam()
    w_tip = abs(tip_deflection(basis, uh))
    w_eb = P_LOAD * L ** 3 / (3 * E * H ** 3 / 12)
    err = abs(w_tip - w_eb) / w_eb
    assert err < 0.05, f"端部挠度误差 {err:.2%} 超阈"


def test_reaction_balance():
    """验收 2：固定端竖向反力合力与外载荷平衡（残差 <1%）。"""
    basis, uh, _ = solve_beam()
    resid = reaction_residual(basis, uh)
    assert resid < 0.01, f"反力残差 {resid:.3%} 超阈"


def test_displacement_shape():
    """验收 2 补充：固定端位移为 0、端部最大（悬臂行为定性正确）。"""
    basis, uh, _ = solve_beam()
    ix, iy = basis.split_indices()
    umag = np.sqrt(uh[ix] ** 2 + uh[iy] ** 2)          # 标量分量 DOF 上的幅值
    x_dofs = basis.doflocs[0, ix]                      # 各标量 DOF 的 x 坐标
    assert umag[x_dofs < 1e-9].max() < 1e-9, "固定端位移应≈0"
    assert umag[x_dofs > 0.9 * L].max() == umag.max(), "最大位移应在端部附近"


def test_visuals_exist():
    """验收 3：位移与 von Mises 云图 PNG 存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "elastic_clouds.png"
    assert p.exists(), "elastic_clouds.png 不存在（先运行 ./elastic_beam.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
