"""模态分析与振型可视化：K/M 装配、广义特征值、质量正交性、前三阶振型 GIF。

对应清单 docs/cae.md 项目 15 的验收标准：
- 细长悬臂板前 3 阶固有频率与欧拉-伯努利梁公式误差 <5%
- 振型关于质量阵正交（|φiᵀMφj|/φiᵀMφi <1e-8, i≠j）
- 前 3 阶振型动画 GIF 输出

说明：ν=0 时平面应力二维板弯曲与 EB 梁理论完全同构（单位宽度），
频率公式 f_n = β_n²/(2π)·sqrt(EI/(ρA L⁴))，β = 1.8751/4.6941/7.8548。
ν≠0 时板因泊松耦合略变刚（频率上浮 2~5%），需另行修正——本实验取 ν=0。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402
from matplotlib import animation  # noqa: E402
from skfem import (  # noqa: E402
    Basis,
    BilinearForm,
    ElementVector,
    ElementTriP2,
    MeshTri,
    asm,
)
from skfem.helpers import ddot, dot, sym_grad  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

L, H = 20.0, 1.0
E, NU, RHO = 1000.0, 0.0, 1.0
BETA_SQ = (1.8751 ** 2, 4.6941 ** 2, 7.8548 ** 2)   # EB 悬臂梁频率常数


def stress_tensor(ev: np.ndarray, D: np.ndarray) -> np.ndarray:
    sx = D[0, 0] * ev[0, 0] + D[0, 1] * ev[1, 1]
    sy = D[1, 0] * ev[0, 0] + D[1, 1] * ev[1, 1]
    txy = D[2, 2] * (ev[0, 1] + ev[1, 0])
    return np.stack([[sx, txy], [txy, sy]])


def assemble_km(n_x: int = 100, n_y: int = 16):
    """悬臂板 K（弹性）与 M（一致质量，ρ=1），左端固支。返回 (K, M, basis)。"""
    mesh = MeshTri.init_tensor(np.linspace(0, L, n_x + 1),
                               np.linspace(0, H, n_y + 1))
    basis = Basis(mesh, ElementVector(ElementTriP2()))
    D = E / (1 - NU ** 2) * np.array([
        [1.0, NU, 0.0],
        [NU, 1.0, 0.0],
        [0.0, 0.0, (1 - NU) / 2],
    ])

    @BilinearForm
    def stiff(u, v, _):
        return ddot(sym_grad(u), stress_tensor(sym_grad(v), D))

    @BilinearForm
    def mass(u, v, _):
        return RHO * dot(u, v)

    K = asm(stiff, basis).tocsr()
    M = asm(mass, basis).tocsr()
    left = mesh.facets_satisfying(lambda x: x[0] < 1e-9)
    fixed = basis.get_dofs(facets=left).all()
    keep = np.setdiff1d(np.arange(basis.N), fixed)
    K_c = K[keep][:, keep].tocsc()
    M_c = M[keep][:, keep].tocsc()
    return K_c, M_c, basis, keep


def eb_frequencies() -> np.ndarray:
    """EB 梁固有频率（Hz）：f = β²/(2π)·sqrt(EI/(ρA L⁴))，单位宽度 I=H³/12。"""
    ei_over_rhoal4 = E * (H ** 3 / 12) / (RHO * H * L ** 4)
    return np.array([b * np.sqrt(ei_over_rhoal4) / (2 * np.pi) for b in BETA_SQ])


def plot_modes_gif(basis: Basis, keep: np.ndarray, modes: np.ndarray,
                   freqs: np.ndarray, path: Path, frames: int = 24) -> None:
    """前三阶振型动画 GIF：每行一个振型，相位 sin(ωt)，色场为位移幅值。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    ix, iy = basis.split_indices()

    mags = []                                          # 每阶振型的标量幅值场
    for k in range(modes.shape[1]):
        full = np.zeros(basis.N)
        full[keep] = modes[:, k]
        mags.append(np.sqrt(full[ix] ** 2 + full[iy] ** 2))

    tvals = np.linspace(0, 2 * np.pi, frames, endpoint=False)
    frames_all = [[m * np.sin(t) for t in tvals] for m in mags]
    vmax = max(f.max() for fl in frames_all for f in fl)

    # tripcolor 需按点或按单元：P2 dof 值聚成单元均值（顶点三个 dof 的均值）
    sbasis = Basis(basis.mesh, ElementTriP2())
    vert_dofs = sbasis.element_dofs[:3]                # 每单元 3 个顶点 dof
    cell_all = [[c[vert_dofs].mean(axis=0) for c in fl] for fl in frames_all]

    fig, axes = plt.subplots(3, 1, figsize=(9.0, 6.0))

    def draw_frame(idx: int):
        for k in range(3):
            axes[k].clear()
            axes[k].tripcolor(basis.mesh.p[0], basis.mesh.p[1],
                              basis.mesh.t.T, cell_all[k][idx],
                              shading="flat", cmap="RdBu",
                              vmin=-vmax, vmax=vmax)
            axes[k].set_xlim(-0.5, L + 0.5)
            axes[k].set_ylim(-1.6, 1.6)
            axes[k].set_aspect("equal")
            axes[k].set_title(f"mode {k + 1}: f = {freqs[k]:.4f} Hz", fontsize=9)
        return []

    anim = animation.FuncAnimation(fig, draw_frame, frames=frames, interval=80)
    anim.save(path, writer=animation.PillowWriter(fps=12))
    plt.close(fig)


def pick_bending_modes(vals: np.ndarray, vecs: np.ndarray, basis: Basis,
                       keep: np.ndarray, n_bend: int = 3):
    """按 uy 能量份额筛出弯曲模态（轴向模态 ux 占优，自动排除）。

    vecs 是消行后的缩减向量：uy 自由度的**局部索引**由 keep 的顺序给出。
    返回 (选中的弯曲频率, 对应振型 (6000,3), 在原始序列中的索引)。
    """
    _, iy = basis.split_indices()
    loc = {d: i for i, d in enumerate(keep)}           # 全空间 dof → 缩缩减空间位置
    picked_f, picked_v, picked_i = [], [], []
    for i in range(vals.size):
        phi = vecs[:, i]
        uy_local = [loc[d] for d in iy if d in loc]
        share = (phi[uy_local] ** 2).sum() / (phi ** 2).sum()
        if share > 0.5:
            picked_f.append(np.sqrt(vals[i]) / (2 * np.pi))
            picked_v.append(phi)
            picked_i.append(i)
        if len(picked_f) == n_bend:
            break
    return np.array(picked_f), np.array(picked_v).T, picked_i


def main() -> None:
    K, M, basis, keep = assemble_km()
    print(f"== 模态分析（P2 矢量, ν=0, L/h={L / H:.0f}, 消行后 {K.shape[0]} 自由度）==")

    k_modes = 12
    vals, vecs = spla.eigsh(K, k=k_modes, M=M, sigma=1e-4, which="LM")
    order = np.argsort(vals)
    vals, vecs = vals[order], vecs[:, order]
    print("低阶固有频率全列（含轴向模态，按 uy 份额标注 B=弯曲）:")
    _, iy = basis.split_indices()
    loc = {d: i for i, d in enumerate(keep)}
    uy_local_all = [loc[d] for d in iy if d in loc]
    for i in range(vals.size):
        phi = vecs[:, i]
        share = (phi[uy_local_all] ** 2).sum() / (phi ** 2).sum()
        f = np.sqrt(vals[i]) / (2 * np.pi)
        print(f"  f{i + 1} = {f:.4f} Hz  uy份额={share:.2f} {'B' if share > 0.5 else 'A'}")

    freqs_bend, vecs_bend, idx_bend = pick_bending_modes(vals, vecs, basis, keep)
    freqs_eb = eb_frequencies()
    print("\n== 前 3 阶弯曲模态 vs EB 公式 ==")
    errs = []
    for i in range(3):
        e = abs(freqs_bend[i] - freqs_eb[i]) / freqs_eb[i]
        errs.append(e)
        print(f"  mode {i + 1} (原始序号 {idx_bend[i] + 1}): FEM={freqs_bend[i]:.4f} "
              f"EB={freqs_eb[i]:.4f} 误差={e:.2%}")

    print("\n== 质量正交性 ==")
    phi = vecs_bend
    worst = 0.0
    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            num = abs(phi[:, i] @ (M @ phi[:, j]))
            den = phi[:, i] @ (M @ phi[:, i])
            worst = max(worst, num / den)
    print(f"最大非对角比值 |φiᵀMφj|/φiᵀMφi = {worst:.2e}（阈值 <1e-8）")

    plot_modes_gif(basis, keep, vecs_bend, freqs_bend, IMG_DIR / "modes.gif")
    print(f"\nsaved: modes.gif -> {IMG_DIR.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
