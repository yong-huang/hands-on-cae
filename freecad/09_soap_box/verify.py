"""verify.py — 香皂盒外壳验收断言（清单项目 9 的验收标准）

断言矩阵：
  A1 特征树：BottomSketch→TopSketch→Loft→Thickness 按序挂链
  A2 解析体积：壳 = A_out×25 − A_cav×(25−t)，圆角矩形 A = L·W − (4−π)R²，误差 ≤0.5
  A3 几何（清单验收原文）：isValid==True、Shell[0].isClosed()==True、Solids==1、Volume>0
  A4 外形驱动：两草图 SpanX 76→86（L 100→110）→ ΔV = 2625 直接穿树；
     实测 Thickness 的面引用在 Loft 重建后存活（与项目 5 的棱引用断链对比）
  A1-A3 对 GUI 线文件（存在时）同样断言；A4 依赖命名约束，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "soap_box.FCStd")
GUI_FCSTD = os.path.join(HERE, "soap_box_gui.FCStd")

TREE = ["BottomSketch", "TopSketch", "Loft", "Thickness"]
L, W, R, H, T = 100.0, 60.0, 12.0, 25.0, 2.5


def a_rect(l, w, r):
    return l * w - (4 - math.pi) * r * r


A_OUT = a_rect(L, W, R)
A_CAV = a_rect(L - 2 * T, W - 2 * T, R - T)
V_NOMINAL = A_OUT * H - A_CAV * (H - T)                      # 31090.34
DV_SPAN_X = ((a_rect(110, W, R) - A_OUT) * H
             - (a_rect(105, W - 2 * T, R - T) - A_CAV) * (H - T))   # SpanX 76→86
A_OUT_R10 = a_rect(L, W, 10)
A_CAV_R10 = a_rect(L - 2 * T, W - 2 * T, 10 - T)
DV_R10 = ((A_OUT_R10 - A_OUT) * H - (A_CAV_R10 - A_CAV) * (H - T))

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


def assert_core(doc, tag):
    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1 特征树(%s)" % tag, ok_exist and ok_order, " > ".join(TREE))

    body = resolve(doc, "Body")
    s = body.Shape
    vol = s.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 %.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    closed = bool(s.Shells) and s.Shells[0].isClosed()
    ok3 = s.isValid() and closed and len(s.Solids) == 1 and vol > 0
    check("A3 几何(%s)" % tag, ok3,
          "valid=%s closed=%s solids=%d volume>0" % (s.isValid(), closed, len(s.Solids)))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 soap_box.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    body = resolve(doc, "Body")

    # A4 外形驱动直接穿树（面引用存活——与项目 5 的棱引用断链形成对比）
    th = resolve(doc, "Thickness")
    for name in ("BottomSketch", "TopSketch"):
        resolve(doc, name).setDatum("SpanX", App.Units.Quantity("86 mm"))
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    alive = "Invalid" not in th.State
    check("A4 外形驱动(脚本线)", abs(dv - DV_SPAN_X) <= 0.5 and alive,
          "SpanX 76→86 后 ΔV=%.2f（期望 %.2f）、Thickness.State=%s——面引用存活"
          % (dv, DV_SPAN_X, th.State))
    for name in ("BottomSketch", "TopSketch"):
        resolve(doc, name).setDatum("SpanX", App.Units.Quantity("76 mm"))
    doc.recompute()

    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 soap_box_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
