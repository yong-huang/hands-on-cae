"""流水线编排：几何→网格→求解→后处理→报告，含产物清单断言。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

LABS = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(LABS / "14_elastic_beam"))

from minicae import geometry, mesher, post, solver


def eb_tip_deflection(E: float, P: float, length: float, height: float) -> float:
    """Euler-Bernoulli 解析挠度 PL³/(3EI)，I = h³/12（单位深）。"""
    inertia = height ** 3 / 12.0
    return P * length ** 3 / (3.0 * E * inertia)


def run(cfg: dict, base_dir: Path) -> dict:
    """端到端流水线：返回报告 dict（含产物清单与计时）。"""
    out_dir = base_dir / cfg["outputs"]["dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    geo = cfg["geometry"]
    timings: dict = {}
    artifacts: dict = {}

    # 1) 几何：cadquery 参数化 → STEP
    t0 = time.perf_counter()
    step_path = geometry.export_step(
        geo["length"], geo["height"], geo["thickness"],
        out_dir / "plate.step")
    timings["geometry"] = time.perf_counter() - t0
    artifacts["plate.step"] = step_path.exists()

    # 2) 网格：gmsh 读 STEP → 底面网格 → msh + MeshTri
    t0 = time.perf_counter()
    points, tris = mesher.mesh_from_step(
        step_path, cfg["mesh"]["size"], out_dir / "plate.msh")
    mesh = mesher.to_skfem(points, tris)
    timings["meshing"] = time.perf_counter() - t0
    artifacts["plate.msh"] = (out_dir / "plate.msh").exists()

    # 3) 求解：skfem 线弹性 + von Mises
    t0 = time.perf_counter()
    result = solver.solve_elasticity(
        mesh, cfg["material"]["E"], cfg["material"]["nu"],
        cfg["load"]["P"], geo["length"], geo["height"])
    timings["solving"] = time.perf_counter() - t0

    # 4) 后处理：VTU + pyvista PNG
    t0 = time.perf_counter()
    grid = post.skfem_to_pv(mesh, {"von_mises": result.von_mises_nodal,
                                   "disp": result.disp_nodal})
    vtu_path = out_dir / "plate.vtu"
    grid.save(vtu_path)
    png_path = post.render(grid, out_dir / "plate_post.png",
                           warp_factor=1.0)
    timings["postprocess"] = time.perf_counter() - t0
    artifacts["plate.vtu"] = vtu_path.exists()
    artifacts["plate_post.png"] = (png_path.exists()
                                   and png_path.stat().st_size > 10_000)

    # 5) 对照：P14 独立链路 + EB 解析
    import elastic_beam
    basis14, uh14, _ = elastic_beam.solve_beam(60, 12)
    tip_p14 = elastic_beam.tip_deflection(basis14, uh14)
    tip_eb = eb_tip_deflection(cfg["material"]["E"], cfg["load"]["P"],
                               geo["length"], geo["height"])

    report_path = post.write_report(
        out_dir / "report.md", cfg, timings,
        result.tip_deflection, abs(tip_p14), tip_eb, artifacts)
    artifacts["report.md"] = report_path.exists()

    rel_vs_p14 = abs(result.tip_deflection - abs(tip_p14)) / abs(tip_p14)
    return {
        "tip_fem": result.tip_deflection,
        "tip_p14": abs(tip_p14),
        "tip_eb": tip_eb,
        "rel_vs_p14": rel_vs_p14,
        "timings": timings,
        "artifacts": artifacts,
        "ndof": result.basis.N,
        "n_tris": int(mesh.t.shape[1]),
        "total_time": sum(timings.values()),
    }


def verify(result: dict) -> list[str]:
    """验收断言：产物存在 + 挠度对照 + 时限。返回失败清单（空=通过）。"""
    failures = []
    for name, ok in result["artifacts"].items():
        if not ok:
            failures.append(f"产物缺失或过小: {name}")
    if result["total_time"] >= 60.0:
        failures.append(f"全程 {result['total_time']:.1f}s 超出 60s 时限")
    if result["rel_vs_p14"] >= 0.01:
        failures.append(f"与 P14 独立链路相对差 {result['rel_vs_p14']:.3%} ≥1%")
    return failures


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv or argv[0] != "run" or len(argv) < 2:
        print("用法: python -m minicae run <config.yml>")
        return 2
    from minicae.config import load_config
    cfg = load_config(Path(argv[1]))
    result = run(cfg, Path(argv[1]).resolve().parent)
    print(f"流水线 {cfg['project']}：dofs={result['ndof']} "
          f"tris={result['n_tris']} 全程={result['total_time']:.1f}s")
    print("阶段计时:", {k: round(v, 2) for k, v in result["timings"].items()})
    print(f"端部挠度: FEM={result['tip_fem']:.5f} "
          f"P14={result['tip_p14']:.5f} EB={result['tip_eb']:.5f} "
          f"相对差={result['rel_vs_p14']:.3%}")
    failures = verify(result)
    for name, ok in result["artifacts"].items():
        print(f"  {'✓' if ok else '✗'} {name}")
    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print("验收通过：产物齐全、挠度对照 <1%、全程 <60s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
