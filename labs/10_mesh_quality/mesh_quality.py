"""网格质量评估与光顺：最小角/长宽比度量、Laplacian 与弹簧类比光顺、边界锁定、直方图。

对应清单 docs/cae.md 项目 10 的验收标准：
- Laplacian 光顺后全网格最差三角形最小角相对提升 ≥15%
- 边界节点坐标光顺前后逐点一致（不动边界）
- 质量直方图 PNG 输出且光顺后直方图整体右移
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import gmsh  # noqa: E402
import meshio  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


def generate_mesh(size: float = 0.35, noise: float = 0.06,
                  seed: int = 3) -> tuple[np.ndarray, np.ndarray]:
    """网格源：Gmsh 粗网格 + 内点随机扰动（模拟变形网格）。

    Gmsh 自产网格质量过高（最差角 ~39°），光顺无处提升；
    对内点加 ±noise 扰动后最差角跌到 ~19°，才是光顺的真实工作场景。
    返回 (扰动后 points, tris)。
    """
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("q")
    occ = gmsh.model.occ
    rect = occ.addRectangle(-4, -4, 0, 14, 8)
    cyl = occ.addDisk(0, 0, 0, 0.5, 0.5)
    occ.cut([(2, rect)], [(2, cyl)])
    occ.synchronize()
    f = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(f, "F", f"{size}")
    gmsh.model.mesh.field.setAsBackgroundMesh(f)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.model.mesh.generate(2)
    gmsh.write("/tmp/quality_mesh.msh")
    m = meshio.read("/tmp/quality_mesh.msh")
    gmsh.clear()
    tris = np.vstack([c.data for c in m.cells if c.type == "triangle"])
    points = m.points[:, :2].copy()
    rng = np.random.default_rng(seed)
    perturb = rng.uniform(-noise, noise, points.shape)
    bnd = boundary_nodes(points, tris)
    mask = np.zeros(len(points), dtype=bool)
    mask[bnd] = True
    points = points + np.where(mask[:, None], 0.0, perturb)
    return points, tris


# ---------- 质量度量 ----------

def triangle_min_angles(points: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """每个三角形的三个内角（弧度），返回 (m, 3)。"""
    p = points[tris]                                    # (m,3,2)
    e1 = p[:, 1] - p[:, 0]
    e2 = p[:, 2] - p[:, 0]
    e3 = p[:, 2] - p[:, 1]
    def angle(u, v):
        cosv = (u * v).sum(axis=1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1) + 1e-300)
        return np.arccos(np.clip(cosv, -1.0, 1.0))
    return np.stack([angle(e1, e2), angle(-e1, e3), angle(e2, -e3)], axis=1)


def aspect_ratios(points: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """长宽比 L/(2√3·r_in)（归一化等边=1，越大越差），Shewchuk 定义。"""
    p = points[tris]
    a = np.linalg.norm(p[:, 1] - p[:, 0], axis=1)
    b = np.linalg.norm(p[:, 2] - p[:, 1], axis=1)
    c = np.linalg.norm(p[:, 0] - p[:, 2], axis=1)
    L = np.vstack([a, b, c]).max(axis=0)
    area = 0.5 * np.abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1])
                        - (p[:, 2, 0] - p[:, 0, 0]) * (p[:, 1, 1] - p[:, 0, 1]))
    s = (a + b + c) / 2
    r_in = area / s                                     # 内切圆半径
    return L / (2 * np.sqrt(3) * r_in + 1e-300)


# ---------- 光顺 ----------

def boundary_nodes(points: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """边界节点索引：只被一个三角形使用的边上的点。"""
    edges = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    edges = np.sort(edges, axis=1)
    uniq, cnt = np.unique(edges, axis=0, return_counts=True)
    return np.unique(uniq[cnt == 1])


def laplacian_smooth(points: np.ndarray, tris: np.ndarray,
                     boundary: np.ndarray, n_iter: int = 20,
                     omega: float = 0.5) -> np.ndarray:
    """Laplacian 光顺：内点向邻居质心移动（松弛因子 omega），边界逐点锁定。

    返回新坐标副本。
    """
    pts = points.copy()
    n = len(pts)
    is_boundary = np.zeros(n, dtype=bool)
    is_boundary[boundary] = True
    # 邻接表（CSR 形式）
    rows = np.concatenate([tris[:, 0], tris[:, 1], tris[:, 2],
                           tris[:, 1], tris[:, 2], tris[:, 0]])
    cols = np.concatenate([tris[:, 1], tris[:, 2], tris[:, 0],
                           tris[:, 0], tris[:, 1], tris[:, 2]])
    import scipy.sparse as sp
    adj = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr()
    for _ in range(n_iter):
        sums = np.asarray(adj @ pts)                    # 邻居坐标和
        deg = np.asarray(adj.sum(axis=1)).ravel()
        centroid = sums / np.maximum(deg, 1)[:, None]
        move = np.where(is_boundary[:, None], 0.0, omega * (centroid - pts))
        pts += move
    return pts


def spring_smooth(points: np.ndarray, tris: np.ndarray,
                  boundary: np.ndarray, n_iter: int = 20) -> np.ndarray:
    """弹簧类比光顺：边视作弹簧，刚度取边长反比，内点向合力为零处迭代。"""
    pts = points.copy()
    n = len(pts)
    is_boundary = np.zeros(n, dtype=bool)
    is_boundary[boundary] = True
    edges = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    i, j = edges[:, 0], edges[:, 1]
    for _ in range(n_iter):
        lij = np.linalg.norm(pts[i] - pts[j], axis=1)
        k = 1.0 / np.maximum(lij, 1e-12)
        fx = k * (pts[j, 0] - pts[i, 0])
        fy = k * (pts[j, 1] - pts[i, 1])
        fx_sum = np.bincount(np.concatenate([i, j]), weights=np.concatenate([fx, -fx]), minlength=n)
        fy_sum = np.bincount(np.concatenate([i, j]), weights=np.concatenate([fy, -fy]), minlength=n)
        deg = np.bincount(np.concatenate([i, j]), weights=np.concatenate([k, k]), minlength=n)
        disp = np.stack([fx_sum / np.maximum(deg, 1e-300), fy_sum / np.maximum(deg, 1e-300)], axis=1)
        pts += np.where(is_boundary[:, None], 0.0, 0.5 * disp)
    return pts


# ---------- 可视化 ----------

def plot_quality_report(points_o, tris, pts_lap, pts_spr, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
    bins = np.linspace(0, np.pi / 3, 30)
    for ax, pts, label in zip(axes[:2],
                              [points_o, pts_lap],
                              ["original", "Laplacian smoothed"]):
        ma = triangle_min_angles(pts, tris).min(axis=1)
        ax.hist(np.degrees(ma), bins=np.degrees(bins), color="#2f9e68", alpha=0.8)
        ax.set_title(f"min angle: {label}\nworst={np.degrees(ma.min()):.2f} deg")
        ax.set_xlabel("min angle (deg)")
    ma_o = np.degrees(triangle_min_angles(points_o, tris).min(axis=1))
    ma_l = np.degrees(triangle_min_angles(pts_lap, tris).min(axis=1))
    axes[0].axvline(ma_o.min(), color="#e8590c", ls="--")
    axes[1].axvline(ma_l.min(), color="#e8590c", ls="--")
    ar_o = aspect_ratios(points_o, tris)
    ar_s = aspect_ratios(pts_spr, tris)
    axes[2].hist(np.log10(ar_o), bins=30, alpha=0.6, label="original", color="#4263eb")
    axes[2].hist(np.log10(ar_s), bins=30, alpha=0.6, label="spring smoothed", color="#e8590c")
    axes[2].set_title("aspect ratio (log10, smaller better)")
    axes[2].legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    points, tris = generate_mesh()
    boundary = boundary_nodes(points, tris)
    print("== 源网格（Gmsh 粗网格 + 内点 ±0.06 扰动）==")
    print(f"{len(points)} 节点 {len(tris)} 三角形；边界节点 {len(boundary)}")

    ma_o = triangle_min_angles(points, tris).min(axis=1)
    ar_o = aspect_ratios(points, tris)
    print(f"扰动后: 最差最小角={np.degrees(ma_o.min()):.2f} deg, "
          f"最差长宽比={ar_o.max():.2f}, <20° 单元 {(np.degrees(ma_o) < 20).sum()}")

    pts_lap = laplacian_smooth(points, tris, boundary)
    ma_l = triangle_min_angles(pts_lap, tris).min(axis=1)
    lift = (ma_l.min() - ma_o.min()) / ma_o.min()
    print(f"\n== Laplacian 光顺（20 轮, ω=0.5）==")
    print(f"最差最小角 {np.degrees(ma_o.min()):.2f} → {np.degrees(ma_l.min()):.2f} deg, "
          f"提升 {lift:.1%}（阈值 ≥15%）")
    print(f"低质量单元（<20°）{(np.degrees(ma_o) < 20).sum()} → {(np.degrees(ma_l) < 20).sum()}")

    fixed = np.abs(pts_lap[boundary] - points[boundary]).max()
    print(f"边界节点最大位移 = {fixed:.2e}（应逐点一致 = 0）")

    pts_spr = spring_smooth(points, tris, boundary)
    ar_s = aspect_ratios(pts_spr, tris)
    print(f"\n== 弹簧类比光顺 ==")
    print(f"最差长宽比 {ar_o.max():.2f} → {ar_s.max():.2f}")

    plot_quality_report(points, tris, pts_lap, pts_spr, IMG_DIR / "quality_report.png")
    print(f"\nsaved: quality_report.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
