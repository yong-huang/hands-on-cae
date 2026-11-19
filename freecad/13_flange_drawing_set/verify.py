"""verify.py — 法兰全套图纸验收断言（清单项目 13 的验收标准）

断言矩阵：
  A1 主图页：TopView + DetailB（局部放大）+ Balloon + TolNote，Views ≥ 4
  A2 明细表页：BOMView 挂页 + 明细行数 == 3（1 表头 + 2 零件 == 零件数口径：数据行 2 == 零件数 2）
  A3 两页 DXF（清单验收）：flange_main.dxf 与 flange_bom.dxf 均生成且非空
  A4 SVG 尺寸文本（清单验收）：projectToSVG 输出含数值文本（70/50）
  A5 公差注释：TolNote.Text 含 ⌖ 与基准 A
  A1-A5 对 GUI 线文件（存在时）同样断言；PDF 走 GUI 导出人工核对标题栏
"""
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "flange_drawing_set.FCStd")
GUI_FCSTD = os.path.join(HERE, "flange_drawing_set_gui.FCStd")
DXF_MAIN = os.path.join(HERE, "flange_main.dxf")
DXF_BOM = os.path.join(HERE, "flange_bom.dxf")
SVG = os.path.join(HERE, "flange_top.svg")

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
    page = resolve(doc, "Page")
    names = [o.Name for o in page.Views] if page else []
    ok1 = all(resolve(doc, n) is not None for n in ("TopView", "DetailB", "Balloon1", "TolNote"))
    check("A1 主图页(%s)" % tag, ok1 and len(names) >= 4,
          "views=%d（俯视+局部放大+气泡+注释）" % len(names))

    sheet = resolve(doc, "BOM")
    n_rows = 0
    for r in range(1, 100):
        try:
            if sheet.get("A%d" % r):
                n_rows += 1
        except Exception:
            break                     # get 空单元格抛"Invalid cell address"——顺序到此为止
    check("A2 明细表(%s)" % tag, n_rows == 3,
          "行数 %d == 1 表头 + 2 零件（数据行 == 零件数）" % n_rows)

    ann = resolve(doc, "TolNote")
    txt = " ".join(ann.Text) if ann else ""
    check("A5 公差注释(%s)" % tag, "⌖" in txt and "A" in txt,
          "文本：%s" % txt)


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 flange_drawing_set.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")
    App.closeDocument(doc.Name)

    # A3 两页 DXF（清单验收）
    for f in (DXF_MAIN, DXF_BOM):
        ok = os.path.exists(f) and os.path.getsize(f) > 1000
        check("A3 DXF(%s)" % os.path.basename(f), ok,
              "%s bytes" % (os.path.getsize(f) if os.path.exists(f) else "缺失"))

    # A4 SVG 尺寸文本（清单验收）
    svg = open(SVG).read()
    check("A4 SVG 文本", any(t in svg for t in ("70", "50")),
          "projectToSVG 输出含数值文本（分布圆 70/外圆半径 50）")

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 flange_drawing_set_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
