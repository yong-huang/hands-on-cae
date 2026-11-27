"""项目 11 验收断言：XDMF roundtrip 逐项一致、VTU 可读、接口可被 import。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from meshio_hub import (  # noqa: E402
    OUT_DIR,
    make_gmsh_mesh,
    read_physical,
    roundtrip_check,
    to_solver,
    to_vtu,
)


def test_xdmf_roundtrip():
    """验收 1：.msh → XDMF → 读回，节点/单元/坐标/物理标签逐项一致。"""
    msh_path = make_gmsh_mesh()
    m, labels = read_physical(msh_path)
    back, back_labels = to_solver(msh_path, OUT_DIR / "test_hub.xdmf")
    r = roundtrip_check(m, labels, back, back_labels)
    assert r["n_points"][0] == r["n_points"][1], "节点数不一致"
    assert r["n_tris"][0] == r["n_tris"][1], "三角数不一致"
    assert r["coords_err"] == 0.0, f"坐标误差 {r['coords_err']:.2e} 非 0（XDMF double 应逐位）"
    assert r["labels_equal"], "物理标签多重集不一致"
    assert r["tri_sets_equal"], "三角形顶点集合不一致"


def test_labels_three_groups():
    """验收 1 补充：三角形全为 fluid(1)；.msh 线单元含 wall(2)/farfield(3) 两组。"""
    msh_path = make_gmsh_mesh()
    m, labels = read_physical(msh_path)
    assert (labels == 1).all(), "三角形（流体域）应全为标签 1"
    line_phys = []
    for i, c in enumerate(m.cells):
        if c.type == "line":
            line_phys.append(m.cell_data["gmsh:physical"][i])
    uniq = set(np.unique(np.concatenate(line_phys)).tolist())
    assert {2, 3} <= uniq, f"边界物理组缺失：{uniq}"


def test_vtu_readable():
    """验收 2：VTU 导出后 meshio 读回节点数一致且带 phys 数据。"""
    msh_path = make_gmsh_mesh()
    m, _ = read_physical(msh_path)
    back = to_vtu(msh_path, OUT_DIR / "test_hub.vtu")
    assert len(back.points) == len(m.points)
    assert "phys" in back.cell_data, "VTU 应带 phys cell 数据"


def test_solver_interface_importable():
    """验收 3：to_solver 是模块级函数、依赖方向固定（不反向依赖求解器）。"""
    import inspect

    import meshio_hub
    src = inspect.getsource(meshio_hub)
    assert callable(meshio_hub.to_solver)
    assert "import skfem" not in src and "from skfem" not in src, \
        "转换中枢不得依赖求解器库（依赖方向：P13 → P11）"
