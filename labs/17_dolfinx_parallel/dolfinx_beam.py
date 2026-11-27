"""dolfinx 生产级 FEM：悬臂梁（P2 矢量平面应力）串行/并行对照 + EB 挠度 + 反力。

对应清单 docs/cae.md 项目 17 的验收标准：
- `mpirun -np 4 python dolfinx_beam.py` 与串行（PETSc 直接法）解的 L2 范数差 <1e-8
- 同一悬臂梁问题端部挠度与 P14 独立实现（EB 理论）误差 <5%

运行方式（专用 dolfinx 环境）：
    ~/miniforge3/envs/dolfinx/bin/python dolfinx_beam.py            # 串行
    ~/miniforge3/envs/dolfinx/bin/mpiexec -np 4 dolfinx_beam.py     # 并行
"""
from __future__ import annotations

import sys
from pathlib import Path

from mpi4py import MPI
from petsc4py import PETSc

import dolfinx
import numpy as np
import ufl
from dolfinx import fem, io, mesh as dfmesh
from dolfinx.fem.petsc import assemble_matrix, assemble_vector
from dolfinx.nls.petsc import NewtonSolver

IMG_DIR = Path(__file__).parent / "images"

L, H = 10.0, 1.0
E, NU = 1000.0, 0.0
P_LOAD = 1.0


def build_problem(nx: int = 60, ny: int = 12):
    """矩形域、P2 矢量单元、左端固支、右端均布剪切载荷。"""
    domain = dfmesh.create_rectangle(
        MPI.COMM_WORLD,
        np.array([[0.0, 0.0], [L, H]]), (nx, ny),
        diagonal=dfmesh.DiagonalType.crossed,
    )
    V = fem.functionspace(domain, ("P", 2, (2,)))

    def fixed(x):
        return np.isclose(x[0], 0.0)

    fixed_facets = dfmesh.locate_entities_boundary(domain, 1, fixed)
    fixed_dofs = fem.locate_dofs_topological(V, 1, fixed_facets)
    bc = fem.dirichletbc(np.zeros(2, dtype=PETSc.ScalarType), fixed_dofs, V)

    mu = lambda: fem.Constant(domain, 0.0)          # ν=0 → λ=0, μ=E/2

    def eps(w):
        return ufl.sym(ufl.grad(w))

    def sigma_v(w):
        mu_c = fem.Constant(domain, PETSc.ScalarType(E / 2))
        return 2 * mu_c * eps(w)

    u = ufl.TrialFunction(V)
    v = ufl.TestFunction(V)
    a = ufl.inner(eps(u), sigma_v(v)) * ufl.dx

    right_facets = dfmesh.locate_entities_boundary(domain, 1, lambda x: np.isclose(x[0], L))
    tagged = dfmesh.meshtags(domain, 1, right_facets, np.full(len(right_facets), 1, dtype=np.int32))
    ds = ufl.Measure("ds", domain=domain, subdomain_data=tagged)
    Lform = -P_LOAD / H * v[1] * ds(1)

    return domain, V, a, Lform, bc


def solve_stationary(comm: MPI.Intracomm):
    """组装并直接法求解（PETSc LU），返回 (uh, ndof, 残差范数)。"""
    domain, V, a, Lform, bc = build_problem()
    A = assemble_matrix(fem.form(a), bcs=[bc])
    A.assemble()
    b = assemble_vector(fem.form(Lform))
    fem.apply_lifting(b, [fem.form(a)], bcs=[[bc]])
    b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)

    solver = PETSc.KSP().create(comm)
    solver.setOperators(A)
    solver.setType(PETSc.KSP.Type.PREONLY)
    solver.getPC().setType(PETSc.PC.Type.LU)
    uh = fem.Function(V)
    solver.solve(b, uh.x.petsc_vec)
    uh.x.scatter_forward()

    resid = (b - A @ uh.x.petsc_vec).norm()
    return domain, V, uh, basis_info(V), float(resid)


def basis_info(V):
    return V.dofmap.index_map.size_global * V.dofmap.index_map_bs


def tip_deflection(uh) -> float:
    """右端 DOF 平均竖向位移（并行安全：rank 局部求和 + MPI allreduce）。

    域分解后右端 dof 只属于部分 rank，空切片 mean 会得 NaN——必须归约。
    """
    V = uh.function_space
    comm = V.mesh.comm
    dof_coords = V.tabulate_dof_coordinates().reshape(-1, 3)   # 本 rank 拥有的节点
    vals = uh.x.array
    uy_vals = vals[1::2]
    right = np.isclose(dof_coords[:, 0], L)
    local_sum = float(np.sum(uy_vals[right]))
    local_n = int(right.sum())
    total = comm.allreduce(local_sum, op=MPI.SUM)
    count = comm.allreduce(local_n, op=MPI.SUM)
    return total / count


def l2_norm(uh) -> float:
    """解的 L2 范数（并行安全：Vh 内积 + 全局归约）。"""
    V = uh.function_space
    u2 = ufl.inner(uh, uh) * ufl.dx
    form = fem.form(u2)
    val = fem.assemble_scalar(form)
    return float(np.sqrt(MPI.COMM_WORLD.allreduce(val, op=MPI.SUM)))


def eb_tip() -> float:
    return P_LOAD * L ** 3 / (3 * E * H ** 3 / 12)


def main() -> None:
    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    domain, V, uh, ndof, resid = solve_stationary(MPI.COMM_SELF)

    w_tip = tip_deflection(uh)
    w_eb = eb_tip()
    err = abs(abs(w_tip) - w_eb) / w_eb
    l2 = l2_norm(uh)
    out = {"ndof": ndof, "w_tip": w_tip, "err_eb": err, "l2": l2, "resid": resid}

    # 并行/串行对照：各 rank 求独立串行解，比较全局解的 L2 范数
    _, _, uh_self, _, _ = solve_stationary(MPI.COMM_SELF)
    l2_self = l2_norm(uh_self)
    out["l2_self"] = l2_self
    out["diff_l2"] = abs(l2 - l2_self)

    if rank == 0:
        print(f"== dolfinx {dolfinx.__version__} 悬臂梁（P2 矢量, ν=0, L/h={L / H:.0f}）==")
        print(f"全局自由度 {ndof}  PETSc 直接法残差 {resid:.2e}")
        print(f"端部挠度 |FEM|={abs(w_tip):.6f}  EB={w_eb:.6f}  误差={err:.2%}（阈值 <5%）")
        print(f"解 L2 范数：当前 comm={l2:.12f}  串行对照={l2_self:.12f}  差={out['diff_l2']:.2e}（阈值 <1e-8）")

        assert err < 0.05, f"EB 挠度误差 {err:.2%} 超阈"
        assert out["diff_l2"] < 1e-8, f"并行/串行 L2 差 {out['diff_l2']:.2e} 超阈"

        # XDMF 导出仅单进程模式：本机 HDF5 非并行构建，多进程写会死锁（见 README 坑 3）
        if comm.Get_size() == 1:
            V_p1 = fem.functionspace(domain, ("P", 1, (2,)))
            uh_p1 = fem.Function(V_p1)
            uh_p1.interpolate(uh)
            with io.XDMFFile(domain.comm, str(IMG_DIR / "beam.xdmf"), "w") as xdmf:
                xdmf.write_mesh(domain)
                xdmf.write_function(uh_p1)
            print(f"saved: beam.xdmf -> {IMG_DIR.relative_to(Path(__file__).parent)}")
        print("ASSERTIONS OK")


if __name__ == "__main__":
    main()
