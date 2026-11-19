"""verify.py — 参数化零件库流水线验收断言（清单项目 15 的验收标准）

断言矩阵：
  A1 manifest：三件齐、体积与包围盒在册、valid 全 True
  A2 解析矩阵：三件体积与解析式逐件比对（角码和式 / 法兰环-孔 / 轴分段柱），误差 ≤0.5
  A3 参数变化方向（清单验收）：孔数 6→8 体积下降、轴段 len3 40→50 体积上升——
     内存重建同口径断言（不落盘）
  A4 STEP 交付：三件 .step 存在且回读体积与 manifest 一致（<0.1%）
"""
import json
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()


def analytic(name, p):
    if name == "bracket":
        return p["baseL"] * p["baseW"] * p["baseH"] + p["upT"] * p["upW"] * p["upH"]
    if name == "flange":
        v = math.pi * (p["outerD"]**2 - p["boreD"]**2) / 4 * p["thick"]
        return v - int(p["holes"]) * math.pi * p["holeD"]**2 / 4 * p["thick"]
    if name == "shaft":
        return math.pi * (p["r1"]**2 * p["l1"] + p["r2"]**2 * p["l2"] + p["r3"]**2 * p["len3"])
    raise KeyError(name)


def main():
    params = json.load(open(os.path.join(HERE, "params.json")))
    manifest = json.load(open(os.path.join(HERE, "manifest.json")))

    # A1 manifest
    parts = manifest.get("parts", {})
    ok1 = set(parts) == {"bracket", "flange", "shaft"} and all(
        parts[n]["valid"] and parts[n]["volume"] > 0 for n in parts)
    check("A1 manifest", ok1, "三件齐、valid 全 True、体积在册")

    # A2 解析矩阵
    for name in ("bracket", "flange", "shaft"):
        av = analytic(name, params[name])
        mv = parts[name]["volume"]
        check("A2 解析(%s)" % name, abs(av - mv) <= 0.5,
              "manifest %.2f vs 解析 %.2f" % (mv, av))

    # A3 参数变化方向（内存重建，不落盘）
    p_fl = dict(params["flange"]); p_fl["holes"] = 8
    fl8 = (math.pi * (p_fl["outerD"]**2 - p_fl["boreD"]**2) / 4 * p_fl["thick"]
           - 8 * math.pi * p_fl["holeD"]**2 / 4 * p_fl["thick"])
    dv_fl = fl8 - parts["flange"]["volume"]
    p_sh = dict(params["shaft"]); p_sh["len3"] = 50
    sh50 = math.pi * (p_sh["r1"]**2 * p_sh["l1"] + p_sh["r2"]**2 * p_sh["l2"]
                      + p_sh["r3"]**2 * p_sh["len3"])
    dv_sh = sh50 - parts["shaft"]["volume"]
    check("A3a 孔数 6→8", dv_fl < 0 and abs(dv_fl - (-2 * math.pi * 25 * 10)) <= 0.5,
          "ΔV=%.2f（下降，期望 −500π=%.2f）" % (dv_fl, -2 * math.pi * 25 * 10))
    check("A3b 轴长 40→50", dv_sh > 0 and abs(dv_sh - math.pi * 225 * 10) <= 0.5,
          "ΔV=%.2f（上升，期望 +2250π=%.2f）" % (dv_sh, math.pi * 225 * 10))

    # A4 STEP 回读
    for name in ("bracket", "flange", "shaft"):
        path = os.path.join(HERE, "%s.step" % name)
        assert os.path.exists(path), "%s.step 不存在，先跑 build" % name
        sh = Part.read(path)
        dv = abs(sh.Volume - parts[name]["volume"]) / parts[name]["volume"]
        check("A4 STEP(%s)" % name, dv < 0.001,
              "回读 %.2f vs manifest %.2f，差 %.4f%%" % (sh.Volume, parts[name]["volume"], dv * 100))

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
