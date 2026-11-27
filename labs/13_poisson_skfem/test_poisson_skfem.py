"""项目 13 验收断言：P1/P2 收敛阶、gmsh 非结构网格、云图产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from poisson_skfem import (  # noqa: E402
    IMG_DIR,
    convergence,
    gmsh_mesh_for_fem,
    nodal_max_error,
    solve_poisson,
)


def test_p1_convergence_order():
    """验收 1a：P1 单元 L2 误差收敛阶 ∈[1.8, 2.2]（按自由度度量）。"""
    conv, slope = convergence(1)
    assert 1.8 <= slope <= 2.2, f"P1 收敛阶 {slope:.3f} 超阈"
    errs = [e for _, e in conv]
    assert all(errs[i + 1] < errs[i] for i in range(len(errs) - 1)), "误差未单调下降"


def test_p2_convergence_order():
    """验收 1b：P2 单元 L2 误差收敛阶 ∈[2.8, 3.2]。"""
    conv, slope = convergence(2)
    assert 2.8 <= slope <= 3.2, f"P2 收敛阶 {slope:.3f} 超阈"


def test_gmsh_unstructured_accuracy():
    """验收 2：gmsh 非结构网格节点最大误差 < 均匀网格同量级（比值 <3）。"""
    mesh_g = gmsh_mesh_for_fem()
    basis_g, uh_g = solve_poisson(mesh_g, order=1)
    err_g = nodal_max_error(basis_g, uh_g)
    mesh_u = __import__("skfem").MeshTri().refined(4)
    basis_u, uh_u = solve_poisson(mesh_u, order=1)
    err_u = nodal_max_error(basis_u, uh_u)
    ratio = err_g / err_u
    assert ratio < 3.0, f"非结构/均匀误差比 {ratio:.2f} 超同量级"


def test_visuals_exist():
    """验收 3：解场云图 PNG 存在且 >10KB（由 demo run 生成）。"""
    p = IMG_DIR / "poisson_cloud.png"
    assert p.exists(), "poisson_cloud.png 不存在（先运行 ./poisson_skfem.sh run）"
    assert p.stat().st_size > 10_000, f"仅 {p.stat().st_size} 字节，疑似空白"
