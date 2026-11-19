"""build.py — L 安装支架：底板(80×60×12, 四角 R8) + 立板(8×60×48) + 减重窗 + 4×M5 沉头孔 + 顶棱倒角

特征树（9 节点，顺序即重算链）：
  BaseSketch→Pad → WallSketch→PadWall → WindowSketch→Pocket(穿透) → HoleSketch→Hole(Ø5 沉头) → Chamfer(2×45°)
体积解析：底板 (4800−256+64π)×12 + 立板 23040 − 窗 3200
  − 4×[50π + (2π/3)×37.75 + π×2.5²×(2.5/tan59°)/3]（直段+沉头锥+118°钻尖）− 倒角 240
GUI 线的等价操作（外部几何借边/草图圆角/特征顺序）见 README Quick Start。

运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

BASE_L, BASE_W, BASE_T = 80.0, 60.0, 12.0   # 底板
WALL_T, WALL_H = 8.0, 48.0                  # 立板厚/净高（叠在底板上，总高 60）
WIN_Y, WIN_Z = 20.0, 20.0                   # 减重窗：y 15..35，z 30..50
HOLE_DIA, HOLE_DEPTH = 5.0, 10.0            # M5 盲孔
HOLE_CSK_DIA, HOLE_CSK_ANG = 9.0, 90.0      # 沉头
FILLET_R = 8.0                              # 底板四角圆角
CHAM_SIZE = 2.0                             # 立板顶棱倒角
HOLE_POS = [(12, 12), (68, 12), (12, 48), (68, 48)]


def build():
    doc = App.newDocument("l_bracket")
    body = doc.addObject("PartDesign::Body", "Body")

    # ---- 1. 底板草图：圆角矩形（4 直线 + 4 圆弧显式构造，端点相切合一）----
    # 不用 sk.fillet()：无头模式下它会删掉引用修剪端点的尺寸约束，几何也会解歪。
    # 显式构造 + 端点相切，36 个自由度被 36 条约束精确配平（DoF=0）。
    sk = body.newObject("Sketcher::SketchObject", "BaseSketch")
    R = FILLET_R
    L_in, W_in = BASE_L - 2 * R, BASE_W - 2 * R          # 切点跨距 64 / 44

    def corner_arc(cx, cy, a0, a1):
        return sk.addGeometry(Part.ArcOfCircle(
            Part.Circle(App.Vector(cx, cy, 0), App.Vector(0, 0, 1), R), a0, a1), False)

    b = sk.addGeometry(Part.LineSegment(App.Vector(R, 0, 0),
                                        App.Vector(R + L_in, 0, 0)), False)
    br = corner_arc(BASE_L - R, R, -math.pi / 2, 0)               # 右下角
    rt = sk.addGeometry(Part.LineSegment(App.Vector(BASE_L, R, 0),
                                         App.Vector(BASE_L, R + W_in, 0)), False)
    tr = corner_arc(BASE_L - R, BASE_W - R, 0, math.pi / 2)       # 右上角
    t = sk.addGeometry(Part.LineSegment(App.Vector(BASE_L - R, BASE_W, 0),
                                        App.Vector(R, BASE_W, 0)), False)
    tl = corner_arc(R, BASE_W - R, math.pi / 2, math.pi)          # 左上角
    lf = sk.addGeometry(Part.LineSegment(App.Vector(0, BASE_W - R, 0),
                                         App.Vector(0, R, 0)), False)
    bl = corner_arc(R, R, math.pi, 1.5 * math.pi)                 # 左下角
    loop = [b, br, rt, tr, t, tl, lf, bl]
    for i in range(8):
        sk.addConstraint(C('Tangent', loop[i], 2, loop[(i + 1) % 8], 1))
    sk.addConstraint(C('Horizontal', b))
    sk.addConstraint(C('Horizontal', t))
    sk.addConstraint(C('Vertical', rt))
    sk.addConstraint(C('Vertical', lf))
    sk.addConstraint(C('DistanceX', -1, 1, bl, 3, R))             # 左下圆心钉 (R,R)
    sk.addConstraint(C('DistanceY', -1, 1, bl, 3, R))
    i = sk.addConstraint(C('DistanceX', b, 1, b, 2, L_in))
    sk.renameConstraint(i, "BaseSpanX")
    i = sk.addConstraint(C('DistanceY', rt, 1, rt, 2, W_in))
    sk.renameConstraint(i, "BaseSpanY")
    for n, a in enumerate((br, tr, tl, bl)):
        i = sk.addConstraint(C('Radius', a, R))
        sk.renameConstraint(i, "FilletR%d" % n)

    # ---- 2. 底板 Pad ----
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = BASE_T
    doc.recompute()

    # ---- 3. 立板：XY 面 @z=12 草图 → Pad 48 ----
    sk2 = body.newObject("Sketcher::SketchObject", "WallSketch")
    sk2.Placement = App.Placement(App.Vector(0, 0, BASE_T), App.Rotation())
    wpts = [(0, 0), (WALL_T, 0), (WALL_T, 60), (0, 60)]
    wl = [sk2.addGeometry(Part.LineSegment(App.Vector(*wpts[i], 0),
                                           App.Vector(*wpts[(i + 1) % 4], 0)), False)
          for i in range(4)]
    for i in range(4):
        sk2.addConstraint(C('Coincident', wl[i], 2, wl[(i + 1) % 4], 1))
    sk2.addConstraint(C('Coincident', wl[0], 1, -1, 1))
    sk2.addConstraint(C('Horizontal', wl[0]))
    sk2.addConstraint(C('Horizontal', wl[2]))
    sk2.addConstraint(C('Vertical', wl[1]))
    sk2.addConstraint(C('Vertical', wl[3]))
    sk2.addConstraint(C('DistanceX', wl[0], 1, wl[0], 2, WALL_T))
    sk2.addConstraint(C('DistanceY', wl[1], 1, wl[1], 2, 60))
    pad2 = body.newObject("PartDesign::Pad", "PadWall")
    pad2.Profile = sk2
    pad2.Length = WALL_H
    doc.recompute()

    # ---- 4. 减重窗：挂 YZ 平面（x=0，窗看立板 y-z 面），双side穿透 ----
    sk3 = body.newObject("Sketcher::SketchObject", "WindowSketch")
    yz = [f for f in body.Origin.OriginFeatures if "YZ" in f.Name][0]
    sk3.AttachmentSupport = [(yz, "")]
    sk3.MapMode = "FlatFace"
    wc = [(15, 30), (15 + WIN_Y, 30), (15 + WIN_Y, 30 + WIN_Z), (15, 30 + WIN_Z)]
    wr = [sk3.addGeometry(Part.LineSegment(App.Vector(*wc[i], 0),
                                           App.Vector(*wc[(i + 1) % 4], 0)), False)
          for i in range(4)]
    for i in range(4):
        sk3.addConstraint(C('Coincident', wr[i], 2, wr[(i + 1) % 4], 1))
    sk3.addConstraint(C('Horizontal', wr[0]))
    sk3.addConstraint(C('Horizontal', wr[2]))
    sk3.addConstraint(C('Vertical', wr[1]))
    sk3.addConstraint(C('Vertical', wr[3]))
    sk3.addConstraint(C('DistanceX', wr[0], 1, wr[0], 2, WIN_Y))
    sk3.addConstraint(C('DistanceY', wr[1], 1, wr[1], 2, WIN_Z))
    sk3.addConstraint(C('DistanceX', -1, 1, wr[0], 1, 15))
    sk3.addConstraint(C('DistanceY', -1, 1, wr[0], 1, 30))
    poc = body.newObject("PartDesign::Pocket", "Pocket")
    poc.Profile = sk3
    poc.Type = "ThroughAll"
    poc.SideType = "Symmetric"     # 沿草图平面双向穿透（等价旧 Midplane=True）
    doc.recompute()

    # ---- 5. 4×M5 沉头盲孔：Hole 特征消费 4 圆定位草图 ----
    sk4 = body.newObject("Sketcher::SketchObject", "HoleSketch")
    sk4.Placement = App.Placement(App.Vector(0, 0, BASE_T), App.Rotation())
    for x, y in HOLE_POS:
        g = sk4.addGeometry(Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1),
                                        HOLE_DIA / 2), False)
        sk4.addConstraint(C('DistanceX', g, 3, x))
        sk4.addConstraint(C('DistanceY', g, 3, y))
        sk4.addConstraint(C('Radius', g, HOLE_DIA / 2))
    hole = body.newObject("PartDesign::Hole", "Hole")
    hole.Profile = sk4
    hole.DepthType = "Dimension"
    hole.Depth = HOLE_DEPTH
    hole.Diameter = HOLE_DIA
    hole.ThreadType = "None"                 # 简化孔；真实螺纹是项目 8 的主题
    hole.HoleCutType = "Countersink"
    hole.HoleCutDiameter = HOLE_CSK_DIA
    hole.HoleCutCountersinkAngle = HOLE_CSK_ANG
    doc.recompute()

    # ---- 6. 立板顶面两条长棱倒角 2mm（棱索引必须取自 Hole.Shape，即倒角的上游特征）----
    cands = []
    for i, e in enumerate(hole.Shape.Edges):
        vs = e.Vertexes
        if (len(vs) == 2 and abs(vs[0].Z - 60) < 1e-6 and abs(vs[1].Z - 60) < 1e-6
                and abs(e.Length - 60) < 1e-6):
            cands.append("Edge%d" % (i + 1))
    ch = body.newObject("PartDesign::Chamfer", "Chamfer")
    ch.Base = (hole, cands)
    ch.Size = CHAM_SIZE
    doc.recompute()
    return doc, body, sk, hole, ch


def main():
    doc, body, sk, hole, ch = build()
    out = os.path.join(HERE, "l_bracket.FCStd")
    doc.saveAs(out)
    s = body.Shape
    print("saved: %s" % out)
    print("tree=%s" % " > ".join(o.Name for o in doc.Objects))
    print("vol=%.2f valid=%s solids=%d" % (s.Volume, s.isValid(), len(s.Solids)))


main()
