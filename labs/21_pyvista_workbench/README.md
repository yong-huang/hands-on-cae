# 21 · PyVista 后处理工作台：三源场数据统一渲染

> PyVista 无头渲染工作台：复用 P13/P14/P20 三个求解器做场数据源，封装标量云图/位移云纹/切片/等值面/流线五类绘图，pytest 断言产物尺寸与 API 调用。
> 读完本篇你能：把 skfem 三角网格转成 pyvista 网格、按 VTK 点序给结构网格喂数据、在 macOS 无头出图，并绕开二次单元自由度与 2D 矢量渲染的三类典型坑。

## Background

求解器算完只是数字数组，工程交付靠后处理：云图、切片、等值面、流线。Python 生态的后处理标配是 PyVista——VTK 的薄封装，`add_mesh` 一行就能把网格带场数据渲染成图，且 `OFF_SCREEN` 模式支持无头出图（CI/SSH 也能跑）。

后处理的难点不在画图本身，在"把求解器的数据喂对 VTK"。本仓库的求解器来自 scikit-fem（即 skfem，Python 有限元库），它的单元分 P1/P2 两档：P1 的自由度只在顶点，P2 在顶点＋每条边中点各一个——这套自由度布局与 VTK 的点布局并不对齐。

于是坑集中在三处：P2 单元自由度不只在顶点；结构网格的点序是 VTK 定的 x 最快 Fortran 序；2D 矢量场要补零才能进 3D 渲染接口。这些坑都不会报错指向原因——只给一个尺寸不匹配，或"场看起来镜像了"。

## What

这个装置是一条"求解→导出→装配→渲染→验收"流水线：import 三个 lab 的求解入口即时再生成场数据 → 落盘 VTU/VTS（VTK 的 XML 网格文件：.vtu 存非结构网格、.vts 存结构网格） → 装配成 pyvista 网格 → 五类渲染封装出 5 张 PNG → pytest 断言尺寸与 API 计数。

可以把 PyVista 想象成一台"数据的照相机"：网格是布景，场数据是灯光，五类绘图函数是五个机位。失效边界也要知道：它不管"自动对焦"——VTK 对点序和分量数有硬规定，喂错不报参数错，而是给镜像图或尺寸不匹配。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| P13 泊松云图 | gmsh（开源三角网格生成器）+ skfem P1 解 | poisson_cloud.png，74 KB |
| P14 梁云纹 | 位移 warp（warp_by_vector：把每个网格点沿自己的位移矢量挪走，factor=80 放大到肉眼可见）+ glyph（箭头符号）标注 | beam_warp.png，34 KB |
| P20 方腔切片 | 水平面切挤出薄板 | cavity_slice.png，75 KB |
| P20 等值面 | 速度模 4 档 contour 等值帘 | cavity_iso.png，21 KB |
| P20 流线 | 盖下种子面 3D 流线管 | cavity_streamlines_pv.png，29 KB |
| 三类 API | slice/streamlines/isosurface 计数 | 各 1 次（CALLS 字典记录） |

![PyVista 后处理工作台](images/pv-workbench.svg)

> 🌐 **交互版**：本地打开 [`images/pv-workbench.html`](images/pv-workbench.html)。

## When to Use

**典型场景**：自研求解器的出图层（有限元/有限体积/FDM 的场数据统一渲染）；批量出图流水线（换求解器只换数据源函数）；教学演示（切片/等值面直观展示场结构）。

**何时不用**：出版级排版（matplotlib/pgfplots 可控性更强）；超大时序数据逐帧渲染（ParaView 批处理更省内存）；交互式探查（直接开 `pv.Plotter()` 交互窗口更好）。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 脚本化出图 | PyVista OFF_SCREEN（本实验） | 百行级、可断言 |
| 交互探查 | ParaView / pv 交互窗口 | 鼠标即所得 |
| 论文插图 | matplotlib + 手调 | 矢量图与字体可控 |

## Quick Start

前置：Python ≥3.10。注意依赖分两层：本实验本体 + P13 数据源侧。

```bash
conda activate cae   # 本仓库统一环境（pyvista 0.49.3 + vtk 9.6.2 实测可用）
pip install pyvista numpy scipy scikit-fem gmsh "meshio[hdf5]" pytest
cd labs/21_pyvista_workbench
./pv_workbench.sh all      # run + verify + clean 三步（run 约 20~30 秒）
```

`run` 步骤输出（节选；固定参数确定性演化，同一环境逐字一致）：

```
VTU 导出: poisson.vtu, beam.vtu, cavity.vts
PNG 产出:
  poisson_cloud.png: 74 KB
  beam_warp.png: 34 KB
  cavity_slice.png: 75 KB
  cavity_iso.png: 21 KB
  cavity_streamlines_pv.png: 29 KB
三类 API 调用计数: {'slice': 1, 'streamlines': 1, 'isosurface': 1}
```

`verify` 步骤输出（节选；省略 pytest 头部与 warnings 详情），全绿才算通过：

```
test_pv_workbench.py::test_source_pngs_exist PASSED                      [ 33%]
test_pv_workbench.py::test_three_apis_called PASSED                      [ 66%]
test_pv_workbench.py::test_vtu_exported PASSED                           [100%]
======================= 3 passed, 39 warnings in 19.29s ========================
```

warnings 是 VTK 内部的 numpy 旧式 shape 赋值弃用提示（出自 vtkmodules/util/numpy_support），非本实验代码产生。

诚实预期：方腔挤出薄板只取双层 z=0/0.06——流线/等值面/切片在 z 向不变（场被复制），三个 3D API 是"在体数据上正确运行"的演示而非真三维流动。

诚实预期（续）：PNG 尺寸对渲染视角敏感——切片换顶视图（view_xy）会压到 8KB 以下，验收阈值 10KB 时注意保持等轴视角。另有一个跨目录副作用：P13 数据源会在 `labs/11_meshio_hub/output/` 落一个 square.msh/square.xdmf，clean 不清理它。

## How It Works

数据流分四步（对应上图泳道）：三源求解器复用 → pyvista 网格装配 → 三维渲染 → 产物验收。

skfem 三角网格 → pyvista 非结构网格的三行转换（VTK 单元格式 = 前置点数 + 索引）：

```python
pts = np.vstack([mesh.p, np.zeros(mesh.p.shape[1])]).T         # (n, 3)
cells = np.hstack([np.full((tris.shape[0], 1), 3), tris]).ravel()
grid = pv.UnstructuredGrid(cells, np.full(m, pv.CellType.TRIANGLE), pts)
```

方腔体数据的装配——StructuredGrid（规则结构网格：点按 (ix,iy,iz) 三维数组排列，VTK 因此用固定顺序存点）用 `meshgrid(indexing="ij")` 出坐标，场数据按 **VTK 点序（x 最快）**以 Fortran 序展开：

```python
xx, yy, zz = np.meshgrid(xc, xc, z, indexing="ij")
grid = pv.StructuredGrid(xx, yy, zz)
u3 = np.broadcast_to(u_c.T[:, :, None], (N, N, 2))   # (ix, iy, iz) = u_c[iy, ix]
grid["v"] = np.stack([u3.ravel(order="F"), ...], axis=1)   # F 序 = x 最快
```

P2 梁单元的顶点值提取——`split_indices()` 给的是全部分量自由度（顶点+边中点共 3025），渲染要的顶点值用 `nodal_dofs`（只有 793 个顶点）：

```python
nd = basis.nodal_dofs                       # (2, n_points)
disp = np.stack([uh[nd[0]], uh[nd[1]], np.zeros(n_pts)], axis=1)   # 补零 z
```

von Mises 应力：P14 原版投影到 P2 节点（3025 个值），工作台为渲染分辨率按 P1 质量阵重投影到顶点（793 个）。渲染层统一 `pv.OFF_SCREEN = True`，每类绘图封装成"Plotter → add_mesh → view → screenshot → close"五步。三类 API 中，slice 调 `grid.slice()`、streamlines 调 `streamlines_from_source()`，等值面在 pyvista 里对应 `grid.contour()`（计数名 isosurface）。

## Pitfalls & Q&A

**坑 1：P2 单元自由度当顶点值。** 现象：setitem 报 `Number of scalars (...) must match either the number of points (...) or the number of cells (...)`（本例 3025 vs 793/1440）。

坑 1（续）：原因：P2 自由度含边中点，`split_indices()` 是全 dof 表；顶点值要用 `basis.nodal_dofs`。解法：位移取 `uh[nodal_dofs]`；von Mises 以 P1 基重投影。

**坑 2：StructuredGrid 场数据镜像错位。** 现象：流线只出一条对角线、速度上限 0.27（应 ~1）。原因：VTK 结构网格点序 x 最快，`ravel()` 默认 C 序（z 最快），场相对几何发生了转置错位。

坑 2（续）：解法：`ravel(order="F")`；用速度上限是否等于盖速（~1）做快速自检。

**坑 3：2D 矢量喂不进 3D API。** 现象：`warp_by_vector` 报 `Dataset can only by warped by a 3D vector point data array.`（pyvista 源码把 be 拼成了 by，引文保真）。原因：VTK 矢量字段固定 3 分量。解法：2D 位移补零 z 分量再存。

**坑 4：cell_centers 不带点数据。** 现象：cell 心箭头画不出（数组为空）。原因：`cell_centers()` 不回传点数据。解法：箭头直接抽样原网格顶点 `plotter.add_arrows(grid.points[idx], grid["disp"][idx], mag=...)`。

**坑 5：streamlines 无 source 参数。** 现象：`TypeError: DataSetFilters.streamlines_from_source() got multiple values for argument 'source'`。原因：pyvista 0.49 的 `streamlines()` 只收 source_center/source_radius 点种子，未知 kwargs 转发后与 `streamlines_from_source` 的 source 撞名。

坑 5（续）：解法：网格种子直接走 `streamlines_from_source(seed_mesh, vectors=...)`（旧版本用 `streamlines(source=...)`）。

**Q1：为什么方腔要挤出薄板？** slice/streamlines/isosurface 是体数据 API：纯 2D 网格上 slice 只得一条线、等值面退化为曲线。沿 z 挤出双层即得合法体数据。

Q1（续）：z 向场复制不改变物理（2D 流动的 3D 诠释），三类 API 得以按真实语义运行。

**Q2：无头渲染在 macOS 上可靠吗？** `pv.OFF_SCREEN=True` 走 VTK 离屏模式，桌面会话与 SSH 均实测出图成功（本仓库环境 pyvista 0.49.3 + vtk 9.6.2）。

Q2（续）：若在纯 SSH 无显示器环境遇到 Cocoa 初始化失败，换 `xvfb-run` 或安装 osmesa 变体 VTK。

**Q3：PNG 尺寸为什么波动？** 截图大小取决于渲染内容的信息量：等轴视角下切片露出全场（75KB），顶视角压成一条色带（8KB）。

Q3（续）：验收阈值 10KB 是"图有实质内容"的代理指标，出图时保证主体场可见即可。
