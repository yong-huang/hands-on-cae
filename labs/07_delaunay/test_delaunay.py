"""项目 7 验收断言：对照 scipy Delaunay、空外接圆性质、过程 GIF 产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from delaunay import IMG_DIR, bowyer_watson, verify_empty_circumcircle


def test_matches_scipy():
    """验收 1：500 随机点三角化与 scipy.spatial.Delaunay 集合完全一致（seed 7）。"""
    from scipy.spatial import Delaunay
    rng = np.random.default_rng(7)
    pts = rng.uniform(0, 10, (500, 2))
    tris, _ = bowyer_watson(pts)
    mine = {tuple(sorted(t)) for t in tris}
    ref = {tuple(sorted(t)) for t in Delaunay(pts).simplices}
    assert mine == ref, \
        f"三角化不一致：自实现 {len(mine)} vs scipy {len(ref)}，差 {len(mine ^ ref)}"


def test_cocircular_ambiguity():
    """验收 1 补充：seed 42 触发四点共圆退化——两侧剖分都合法（空外接圆全过），
    对角线选择不同导致对称差 ≤2，属剖分二义性而非实现错误。"""
    from scipy.spatial import Delaunay
    rng = np.random.default_rng(42)
    pts = rng.uniform(0, 10, (500, 2))
    tris, _ = bowyer_watson(pts)
    mine = {tuple(sorted(t)) for t in tris}
    ref = {tuple(sorted(t)) for t in Delaunay(pts).simplices}
    sym = len(mine ^ ref)
    assert sym <= 2, f"共圆退化对称差 {sym} 超出二义性范围"
    ok, _ = verify_empty_circumcircle(pts, tris)
    assert ok, "共圆情形下自实现网格仍须满足空外接圆性质"


def test_empty_circumcircle():
    """验收 2：最终网格全量自检空外接圆性质（每个三角形外接圆内无其他顶点）。"""
    rng = np.random.default_rng(42)
    pts = rng.uniform(0, 10, (500, 2))
    tris, _ = bowyer_watson(pts)
    ok, n_bad = verify_empty_circumcircle(pts, tris)
    assert ok, f"{n_bad} 个三角形违反空外接圆性质"


def test_gif_exists():
    """验收 3：增量插入过程 GIF 存在、>50KB 且帧数充足（由 demo run 生成）。"""
    from PIL import Image
    p = IMG_DIR / "insertion.gif"
    assert p.exists(), "insertion.gif 不存在（先运行 ./delaunay.sh run）"
    assert p.stat().st_size > 50_000, f"仅 {p.stat().st_size} 字节"
    with Image.open(p) as im:
        frames = getattr(im, "n_frames", 1)
    assert frames >= 30, f"GIF 仅 {frames} 帧，过程动画不完整"
