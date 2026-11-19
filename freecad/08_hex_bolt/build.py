"""build.py — M8×30 六角螺栓：六角头 + 光杆 + V 环槽螺纹段（4 圈演示）+ 端部倒角

螺纹教学方案（诚实降级）：1.1 无头模式实测 SubtractiveHelix/makePipeShell 均产出无效几何
（详见 README 坑 1），故用"1 个 V 形牙槽 Groove + LinearPattern 轴向阵列"近似螺旋螺纹——
牙型（60° V、P=1.25、外 Ø8/小径 Ø6.64）真实，周向为环形槽近似，README 明确标注。
体积解析（Pappus 定理）：V = 六棱柱 + 光杆 − 4×(A_tri × 2π × r_c)
GUI 线等价操作见 README Quick Start。运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
C = Sketcher.Constraint

SHANK_D, SHANK_L = 8.0, 30.0
HEX_E, HEX_H = 13.0, 8.0                      # 对边距 / 头高
PITCH, TURNS = 1.25, 4                        # M8 粗牙螺距 / 演示圈数
R_MAJOR, R_MINOR = 4.0, 3.32                  # 牙顶半径 / 牙底半径（Ø8/Ø6.64）
THREAD_Z0 = 2.0                               # 螺纹段起点（离开底面边缘）


def build():
    doc = App.newDocument("hex_bolt")
    body = doc.addObject("PartDesign::Body", "Body")

    # ---- 1. 光杆 ----
    sk = body.newObject("Sketcher::SketchObject", "ShankSketch")
    g = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), SHANK_D / 2), False)
    sk.addConstraint(C('Coincident', g, 3, -1, 1))
    i = sk.addConstraint(C('Diameter', g, SHANK_D)); sk.renameConstraint(i, "ShankD")
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = SHANK_L
    doc.recompute()

    # ---- 2. 六角头（构造圆 + 顶点在圆 + 5 等边，27-27=0）----
    sk2 = body.newObject("Sketcher::SketchObject", "HexSketch")
    sk2.Placement = App.Placement(App.Vector(0, 0, SHANK_L), App.Rotation())
    R_hex = HEX_E / math.sqrt(3)
    pts = [(R_hex * math.cos(math.radians(60 * k)), R_hex * math.sin(math.radians(60 * k)))
           for k in range(6)]
    ls = [sk2.addGeometry(Part.LineSegment(App.Vector(*pts[k], 0),
                                           App.Vector(*pts[(k + 1) % 6], 0)), False) for k in range(6)]
    gc = sk2.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), R_hex), True)
    sk2.addConstraint(C('Coincident', gc, 3, -1, 1))
    i = sk2.addConstraint(C('Diameter', gc, 2 * R_hex)); sk2.renameConstraint(i, "HexE")
    for k in range(6):
        sk2.addConstraint(C('PointOnObject', ls[k], 2, gc))
    for k in range(6):
        sk2.addConstraint(C('Coincident', ls[k], 2, ls[(k + 1) % 6], 1))
    for k in range(5):
        sk2.addConstraint(C('Distance', ls[k], 1, ls[k], 2, R_hex))
    sk2.addConstraint(C('PointOnObject', ls[0], 1, -1))
    doc.recompute()
    pad2 = body.newObject("PartDesign::Pad", "PadHex")
    pad2.Profile = sk2
    pad2.Length = HEX_H
    doc.recompute()

    # ---- 3. 单个 V 牙槽（XZ 面三角，Groove 绕 Z 转 360°）----
    ts = body.newObject("Sketcher::SketchObject", "GrooveSketch")
    xz = [f for f in body.Origin.OriginFeatures if "XZ" in f.Name][0]
    ts.AttachmentSupport = [(xz, "")]
    ts.MapMode = "FlatFace"
    tv = [(R_MAJOR, THREAD_Z0), (R_MINOR, THREAD_Z0 + PITCH / 2),
          (R_MAJOR, THREAD_Z0 + PITCH)]
    tl = [ts.addGeometry(Part.LineSegment(App.Vector(*tv[k], 0),
                                          App.Vector(*tv[(k + 1) % 3], 0)), False) for k in range(3)]
    for k in range(3):
        ts.addConstraint(C('Coincident', tl[k], 2, tl[(k + 1) % 3], 1))
    i = ts.addConstraint(C('DistanceY', -1, 1, tl[0], 1, THREAD_Z0))
    ts.renameConstraint(i, "ThreadZ0")
    i = ts.addConstraint(C('DistanceY', tl[0], 1, tl[0], 2, PITCH))
    ts.renameConstraint(i, "Pitch")
    i = ts.addConstraint(C('DistanceX', -1, 1, tl[0], 1, R_MAJOR))
    ts.renameConstraint(i, "MajorR")
    i = ts.addConstraint(C('DistanceX', -1, 1, tl[1], 1, R_MINOR))
    ts.renameConstraint(i, "MinorR")
    doc.recompute()
    gro = body.newObject("PartDesign::Groove", "Groove")
    gro.Profile = ts
    gro.ReferenceAxis = (ts, ["V_Axis"])
    gro.Angle = 360.0
    doc.recompute()

    # ---- 4. 轴向阵列 4 圈（无头模式 Tip 需显式设置，见 P7 坑 1）----
    lp = body.newObject("PartDesign::LinearPattern", "LinearPattern")
    zax = [f for f in body.Origin.OriginFeatures if f.Name.startswith("Z_Axis")][0]
    lp.Direction = (zax, [""])
    lp.Originals = [gro]
    lp.Length = PITCH * (TURNS - 1)
    lp.Occurrences = TURNS
    doc.recompute()
    body.Tip = lp
    doc.recompute()

    # ---- 5. 杆端倒角 1×45°（棱索引取自上游 LinearPattern.Shape）----
    cands = []
    for fi, e in enumerate(lp.Shape.Edges):
        if isinstance(e.Curve, Part.Circle):
            cz = round(e.Curve.Center.z, 6)
            r = round(e.Curve.Radius, 6)
            if cz == 0.0 and r == R_MAJOR:   # 只倒杆底棱——沟起点的棱倒角会切穿牙型
                cands.append("Edge%d" % (fi + 1))
    ch = body.newObject("PartDesign::Chamfer", "Chamfer")
    ch.Base = (lp, cands)
    ch.Size = 1.0
    doc.recompute()
    return doc, body, sk2, lp


def main():
    doc, body, sk2, lp = build()
    out = os.path.join(HERE, "hex_bolt.FCStd")
    doc.saveAs(out)
    s = body.Shape
    bb = s.BoundBox
    print("saved: %s" % out)
    print("hex Full=%s solve=%d | vol=%.2f bbox=(%.2f, %.2f, %.1f) valid=%s"
          % (sk2.FullyConstrained, sk2.solve(), s.Volume,
             bb.XLength, bb.YLength, bb.ZLength, s.isValid()))


main()
