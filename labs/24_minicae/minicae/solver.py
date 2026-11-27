"""求解阶段：scikit-fem 平面应力线弹性悬臂梁（P14 同一问题与口径）。"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from skfem import (Basis, BilinearForm, ElementTriP1, ElementTriP2,
                   ElementVector, FacetBasis, LinearForm, asm, condense, solve)
from skfem.helpers import ddot, sym_grad


@dataclass
class SolveResult:
    basis: Basis
    uh: np.ndarray
    tip_deflection: float
    von_mises_nodal: np.ndarray        # P1 顶点投影（渲染用）
    disp_nodal: np.ndarray             # (n,3) 顶点位移（渲染用，z 补零）


def stress_matrix(E: float, nu: float) -> np.ndarray:
    """平面应力弹性阵（P14 同式）。"""
    return E / (1 - nu ** 2) * np.array([
        [1, nu, 0],
        [nu, 1, 0],
        [0, 0, (1 - nu) / 2],
    ])


def _stress_tensor(D: np.ndarray):
    """本构映射 σ = D·ε（平面应力）：sx=D00εx+D01εy，sy=D10εx+D11εy，
    txy=D22·(εxy+εyx)。"""
    def tensor(eps):
        sx = D[0, 0] * eps[0, 0] + D[0, 1] * eps[1, 1]
        sy = D[1, 0] * eps[0, 0] + D[1, 1] * eps[1, 1]
        txy = D[2, 2] * (eps[0, 1] + eps[1, 0])
        return np.stack([[sx, txy], [txy, sy]])
    return tensor


def solve_elasticity(mesh, E: float, nu: float, P: float,
                     length: float, height: float) -> SolveResult:
    """左端固支，右缘均布剪切载荷（合力 P）——与 P14 同一边界与载荷。"""
    basis = Basis(mesh, ElementVector(ElementTriP2()))
    D = stress_matrix(E, nu)
    st = _stress_tensor(D)

    @BilinearForm
    def stiff(u, v, _):
        return ddot(sym_grad(u), st(sym_grad(v)))

    @LinearForm
    def tip_load(v, w):
        return -P / height * v[1]                       # 右缘均匀剪切，合力 P

    A = asm(stiff, basis)
    right = mesh.facets_satisfying(lambda x: x[0] > length - 1e-9)
    fb = FacetBasis(mesh, basis.elem, facets=right)
    b = asm(tip_load, fb)
    left = mesh.facets_satisfying(lambda x: x[0] < 1e-9)
    uh = solve(*condense(A, b, D=basis.get_dofs(facets=left)))

    _, iy = basis.split_indices()
    right_dofs = basis.get_dofs(facets=right).all()
    on_right = np.isin(iy, right_dofs)
    w_tip = float(np.mean(uh[iy][on_right]))            # P14 同口径：右缘 uy 均值

    disp = np.stack([uh[basis.nodal_dofs[0]], uh[basis.nodal_dofs[1]],
                     np.zeros(mesh.p.shape[1])], axis=1)
    von_mises = von_mises_p1(basis, uh, D)
    return SolveResult(basis, uh, abs(w_tip), von_mises, disp)


def von_mises_p1(basis, uh: np.ndarray, D: np.ndarray) -> np.ndarray:
    """von Mises 应力投影到 P1 顶点（渲染分辨率；P14 原版投到 P2）。"""
    mesh = basis.mesh
    vb = Basis(mesh, basis.elem, intorder=3)
    eps = sym_grad(vb.interpolate(uh))
    sx = D[0, 0] * eps[0, 0] + D[0, 1] * eps[1, 1]
    sy = D[1, 0] * eps[0, 0] + D[1, 1] * eps[1, 1]
    txy = D[2, 2] * (eps[0, 1] + eps[1, 0])
    vm_q = np.sqrt(sx ** 2 - sx * sy + sy ** 2 + 3 * txy ** 2)

    sb = Basis(mesh, ElementTriP1(), intorder=3)

    @BilinearForm
    def mass(u, v, _):
        return u * v

    @LinearForm
    def weighted(v, w):
        return w.vmq * v

    import scipy.sparse.linalg as spla
    M = asm(mass, sb).tocsr()
    f = asm(weighted, sb, vmq=vm_q)
    return spla.spsolve(M.tocsc(), f)
