"""verify.py — L 角码验收断言（清单项目 1 的验收标准）

断言矩阵：
  A1 解析体积：底板 60×40×8 + 立板 8×40×42 = 32640 mm³，误差 ≤0.5
  A2 包围盒：60 × 40 × 50
  A3 几何有效：isValid() 且 fuse 后是单个 Solid
  A4 参数联动：BasePlate.Length 60→70 → 体积 +10×40×8=+3200 → 恢复 60 → 复原
     （A4 不落盘：openDocument 后只改内存，close 不 save，FCStd 保持原状）

运行: freecadcmd verify.py
"""
import os

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
FCSTD = os.path.join(HERE, "corner_bracket.FCStd")

BASE_V = 60 * 40 * 8       # 19200
UP_V = 8 * 40 * 42         # 13440
TOTAL = BASE_V + UP_V      # 32640
TOL = 0.5

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))


def main():
    assert os.path.exists(FCSTD), "找不到 corner_bracket.FCStd，先跑: freecadcmd build.py"
    doc = App.openDocument(FCSTD)
    part = doc.getObject("CornerBracket")
    assert part is not None, "文档里没有 CornerBracket 对象"

    def vol():
        return part.Shape.Volume

    # A3 几何有效
    s = part.Shape
    check("A3 几何有效", s.isValid() and len(s.Solids) == 1,
          "isValid=%s solids=%d" % (s.isValid(), len(s.Solids)))

    # A1 解析体积
    dv = abs(vol() - TOTAL)
    check("A1 解析体积", dv <= TOL,
          "%.3f mm³（解析 %d，误差 %.3f）" % (vol(), TOTAL, dv))

    # A2 包围盒
    bb = s.BoundBox
    bbox_ok = (abs(bb.XLength - 60) < 1e-6 and abs(bb.YLength - 40) < 1e-6
               and abs(bb.ZLength - 50) < 1e-6)
    check("A2 包围盒", bbox_ok, "%.0f × %.0f × %.0f mm" % (bb.XLength, bb.YLength, bb.ZLength))

    # A4 参数联动（改内存不落盘）
    base = doc.getObject("BasePlate")
    base.Length = 70
    doc.recompute()
    grew = vol() - TOTAL
    check("A4a 参数联动增长", abs(grew - 3200) <= TOL,
          "Length 60→70 后 %+.3f mm³（期望 +3200）" % grew)

    base.Length = 60
    doc.recompute()
    restored = abs(vol() - TOTAL) <= TOL
    check("A4b 参数恢复", restored, "Length 恢复 60 后体积复原")

    App.closeDocument(doc.Name)   # 不 save，FCStd 保持 build 时的原状

    print("\n%d/%d PASS" % (sum(results), len(results)))
    if not all(results):
        raise SystemExit(1)


main()
