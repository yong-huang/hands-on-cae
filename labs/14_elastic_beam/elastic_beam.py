"""线弹性悬臂梁与 von Mises：平面应力矢量弱形式、端部挠度对照 EB 理论、反力平衡。

对应清单 docs/cae.md 项目 14 的验收标准：
- 细长悬臂梁（L/h=10）端部挠度与欧拉-伯努利理论 PL³/3EI 误差 <5%
- 固定端反力合力与外载荷平衡（残差 <1%）
- 位移云图与 von Mises 云图 PNG 输出

实现选择：P2 矢量单元（P1 三角形剪切锁死严重）；ν=0 消除泊松增刚，
使 EB 对照在数学上干净（平面应力退化为一维梁行为）。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from skfem import (  # noqa: E402
    Basis,
    BilinearForm,
    ElementVector,
    ElementTriP2,
    FacetBasis,
    LinearForm,
    MeshTri,
    asm,
    condense,
    solve,
)
from skfem.helpers import ddot, sym_grad  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

L, H = 10.0, 1.0
E, NU = 1000.0, 0.0          # ν=0：平面应力退化为 EB 假设
P_LOAD = 1.0                 # 端部总横向载荷（剪切分布）


def stress_matrix() -> np.ndarray:
    """平面应力本构 D（3 分量：σx, σy, τxy）。ν=0 → 对角化。"""
    return E / (1 - NU ** 2) * np.array([
        [1.0, NU, 0.0],
        [NU, 1.0, 0.0],
        [0.0, 0.0, (1 - NU) / 2],
    ])


def stress_tensor(ev: np.ndarray, D: np.ndarray) -> np.ndarray:
    """平面应力张量本构：ev 为 sym_grad 的 (2,2,...) 应变张量，返回应力张量。"""
    sx = D[0, 0] * ev[0, 0] + D[0, 1] * ev[1, 1]
    sy = D[1, 0] * ev[0, 0] + D[1, 1] * ev[1, 1]
    txy = D[2, 2] * (ev[0, 1] + ev[1, 0])              # D[2,2] = G，γ=2εxy
    return np.stack([[sx, txy], [txy, sy]])


def solve_beam(n_x: int = 40, n_y: int = 8):
    """悬臂梁：左端固支，右端均布剪切载荷（合力 P）。返回 (basis, uh, mesh)。"""
    mesh = MeshTri.init_tensor(np.linspace(0, L, n_x + 1),
                               np.linspace(0, H, n_y + 1))
    basis = Basis(mesh, ElementVector(ElementTriP2()))
    D = stress_matrix()

    @BilinearForm
    def stiff(u, v, _):
        eps_v = sym_grad(v)
        return ddot(sym_grad(u), stress_tensor(eps_v, D))

    @LinearForm
    def tip_load(v, w):
        return -P_LOAD / H * v[1]                          # 右边缘均匀剪切

    A = asm(stiff, basis)
    right = mesh.facets_satisfying(lambda x: x[0] > L - 1e-9)
    fb = FacetBasis(mesh, basis.elem, facets=right)
    b = asm(tip_load, fb)
    left = mesh.facets_satisfying(lambda x: x[0] < 1e-9)
    uh = solve(*condense(A, b, D=basis.get_dofs(facets=left)))
    return basis, uh, mesh


def tip_deflection(basis: Basis, uh: np.ndarray) -> float:
    """端部挠度：最右列自由 DOF 的平均竖向位移。"""
    _, iy = basis.split_indices()                      # 分量自由度索引
    x_uy = basis.doflocs[0, iy]                        # 竖向 DOF 自己的 x 坐标
    right = x_uy > L - 1e-9
    return float(np.mean(uh[iy][right]))


def reaction_residual(basis: Basis, uh: np.ndarray) -> float:
    """固定端竖向反力合力与外载荷的相对残差（幅值口径，符号约定无关）。"""
    A, b = _rebuild(basis)
    r = A @ uh - b
    left = basis.mesh.facets_satisfying(lambda x: x[0] < 1e-9)
    fixed = basis.get_dofs(facets=left).all()
    _, iy = basis.split_indices()
    iy_fixed = np.intersect1d(iy, fixed)
    return float(abs(abs(r[iy_fixed].sum()) - P_LOAD) / P_LOAD)


def _rebuild(basis: Basis):
    D = stress_matrix()

    @BilinearForm
    def stiff(u, v, _):
        eps_v = sym_grad(v)
        return ddot(sym_grad(u), stress_tensor(eps_v, D))

    @LinearForm
    def tip_load(v, w):
        return -P_LOAD / H * v[1]

    A = asm(stiff, basis)
    right = basis.mesh.facets_satisfying(lambda x: x[0] > L - 1e-9)
    fb = FacetBasis(basis.mesh, basis.elem, facets=right)
    return A, asm(tip_load, fb)


def von_mises_at_ip(basis: Basis, uh: np.ndarray, order: int = 3) -> np.ndarray:
    """积分点上的 von Mises 应力（数值对照用）。"""
    ib = Basis(basis.mesh, basis.elem, intorder=order)
    eps = sym_grad(ib.interpolate(uh))                 # (2,2,nqp) 应变张量
    sx = eps[0, 0]
    sy = eps[1, 1]
    txy = eps[0, 1] + eps[1, 0]                        # 工程剪应变 γ
    vm_strain = np.sqrt(sx ** 2 - sx * sy + sy ** 2 + 3 * txy ** 2)
    return E * vm_strain                               # ν=0 时各分量 σ=E·ε


def project_von_mises(basis: Basis, uh: np.ndarray) -> np.ndarray:
    """von Mises 应力 L2 投影到 P2 节点（供云图绘制）。

    应变在同阶矢量积分基上求值（求积点顺序与标量基逐元一致）。
    """
    vb3 = Basis(basis.mesh, basis.elem, intorder=3)
    eps = sym_grad(vb3.interpolate(uh))
    sx = E * eps[0, 0]
    sy = E * eps[1, 1]
    txy = E * (eps[0, 1] + eps[1, 0])
    vm_q = np.sqrt(sx ** 2 - sx * sy + sy ** 2 + 3 * txy ** 2)

    sb3 = Basis(basis.mesh, ElementTriP2(), intorder=3)

    @BilinearForm
    def mass(u, v, _):
        return u * v

    @LinearForm
    def weighted(v, w):
        return w.vmq * v

    M = asm(mass, sb3).tocsr()
    f = asm(weighted, sb3, vmq=vm_q)
    import scipy.sparse.linalg as spla
    return spla.spsolve(M.tocsc(), f)


def main() -> None:
    basis, uh, mesh = solve_beam()
    w_tip = abs(tip_deflection(basis, uh))
    w_eb = P_LOAD * L ** 3 / (3 * E * H ** 3 / 12)     # I = h³/12（单位深）
    err = abs(w_tip - w_eb) / w_eb
    print("== 线弹性悬臂梁（P2 矢量单元, ν=0, L/h=10）==")
    print(f"{basis.N} 自由度")
    print(f"端部挠度 |FEM|={w_tip:.6f}  EB 理论 PL³/3EI={w_eb:.6f}  误差={err:.2%}（阈值 <5%）")

    resid = reaction_residual(basis, uh)
    print(f"固定端竖向反力合力 vs 载荷 P 的残差 = {resid:.3%}（阈值 <1%）")

    ix, iy = basis.split_indices()
    umag = np.sqrt(uh[ix] ** 2 + uh[iy] ** 2)
    vm = von_mises_at_ip(basis, uh)
    print(f"位移幅值范围 [{umag.min():.4f}, {umag.max():.4f}]（固定端 0，端部最大）")
    print(f"von Mises 最大 {vm.max():.1f}（应出现在固定端上下表面）")

    plot_clouds(basis, uh, vm, IMG_DIR / "elastic_clouds.png")
    print(f"\nsaved: elastic_clouds.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


def plot_clouds(basis: Basis, uh: np.ndarray, vm: np.ndarray, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from skfem.visuals.matplotlib import draw, plot

    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 3.2))
    ix, iy = basis.split_indices()
    umag = np.sqrt(uh[ix] ** 2 + uh[iy] ** 2)          # 标量分量 DOF 上取值
    sbasis = Basis(basis.mesh, ElementTriP2())
    plot(sbasis, umag, ax=axes[0], colorbar=True, shading="gouraud")
    draw(basis.mesh, ax=axes[0])
    axes[0].set_title("|u| displacement magnitude")
    vm_nodal = project_von_mises(basis, uh)
    plot(sbasis, vm_nodal, ax=axes[1], colorbar=True, shading="gouraud")
    draw(basis.mesh, ax=axes[1])
    axes[1].set_title("von Mises stress (L2 projected)")
    axes[1].set_title("von Mises stress (integration points)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
