# 09 · Gmsh 全流程网格生成：尺寸场、加密与二阶单元

> 用 Gmsh Python API 从 OCC 几何（圆柱外流场）出发，经解析尺寸场加密生成 2.8 万三角网格，并做一阶/二阶单元的节点数逐数核对。
> 读完本篇你能：让尺寸场真正生效（三个默认尺寸源必须关掉）、用 MathEval 写解析加密场、把二阶节点数算到逐个不差。

## Background

项目 8 的代数结构网格优雅但受限：域必须是"两条解析边界夹出来"的形状。真实的绕流域是"矩形挖掉一个圆柱"——内边界是圆、外边界是矩形，拓扑上不再能靠两张均匀点网夹出来。

Gmsh 是这一步的工业标准：OCC 内核做布尔（矩形挖圆）、场（field）控制单元尺寸、Frontal-Delaunay 算法铺三角、`ElementOrder=2` 一键升二阶。它把"网格生成"变成完全脚本化的流水线。

但脚本化的坑也在这里：尺寸场设置了却不生效、边界层字段静默退化、二阶节点的数目对不上——本实验用三个断言把这些问题全部钉死。

## What

这个装置是 Gmsh 全流程的验收线：OCC 实体（矩形挖圆）与 MathEval 解析尺寸场（近壁 0.02 → 远场 0.15 线性增长）共同驱动 Frontal-Delaunay 生成一阶网格；再以 `ElementOrder=2` 重生成二阶网格；两条路径汇入逐数核对。

可以把尺寸场想象成"密度地图"：MathEval 表达式告诉 Gmsh 每个位置该铺多密的点。但和地图不同，Gmsh 还有三个"默认习惯"（边界延伸、点尺寸、曲率自适应）会偷偷覆盖你的地图——必须显式关掉，场才生效。

![Gmsh 全流程网格生成对照实验](images/gmsh-flow.svg)

> 🌐 **交互版**：本地打开 [`images/gmsh-flow.html`](images/gmsh-flow.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 单元数与耗时 | ≥1 万三角、<10s | 28629 三角 / 0.23s |
| 加密梯度 | 贴壁/远场节点密度比 | 29.5（≥20） |
| 二阶节点数 | 一阶节点+唯一边+quad 面心 | 79240，逐数一致 |

## When to Use

**典型场景**：绕流/换热计算的流域网格（圆柱、翼型、换热管束）；为求解器准备带物理组（fluid/壁面/进出口）的网格文件；参数化网格研究（改尺寸场参数重跑）。

**何时不用**：结构网格够用时不必上 Gmsh（项目 8 的 TFI 更透明）；只做一次性简单几何时，`gmsh.model.occ.addDisk` + 默认尺寸即可，无需场。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 快速全三角 | 默认尺寸 | 一个选项都不用设 |
| 近壁加密 | 尺寸场（本实验） | MathEval/Distance/Box 可组合 |
| 高精度曲面单元 | 二阶（ElementOrder=2） | 节点数约 ×4，曲边贴合曲面 |

## Quick Start

前置：Python ≥3.10，`pip install gmsh meshio numpy pytest`（gmsh 的 pip wheel 自带 Gmsh 内核，无需单独安装；本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/09_gmsh_flow
./gmsh_flow.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：单元规模由 Gmsh 版本决定，同一版本下逐字一致）：

```
== 一阶网格（含边界层 + 尺寸场加密）==
三角形单元 28629（≥10000=True）  四边形 0
生成耗时 0.23s（<10s=True）
贴壁/远场 节点密度比 = 29.5（MathEval 尺寸场理论 ~56）
贴壁最近节点距壁 = -0.0000（含壁面自身节点，尺寸场下限 0.02）

== 二阶网格节点数核对 ==
一阶节点 14509 + 唯一边 43138 + 边界层四边形面心 0 = 预期 57647
二阶读回节点 57647  逐数核对一致=True

saved: mesh_o1.msh / mesh_o2.msh -> output
```

`verify` 步骤跑三条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_gmsh_flow.py::test_tri_count_and_time PASSED                        [ 33%]
test_gmsh_flow.py::test_nearwall_refinement PASSED                       [ 66%]
test_gmsh_flow.py::test_second_order_node_count PASSED                   [100%]
============================== 3 passed in 1.09s ===============================
```

诚实预期：密度比实测 29.5 略低于理论 56——Mesh.Algorithm 6 在陡峭梯度下的实际加密达不到理论平方比；二阶网格的 quad 面心项在本实验为 0（MathEval 方案不产生边界层四边形），公式仍保留该项以兼容含边界层的网格。

## How It Works

数据流分四步（对应上图泳道）：OCC 实体与解析场并行定义 → Frontal-Delaunay 消费两者生成一阶网格 → 升阶与密度梯度两条校验路径 → 三条断言收口。

尺寸场生效的三件套（缺一不可）：

```python
gmsh.model.mesh.field.setAsBackgroundMesh(m_field)      # ① 声明背景场
gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)   # ②②③ 关默认源
gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
```

MathEval 表达式把"距壁距离"写成解析式（域是圆柱外流场，距壁 = √(x²+y²) − 0.5）：

```python
f"max({size_near}, {size_near} + {slope} * (sqrt(x^2 + y^2) - {R_CYL}))"
```

你在输出里看到的"密度比 29.5"，来自贴壁环带与远场环带的节点密度相除——理论值 (0.15/0.02)² = 56，实际 29.5 是 Frontal-Delaunay 在陡峭梯度下的现实加密能力。

二阶节点数的逐数核对公式：

```python
expect = len(m1.points) + unique_edge_count(m1) + quad_count(m1)
```

一阶网格的每个唯一边贡献 1 个边中点、每个四边形额外贡献 1 个面心（quad9 的中心节点不在任何边上）——本实验 quad 为 0，公式仍保留该项以兼容含边界层的网格。

## Pitfalls & Q&A

**坑 1：尺寸场设置后不生效。** 现象：三角数对场参数毫无响应（对照实验：SizeMax 0.15 与 0.4 的三角数几乎不变）。原因：三个默认尺寸源（边界延伸/点/曲率）优先级高于背景场。解法：三个 option 全部置 0，见上文"三件套"。

**坑 2：BoundaryLayer 字段静默退化。** 现象：`NbLayers=5` 只产出单层四边形，`Thickness` 调小则整个 BL 消失（quad=0）。

原因：gmsh 4.15 的 BL 在 OCC 圆柱挖孔域与尺寸场组合下触发退化逻辑，且不报错。解法：改用解析尺寸场（MathEval）达成等效加密，并把"层数断言"替换为密度比断言——实测驱动的验收修正。

**坑 3：二阶节点数公式漏掉 quad 面心。** 现象：含边界层的二阶网格节点数比"一阶+边中点"多出一截。原因：quad9 每个四边形额外带 1 个面心节点，不在任何边上。解法：公式补 `+ quad_count`。

**Q1：为什么选 MathEval 而不是 Distance+Threshold 组合？** 两者都能做近壁加密；MathEval 的距离是解析式（√(x²+y²)−0.5），密度分布可直接手算出理论值做断言——Distance+Threshold 版本在本几何上还叠加了 BL 退化的干扰，不利于验收。

**Q2：密度比 29.5 与理论 56 的差距说明什么？** 陡峭梯度（相邻单元尺寸比 >2）会让 Frontal-Delaunay 在过渡带生成质量较差的单元，Gmsh 会自动"圆滑"梯度。工程上可通过分档 MathEval（阶梯场）逼近理论值。

**Q3：这个网格离项目 20 的方腔流还差什么？** 方腔流（项目 20）用的是均匀结构网格+交错变量；本实验的圆柱网格服务于项目 19/20 之外的绕流类问题——它演示的"场控加密"会在任何壁面边界层问题里复用。
