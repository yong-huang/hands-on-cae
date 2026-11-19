"""verify.py — 参数化散热法兰盘验收断言（清单项目 7 的验收标准）

断言矩阵：
  A1 参数中心+特征树：Spreadsheet 七别名在位；树序 BaseSketch→Pad→Thickness→
     HoleSketch→Pocket→PolarPattern
  A2 解析体积：π[(R²−r²)h − ((R−t)²−(r+t)²)(h−t)] − N·π(D/2)²t = 8790π，误差 ≤0.5
  A3 表达式绑定生效：OuterDia/BoreDia datum 与别名值一致（≈绑定而非巧合）
  A4 孔数驱动（清单验收原文）：改 Params.HoleN 6→8 → recompute → 圆柱面 r5 6→8
     且体积下降 2×π×5²×3=471.24；恢复 6 → 复原
  A5 孔径驱动：Params.HoleD 10→12 → ΔV = −6π(6²−5²)×3 = −622.04（复原）；
     外径驱动：Params.OuterD 100→110 → ΔV = +1785π = 5607.74（复原）
  A1-A3 对 GUI 线文件（存在时）同样断言；A4/A5 依赖 Spreadsheet，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "param_flange.FCStd")
GUI_FCSTD = os.path.join(HERE, "param_flange_gui.FCStd")

TREE = ["BaseSketch", "Pad", "Thickness", "HoleSketch", "Pocket", "PolarPattern"]
ALIASES = ["OuterD", "BoreD", "Thick", "ShellT", "HoleD", "PcdD", "HoleN"]

R, r, h, t, D, N = 50.0, 20.0, 10.0, 3.0, 10.0, 6
V_NOMINAL = (math.pi * ((R**2 - r**2) * h - ((R - t)**2 - (r + t)**2) * (h - t))
             - N * math.pi * (D / 2)**2 * t)                      # 8790π
DV_HOLEN = -2 * math.pi * (D / 2)**2 * t                         # HoleN 6→8
DV_HOLED = -N * math.pi * (6**2 - 5**2) * t                      # HoleD 10→12
R2 = 55.0
V_OUTER_110 = (math.pi * ((R2**2 - r**2) * h - ((R2 - t)**2 - (r + t)**2) * (h - t))
               - N * math.pi * (D / 2)**2 * t)
DV_OUTER = V_OUTER_110 - V_NOMINAL

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()


def resolve(doc, name):
    o = doc.getObject(name)
    if o is not None:
        return o
    return next((o for o in doc.Objects if o.Label == name), None)


def cyl_stats(shape):
    stats = {}
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Cylinder):
            continue
        key = round(f.Surface.Radius, 1)
        stats[key] = stats.get(key, 0) + 1
    return stats


def assert_core(doc, tag):
    sheet = resolve(doc, "Params")
    ok_alias = sheet is not None and all(sheet.getAlias and hasattr(sheet, a) for a in ALIASES)
    check("A1a 参数中心(%s)" % tag, ok_alias,
          "别名 %s" % ", ".join(a for a in ALIASES if hasattr(sheet, a)))

    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1b 特征树(%s)" % tag, ok_exist and ok_order, " > ".join(TREE))

    body = resolve(doc, "Body")
    vol = body.Shape.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 8790π=%.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    sk = resolve(doc, "BaseSketch")
    ok3 = abs(sk.getDatum("OuterDia").Value - 100) < 1e-9 and abs(sk.getDatum("BoreDia").Value - 40) < 1e-9
    check("A3 表达式绑定(%s)" % tag, ok3,
          "OuterDia=%s BoreDia=%s（由 Params 驱动）" % (sk.getDatum("OuterDia"), sk.getDatum("BoreDia")))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 param_flange.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    body = resolve(doc, "Body")
    sheet = resolve(doc, "Params")

    def cyl5():
        return cyl_stats(body.Shape).get(5.0, 0)

    # A4 孔数驱动（清单验收原文）
    v6 = body.Shape.Volume
    sheet.set("B7", "8")
    doc.recompute()
    v8 = body.Shape.Volume
    check("A4 孔数驱动(脚本线)", cyl5() == 8 and abs((v8 - v6) - DV_HOLEN) <= 0.5 and v8 < v6,
          "HoleN 6→8：r5 圆柱面=%d、ΔV=%.2f（期望 %.2f，体积下降）" % (cyl5(), v8 - v6, DV_HOLEN))
    sheet.set("B7", "6")
    doc.recompute()
    check("A4b 恢复(脚本线)", cyl5() == 6 and abs(body.Shape.Volume - v6) <= 0.5,
          "恢复 HoleN=6：r5=%d、体积复原" % cyl5())

    # A5 孔径驱动
    sheet.set("B5", "12")
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A5a 孔径驱动(脚本线)", abs(dv - DV_HOLED) <= 0.5,
          "HoleD 10→12 后 ΔV=%.2f（期望 %.2f）" % (dv, DV_HOLED))
    sheet.set("B5", "10")
    doc.recompute()

    # A5b 外径驱动（抽壳面引用存活性一并受检）
    sheet.set("B1", "110")
    doc.recompute()
    bb = body.Shape.BoundBox
    dv = body.Shape.Volume - V_NOMINAL
    check("A5b 外径驱动(脚本线)", abs(bb.XLength - 110) < 1e-6 and abs(dv - DV_OUTER) <= 0.5,
          "OuterD 100→110：bbox=%.0f、ΔV=%.2f（期望 %.2f）" % (bb.XLength, dv, DV_OUTER))
    sheet.set("B1", "100")
    doc.recompute()
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 param_flange_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
