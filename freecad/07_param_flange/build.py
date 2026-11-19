"""build.py — 参数化散热法兰盘：Spreadsheet 全局参数 + 表达式绑定 + 极轴阵列 + 抽壳

参数中心：Spreadsheet「Params」七个别名（OuterD/BoreD/Thick/ShellT/HoleD/PcdD/HoleN），
所有草图约束与特征参数用表达式绑定别名——改一个单元格，全模型联动。
特征树：BaseSketch→Pad → Thickness(顶面开口抽壳) → HoleSketch→Pocket → PolarPattern。
关键顺序：抽壳放在阵列**之前**——改 HoleN 重建阵列时不会动摇抽壳的面引用。
体积解析（抽壳语义：开口顶面向内偏 t，腔=(R−t)..(r+t) × (h−t)）：
  V = π[(R²−r²)h − ((R−t)²−(r+t)²)(h−t)] − N×π×(D/2)²×t
GUI 线等价操作见 README Quick Start。运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

OUTER_D, BORE_D, THICK, SHELL_T = 100.0, 40.0, 10.0, 3.0
HOLE_D, PCD_D, HOLE_N = 10.0, 70.0, 6


def build():
    doc = App.newDocument("param_flange")
    body = doc.addObject("PartDesign::Body", "Body")
    C = Sketcher.Constraint

    # ---- 0. 参数中心 ----
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    for row, (name, val) in enumerate(
            [("OuterD", OUTER_D), ("BoreD", BORE_D), ("Thick", THICK),
             ("ShellT", SHELL_T), ("HoleD", HOLE_D), ("PcdD", PCD_D), ("HoleN", HOLE_N)],
            start=1):
        sheet.set("A%d" % row, name)
        sheet.set("B%d" % row, str(val))
        sheet.setAlias("B%d" % row, name)
    doc.recompute()

    # ---- 1. 环形基体（约束绑别名）----
    sk = body.newObject("Sketcher::SketchObject", "BaseSketch")
    go = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), OUTER_D / 2), False)
    gb = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), BORE_D / 2), False)
    sk.addConstraint(C('Coincident', go, 3, -1, 1))
    sk.addConstraint(C('Coincident', gb, 3, go, 3))
    i = sk.addConstraint(C('Diameter', go, OUTER_D)); sk.renameConstraint(i, "OuterDia")
    i = sk.addConstraint(C('Diameter', gb, BORE_D)); sk.renameConstraint(i, "BoreDia")
    sk.setExpression("Constraints.OuterDia", "Params.OuterD")
    sk.setExpression("Constraints.BoreDia", "Params.BoreD")
    doc.recompute()
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = THICK
    pad.setExpression("Length", "Params.Thick")
    doc.recompute()

    # ---- 2. 抽壳：开口=顶面大平面（先于阵列，改孔数不摇它的面引用）----
    cand, area = None, 0.0
    for fi, f in enumerate(pad.Shape.Faces):
        if (isinstance(f.Surface, Part.Plane)
                and abs(f.BoundBox.ZMax - THICK) < 1e-6
                and abs(f.BoundBox.ZMin - THICK) < 1e-6 and f.Area > area):
            area, cand = f.Area, "Face%d" % (fi + 1)
    th = body.newObject("PartDesign::Thickness", "Thickness")
    th.Base = (pad, [cand])
    th.Value = SHELL_T
    th.setExpression("Value", "Params.ShellT")
    doc.recompute()

    # ---- 3. 单孔（挂底面，反向穿透；尺寸绑别名）----
    sk2 = body.newObject("Sketcher::SketchObject", "HoleSketch")
    gh = sk2.addGeometry(Part.Circle(App.Vector(PCD_D / 2, 0, 0),
                                     App.Vector(0, 0, 1), HOLE_D / 2), False)
    sk2.addConstraint(C('PointOnObject', gh, 3, -1))
    i = sk2.addConstraint(C('DistanceX', gh, 3, PCD_D / 2)); sk2.renameConstraint(i, "HoleX")
    i = sk2.addConstraint(C('Diameter', gh, HOLE_D)); sk2.renameConstraint(i, "HoleDia")
    sk2.setExpression("Constraints.HoleX", "Params.PcdD / 2")
    sk2.setExpression("Constraints.HoleDia", "Params.HoleD")
    doc.recompute()
    poc = body.newObject("PartDesign::Pocket", "Pocket")
    poc.Profile = sk2
    poc.Type = "ThroughAll"
    poc.Reversed = True                       # 草图挂 z=0 底面，材料在 +Z
    doc.recompute()

    # ---- 4. 极轴阵列（Occurrences 绑别名；无头下 Tip 不自动前进，需显式设置）----
    pp = body.newObject("PartDesign::PolarPattern", "PolarPattern")
    zax = [f for f in body.Origin.OriginFeatures if f.Name.startswith("Z_Axis")][0]
    pp.Axis = (zax, [""])
    pp.Originals = [poc]
    pp.Angle = 360.0
    pp.Occurrences = HOLE_N
    pp.setExpression("Occurrences", "Params.HoleN")
    doc.recompute()
    body.Tip = pp
    doc.recompute()
    return doc, body, sheet


def main():
    doc, body, sheet = build()
    out = os.path.join(HERE, "param_flange.FCStd")
    doc.saveAs(out)
    s = body.Shape
    print("saved: %s" % out)
    print("vol=%.2f valid=%s tip=%s" % (s.Volume, s.isValid(), body.Tip.Name))


main()
