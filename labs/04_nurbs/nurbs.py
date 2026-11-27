"""B 样条与 NURBS 引擎：Cox-de Boor 递推、张量积曲面、有理化圆弧。

对应清单 docs/cae.md 项目 4 的验收标准：
- 自实现 Cox-de Boor 曲线与 scipy.interpolate.BSpline 在 500 个采样点误差 <1e-12
- NURBS 全圆（二次有理、权因子 1/√2 交替）采样半径误差 <1e-10
- 张量积曲面与 scipy.interpolate.NdBSpline 对照 <1e-12；四角与控制网格角点重合 ≤1e-12
- 基函数形状、NURBS 圆弧、张量积曲面（含控制网格线框）三张 PNG
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401,E402

IMG_DIR = Path(__file__).parent / "images"


# ---------- Cox-de Boor ----------

def cox_de_boor(knots: np.ndarray, degree: int, u: np.ndarray) -> np.ndarray:
    """Cox-de Boor 递推：返回全部基函数在 u 处的值，形状 (len(u), n_basis)。

    0 次基函数是节点区间的指示函数；p 次由两个 (p-1) 次线性组合而来：
    N_{i,p}(u) = (u-t_i)/(t_{i+p}-t_i) * N_{i,p-1} + (t_{i+p+1}-u)/(t_{i+p+1}-t_{i+1}) * N_{i+1,p-1}
    区间长度为 0（重复节点）时该项按 0 处理，避免除零。
    """
    u = np.atleast_1d(np.asarray(u, dtype=float))
    m = u.size
    n_knots = len(knots)
    N = np.zeros((m, n_knots - 1))
    for i in range(n_knots - 1):                       # 0 次：半开区间 [t_i, t_{i+1})
        N[:, i] = ((u >= knots[i]) & (u < knots[i + 1])).astype(float)
    at_end = u == knots[-1]                            # u=t_max 约定：归入最后一个
    if at_end.any():                                   # 非零长度区间，保证 clamped 端值为 1
        last_nz = np.nonzero(np.diff(knots) > 0)[0][-1]
        N[np.flatnonzero(at_end), last_nz] = 1.0
    for p in range(1, degree + 1):
        cols = n_knots - 1 - p
        newN = np.zeros((m, cols))
        for i in range(cols):
            dl = knots[i + p] - knots[i]
            dr = knots[i + p + 1] - knots[i + 1]
            term_l = ((u - knots[i]) / dl) * N[:, i] if dl > 0 else 0.0
            term_r = ((knots[i + p + 1] - u) / dr) * N[:, i + 1] if dr > 0 else 0.0
            newN[:, i] = term_l + term_r
        N = newN
    return N


def bspline_curve(control: np.ndarray, knots: np.ndarray, degree: int,
                  u: np.ndarray) -> np.ndarray:
    """B 样条曲线：c(u) = Σ N_i(u) P_i。control 形状 (n, dim)。"""
    N = cox_de_boor(knots, degree, u)
    return N @ control


def bspline_surface(ctrl_grid: np.ndarray, knots_u: np.ndarray, knots_v: np.ndarray,
                    degree: tuple[int, int], U: np.ndarray, V: np.ndarray) -> np.ndarray:
    """张量积曲面 S(u,v) = Σ_i Σ_j Nu_i(u) Nv_j(v) P_ij。返回 (len(U), len(V), dim)。"""
    Nu = cox_de_boor(knots_u, degree[0], U)
    Nv = cox_de_boor(knots_v, degree[1], V)
    return np.einsum("ai,bj,ijc->abc", Nu, Nv, ctrl_grid)


def nurbs_circle(n_samples: int = 400) -> tuple[np.ndarray, np.ndarray]:
    """二次有理 B 样条拼出的整圆：4 段 90° 圆弧，权因子 1 与 1/√2 交替。

    返回 (采样点 (n,2), 控制点 (9,2))。半径恒为 1，是有理基函数的标志性能力。
    """
    s2 = 1.0 / np.sqrt(2.0)
    control = np.array([
        [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [-1.0, 1.0],
        [-1.0, 0.0], [-1.0, -1.0], [0.0, -1.0], [1.0, -1.0],
    ])
    control = np.vstack([control, control[:1]])        # 9 个控制点闭合回起点
    weights = np.array([1.0, s2, 1.0, s2, 1.0, s2, 1.0, s2, 1.0])
    knots = np.array([0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4], dtype=float)
    u = np.linspace(0.0, 4.0, n_samples)
    N = cox_de_boor(knots, 2, u)                       # (n, 9)
    numer = (N * weights) @ control                    # Σ w_i N_i P_i
    denom = (N * weights).sum(axis=1, keepdims=True)   # Σ w_i N_i
    return numer / denom, control


# ---------- 可视化 ----------

def plot_basis(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    knots = np.array([0, 0, 0, 0, 0.5, 1, 1, 1, 1], dtype=float)
    u = np.linspace(0, 1, 400)
    N = cox_de_boor(knots, 3, u)
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    for i in range(N.shape[1]):
        ax.plot(u, N[:, i], label=f"N_{i},3")
    ax.set_title("Cubic B-spline basis functions (clamped, one interior knot)")
    ax.set_xlabel("u")
    ax.legend(ncol=2, fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_circle(points: np.ndarray, control: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.6, 5.6))
    ctrl_closed = np.vstack([control, control[:1]])
    ax.plot(ctrl_closed[:, 0], ctrl_closed[:, 1], "o--", color="#e8590c",
            ms=5, label="control polygon")
    ax.plot(points[:, 0], points[:, 1], "-", color="#2f9e68", lw=2, label="NURBS circle")
    ax.set_title("Rational quadratic NURBS circle (r=1)")
    ax.set_aspect("equal")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_surface(ctrl_grid: np.ndarray, knots_u: np.ndarray, knots_v: np.ndarray,
                 degree: tuple[int, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    U = np.linspace(0, 1, 30)
    V = np.linspace(0, 1, 30)
    S = bspline_surface(ctrl_grid, knots_u, knots_v, degree, U, V)
    fig = plt.figure(figsize=(7.0, 5.4))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot_wireframe(S[:, :, 0], S[:, :, 1], S[:, :, 2],
                      color="#2f9e68", lw=0.6, label="surface")
    cpts = ctrl_grid.reshape(-1, 3)
    ax.scatter(cpts[:, 0], cpts[:, 1], cpts[:, 2], color="#e8590c", s=18,
               label="control points")
    for i in range(ctrl_grid.shape[0]):                # 控制网格行线框
        ax.plot(ctrl_grid[i, :, 0], ctrl_grid[i, :, 1], ctrl_grid[i, :, 2],
                "--", color="#e8590c", lw=0.7)
    for j in range(ctrl_grid.shape[1]):                # 控制网格列线框
        ax.plot(ctrl_grid[:, j, 0], ctrl_grid[:, j, 1], ctrl_grid[:, j, 2],
                "--", color="#e8590c", lw=0.7)
    ax.set_title("Tensor-product B-spline surface (4x4 grid, deg 2x2)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------- 演示 ----------

def demo_curve_setup(n_interior: int = 3, seed: int = 5):
    """随机 clamped 三次曲线：两端重复度 4，内部随机节点。"""
    rng = np.random.default_rng(seed)
    inner = np.sort(rng.uniform(0.15, 0.85, n_interior))
    knots = np.concatenate([np.zeros(4), inner, np.ones(4)])
    control = rng.uniform(-2, 2, (4 + n_interior, 3))
    return knots, control


def demo_surface_setup(seed: int = 9):
    """4×4 控制网格（deg 2×2，u/v 各一个内节点 0.5）。"""
    rng = np.random.default_rng(seed)
    xs, ys = np.meshgrid(np.linspace(-2, 2, 4), np.linspace(-2, 2, 4))
    zs = 0.4 * np.sin(np.pi * xs / 4) * np.cos(np.pi * ys / 4) * 3
    ctrl_grid = np.stack([xs, ys, zs], axis=-1)
    knots = np.array([0, 0, 0, 0.5, 1, 1, 1], dtype=float)
    return ctrl_grid, knots, knots, (2, 2)


def main() -> None:
    from scipy.interpolate import BSpline, NdBSpline

    print("== Cox-de Boor 对照 scipy.interpolate.BSpline ==")
    knots, control = demo_curve_setup()
    degree = 3
    u = np.linspace(knots[degree], knots[-degree - 1], 500)
    mine = bspline_curve(control, knots, degree, u)
    ref = BSpline(knots, control, degree)(u)
    err_curve = float(np.max(np.abs(mine - ref)))
    N_mine = cox_de_boor(knots, degree, u)
    N_ref = BSpline.design_matrix(u, knots, degree).toarray()
    err_basis = float(np.max(np.abs(N_mine - N_ref)))
    print(f"随机 3 次 clamped 曲线（1 组内节点×3）: 500 点最大误差 = {err_curve:.2e}")
    print(f"基函数矩阵对照 design_matrix: 最大误差 = {err_basis:.2e}")

    print("\n== NURBS 全圆（二次有理化）==")
    pts, ctrl = nurbs_circle(400)
    radius_err = float(np.max(np.abs(np.linalg.norm(pts, axis=1) - 1.0)))
    print(f"400 采样点半径误差 max = {radius_err:.2e}（解析圆 r=1）")

    print("\n== 张量积曲面对照 scipy.interpolate.NdBSpline ==")
    ctrl_grid, ku, kv, deg = demo_surface_setup()
    U = np.linspace(0, 1, 40)
    V = np.linspace(0, 1, 40)
    mine_s = bspline_surface(ctrl_grid, ku, kv, deg, U, V)
    UU, VV = np.meshgrid(U, V, indexing="ij")
    ref_s = NdBSpline((ku, kv), ctrl_grid, deg)(
        np.stack([UU, VV], axis=-1).reshape(-1, 2)
    ).reshape(len(U), len(V), 3)
    err_s = float(np.max(np.abs(mine_s - ref_s)))
    corners = np.array([[0, 0], [0, -1], [-1, 0], [-1, -1]])
    corner_err = max(
        float(np.max(np.abs(bspline_surface(ctrl_grid, ku, kv, deg,
                                            np.array([0.0 if c[0] == 0 else 1.0]),
                                            np.array([0.0 if c[1] == 0 else 1.0]))[0, 0]
                            - ctrl_grid[c[0], c[1]])))
        for c in corners
    )
    print(f"40×40 采样点最大误差 = {err_s:.2e}")
    print(f"四角与控制网格角点重合误差 = {corner_err:.2e}")

    plot_basis(IMG_DIR / "basis.png")
    plot_circle(pts, ctrl, IMG_DIR / "circle.png")
    plot_surface(ctrl_grid, ku, kv, deg, IMG_DIR / "surface.png")
    print(f"\nsaved: basis.png / circle.png / surface.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
