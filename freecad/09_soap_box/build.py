"""build.py — 香皂盒外壳：圆角矩形截面 AdditiveLoft 放样 + Thickness 顶面开口薄壳

截面驱动的直筒外形（底/顶同截面 100×60 R12，高 25），顶面开口抽壁 2.5。
体积解析（壳 = 外柱 − 内腔）：V = A_out×25 − A_cav×(25−t)，圆角矩形面积 A = L·W − (4−π)R²。
GUI 线的等价操作（Surface 工作台路径与 fallback 说明）见 README Quick Start。
运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

L, W, R, H = 100.0, 60.0, 12.0, 25.0          # 截面 100×60 R12，高 25
SHELL_T = 2.5                                  # 壁厚


def rounded_rect_sketch(body, name, z):
    """显式 4 直线+4 圆弧圆角矩形（项目 4 方案），DoF=0"""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.Placement = App.Placement(App.Vector(0, 0, z), App.Rotation())
    Li, Wi = L - 2 * R, W - 2 * R
    b = sk.addGeometry(Part.LineSegment(App.Vector(R, 0, 0), App.Vector(R + Li, 0, 0)), False)
    br = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(App.Vector(L - R, R, 0), App.Vector(0, 0, 1), R), -math.pi / 2, 0), False)
    rt = sk.addGeometry(Part.LineSegment(App.Vector(L, R, 0), App.Vector(L, R + Wi, 0)), False)
    tr = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(App.Vector(L - R, W - R, 0), App.Vector(0, 0, 1), R), 0, math.pi / 2), False)
    t = sk.addGeometry(Part.LineSegment(App.Vector(L - R, W, 0), App.Vector(R, W, 0)), False)
    tl = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(App.Vector(R, W - R, 0), App.Vector(0, 0, 1), R), math.pi / 2, math.pi), False)
    lf = sk.addGeometry(Part.LineSegment(App.Vector(0, W - R, 0), App.Vector(0, R, 0)), False)
    bl = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(App.Vector(R, R, 0), App.Vector(0, 0, 1), R), math.pi, 1.5 * math.pi), False)
    loop = [b, br, rt, tr, t, tl, lf, bl]
    for i in range(8):
        sk.addConstraint(C('Tangent', loop[i], 2, loop[(i + 1) % 8], 1))
    sk.addConstraint(C('Horizontal', b))
    sk.addConstraint(C('Horizontal', t))
    sk.addConstraint(C('Vertical', rt))
    sk.addConstraint(C('Vertical', lf))
    sk.addConstraint(C('DistanceX', -1, 1, bl, 3, R))
    sk.addConstraint(C('DistanceY', -1, 1, bl, 3, R))
    i = sk.addConstraint(C('DistanceX', b, 1, b, 2, Li)); sk.renameConstraint(i, "SpanX")
    i = sk.addConstraint(C('DistanceY', rt, 1, rt, 2, Wi)); sk.renameConstraint(i, "SpanY")
    for n, a in enumerate((br, tr, tl, bl)):
        i = sk.addConstraint(C('Radius', a, R)); sk.renameConstraint(i, "R%d" % n)
    return sk


def build():
    doc = App.newDocument("soap_box")
    body = doc.addObject("PartDesign::Body", "Body")

    s1 = rounded_rect_sketch(body, "BottomSketch", 0)
    doc.recompute()
    s2 = rounded_rect_sketch(body, "TopSketch", H)
    doc.recompute()

    # ---- 放样（截面驱动外形；Ruled 直纹过渡）----
    loft = body.newObject("PartDesign::AdditiveLoft", "Loft")
    loft.Profile = s1
    loft.Sections = [s2]
    loft.Ruled = True
    doc.recompute()

    # ---- 顶面开口抽壳（壁厚）----
    cand, area = None, 0.0
    for fi, f in enumerate(loft.Shape.Faces):
        if (isinstance(f.Surface, Part.Plane)
                and abs(f.BoundBox.ZMax - H) < 1e-6
                and abs(f.BoundBox.ZMin - H) < 1e-6 and f.Area > area):
            area, cand = f.Area, "Face%d" % (fi + 1)
    th = body.newObject("PartDesign::Thickness", "Thickness")
    th.Base = (loft, [cand])
    th.Value = SHELL_T
    doc.recompute()
    return doc, body, s1


def main():
    doc, body, s1 = build()
    out = os.path.join(HERE, "soap_box.FCStd")
    doc.saveAs(out)
    s = body.Shape
    a_out = L * W - (4 - math.pi) * R * R
    a_cav = (L - 5) * (W - 5) - (4 - math.pi) * (R - SHELL_T) ** 2
    v_expect = a_out * H - a_cav * (H - SHELL_T)
    print("saved: %s" % out)
    print("vol=%.2f expect=%.2f valid=%s closed=%s solids=%d"
          % (s.Volume, v_expect, s.isValid(),
             s.Shells and s.Shells[0].isClosed() if s.Shells else False, len(s.Solids)))


main()
