"""项目 8 验收断言：圆环 Jacobian 全正、径向边界、NACA 物面公式、O 网格合法性。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from structured_mesh import (  # noqa: E402
    IMG_DIR,
    annulus_grid,
    naca4_surface,
    naca_ogrid,
    structured_jacobian,
)


def test_annulus_jacobian_positive():
    """验收 1：圆环域 40×40 网格所有单元 Jacobian 行列式 >0。"""
    grid, _, _ = annulus_grid()
    det = structured_jacobian(grid)
    assert det.shape == (39, 40)
    assert (det > 0).all(), f"Jacobian 出现非正值 min={det.min():.4f}"


def test_annulus_radial_bounds():
    """验收 2：所有节点到圆心距离 ∈ [r1, r2]，越界容差 1e-12。"""
    grid, _, _ = annulus_grid()
    dist = np.linalg.norm(grid, axis=2)
    r1, r2 = 1.0, 3.0
    violation = int(((dist < r1 - 1e-12) | (dist > r2 + 1e-12)).sum())
    assert violation == 0, f"{violation} 个节点越界"


def test_naca_surface_formula():
    """验收 3：O 型网格物面节点与 NACA 公式（等弧长重采样）误差 <1e-10。"""
    code = "2412"
    ogrid, surf = naca_ogrid(code, nv=40, nl=30)
    ref_full = naca4_surface(code, n=200)
    seg = np.linalg.norm(np.diff(np.vstack([ref_full, ref_full[:1]]), axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    targets = np.linspace(0, s[-1], len(surf), endpoint=False)
    idx = np.searchsorted(s, targets, side="right") - 1
    frac = (targets - s[idx]) / seg[idx]
    ref = ref_full[idx] + frac[:, None] * (ref_full[(idx + 1) % len(ref_full)] - ref_full[idx])
    err = float(np.max(np.abs(surf - ref)))
    assert err < 1e-10, f"物面坐标与 NACA 公式误差 {err:.2e} 超阈"


def test_naca_ogrid_jacobian():
    """验收 3 补充：O 型网格 Jacobian 全正（网格合法性）。"""
    ogrid, _ = naca_ogrid()
    det = structured_jacobian(ogrid)
    assert (det > 0).all(), f"O 网格 Jacobian 出现非正值 min={det.min():.4f}"


def test_visuals_exist():
    """验收 4：网格诊断图存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "mesh_family.png"
    assert p.exists(), "mesh_family.png 不存在（先运行 ./structured_mesh.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
