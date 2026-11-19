"""项目 3 验收断言：凸包对照 scipy、PIP 对照 matplotlib、k-d 树对照暴力法。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from geom_algos import (  # noqa: E402
    IMG_DIR,
    KDTree,
    brute_force_nearest,
    convex_hull,
    orientation,
    points_in_polygon,
    segments_intersect,
    winding_number_inside,
)


def test_hull_matches_scipy():
    """验收 1：500 随机点凸包顶点集合与 scipy.spatial.ConvexHull 一致。"""
    from scipy.spatial import ConvexHull
    rng = np.random.default_rng(42)
    pts = rng.uniform(0, 10, (500, 2))
    mine = {tuple(p) for p in convex_hull(pts)}
    ref = {tuple(pts[i]) for i in ConvexHull(pts).vertices}
    assert mine == ref, f"凸包顶点集合不一致（自实现 {len(mine)} vs scipy {len(ref)}）"


def test_pip_matches_matplotlib():
    """验收 2：1 万随机点 PIP 与 matplotlib.path.contains_points 100% 一致。"""
    from matplotlib.path import Path as MplPath
    rng = np.random.default_rng(42)
    ang = np.linspace(0, 2 * np.pi, 11)[:-1]
    radii = np.where(np.arange(10) % 2 == 0, 2.6, 1.2)
    star = np.stack([np.cos(ang) * radii, np.sin(ang) * radii], axis=1)
    probe = rng.uniform(-3, 3, (10000, 2))
    mine = points_in_polygon(star, probe)
    ref = MplPath(star).contains_points(probe)
    assert (mine == ref).all(), \
        f"PIP 不一致 {int((mine != ref).sum())}/10000 点"


def test_winding_and_orientation():
    """验收 2 补充：绕数法与射线法一致；方向谓词与线段相交的基本案例。"""
    rng = np.random.default_rng(1)
    ang = np.linspace(0, 2 * np.pi, 11)[:-1]
    radii = np.where(np.arange(10) % 2 == 0, 2.6, 1.2)
    star = np.stack([np.cos(ang) * radii, np.sin(ang) * radii], axis=1)
    sample = rng.uniform(-3, 3, (1000, 2))
    assert (winding_number_inside(star, sample) ==
            points_in_polygon(star, sample)).all()

    assert orientation([0, 0], [1, 0], [0.5, 1]) > 0    # 逆时针
    assert orientation([0, 0], [1, 0], [0.5, -1]) < 0   # 顺时针
    assert abs(orientation([0, 0], [1, 0], [2, 0])) <= 1e-15  # 共线
    assert segments_intersect([0, 0], [2, 2], [0, 2], [2, 0])          # 交叉
    assert not segments_intersect([0, 0], [1, 1], [2, 0], [3, 1])      # 分离
    assert segments_intersect([0, 0], [4, 0], [2, 0], [5, 0])          # 共线重叠
    assert segments_intersect([0, 0], [2, 2], [1, 1], [3, 3])          # 共线相触


def test_kdtree_matches_bruteforce():
    """验收 3：5000 查询 × 2000 数据点，k-d 树与暴力法最近邻一致。"""
    rng = np.random.default_rng(42)
    data = rng.uniform(0, 10, (2000, 2))
    queries = rng.uniform(0, 10, (5000, 2))
    tree = KDTree(data)
    mine = np.array([tree.nearest(q) for q in queries])
    ref = brute_force_nearest(data, queries)
    match = int((mine == ref).sum())
    assert match == 5000, f"k-d 树与暴力法不一致 {5000 - match}/5000"


def test_visuals_exist(tmp_path=None):
    """验收 4：三张可视化 PNG 存在且 >10KB（由 demo run 生成）。"""
    for name in ("hull.png", "pip.png", "knn.png"):
        p = IMG_DIR / name
        assert p.exists(), f"{name} 不存在（先运行 ./geom_algos.sh run）"
        assert p.stat().st_size > 10_000, f"{name} 仅 {p.stat().st_size} 字节，疑似空白"
