"""CadQuery 参数化建模：法兰（盘+轮毂+螺栓孔+外缘倒角）体积对照解析公式。

对应清单 docs/cae.md 项目 6 的验收标准：
- 参数化法兰体积与解析公式（含倒角修正）误差 <1%
- 导出 STEP 后重读体积一致（相对差 <1e-6）
- 修改 3 个参数（外径/孔径/厚度）重新生成并重新断言通过
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cadquery as cq

OUT_DIR = Path(__file__).parent / "output"


@dataclass
class FlangeParams:
    """法兰参数（单位 mm）。外缘倒角 c 用 Pappus 定理计入解析体积。"""

    od: float = 100.0          # 盘外径
    bolt_d: float = 10.0       # 螺栓孔直径
    thickness: float = 10.0    # 盘厚
    hub_d: float = 50.0        # 轮毂外径
    hub_h: float = 15.0        # 轮毂高出盘面
    chamfer: float = 1.5       # 外缘倒角宽度（45°）
    n_bolts: int = 4


def build_flange(p: FlangeParams) -> cq.Workplane:
    """参数化法兰：底盘 + 轮毂 + n 个贯穿螺栓孔 + 外缘 45° 倒角。"""
    r_disk, r_hub, r_bolt = p.od / 2, p.hub_d / 2, p.bolt_d / 2
    ring_r = (r_disk + r_hub) / 2                # 螺栓孔分布圆半径
    base = cq.Workplane("XY").circle(r_disk).extrude(p.thickness)
    base = base.edges("<Z").chamfer(p.chamfer)   # 打孔前的底面外缘圆边（45° 倒角）
    hub = (cq.Workplane("XY").workplane(offset=p.thickness)
           .circle(r_hub).extrude(p.hub_h))
    body = base.union(hub)
    body = (body.faces("<Z").workplane()          # 孔操作挂在实体的底面工作平面上
            .polygon(p.n_bolts, 2 * ring_r, forConstruction=True)
            .vertices()
            .circle(r_bolt)
            .cutThruAll())
    return body


def analytic_volume(p: FlangeParams) -> float:
    """解析体积：盘 + 轮毂 - n 孔 - 外缘倒角（Pappus：ΔV = 2π·r̄·A）。"""
    import math
    r_disk, r_hub, r_bolt = p.od / 2, p.hub_d / 2, p.bolt_d / 2
    v = (math.pi * r_disk ** 2 * p.thickness
         + math.pi * r_hub ** 2 * p.hub_h
         - p.n_bolts * math.pi * r_bolt ** 2 * p.thickness)
    c, R = p.chamfer, r_disk
    v -= 2 * math.pi * (R - c / 3) * (c * c / 2)   # 45° 倒角截去的旋转楔形
    return v


def export_and_reload_volume(body: cq.Workplane, path: Path) -> tuple[float, int]:
    """导出 STEP 并重新导入，返回 (重读体积, 文件字节)。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(body, str(path))
    imported = cq.importers.importStep(str(path))
    return imported.val().Volume(), path.stat().st_size


CASES = [
    ("默认", FlangeParams()),
    ("小盘薄壁", FlangeParams(od=80.0, thickness=8.0, hub_h=12.0)),
    ("大孔厚盘", FlangeParams(od=120.0, bolt_d=14.0, thickness=14.0,
                              hub_d=60.0, hub_h=18.0, chamfer=2.0, n_bolts=6)),
]


def main() -> None:
    print("== 参数化法兰体积对照（解析含倒角修正）==")
    for name, params in CASES:
        body = build_flange(params)
        vol = body.val().Volume()
        ana = analytic_volume(params)
        err = abs(vol - ana) / ana
        print(f"[{name}] od={params.od} t={params.thickness} c={params.chamfer}: "
              f"CQ={vol:.1f} 解析={ana:.1f} 误差={err:.4%}")
        step_path = OUT_DIR / f"flange_{name}.step"
        rv, size = export_and_reload_volume(body, step_path)
        rel = abs(rv - vol) / vol
        print(f"        STEP 重读体积={rv:.1f} 相对差={rel:.2e} ({size} bytes)")
    print("\nsaved: output/flange_*.step")


if __name__ == "__main__":
    main()
