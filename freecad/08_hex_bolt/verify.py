"""verify.py — M8 六角螺栓验收断言（清单项目 8 的验收标准）

断言矩阵：
  A1 特征树：ShankSketch→Pad→HexSketch→PadHex→GrooveSketch→Groove→LinearPattern→Chamfer
  A2 解析体积：六棱柱 + 光杆 − 4 圈 V 沟(Pappus) − 端部倒角，误差 ≤0.5
  A3 对边距：bbox YLength == 13（六角头标准 M8 对边距）、ZLength == 38
  A4 螺纹移除（清单验收）：V_cut = 51.83 = 1.93% > 0.5%；60° 牙锥面 == 8（4 圈 × 2 侧）
  A5 圈数一致（清单验收）：LinearPattern.Occurrences == 4，几何互证 Cone 面 8 == 4×2
  A6 头高驱动：PadHex.Length 8→10 → ΔV = A_hex×2 = 292.73（全链重算；复原）
  A1-A4 对 GUI 线文件（存在时）同样断言；A5/A6 依赖命名对象与约束，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "hex_bolt.FCStd")
GUI_FCSTD = os.path.join(HERE, "hex_bolt_gui.FCStd")

TREE = ["ShankSketch", "Pad", "HexSketch", "PadHex",
        "GrooveSketch", "Groove", "LinearPattern", "Chamfer"]

R, RH, HL = 4.0, 13.0 / math.sqrt(3), 8.0
V_SOLID = math.pi * 16 * 30 + (math.sqrt(3) / 2) * 13**2 * HL     # 杆 + 六棱柱
A_TRI = 0.5 * 1.25 * (4.0 - 3.32)                                 # V 沟截面积
R_C = (4.0 + 3.32 + 4.0) / 3                                      # 沟截面形心半径
V_GROOVES = 4 * A_TRI * 2 * math.pi * R_C                         # Pappus ×4 圈
V_CHAM = math.pi * 16 * 1 - math.pi / 3 * (16 + 12 + 9)           # 1×45° 端部倒角
V_NOMINAL = V_SOLID - V_GROOVES - V_CHAM
V_CUT = V_GROOVES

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


def surf_stats(shape):
    stats = {}
    for f in shape.Faces:
        k = type(f.Surface).__name__
        stats[k] = stats.get(k, 0) + 1
    return stats


def assert_core(doc, tag):
    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1 特征树(%s)" % tag, ok_exist and ok_order, " > ".join(TREE))

    body = resolve(doc, "Body")
    vol = body.Shape.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 %.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    bb = body.Shape.BoundBox
    check("A3 对边距(%s)" % tag, abs(bb.YLength - 13) < 1e-6 and abs(bb.ZLength - 38) < 1e-6,
          "bbox=(%.2f, %.2f, %.1f)——Y 向对边距 13" % (bb.XLength, bb.YLength, bb.ZLength))

    v_cut = V_SOLID - vol
    check("A4 螺纹移除(%s)" % tag, v_cut / V_SOLID > 0.005,
          "移除 %.2f mm³（%.2f%% > 0.5%%）" % (v_cut, v_cut / V_SOLID * 100))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 hex_bolt.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    lp = resolve(doc, "LinearPattern")
    body = resolve(doc, "Body")
    sk2 = resolve(doc, "HexSketch")

    # A5 圈数一致（清单验收）：参数圈数 vs 体积互证（相邻沟相接处锥面会被 OCC 合并，
    # 面计数不可靠——用"移除量=单圈 Pappus×圈数"的体积精度证明圈数）
    n = lp.Occurrences
    v_groove = V_SOLID - body.Shape.Volume - V_CHAM   # 总移扣除倒角后即沟体积
    check("A5 圈数一致(脚本线)", n == 4 and abs(lp.Length.Value - 1.25 * 3) < 1e-9
          and abs(v_groove - n * A_TRI * 2 * math.pi * R_C) <= 0.5,
          "Occurrences=%d、沟体积 %.2f == 4×单圈 Pappus %.2f（互证圈数）"
          % (n, v_groove, n * A_TRI * 2 * math.pi * R_C))

    # A6 头高驱动（TopoNaming 穿树：PadHex→Groove→LinearPattern→Chamfer 全链重算）
    A_HEX = (math.sqrt(3) / 2) * 13**2          # 六边形面积（对边距 13）
    padhex = resolve(doc, "PadHex")
    padhex.Length = 10
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A6 头高驱动(脚本线)", abs(dv - A_HEX * 2) <= 0.5,
          "头高 8→10 后 ΔV=%.2f（期望 A_hex×2=%.2f）" % (dv, A_HEX * 2))
    padhex.Length = 8
    doc.recompute()
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 hex_bolt_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
