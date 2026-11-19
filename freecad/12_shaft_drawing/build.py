"""build.py — 阶梯轴工程图：Page+模板 + 正视图 + ProjGroup 投影组 + A-A 剖视 + 尺寸

零件：P5 阶梯轴的三段简化复刻（Ø20×28 / Ø25×20 / Ø30×40，总长 90）。
无头 PDF 导出不可用（清单实测），DXF 用 writeDXFPage；PDF 走 GUI 导出（README 第 8 步）。
运行: freecadcmd build.py
"""
import os

import FreeCAD as App
import Part
import TechDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SEGS = [(10.0, 28.0), (12.5, 20.0), (15.0, 40.0)]


def build():
    doc = App.newDocument("shaft_drawing")

    # ---- 零件：P5 阶梯轴三段复刻 ----
    x = 0.0
    shape = None
    for r, l in SEGS:
        c = Part.makeCylinder(r, l, App.Vector(x, 0, 0))
        shape = c if shape is None else shape.fuse(c)
        x += l
    obj = doc.addObject("Part::Feature", "Shaft")
    obj.Shape = shape
    doc.recompute()

    # ---- 图纸：Page + A4 模板 ----
    page = doc.addObject("TechDraw::DrawPage", "Page")
    tmpl = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    tmpl.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw",
                                 "Templates", "Default_Template_A4_Landscape.svg")
    page.Template = tmpl

    # ---- 正视图（从 -Y 看，X 水平）----
    front = doc.addObject("TechDraw::DrawViewPart", "FrontView")
    front.Source = [obj]
    front.Direction = App.Vector(0, -1, 0)
    front.XDirection = App.Vector(1, 0, 0)
    page.addView(front)
    doc.recompute()

    # ---- 投影组：俯视 + 右视 ----
    pg = doc.addObject("TechDraw::DrawProjGroup", "ProjGroup")
    pg.Source = [obj]
    pg.Anchor = front
    page.addView(pg)
    pg.addProjection("Top")
    pg.addProjection("Right")
    doc.recompute()

    # ---- A-A 剖视（过轴线水平面剖切，从右看）----
    sec = doc.addObject("TechDraw::DrawViewSection", "SectionAA")
    sec.Source = [obj]
    sec.BaseView = front
    sec.SectionNormal = App.Vector(0, 0, 1)
    sec.SectionDirection = "Right"
    sec.SectionSymbol = "A"
    page.addView(sec)
    doc.recompute()

    # ---- 尺寸：总长 90（Distance）+ Ø30（Diameter 引用front视图的边）----
    dim_len = TechDraw.makeDistanceDim(front, "Distance",
                                       App.Vector(0, 0, 0), App.Vector(90, 0, 0))
    page.addView(dim_len)
    dim_dia = doc.addObject("TechDraw::DrawViewDimension", "DimDia")
    dim_dia.Type = "Distance"
    dim_dia.References2D = [(front, "Edge3"), (front, "Edge8")]   # Ø30 段上下轮廓线
    dim_dia.FormatSpec = "Ø30"                                    # 工程惯例：直径前缀手写
    page.addView(dim_dia)
    doc.recompute()

    # ---- DXF 导出（无头可用；PDF 走 GUI）----
    dxf_path = os.path.join(HERE, "shaft.dxf")
    TechDraw.writeDXFPage(page, dxf_path)
    return doc, page, dim_len, dim_dia


def main():
    doc, page, dim_len, dim_dia = build()
    out = os.path.join(HERE, "shaft_drawing.FCStd")
    doc.saveAs(out)
    import re
    dxf = open(os.path.join(HERE, "shaft.dxf")).read()
    print("saved: %s" % out)
    print("views=%d dims=(%s:%s, %s:%s) dxf_bytes=%d ents=%d"
          % (len(page.Views), dim_len.Name, dim_len.Type, dim_dia.Name, dim_dia.Type,
             os.path.getsize(os.path.join(HERE, "shaft.dxf")),
             len(re.findall(r"^  0$", dxf, re.M))))


main()
