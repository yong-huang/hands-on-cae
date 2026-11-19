"""verify.py — L 安装支架验收断言（清单项目 4 的验收标准）

断言矩阵：
  A1 特征树：BaseSketch→Pad→WallSketch→PadWall→WindowSketch→Pocket→HoleSketch→Hole→Chamfer 按序挂链
     （按内部 Name 解析，GUI 线回退按 Label 匹配——GUI 里只能改 Label，改不了内部 Name）
  A2 解析体积：底板(圆角矩形) + 立板 − 减重窗 − 4×(直段+沉头锥+118°钻尖) − 顶棱倒角，误差 ≤0.5
  A3 Hole 特征参数：Diameter==5（清单验收）、沉头 Ø9×90°、Depth 10
  A4 圆柱面统计：半径 2.5 的孔圆柱面 == 4（清单验收）、半径 8 的底板圆角圆柱面 == 4
  A5 长度驱动：BaseL 80→90 → ΔV = +10×60×12 = +7200（改内存不落盘，复原）
  A6 圆角驱动：FilletR0..3 8→10 → ΔV = −4×36×(1−π/4)×12 ≈ −370.83（复原）
  A1-A4 对 GUI 线文件（存在时）同样断言；A5/A6 依赖命名约束，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "l_bracket.FCStd")
GUI_FCSTD = os.path.join(HERE, "l_bracket_gui.FCStd")

TREE = ["BaseSketch", "Pad", "WallSketch", "PadWall",
        "WindowSketch", "Pocket", "HoleSketch", "Hole", "Chamfer"]

TIP_H = 2.5 / math.tan(math.radians(59))                      # 118° 钻尖锥高
PER_HOLE = (math.pi * 2.5**2 * 8                              # 直段 z 2..10
            + (2 * math.pi / 3) * (4.5**2 + 4.5 * 2.5 + 2.5**2)   # 沉头圆台 Ø9×90°
            + math.pi * 2.5**2 * TIP_H / 3)                   # 钻尖锥
V_NOMINAL = ((80 * 60 - 256 * (1 - math.pi / 4)) * 12         # 底板（四角 R8）
             + 8 * 60 * 48                                    # 立板
             - 8 * 20 * 20                                    # 减重窗
             - 4 * PER_HOLE                                   # 4×M5 沉头孔
             - 240)                                           # 两条顶棱倒角
DV_BASEL = 10 * 60 * 12                                       # BaseL 80→90
DV_FILLET = -4 * 36 * (1 - math.pi / 4) * 12                  # R 8→10 ×4 角

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()


def cyl_stats(shape):
    """只统计真正的圆柱面（圆锥面也有 Radius 属性，需 isinstance 排除）"""
    stats = {}
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Cylinder):
            continue
        key = round(f.Surface.Radius, 1)
        stats[key] = stats.get(key, 0) + 1
    return stats


def resolve(doc, name):
    """按内部 Name 精确匹配，GUI 线回退按 Label 匹配（GUI 只能改 Label）"""
    o = doc.getObject(name)
    if o is not None:
        return o
    return next((o for o in doc.Objects if o.Label == name), None)


def assert_core(doc, tag):
    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1 特征树(%s)" % tag, ok_exist and ok_order,
          " > ".join(n if o is None else o.Name for n, o in zip(TREE, objs)))

    body = resolve(doc, "Body")
    vol = body.Shape.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 %.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    hole = resolve(doc, "Hole")
    dia, depth, csk = hole.Diameter.Value, hole.Depth.Value, hole.HoleCutDiameter.Value
    ok3 = (abs(dia - 5) < 1e-9 and hole.DepthType == "Dimension"
           and abs(depth - 10) < 1e-9
           and hole.HoleCutType == "Countersink"
           and abs(csk - 9) < 1e-9)
    check("A3 Hole 参数(%s)" % tag, ok3,
          "Ø%s 深%s %s 沉头Ø%s×%s°" % (dia, depth, hole.DepthType, csk,
                                       hole.HoleCutCountersinkAngle))

    stats = cyl_stats(body.Shape)
    ok4 = stats.get(2.5, 0) == 4 and stats.get(8.0, 0) == 4
    check("A4 圆柱面(%s)" % tag, ok4,
          "按半径 %s（期望孔 r2.5×4、圆角 r8×4）" % stats)


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 l_bracket.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    sk = doc.getObject("BaseSketch")
    body = doc.getObject("Body")

    # A5 长度驱动（TopoNaming：草图 → Pad → 全链重算）。
    # 驱动的是切点跨距 BaseSpanX：跨距 64→74 ⇔ 板长 80→90，ΔV 同为 +7200
    sk.setDatum("BaseSpanX", App.Units.Quantity("74 mm"))
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A5 长度驱动(脚本线)", abs(dv - DV_BASEL) <= 0.5,
          "跨距 64→74（板长 80→90）后 ΔV=%.2f（期望 +7200）" % dv)
    sk.setDatum("BaseSpanX", App.Units.Quantity("64 mm"))
    doc.recompute()

    # A6 圆角驱动：R 8→10 ×4，跨距同步收缩（外形 80×60 不变）→ 纯角部面积效应
    for n in range(4):
        sk.setDatum("FilletR%d" % n, App.Units.Quantity("10 mm"))
    sk.setDatum("BaseSpanX", App.Units.Quantity("60 mm"))
    sk.setDatum("BaseSpanY", App.Units.Quantity("40 mm"))
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A6 圆角驱动(脚本线)", abs(dv - DV_FILLET) <= 0.5,
          "R 8→10（跨距 64→60 / 44→40 保持外形）后 ΔV=%.2f（期望 %.2f）" % (dv, DV_FILLET))
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 l_bracket_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
