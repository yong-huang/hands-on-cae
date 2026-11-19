"""build.py — 垫片轮廓：完全约束草图（外径 60 / 中心孔 20 / 4×螺栓孔 6 @ Ø44 分布）

18 个自由度（6 圆 × 每圆 3：xy 圆心 + 半径）被 16 条约束恰好吃光 → DoF=0。
三个可驱动尺寸用 renameConstraint 命名，verify.py 靠名字 setDatum 驱动重算。
GUI 线的等价操作（含 Symmetric 约束示范）见 README Quick Start。

运行: freecadcmd build.py
"""
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))

OUTER_D = 60.0        # 外径
BORE_D = 20.0         # 中心孔径
HOLE_D = 6.0          # 螺栓孔径
HOLE_OFF = 22.0       # 孔中心到原点距离（孔在 X/Y 轴上，分布圆 Ø44）


def add_circle(sk, x, y, r):
    return sk.addGeometry(Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1), r), False)


def build():
    doc = App.newDocument("gasket")
    sk = doc.addObject("Sketcher::SketchObject", "Gasket")

    # ---- 裸几何：6 个圆，此刻 18 个自由度全部悬空 ----
    g_outer = add_circle(sk, 0, 0, OUTER_D / 2)
    g_bore = add_circle(sk, 0, 0, BORE_D / 2)
    holes = [add_circle(sk, HOLE_OFF * ux, HOLE_OFF * uy, HOLE_D / 2)
             for ux, uy in ((1, 0), (0, 1), (-1, 0), (0, -1))]

    # ---- 定位约束：钉死圆心（-4 DoF）----
    # -1 是 X 轴、-2 是 Y 轴、(-1,1) 是原点；圆心用 pos=3
    sk.addConstraint(Sketcher.Constraint('Coincident', g_outer, 3, -1, 1))
    sk.addConstraint(Sketcher.Constraint('Coincident', g_bore, 3, g_outer, 3))
    for g, (ux, uy) in zip(holes, ((1, 0), (0, 1), (-1, 0), (0, -1))):
        sk.addConstraint(Sketcher.Constraint('PointOnObject', g, 3, -1 if ux else -2))

    # ---- 孔位尺寸：孔心距原点 22（-4 DoF）----
    for g, (ux, uy) in zip(holes, ((1, 0), (0, 1), (-1, 0), (0, -1))):
        sk.addConstraint(Sketcher.Constraint('DistanceX' if ux else 'DistanceY',
                                             g, 3, HOLE_OFF * (ux or uy)))

    # ---- 定径尺寸：三个驱动直径（-6 DoF）→ DoF 归零 ----
    i = sk.addConstraint(Sketcher.Constraint('Diameter', g_outer, OUTER_D))
    sk.renameConstraint(i, "OuterDiameter")
    i = sk.addConstraint(Sketcher.Constraint('Diameter', g_bore, BORE_D))
    sk.renameConstraint(i, "BoreDiameter")
    for n, g in enumerate(holes):
        i = sk.addConstraint(Sketcher.Constraint('Diameter', g, HOLE_D))
        sk.renameConstraint(i, "HoleD%d" % n)

    doc.recompute()
    return doc, sk


def main():
    doc, sk = build()
    out = os.path.join(HERE, "gasket_script.FCStd")
    doc.saveAs(out)
    print("saved: %s" % out)
    print("geo=%d constraints=%d FullyConstrained=%s solve=%d redundant=%s"
          % (sk.GeometryCount, len(sk.Constraints), sk.FullyConstrained,
             sk.solve(), sk.RedundantConstraints))


main()
