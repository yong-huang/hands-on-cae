"""build.py — 万向轮装配：Assembly 容器 + Placement 摆放 + 几何配合关系

无头探活结论（README 块 1 详述）：Joint 无法无头创建（GUI 命令专属）——脚本线用
Placement 摆出装配位，配合关系交给 verify.py 的几何断言（同轴/贴合/无干涉）；
GUI 线按 README 用 Ground+Joint 建真装配。
布局（z 向上）：底板 60×40×8；轮架 = 立板 8×40×30 挖 U 槽（跨 y15..25）+ 两轴孔 Ø8；
轮子 = Ø30×10 环（孔 Ø8）落槽内；轴 Ø8×24 穿两叉板孔。
运行: freecadcmd build.py
"""
import os

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))

AXLE_Z = 23.0        # 轮轴心高（底板顶 8 + 叉板下段 15）
AXLE_Y0 = 4.0        # 轴起点 y（贯穿左叉板孔到右叉板孔）
AXLE_L = 32.0        # 轴长（贯穿两叉板孔 y4..36）


def build():
    doc = App.newDocument("caster")
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")

    # ---- 底板 ----
    plate = doc.addObject("Part::Box", "Plate")
    plate.Length, plate.Width, plate.Height = 60.0, 40.0, 8.0

    # ---- 轮架：立板 − U 槽 − 两轴孔 ----
    fork_raw = doc.addObject("Part::Box", "ForkRaw")
    fork_raw.Length, fork_raw.Width, fork_raw.Height = 8.0, 40.0, 30.0
    fork_raw.Placement.Base = App.Vector(26, 0, 8)          # 立在底板顶（x 26..34）

    slot = doc.addObject("Part::Box", "Slot")
    slot.Length, slot.Width, slot.Height = 12.0, 10.0, 32.0
    slot.Placement.Base = App.Vector(24, 15, 6)             # 跨 y15..25 挖穿

    bore1 = doc.addObject("Part::Cylinder", "Bore1")
    bore1.Radius, bore1.Height = 4.0, 17.0   # 贯穿左叉板（y0..15）全长
    bore1.Placement = App.Placement(App.Vector(30, -1, AXLE_Z),
                                    App.Rotation(App.Vector(1, 0, 0), -90))
    bore2 = doc.addObject("Part::Cylinder", "Bore2")
    bore2.Radius, bore2.Height = 4.0, 17.0   # 贯穿右叉板（y25..40）全长
    bore2.Placement = App.Placement(App.Vector(30, 24, AXLE_Z),
                                    App.Rotation(App.Vector(1, 0, 0), -90))

    fork1 = doc.addObject("Part::Cut", "ForkStep1")
    fork1.Base = fork_raw
    fork1.Tool = slot
    fork2 = doc.addObject("Part::Cut", "ForkStep2")
    fork2.Base = fork1
    fork2.Tool = bore1
    fork3 = doc.addObject("Part::Cut", "Fork")
    fork3.Base = fork2
    fork3.Tool = bore2

    # ---- 轮子：外圆 − 轴孔 = 环 ----
    w_out = doc.addObject("Part::Cylinder", "WheelOuter")
    w_out.Radius, w_out.Height = 15.0, 10.0
    w_out.Placement = App.Placement(App.Vector(30, 15, AXLE_Z),
                                    App.Rotation(App.Vector(1, 0, 0), -90))
    w_in = doc.addObject("Part::Cylinder", "WheelBore")
    w_in.Radius, w_in.Height = 4.0, 10.0
    w_in.Placement = App.Placement(App.Vector(30, 15, AXLE_Z),
                                   App.Rotation(App.Vector(1, 0, 0), -90))
    wheel = doc.addObject("Part::Cut", "Wheel")
    wheel.Base = w_out
    wheel.Tool = w_in

    # ---- 轴 ----
    axle = doc.addObject("Part::Cylinder", "Axle")
    axle.Radius, axle.Height = 4.0, AXLE_L
    axle.Placement = App.Placement(App.Vector(30, AXLE_Y0, AXLE_Z),
                                   App.Rotation(App.Vector(1, 0, 0), -90))

    for o in (plate, fork3, wheel, axle):
        asm.addObject(o)
    doc.recompute()
    n = asm.solve()
    return doc, asm, n


def main():
    doc, asm, solve_ret = build()
    out = os.path.join(HERE, "caster.FCStd")
    doc.saveAs(out)
    print("saved: %s" % out)
    print("children=%s solve()=%s" % ([o.Name for o in asm.Group], solve_ret))


main()
