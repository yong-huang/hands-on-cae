"""项目 4 验收断言：Cox-de Boor 对照 scipy、NURBS 圆、张量积曲面四角重合、三图产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from nurbs import (  # noqa: E402
    IMG_DIR,
    bspline_curve,
    bspline_surface,
    cox_de_boor,
    demo_curve_setup,
    demo_surface_setup,
    nurbs_circle,
)


def test_cox_de_boor_matches_scipy():
    """验收 1：自实现曲线与基函数矩阵对照 scipy，500 点误差 <1e-12。"""
    from scipy.interpolate import BSpline
    knots, control = demo_curve_setup()
    degree = 3
    u = np.linspace(knots[degree], knots[-degree - 1], 500)
    mine = bspline_curve(control, knots, degree, u)
    ref = BSpline(knots, control, degree)(u)
    assert np.max(np.abs(mine - ref)) < 1e-12, "曲线对照 scipy 超阈"
    N_mine = cox_de_boor(knots, degree, u)
    N_ref = BSpline.design_matrix(u, knots, degree).toarray()
    assert np.max(np.abs(N_mine - N_ref)) < 1e-12, "基函数矩阵对照 scipy 超阈"


def test_nurbs_circle_radius():
    """验收 2：二次有理 NURBS 全圆 400 采样点半径误差 <1e-10。"""
    pts, _ = nurbs_circle(400)
    err = np.max(np.abs(np.linalg.norm(pts, axis=1) - 1.0))
    assert err < 1e-10, f"NURBS 圆半径误差 {err:.2e} 超阈"


def test_surface_corners_and_scipy():
    """验收 3：张量积曲面对照 scipy.NdBSpline <1e-12；四角与控制角点重合 ≤1e-12。"""
    from scipy.interpolate import NdBSpline
    ctrl_grid, ku, kv, deg = demo_surface_setup()
    U = np.linspace(0, 1, 40)
    V = np.linspace(0, 1, 40)
    mine = bspline_surface(ctrl_grid, ku, kv, deg, U, V)
    UU, VV = np.meshgrid(U, V, indexing="ij")
    ref = NdBSpline((ku, kv), ctrl_grid, deg)(
        np.stack([UU, VV], axis=-1).reshape(-1, 2)
    ).reshape(len(U), len(V), 3)
    assert np.max(np.abs(mine - ref)) < 1e-12, "曲面对照 scipy 超阈"

    corners = [(0, 0), (0, -1), (-1, 0), (-1, -1)]
    for cu, cv in corners:
        uu = np.array([0.0 if cu == 0 else 1.0])
        vv = np.array([0.0 if cv == 0 else 1.0])
        corner = bspline_surface(ctrl_grid, ku, kv, deg, uu, vv)[0, 0]
        assert np.max(np.abs(corner - ctrl_grid[cu, cv])) <= 1e-12, \
            f"角点 ({cu},{cv}) 不重合"


def test_visuals_exist():
    """验收 4：三张可视化 PNG 存在且 >10KB（由 demo run 生成）。"""
    for name in ("basis.png", "circle.png", "surface.png"):
        p = IMG_DIR / name
        assert p.exists(), f"{name} 不存在（先运行 ./nurbs.sh run）"
        assert p.stat().st_size > 10_000, f"{name} 仅 {p.stat().st_size} 字节，疑似空白"
