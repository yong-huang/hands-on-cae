"""稀疏线性求解工作台：CG / GMRES 与 Jacobi / ILU 预条件的对比实验。

对应清单 docs/cae.md 项目 1 的验收标准：
- 2D 五点 Laplacian（45×45 网格，N=2025 未知数）上 CG+ILU ≤300 次迭代达 ‖r‖/‖b‖<1e-8
- ILU 迭代数 < 无预条件 CG 的 1/8
- GMRES 在随机非对称阵（2000×2000，对角占优）上达残差 <1e-8
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无显示环境也可出图
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402

TOL = 1e-8
GRID = 45          # 网格每边内点数，未知数 N = 45*45 = 2025
ASYM_SIZE = 2000   # GMRES 用的非对称矩阵规模
PNG_PATH = Path(__file__).parent / "images" / "convergence.png"


def build_laplacian_2d(n: int = GRID) -> tuple[sp.csr_matrix, np.ndarray]:
    """构造 2D 五点 Laplacian 离散（diag=4, off=-1，对称正定）与相容右端项。

    返回 (A, b)：b = A @ x_true，x_true 取定种子的随机场。
    右端必须激发所有特征模态——若取光滑特征函数（如 sin(πx)sin(πy)），
    CG 一步收敛，预条件对比实验就失真了。
    """
    rng = np.random.default_rng(42)
    x_true = rng.random(n * n)

    e = np.ones(n)
    e1 = e[:-1]                                                 # 非主对角线长 n-1
    T1 = sp.diags([-e1, 4 * e, -e1], [-1, 0, 1], format="dia")  # 一维三对角块
    T_off = sp.diags([-e1, -e1], [-1, 1], format="dia")         # 纵向耦合
    I = sp.identity(n, format="dia")
    A = (sp.kron(I, T1) + sp.kron(T_off, I)).tocsr()
    return A, A @ x_true


def cg(A: sp.csr_matrix, b: np.ndarray, M=None,
       tol: float = TOL, maxiter: int = 5000) -> tuple[np.ndarray, list[float]]:
    """从零实现共轭梯度法（只依赖矩阵向量乘 A@v），返回 (解, 相对残差历史)。

    M 为预条件子（LinearOperator，近似 A 的逆作用）。迭代公式：
    p_{k+1} = z_{k+1} + (rz_{k+1}/rz_k) * p_k，其中 z = M^{-1} r。
    """
    x = np.zeros_like(b)
    r = b - A @ x
    bnorm = np.linalg.norm(b)
    z = r if M is None else M @ r
    p = z.copy()
    rz = float(r @ z)
    hist = [np.linalg.norm(r) / bnorm]
    for _ in range(maxiter):
        Ap = A @ p
        alpha = rz / float(p @ Ap)
        x += alpha * p
        r -= alpha * Ap
        hist.append(np.linalg.norm(r) / bnorm)
        if hist[-1] < tol:
            break
        z = r if M is None else M @ r
        rz_next = float(r @ z)
        p = z + (rz_next / rz) * p
        rz = rz_next
    return x, hist


def make_jacobi(A: sp.csr_matrix) -> spla.LinearOperator:
    """Jacobi 预条件：M^{-1} 取对角倒数。对角恒定时它退化成常数缩放。"""
    d = np.abs(A.diagonal())
    return spla.LinearOperator(A.shape, matvec=lambda v: v / d)


def make_ilu(A: sp.csr_matrix, drop_tol: float = 5e-3,
             fill_factor: float = 10.0) -> spla.LinearOperator:
    """ILU 预条件：不完全 LU 分解（spilu），M^{-1}v 用三角方程组回代近似 A^{-1}v。

    三个对称模式选项缺一不可：permc_spec="MMD_AT_PLUS_A"（按 A+Aᵀ 稀疏模式
    排序）+ SymmetricMode（只做对角主元）+ DiagPivotThresh=0。默认 spilu 会
    做带列重排的非对称分解，产出的 M⁻¹ 不对称，直接配 CG 会发散（实测残差
    1.0 → 4.5）。
    """
    ilu = spla.spilu(A.tocsc(), drop_tol=drop_tol, fill_factor=fill_factor,
                     permc_spec="MMD_AT_PLUS_A",
                     options={"SymmetricMode": True, "DiagPivotThresh": 0.0})
    return spla.LinearOperator(A.shape, matvec=ilu.solve)


@dataclass
class Result:
    name: str
    iters: int
    resid: float
    seconds: float
    hist: list[float]


def solve_and_time(name: str, A, b, M=None) -> Result:
    t0 = time.perf_counter()
    _, hist = cg(A, b, M=M)
    return Result(name, len(hist) - 1, hist[-1],
                  time.perf_counter() - t0, hist)


def build_asymmetric(m: int = ASYM_SIZE, density: float = 0.01,
                     seed: int = 42) -> tuple[sp.csr_matrix, np.ndarray]:
    """随机非对称稀疏阵 + 对角占优（保证 GMRES 可解），返回 (A, b)。"""
    rng = np.random.default_rng(seed)
    R = sp.random(m, m, density=density, format="csr", random_state=rng)
    A = (R + sp.diags(np.abs(R).sum(axis=1).A1 + 1.0)).tocsr()
    return A, A @ rng.random(m)


def run_gmres(A, b) -> tuple[list[float], float, int]:
    """scipy GMRES（重启 100），callback 收集相对残差历史。返回 (历史, 终残差, info)。"""
    hist: list[float] = []
    x, info = spla.gmres(A, b, restart=100, rtol=TOL, maxiter=50,
                         callback=lambda rk: hist.append(float(rk)),
                         callback_type="pr_norm")
    final = float(np.linalg.norm(A @ x - b) / np.linalg.norm(b))
    return hist, final, info


def plot_curves(results: list[Result], gmres_hist: list[float], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    styles = ["-", "--", "-."]   # plain 与 Jacobi 历史完全重合，用虚实区分
    for r, ls in zip(results, styles):
        ax.semilogy(r.hist, ls=ls, label=f"CG {r.name} ({r.iters} it)")
    ax.semilogy(gmres_hist, label="GMRES asymmetric")
    ax.set_xlabel("iteration")
    ax.set_ylabel("relative residual ||r||/||b||")
    ax.set_title(f"Solver workbench: 2D Laplacian N={GRID * GRID}, tol={TOL:g}")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    A, b = build_laplacian_2d()
    results = [
        solve_and_time("plain", A, b),
        solve_and_time("Jacobi", A, b, make_jacobi(A)),
        solve_and_time("ILU", A, b, make_ilu(A)),
    ]
    print(f"== CG 预条件对比（2D 五点 Laplacian N={A.shape[0]}, tol={TOL:g}）==")
    print(f"{'solver':<12}{'iters':>8}{'final rel.resid':>18}{'time':>10}")
    for r in results:
        print(f"{r.name:<12}{r.iters:>8}{r.resid:>18.2e}{r.seconds:>9.2f}s")

    A2, b2 = build_asymmetric()
    t0 = time.perf_counter()
    ghist, gres, ginfo = run_gmres(A2, b2)
    gdt = time.perf_counter() - t0
    print(f"\n== GMRES（随机非对称 {ASYM_SIZE}x{ASYM_SIZE} 对角占优, restart=100）==")
    print(f"{'solver':<12}{'iters':>8}{'final rel.resid':>18}{'time':>10}{'info':>6}")
    print(f"{'GMRES':<12}{len(ghist):>8}{gres:>18.2e}{gdt:>9.2f}s{ginfo:>6}")

    plot_curves(results, ghist, PNG_PATH)
    print(f"\nsaved: {PNG_PATH.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
