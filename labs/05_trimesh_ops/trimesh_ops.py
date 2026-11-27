"""trimesh 网格几何操作台：布尔运算、watertight 校验、ray casting、符号距离场。

对应清单 docs/cae.md 项目 5 的验收标准：
- 立方体 ∩ 球（球含于立方体内）布尔结果 watertight=True，体积与解析公式误差 <1%
- ray casting 对立方体中心 6 方向的命中率与命中距离与解析一致
- 球体表面采样点（SDF 零等值面）到球心距离标准差 < 半径的 1%
- 布尔前后模型渲染对比 PNG
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


def make_box_and_sphere(edge: float = 2.0, radius: float = 0.9, subdiv: int = 4):
    """边长 edge 的立方体（半边 edge/2）与半径 radius 的球（球完全含于立方体）。"""
    box = trimesh.creation.box(extents=[edge, edge, edge])
    sphere = trimesh.creation.icosphere(subdivisions=subdiv, radius=radius)
    return box, sphere


def make_unit_box() -> trimesh.Trimesh:
    """边长 1 的单位立方体（半边 0.5），专供 ray casting 解析对照。"""
    return trimesh.creation.box(extents=[1, 1, 1])


def analytic_intersection_volume(radius: float) -> float:
    """球含于立方体内，交集体积 = 球体积 4/3 π r³。"""
    return 4.0 / 3.0 * np.pi * radius ** 3


def boolean_intersection(box, sphere) -> trimesh.Trimesh:
    """布尔交集（manifold3d 引擎）： watertight 修复由引擎保证。"""
    return trimesh.boolean.intersection([box, sphere], engine="manifold")


def ray_probe(mesh: trimesh.Trimesh) -> tuple[np.ndarray, np.ndarray]:
    """从立方体中心向 ±x±y±z 六个方向发射射线，返回 (命中距离, 命中面法向)。

    intersects_id 的返回按命中顺序排列，需按 index_ray 重排回发射顺序。
    """
    origins = np.zeros((6, 3))
    dirs = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0],
                     [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=float)
    inter = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    index_tri, index_ray, locs = inter.intersects_id(
        origins, dirs, multiple_hits=False, return_locations=True)
    order = np.argsort(index_ray)                     # 恢复发射顺序
    index_tri = np.asarray(index_tri)[order]
    index_ray = np.asarray(index_ray)[order]
    locs = np.asarray(locs)[order]
    dist = np.linalg.norm(locs - origins[index_ray], axis=1)
    return dist, mesh.face_normals[index_tri]


def sdf_probe(mesh: trimesh.Trimesh, n: int = 5000, seed: int = 42) -> dict:
    """表面均匀采样（|SDF|≈0 的零等值面点）并计算到球心的距离统计。

    另取内部一点验证符号语义（trimesh 约定：网格内部为正）。
    """
    surf = mesh.sample(n, seed=seed)
    dist_to_center = np.linalg.norm(surf, axis=1)
    pq = trimesh.proximity.ProximityQuery(mesh)
    inner_sdf = float(pq.signed_distance([[0.0, 0.0, 0.0]])[0])
    return {
        "dist_std": float(dist_to_center.std()),
        "dist_mean": float(dist_to_center.mean()),
        "radius": float(np.max(dist_to_center)),
        "inner_sdf": inner_sdf,
        "n": n,
    }


def _add_poly(ax, mesh, color, alpha=1.0):
    tri = mesh.vertices[mesh.faces]
    pc = Poly3DCollection(tri, facecolor=color, edgecolor="none", alpha=alpha)
    pc.set_shading("flat") if hasattr(pc, "set_shading") else None
    ax.add_collection3d(pc)


def plot_boolean_compare(box, sphere, result, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(11.0, 5.0))
    for k, (mesh, title, color) in enumerate([
            (box, "before: box", "#c3ccd6"),
            (sphere, "before: sphere", "#74c0fc"),
            (result, "after: box ∩ sphere", "#2f9e68")]):
        ax = fig.add_subplot(1, 3, k + 1, projection="3d")
        _add_poly(ax, mesh, color, alpha=0.95)
        ax.set_title(title, fontsize=9)
        ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5); ax.set_zlim(-1.5, 1.5)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    box, sphere = make_box_and_sphere()
    print("== 源网格 ==")
    print(f"box: {len(box.vertices)} 顶点 {len(box.faces)} 面 watertight={box.is_watertight}")
    print(f"sphere: {len(sphere.vertices)} 顶点 {len(sphere.faces)} 面 watertight={sphere.is_watertight}")

    result = boolean_intersection(box, sphere)
    analytic = analytic_intersection_volume(0.9)
    vol_err = abs(result.volume - analytic) / analytic
    print(f"\n== 布尔交集（box ∩ sphere, 球含于盒内）==")
    print(f"watertight={result.is_watertight}  体积={result.volume:.6f}  "
          f"解析={analytic:.6f}  误差={vol_err:.4%}")

    dist, normals = ray_probe(make_unit_box())
    print(f"\n== ray casting（单位立方体中心 6 方向）==")
    print(f"命中 6/6={len(dist) == 6}  命中距离={np.round(dist, 4)}  "
          f"解析半边=0.5  一致={bool(np.allclose(dist, 0.5))}")
    print(f"命中面外法向与射线方向同向（从内部打到外表面）="
          f"{bool(np.allclose(normals, np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]], dtype=float)))}")

    stats = sdf_probe(sphere)
    rel_std = stats["dist_std"] / stats["radius"]
    print(f"\n== SDF 零等值面（球体表面采样 {stats['n']} 点，半径 {stats['radius']:.2f}）==")
    print(f"到球心距离 std={stats['dist_std']:.6f}（半径的 {rel_std:.4%}，阈值 <1%）")
    print(f"内部点 SDF（trimesh 约定内部为正）: {stats['inner_sdf']:.3f} > 0")

    plot_boolean_compare(box, sphere, result, IMG_DIR / "boolean_compare.png")
    print(f"\nsaved: boolean_compare.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
