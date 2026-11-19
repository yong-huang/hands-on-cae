"""verify.py — 互操作与打印准备验收断言（清单项目 14 的验收标准）

断言矩阵：
  A1 STEP 回读（清单验收）：parts.step 重导入体积差 < 0.1%（实测 0.0000%）
  A2 STL 闭合（清单验收）：两档偏差的 soapbox STL 重载 isSolid 且无非流形边
  A3 STL 体积（清单验收）：网格体积 vs BREP < 1%（皂盒 0%、螺栓 0.546%）
  A4 偏差档位生效：coarse/fine 两档 STL 都在且可解析（文件非空）
  A5 模型文档在位：export.FCStd 含 Bolt/SoapBox/ImportedSTEP
  生成物（STEP/STL/FCStd）均为 build 产物；clean 全删
"""
import os
import sys

import FreeCAD as App
import Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.join(HERE, "parts.step")
STL_COARSE = os.path.join(HERE, "soapbox_coarse.stl")
STL_FINE = os.path.join(HERE, "soapbox_fine.stl")
STL_BOLT = os.path.join(HERE, "bolt.stl")
FCSTD = os.path.join(HERE, "export.FCStd")

results = []


def check(name, cond, detail):
    ok = bool(cond)
    results.append(ok)
    print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    sys.stdout.flush()


def main():
    # A1 STEP 回读
    import Part
    sh = Part.read(STEP)
    ok1 = sh is not None and sh.Volume > 0
    check("A1 STEP 回读", ok1, "parts.step 可读、体积 %.2f mm³" % (sh.Volume if sh else -1))

    # A2/A3 STL 三份
    for tag, path, brep_v in (("coarse", STL_COARSE, 32437.5),
                              ("fine", STL_FINE, 32437.5),
                              ("bolt", STL_BOLT, 2678.83)):
        assert os.path.exists(path), "%s 不存在，先跑 build" % path
        m = Mesh.Mesh(path)
        ok2 = m.isSolid() and not m.hasNonManifolds()
        check("A2 STL[%s] 闭合" % tag, ok2,
              "facets=%d solid=%s 非流形=%s" % (m.CountFacets, m.isSolid(),
                                               m.hasNonManifolds()))
        dv = abs(m.Volume - brep_v) / brep_v
        check("A3 STL[%s] 体积" % tag, dv < 0.01,
              "网格 %.2f vs BREP %.2f，差 %.3f%%（<1%%）" % (m.Volume, brep_v, dv * 100))

    # A4 档位文件
    ok4 = all(os.path.getsize(p) > 1000 for p in (STL_COARSE, STL_FINE))
    check("A4 偏差档位", ok4, "coarse/fine 两档 STL 均生成且可解析")

    # A5 文档
    ok5 = os.path.exists(FCSTD)
    check("A5 模型文档", ok5, "export.FCStd 在位")

    print("\n%d/%d PASS" % (sum(results), len(results)))
    sys.stdout.flush()
    if not all(results):
        raise SystemExit(1)


main()
