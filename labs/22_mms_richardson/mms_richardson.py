"""MMS 收敛验证与 Richardson 外推：制造解 + log-log 拟合 + GCI 报告。

对应清单 docs/cae.md 项目 22 的验收标准：
- 三套网格 log-log 拟合斜率 ∈ [1.8, 2.2]（P1 元 L2 收敛阶 2）
- Richardson 外推极限值与解析解误差 <1%
- GCI（网格收敛指数）报告表格输出

方法：制造解 u_exact = sin(πx)sin(πy)（边界自然为零）→ f = -∇²u = 2π²·u_exact。
scikit-fem P1 元在三套均匀加密网格上解 -∇²u = f：
1. L2 误差 → log-log 拟合斜率（观测收敛阶）
2. 中心探针点 u(0.5,0.5) → 三点 Richardson 外推极限 + GCI（Roache Fs=1.25）
复用项目 13 的求解入口（solve_poisson / l2_error）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from skfem import MeshTri  # noqa: E402

LABS = Path(__file__).resolve().parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(LABS / "13_poisson_skfem"))          # noqa: E402
from poisson_skfem import l2_error, solve_poisson, u_exact  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

REFINE = 2.0                                                # 加密比 r
FS = 1.25                                                   # Roache 安全因子


def center_value(basis, uh: np.ndarray) -> float:
    """中心探针点 (0.5, 0.5) 的解值（张量网格必有此顶点 dof）。"""
    nd = basis.nodal_dofs[0]                                # P1 标量 nodal dof
    locs = basis.mesh.p                                     # (2, n_points)
    k = np.argmin((locs[0] - 0.5) ** 2 + (locs[1] - 0.5) ** 2)
    return float(uh[nd[k]])


def run_family(n_list: tuple[int, ...] = (16, 32, 64)) -> list[dict]:
    """三套网格求解，返回每档 {n, h, ndof, u_c, err_l2} 记录。"""
    rows = []
    for n in n_list:
        mesh = MeshTri.init_tensor(np.linspace(0.0, 1.0, n + 1),
                                   np.linspace(0.0, 1.0, n + 1))
        basis, uh = solve_poisson(mesh, order=1)
        rows.append({
            "n": n,
            "h": 1.0 / n,
            "ndof": basis.N,
            "u_c": center_value(basis, uh),
            "err_l2": l2_error(basis, uh),
            "err_probe": abs(center_value(basis, uh) - u_exact(0.5, 0.5)),
        })
        print(f"n={n:>3}²  ndof={basis.N:>5}  u(0.5,0.5)={rows[-1]['u_c']:.8f}  "
              f"L2={rows[-1]['err_l2']:.3e}  probe={rows[-1]['err_probe']:.3e}")
    return rows


def fit_slope(rows: list[dict]) -> float:
    """log-log 最小二乘拟合斜率（观测收敛阶）。"""
    x = np.log([r["h"] for r in rows])
    y = np.log([r["err_l2"] for r in rows])
    slope, intercept = np.polyfit(x, y, 1)
    slope = float(slope)
    print(f"\nlog-log 拟合：slope = {slope:.3f}（P1 元 L2 理论阶 2）")
    print(f"逐档观测阶：")
    for i in range(1, len(rows)):
        p_i = np.log(rows[i - 1]["err_l2"] / rows[i]["err_l2"]) / np.log(REFINE)
        print(f"  {rows[i-1]['n']}²→{rows[i]['n']}²: {p_i:.3f}")
    return slope


def richardson(rows: list[dict]) -> dict:
    """三点 Richardson 外推：p 由相邻差分比反解，极限值 φ_ext。

    φ_ext = u_fine + (u_fine − u_medium)/(r^p − 1)
    """
    u1, u2, u3 = (r["u_c"] for r in rows)
    ratio = abs((u1 - u2) / (u2 - u3))
    p = float(np.log(ratio) / np.log(REFINE))
    phi_ext = u3 + (u3 - u2) / (REFINE ** p - 1.0)
    exact = float(u_exact(0.5, 0.5))
    err = abs(phi_ext - exact) / abs(exact)
    print(f"\nRichardson 外推（探针点 u(0.5,0.5)，解析值 {exact:.8f}）：")
    print(f"  相邻差分比 = {ratio:.3f} → 观测阶 p = {p:.3f}")
    print(f"  外推极限 φ_ext = {phi_ext:.8f}，相对解析解误差 = {err:.3%}（阈值 <1%）")
    return {"p": p, "phi_ext": phi_ext, "exact": exact, "err": err}


def gci_report(rows: list[dict], p: float) -> list[dict]:
    """GCI 报告：GCI_fine = Fs·|u_coarse−u_fine|/((r^p−1)·|u_fine|)。"""
    table = []
    print(f"\nGCI 报告（Fs={FS}，r={REFINE:.0f}，p={p:.3f}）：")
    print(f"{'网格':>8} | {'ndof':>6} | {'u(0.5,0.5)':>12} | "
          f"{'|err|':>10} | {'GCI_fine(%)':>11}")
    print("-" * 62)
    for i, r in enumerate(rows):
        if i + 1 < len(rows):
            u_coarse, u_fine = r["u_c"], rows[i + 1]["u_c"]
            gci = FS * abs(u_coarse - u_fine) / (
                (REFINE ** p - 1.0) * abs(u_fine)) * 100.0
        else:
            gci = float("nan")                              # 最细档无下一档
        r["gci"] = gci
        table.append(r)
        err = abs(r["u_c"] - float(u_exact(0.5, 0.5)))
        gci_str = f"{gci:.4f}" if np.isfinite(gci) else "—"
        print(f"{r['n']:>6}² | {r['ndof']:>6} | {r['u_c']:>12.8f} | "
              f"{err:>10.3e} | {gci_str:>11}")
    print("-" * 62)
    print("解读：GCI 给出'细网格解距渐近值还有多远'的误差带估计，")
    print("随加密单调下降即在渐近收敛区间内。")
    return table


def plot(rows: list[dict], slope: float, rich: dict) -> None:
    """双面板：log-log 收敛拟合 + Richardson 外推趋势线。"""
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.0))
    hs = np.array([r["h"] for r in rows])
    errs = np.array([r["err_l2"] for r in rows])

    axes[0].loglog(hs, errs, "o-", label="L2 error")
    xs = np.array([hs.min(), hs.max()])
    axes[0].loglog(xs, np.exp(np.log(errs[-1])
                   + slope * (np.log(xs) - np.log(hs[-1]))),
                   "--", label=f"fit slope={slope:.2f}")
    axes[0].set_xlabel("h")
    axes[0].set_ylabel("L2 error")
    axes[0].set_title("MMS convergence (P1, sin(πx)sin(πy))")
    axes[0].grid(True, which="both", alpha=0.3)
    axes[0].legend()

    p = rich["p"]
    u = np.array([r["u_c"] for r in rows])
    xq = hs ** p                                             # h^p 趋势坐标
    coef = np.polyfit(xq, u, 1)
    xline = np.linspace(0.0, xq.max() * 1.15, 50)
    axes[1].plot(xq, u, "o", label="u(0.5,0.5) per mesh")
    axes[1].plot(xline, np.polyval(coef, xline), "--",
                 label=f"trend (p={p:.2f})")
    axes[1].axhline(rich["exact"], color="k", lw=1, label="exact")
    axes[1].plot(0.0, rich["phi_ext"], "r*", ms=14,
                 label=f"Richardson limit={rich['phi_ext']:.6f}")
    axes[1].set_xlabel("h^p")
    axes[1].set_ylabel("u(0.5,0.5)")
    axes[1].set_title("Richardson extrapolation to h→0")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(IMG_DIR / "mms_richardson.png", dpi=150)
    plt.close(fig)
    print("\nsaved: mms_richardson.png")


def main() -> tuple[list[dict], float, dict]:
    IMG_DIR.mkdir(exist_ok=True)
    rows = run_family()
    slope = fit_slope(rows)
    rich = richardson(rows)
    gci_report(rows, rich["p"])
    plot(rows, slope, rich)
    return rows, slope, rich


if __name__ == "__main__":
    main()
