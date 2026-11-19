"""verify.py — 六孔法兰盖验收断言（清单项目 3 的验收标准）

断言矩阵：
  A1 完全约束：FullyConstrained == True 且 solve()==0 无冗余（延续项目 2 主线）
  A2 嵌套轮廓：草图 Shape 轮廓数 == 8（1 外圆 + 1 中心孔 + 6 螺栓孔）
  A3 Pad 解析体积：π×(50²−20²−6×5²)×10 = 19500π ≈ 61261.05 mm³，误差 ≤0.5
  A4 圆柱面统计：半径 5 的螺栓孔圆柱面 == 6；外圆柱/中心孔圆柱面各 1
  A5 孔径驱动：6 孔 10→12 后体积减少 6×π(6²−5²)×10 = 660π ≈ 2073.45（只改内存）
  A6 厚度驱动：Pad.Length 10→12 后体积 ×1.2（只改内存）
  A4 仅脚本线查命名约束；A1-A3 对 GUI 线文件（存在时）同样断言

运行: freecadcmd verify.py
"""
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "flange_cover.FCStd")
GUI_FCSTD = os.path.join(HERE, "flange_cover_gui.FCStd")

TOL = 0.5
V_NOMINAL = math.pi * (50**2 - 20**2 - 6 * 5**2) * 10        # 19500π
DV_HOLE = 6 * math.pi * (6**2 - 5**2) * 10                   # 660π

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()   # freecadcmd 下 SystemExit 会吞掉未 flush 的缓冲输出


def cyl_faces_by_radius(shape):
    stats = {}
    for f in shape.Faces:
        try:
            r = f.Surface.Radius
        except AttributeError:
            continue
        key = round(r, 1)
        stats[key] = stats.get(key, 0) + 1
    return stats


def assert_core(sk, body, tag):
    check("A1 完全约束(%s)" % tag, sk.FullyConstrained is True
          and sk.solve() == 0 and not sk.RedundantConstraints,
          "Full=%s solve=%d redundant=%s" % (sk.FullyConstrained, sk.solve(),
                                             sk.RedundantConstraints))
    check("A2 嵌套轮廓(%s)" % tag, len(sk.Shape.Wires) == 8,
          "轮廓数=%d（1 外圆+1 中心孔+6 螺栓孔）" % len(sk.Shape.Wires))
    vol = body.Shape.Volume
    check("A3 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= TOL,
          "%.2f mm³（解析 19500π=%.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))
    stats = cyl_faces_by_radius(body.Shape)
    ok4 = stats.get(5.0, 0) == 6 and stats.get(50.0, 0) == 1 and stats.get(20.0, 0) == 1
    check("A4 圆柱面(%s)" % tag, ok4,
          "按半径统计 %s（期望 5mm×6、50mm×1、20mm×1）" % stats)


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 flange_cover.FCStd，先跑: freecadcmd build.py"

    doc = App.openDocument(SCRIPT_FCSTD)
    sk = doc.getObject("FlangeSketch")
    body = doc.getObject("Body")
    assert sk is not None and body is not None, "文档缺 FlangeSketch/Body"

    assert_core(sk, body, "脚本线")

    # A5 孔径驱动：6 孔 10→12
    for n in range(6):
        sk.setDatum("HoleD%d" % n, App.Units.Quantity("12 mm"))
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A5 孔径驱动(脚本线)", abs(dv - (-DV_HOLE)) <= 0.5,
          "6 孔 10→12 后 ΔV=%.2f（期望 -660π=%.2f）" % (dv, -DV_HOLE))

    # A6 厚度驱动：Pad.Length 10→12（孔径先复原）
    for n in range(6):
        sk.setDatum("HoleD%d" % n, App.Units.Quantity("10 mm"))
    doc.recompute()
    pad = doc.getObject("Pad")
    pad.Length = 12
    doc.recompute()
    ratio = body.Shape.Volume / V_NOMINAL
    check("A6 厚度驱动(脚本线)", abs(ratio - 1.2) < 1e-6,
          "厚度 10→12 后体积比 %.4f（期望 1.2）" % ratio)
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        sk2 = next((doc2.getObject(n) for n in ("FlangeSketch", "FlangeCoverSketch", "Sketch")
                    if doc2.getObject(n) is not None), None)
        body2 = doc2.getObject("Body")
        if sk2 is None or body2 is None:
            check("GUI 线", False, "文档里找不到 Body+草图（FlangeSketch/Sketch）")
        else:
            assert_core(sk2, body2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 flange_cover_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
