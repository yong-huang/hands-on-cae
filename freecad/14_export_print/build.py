"""build.py — 把零件发出去：STEP/STL 导出 + 网格质量检查 + 回读比对

对象：螺栓（P8 几何简化复刻：杆+头）与皂盒（P9 简化复刻：圆角矩形盒）
流程：BREP 导出 STEP → 重导入比对体积（<0.1%）；BREP 导出 STL（两档偏差）→
     Mesh 重载检查闭合/流形/体积差（<1%）；Deviation 调网格密度演示
运行: freecadcmd build.py
"""
import math
import os

import FreeCAD as App
import Mesh
import MeshPart
import Part

HERE = os.path.dirname(os.path.abspath(__file__))


def make_bolt():
    """P8 简化复刻：杆 Ø8×30 + 六角头（对边 13×高 8）"""
    bolt = Part.makeCylinder(4, 30)
    import math as m
    R_hex = 13.0 / m.sqrt(3)
    pts = [App.Vector(R_hex * m.cos(m.radians(60 * k)), R_hex * m.sin(m.radians(60 * k)), 30)
           for k in range(6)]
    head = Part.Face(Part.makePolygon(list(reversed(pts)) + [pts[-1]])).extrude(App.Vector(0, 0, 8))
    return bolt.fuse(head)


def make_soap_box():
    """P9 简化复刻：100×60×25 直筒盒（无圆角——网格演示不受影响）"""
    outer = Part.makeBox(100, 60, 25)
    inner = Part.makeBox(95, 55, 22.5, App.Vector(2.5, 2.5, 2.5))
    return outer.cut(inner)


def main():
    doc = App.newDocument("export")
    bolt = doc.addObject("Part::Feature", "Bolt")
    bolt.Shape = make_bolt()
    box = doc.addObject("Part::Feature", "SoapBox")
    box.Shape = make_soap_box()
    doc.recompute()

    # ---- STEP 导出 + 重导入比对 ----
    step_path = os.path.join(HERE, "parts.step")
    Part.export([bolt, box], step_path)
    imp = doc.addObject("Part::Feature", "ImportedSTEP")
    imp.Shape = Part.Shape()
    imp.Shape = Part.read(step_path)
    doc.recompute()
    v_brep = bolt.Shape.Volume + box.Shape.Volume
    v_step = imp.Shape.Volume
    dv_step = abs(v_step - v_brep) / v_brep
    print("STEP: brep=%.3f step=%.3f dv=%.4f%%" % (v_brep, v_step, dv_step * 100))

    # ---- STL 两档偏差导出 + Mesh 检查 ----
    for tag, dev in (("coarse", 0.5), ("fine", 0.1)):
        mesh = MeshPart.meshFromShape(Shape=box.Shape, LinearDeflection=dev, Relative=False)
        stl = os.path.join(HERE, "soapbox_%s.stl" % tag)
        mesh.write(stl)
        m2 = Mesh.Mesh(stl)
        closed = not m2.hasNonManifolds() and m2.isSolid()   # isClosed 不存在——solid+非流形组合判定
        solid = m2.isSolid()
        dv_mesh = abs(m2.Volume - box.Shape.Volume) / box.Shape.Volume
        print("STL[%s]: facets=%d closed=%s solid=%s dv=%.3f%%"
              % (tag, m2.CountFacets, closed, solid, dv_mesh * 100))

    # ---- Mesh 分析接口（找洞：非流形边计数）----
    mesh = MeshPart.meshFromShape(Shape=bolt.Shape, LinearDeflection=0.2, Relative=False)
    mesh.harmonizeNormals()
    stl = os.path.join(HERE, "bolt.stl")
    mesh.write(stl)
    m3 = Mesh.Mesh(stl)
    print("bolt mesh: facets=%d closed=%s solid=%s dv=%.3f%%"
          % (m3.CountFacets, not m3.hasNonManifolds() and m3.isSolid(), m3.isSolid(),
             abs(m3.Volume - bolt.Shape.Volume) / bolt.Shape.Volume * 100))
    doc.saveAs(os.path.join(HERE, "export.FCStd"))


main()
