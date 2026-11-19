# 14 · 把零件发出去：STEP/STL 互操作与打印准备

> 零件画完只存在于 FreeCAD 里——发给别人、进打印切片、进渲染管线，都要过"导出"这道门。读完本篇你能：导出 STEP 并验证回读无损、导出 STL 并检查闭合与体积、理解偏差参数如何控制网格密度，并把所有检查变成断言。

## Background

模型在 CAD 软件之间搬家有两种语言：BREP（边界表示——精确的面和边）与网格（三角面片近似）。STEP 是 BREP 的交换标准，STL 是网格的事实标准——3D 打印切片软件只吃后者。

搬家会掉东西：网格化把圆变成多边形，误差取决于"允许偏离多少"（偏差参数）；文件交换还有单位、法线朝向、流形性（每条边恰好被两个面共享）的坑。打印一个开口的"非实体"网格，切片软件直接报错——导出后的检查不是可选项。

本篇把两类导出各跑一遍，并用"回读比对"把无损性变成断言：STEP 重导入体积差 0.0000%，STL 网格体积差 0.546% 以内。

## What

| 概念 | 作用 | 本例对应 |
|:---|:---|:---|
| STEP（BREP 交换） | 精确几何跨软件 | 螺栓+皂盒双件打包 |
| STL（网格交换） | 面片近似 | 皂盒两档偏差 + 螺栓 |
| isSolid/非流形检查 | 网格能不能打印 | 全部 STL 闭合验证 |
| 网格体积比对 | 近似程度的量化 | <1% 阈值 |

可以把 BREP 想成数学定义（圆就是圆），网格想成照片分辨率（圆拍成多少边形）。但和照片不同的是，网格的"分辨率"是自选参数——LinearDeflection 偏差给得越小面越多，打印精度与文件体积互相拉扯。

![互操作导出数据流](images/export-print.svg)

> 🌐 **交互版**：本地打开 [`images/export-print.html`](images/export-print.html)。

图从左到右四站：BREP 零件 → STEP 导出 → 两档 STL 导出 → 回读比对断言；底部两张卡片汇总量化结果与"volume vs isClosed"的检查口径。

## When to Use

**典型场景**：交付第三方（STEP 给采购/协作 CAD）；3D 打印前自查（STL 闭合+体积）；归档（STEP 是最通用的长期格式）。

**何时不用**：内部继续建模（用 FreeCAD 原生 FCStd，无损）；2D 图纸交付（DXF，项目 12/13）；装配约束需要原文件。

| 格式 | 保真 | 用途 |
|:---|:---|:---|
| FCStd | 全部（含特征树） | FreeCAD 内部 |
| STEP | BREP 精确 | 跨 CAD 交换 |
| STL | 近似网格 | 打印/渲染 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/14_export_print/export_print.sh all      # apply → observe → clean
```

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
STEP: brep=35116.331 step=35116.331 dv=0.0000%
STL[coarse]: facets=28 closed=True solid=True dv=0.000%
STL[fine]: facets=28 closed=True solid=True dv=0.000%
bolt mesh: facets=124 closed=True solid=True dv=0.546%
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 STEP 回读 — parts.step 可读、体积 35116.33 mm³
[PASS] A2 STL[coarse] 闭合 — facets=28 solid=True 非流形=False
[PASS] A3 STL[coarse] 体积 — 网格 32437.50 vs BREP 32437.50，差 0.000%（<1%）
[PASS] A2 STL[fine] 闭合 — facets=28 solid=True 非流形=False
[PASS] A3 STL[fine] 体积 — 网格 32437.50 vs BREP 32437.50，差 0.000%（<1%）
[PASS] A2 STL[bolt] 闭合 — facets=124 solid=True 非流形=False
[PASS] A3 STL[bolt] 体积 — 网格 2664.20 vs BREP 2678.83，差 0.546%（<1%）
[PASS] A4 偏差档位 — coarse/fine 两档 STL 均生成且可解析
[PASS] A5 模型文档 — export.FCStd 在位

9/9 PASS
```

诚实预期：脚本线 9 条断言逐次运行一致；皂盒两档偏差 facet 数相同（28）——它的面全是平面，网格不随偏差变化，偏差参数只影响曲面（螺栓圆柱面 124 面）。螺栓网格差 0.546% 是曲面近似的真实代价。本篇无 GUI 线（导出是纯脚本动作）；重跑必须用 `all`：clean 会删全部交付文件。

## How It Works

STEP 的无损性来自 BREP 本质：导出的是精确的面定义（圆柱还是那个圆柱），重导入体积逐位相等——A1 的 0.0000% 不是"误差小"而是"没有误差"。比对口径用体积和：两件 (2678.83+32437.5) 与 STEP 回读值一致。

STL 的检查有两个独立维度：拓扑（isSolid——每个边恰好两面共享、无非流形点）与精度（网格体积 vs BREP 体积）。你在 A2 输出看到的组合判定"solid 且无非流形"就是可打印的拓扑定义；A3 的 0.546% 则是圆柱面被 124 个平面片近似的代价——面片越多差越小，文件越大。

Mesh API 的一个实测边界：Mesh.MeshObject 没有 isClosed() 方法（本项目实测报 AttributeError）——"闭合"的可用判定是 isSolid() 且无非流形组合，verify.py 与 build.py 都按这个口径写。

## Pitfalls & Q&A

**坑 1：isClosed 不存在。** 现象：`mesh.isClosed()` 报 AttributeError。原因：1.1 的 Mesh 对象没有这个方法（有 isSolid/hasNonManifolds）。解法：闭合口径改用 isSolid+非流形组合——实际等价且更严格。

**坑 2：BREP 参考体积硬编码错。** 现象：皂盒网格体积差 71%（本项目实测）。原因：verify 里把参考体积写成了实心盒 112500，而零件是薄壳（32437.5）。解法：比对基准必须是同一个几何的真实体积——断言挂了先查基准再查对象。

**坑 3：平面件调偏差没反应。** 现象：coarse/fine 两档 facet 数相同（28）。原因：LinearDeflection 只约束曲面与网格的偏离，平面天然精确。解法：偏差演示要用带曲面的件（本篇的螺栓圆柱面才出现 124 面的差异空间）。

**Q1：打印前还需要什么检查？** 最小壁厚（本项目 2.5mm 安全）与悬垂角是切片软件的领域；本篇的闭合+体积是"文件能不能被切片软件打开并给出正确实体"的门槛检查。

**Q2：STL 之后还有 3MF/OBJ？** 3MF 带单位与材质、正在替代 STL；OBJ 带纹理面向渲染。导出方法同源（Mesh.write），检查口径一致——本篇的断言框架迁移即可。

**Q3：为什么 STEP 里两件打包一个文件？** STEP 支持多实体装配结构——采购拿到一个文件看到全部零件；若分开发则各自独立。回读比对按体积和校验，件数错一个体积就对不上。
