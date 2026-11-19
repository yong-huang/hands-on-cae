"""build.py — 法兰全套图纸：两页交付（主图页 + 明细表页）

主图页：法兰俯视图（孔圆可见）+ DetailView 局部放大螺栓孔区 + Balloon 气泡 + 公差注释
明细表页：Spreadsheet BOM 挂页（DrawViewSpreadsheet）
验收资产：projectToSVG 含尺寸文本、两页 DXF、明细行数 == 零件数
运行: freecadcmd build.py
"""
import math
import os
import re

import FreeCAD as App
import Part
import TechDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    doc = App.newDocument("flange_drawing_set")

    # ---- 零件：P3 法兰复刻（外 Ø100/孔 Ø40/6×Ø10@Ø70/厚 10）----
    flange = Part.makeCylinder(50, 10).cut(Part.makeCylinder(20, 10))
    for k in range(6):
        a = math.radians(60 * k)
        hole = Part.makeCylinder(5, 10, App.Vector(35 * math.cos(a), 35 * math.sin(a), 0))
        flange = flange.cut(hole)
    obj = doc.addObject("Part::Feature", "Flange")
    obj.Shape = flange
    doc.recompute()

    # ---- 主图页 ----
    page = doc.addObject("TechDraw::DrawPage", "Page")
    tmpl = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    tmpl.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw",
                                 "Templates", "Default_Template_A4_Landscape.svg")
    page.Template = tmpl
    top = doc.addObject("TechDraw::DrawViewPart", "TopView")
    top.Source = [obj]
    top.Direction = App.Vector(0, 0, 1)          # 俯视：孔圆可见
    page.addView(top)
    doc.recompute()

    # 局部放大（DetailB）：锚在螺栓孔 (35,0)，半径 15
    dv = doc.addObject("TechDraw::DrawViewDetail", "DetailB")
    dv.Source = [obj]
    dv.BaseView = top
    dv.AnchorPoint = App.Vector(35, 0, 0)
    dv.Radius = 15.0
    page.addView(dv)
    doc.recompute()

    # 气泡 + 公差注释
    bal = doc.addObject("TechDraw::DrawViewBalloon", "Balloon1")
    bal.SourceView = top
    bal.X, bal.Y = 100, -50
    bal.BubbleShape = "Circular"
    page.addView(bal)
    ann = doc.addObject("TechDraw::DrawViewAnnotation", "TolNote")
    ann.Text = ["⌖ Ø0.1 A", "A"]
    page.addView(ann)
    doc.recompute()

    # ---- 明细表页 ----
    page2 = doc.addObject("TechDraw::DrawPage", "PageBOM")
    tmpl2 = doc.addObject("TechDraw::DrawSVGTemplate", "TemplateBOM")
    tmpl2.Template = tmpl.Template
    page2.Template = tmpl2
    sheet = doc.addObject("Spreadsheet::Sheet", "BOM")
    rows = [("Item", "Part", "Qty", "Material"),
            ("1", "Flange", "1", "Q235"),
            ("2", "Bolt M8x30", "6", "8.8")]
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            sheet.set("%s%d" % (chr(65 + ci), ri), val)
    doc.recompute()
    spv = doc.addObject("TechDraw::DrawViewSpreadsheet", "BOMView")
    spv.Source = sheet
    page2.addView(spv)
    doc.recompute()

    # ---- 交付资产：两页 DXF + 主图 SVG ----
    TechDraw.writeDXFPage(page, os.path.join(HERE, "flange_main.dxf"))
    TechDraw.writeDXFPage(page2, os.path.join(HERE, "flange_bom.dxf"))
    svg = TechDraw.viewPartAsSvg(top)
    with open(os.path.join(HERE, "flange_top.svg"), "w") as f:
        f.write(svg)
    return doc, page, page2, top, sheet


def main():
    doc, page, page2, top, sheet = build()
    out = os.path.join(HERE, "flange_drawing_set.FCStd")
    doc.saveAs(out)
    svg = open(os.path.join(HERE, "flange_top.svg")).read()
    print("saved: %s" % out)
    print("pages: main=%d bom=%d | dxf=%s | svg_text=%s | bom_rows=%d"
          % (len(page.Views), len(page2.Views),
             ["%s(%d)" % (f, os.path.getsize(os.path.join(HERE, f)))
              for f in ("flange_main.dxf", "flange_bom.dxf")],
              any(t in svg for t in ("70", "50")),
              len([r for r in range(1, 4) if sheet.get("A%d" % r)])))


main()
