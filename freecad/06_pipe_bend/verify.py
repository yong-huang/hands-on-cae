"""verify.py — 90° 弯管验收断言（清单项目 6 的验收标准）

断言矩阵：
  A1 特征树：PathSketch→CircleSketch→Pipe→FlangeSketch→Loft 按序挂链
  A2 解析体积：π r² (L1+πR/2+L2) + 圆台 πh/3(Rf²+Rf·r+r²)，误差 ≤0.5
  A3 路径完全约束：相切链 13 DoF 恰好配平（DoF=0、solve==0、无冗余）
  A4 弯角半径驱动：BendR 30→45 → ΔV = π r² × 7.5π = 7402.20（过渡锥不受影响；复原）
  A5 表达式联动：PipeR 10→12 → FlangeR 被"×1.5"表达式自动带到 18，
     ΔV = 管径效应 + 锥径效应 = 20198.68（复原）
  A1-A3 对 GUI 线文件（存在时）同样断言；A4/A5 依赖命名约束，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "pipe_bend.FCStd")
GUI_FCSTD = os.path.join(HERE, "pipe_bend_gui.FCStd")

TREE = ["PathSketch", "CircleSketch", "Pipe", "FlangeSketch", "Loft"]
L1, L2, R = 40.0, 40.0, 30.0
r, H, RATIO = 10.0, 12.0, 1.5

L_TOT = L1 + math.pi * R / 2 + L2
V_PIPE = math.pi * r * r * L_TOT
V_CONE = math.pi * H / 3 * ((r * RATIO)**2 + r * RATIO * r + r * r)
V_NOMINAL = V_PIPE + V_CONE
DV_BEND = math.pi * r * r * (math.pi * 15 / 2)                 # BendR 30→45
DV_PIPE_R = (math.pi * 12**2 * L_TOT - V_PIPE
             + math.pi * H / 3 * (18**2 + 18 * 12 + 12**2) - V_CONE)  # PipeR 10→12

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


def cons_value(sk, name):
    for c in sk.Constraints:
        if c.Name == name:
            return c.Value
    return None


def assert_core(doc, tag):
    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1 特征树(%s)" % tag, ok_exist and ok_order, " > ".join(TREE))

    body = resolve(doc, "Body")
    vol = body.Shape.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 %.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    path = resolve(doc, "PathSketch")
    ok3 = path.FullyConstrained is True and path.solve() == 0 and not path.RedundantConstraints
    check("A3 路径完全约束(%s)" % tag, ok3,
          "Full=%s solve=%d redundant=%s" % (path.FullyConstrained, path.solve(),
                                             path.RedundantConstraints))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 pipe_bend.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    body = resolve(doc, "Body")
    path = resolve(doc, "PathSketch")
    prof = resolve(doc, "CircleSketch")
    fl = resolve(doc, "FlangeSketch")

    # A4 弯角驱动（过渡锥静态）
    path.setDatum("BendR", App.Units.Quantity("45 mm"))
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A4 弯角驱动(脚本线)", abs(dv - DV_BEND) <= 0.5,
          "BendR 30→45 后 ΔV=%.2f（期望 7402.20）" % dv)
    path.setDatum("BendR", App.Units.Quantity("30 mm"))
    doc.recompute()

    # A5 表达式联动：改管径，法兰口自动跟随
    prof.setDatum("PipeR", App.Units.Quantity("12 mm"))
    doc.recompute()
    fr = cons_value(fl, "FlangeR")
    dv = body.Shape.Volume - V_NOMINAL
    check("A5 表达式联动(脚本线)", fr is not None and abs(fr - 18) < 1e-9
          and abs(dv - DV_PIPE_R) <= 0.5,
          "PipeR 10→12 后 FlangeR=%.2f（表达式 ×1.5 自动）、ΔV=%.2f（期望 %.2f）"
          % (fr, dv, DV_PIPE_R))
    prof.setDatum("PipeR", App.Units.Quantity("10 mm"))
    doc.recompute()
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 pipe_bend_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
