"""verify.py — 垫片草图验收断言（清单项目 2 的验收标准）

断言矩阵：
  A1 完全约束：sk.FullyConstrained == True（脚本线与 GUI 线都查）
  A2 无冗余：solve() == 0 且 RedundantConstraints == []（过约束时 solve 返回 -2）
  A3 几何完整：6 个圆（外圆 + 中心孔 + 4 螺栓孔）
  A4 尺寸驱动（三个命名尺寸逐一 setDatum，只改内存不落盘）：
     A4a 外径 60→80 → 半径 40；A4b 中心孔 20→30 → 半径 15；A4c 螺栓孔 6→8 → 半径 4
     A4 仅对脚本线执行——名字由 build.py 命名，GUI 线不要求改名

运行: freecadcmd verify.py
"""
import os

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "gasket_script.FCStd")
GUI_FCSTD = os.path.join(HERE, "gasket_gui.FCStd")

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))


def assert_constrained(sk, tag):
    check("A1 完全约束(%s)" % tag, sk.FullyConstrained is True,
          "FullyConstrained=%s" % sk.FullyConstrained)
    check("A2 无冗余(%s)" % tag, sk.solve() == 0 and not sk.RedundantConstraints,
          "solve=%d redundant=%s" % (sk.solve(), sk.RedundantConstraints))
    circles = [g for g in sk.Geometry if hasattr(g, "Radius")]
    check("A3 几何完整(%s)" % tag, len(circles) == 6,
          "圆数=%d（外圆+中心孔+4 螺栓孔）" % len(circles))


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 gasket_script.FCStd，先跑: freecadcmd build.py"

    doc = App.openDocument(SCRIPT_FCSTD)
    sk = doc.getObject("Gasket")
    assert sk is not None, "文档里没有 Gasket 草图"

    assert_constrained(sk, "脚本线")

    # A4 尺寸驱动：三个命名尺寸逐一 setDatum（约束即变量，名字即接口）
    # 外径 60→80：最大半径应到 40
    sk.setDatum("OuterDiameter", App.Units.Quantity("80 mm"))
    doc.recompute()
    radii = sorted((g.Radius for g in sk.Geometry if hasattr(g, "Radius")), reverse=True)
    check("A4a 外径驱动(脚本线)", abs(radii[0] - 40.0) < 1e-6,
          "外径 60→80 后最大半径 %.1f（期望 40）" % radii[0])

    # 中心孔 20→30：重新解后次大半径应到 15（外径保持 80 = 半径 40 在前）
    sk.setDatum("BoreDiameter", App.Units.Quantity("30 mm"))
    doc.recompute()
    radii = sorted((g.Radius for g in sk.Geometry if hasattr(g, "Radius")), reverse=True)
    check("A4b 中心孔驱动(脚本线)", abs(radii[1] - 15.0) < 1e-6,
          "中心孔 20→30 后次大半径 %.1f（期望 15）" % radii[1])

    # 螺栓孔 6→8：半径 4 应出现在半径集合里（其余三孔仍是 3，不能取最小值比对）
    sk.setDatum("HoleD0", App.Units.Quantity("8 mm"))
    doc.recompute()
    radii = [g.Radius for g in sk.Geometry if hasattr(g, "Radius")]
    hit = min(abs(r - 4.0) for r in radii) < 1e-6
    check("A4c 螺栓孔驱动(脚本线)", hit,
          "螺栓孔 6→8 后半径集合 %s（期望含 4.0）" % sorted(radii))
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        sk2 = doc2.getObject("Gasket") or doc2.getObject("Sketch")
        if sk2 is None:
            check("GUI 线", False, "文档里找不到草图对象（Gasket/Sketch）")
        else:
            assert_constrained(sk2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 gasket_gui.FCStd，按 README 八步画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")

    import sys
    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()            # freecadcmd 下 SystemExit 会吞掉未 flush 的缓冲输出
    if not all(results):
        raise SystemExit(1)


main()
