"""一维杆系 FEM 手搓：杆单元收敛阶（变截面）+ 梁单元悬臂端部 PL³/3EI 精确性。

对应清单 docs/cae.md 项目 12 的验收标准：
- 5 单元等直悬臂梁端部挠度与解析解 PL³/3EI 误差 <0.1%
- 杆（P1，变截面 EA(x)）网格 5→160 加密时端部位移 log-log 收敛斜率 ∈[1.8, 2.2]
- 位移解 vs 解析解对比曲线图 PNG

教学点：1D 常系数 P1 的节点值是超收敛的（逐点精确），所以收敛实验必须用
变截面 EA(x) 打破它；Euler-Bernoulli 梁单元对节点点载荷天然精确（挠度恰是三次）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


# ---------- 杆单元（P1 轴向） ----------

def assemble_rod(n_elem: int, L: float, EA0: float, q: float):
    """变截面杆 -（EA(x) u')' = q，EA(x)=EA0*(2-x/L)，左端固定。

    每单元把 EA 取单元中点值（单点积分）。返回 (解 u, 节点坐标 x)。
    """
    h = L / n_elem
    x = np.linspace(0.0, L, n_elem + 1)
    k = EA0 * (2 - (x[:-1] + h / 2) / L) / h          # 每单元刚度 EA_mid/h
    # 每单元贡献：对角 k 加到两端节点、非对角 -k 加到两侧
    rows = np.concatenate([np.arange(n_elem), np.arange(1, n_elem + 1),
                           np.arange(n_elem), np.arange(1, n_elem + 1)])
    cols = np.concatenate([np.arange(n_elem), np.arange(1, n_elem + 1),
                           np.arange(1, n_elem + 1), np.arange(n_elem)])
    K = sp.coo_matrix((np.concatenate([k, k, -k, -k]), (rows, cols)),
                      shape=(n_elem + 1, n_elem + 1)).tocsr()
    K = K.tolil()
    K[0, 0] = K[0, 0] * 1e10                           # 消行法固定左端：对角放大
    K = K.tocsr()
    f = np.full(n_elem + 1, q * h)                     # 一致载荷：内点 qh（两侧各半）
    f[0] = f[-1] = q * h / 2
    u = spla.spsolve(K.tocsc(), f)
    return u, x


def rod_exact(x: np.ndarray, L: float, EA0: float, q: float) -> np.ndarray:
    """变截面杆解析解：u(x) = q/EA0 · L² · [t - ln(2/(2-t))]，t=x/L。"""
    t = x / L
    return q / EA0 * L ** 2 * (t - np.log(2.0 / (2.0 - t)))


# ---------- 梁单元（2 节点 4 自由度 Hermite，Euler-Bernoulli） ----------

def beam_solve(n_elem: int, L: float, EI: float, P: float):
    """悬臂梁端部集中力 P：装配 Hermite 梁单元，固定端 w=θ=0。返回 (w, θ, x)。"""
    h = L / n_elem
    Ke = EI / h ** 3 * np.array([
        [12, 6 * h, -12, 6 * h],
        [6 * h, 4 * h * h, -6 * h, 2 * h * h],
        [-12, -6 * h, 12, -6 * h],
        [6 * h, 2 * h * h, -6 * h, 4 * h * h],
    ])
    ndof = 2 * (n_elem + 1)
    K = np.zeros((ndof, ndof))
    for e in range(n_elem):
        dofs = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(dofs, dofs)] += Ke
    F = np.zeros(ndof)
    F[-2] = P                                          # 末端横向力
    free = np.arange(2, ndof)                          # 固定端 w0=θ0=0
    sol = np.zeros(ndof)
    sol[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    w = sol[0::2]
    x = np.linspace(0.0, L, n_elem + 1)
    return w, sol[1::2], x


def beam_tip_analytic(L: float, EI: float, P: float) -> float:
    """Euler-Bernoulli 悬臂梁端部挠度 PL³/3EI。"""
    return P * L ** 3 / (3 * EI)


# ---------- 汇聚实验 ----------

def rod_convergence_slope(sizes=(5, 10, 20, 40, 80, 160),
                          L=1.0, EA0=1.0, q=1.0) -> tuple[list, float]:
    """杆端部位移误差随加密的 log-log 斜率。返回 ((n, err) 列表, 拟合斜率)。"""
    errs = []
    for n in sizes:
        u, x = assemble_rod(n, L, EA0, q)
        exact = rod_exact(x, L, EA0, q)
        errs.append(abs(u[-1] - exact[-1]) / abs(exact[-1]))
    raw = float(np.polyfit(np.log(np.array(sizes, float)),
                           np.log(np.array(errs) + 1e-300), 1)[0])
    return list(zip(sizes, errs)), abs(raw)            # 收敛阶取正值（err~C·n^-p）


# ---------- 可视化 ----------

def plot_report(x_beam, w_beam, w_exact, conv, slope, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    axes[0].plot(x_beam, w_exact, "-", color="#868e96", lw=2,
                 label="analytic  PL³/3EI shape")
    axes[0].plot(x_beam, w_beam, "o", ms=5, color="#e8590c",
                 label="FEM (5 elements)")
    axes[0].set_title("Cantilever beam under tip load")
    axes[0].set_xlabel("x"); axes[0].set_ylabel("deflection w")
    axes[0].legend(); axes[0].grid(alpha=0.3)
    ns = [n for n, _ in conv]
    es = [e for _, e in conv]
    axes[1].loglog(ns, es, "o-", color="#2f9e68", label="tip displacement error")
    ref = es[0] * (np.array(ns) / ns[0]) ** (-2.0)
    axes[1].loglog(ns, ref, "--", color="#868e96", label="O(h²) reference")
    axes[1].set_title(f"Rod convergence (fitted slope={slope:.2f})")
    axes[1].set_xlabel("n elements"); axes[1].set_ylabel("relative error")
    axes[1].legend(); axes[1].grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    L, EI, P = 1.0, 1.0, 1.0
    print("== 梁单元：5 单元悬臂梁端部载荷 ==")
    w, theta, xb = beam_solve(5, L, EI, P)
    exact = beam_tip_analytic(L, EI, P)
    rel = abs(w[-1] - exact) / exact
    print(f"端部挠度 FEM={w[-1]:.12f} 解析={exact:.12f} 相对误差={rel:.2e}（阈值 <0.1%）")

    print("\n== 杆单元：变截面 EA(x) 收敛实验 ==")
    conv, slope = rod_convergence_slope()
    for n, e in conv:
        print(f"  n={n:>3}  端部位移相对误差={e:.3e}")
    print(f"log-log 拟合斜率 = {slope:.3f}（期望 ∈[1.8, 2.2]）")

    w_exact = P * xb ** 2 * (3 * L - xb) / (6 * EI)    # 梁挠度解析形函数
    plot_report(xb, w, w_exact, conv, slope, IMG_DIR / "fem1d_report.png")
    print(f"\nsaved: fem1d_report.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
