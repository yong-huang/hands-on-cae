"""build.py — 合页铰链：两叶 + 销轴，0°(合)/90°(开)/爆炸 三状态 Placement

延续 P10 的无头边界：Joint 只能 GUI 建——脚本线把运动学手工摆出来（活动叶绕销轴
z 轴线旋转），配合断言（common 体积/同轴/分离距离）验证三状态。
几何（俯视 xy，z 向上）：固定叶 40×30×3 @z0..3，活动叶 40×14×3 @z3..6（y16..30），
销 Ø4×8 穿两叶孔（孔轴 z 线 @(4,15)，两叶同轴叠放——真实合页的卷边简化）。
90° 开位：活动叶绕销轴顺时针转 90°（合页打开）。爆炸位：活动叶沿 z 抬起 20。
运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
PIN_X, PIN_Y = 4.0, 15.0          # 销轴位置（孔轴线）


def build():
    doc = App.newDocument("hinge")

    # ---- 固定叶：40×30×3，孔在 (4,15)（圆孔用 Cut：Box − Cylinder）----
    leaf_a_raw = doc.addObject("Part::Box", "LeafARaw")
    leaf_a_raw.Length, leaf_a_raw.Width, leaf_a_raw.Height = 40.0, 30.0, 3.0
    hole_a = doc.addObject("Part::Cylinder", "HoleA")
    hole_a.Radius, hole_a.Height = 4.0, 3.0
    hole_a.Placement.Base = App.Vector(PIN_X, PIN_Y, 0)
    leaf_a = doc.addObject("Part::Cut", "FixedLeaf")
    leaf_a.Base = leaf_a_raw
    leaf_a.Tool = hole_a

    # ---- 活动叶：40×14×3 @z3..6（y16..30），孔同轴 ----
    leaf_b_raw = doc.addObject("Part::Box", "LeafBRaw")
    leaf_b_raw.Length, leaf_b_raw.Width, leaf_b_raw.Height = 40.0, 14.0, 3.0
    leaf_b_raw.Placement.Base = App.Vector(0, 16, 3)
    hole_b = doc.addObject("Part::Cylinder", "HoleB")
    hole_b.Radius, hole_b.Height = 4.0, 3.0
    hole_b.Placement.Base = App.Vector(PIN_X, PIN_Y, 3)
    leaf_b = doc.addObject("Part::Cut", "MovingLeaf")
    leaf_b.Base = leaf_b_raw
    leaf_b.Tool = hole_b

    # ---- 销：Ø4×8 贯穿两叶（z0..8）----
    pin = doc.addObject("Part::Cylinder", "Pin")
    pin.Radius, pin.Height = 4.0, 8.0
    pin.Placement.Base = App.Vector(PIN_X, PIN_Y, 0)   # 与两叶孔轴 (4,15) 同轴

    # 三个"最终零件"以 Label 标识；中间体留在文档（Cut 链）
    doc.recompute()

    # 状态快照（verify.py 会重建 90°/爆炸位——Placement 保存在脚本注释里）
    # 90° 开位：活动叶绕 (PIN_X, PIN_Y, z) 顺时针转 90°
    # 爆炸位：活动叶 z +20
    out = os.path.join(HERE, "hinge_closed.FCStd")
    doc.saveAs(out)
    print("saved: %s" % out)
    for n in ("FixedLeaf", "MovingLeaf", "Pin"):
        o = doc.getObject(n)
        print("%s: V=%.2f" % (n, o.Shape.Volume))


build()
