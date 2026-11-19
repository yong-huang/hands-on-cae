"""build.py — 阶梯传动轴：Revolution 旋转成形 + Groove 密封槽 + 键槽 Pocket + 端部 Chamfer

轴沿 X 轴：Ø20×28 → 退刀槽 Ø18×2（含在旋转轮廓里）→ Ø25×20 → Ø30×40（共 90 长）。
特征树：ProfileSketch→Revolution → GrooveSketch→Groove(Ø30 段密封槽) → KeySketch→Pocket(键槽) → Chamfer(两端)。
键槽与圆盘的交集是"截断弓形"，体积解析用 ∫√(R²−y²)dy 的初等原函数（verify.py 同式）。
GUI 线的等价操作见 README Quick Start。

运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

# 轴段（半径, 长度），退刀槽含在轮廓里
SEGS = [(10.0, 28.0), (9.0, 2.0), (12.5, 20.0), (15.0, 40.0)]   # Ø20/Ø18/Ø25/Ø30
KEY_LEN, KEY_W, KEY_DEPTH = 16.0, 8.0, 4.0                      # 键槽：长/宽/深
KEY_X0, KEY_R = 32.0, 12.5                                      # 键槽起点 / 所在段半径
GROOVE_X, GROOVE_W, GROOVE_R = 60.0, 2.0, 13.0                  # 密封槽位置/宽/底半径
CHAM_SIZE = 2.0

X0 = sum(s[1] for s in SEGS)                                    # 轴总长 90


def build():
    doc = App.newDocument("step_shaft")
    body = doc.addObject("PartDesign::Body", "Body")

    # ---- 1. 半剖面轮廓（XY 面，绕 X 轴旋转；左端面→各段顶→右端面→轴线闭合）----
    sk = body.newObject("Sketcher::SketchObject", "ProfileSketch")
    pts = [(0.0, 0.0), (0.0, SEGS[0][0])]
    x = 0.0
    for i, (ri, li) in enumerate(SEGS):
        pts += [(x + li, ri)]
        if i + 1 < len(SEGS):
            pts += [(x + li, SEGS[i + 1][0])]
        x += li
    pts += [(x, 0.0)]
    lines = []
    for i in range(len(pts) - 1):
        lines.append(sk.addGeometry(Part.LineSegment(App.Vector(*pts[i], 0),
                                                     App.Vector(*pts[i + 1], 0)), False))
    lines.append(sk.addGeometry(Part.LineSegment(App.Vector(*pts[-1], 0),
                                                 App.Vector(*pts[0], 0)), False))
    for i in range(len(lines)):
        sk.addConstraint(C('Coincident', lines[i], 2, lines[(i + 1) % len(lines)], 1))
    # 线序：0 左端面(竖) 1/3/5/7 各段顶(横) 2/4/6 阶梯(竖) 8 右端面(竖) 9 轴线(横)
    named_dims = [("Len1", 28.0), ("GrooveW", 2.0), ("Len2", 20.0), ("Len3", 40.0)]
    for k, gi in enumerate((1, 3, 5, 7)):                     # 各段顶：长度尺寸
        sk.addConstraint(C('Horizontal', lines[gi]))
        i = sk.addConstraint(C('DistanceX', lines[gi], 1, lines[gi], 2, named_dims[k][1]))
        sk.renameConstraint(i, named_dims[k][0])
    for k, gi in enumerate((0, 2, 4, 6)):                     # 左端面与阶梯：绝对半径（原点→台阶顶点）
        sk.addConstraint(C('Vertical', lines[gi]))
        i = sk.addConstraint(C('DistanceY', -1, 1, lines[gi], 2, SEGS[k][0]))
        sk.renameConstraint(i, "R%d" % (k + 1))
    sk.addConstraint(C('Vertical', lines[8]))
    sk.addConstraint(C('Horizontal', lines[9]))
    sk.addConstraint(C('Coincident', lines[0], 1, -1, 1))     # 左端面起点 (0,0) 钉原点
    doc.recompute()

    # ---- 2. Revolution 360° ----
    rev = body.newObject("PartDesign::Revolution", "Revolution")
    rev.Profile = sk
    rev.ReferenceAxis = (sk, ["H_Axis"])
    rev.Angle = 360.0
    doc.recompute()

    # ---- 3. Groove 密封槽（Ø30 段上的环形槽）----
    gsk = body.newObject("Sketcher::SketchObject", "GrooveSketch")
    gsk.Placement = App.Placement(App.Vector(0, 0, 0), App.Rotation())
    gc = [(GROOVE_X, GROOVE_R), (GROOVE_X + GROOVE_W, GROOVE_R),
          (GROOVE_X + GROOVE_W, 16.0), (GROOVE_X, 16.0)]   # 上边出到轴面外（16>15），避免重合面模糊解
    gr = [gsk.addGeometry(Part.LineSegment(App.Vector(*gc[i], 0),
                                           App.Vector(*gc[(i + 1) % 4], 0)), False)
          for i in range(4)]
    for i in range(4):
        gsk.addConstraint(C('Coincident', gr[i], 2, gr[(i + 1) % 4], 1))
    gsk.addConstraint(C('Horizontal', gr[0]))
    gsk.addConstraint(C('Horizontal', gr[2]))
    gsk.addConstraint(C('Vertical', gr[1]))
    gsk.addConstraint(C('Vertical', gr[3]))
    gro = body.newObject("PartDesign::Groove", "Groove")
    gro.Profile = gsk
    gro.ReferenceAxis = (gsk, ["H_Axis"])
    gro.Angle = 360.0
    doc.recompute()

    # ---- 4. 键槽：轴顶面（z=12.5）往下铣 4 —— 长沿 X、宽沿 Y ±4 的盒状槽 ----
    ksk = body.newObject("Sketcher::SketchObject", "KeySketch")
    ksk.Placement = App.Placement(App.Vector(0, 0, KEY_R), App.Rotation())   # 顶面切平面
    kc = [(KEY_X0, -KEY_W / 2), (KEY_X0 + KEY_LEN, -KEY_W / 2),
          (KEY_X0 + KEY_LEN, KEY_W / 2), (KEY_X0, KEY_W / 2)]
    kr = [ksk.addGeometry(Part.LineSegment(App.Vector(*kc[i], 0),
                                           App.Vector(*kc[(i + 1) % 4], 0)), False)
          for i in range(4)]
    for i in range(4):
        ksk.addConstraint(C('Coincident', kr[i], 2, kr[(i + 1) % 4], 1))
    ksk.addConstraint(C('Horizontal', kr[0]))
    ksk.addConstraint(C('Horizontal', kr[2]))
    ksk.addConstraint(C('Vertical', kr[1]))
    ksk.addConstraint(C('Vertical', kr[3]))
    ksk.addConstraint(C('DistanceX', kr[0], 1, kr[0], 2, KEY_LEN))
    ksk.addConstraint(C('DistanceY', kr[1], 1, kr[1], 2, KEY_W))
    ksk.addConstraint(C('DistanceX', -1, 1, kr[0], 1, KEY_X0))
    ksk.addConstraint(C('DistanceY', -1, 1, kr[0], 1, -KEY_W / 2))
    doc.recompute()
    poc = body.newObject("PartDesign::Pocket", "Pocket")
    poc.Profile = ksk
    poc.Type = "Length"                                        # 从顶面往下铣 KEY_DEPTH
    poc.Length = KEY_DEPTH
    doc.recompute()

    # ---- 5. 两端外圆棱倒角 2×45°（棱索引必须取自上游 Pocket.Shape）----
    cands = []
    for i, e in enumerate(poc.Shape.Edges):
        if not isinstance(e.Curve, Part.Circle):
            continue
        cx = round(e.Curve.Center.x, 6)      # 整圆边可能只有 1 个 seam 顶点，用圆心判断
        r = round(e.Curve.Radius, 6)
        if cx in (0.0, X0) and r in (SEGS[0][0], SEGS[-1][0]):
            cands.append("Edge%d" % (i + 1))
    ch = body.newObject("PartDesign::Chamfer", "Chamfer")
    ch.Base = (poc, cands)
    ch.Size = CHAM_SIZE
    doc.recompute()
    return doc, body, sk


def main():
    doc, body, sk = build()
    out = os.path.join(HERE, "step_shaft.FCStd")
    doc.saveAs(out)
    s = body.Shape.Solids[0] if body.Shape.ShapeType == "Compound" else body.Shape
    com = s.CenterOfMass
    print("saved: %s" % out)
    print("vol=%.2f com=(%.3f, %.4f, %.4f) valid=%s"
          % (s.Volume, com.x, com.y, com.z, s.isValid()))


main()
