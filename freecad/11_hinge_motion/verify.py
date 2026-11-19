"""verify.py — 合页铰链验收断言（清单项目 11 的验收标准）

断言矩阵：
  A1 零件链：FixedLeaf/MovingLeaf/Pin 三件在位（Cut 辅助体不计）
  A2 0° 合位：两叶 common==0（z 面贴合）、孔同轴（横向偏差 0）、销穿孔
  A3 90° 开位（清单验收）：活动叶绕销轴 z 线转 90° 后两叶 common==0（无穿模），
     且 xy 投影重叠面积 >0（垂直打开的证据）；solve 类运动学由 Placement 直给
  A4 爆炸位：活动叶 z +20 后两叶最小距离 >0（真分离），分离量可量化
  A5 销孔配合：孔 r4 == 销 r4，销覆盖两叶孔段（z0..6 ⊆ 销 z0..8）
  A1-A5 对 GUI 线文件（存在时）同样断言（GUI Joint 摆位由求解器给出，断言同口径）
"""
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "hinge_closed.FCStd")
GUI_FCSTD = os.path.join(HERE, "hinge_gui.FCStd")

PIN_X, PIN_Y = 4.0, 15.0

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()


def resolve(doc, name):
    o = doc.getObject(name)
    if o is not None:
        return o
    return next((o for o in doc.Objects if o.Label == name), None)


def common_vol(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return float("nan")


def rot_z(shape, deg, cx, cy):
    """绕 z 线 (cx,cy) 旋转 deg 度（返回新 Shape）"""
    sh = shape.copy()
    sh.translate(App.Vector(-cx, -cy, 0))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), deg)
    sh.translate(App.Vector(cx, cy, 0))
    return sh


def assert_core(doc, tag):
    fa, ml, pin = resolve(doc, "FixedLeaf"), resolve(doc, "MovingLeaf"), resolve(doc, "Pin")
    ok1 = all(o is not None for o in (fa, ml, pin))
    check("A1 零件链(%s)" % tag, ok1, "三件在位")

    # A2 0° 合位
    v01 = common_vol(fa.Shape, ml.Shape)
    hole_a, axa, ra = None, None, None
    for f in fa.Shape.Faces:
        if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 4) < 1e-6:
            hole_a, axa = f.Surface.Center, f.Surface.Axis
            ra = f.Surface.Radius
            break
    hole_b, axb, rb = None, None, None
    for f in ml.Shape.Faces:
        if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 4) < 1e-6:
            hole_b, axb = f.Surface.Center, f.Surface.Axis
            rb = f.Surface.Radius
            break
    d = (hole_a - hole_b) if (hole_a and hole_b) else None
    lateral = (d - (d.dot(axa)) * axa) if d is not None else None
    ok2 = abs(v01) < 1e-6 and lateral is not None and lateral.Length < 1e-6
    check("A2 0° 合位(%s)" % tag, ok2,
          "common=%.2f、孔横向偏差 %.2e（孔 r=%.1f/%.1f）"
          % (v01, lateral.Length if lateral is not None else -1, ra, rb))

    # A3 90° 开位：活动叶绕销轴 z 线顺时针转 90°。
    # 方向互证：−90° 的 xy 投影重叠特征值 266 mm²；摆反成 +90° 只剩 57——
    # common 因两叶 z 分层恒为 0 抓不住方向，重叠特征值才是断言。
    opened = rot_z(ml.Shape, -90, PIN_X, PIN_Y)
    v90 = common_vol(fa.Shape, opened)
    pa = fa.Shape.BoundBox
    pb = opened.BoundBox
    ox = max(0, min(pa.XMax, pb.XMax) - max(pa.XMin, pb.XMin))
    oy = max(0, min(pa.YMax, pb.YMax) - max(pa.YMin, pb.YMin))
    check("A3 90° 开位(%s)" % tag, abs(v90) < 1e-6 and abs(ox * oy - 266) <= 15,
          "common=%.2f、xy 投影重叠 %.0f mm²（−90° 特征值 266±15；+90° 只有 57）"
          % (v90, ox * oy))

    # A4 爆炸位：活动叶 z +20
    expl = ml.Shape.copy()
    expl.translate(App.Vector(0, 0, 20))
    dmin = fa.Shape.distToShape(expl)[0]
    check("A4 爆炸位(%s)" % tag, dmin > 0,
          "分离后最小距离 %.2f mm（>0 即真分离）" % dmin)

    # A5 销孔配合：半径与 z 覆盖之外，真断言是销-孔同轴与销-叶零嵌入
    pin_c, pin_ax, pin_r = None, None, None
    for f in pin.Shape.Faces:
        if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 4) < 1e-6:
            pin_c, pin_ax = f.Surface.Center, f.Surface.Axis
            break
    d_pin = (hole_a - pin_c) if (hole_a is not None and pin_c is not None) else None
    lat_pin = (d_pin - (d_pin.dot(axa)) * axa) if d_pin is not None else None
    emb_a = common_vol(fa.Shape, pin.Shape)
    emb_b = common_vol(ml.Shape, pin.Shape)
    bb_pin = pin.Shape.BoundBox
    bb_a = fa.Shape.BoundBox
    ok5 = (abs(ra - 4) < 1e-6 and abs(pin.Shape.Volume - math.pi * 16 * 8) < 0.1
           and bb_pin.ZMin <= bb_a.ZMin + 1e-6 and bb_pin.ZMax >= 6 - 1e-6
           and lat_pin is not None and lat_pin.Length < 1e-6
           and abs(emb_a) < 1e-6 and abs(emb_b) < 1e-6)
    check("A5 销孔配合(%s)" % tag, ok5,
          "销 r=4 z[%.1f,%.1f] ⊇ 孔段 z[0,6]、销-孔横向偏差 %.2e、嵌入 A=%.2f B=%.2f"
          % (bb_pin.ZMin, bb_pin.ZMax, lat_pin.Length if lat_pin is not None else -1,
             emb_a, emb_b))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 hinge_closed.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")
    App.closeDocument(doc.Name)

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 hinge_gui.FCStd，按 README 步骤装完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
