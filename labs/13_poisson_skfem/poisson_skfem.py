"""2D 泊松方程 scikit-fem 全链：P1/P2 收敛阶、gmsh 非结构网格、P11 接口复用。

对应清单 docs/cae.md 项目 13 的验收标准：
- 制造解（光滑）下 P1 单元 L2 误差收敛阶 ∈[1.8, 2.2]、P2 单元 ∈[2.8, 3.2]
- 同一问题在真实 gmsh 非结构网格上求解且与解析解最大误差 < 均匀网格同量级
- 解场云图 PNG（skfem 网格绘图）
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from skfem import (  # noqa: E402
    Basis,
    BilinearForm,
    ElementTriP1,
    ElementTriP2,
    Functional,
    LinearForm,
    MeshTri,
    asm,
    condense,
    solve,
)
from skfem.helpers import dot, grad  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"
# 复用项目 11 的转换接口（依赖方向固定：P13 → P11）
sys.path.insert(0, str(Path(__file__).parent.parent / "11_meshio_hub"))
from meshio_hub import make_gmsh_mesh, read_physical, to_solver  # noqa: E402

PI = float(np.pi)


def u_exact(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """制造解：u = sin(πx) sin(πy)，边界上恒为 0（齐次 Dirichlet 天然满足）。"""
    return np.sin(PI * x) * np.sin(PI * y)


def f_source(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """-Δu 的解析源项：f = 2π² sin(πx) sin(πy)。"""
    return 2 * PI ** 2 * np.sin(PI * x) * np.sin(PI * y)


def solve_poisson(mesh: MeshTri, order: int = 1):
    """在给定网格上解 -Δu = f（齐次 Dirichlet），返回 (basis, uh)。"""
    element = ElementTriP1() if order == 1 else ElementTriP2()
    basis = Basis(mesh, element)

    @BilinearForm
    def laplace(u, v, _):
        return dot(grad(u), grad(v))

    @LinearForm
    def load(v, w):
        return f_source(w.x[0], w.x[1]) * v

    A = asm(laplace, basis)
    b = asm(load, basis)
    uh = solve(*condense(A, b, D=basis.get_dofs()))
    return basis, uh


def l2_error(basis: Basis, uh: np.ndarray) -> float:
    """L2 范数误差（高精度求积上逐点对照制造解）。"""
    uh_fun = basis.interpolate(uh)

    @Functional
    def err2(w):
        return (u_exact(w.x[0], w.x[1]) - w.w) ** 2

    return float(np.sqrt(err2.assemble(basis, w=uh_fun)))


def convergence(order: int, levels=(2, 3, 4, 5)) -> tuple[list, float]:
    """均匀网格加密收敛实验：返回 ((ndof, err) 列表, log-log 斜率绝对值)。"""
    errs = []
    ndofs = []
    for lv in levels:
        mesh = MeshTri().refined(lv)
        basis, uh = solve_poisson(mesh, order)
        errs.append(l2_error(basis, uh))
        ndofs.append(basis.N)
    # err ~ h^p 而 ndof ~ h^-2：对 h = 1/sqrt(ndof) 拟合才得到真实收敛阶
    hs = 1.0 / np.sqrt(np.array(ndofs, float))
    slope = abs(float(np.polyfit(np.log(hs), np.log(errs), 1)[0]))
    return list(zip(ndofs, errs)), slope


def gmsh_mesh_for_fem(size: float = 0.06) -> MeshTri:
    """gmsh 单位正方形非结构网格，经 P11 的 to_solver 转换后包装成 MeshTri。"""
    msh_path = Path(__file__).parent.parent / "11_meshio_hub" / "output" / "square.msh"
    import gmsh  # 局部导入避免全局状态污染

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("square")
    gmsh.model.occ.addRectangle(0, 0, 0, 1, 1)
    gmsh.model.occ.synchronize()
    gmsh.model.addPhysicalGroup(2, [1], 1, "fluid")
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    f = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(f, "F", f"{size}")
    gmsh.model.mesh.field.setAsBackgroundMesh(f)
    gmsh.model.mesh.generate(2)
    gmsh.option.setNumber("Mesh.SaveAll", 0)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
    msh_path.parent.mkdir(parents=True, exist_ok=True)
    gmsh.write(str(msh_path))
    gmsh.clear()

    back, _ = to_solver(msh_path, OUT_DIR := msh_path.parent / "square.xdmf")
    points, tris = back.points[:, :2], back.cells_dict["triangle"]
    return MeshTri(points.T, tris.T)


def nodal_max_error(basis: Basis, uh: np.ndarray) -> float:
    """节点处最大误差 |u - uh|。"""
    x, y = basis.mesh.p
    return float(np.max(np.abs(u_exact(x, y) - uh)))


def main() -> None:
    print("== P1 收敛实验（均匀网格 refined 2..5）==")
    conv1, s1 = convergence(1)
    for nd, e in conv1:
        print(f"  ndof={nd:>5}  L2 误差={e:.3e}")
    print(f"P1 L2 收敛阶 = {s1:.3f}（期望 ∈[1.8, 2.2]）")

    print("\n== P2 收敛实验 ==")
    conv2, s2 = convergence(2)
    for nd, e in conv2:
        print(f"  ndof={nd:>5}  L2 误差={e:.3e}")
    print(f"P2 L2 收敛阶 = {s2:.3f}（期望 ∈[2.8, 3.2]）")

    print("\n== gmsh 非结构网格（经 P11 to_solver 接口）==")
    mesh_g = gmsh_mesh_for_fem()
    basis_g, uh_g = solve_poisson(mesh_g, order=1)
    err_g = nodal_max_error(basis_g, uh_g)
    mesh_u = MeshTri().refined(4)
    basis_u, uh_u = solve_poisson(mesh_u, order=1)
    err_u = nodal_max_error(basis_u, uh_u)
    print(f"gmsh 非结构 {basis_g.N} 自由度: 节点最大误差={err_g:.3e}")
    print(f"均匀网格   {basis_u.N} 自由度: 节点最大误差={err_u:.3e}")
    print(f"比值（同量级应 <3）= {err_g / err_u:.2f}")

    plot_cloud(basis_g, uh_g, IMG_DIR / "poisson_cloud.png")
    print(f"\nsaved: poisson_cloud.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


def plot_cloud(basis: Basis, uh: np.ndarray, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: F401,E402
    from skfem.visuals.matplotlib import draw, plot

    path.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(6.4, 5.2))
    ax = fig.add_subplot(111)
    plot(basis, uh, ax=ax, colorbar=True, shading="gouraud")
    draw(basis, ax=ax)
    ax.set_title("Poisson solution on gmsh unstructured mesh (P1)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
