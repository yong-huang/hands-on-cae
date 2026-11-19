"""build.py — 参数化 L 角码：底板 60×40×8 + 立板 8×40×50（总高）

脚本线用文档对象（Part::Box + Part::MultiFuse）而不是裸 Part.Shape：
尺寸留在文档属性里，改参数 → recompute → 模型重算，这正是"参数化"的本意，
也是后面 verify.py 参数联动断言的前提。
GUI 线的等价操作（Body→Sketch→Pad）见 README Quick Start。

运行: freecadcmd build.py
"""
import os

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))

# 全部尺寸集中在常量区，GUI 草图里的尺寸约束与这里的数字一一对应
BASE_L, BASE_W, BASE_H = 60.0, 40.0, 8.0   # 底板：长(X) 宽(Y) 高(Z)
UP_T, UP_W, UP_H = 8.0, 40.0, 42.0         # 立板：厚(X) 宽(Y) 净高（坐在底板上沿）


def build():
    doc = App.newDocument("corner_bracket")

    # 底板：一个 Box 基元，三个尺寸都是文档属性
    base = doc.addObject("Part::Box", "BasePlate")
    base.Length, base.Width, base.Height = BASE_L, BASE_W, BASE_H

    # 立板：第二个 Box，用 Placement 抬到底板上沿（两实体面贴合，fuse 自然合并）
    up = doc.addObject("Part::Box", "Upright")
    up.Length, up.Width, up.Height = UP_T, UP_W, UP_H
    up.Placement.Base = App.Vector(0, 0, BASE_H)

    # MultiFuse 把两个 Box 焊成一个实体；引用 BasePlate/Upright 而非拷贝几何，
    # 所以改任一 Box 的参数都会沿引用链传播到最终零件
    fuse = doc.addObject("Part::MultiFuse", "CornerBracket")
    fuse.Shapes = [base, up]

    doc.recompute()
    return doc


def main():
    doc = build()
    out = os.path.join(HERE, "corner_bracket.FCStd")
    doc.saveAs(out)

    s = doc.getObject("CornerBracket").Shape
    bb = s.BoundBox
    print("saved: %s" % out)
    print("volume=%.2f mm^3  bbox=(%.0f x %.0f x %.0f)  valid=%s  faces=%d"
          % (s.Volume, bb.XLength, bb.YLength, bb.ZLength, s.isValid(), len(s.Faces)))


main()
