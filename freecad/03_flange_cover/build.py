"""build.py — 六孔法兰盖：嵌套轮廓一次 Pad 成形（外径 100 / 中心孔 40 / 6×孔 10 @ Ø70 分布 / 厚 10）

DoF 账本（9 个圆 × 每圆 3 = 27）：
  定心 3 条 Coincident −6；定径 3 条 Diameter（外/孔/分布圆）−3；
  6 孔心落在构造圆上 −6；孔 1 圆心钉 X 轴 −1；相邻孔心弦长 ×5 −5；
  6 孔直径 −6。合计 −27 → DoF=0。
  均布的关键：正六边形相邻弦长恰等于外接圆半径（35），弦长方案替代角度约束。
GUI 线的等价操作（含 Symmetric 镜像替代路径）见 README Quick Start。

运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))

OUTER_D = 100.0    # 外径
BORE_D = 40.0      # 中心孔径
HOLE_D = 10.0      # 螺栓孔径
PCD_D = 70.0       # 螺栓孔分布圆直径（Pitch Circle Diameter）
THICK = 10.0       # 法兰厚度
N_HOLES = 6


def build():
    doc = App.newDocument("flange_cover")
    body = doc.addObject("PartDesign::Body", "Body")
    sk = body.newObject("Sketcher::SketchObject", "FlangeSketch")

    def circle(x, y, r, construction=False):
        return sk.addGeometry(Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1), r),
                              construction)

    # ---- 裸几何：外圆 + 中心孔 + 构造分布圆（不参与成形的辅助线）+ 6 螺栓孔 ----
    g_out = circle(0, 0, OUTER_D / 2)
    g_bore = circle(0, 0, BORE_D / 2)
    g_pcd = circle(0, 0, PCD_D / 2, construction=True)
    holes = []
    for k in range(N_HOLES):
        a = math.radians(360.0 / N_HOLES * k)     # 初值直接放准，求解器零迭代收敛
        holes.append(circle(PCD_D / 2 * math.cos(a), PCD_D / 2 * math.sin(a), HOLE_D / 2))

    C = Sketcher.Constraint
    # ---- 定心 −6 ----
    sk.addConstraint(C('Coincident', g_out, 3, -1, 1))
    sk.addConstraint(C('Coincident', g_bore, 3, g_out, 3))
    sk.addConstraint(C('Coincident', g_pcd, 3, -1, 1))
    # ---- 定径 −3（命名驱动尺寸）----
    i = sk.addConstraint(C('Diameter', g_out, OUTER_D)); sk.renameConstraint(i, "OuterDia")
    i = sk.addConstraint(C('Diameter', g_bore, BORE_D)); sk.renameConstraint(i, "BoreDia")
    i = sk.addConstraint(C('Diameter', g_pcd, PCD_D)); sk.renameConstraint(i, "PcdDia")
    # ---- 孔位 −12：6 孔心落构造圆 + 孔 1 钉 X 轴 + 相邻弦长 ×5 ----
    for g in holes:
        sk.addConstraint(C('PointOnObject', g, 3, g_pcd))
    sk.addConstraint(C('PointOnObject', holes[0], 3, -1))
    for a, b in zip(holes, holes[1:]):            # 正六边形边长 = 外接圆半径
        sk.addConstraint(C('Distance', a, 3, b, 3, PCD_D / 2))
    # ---- 孔径 −6（命名驱动尺寸）----
    for n, g in enumerate(holes):
        i = sk.addConstraint(C('Diameter', g, HOLE_D))
        sk.renameConstraint(i, "HoleD%d" % n)

    doc.recompute()

    # ---- 嵌套轮廓一次 Pad：外轮廓成体、内轮廓（中心孔+螺栓孔）自动成孔 ----
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = THICK
    doc.recompute()
    return doc, sk, pad


def main():
    doc, sk, pad = build()
    out = os.path.join(HERE, "flange_cover.FCStd")
    doc.saveAs(out)
    s = doc.getObject("Body").Shape
    print("saved: %s" % out)
    print("wires=%d Full=%s solve=%d vol=%.2f solids=%d"
          % (len(sk.Shape.Wires), sk.FullyConstrained, sk.solve(), s.Volume, len(s.Solids)))


main()
