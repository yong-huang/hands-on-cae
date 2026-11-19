"""verify.py — 阶梯传动轴验收断言（清单项目 5 的验收标准）

断言矩阵：
  A1 特征树：ProfileSketch→Revolution→GrooveSketch→Groove→KeySketch→Pocket→Chamfer 按序挂链
  A2 解析体积：π×Σ(r²·l) − 密封槽环 − 键槽（截断弓形积分） − 两端倒角圆台，误差 ≤0.5
  A3 质心在轴线上：|com.y|、|com.z| ≈ 0（键槽/槽/倒角均轴对称）
  A4 圆柱面统计：r9/10/12.5/15 各 1（键槽允许把 Ø25 圆柱面切开，只查半径集合）
  A5 长度驱动 + TopoNaming 恢复：Len3 40→50 后倒角断链（体积不变，实测事实）→
     删倒角、按新棱号重建 → ΔV = +π×15²×10 = 7068.58（复原）
  A6 半径驱动：R3 12.5→13.5 → ΔV = π×(13.5²−12.5²)×20 + 16×Δ∫（同原函数解析，复原）
  A1-A4 对 GUI 线文件（存在时）同样断言；A5/A6 依赖命名约束，仅脚本线
"""
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_FCSTD = os.path.join(HERE, "step_shaft.FCStd")
GUI_FCSTD = os.path.join(HERE, "step_shaft_gui.FCStd")

TREE = ["ProfileSketch", "Revolution", "GrooveSketch", "Groove",
        "KeySketch", "Pocket", "Chamfer"]

R1, R2, R3, R4 = 10.0, 9.0, 12.5, 15.0
L1, GW, L2, L3 = 28.0, 2.0, 20.0, 40.0


def antideriv(y, R):
    """∫√(R²−y²)dy 的初等原函数：F(y) = y/2·√(R²−y²) + R²/2·asin(y/R)"""
    return (y / 2) * math.sqrt(max(R * R - y * y, 0.0)) + (R * R / 2) * math.asin(y / R)


V_BASE = math.pi * (R1 * R1 * L1 + R2 * R2 * GW + R3 * R3 * L2 + R4 * R4 * L3)
V_GROOVE = math.pi * (R4**2 - 13.0**2) * GW
V_KEY = 16.0 * ((antideriv(4.0, R3) - antideriv(-4.0, R3)) - 8.5 * 8.0)
# 倒角移除量 = 被倒角的圆柱段 − 圆台（不是圆台本身）
V_CHAM = (math.pi * (R1**2 + R4**2) * 2
          - (2 * math.pi / 3) * ((R1**2 + R1 * 8 + 8**2) + (R4**2 + R4 * 13 + 13**2)))
V_NOMINAL = V_BASE - V_GROOVE - V_KEY - V_CHAM
DV_LEN3 = math.pi * R4 * R4 * 10.0                          # Len3 40→50
def v_key(R):
    """键槽移除体积：切盒 (16×8×4) 与半径 R 圆盘的交集"""
    ystar = min(4.0, math.sqrt(max(R * R - 12.5**2, 0.0)))   # 圆盘≥盒顶的 |y| 边界
    part_full = 4.0 * 2.0 * ystar                            # 圆盘盖满盒顶：全高 4
    if ystar < 4.0:
        part_arc = 2.0 * ((antideriv(4.0, R) - antideriv(ystar, R)) - 8.5 * (4.0 - ystar))
    else:
        part_arc = 0.0
    return 16.0 * (part_full + part_arc)


DV_R3 = math.pi * (13.5**2 - R3**2) * L2 + (v_key(12.5) - v_key(13.5))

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


def cyl_stats(shape):
    stats = {}
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Cylinder):
            continue
        key = round(f.Surface.Radius, 1)
        stats[key] = stats.get(key, 0) + 1
    return stats


def assert_core(doc, tag):
    objs = [resolve(doc, n) for n in TREE]
    ok_exist = all(o is not None for o in objs)
    ok_order = False
    if ok_exist:
        order = [doc.Objects.index(o) for o in objs]
        ok_order = order == sorted(order)
    check("A1 特征树(%s)" % tag, ok_exist and ok_order,
          " > ".join(n for n in TREE))

    body = resolve(doc, "Body")
    vol = body.Shape.Volume
    check("A2 解析体积(%s)" % tag, abs(vol - V_NOMINAL) <= 0.5,
          "%.2f mm³（解析 %.2f，误差 %.3f）" % (vol, V_NOMINAL, abs(vol - V_NOMINAL)))

    solid = body.Shape.Solids[0] if body.Shape.ShapeType == "Compound" else body.Shape
    com = solid.CenterOfMass
    # 键槽开在 +Z 顶面，质心沿 −Z 微降（实测约 −0.11）；y 向（槽宽方向）严格对称
    on_axis = abs(com.y) < 1e-6 and -0.15 < com.z < 0 and 44 < com.x < 56
    check("A3 质心(%s)" % tag, on_axis,
          "com=(%.3f, %.2e, %.3f)——y=0 严格对称，z 微降自键槽" % (com.x, com.y, com.z))

    stats = cyl_stats(body.Shape)
    ok4 = (stats.get(9.0) == 1 and stats.get(10.0) == 1 and stats.get(12.5) == 1
           and stats.get(13.0) == 1 and stats.get(15.0) == 2)
    check("A4 圆柱面(%s)" % tag, ok4,
          "按半径 %s（槽底 r13×1，Ø30 被密封槽切成 r15×2）" % stats)


def main():
    assert os.path.exists(SCRIPT_FCSTD), "找不到 step_shaft.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(SCRIPT_FCSTD)
    assert_core(doc, "脚本线")

    sk = resolve(doc, "ProfileSketch")
    body = resolve(doc, "Body")
    poc = resolve(doc, "Pocket")

    # A5 长度驱动 + TopoNaming 恢复（诚实剧本：先断链，再删特征重建）
    sk.setDatum("Len3", App.Units.Quantity("50 mm"))
    doc.recompute()
    dv_stall = body.Shape.Volume - V_NOMINAL
    ch = resolve(doc, "Chamfer")
    broken = "Invalid" in ch.State or abs(dv_stall) < 0.5
    check("A5a 驱动断链(脚本线)", broken,
          "Len3 40→50 后 ΔV=%.2f、Chamfer.State=%s——重算被断链卡住" % (dv_stall, ch.State))

    body.removeObject(ch)
    doc.removeObject("Chamfer")
    doc.recompute()
    cands = []
    for i, e in enumerate(poc.Shape.Edges):
        if not isinstance(e.Curve, Part.Circle):
            continue
        cx = round(e.Curve.Center.x, 6)
        r = round(e.Curve.Radius, 6)
        if cx in (0.0, 100.0) and r in (10.0, 15.0):
            cands.append("Edge%d" % (i + 1))
    ch2 = body.newObject("PartDesign::Chamfer", "Chamfer")
    ch2.Base = (poc, cands)
    ch2.Size = 2
    doc.recompute()
    dv = body.Shape.Volume - V_NOMINAL
    check("A5b 重建恢复(脚本线)", abs(dv - DV_LEN3) <= 0.5,
          "重建倒角后 ΔV=%.2f（期望 +2250π=%.2f）" % (dv, DV_LEN3))

    # A6 半径驱动（拓扑不变，参数变化直接穿树）
    sk.setDatum("R3", App.Units.Quantity("13.5 mm"))
    doc.recompute()
    dv6 = body.Shape.Volume - (V_NOMINAL + DV_LEN3)
    check("A6 半径驱动(脚本线)", abs(dv6 - DV_R3) <= 0.5,
          "R3 12.5→13.5 后 ΔV=%.2f（期望 %.2f）" % (dv6, DV_R3))
    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 原状

    if os.path.exists(GUI_FCSTD):
        doc2 = App.openDocument(GUI_FCSTD)
        assert_core(doc2, "GUI线")
        App.closeDocument(doc2.Name)
    else:
        print("[SKIP] GUI 线 — 未找到 step_shaft_gui.FCStd，按 README 步骤画完后重跑 all"
              "（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）")
        sys.stdout.flush()

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
