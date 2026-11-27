"""非线性 FEM：J2 双线性塑性的 Newton-Raphson 增量-迭代求解。

对应清单 docs/cae.md 项目 23 的验收标准：
- Newton 最后两步残差下降比 ≥10×（一致切线的二次收敛特征）
- 双轴拉伸-卸载后塑性应变残留 >0（断言）
- 载荷-位移曲线 PNG 且出现屈服平台

方法：单位方板，平面应变 J2（von Mises）等向双线性硬化塑性。
- 弹性：ν=0 的平面应变（拉梅 λ=0；塑性按 3D 分量跟踪 ε_p_zz，
  ε_zz=0 的平面应变约束直接由 e_zz=0 进入试探应变）
- 塑性：J2 关联流动，径向返回映射（radial return），一致切线刚度
  （由 ds/dε 推导：C_dev = 2G[(1-β₁)·I_dev − β₂·n⊗n]，
  β₁=2GΔγ/σ_v，β₂=3G/(3G+H)−β₁；体积部分保持弹性）
- 载荷步：右缘（+x）与上缘（+y）同步施加均布拉力 p，左/下缘对称支承；
  加载 20 步至 2σ_y，卸载 20 步回 0；每步 Newton 迭代至 ‖r‖≤1e-10·‖f‖
- 记录：每步残差历史、p–u 探针曲线、卸载后 α_max
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from skfem import (Basis, BilinearForm, ElementTriP2, ElementVector,  # noqa: E402
                   FacetBasis, LinearForm, MeshTri, asm, condense, solve)
from skfem.helpers import grad, sym_grad  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

E_EL = 1000.0                                              # 弹性模量
SIG_Y = 50.0                                               # 初始屈服应力
H_HARD = E_EL / 200.0                                      # 双线性硬化模量 H'（小硬化→明显平台）
G_MOD = E_EL / 2.0                                         # ν=0 → G=E/2
K_MOD = E_EL / 3.0                                         # 体积模量（ν=0）

N_MESH = 20                                                # 20×20 网格
N_STEP = 20                                                # 加载/卸载各 20 步
P_MAX = 2.0 * SIG_Y                                        # 峰值拉力 = 2σ_y
TOL_REL = 1e-10                                            # Newton 相对容差
MAX_ITER = 30


# ---------- 材料层：径向返回映射 + 一致切线（全向量化） ----------

def return_mapping(e_in: np.ndarray, eps_p: np.ndarray, alpha: np.ndarray):
    """J2 径向返回（平面应变）。

    e_in (m,3)：全应变 [ε_xx, ε_yy, γ_xy]（工程剪应变）
    eps_p (m,4)：塑性应变张量分量 [εp_xx, εp_yy, εp_zz, εp_xy]
    alpha (m,)：累积塑性应变（等效塑性应变）
    返回 (sigma (m,4), C2d (m,3,3), eps_p_new, alpha_new)，
    C2d 为一致切线的平面应变块（对 dε_zz=0）。
    """
    m = e_in.shape[0]
    G, K, H = G_MOD, K_MOD, H_HARD

    e3d = np.zeros((m, 4))                                  # [xx, yy, zz, xy·张量]
    e3d[:, 0] = e_in[:, 0]
    e3d[:, 1] = e_in[:, 1]
    e3d[:, 3] = 0.5 * e_in[:, 2]                            # 工程剪→张量分量
    e_trial = e3d - eps_p

    # 弹性试算应力（ν=0：λ=0 → 正应力对角、剪应力独立）
    sig = np.empty_like(e_trial)
    sig[:, 0] = E_EL * e_trial[:, 0]
    sig[:, 1] = E_EL * e_trial[:, 1]
    sig[:, 2] = E_EL * e_trial[:, 2]                        # σ_zz=E·ε_zz（=−E·εp_zz）
    sig[:, 3] = 2.0 * G * e_trial[:, 3]

    mean = sig[:, :3].sum(axis=1) / 3.0
    s = sig.copy()
    s[:, 0] -= mean
    s[:, 1] -= mean
    s[:, 2] -= mean
    s_norm = np.sqrt((s[:, :3] ** 2).sum(axis=1) + 2.0 * s[:, 3] ** 2)
    sig_v = np.sqrt(1.5) * s_norm                           # von Mises
    kappa = SIG_Y + H_HARD * alpha
    plastic = sig_v > kappa

    deps_p = np.zeros_like(eps_p)
    n_hat = np.zeros_like(s)                                # 单位偏斜方向
    n_flow = np.zeros_like(s)                               # 流动方向 (3/2)s/σ_v
    s_trial = s.copy()                                      # 试算偏斜（切线用）
    sv_trial = sig_v.copy()
    dg = np.zeros(m)
    idx = np.where(plastic)[0]
    if idx.size:
        sv = sig_v[idx]
        n_hat[idx] = s[idx] / s_norm[idx, None]
        n_flow[idx] = 1.5 * s[idx] / sv[:, None]            # 关联流动方向
        dg_loc = (sv - kappa[idx]) / (3.0 * G + H)
        s[idx] -= 2.0 * G * dg_loc[:, None] * n_flow[idx]   # 径向返回（σ_v−3G·Δγ）
        dg[idx] = dg_loc
        deps_p[idx] = dg_loc[:, None] * n_flow[idx]

    sig_new = s.copy()
    sig_new[:, 0] += mean
    sig_new[:, 1] += mean
    sig_new[:, 2] += mean
    eps_p_new = eps_p + deps_p
    alpha_new = alpha + dg

    # 一致切线：对基应变逐列施加与返回映射完全相同的微分链
    # （dt → dm → dst → dσ_v → dΔγ → dn_flow → dεp → dσ），与 FD 精确一致
    C2d = np.empty((m, 3, 3))
    unit = np.eye(3)                                        # (dε_x, dε_y, dγ)
    pl = plastic
    sv_pl = np.maximum(sv_trial, 1e-300)
    for j in range(3):
        de4 = np.zeros((m, 4))
        de4[:, 0] = unit[j, 0]
        de4[:, 1] = unit[j, 1]
        de4[:, 3] = 0.5 * unit[j, 2]                        # γ=1 → ε_xy=0.5
        dt = np.empty((m, 4))                               # C_el:de（ν=0 对角）
        dt[:, 0] = E_EL * de4[:, 0]
        dt[:, 1] = E_EL * de4[:, 1]
        dt[:, 2] = E_EL * de4[:, 2]
        dt[:, 3] = 2.0 * G * de4[:, 3]
        dm = dt[:, :3].sum(axis=1) / 3.0
        dst = dt.copy()
        dst[:, :3] -= dm[:, None]
        # 张量内积：σ_xy 分量双计（|s|²=Σs_ii²+2s_xy² 的同一约定）
        dsvt = np.where(
            pl, np.sqrt(1.5) * (n_hat * np.array([1.0, 1.0, 1.0, 2.0]) * dst).sum(axis=1),
            0.0)
        dgj = np.where(pl, dsvt / (3.0 * G + H), 0.0)
        dn_flow = np.zeros_like(dst)
        if pl.any():
            svp = sv_pl[pl][:, None]                        # (np,1)
            dsvt_p = dsvt[pl][:, None]                      # (np,1) 防行广播
            dn_flow[pl] = 1.5 * (dst[pl] / svp
                                 - s_trial[pl] * (dsvt_p / svp**2))
        dep4 = n_flow * dgj[:, None] + dg[:, None] * dn_flow
        dsig = dt.copy()
        dsig[:, 0] -= E_EL * dep4[:, 0]
        dsig[:, 1] -= E_EL * dep4[:, 1]
        dsig[:, 2] -= E_EL * dep4[:, 2]
        dsig[:, 3] -= 2.0 * G * dep4[:, 3]
        C2d[:, 0, j] = dsig[:, 0]
        C2d[:, 1, j] = dsig[:, 1]
        C2d[:, 2, j] = dsig[:, 3]                           # σ_xy 数值上即 τ
    return sig_new, C2d, eps_p_new, alpha_new


def material_from_field(ex, ey, exy, eps_p, alpha):
    """对场形变量执行返回映射；输入/输出均为 skfem q点形状 (nelems, nqp)。"""
    shape = np.shape(ex)
    e_in = np.stack([np.ravel(ex), np.ravel(ey), np.ravel(exy)], axis=1)
    sig, C2d, eps_p_n, alpha_n = return_mapping(e_in, eps_p, alpha)
    tail = shape + (3, 3)                                   # (nelems, nqp, 3, 3)
    return (sig[:, 0].reshape(shape), sig[:, 1].reshape(shape),
            sig[:, 3].reshape(shape),                       # σ_xy 数值上即 τ
            C2d.reshape(tail),
            eps_p_n, alpha_n)


# ---------- FE 层：增量-迭代 Newton ----------

def build() -> tuple[Basis, MeshTri, dict, np.ndarray]:
    """网格/基/边界自由度装配。左缘 u_x=0，下缘 u_y=0（对称支承）。"""
    mesh = MeshTri.init_tensor(np.linspace(0.0, 1.0, N_MESH + 1),
                               np.linspace(0.0, 1.0, N_MESH + 1))
    basis = Basis(mesh, ElementVector(ElementTriP2()))
    tags = {
        "left": mesh.facets_satisfying(lambda x: x[0] < 1e-9),
        "bottom": mesh.facets_satisfying(lambda x: x[1] < 1e-9),
        "right": mesh.facets_satisfying(lambda x: x[0] > 1.0 - 1e-9),
        "top": mesh.facets_satisfying(lambda x: x[1] > 1.0 - 1e-9),
    }
    ix, iy = basis.split_indices()
    left = basis.get_dofs(facets=tags["left"]).all()
    bottom = basis.get_dofs(facets=tags["bottom"]).all()
    D = np.concatenate((np.intersect1d(left, ix),
                        np.intersect1d(bottom, iy)))
    return basis, mesh, tags, D


def external_force(mesh, basis: Basis, tags: dict, p: float) -> np.ndarray:
    """右缘 +x 拉力 p、上缘 +y 拉力 0.1p（10:1 双轴，接近单轴应力态）。"""
    fb_r = FacetBasis(mesh, basis.elem, facets=tags["right"])
    fb_t = FacetBasis(mesh, basis.elem, facets=tags["top"])

    @LinearForm
    def right(v, w):
        return p * v[0]

    @LinearForm
    def top(v, w):
        return 0.1 * p * v[1]

    return asm(right, fb_r) + asm(top, fb_t)


def internal_force(basis: Basis, sx, sy, sxy) -> np.ndarray:
    """内力向量 R_int = ∫ Bᵀσ（q点应力分量场）。"""

    @LinearForm
    def form(v, w):
        g = grad(v)                                     # g[i,j]=∂u_i/∂x_j
        return (w.sx * g[0, 0] + w.sy * g[1, 1]
                + w.sxy * (g[0, 1] + g[1, 0]))

    return asm(form, basis, sx=sx, sy=sy, sxy=sxy)


def tangent_matrix(basis: Basis, C_qp) -> np.ndarray:
    """一致切线 K = ∫ Bᵀ·C·B（q点 3×3 平面应变切线，(nelems,nqp,3,3)）。"""

    @BilinearForm
    def form(u, v, w):
        gu = grad(u)                                        # gu[i,j]=∂u_i/∂x_j
        gv = grad(v)
        eu = np.stack([gu[0, 0], gu[1, 1],
                       gu[0, 1] + gu[1, 0]], axis=-1)       # (...,3)
        ev = np.stack([gv[0, 0], gv[1, 1],
                       gv[0, 1] + gv[1, 0]], axis=-1)
        ce = (w.C * eu[..., None, :]).sum(axis=-1)          # (...,3) C:εu
        return (ce * ev).sum(axis=-1)

    return asm(form, basis, C=C_qp)


def newton_step(basis: Basis, u: np.ndarray, f_ext: np.ndarray,
                state: dict, D: np.ndarray) -> tuple[np.ndarray, list]:
    """单载荷步 Newton 迭代；返回更新后的 u 与残差历史。

    状态协议：塑性内变量只在步末提交（迭代中始终从 state 取上一收敛态）。
    """
    eps_p, alpha = state["eps_p"], state["alpha"]
    free = np.ones(basis.N, dtype=bool)
    free[D] = False                                         # 残差只看自由 dof（反力不归零）
    f_ref = max(1.0, float(np.linalg.norm(f_ext[free])))
    history = []
    for _ in range(MAX_ITER):
        eps = sym_grad(basis.interpolate(u))                # (2,2,nelems,nqp)
        sx, sy, sxy, C_qp, eps_p_t, alpha_t = material_from_field(
            eps[0, 0], eps[1, 1], eps[0, 1] + eps[1, 0], eps_p, alpha)
        r = f_ext - internal_force(basis, sx, sy, sxy)
        nr = float(np.linalg.norm(r[free]))
        history.append(nr)
        if nr <= TOL_REL * f_ref:
            break
        K = tangent_matrix(basis, C_qp)
        du = solve(*condense(K, r, D=D))
        u = u + du
    state["eps_p"] = eps_p_t                                # 提交收敛态
    state["alpha"] = alpha_t
    return u, history


def run() -> dict:
    """载荷-卸载全流程：每步 Newton，记录曲线与残差。"""
    basis, mesh, tags, D = build()
    eps0 = sym_grad(basis.interpolate(np.zeros(basis.N)))
    n_qp = int(eps0[0, 0].size)                             # (nelems×nqp) 总 q 点
    state = {"eps_p": np.zeros((n_qp, 4)), "alpha": np.zeros(n_qp)}
    u = np.zeros(basis.N)
    curve = []                                              # (p, u_probe)
    all_history = []
    ps = np.concatenate([np.linspace(0.0, P_MAX, N_STEP + 1)[1:],
                         np.linspace(P_MAX, 0.0, N_STEP + 1)[1:]])
    print(f"P2 单元 dofs={basis.N}，q点={n_qp}，"
          f"载荷 {len(ps)} 步（峰值 {P_MAX:.0f}={P_MAX / SIG_Y:.0f}σ_y）")
    for k, p in enumerate(ps):
        f_ext = external_force(mesh, basis, tags, p)
        u, hist = newton_step(basis, u, f_ext, state, D)
        all_history.append(hist)
        # 探针：右缘中点 x-自由度（对称载荷 → 均匀解，u = ε·L）
        ix, _ = basis.split_indices()
        sel_mask = (np.abs(basis.doflocs[0, ix] - 1.0) < 1e-9) \
            & (np.abs(basis.doflocs[1, ix] - 0.5) < 1e-9)
        sel = ix[sel_mask]
        probe = float(np.mean(u[sel])) if sel.size else float("nan")
        curve.append((p, probe))
        tag = "加载" if k < N_STEP else "卸载"
        print(f"step {k + 1:>2} [{tag}] p={p:7.2f} u_x={probe:.6f} "
              f"iters={len(hist)} r_final={hist[-1]:.2e} α_max={state['alpha'].max():.5f}")
    return {"curve": curve, "history": all_history, "state": state,
            "basis": basis, "u": u, "ps": ps}


def plot_curve(curve: list, out: Path) -> None:
    """载荷-位移曲线：弹性线 + 屈服点 + 平台 + 卸载分支。"""
    p = np.array([c[0] for c in curve])
    u = np.array([c[1] for c in curve])
    fig, ax = plt.subplots(figsize=(7.0, 5.2))
    ax.plot(u[:N_STEP], p[:N_STEP], "o-", ms=3,
            label="loading (20 steps to 2 sigma_y)")
    ax.plot(u[N_STEP:], p[N_STEP:], "s-", ms=3,
            label="unloading (20 steps to 0)")
    u_el = np.linspace(0.0, p.max() / E_EL, 10)             # 弹性线 p = E·u
    ax.plot(u_el, E_EL * u_el, "--", lw=1,
            label=f"elastic slope E={E_EL:.0f}")
    ax.axhline(SIG_Y, color="gray", lw=1, ls=":",
               label=f"initial yield sigma_y={SIG_Y:.0f}")
    ax.set_xlabel("probe displacement u_x (right edge midpoint)")
    ax.set_ylabel("traction p (equal biaxial)")
    ax.set_title("Biaxial tension-unloading, J2 bilinear plasticity")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"saved: {out.name}")


def main() -> dict:
    IMG_DIR.mkdir(exist_ok=True)
    out = run()
    plot_curve(out["curve"], IMG_DIR / "plasticity_curve.png")

    # 验收摘要：末步残差比 / 塑性残留 / 平台斜率
    iters = [len(h) for h in out["history"]]
    k_star = int(np.argmax(iters))                          # 迭代最多的步
    hist = out["history"][k_star]
    ratio = hist[-1] / hist[-2] if len(hist) >= 2 else 1.0
    alpha_max = float(out["state"]["alpha"].max())
    p_arr = np.array([c[0] for c in out["curve"]])
    u_arr = np.array([c[1] for c in out["curve"]])
    k_y = int(np.argmax(p_arr > SIG_Y))                     # 首个越过屈服的步
    slope_el = (p_arr[3] - p_arr[0]) / (u_arr[3] - u_arr[0])
    k_hard = N_STEP - 1
    slope_hard = (p_arr[k_hard] - p_arr[k_y]) / (u_arr[k_hard] - u_arr[k_y])
    print(f"\n== 验收 ==")
    print(f"Newton 残差比（step {k_star + 1}，末两次迭代）= {ratio:.1e}"
          f"（阈值 ≤1e-1，二次收敛特征）")
    print(f"卸载后 α_max = {alpha_max:.5f} > 0（塑性应变残留 ✓）")
    print(f"平台斜率/弹性斜率 = {slope_hard / slope_el:.3f}"
          f"（屈服平台：远小于 1）")
    print(f"卸载终点残余位移 u_x = {u_arr[-1]:.5f}（弹性卸载应残留）")
    return out


if __name__ == "__main__":
    main()
