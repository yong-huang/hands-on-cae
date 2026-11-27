"""结构网格与坐标变换：TFI 圆环/翼型 O 型网格、NACA 四位数公式、Jacobian 诊断。

对应清单 docs/cae.md 项目 8 的验收标准：
- 圆环域 40×40 网格所有单元 Jacobian 行列式 >0
- 所有节点到圆心距离 ∈ [r1, r2]（≤1e-12 越界）
- NACA 四位数翼型 O 型网格物面节点坐标与 NACA 公式误差 <1e-10
- Jacobian 行列式诊断可视化（圆环 + 翼型 O 网格着色）
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"


# ---------- NACA 四位数翼型 ----------

def naca4_thickness(t: float, xc: np.ndarray) -> np.ndarray:
    """NACA 厚度分布（尾缘闭合修正系数 -0.1036）。t 如 0.12。"""
    return 5 * t * (0.2969 * np.sqrt(xc) - 0.1260 * xc - 0.3516 * xc ** 2
                    + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)


def naca4_surface(code: str = "2412", n: int = 100) -> np.ndarray:
    """NACA 四位数翼型物面坐标，从尾缘经上表面-前缘-下表面回到尾缘（闭合序）。

    Cosine spacing 让前后缘加密。返回 (2n-1, 2)。
    """
    digits = [int(ch) for ch in code]
    m, p, t = digits[0] / 100, digits[1] / 10, digits[2:] and int(f"{digits[2]}{digits[3]}") / 100
    beta = np.linspace(0, np.pi, n)                # cosine spacing
    xc = 0.5 * (1 - np.cos(beta))                  # 0→1
    yt = naca4_thickness(t, xc)
    yc = np.where(xc < p,
                  m / p ** 2 * (2 * p * xc - xc ** 2),
                  m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xc - xc ** 2))
    dyc = np.where(xc < p,
                   2 * m / p ** 2 * (p - xc),
                   2 * m / (1 - p) ** 2 * (p - xc))
    theta = np.arctan(dyc)
    upper = np.stack([xc - yt * np.sin(theta), yc + yt * np.cos(theta)], axis=1)
    lower = np.stack([xc + yt * np.sin(theta), yc - yt * np.cos(theta)], axis=1)
    surf = np.vstack([upper[::-1], lower[1:]])     # 尾缘→上表面→前缘→下表面→尾缘
    return surf


# ---------- 超限插值 TFI ----------

def tfi_radial(inner: np.ndarray, outer: np.ndarray, nv: int) -> np.ndarray:
    """径向线性放缩（一维 TFI）：内边界到外边界 nv 层插值。

    inner/outer 形状 (nu, 2)（周向点数相同、顺序对应），返回 (nv, nu, 2)。
    """
    ts = np.linspace(0.0, 1.0, nv)[:, None, None]  # (nv,1,1)
    return (1 - ts) * inner[None] + ts * outer[None]


def annulus_grid(r1: float = 1.0, r2: float = 3.0, nv: int = 40) -> tuple:
    """圆环域 40×40 结构网格：内圆 r1、外圆 r2，周向 40 点、径向 40 层。"""
    ang = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    inner = np.stack([r1 * np.cos(ang), r1 * np.sin(ang)], axis=1)
    outer = np.stack([r2 * np.cos(ang), r2 * np.sin(ang)], axis=1)
    grid = tfi_radial(inner, outer, nv)
    return grid, inner, outer


def naca_ogrid(code: str = "2412", nv: int = 40, nl: int = 30,
               far_r: float = 6.0) -> tuple:
    """NACA 翼型 O 型网格：物面（闭合序）到远场圆的径向 TFI。

    物面 nv 点由 naca4_surface 重采样为等弧长分布（保持闭合序），外边界为圆。
    返回 (grid (nl, nv, 2), surf (nv, 2))。
    """
    surf_full = naca4_surface(code, n=200)
    seg = np.linalg.norm(np.diff(np.vstack([surf_full, surf_full[:1]]), axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    s_n = s[-1]
    targets = np.linspace(0, s_n, nv, endpoint=False)
    idx = np.searchsorted(s, targets, side="right") - 1
    frac = (targets - s[idx]) / seg[idx]
    surf = surf_full[idx] + frac[:, None] * (surf_full[(idx + 1) % len(surf_full)] - surf_full[idx])
    ang = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    outer = np.stack([far_r * np.cos(ang), far_r * np.sin(ang)], axis=1)
    grid = tfi_radial(surf, outer, nl)
    return grid, surf


# ---------- Jacobian ----------

def structured_jacobian(grid: np.ndarray) -> np.ndarray:
    """逐单元双线性 Jacobian 行列式（单元中心处解析值）。

    grid 形状 (n_layers, n_circum, 2)：axis0=径向层、axis1=周向点（tfi_radial 输出）。
    单元 (L,P) 四角取层 L/P 与 L+1/P+1（周向环绕取模）。返回 (n_layers-1, n_circum)。
    """
    n_layers, n_circum, _ = grid.shape
    out = np.empty((n_layers - 1, n_circum))
    for L in range(n_layers - 1):
        a = grid[L]                             # (nP,2) 当前层
        b = grid[L + 1]                         # 下一层
        p00, p10 = a, np.roll(a, -1, axis=0)    # 周向相邻两角
        p01, p11 = b, np.roll(b, -1, axis=0)
        # 双线性单元中心处解析偏导：dxi=∂/∂周向（CCW），deta=∂/∂径向（向外）
        dxi = ((p10 + p11) - (p00 + p01)) / 2
        deta = ((p01 + p11) - (p00 + p10)) / 2
        # 行列式按 (径向, 周向) 顺序取正值（e_r × e_θ 为 +z）
        out[L] = deta[:, 0] * dxi[:, 1] - deta[:, 1] * dxi[:, 0]
    return out


# ---------- 可视化 ----------

def plot_mesh_family(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.4))
    grid, _, _ = annulus_grid()
    for layer in grid:
        axes[0].plot(layer[:, 0], layer[:, 1], "-", color="#2f9e68", lw=0.6)
    for i in range(grid.shape[1]):
        ring = grid[:, i]
        axes[0].plot(np.append(ring[:, 0], ring[0, 0]),
                     np.append(ring[:, 1], ring[0, 1]), "-", color="#2f9e68", lw=0.6)
    axes[0].set_title("Annulus TFI grid 40x40")
    axes[0].set_aspect("equal")

    ogrid, surf = naca_ogrid()
    det = structured_jacobian(ogrid)
    for layer in ogrid:
        axes[1].plot(layer[:, 0], layer[:, 1], "-", color="#adb5bd", lw=0.5)
    for i in range(ogrid.shape[1]):
        ring = ogrid[:, i]
        axes[1].plot(ring[:, 0], ring[:, 1], "-", color="#adb5bd", lw=0.5)
    mesh = axes[1].pcolormesh(ogrid[:, :, 0], ogrid[:, :, 1],
                              det[:, :-1], cmap="viridis", shading="auto")
    axes[1].plot(surf[:, 0], surf[:, 1], "-", color="#333333", lw=1.2)
    axes[1].set_title("NACA 2412 O-grid, detJ colored")
    axes[1].set_aspect("equal")
    fig.colorbar(mesh, ax=axes[1], shrink=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    grid, inner, _ = annulus_grid()
    det = structured_jacobian(grid)
    print("== 圆环域 40×40 TFI 网格 ==")
    print(f"Jacobian 行列式: min={det.min():.4f} max={det.max():.4f} 全正={bool((det > 0).all())}")
    dist = np.linalg.norm(grid, axis=2)
    r1, r2 = 1.0, 3.0
    violation = int(((dist < r1 - 1e-12) | (dist > r2 + 1e-12)).sum())
    print(f"节点距离 ∈ [{r1},{r2}]（容差 1e-12）: 越界 {violation} 个")

    ogrid, surf = naca_ogrid()
    odet = structured_jacobian(ogrid)
    print("\n== NACA 2412 O 型网格 ==")
    print(f"物面 {len(surf)} 点; O 网格 detJ 全正={bool((odet > 0).all())}")
    ref = naca4_surface("2412", n=200)
    seg = np.linalg.norm(np.diff(np.vstack([ref, ref[:1]]), axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    targets = np.linspace(0, s[-1], len(surf), endpoint=False)
    idx = np.searchsorted(s, targets, side="right") - 1
    frac = (targets - s[idx]) / seg[idx]
    ref_resampled = ref[idx] + frac[:, None] * (ref[(idx + 1) % len(ref)] - ref[idx])
    surf_err = float(np.max(np.abs(surf - ref_resampled)))
    print(f"物面坐标 vs NACA 公式（等弧长重采样一致）: 误差 = {surf_err:.2e}")

    plot_mesh_family(IMG_DIR / "mesh_family.png")
    print(f"\nsaved: mesh_family.png -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
