"""项目 10 验收断言：最小角提升 ≥15%、边界锁定、直方图右移、产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from mesh_quality import (  # noqa: E402
    IMG_DIR,
    aspect_ratios,
    boundary_nodes,
    generate_mesh,
    laplacian_smooth,
    spring_smooth,
    triangle_min_angles,
)


def _setup():
    points, tris = generate_mesh()
    boundary = boundary_nodes(points, tris)
    return points, tris, boundary


def test_min_angle_lift():
    """验收 1：Laplacian 光顺后最差三角形最小角相对提升 ≥15%。"""
    points, tris, boundary = _setup()
    ma_o = triangle_min_angles(points, tris).min(axis=1)
    pts_l = laplacian_smooth(points, tris, boundary)
    ma_l = triangle_min_angles(pts_l, tris).min(axis=1)
    lift = (ma_l.min() - ma_o.min()) / ma_o.min()
    assert lift >= 0.15, f"最差最小角提升 {lift:.1%} 未达 15%"


def test_boundary_fixed():
    """验收 2：边界节点坐标光顺前后逐点一致（最大位移 = 0）。"""
    points, tris, boundary = _setup()
    pts_l = laplacian_smooth(points, tris, boundary)
    assert np.abs(pts_l[boundary] - points[boundary]).max() == 0.0
    pts_s = spring_smooth(points, tris, boundary)
    assert np.abs(pts_s[boundary] - points[boundary]).max() == 0.0


def test_histogram_right_shift():
    """验收 3：光顺后质量直方图整体右移——平均最小角上升且
    低质量单元（最小角 <20°）数量下降。"""
    points, tris, boundary = _setup()
    ma_o = np.degrees(triangle_min_angles(points, tris).min(axis=1))
    pts_l = laplacian_smooth(points, tris, boundary)
    ma_l = np.degrees(triangle_min_angles(pts_l, tris).min(axis=1))
    assert ma_l.mean() > ma_o.mean(), "平均最小角未上升"
    bad_o = (ma_o < 20).sum()
    bad_l = (ma_l < 20).sum()
    assert bad_l < bad_o, f"低质量单元 {bad_o} → {bad_l} 未下降"
    ar_o = aspect_ratios(points, tris)
    ar_s = aspect_ratios(pts_s := spring_smooth(points, tris, boundary), tris)
    assert ar_s.max() < ar_o.max(), "弹簧光顺后最差长宽比未下降"
    del pts_s


def test_visuals_exist():
    """验收 4：质量报告图存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "quality_report.png"
    assert p.exists(), "quality_report.png 不存在（先运行 ./mesh_quality.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
