"""项目 5 验收断言：布尔 watertight+体积、ray casting 解析对照、SDF 零等值面、产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from trimesh_ops import (  # noqa: E402
    IMG_DIR,
    analytic_intersection_volume,
    boolean_intersection,
    make_box_and_sphere,
    make_unit_box,
    ray_probe,
    sdf_probe,
)


def test_boolean_watertight_volume():
    """验收 1：布尔交集 watertight=True 且体积与解析公式误差 <1%。"""
    box, sphere = make_box_and_sphere()
    result = boolean_intersection(box, sphere)
    assert result.is_watertight, "布尔交集应 watertight"
    analytic = analytic_intersection_volume(0.9)
    err = abs(result.volume - analytic) / analytic
    assert err < 0.01, f"体积误差 {err:.4%} 超阈"


def test_ray_six_faces():
    """验收 2：单位立方体中心 6 方向射线全部命中且命中距离 = 半边长 0.5。"""
    box = make_unit_box()
    dist, normals = ray_probe(box)
    assert len(dist) == 6, f"命中数 {len(dist)} ≠ 6"
    assert np.allclose(dist, 0.5), f"命中距离 {dist} ≠ 解析 0.5"
    dirs = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0],
                     [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=float)
    # 射线从盒内部打到外表面，命中面的外法向与射线方向同向
    assert np.allclose(normals, dirs), "命中面外法向应与射线方向同向"


def test_sdf_zero_isosurface():
    """验收 3：球面采样点（零等值面）到球心距离 std < 半径 1%；内部点 SDF>0。"""
    _, sphere = make_box_and_sphere()
    stats = sdf_probe(sphere, n=5000)
    radius = stats["radius"]
    assert stats["dist_std"] < radius * 0.01, \
        f"零等值面距离 std {stats['dist_std']:.4f} 超 1%"
    assert abs(stats["dist_mean"] - radius) < radius * 0.01, \
        "零等值面平均距离应≈球半径"
    assert stats["inner_sdf"] > 0, "trimesh 约定内部 SDF 为正"


def test_visuals_exist():
    """验收 4：布尔前后对比 PNG 存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "boolean_compare.png"
    assert p.exists(), "boolean_compare.png 不存在（先运行 ./trimesh_ops.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
