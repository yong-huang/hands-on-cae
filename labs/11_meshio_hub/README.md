# 11 · meshio 格式转换中枢：物理组、roundtrip 与接口方向

> 把带三个物理组（fluid/wall/farfield）的 gmsh 网格转成求解器用的 XDMF 与可视化用的 VTU，回环保真逐项断言。
> 读完本篇你能：处理 gmsh 4.1 物理块读丢的坑、按 cell block 对齐取标签、写出依赖方向固定的转换接口。

## Background

网格在工具链里要"变形"：Gmsh 产出 .msh，有限元求解器读 XDMF，PyVista 读 VTU——同一份网格三副面孔。手工转发的做法是每次都写一次性脚本，格式细节（物理组存哪、属性叫什么）每换一个工具就重学一遍。

物理组（physical group，Gmsh 里给几何实体打的"语义标签"）是重灾区：流体域、壁面、远场必须原样带到求解器，丢一个边界条件就配不上。而 gmsh 4.x 的默认 .msh 格式（4.1）在 Python 读回时物理数据经常缺块——很多人因此退回老格式或者手写解析器。

meshio（网格 I/O 的统一 Python 库）把这些格式收编成一个 `meshio.Mesh` 中间表示。本实验把"转换"固化成两个可 import 的接口函数，并用 roundtrip（写读回环）断言逐项钉死保真性。

## What

这个中枢是一条双路转换线：带三物理组的 gmsh 网格分别走 XDMF（求解器路，只保留三角形与标签）与 VTU（可视化路，供 PyVista 直读），两路读回后与源网格逐项对照。

可以把 meshio 想象成翻译官：.msh、XDMF、VTU 是三种语言，meshio.Mesh 是中间语义。但翻译官有口音——gmsh 4.1 的"物理组方言"它读不全，要说 2.2 版的"普通话"才能逐词保真。

![meshio 格式转换中枢对照实验](images/meshio-hub.svg)

> 🌐 **交互版**：本地打开 [`images/meshio-hub.html`](images/meshio-hub.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 节点/三角数 | 回环前后计数 | 2195 / 4201，一致 |
| 坐标保真 | 最大绝对误差 | 0.00e+00（HDF5 double 逐位） |
| 三角集合 | 顶点多重集 | 全等（顺序可变） |
| 物理标签 | fluid=1 全部、边界含 2/3 | 一致 |

## When to Use

**典型场景**：求解流水线的固定环节（gmsh 生成 → 本中枢转换 → scikit-fem 求解，清单项目 13 直接 import）；结果导出给可视化同事（VTU 通用性最好）；多格式归档前的保真校验。

**何时不用**：单一工具闭环内（PyVista 全程就不必落 XDMF）；超大网格（GB 级）XDMF 文本头仍小但 HDF5 生成慢，考虑原生并行格式。

| 目标格式 | 接口 | 特点 |
|:---|:---|:---|
| XDMF（求解器） | to_solver | HDF5 二进制、double 逐位保真 |
| VTU（可视化） | to_vtu | PyVista/ParaView 直读 |
| .msh（回读） | read_physical | 按 cell block 对齐取物理标签 |

## Quick Start

前置：Python ≥3.10，`pip install gmsh meshio h5py numpy pytest`（h5py 是 XDMF 后端，容易漏装；本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/11_meshio_hub
./meshio_hub.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：网格规模由 Gmsh 版本决定；尺寸参数固定，同一环境下逐字一致）：

```
== 源 .msh ==
2195 节点 4201 三角形；物理标签分布 {1: 4201}
== XDMF roundtrip ==
节点数 (2195, 2195)  三角数 (4201, 4201)
坐标最大误差 0.00e+00  标签多重集一致=True  三角集合一致=True
== VTU 导出 ==
读回 2195 节点（PyVista 可直接 read）

接口：to_solver(msh, xdmf) / to_vtu(msh, vtu) 可被 P13/P21 直接 import
saved: hub.msh / hub.xdmf / hub.vtu -> output
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_meshio_hub.py::test_xdmf_roundtrip PASSED                          [ 25%]
test_meshio_hub.py::test_labels_three_groups PASSED                     [ 50%]
test_meshio_hub.py::test_vtu_readable PASSED                            [ 75%]
test_meshio_hub.py::test_solver_interface_importable PASSED             [100%]
============================== 4 passed in 0.27s ===============================
```

诚实预期：三角形物理标签全为 1（fluid）是正确的——三角形只属于流体域，wall/farfield 是边界线单元（1 维）的组，验收集合断言里单独核对。

## How It Works

数据流分四步（对应上图泳道）：带三物理组的 .msh 源 → XDMF 与 VTU 两条转换路 → 读回对照 → 四条断言（含依赖方向检查）收口。

物理标签必须按 cell block 对齐取——这是本实验最关键的一处：

```python
tri_positions = [i for i, c in enumerate(m.cells) if c.type == "triangle"]
pos = tri_positions[0]
phys = m.cell_data.get("gmsh:physical")
labels = phys[pos]          # 第 pos 个 block 的标签数组（与三角形单元对齐）
```

第一版实现直接取 `phys[0]`——那是 line 块（13 条 wall 边）的标签，与 4201 个三角形错位。

转换接口的依赖方向在断言里钉死：

```python
src = inspect.getsource(meshio_hub)
assert "import skfem" not in src      # 转换中枢不得依赖求解器库
```

你在输出里看到的"坐标误差 0.00e+00"，来自 XDMF 的 HDF5 后端直接存 float64 二进制——与 legacy .vtk 文本格式（项目 4 的 4.9e-07）形成精度对照。

## Pitfalls & Q&A

**坑 1：gmsh 4.1 默认格式的物理块读不全。** 现象：读回只有 wall 的 13 条线、4201 个三角形标签全丢。原因：meshio 对 .msh 4.1 的 physical 数据支持不完整。解法：`Mesh.MshFileVersion=2.2`，三组标签完整。

**坑 2：物理标签不按 block 对齐取。** 现象：`ValueError: Incompatible cell data`（13 vs 4201）。原因：cell_data 是与 cells 一一对应的列表，`phys[0]` 是 line 块的。解法：先找 triangle 块的位置再取。

**坑 3：XDMF 写出缺 h5py。** 现象：`ModuleNotFoundError: No module named 'h5py'`。解法：`pip install h5py`；或改用 XML 存储（`data_format="XML"`，体积大）。

**Q1：为什么转换时丢弃线单元只留三角形？** 求解器（项目 13 的 scikit-fem）只需要域单元与边界信息；scikit-fem 的边界由"三角形边的标记"表达，不必携带 1 维单元块。物理标签数组保留下来用于重建边界标记。

**Q2：XDMF 为什么逐位保真而 .vtk 文本不是？** HDF5 存二进制 float64 原样字节；legacy .vtk 文本要按 `%g` 类格式打印成字符串，精度被位数截断（项目 4 实测 4.9e-07）。

**Q3：P13 怎么用这个接口？** `from labs.11_meshio_hub.meshio_hub import to_solver` 后两行代码完成"gmsh 网格 → scikit-fem 可用的 Mesh 与边界标记"，清单项目 13 的验收依赖此接口签名不变。
