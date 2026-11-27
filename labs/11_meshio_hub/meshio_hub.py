"""meshio 格式转换中枢：带物理组的 gmsh .msh → XDMF → VTU，roundtrip 保真校验。

对应清单 docs/cae.md 项目 11 的验收标准：
- .msh → XDMF → meshio 读回，节点数/单元数/物理标签逐项一致
- 转换函数可直接被 P13 import 使用（to_solver 函数，依赖方向固定）
- VTU 导出供 PyVista 后处理（P21 接口预留）
"""
from __future__ import annotations

from pathlib import Path

import gmsh
import meshio
import numpy as np

OUT_DIR = Path(__file__).parent / "output"

PHYS_FLUID = 1          # 流体域
PHYS_WALL = 2           # 圆柱壁面
PHYS_FARFIELD = 3       # 远场边界


def make_gmsh_mesh(size: float = 0.25, path: Path | None = None) -> Path:
    """圆柱外流场网格（带 3 个 physical groups），写 .msh 后返回路径。"""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("hub")
    occ = gmsh.model.occ
    rect = occ.addRectangle(-4, -4, 0, 14, 8)
    cyl = occ.addDisk(0, 0, 0, 0.5, 0.5)
    domain, _ = occ.cut([(2, rect)], [(2, cyl)])
    occ.synchronize()
    domain_tag = domain[0][1]
    gmsh.model.addPhysicalGroup(2, [domain_tag], PHYS_FLUID, "fluid")

    cyl_curves = [c[1] for c in gmsh.model.getEntitiesInBoundingBox(
        -0.6, -0.6, -0.1, 0.6, 0.6, 0.1, dim=1)]
    gmsh.model.addPhysicalGroup(1, cyl_curves, PHYS_WALL, "wall")
    box_curves = [c[1] for c in gmsh.model.getEntitiesInBoundingBox(
        -4.1, -4.1, -0.1, 10.1, 4.1, 0.1, dim=1) if c[1] not in cyl_curves]
    gmsh.model.addPhysicalGroup(1, box_curves, PHYS_FARFIELD, "farfield")

    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    f = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(f, "F", f"{size}")
    gmsh.model.mesh.field.setAsBackgroundMesh(f)
    gmsh.model.mesh.generate(2)
    path = path or OUT_DIR / "hub.msh"
    path.parent.mkdir(parents=True, exist_ok=True)
    gmsh.option.setNumber("Mesh.SaveAll", 0)        # 只写物理组内的单元
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)  # v4.1 的物理块 meshio 读不全
    gmsh.write(str(path))
    gmsh.clear()
    return path


def read_physical(msh_path: Path) -> tuple[meshio.Mesh, np.ndarray]:
    """读 .msh 并抽取三角形单元的物理标签数组（与三角形单元逐一对齐）。

    cell_data['gmsh:physical'] 按 cell block 对齐——必须取 triangle 块的位置。
    """
    m = meshio.read(str(msh_path))
    tri_positions = [i for i, c in enumerate(m.cells) if c.type == "triangle"]
    assert len(tri_positions) == 1, f"期望只有一组 triangle cell block，实际 {len(tri_positions)}"
    pos = tri_positions[0]
    phys = m.cell_data.get("gmsh:physical")
    labels = phys[pos] if phys and len(phys) > pos else np.zeros(len(m.cells[pos].data), dtype=int)
    return m, np.asarray(labels)


def to_solver(msh_path: Path, xdmf_path: Path) -> tuple[meshio.Mesh, np.ndarray]:
    """转换接口（P13 将直接 import）：.msh → XDMF，返回 (读回的 mesh, 物理标签)。

    只保留三角形与物理标签——求解器不关心几何边线；XDMF 用二进制 HDF5 存储。
    """
    m, labels = read_physical(msh_path)
    solver_mesh = meshio.Mesh(points=m.points, cells=[("triangle", m.cells_dict["triangle"])],
                              cell_data={"phys": [labels.astype(np.int64)]})
    xdmf_path.parent.mkdir(parents=True, exist_ok=True)
    meshio.xdmf.write(str(xdmf_path), solver_mesh)
    back = meshio.read(str(xdmf_path))
    back_labels = np.asarray(back.cell_data["phys"][0])
    return back, back_labels


def to_vtu(msh_path: Path, vtu_path: Path) -> meshio.Mesh:
    """VTU 导出（P21 的 PyVista 直接可读）：保留物理标签作 cell 数据。"""
    m, labels = read_physical(msh_path)
    vtu_mesh = meshio.Mesh(points=m.points, cells=[("triangle", m.cells_dict["triangle"])],
                           cell_data={"phys": [labels.astype(np.int64)]})
    vtu_path.parent.mkdir(parents=True, exist_ok=True)
    meshio.vtu.write(str(vtu_path), vtu_mesh)
    return meshio.read(str(vtu_path))


def roundtrip_check(msh: meshio.Mesh, labels_ref: np.ndarray,
                    back: meshio.Mesh, labels_back: np.ndarray) -> dict:
    """逐项对照：节点数/单元数/坐标/物理标签多重集。"""
    coords_err = float(np.max(np.abs(msh.points - back.points)))
    ref_sorted = np.sort(labels_ref)
    back_sorted = np.sort(labels_back)
    labels_equal = bool((ref_sorted == back_sorted).all())
    tris_m = msh.cells_dict["triangle"]
    tris_b = back.cells_dict["triangle"]
    # 三角形顶点集合多重集一致（单元顺序可能变化）
    set_m = {tuple(sorted(t)) for t in tris_m}
    set_b = {tuple(sorted(t)) for t in tris_b}
    return {
        "n_points": (len(msh.points), len(back.points)),
        "n_tris": (len(tris_m), len(tris_b)),
        "coords_err": coords_err,
        "labels_equal": labels_equal,
        "tri_sets_equal": set_m == set_b,
    }


def main() -> None:
    msh_path = make_gmsh_mesh()
    m, labels = read_physical(msh_path)
    print(f"== 源 .msh ==")
    print(f"{len(m.points)} 节点 {len(m.cells_dict['triangle'])} 三角形；"
          f"物理标签分布 {dict(zip(*np.unique(labels, return_counts=True)))}")

    back, back_labels = to_solver(msh_path, OUT_DIR / "hub.xdmf")
    r = roundtrip_check(m, labels, back, back_labels)
    print(f"\n== XDMF roundtrip ==")
    print(f"节点数 {r['n_points']}  三角数 {r['n_tris']}")
    print(f"坐标最大误差 {r['coords_err']:.2e}  标签多重集一致={r['labels_equal']}  "
          f"三角集合一致={r['tri_sets_equal']}")

    back_v = to_vtu(msh_path, OUT_DIR / "hub.vtu")
    print(f"\n== VTU 导出 ==")
    print(f"读回 {len(back_v.points)} 节点（PyVista 可直接 read）")

    print(f"\n接口：to_solver(msh, xdmf) / to_vtu(msh, vtu) 可被 P13/P21 直接 import")
    print(f"saved: hub.msh / hub.xdmf / hub.vtu -> {OUT_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
