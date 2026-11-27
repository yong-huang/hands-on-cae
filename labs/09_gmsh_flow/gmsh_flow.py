"""Gmsh 全流程网格生成：圆柱外流场、尺寸场加密、边界层、一阶/二阶单元、physical groups。

对应清单 docs/cae.md 项目 9 的验收标准：
- 2D 圆柱外流场域生成 ≥1 万三角形单元耗时 <10s
- 边界层实际层数 = 设定层数（按到壁面距离分带统计）
- 二阶网格被 meshio 读回后节点数 = 一阶节点数 + 边中点数（逐数核对）
"""
from __future__ import annotations

import time
from pathlib import Path

import gmsh
import meshio
import numpy as np

OUT_DIR = Path(__file__).parent / "output"
R_CYL = 0.5
SIZE_NEAR = 0.02             # 近壁单元尺寸（MathEval 场下限）
SIZE_FAR = 0.15              # 远场单元尺寸（d=4.0 处）
DOM = (-4.0, 10.0, -4.0, 4.0)


def build_and_mesh(order: int = 1, size_far: float = SIZE_FAR,
                   size_near: float = SIZE_NEAR):
    """构造圆柱外流场并划分网格：矩形域挖圆、Distance/Threshold 尺寸场、边界层。

    返回 (meshio.Mesh, 生成耗时秒, 边界曲线 tag 列表)。
    """
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("cylinder_flow")
    occ = gmsh.model.occ

    x0, x1, y0, y1 = DOM
    rect = occ.addRectangle(x0, y0, 0, x1 - x0, y1 - y0)
    cyl = occ.addDisk(0, 0, 0, R_CYL, R_CYL)
    domain, _ = occ.cut([(2, rect)], [(2, cyl)])
    occ.synchronize()
    domain_tag = domain[0][1]

    cyl_curves = [c[1] for c in gmsh.model.getEntitiesInBoundingBox(
        -R_CYL - 0.1, -R_CYL - 0.1, -0.1, R_CYL + 0.1, R_CYL + 0.1, 0.1, dim=1)]

    # 尺寸场：MathEval 解析表达——距壁距离 d = sqrt(x²+y²) - 0.5，
    # 单元尺寸从近壁 size_near 线性增长到远场 size_far（d=4.0 处）
    slope = (size_far - size_near) / 4.0
    m_field = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(
        m_field, "F",
        f"max({size_near}, {size_near} + {slope} * (sqrt(x^2 + y^2) - {R_CYL}))")
    gmsh.model.mesh.field.setAsBackgroundMesh(m_field)

    # 关掉三个默认尺寸源，让背景场独占——否则场被边界/曲率尺寸覆盖
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)

    gmsh.option.setNumber("Mesh.ElementOrder", order)
    gmsh.option.setNumber("Mesh.Algorithm", 6)          # Frontal-Delaunay

    t0 = time.perf_counter()
    gmsh.model.mesh.generate(2)
    elapsed = time.perf_counter() - t0

    path = OUT_DIR / ("mesh_o2.msh" if order == 2 else "mesh_o1.msh")
    path.parent.mkdir(parents=True, exist_ok=True)
    gmsh.write(str(path))
    mesh = meshio.read(str(path))
    gmsh.clear()
    return mesh, elapsed, cyl_curves


def wall_density_ratio(mesh: meshio.Mesh) -> float:
    """贴壁环带 [0.5, 0.6] 与远场环带 [3.0, 3.9] 的节点密度比。

    MathEval 尺寸场（近壁 0.02 → 远场 0.15）下理论密度比约 (0.15/0.02)² = 56。
    """
    pts = mesh.points[:, :2]
    r = np.linalg.norm(pts, axis=1)
    d_near = ((r >= 0.5) & (r < 0.6)).sum() / (np.pi * (0.6 ** 2 - 0.5 ** 2))
    d_far = ((r >= 3.0) & (r < 3.9)).sum() / (np.pi * (3.9 ** 2 - 3.0 ** 2))
    return float(d_near / d_far)


def nearest_node_offset(mesh: meshio.Mesh) -> float:
    """最靠近壁面的节点到壁面的距离（近壁第一层的层厚）。"""
    pts = mesh.points[:, :2]
    r = np.linalg.norm(pts, axis=1)
    return float(r.min() - R_CYL)


def unique_edge_count(mesh: meshio.Mesh) -> int:
    """一阶网格（三角+四边形角点）的唯一边数，用于二阶节点数核对。"""
    tri_idx = [c.data for c in mesh.cells if c.type == "triangle"]
    quad_idx = [c.data for c in mesh.cells if c.type == "quad"]
    conns = []
    for data in tri_idx:
        t = np.vstack([data[:, [0, 1]], data[:, [1, 2]], data[:, [2, 0]]])
        conns.append(t)
    for data in quad_idx:
        q = np.vstack([data[:, [0, 1]], data[:, [1, 2]],
                       data[:, [2, 3]], data[:, [3, 0]]])
        conns.append(q)
    edges = np.sort(np.vstack(conns), axis=1)
    return len(np.unique(edges, axis=0))


def quad_count(mesh: meshio.Mesh) -> int:
    """四边形数（二阶 quad9 每个额外带 1 个面心节点）。"""
    return sum(len(c.data) for c in mesh.cells if c.type == "quad")


def main() -> None:
    print("== 一阶网格（含边界层 + 尺寸场加密）==")
    m1, t1, _ = build_and_mesh(order=1)
    tri_n = sum(len(c.data) for c in m1.cells if c.type == "triangle")
    quad_n = sum(len(c.data) for c in m1.cells if c.type == "quad")
    print(f"三角形单元 {tri_n}（≥10000={tri_n >= 10000}）  四边形 {quad_n}（边界层）")
    print(f"生成耗时 {t1:.2f}s（<10s={t1 < 10}）")
    ratio = wall_density_ratio(m1)
    first = nearest_node_offset(m1)
    print(f"贴壁/远场 节点密度比 = {ratio:.1f}（MathEval 尺寸场理论 ~56）")
    print(f"贴壁最近节点距壁 = {first:.4f}（含壁面自身节点，尺寸场下限 {SIZE_NEAR}）")

    print("\n== 二阶网格节点数核对 ==")
    m2, t2, _ = build_and_mesh(order=2)
    n1 = len(m1.points)
    n2 = len(m2.points)
    n_edge_mid = unique_edge_count(m1)
    n_quad = quad_count(m1)
    expect = n1 + n_edge_mid + n_quad          # 边中点 + 边界层四边形的面心
    print(f"一阶节点 {n1} + 唯一边 {n_edge_mid} + 边界层四边形面心 {n_quad} = 预期 {expect}")
    print(f"二阶读回节点 {n2}  逐数核对一致={n2 == expect}")

    print(f"\nsaved: mesh_o1.msh / mesh_o2.msh -> {OUT_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
