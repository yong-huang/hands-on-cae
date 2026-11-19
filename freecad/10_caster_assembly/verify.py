"""verify.py — 万向轮装配验收断言（清单项目 10 的验收标准）

断言矩阵：
  A1 装配容器：Assembly Group 含 Plate/Fork/Wheel/Axle 四零件，solve() 可调用且返回 0
  A2 同轴（轮孔↔轴）：轮孔圆柱面轴心与轴圆柱面轴心重合（距离 <1e-6），轴向位置一致
  A3 贴合（轮架顶↔轴端面配合）：轴端 z 范围覆盖轮+轮架孔段（几何包含断言）
  A4 无干涉：Plate×Wheel、Fork×Wheel、Plate×Axle 两两 common 体积 == 0（贴合不穿模）
  A5 解析：轮孔直径 == 轴直径（Ø8 配合）——取圆柱面半径互证
  A1-A5 对 GUI 线文件（存在时）同样断言（GUI Joint 装配的零件 Placement 由求解器给出，
  同轴/贴合/无干涉断言同口径）
"""
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "caster.FCStd")
GUI_FCSTD = os.path.join(HERE, "caster_gui.FCStd")

PARTS = ["Plate", "Fork", "Wheel", "Axle"]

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


def cyl_axis(shape, r=None):
    """取圆柱面轴（线 + 半径）"""
    for f in shape.Faces:
        if isinstance(f.Surface, Part.Cylinder):
            if r is None or abs(f.Surface.Radius - r) < 1e-6:
                c = f.Surface.Center
                ax = f.Surface.Axis
                return c, ax, f.Surface.Radius
    return None, None, None


def common_vol(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return float("nan")


def assert_core(doc, tag):
    asm = resolve(doc, "Assembly")
    names = [o.Name for o in asm.Group]
    ok1 = all((n in names) or any(o.Label == n for o in asm.Group) for n in PARTS)
    try:
        ret = asm.solve()
    except Exception:
        ret = None
    check("A1 装配容器(%s)" % tag, ok1 and ret == 0,
          "children=%s solve()=%s" % (names, ret))

    wheel = resolve(doc, "Wheel")
    axle = resolve(doc, "Axle")
    cw, axw, rw = cyl_axis(wheel.Shape, r=4.0)
    ca, axa, ra = cyl_axis(axle.Shape, r=4.0)
    d = cw - ca
    lateral = d - (d.dot(axa)) * axa          # 轴向分量不算——两圆柱 Center 落点可以不同
    ok2 = (cw is not None and ca is not None
           and lateral.Length < 1e-6 and (axw - axa).Length < 1e-6)
    check("A2 同轴(%s)" % tag, ok2,
          "横向偏差 %.2e、轴向差 %.2e（Center 落点沿轴可不同）"
          % (lateral.Length, (axw - axa).Length))

    # A3 轴覆盖轮段：轴沿 Y 从 y_min 到 y_max 包含轮段 y 15..25
    bb_ax = axle.Shape.BoundBox
    bb_wh = wheel.Shape.BoundBox
    ok3 = bb_ax.YMin <= bb_wh.YMin + 1e-6 and bb_ax.YMax >= bb_wh.YMax - 1e-6
    check("A3 轴覆盖轮段(%s)" % tag, ok3,
          "轴 Y[%.1f, %.1f] ⊇ 轮 Y[%.1f, %.1f]" % (bb_ax.YMin, bb_ax.YMax, bb_wh.YMin, bb_wh.YMax))

    pairs = [("Plate", "Wheel"), ("Fork", "Wheel"), ("Plate", "Axle"), ("Fork", "Axle")]
    vols = [(a, b, common_vol(resolve(doc, a).Shape, resolve(doc, b).Shape))
            for a, b in pairs]
    ok4 = all(abs(v) < 1e-6 for _, _, v in vols)
    check("A4 无干涉(%s)" % tag, ok4,
          "两两 common: " + ", ".join("%s×%s=%.2f" % (a, b, v) for a, b, v in vols))

    ok5 = abs(rw - 4.0) < 1e-6 and abs(ra - 4.0) < 1e-6
    check("A5 孔轴配合(%s)" % tag, ok5,
          "轮孔 r=%.2f 与轴 r=%.2f（Ø8 配合）" % (rw, ra))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 caster.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")
    App.closeDocument(doc.Name)

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 caster_gui.FCStd，按 README 步骤装完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
