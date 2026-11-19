"""build.py — 90° 弯管接头：AdditivePipe 扫掠 + AdditiveLoft 过渡锥 + 表达式跨草图绑定

路径（XY 面）：直段 L1=40 → 90° 弧 BendR=30（端点相切连接）→ 竖直段 L2=40。
管截面 CircleSketch（YZ 面）Ø20（PipeR）；过渡锥 FlangeSketch 在 x=-12（大端 FlangeR），
Ruled Loft 与管相接；表达式 FlangeR = 1.5 × PipeR 让法兰口跟随管径。
体积解析 = π r² (L1 + πR/2 + L2) + π h/3 (Rf² + Rf·r + r²)。
GUI 线等价操作见 README Quick Start。运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

L1, L2, BEND_R = 40.0, 40.0, 30.0
PIPE_R, FLANGE_H = 10.0, 12.0
FLANGE_RATIO = 1.5                                            # FlangeR = PipeR × 1.5


def build():
    doc = App.newDocument("pipe_bend")
    body = doc.addObject("PartDesign::Body", "Body")

    # ---- 1. 路径：相切链 13 DoF 恰好配平（改 BendR 全线自动重解）----
    path = body.newObject("Sketcher::SketchObject", "PathSketch")
    ln1 = path.addGeometry(Part.LineSegment(App.Vector(0, 0, 0), App.Vector(L1, 0, 0)), False)
    arc = path.addGeometry(Part.ArcOfCircle(
        Part.Circle(App.Vector(L1, BEND_R, 0), App.Vector(0, 0, 1), BEND_R),
        -math.pi / 2, 0), False)
    ln2 = path.addGeometry(Part.LineSegment(App.Vector(L1 + BEND_R, BEND_R, 0),
                                            App.Vector(L1 + BEND_R, BEND_R + L2, 0)), False)
    path.addConstraint(C('Horizontal', ln1))
    path.addConstraint(C('Vertical', ln2))
    path.addConstraint(C('Coincident', ln1, 1, -1, 1))
    path.addConstraint(C('Tangent', ln1, 2, arc, 1))          # 端点相切（自带重合）
    path.addConstraint(C('Tangent', arc, 2, ln2, 1))
    i = path.addConstraint(C('Radius', arc, BEND_R)); path.renameConstraint(i, "BendR")
    i = path.addConstraint(C('DistanceX', ln1, 1, ln1, 2, L1)); path.renameConstraint(i, "L1")
    i = path.addConstraint(C('DistanceY', ln2, 1, ln2, 2, L2)); path.renameConstraint(i, "L2")
    doc.recompute()

    # ---- 2. 管截面：YZ 面 Ø20（DoF=0）----
    prof = body.newObject("Sketcher::SketchObject", "CircleSketch")
    yz = [f for f in body.Origin.OriginFeatures if "YZ" in f.Name][0]
    prof.AttachmentSupport = [(yz, "")]
    prof.MapMode = "FlatFace"
    g = prof.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), PIPE_R), False)
    prof.addConstraint(C('Coincident', g, 3, -1, 1))
    i = prof.addConstraint(C('Radius', g, PIPE_R)); prof.renameConstraint(i, "PipeR")
    doc.recompute()

    # ---- 3. 扫掠 ----
    pipe = body.newObject("PartDesign::AdditivePipe", "Pipe")
    pipe.Profile = prof
    pipe.Spine = (path, ["Edge1", "Edge2", "Edge3"])
    doc.recompute()

    # ---- 4. 过渡锥大端（x=-12；AttachmentOffset 的 local Z 才是全局 X）----
    fl = body.newObject("Sketcher::SketchObject", "FlangeSketch")
    fl.AttachmentSupport = [(yz, "")]
    fl.MapMode = "FlatFace"
    fl.AttachmentOffset = App.Placement(App.Vector(0, 0, -FLANGE_H), App.Rotation())
    g2 = fl.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1),
                                    PIPE_R * FLANGE_RATIO), False)
    fl.addConstraint(C('Coincident', g2, 3, -1, 1))
    i = fl.addConstraint(C('Radius', g2, PIPE_R * FLANGE_RATIO))
    fl.renameConstraint(i, "FlangeR")
    # 表达式引擎：法兰口半径跨草图跟随管半径
    fl.setExpression("Constraints.FlangeR", "CircleSketch.Constraints.PipeR * %s" % FLANGE_RATIO)
    doc.recompute()

    # ---- 5. Ruled Loft：圆台过渡 ----
    loft = body.newObject("PartDesign::AdditiveLoft", "Loft")
    loft.Profile = fl
    loft.Sections = [prof]
    loft.Ruled = True
    doc.recompute()
    return doc, body, path, prof, fl


def main():
    doc, body, path, prof, fl = build()
    out = os.path.join(HERE, "pipe_bend.FCStd")
    doc.saveAs(out)
    s = body.Shape
    print("saved: %s" % out)
    print("path Full=%s solve=%d | vol=%.2f valid=%s solids=%d"
          % (path.FullyConstrained, path.solve(), s.Volume, s.isValid(), len(s.Solids)))


main()
