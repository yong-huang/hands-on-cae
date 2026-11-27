"""Bowyer-Watson Delaunay 剖分器：incircle 判定、增量插入、空洞重三角化、过程 GIF。

对应清单 docs/cae.md 项目 7 的验收标准：
- 500 随机点三角化与 scipy.spatial.Delaunay 结果集合完全一致
- 对最终网格自检"每个三角形外接圆内无其他顶点"通过（全量向量化）
- 增量插入过程 GIF（坏三角形空洞逐次演化）输出
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


def in_circumcircle_batch(tris_pts: np.ndarray, p: np.ndarray) -> np.ndarray:
    """批量 incircle 判定：点 p 是否落在每个三角形的外接圆内。

    tris_pts 形状 (m, 3, 2)，p 形状 (2,)。行列式 >0 表示在内（顶点逆时针约定）。
    """
    a, b, c = tris_pts[:, 0], tris_pts[:, 1], tris_pts[:, 2]
    d = p
    mat = np.stack([
        np.stack([a[:, 0] - d[0], a[:, 1] - d[1],
                  (a[:, 0] - d[0]) ** 2 + (a[:, 1] - d[1]) ** 2], axis=1),
        np.stack([b[:, 0] - d[0], b[:, 1] - d[1],
                  (b[:, 0] - d[0]) ** 2 + (b[:, 1] - d[1]) ** 2], axis=1),
        np.stack([c[:, 0] - d[0], c[:, 1] - d[1],
                  (c[:, 0] - d[0]) ** 2 + (c[:, 1] - d[1]) ** 2], axis=1),
    ], axis=1)
    # det >= 0：外接圆上的点也视为坏三角（多删无害，重建仍是 Delaunay）
    return np.linalg.det(mat) >= 0


def _super_triangle(pts: np.ndarray) -> np.ndarray:
    """覆盖全部点的超三角形（远大于点云包围盒）。"""
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    cx, cy = (lo + hi) / 2
    span = max(hi - lo) * 40 + 10
    return np.array([[cx - span, cy - span], [cx + span, cy - span], [cx, cy + span]])


def bowyer_watson(points: np.ndarray, record_frames: int = 0) -> tuple[np.ndarray, list]:
    """Bowyer-Watson 增量构造 Delaunay 三角化，返回 (三角形索引 (m,3), 过程帧列表)。

    每插入一个点：批量找坏三角形（点在其外接圆内）→ 提取空洞边界边
    （只被一个坏三角形共享的边）→ 边界边与新点重三角化。
    record_frames > 0 时每隔 n/record_frames 个点存一帧快照供 GIF 使用。
    """
    pts = np.asarray(points, dtype=float)
    n = len(pts)
    super_pts = _super_triangle(pts)
    all_pts = np.vstack([pts, super_pts])              # 超三角顶点排在末尾（索引 n,n+1,n+2）
    tris = [np.array([n, n + 1, n + 2])]
    frames: list = []
    stride = max(1, n // record_frames) if record_frames else 0

    for k in range(n):
        p = pts[k]
        tri_arr = np.array(tris)
        tri_coords = all_pts[tri_arr]                  # (m,3,2)
        bad_mask = in_circumcircle_batch(tri_coords, p)
        # 点恰在既有边上时 incircle 符号可能抖动为 False，导致点被吞——
        # 含点（含边界）的三角形强制视为坏三角形
        a, b, c = tri_coords[:, 0], tri_coords[:, 1], tri_coords[:, 2]

        def cross2(u, v):
            return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]

        d1 = cross2(b - a, p - a)
        d2 = cross2(c - b, p - b)
        d3 = cross2(a - c, p - c)
        inside = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
        bad_mask = bad_mask | inside
        bad = [tris[i] for i in np.nonzero(bad_mask)[0]]

        edge_dirs: dict = {}
        for t in bad:                                  # 保留有向边：空洞边界沿原方向
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = tuple(sorted(e))
                edge_dirs.setdefault(key, []).append(e)
        boundary = [dirs[0] for dirs in edge_dirs.values() if len(dirs) == 1]

        tris = [t for t, m in zip(tris, bad_mask) if not m]
        for a, b in boundary:                          # 坏三角 CCW 时，(a,b,k) 亦 CCW
            tris.append(np.array([a, b, k]))

        if stride and (k % stride == 0 or k == n - 1):
            frames.append(([t.copy() for t in tris], k))

    out = [t for t in tris if t.max() < n]             # 剔除含超三角顶点的三角形
    return np.array(sorted(map(tuple, np.sort(np.array(out)))), dtype=int), frames


def verify_empty_circumcircle(points: np.ndarray, tris: np.ndarray,
                              tol: float = 1e-9) -> tuple[bool, int]:
    """Delaunay 性质自检：每个三角形外接圆内无其他顶点（全量向量化）。

    返回 (是否通过, 违规三角形数)。距离判定带 tol 容差以容忍浮点误差。
    """
    pts = np.asarray(points, dtype=float)
    coords = pts[tris]                                  # (m,3,2)
    a, b, c = coords[:, 0], coords[:, 1], coords[:, 2]
    # 外接圆心与半径（解析式）
    d = 2.0 * (a[:, 0] * (b[:, 1] - c[:, 1]) + b[:, 0] * (c[:, 1] - a[:, 1])
               + c[:, 0] * (a[:, 1] - b[:, 1]))
    ux = ((a[:, 0] ** 2 + a[:, 1] ** 2) * (b[:, 1] - c[:, 1])
          + (b[:, 0] ** 2 + b[:, 1] ** 2) * (c[:, 1] - a[:, 1])
          + (c[:, 0] ** 2 + c[:, 1] ** 2) * (a[:, 1] - b[:, 1])) / d
    uy = ((a[:, 0] ** 2 + a[:, 1] ** 2) * (c[:, 0] - b[:, 0])
          + (b[:, 0] ** 2 + b[:, 1] ** 2) * (a[:, 0] - c[:, 0])
          + (c[:, 0] ** 2 + c[:, 1] ** 2) * (b[:, 0] - a[:, 0])) / d
    r = np.sqrt((a[:, 0] - ux) ** 2 + (a[:, 1] - uy) ** 2)          # (m,)

    dist = np.linalg.norm(pts[None, :, :] - np.stack([ux, uy], axis=1)[:, None, :],
                          axis=2)                                    # (m, n)
    inside = dist < r[:, None] * (1.0 - tol)
    # 排除三角形自身三个顶点（距离恰为 r）
    self_mask = np.zeros_like(inside, dtype=bool)
    for k in range(3):
        vi = tris[:, k]
        self_mask[np.arange(len(tris)), vi] = True
    violations = (inside & ~self_mask).any(axis=1)
    return bool((~violations).all()), int(violations.sum())


def plot_frames_gif(points: np.ndarray, frames: list, path: Path,
                    interval_ms: int = 90) -> None:
    """把增量插入过程渲染成 GIF：绿色=当前三角网，红=刚插入的点。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.6, 5.6))
    ax.set_xlim(points[:, 0].min() - 1, points[:, 0].max() + 1)
    ax.set_ylim(points[:, 1].min() - 1, points[:, 1].max() + 1)
    ax.set_aspect("equal")
    artists: list = []

    def draw(frame_idx: int):
        for art in artists:
            art.remove()
        artists.clear()
        tris, inserted = frames[frame_idx]
        coords = np.vstack([points, _super_triangle(points)])
        lines = []
        for t in tris:
            if t.max() < len(points):
                for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    lines.append(coords[list(e)])
        lc = plt.Line2D
        segs = matplotlib.collections.LineCollection(lines, colors="#2f9e68",
                                                     linewidths=0.5)
        artists.append(ax.add_collection(segments_holder(segs)))
        artists.append(ax.plot(points[:inserted + 1, 0], points[:inserted + 1, 1],
                               ".", ms=2, color="#868e96")[0])
        artists.append(ax.plot(points[inserted, 0], points[inserted, 1],
                               "o", ms=6, color="#e8590c")[0])
        return artists

    anim = animation.FuncAnimation(fig, draw, frames=len(frames),
                                   interval=interval_ms, blit=False)
    anim.save(path, writer=animation.PillowWriter(fps=12))
    plt.close(fig)


def segments_holder(collection):
    """占位：直接返回 collection 以便统一 remove。"""
    return collection


def main() -> None:
    rng = np.random.default_rng(7)
    pts = rng.uniform(0, 10, (500, 2))

    tris, frames = bowyer_watson(pts, record_frames=40)
    print("== Bowyer-Watson vs scipy.spatial.Delaunay ==")
    print(f"500 随机点: 自实现 {len(tris)} 个三角形")

    from scipy.spatial import Delaunay
    ref = Delaunay(pts).simplices
    mine_set = {tuple(sorted(t)) for t in tris}
    ref_set = {tuple(sorted(t)) for t in ref}
    print(f"scipy {len(ref)} 个三角形, 集合完全一致={mine_set == ref_set}")

    ok, n_bad = verify_empty_circumcircle(pts, tris)
    print("\n== 空外接圆性质自检（全量向量化）==")
    print(f"通过={ok}  违规三角形数={n_bad}")

    plot_frames_gif(pts, frames, IMG_DIR / "insertion.gif")
    size = (IMG_DIR / "insertion.gif").stat().st_size
    print(f"\nsaved: insertion.gif ({size} bytes, {len(frames)} 帧)")


if __name__ == "__main__":
    main()
