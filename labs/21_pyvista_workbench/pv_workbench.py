"""PyVista 后处理工作台：统一渲染 P13/P14/P20 三个求解器的解场。

对应清单 docs/cae.md 项目 21 的验收标准：
- 对 P13/P14/P20 的输出各产出 1 张 PNG，文件存在且 >10KB
- slice/streamlines/isosurface 三类 API 在脚本中各实际调用一次

设计：
- 场数据即时再生成（复用三个 lab 的求解入口，确定性结果）：
  P13 泊松：gmsh 非结构网格 + skfem P1 解 → 三角网格标量场
  P14 悬臂梁：skfem 线弹性解 → 位移矢量 + von Mises 标量
  P20 方腔流：MAC 投影法解 → cell 心速度/压力，沿 z 挤出成薄板体素
- 五类绘图封装：标量云图 / 位移云纹 / 切片 / 等值面 / 流线（+ 矢量箭头）
- CALLS 记录每类 API 实际调用次数，供 pytest 断言
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pyvista as pv

pv.OFF_SCREEN = True                                    # 无头渲染（macOS Cocoa 可用）

LABS = Path(__file__).resolve().parent.parent
for name in ("13_poisson_skfem", "14_elastic_beam", "20_cavity_flow"):
    sys.path.insert(0, str(LABS / name))                # noqa: E402

from skfem import Basis, BilinearForm, ElementTriP1, LinearForm, asm  # noqa: E402
from skfem.helpers import sym_grad  # noqa: E402
from poisson_skfem import gmsh_mesh_for_fem, solve_poisson  # noqa: E402
from elastic_beam import E, solve_beam  # noqa: E402
from cavity_flow import MACSolver                           # noqa: E402

DATA_DIR = Path(__file__).parent / "data"
IMG_DIR = Path(__file__).parent / "images"

CALLS: dict[str, int] = {"slice": 0, "streamlines": 0, "isosurface": 0}


# ---------- 场导出：三个 lab 求解器 → pyvista 网格 ----------

def project_vm_p1(basis, uh) -> np.ndarray:
    """von Mises 应力投影到 P1 顶点值（渲染分辨率；lab14 原版投到 P2）。

    应变在矢量 P2 积分基上求值，再经 P1 质量阵投影（求积点逐元一致）。
    """
    mesh = basis.mesh
    vb = Basis(mesh, basis.elem, intorder=3)
    eps = sym_grad(vb.interpolate(uh))
    sx, sy = E * eps[0, 0], E * eps[1, 1]
    txy = E * (eps[0, 1] + eps[1, 0])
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

def skfem_to_pv(mesh, point_data: dict) -> pv.UnstructuredGrid:
    """skfem MeshTri → 三角 UnstructuredGrid（z 抬 0，便于 3D 渲染）。"""
    pts = np.vstack([mesh.p, np.zeros(mesh.p.shape[1])]).T      # (n, 3)
    tris = mesh.t.T                                             # (m, 3)
    cells = np.hstack([np.full((tris.shape[0], 1), 3), tris]).ravel()
    ctype = np.full(tris.shape[0], pv.CellType.TRIANGLE)
    grid = pv.UnstructuredGrid(cells, ctype, pts)
    for key, values in point_data.items():
        grid[key] = np.asarray(values)
    return grid


def export_poisson() -> pv.UnstructuredGrid:
    """P13：单元平方上 sin(πx)sin(πy) 泊松解（gmsh 非结构网格）。"""
    basis, uh = solve_poisson(gmsh_mesh_for_fem(size=0.05))
    grid = skfem_to_pv(basis.mesh, {"u": uh})
    grid.save(DATA_DIR / "poisson.vtu")
    return grid


def export_beam() -> pv.UnstructuredGrid:
    """P14：悬臂梁端部剪切载荷线弹性解（位移矢量 + von Mises）。"""
    basis, uh, mesh = solve_beam(n_x=60, n_y=12)
    nd = basis.nodal_dofs                               # (2, n_points) 顶点 dof
    # 补零 z 分量：warp/glyph 要求 3 分量矢量
    disp = np.stack([uh[nd[0]], uh[nd[1]],
                     np.zeros(mesh.p.shape[1])], axis=1)
    vm = project_vm_p1(basis, uh)
    grid = skfem_to_pv(mesh, {"von_mises": vm, "disp": disp})
    grid.save(DATA_DIR / "beam.vtu")
    return grid


def export_cavity() -> pv.StructuredGrid:
    """P20：方腔流 cell 心速度/压力 → 沿 z 挤出双层薄板（供 3D 三类 API）。"""
    s = MACSolver(129)
    for _ in range(int(round(60.0 / s.dt))):
        s.step()
    N, h = s.N, s.h
    u_c = 0.5 * (s.u[:, :-1] + s.u[:, 1:])                      # (iy, ix) cell 心
    v_c = 0.5 * (s.v[:-1, :] + s.v[1:, :])
    z = np.array([0.0, 0.06])                                   # 双层薄板
    xc = (np.arange(N) + 0.5) * h
    xx, yy, zz = np.meshgrid(xc, xc, z, indexing="ij")          # (ix, iy, iz)
    grid = pv.StructuredGrid(xx, yy, zz)                        # x 最快扁平序
    u3 = np.broadcast_to(u_c.T[:, :, None], (N, N, 2))          # (ix, iy, iz)
    v3 = np.broadcast_to(v_c.T[:, :, None], (N, N, 2))
    p3 = np.broadcast_to(s.p.T[:, :, None], (N, N, 2))
    vec = np.stack([u3.ravel(order="F"), v3.ravel(order="F"),
                    np.zeros(N * N * 2)], axis=1)
    grid["v"] = vec                                             # 速度矢量 (n,3)
    grid["speed"] = np.linalg.norm(vec, axis=1)
    grid["p"] = p3.ravel(order="F")                             # VTK x 最快序
    grid.save(DATA_DIR / "cavity.vts")                  # StructuredGrid → .vts
    return grid


# ---------- 五类绘图封装 ----------

def plot_scalar_cloud(grid, field: str, out: Path) -> Path:
    """标量云图（2D 网格直接着色）。"""
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(grid, scalars=field, cmap="viridis", show_edges=False)
    plotter.view_xy()
    plotter.screenshot(out)
    plotter.close()
    return out


def plot_warp(grid, out: Path) -> Path:
    """位移云纹：按位移矢量放大弯曲梁面，着色 von Mises。"""
    warp = grid.warp_by_vector("disp", factor=80.0)
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(warp, scalars="von_mises", cmap="inferno")
    idx = np.arange(0, grid.n_points, 12)               # 顶点抽样画位移箭头
    plotter.add_arrows(grid.points[idx], grid["disp"][idx],
                       mag=1.0, color="steelblue")
    plotter.view_isometric()
    plotter.screenshot(out)
    plotter.close()
    return out


def plot_slice(grid, out: Path) -> Path:
    """切片：纵向平面剖开方腔速度模。"""
    CALLS["slice"] += 1
    plane = grid.slice(normal=(0.0, 0.0, 1.0), origin=(0.5, 0.5, 0.03))
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(grid, color="whitesmoke", opacity=0.12)
    plotter.add_mesh(plane, scalars="speed", cmap="viridis")
    plotter.view_isometric()
    plotter.camera.zoom(1.3)
    plotter.screenshot(out)
    plotter.close()
    return out


def plot_isosurface(grid, out: Path) -> Path:
    """等值面：速度模多档等值帘（场沿 z 不变 → 曲面为竖直帘幕）。"""
    CALLS["isosurface"] += 1
    iso = grid.contour(isosurfaces=[0.2, 0.5, 0.9, 1.3], scalars="speed")
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(iso, scalars="speed", cmap="plasma", opacity=0.9)
    plotter.view_isometric()
    plotter.screenshot(out)
    plotter.close()
    return out


def plot_streamlines(grid, out: Path) -> Path:
    """流线：从盖子下方种子面出发的 3D 流线积分。"""
    CALLS["streamlines"] += 1
    seeds = pv.Plane(center=(0.5, 0.9, 0.03), direction=(0, 1, 0),
                     i_size=0.5, j_size=0.06, i_resolution=16, j_resolution=4)
    flow = grid.streamlines_from_source(seeds, vectors="v",
                                        max_length=4.0, max_steps=2000)
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(grid, color="whitesmoke", opacity=0.10)
    plotter.add_mesh(flow.tube(radius=0.004), scalars="speed", cmap="viridis")
    plotter.view_isometric()
    plotter.screenshot(out)
    plotter.close()
    return out


def main() -> dict:
    DATA_DIR.mkdir(exist_ok=True)
    IMG_DIR.mkdir(exist_ok=True)
    report: dict = {"pngs": [], "vtu": []}

    poisson = export_poisson()
    beam = export_beam()
    cavity = export_cavity()
    report["vtu"] = ["poisson.vtu", "beam.vtu", "cavity.vts"]

    report["pngs"].append(plot_scalar_cloud(poisson, "u", IMG_DIR / "poisson_cloud.png"))
    report["pngs"].append(plot_warp(beam, IMG_DIR / "beam_warp.png"))
    report["pngs"].append(plot_slice(cavity, IMG_DIR / "cavity_slice.png"))
    report["pngs"].append(plot_isosurface(cavity, IMG_DIR / "cavity_iso.png"))
    report["pngs"].append(plot_streamlines(cavity, IMG_DIR / "cavity_streamlines_pv.png"))

    print("VTU 导出:", ", ".join(report["vtu"]))
    print("PNG 产出:")
    for p in report["pngs"]:
        print(f"  {p.name}: {p.stat().st_size / 1024:.0f} KB")
    print("三类 API 调用计数:", CALLS)
    return report


if __name__ == "__main__":
    main()
