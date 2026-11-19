"""插值·积分·形函数工具箱：Lagrange 基函数、Gauss-Legendre 积分、等参映射与 Runge 实验。

对应清单 docs/cae.md 项目 2 的验收标准：
- 1D 7 点 Gauss-Legendre 对 13 次多项式积分误差 <1e-12（2n-1 次精度）
- 2D 3×3 张量积对双 5 次多项式误差 <1e-12
- Lagrange 基函数 unit partition（和恒为 1）与 Kronecker δ 断言
- 等参映射 Jacobian 合法性；Runge 全局 vs 分段插值对比图
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PNG_PATH = Path(__file__).parent / "images" / "runge.png"


# ---------- Lagrange 基函数 ----------

def lagrange_basis(nodes: np.ndarray, x: np.ndarray) -> np.ndarray:
    """在点集 x 处评估全部 n 个 Lagrange 基函数，返回形状 (len(x), n) 的矩阵。

    L_i(x) = Π_{j≠i} (x - x_j) / (x_i - x_j)，是有限元形函数的 1D 原型。
    """
    nodes = np.asarray(nodes, dtype=float)
    x = np.atleast_1d(np.asarray(x, dtype=float))
    n = len(nodes)
    B = np.ones((x.size, n))
    for i in range(n):
        for j in range(n):
            if j != i:
                B[:, i] *= (x - nodes[j]) / (nodes[i] - nodes[j])
    return B


def lagrange_interpolate(nodes: np.ndarray, values: np.ndarray,
                         x: np.ndarray) -> np.ndarray:
    """全局多项式插值：p(x) = Σ f(x_i) L_i(x)。节点多且均匀时即 Runge 灾难现场。"""
    return lagrange_basis(nodes, x) @ values


# ---------- Gauss-Legendre 求积 ----------

def gauss_legendre(n: int) -> tuple[np.ndarray, np.ndarray]:
    """n 点 Gauss-Legendre 节点与权重（区间 [-1,1]，np.polynomial 的标准数值解）。

    核心性质：n 点对 2n-1 次多项式精确——这是"7 点吃下 13 次"的由来。
    """
    return np.polynomial.legendre.leggauss(n)


def integrate_1d(f, a: float, b: float, n: int = 7) -> float:
    """[a,b] 上 n 点 Gauss 积分：仿射映射回 [-1,1] 后加权求和。"""
    nodes, weights = gauss_legendre(n)
    mid, half = 0.5 * (a + b), 0.5 * (b - a)
    return half * float(sum(w * f(mid + half * t) for t, w in zip(nodes, weights)))


def integrate_2d_tensor(f, a: float, b: float, c: float, d: float,
                        n: int = 3) -> float:
    """矩形域 [a,b]×[c,d] 上 n×n 张量积 Gauss 积分：外层权重乘内层权重。"""
    nodes, weights = gauss_legendre(n)
    total = 0.0
    for t, wt in zip(nodes, weights):
        for s, ws in zip(nodes, weights):
            x = 0.5 * (a + b) + 0.5 * (b - a) * t
            y = 0.5 * (c + d) + 0.5 * (d - c) * s
            total += wt * ws * f(x, y)
    return 0.25 * (b - a) * (d - c) * total


def poly_integral(coeffs: np.ndarray, a: float, b: float) -> float:
    """多项式（系数按次数升序）在 [a,b] 上的解析积分，作数值积分的对照真值。"""
    coeffs = np.asarray(coeffs, dtype=float)
    k = np.arange(1, len(coeffs) + 1)
    antideriv = coeffs / k                    # ∫ c_k x^k = c_k x^{k+1}/(k+1)
    F = np.concatenate([[0.0], antideriv])    # 常数项积分为 0
    return float(np.polyval(F[::-1], b) - np.polyval(F[::-1], a))


# ---------- 等参映射 ----------

def _quad_shape_functions(ref: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """双线性四边形形函数 N_i 及其对 (ξ,η) 的导数，角点顺序从 (-1,-1) 逆时针。"""
    xi, eta = ref[:, 0], ref[:, 1]
    N = np.stack([
        (1 - xi) * (1 - eta), (1 + xi) * (1 - eta),
        (1 + xi) * (1 + eta), (1 - xi) * (1 + eta),
    ], axis=1) / 4.0
    dN_dxi = np.stack([
        -(1 - eta), (1 - eta), (1 + eta), -(1 + eta),
    ], axis=1) / 4.0
    dN_deta = np.stack([
        -(1 - xi), -(1 + xi), (1 + xi), (1 - xi),
    ], axis=1) / 4.0
    return N, dN_dxi, dN_deta


def isoparametric_map(corners: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """参考元 [-1,1]² 上的点经双线性等参映射到物理四边形。corners 形状 (4,2)。"""
    N, _, _ = _quad_shape_functions(np.atleast_2d(ref))
    return N @ corners


def isoparametric_detJ(corners: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """等参映射的 Jacobian 行列式（逐点）：面积缩放因子，为负即网格翻转。"""
    corners = np.asarray(corners, dtype=float)
    ref = np.atleast_2d(np.asarray(ref, dtype=float))
    _, dN_dxi, dN_deta = _quad_shape_functions(ref)
    dx = dN_dxi @ corners      # 每行 = (∂x/∂ξ, ∂y/∂ξ)
    dy = dN_deta @ corners     # 每行 = (∂x/∂η, ∂y/∂η)
    return dx[:, 0] * dy[:, 1] - dx[:, 1] * dy[:, 0]


# ---------- Runge 现象实验 ----------

def runge(x: np.ndarray) -> np.ndarray:
    """经典 Runge 函数 1/(1+25x²)，在 [-1,1] 上光滑却惩罚均匀高阶插值。"""
    return 1.0 / (1.0 + 25.0 * x ** 2)


def runge_experiment() -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
    """全局均匀节点插值（阶数升高 → 发散）vs 分段线性插值（加密 → 收敛）。

    返回 (全局结果列表, 分段结果列表)，元素为 (规模, [-1,1] 上最大绝对误差)。
    """
    x_eval = np.linspace(-1.0, 1.0, 2001)
    y_true = runge(x_eval)
    global_res = []
    for n in (5, 9, 13, 17, 21):
        nodes = np.linspace(-1.0, 1.0, n)
        err = np.max(np.abs(lagrange_interpolate(nodes, runge(nodes), x_eval) - y_true))
        global_res.append((n, float(err)))
    piecewise_res = []
    for m in (5, 10, 20, 40, 80):
        nodes = np.linspace(-1.0, 1.0, m + 1)
        err = np.max(np.abs(np.interp(x_eval, nodes, runge(nodes)) - y_true))
        piecewise_res.append((m, float(err)))
    return global_res, piecewise_res


def plot_runge(global_res, piecewise_res, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    g_n = [n for n, _ in global_res]
    g_e = [e for _, e in global_res]
    p_m = [m for m, _ in piecewise_res]
    p_e = [e for _, e in piecewise_res]
    ax.semilogy(g_n, g_e, "o--", label="global Lagrange (uniform nodes)")
    ax.semilogy(p_m, p_e, "s-", label="piecewise linear")
    ax.set_xlabel("nodes / segments")
    ax.set_ylabel("max abs error on [-1,1]")
    ax.set_title("Runge phenomenon: refinement hurts global, helps piecewise")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    print("== Gauss-Legendre 精度实验 ==")
    rng = np.random.default_rng(7)
    c13 = rng.uniform(-2, 2, 14)                       # 随机 13 次多项式
    f13 = np.poly1d(c13[::-1])
    a, b = -1.2, 0.8
    num = integrate_1d(f13, a, b, n=7)
    ana = poly_integral(c13, a, b)
    print(f"1D 7 点对 13 次多项式 [{a},{b}]: 数值={num:.12f} 解析={ana:.12f} 误差={abs(num - ana):.2e}")

    gx = np.array([3.0, -2.0, 1.0, 0.0, -7.0, 2.0])    # 升序系数: 3x^5-2x^4+x^3-7x+2
    hy = np.array([1.0, 0.0, 4.0, 0.0, 0.0, 1.0])      # y^5+4y^2-y+1
    c_, d_ = -0.5, 1.5
    f2 = lambda x, y: np.polyval(gx[::-1], x) * np.polyval(hy[::-1], y)
    num2 = integrate_2d_tensor(f2, a, b, c_, d_, n=3)
    ana2 = poly_integral(gx, a, b) * poly_integral(hy, c_, d_)
    print(f"2D 3×3 张量积对双 5 次多项式: 数值={num2:.12f} 解析={ana2:.12f} 误差={abs(num2 - ana2):.2e}")

    print("\n== Lagrange 基函数性质 ==")
    nodes = np.linspace(-1.0, 1.0, 9)
    xs = np.linspace(-1.0, 1.0, 501)
    B = lagrange_basis(nodes, xs)
    print(f"unit partition 最大偏差 |ΣL_i-1|: {np.max(np.abs(B.sum(axis=1) - 1)):.2e}")
    Bd = lagrange_basis(nodes, nodes)
    delta_dev = float(np.max(np.abs(Bd - np.eye(len(nodes)))))
    print(f"Kronecker δ 最大偏差: {delta_dev:.2e}")

    print("\n== 等参映射 ==")
    rect = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 3.0], [0.0, 3.0]])
    ref = np.array([[-0.5, -0.5], [0.5, 0.5]])
    det = isoparametric_detJ(rect, ref)
    print(f"2×3 矩形四边形 detJ = {det}（解析值 1.5）")
    skew = np.array([[0.0, 0.0], [2.0, 0.1], [1.8, 2.9], [0.1, 3.0]])
    grid = np.array([[x, y] for x in np.linspace(-0.9, 0.9, 5)
                     for y in np.linspace(-0.9, 0.9, 5)])
    det_skew = isoparametric_detJ(skew, grid)
    print(f"非仿射四边形 detJ: min={det_skew.min():.4f} max={det_skew.max():.4f}（全正=合法）")

    print("\n== Runge 现象 ==")
    g_res, p_res = runge_experiment()
    print(f"{'n(全局)':>8}{'max_err':>14}{'':>4}{'m(分段)':>8}{'max_err':>14}")
    for (n, ge), (m, pe) in zip(g_res, p_res):
        print(f"{n:>8}{ge:>14.3e}{'':>4}{m:>8}{pe:>14.3e}")

    plot_runge(g_res, p_res, PNG_PATH)
    print(f"\nsaved: {PNG_PATH.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
