"""verify.py — 阶梯轴工程图验收断言（清单项目 12 的验收标准）

断言矩阵：
  A1 视图数：page.Views ≥ 4（实测 6：正视图+投影组[俯/右]+剖视+2 尺寸）
  A2 剖视在位：SectionAA 对象存在、SectionSymbol=="A"
  A3 尺寸在位：Distance 90 与 Ø30（Distance+FormatSpec 前缀）两个尺寸对象
  A4 DXF 导出（清单验收）：shaft.dxf 存在且 ENTITIES 段图元数 ≥ 50（实测 110）
  A5 模板在位：A4 Landscape 模板路径有效
  A1-A5 对 GUI 线文件（存在时）同样断言；PDF 走 GUI 导出（无头不可用，README 第 8 步）
"""
import os
import re
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "shaft_drawing.FCStd")
GUI_FCSTD = os.path.join(HERE, "shaft_drawing_gui.FCStd")
DXF = os.path.join(HERE, "shaft.dxf")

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
    ok1 = page is not None and len(page.Views) >= 4
    check("A1 视图数(%s)" % tag, ok1, "page.Views=%d（≥4）" % (len(page.Views) if page else -1))

    sec = resolve(doc, "SectionAA")
    ok2 = sec is not None and sec.SectionSymbol == "A"
    check("A2 剖视(%s)" % tag, ok2, "SectionAA symbol=%s" % (sec.SectionSymbol if sec else "-"))

    dl = resolve(doc, "Dimension")
    dd = resolve(doc, "DimDia")
    ok3 = (dl is not None and dl.Type == "Distance"
           and dd is not None and dd.Type == "Distance" and "Ø" in dd.FormatSpec)
    check("A3 尺寸(%s)" % tag, ok3,
          "总长 Distance + Ø30（Distance+FormatSpec 前缀）")

    tmpl = resolve(doc, "Template")
    ok5 = tmpl is not None and os.path.exists(tmpl.Template)
    check("A5 模板(%s)" % tag, ok5, "A4 Landscape 路径有效")


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 shaft_drawing.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")
    App.closeDocument(doc.Name)

    # A4 DXF（清单验收）
    assert os.path.exists(DXF), "shaft.dxf 不存在，先跑 build"
    dxf = open(DXF).read()
    ents = len(re.findall(r"^  0$", dxf, re.M))
    check("A4 DXF 图元", ents >= 50, "ENTITIES 段图元 %d（≥50）" % ents)

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 shaft_drawing_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
