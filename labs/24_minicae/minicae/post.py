"""后处理阶段：pyvista 渲染 PNG + Markdown 报告。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pyvista as pv

pv.OFF_SCREEN = True


def skfem_to_pv(mesh, point_data: dict) -> pv.UnstructuredGrid:
    """skfem MeshTri → 三角 UnstructuredGrid（z=0 平面）。"""
    pts = np.vstack([mesh.p, np.zeros(mesh.p.shape[1])]).T
    tris = mesh.t.T
    cells = np.hstack([np.full((tris.shape[0], 1), 3), tris]).ravel()
    ctype = np.full(tris.shape[0], pv.CellType.TRIANGLE)
    grid = pv.UnstructuredGrid(cells, ctype, pts)
    for key, values in point_data.items():
        grid[key] = np.asarray(values)
    return grid


def render(grid: pv.UnstructuredGrid, png_path: Path,
           warp_factor: float = 1.0) -> Path:
    """位移放大云纹 + von Mises 着色，俯视出图。"""
    warp = grid.warp_by_vector("disp", factor=warp_factor)
    plotter = pv.Plotter(off_screen=True, window_size=(1024, 768))
    plotter.add_mesh(warp, scalars="von_mises", cmap="inferno")
    plotter.view_xy()
    plotter.reset_camera()
    plotter.screenshot(png_path)
    plotter.close()
    return png_path


def write_report(report_path: Path, cfg: dict, timings: dict,
                 tip_fem: float, tip_p14: float, tip_eb: float,
                 artifacts: dict) -> Path:
    """一键 Markdown 报告：参数、计时、挠度对照、产物清单。"""
    lines = [
        f"# mini-CAE 报告：{cfg['project']}",
        "",
        "## 参数",
        "",
        f"| 项 | 值 |",
        f"|:---|:---|",
        f"| 几何 L×H×T | {cfg['geometry']['length']}×{cfg['geometry']['height']}"
        f"×{cfg['geometry']['thickness']} |",
        f"| 网格尺寸 | {cfg['mesh']['size']} |",
        f"| 材料 E, ν | {cfg['material']['E']}, {cfg['material']['nu']} |",
        f"| 端部载荷 P | {cfg['load']['P']} |",
        "",
        "## 阶段计时",
        "",
    ]
    lines += [f"- {k}: {v:.2f}s" for k, v in timings.items()]
    lines += [
        "",
        "## 端部挠度对照",
        "",
        "| 链路 | 挠度 | 相对 EB |",
        "|:---|:---|:---|",
        f"| mini-CAE 流水线 | {tip_fem:.5f} | "
        f"{abs(tip_fem - tip_eb) / tip_eb:.3%} |",
        f"| P14 独立链路 | {tip_p14:.5f} | "
        f"{abs(tip_p14 - tip_eb) / tip_eb:.3%} |",
        f"| Euler-Bernoulli 解析 | {tip_eb:.5f} | — |",
        f"| 流水线 vs P14 相对差 | {abs(tip_fem - tip_p14) / tip_p14:.3%} | 阈值 <1% |",
        "",
        "## 产物清单",
        "",
    ]
    lines += [f"- {'✓' if ok else '✗'} {name}" for name, ok in artifacts.items()]
    report_path.write_text("\n".join(lines) + "\n")
    return report_path
