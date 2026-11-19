"""build.py — 🏁 参数化零件库流水线：一份 params.json 驱动三件重建 + manifest 交付

三件（P1 角码 / P3 法兰 / P5 轴的参数化复刻）：尺寸全部来自 params.json，
重建后落 FCStd+STEP，并把每件的实测体积/包围盒写进 manifest.json。
verify.py 读同一份 params 独立解析比对——"改参数重跑体积变化方向"也在其中断言。
运行: freecadcmd build.py
"""
import json
import math
import os

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))


def load_params():
    with open(os.path.join(HERE, "params.json")) as f:
        return json.load(f)


def make_bracket(p):
    base = Part.makeBox(p["baseL"], p["baseW"], p["baseH"])
    up = Part.makeBox(p["upT"], p["upW"], p["upH"], App.Vector(0, 0, p["baseH"]))
    return base.fuse(up)


def make_flange(p):
    body = Part.makeCylinder(p["outerD"] / 2, p["thick"]).cut(
        Part.makeCylinder(p["boreD"] / 2, p["thick"]))
    for k in range(int(p["holes"])):
        a = math.radians(360.0 / p["holes"] * k)
        hole = Part.makeCylinder(p["holeD"] / 2, p["thick"],
                                 App.Vector(p["pcdD"] / 2 * math.cos(a),
                                            p["pcdD"] / 2 * math.sin(a), 0))
        body = body.cut(hole)
    return body


def make_shaft(p):
    shape = None
    x = 0.0
    for r, key in ((p["r1"], "l1"), (p["r2"], "l2"), (p["r3"], "len3")):
        c = Part.makeCylinder(r, p[key], App.Vector(x, 0, 0), App.Vector(1, 0, 0))
        shape = c if shape is None else shape.fuse(c)
        x += p[key]
    return shape


def main():
    params = load_params()
    doc = App.newDocument("pipeline")
    makers = {"bracket": make_bracket, "flange": make_flange, "shaft": make_shaft}
    manifest = {"parts": {}}
    for name, maker in makers.items():
        shape = maker(params[name])
        obj = doc.addObject("Part::Feature", name.capitalize())
        obj.Shape = shape
        doc.recompute()
        s = obj.Shape
        doc.saveAs(os.path.join(HERE, "%s.FCStd" % name))
        Part.export([obj], os.path.join(HERE, "%s.step" % name))
        bb = s.BoundBox
        manifest["parts"][name] = {
            "volume": round(s.Volume, 3),
            "bbox": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
            "valid": s.isValid(),
            "params": params[name],
        }
        print("%s: V=%.2f bbox=(%.0f,%.0f,%.0f) valid=%s"
              % (name, s.Volume, bb.XLength, bb.YLength, bb.ZLength, s.isValid()))
    with open(os.path.join(HERE, "manifest.json"), "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("manifest: %s" % os.path.join(HERE, "manifest.json"))


main()
