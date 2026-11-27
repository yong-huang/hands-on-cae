"""投影法解方腔流：交错网格（MAC）Chorin 投影 + Ghia et al. 1982 基准对照。

对应清单 docs/cae.md 项目 20 的验收标准：
- Re=100、129×129 网格时水平/垂直中心线速度与 Ghia et al. 1982 基准表误差 <5%
  （64×64 起步档 <10%）
- 每步速度场离散散度 ℓ∞ 残差 <1e-6
- 流线图 PNG 输出

方法：U=1 顶盖驱动，ν=0.01（Re=UL/ν=100），交错网格（MAC）上：
1. 预测步：显式加中间速度（中心差分对流+扩散，壁面 ghost 单元）
2. 压力泊松方程：∇²φ = ∇·u*，全 Neumann（纯镜像）五点阵——
   该矩阵被 DCT-II 基精确对角化，谱域逐点相除即精确解（免迭代、无奇异问题，
   零空间=常数模态置零；相容性 Σdiv=0 由壁面无穿透自动满足）
3. 投影步：u = u* - ∇φ，压力累加 p += φ
参考：Ghia, Ghia & Shin (1982) JCP 48, 表 1（Re=100 中心线速度基准）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.fft import dctn, idctn  # noqa: E402

IMG_DIR = Path(__file__).parent / "images"

U_LID = 1.0
RE = 100.0

# Ghia et al. 1982 Re=100 基准（原文 Table I/II，注意切割方向约定）：
# GHIA_U：u 沿竖直中心线 x=0.5，自变量 y（Table I Re=100 列）
GHIA_U = np.array([
    [1.0000, 1.00000], [0.9766, 0.84123], [0.9688, 0.78871],
    [0.9609, 0.73722], [0.9531, 0.68717], [0.8516, 0.23151],
    [0.7344, 0.00332], [0.6172, -0.13641], [0.5000, -0.20581],
    [0.4531, -0.21090], [0.2813, -0.15662], [0.1719, -0.10150],
    [0.1016, -0.06434], [0.0703, -0.04775], [0.0625, -0.04192],
    [0.0547, -0.03717], [0.0000, 0.00000],
])
# GHIA_V：v 沿水平中心线 y=0.5，自变量 x（Table II Re=100 列）
GHIA_V = np.array([
    [1.0000, 0.00000], [0.9688, -0.05906], [0.9609, -0.07391],
    [0.9531, -0.08864], [0.9453, -0.10313], [0.9063, -0.16914],
    [0.8594, -0.22445], [0.8047, -0.24533], [0.5000, 0.05454],
    [0.2344, 0.17527], [0.2266, 0.17507], [0.1563, 0.16077],
    [0.0938, 0.12317], [0.0781, 0.10890], [0.0703, 0.10091],
    [0.0625, 0.09233], [0.0000, 0.00000],
])


class MACSolver:
    """交错网格（MAC）方腔流求解器（Chorin 投影）。N = n_p-1 为 cell 数。

    布局（教科书 MAC，u/v 天然互为转置）：
    - u (N, N+1)：行 i = y 面（y=(i+0.5)h）、列 k = x 面（x=k·h；k=0/N 为左右
      壁，恒 0）。盖子（y=1 处切向 U_LID）不落任何自由度上，用 y ghost 行进入
      扩散：ghost = 2U_LID - u[N-1, :]（位于 y=1+h/2，与 u[N-1] 的中点恰在
      盖上、均值=U_LID，即切向速度 Dirichlet 条件的线性外插实现）。
    - v (N+1, N)：行 j = y 面（y=j·h；j=0/N 为顶底壁，恒 0，真实自由度）、
      列 i = x 面（x=(i+0.5)h）。左右壁（x=0/1）用 x ghost 列进入扩散（壁上
      v=0 → ghost = -v[:,0] / -v[:,-1]）。
    - div/p/φ (N, N)：cell 中心。
    """

    def __init__(self, n_p: int = 129):
        self.n = n_p
        self.N = n_p - 1                                 # cell 数
        h = 1.0 / self.N
        self.h = h
        self.nu = U_LID * 1.0 / RE
        self.dt = min(0.25 * h ** 2 / self.nu, 0.4 * h / U_LID)
        self.u = np.zeros((self.N, self.N + 1))
        self.v = np.zeros((self.N + 1, self.N))
        self.p = np.zeros((self.N, self.N))
        # 镜像 Neumann 一维差分阵 B（diag 2，端点 1，邻 -1）被 DCT-II 基
        # cos(πk(i+0.5)/N) 精确对角化，特征值 2-2cos(kπ/N)；二维 A = B⊗I+I⊗B
        lam = 2.0 - 2.0 * np.cos(np.pi * np.arange(self.N) / self.N)
        self._lam2 = lam[:, None] + lam[None, :]         # (N, N) 二维特征值

    def divergence_field(self) -> np.ndarray:
        """cell 中心散度场（MAC 公式）。"""
        return (self.u[:, 1:] - self.u[:, :-1]
                + self.v[1:, :] - self.v[:-1, :]) / self.h

    def divergence(self) -> float:
        """cell 中心散度 ℓ∞（投影后应达机器精度量级）。"""
        return float(np.max(np.abs(self.divergence_field())))

    def predict(self):
        """预测步：显式对流+扩散（中心差分 + 壁面 ghost），壁面自由度恒 0。"""
        N = self.N
        h, nu, dt = self.h, self.nu, self.dt
        u, v = self.u, self.v

        u_pad = np.zeros((N + 2, N + 1))
        u_pad[1:N + 1, :] = u
        u_pad[0, :] = -u[0, :]                           # 底壁 ghost：镜像首行
        u_pad[N + 1, :] = 2 * U_LID - u[N - 1, :]        # 盖子 ghost（y=1+h/2）

        # ---- u 动量（自由度：行 0..N-1、列 1..N-1 → (N, N-1)）----
        dudx = (u_pad[1:N + 1, 2:N + 1] - u_pad[1:N + 1, 0:N - 1]) / (2 * h)
        dudy = (u_pad[2:N + 2, 1:N] - u_pad[0:N, 1:N]) / (2 * h)
        lap_x = (u_pad[1:N + 1, 2:N + 1] - 2 * u_pad[1:N + 1, 1:N]
                 + u_pad[1:N + 1, 0:N - 1]) / h ** 2
        lap_y = (u_pad[2:N + 2, 1:N] - 2 * u_pad[1:N + 1, 1:N]
                 + u_pad[0:N, 1:N]) / h ** 2
        uc = u_pad[1:N + 1, 1:N]                         # 对流 x 分量 = u 自身
        # 对流 y 分量：u 点四邻 v 平均（v 行 i、i+1；v 列 k-1、k）
        vc = 0.25 * (v[0:N, 0:N - 1] + v[0:N, 1:N]
                     + v[1:N + 1, 0:N - 1] + v[1:N + 1, 1:N])
        u[:, 1:N] += dt * (-((uc * dudx) + (vc * dudy))
                           + nu * (lap_x + lap_y))

        # ---- v 动量（自由度：行 1..N-1、列 0..N-1 → (N-1, N)）----
        v_xext = np.hstack((-v[:, :1], v, -v[:, -1:]))   # (N+1, N+2) x ghost 列
        dvdx = (v_xext[1:N, 2:N + 2] - v_xext[1:N, 0:N]) / (2 * h)
        dvdy = (v[2:N + 1, :] - v[0:N - 1, :]) / (2 * h)  # 顶底壁 v=0 是真实行
        lap_x = (v_xext[1:N, 2:N + 2] - 2 * v_xext[1:N, 1:N + 1]
                 + v_xext[1:N, 0:N]) / h ** 2
        lap_y = (v[2:N + 1, :] - 2 * v[1:N, :] + v[0:N - 1, :]) / h ** 2
        # 对流 x 分量：v 点四邻 u 平均（u 行 j-1、j；u 列 i、i+1）
        uc_at_v = 0.25 * (u[0:N - 1, 0:N] + u[0:N - 1, 1:N + 1]
                          + u[1:N, 0:N] + u[1:N, 1:N + 1])
        v[1:N, :] += dt * (-((uc_at_v * dvdx) + (v[1:N, :] * dvdy))
                           + nu * (lap_x + lap_y))
        # 壁面自由度钳制（更新切片未触及，保持恒 0，显式写出更清晰）
        u[:, 0] = 0.0
        u[:, N] = 0.0
        v[0, :] = 0.0
        v[N, :] = 0.0

    def pressure_poisson(self) -> float:
        """投影泊松方程：∇²φ = ∇·u*（镜像 Neumann 五点阵，A=−h²∇²）。

        A 被 DCT-II 基精确对角化：spec = DCT2(rhs)，φ = IDCT2(spec/λ)。
        零空间=常数模态（k=l=0）：相容 rhs 下 spec[0,0]=Σrhs=0，
        显式置零防御浮点漂移。返回求解前 div∞（诊断用）。
        """
        div_field = self.divergence_field()
        div = float(np.max(np.abs(div_field)))
        rhs = -div_field * self.h ** 2                   # A = -h²∇² → A·φ = -h²·div
        spec = dctn(rhs, type=2, norm="ortho")
        # 相容性（Σdiv=0，由壁面无穿透望远镜求和保证）：零模态应≈0
        assert abs(spec[0, 0]) < 1e-8 * np.abs(spec).max() + 1e-14, \
            "Neumann 相容性破坏（Σdiv≠0）"
        spec = spec.copy()
        spec[0, 0] = 0.0                                 # 零空间=常数：置零防御
        lam2 = self._lam2.copy()
        lam2[0, 0] = 1.0                                 # 防除零（该模态已置零）
        self.phi = idctn(spec / lam2, type=2, norm="ortho")
        self.p += self.phi
        return div

    def project(self):
        """投影步：面上速度 -= 相邻 cell φ 差（一次中心差分，精确消散度）。"""
        h = self.h
        phi = self.phi
        self.u[:, 1:self.N] -= (phi[:, 1:] - phi[:, :-1]) / h
        self.v[1:self.N, :] -= (phi[1:, :] - phi[:-1, :]) / h

    def step(self) -> float:
        self.predict()
        div = self.pressure_poisson()
        self.project()
        return div

    def centerline_profiles(self):
        """Ghia 约定的两条中心线切割：

        - u_center：u 沿竖直线 x=0.5（自变量 y）。u 列落在 x=(k+0.5)h，
          x=0.5 介于两列之间取平均；两端补壁面值（底 0、盖 U_LID）。
        - v_center：v 沿水平线 y=0.5（自变量 x）。v 行落在 y=j·h，
          y=0.5 恰在两行之间取平均；两端补壁面值（左右壁 v=0）。
        """
        u_center = 0.5 * (self.u[:, self.N // 2 - 1] + self.u[:, self.N // 2])
        u_center = np.concatenate(([0.0], u_center, [U_LID]))    # y=0 与 y=1
        v_center = 0.5 * (self.v[self.N // 2 - 1, :] + self.v[self.N // 2, :])
        v_center = np.concatenate(([0.0], v_center, [0.0]))      # x=0 与 x=1
        return u_center, v_center


def profile_error(u_center: np.ndarray, v_center: np.ndarray, n_p: int) -> dict:
    """与 Ghia 基准对照：中心线坐标插值取解，最大绝对误差。

    u_center 覆盖 y∈[0, 1]（含壁端点，共 N+2 点）；v_center 覆盖 x∈[0, 1]。
    """
    y_u = np.linspace(0, 1, len(u_center))               # 含壁端点
    x_v = np.linspace(0, 1, len(v_center))
    u_interp = np.interp(GHIA_U[:, 0], y_u, u_center)    # x=0.5 处按 y 取样
    v_interp = np.interp(GHIA_V[:, 0], x_v, v_center)    # y=0.5 处按 x 取样
    err_u = float(np.max(np.abs(u_interp - GHIA_U[:, 1])))
    err_v = float(np.max(np.abs(v_interp - GHIA_V[:, 1])))
    return {"err_u": err_u, "err_v": err_v}


def run(n_p: int = 129, t_end: float = 60.0, record_every: int = 500):
    s = MACSolver(n_p)
    steps = int(round(t_end / s.dt))
    print(f"网格 {n_p}×{n_p}（{s.N} cells）, dt={s.dt:.2e}, 步数={steps}, ν={s.nu}")
    div_max = 0.0
    frames = []
    for k in range(steps):
        s.step()
        d = s.divergence()
        div_max = max(div_max, d)
        if k % record_every == 0:
            frames.append((s.u.copy(), s.v.copy(), s.p.copy()))
        if k % 5000 == 0 and k > 0:
            print(f"  step {k}: div∞={d:.2e}")
    return s, div_max, frames


def plot_final(s: MACSolver) -> None:
    """Ghia 对照曲线 + 流线图（一张图两个子面板）。"""
    N = s.N
    u_line, v_line = s.centerline_profiles()
    xs = np.linspace(0.0, 1.0, len(u_line))              # 含壁端点（N+2）

    # 流线图：速度插到 cell 中心
    xc = (np.arange(N) + 0.5) * s.h
    X, Y = np.meshgrid(xc, xc)
    u_c = 0.5 * (s.u[:, :-1] + s.u[:, 1:])
    v_c = 0.5 * (s.v[:-1, :] + s.v[1:, :])
    speed = np.hypot(u_c, v_c)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.4))
    axes[0].plot(xs, u_line, label="MAC projection")
    axes[0].plot(GHIA_U[:, 0], GHIA_U[:, 1], "o", ms=4, label="Ghia 1982")
    axes[0].set_xlabel("y")
    axes[0].set_ylabel("u")
    axes[0].set_title("u along vertical centerline (x=0.5)")
    axes[0].legend()
    axes[1].plot(xs, v_line, label="MAC projection")
    axes[1].plot(GHIA_V[:, 0], GHIA_V[:, 1], "o", ms=4, label="Ghia 1982")
    axes[1].set_xlabel("x")
    axes[1].set_ylabel("v")
    axes[1].set_title("v along horizontal centerline (y=0.5)")
    axes[1].legend()
    fig.suptitle(
        f"Lid-driven cavity Re=100, {s.n}x{s.n} grid vs Ghia et al. 1982"
    )
    fig.tight_layout()
    fig.savefig(IMG_DIR / "cavity_ghia.png", dpi=150)
    plt.close(fig)

    fig2, ax = plt.subplots(figsize=(6.2, 5.6))
    ax.streamplot(X, Y, u_c, v_c, color=speed, cmap="viridis",
                  density=1.6, linewidth=0.9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_title(f"Lid-driven cavity streamlines (Re=100, {s.n}x{s.n})")
    fig2.tight_layout()
    fig2.savefig(IMG_DIR / "cavity_streamline.png", dpi=150)
    plt.close(fig2)
    print("saved: cavity_ghia.png, cavity_streamline.png")


def main() -> None:
    # 起步档：64×64 cells 验证 <10%，主档：128×128 cells 验证 <5%
    s_final = None
    for n_p, thresh in ((65, 0.10), (129, 0.05)):
        s, div_max, _ = run(n_p, t_end=60.0, record_every=10000)
        u_line, v_line = s.centerline_profiles()
        errs = profile_error(u_line, v_line, n_p)
        print(f"\n== {n_p}×{n_p} ==")
        print(f"散度 ℓ∞ 全程最大 = {div_max:.2e}（阈值 <1e-6）")
        print(f"Ghia 对照：u 中心线最大误差 {errs['err_u']:.4f}"
              f"（{errs['err_u'] / U_LID:.1%}，阈值 <{thresh:.0%}）")
        print(f"Ghia 对照：v 中心线最大误差 {errs['err_v']:.4f}"
              f"（{errs['err_v'] / U_LID:.1%}）")
        assert div_max < 1e-6, f"散度超阈 {div_max:.2e}"
        assert errs["err_u"] < thresh, "u 剖面误差超阈"
        assert errs["err_v"] < thresh, "v 剖面误差超阈"
        if n_p == 129:
            s_final = s
    plot_final(s_final)


if __name__ == "__main__":
    main()
