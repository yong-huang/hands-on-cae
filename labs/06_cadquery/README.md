# 06 · CadQuery 参数化建模：法兰体积与解析公式对照

> 用 CadQuery（基于 OCCT 内核的参数化 Python CAD 库）造一个带轮毂、螺栓孔与倒角的法兰，体积对照含倒角修正的解析公式，STEP 回环断言 BRep 精度。
> 读完本篇你能：写出可参数驱动的实体造型脚本、用 Pappus 定理把倒角体积算进解析解、说清 STEP 与 STL 差了一个数量级的精度从哪来。

## Background

画一个法兰盘，传统做法是在 GUI 里拉草改特征：改 4 个螺栓孔位置要手动重排，改外径后倒角要重选边。这样的模型没有"参数"概念，只有一堆操作历史。

更结构化的做法是参数化建模：几何由一组参数（外径、厚度、孔径）经脚本生成，改参数即改模型。这带来两个可测试性：体积可以被独立公式复核；参数驱动行为可以被断言（"增大孔径体积必须减小"）。

本实验用 CadQuery（Python 的参数化 CAD 库，底层是 OCCT——OpenCASCADE 开源几何造型内核）构造法兰，并造出它的"解析镜像"：同样的参数代入含倒角修正的解析公式，两个体积逐组对照。

## What

这个装置是一条"双路镜像"管线：同一组参数同时喂给 OCCT 实体造型与解析公式两条路径，两个体积在对照节点相减；STEP 回环则验证"导出再导入"不损失精度。

可以把 CadQuery 的构造链想象成车床工序单：底盘、轮毂、打孔、倒角按顺序执行，每道工序都作用在上一个实体上。但和车床不同的是，这里每步都是不可变的集合运算——`union/cut/chamfer` 生成新实体，参数改了整条链重新执行即可。

![CadQuery 参数化建模对照实验](images/cadquery-param.svg)

> 🌐 **交互版**：本地打开 [`images/cadquery-param.html`](images/cadquery-param.html)。

| 校验路径 | 对照真值 | 实测结果 |
|:---|:---|:---|
| CQ 体积 vs 解析公式 | 盘+轮毂-孔-倒角修正（Pappus） | 三组参数误差全为 0.0000% |
| STEP 导出→重读 | 导出前体积 | 相对差 1e-15 量级 |
| 参数响应 | 外径↑体积↑、孔径↑体积↓、厚度↑体积↑ | 三向单调全部正确 |

## When to Use

**典型场景**：标准件库生成（法兰、垫片、支架按规格表批量出模型）；为网格生成准备几何（清单项目 9 的 STEP 输入正来自这里）；设计空间扫描（一组参数跑一遍仿真）。

**何时不用**：只做一次性展示模型（GUI 更快）；需要自由曲面雕塑（OCCT 的 NURBS 面操作在 Python 侧较繁琐，可转 Blender 类工具）。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 参数化实体+STEP | CadQuery（OCCT） | BRep 精确几何，本实验路线 |
| 网格级布尔 | trimesh+manifold3d（项目 5） | 快但只有三角面片精度 |
| 装配级参数扫描 | CadQuery Assembly | 多零件+约束，本实验单件 |

## Quick Start

前置：Python ≥3.10，`pip install cadquery`（会带入约 1GB 的 OCP/OpenCASCADE 内核，首次安装慢；本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/06_cadquery
./cadquery_param.sh all      # run + verify + clean 三步
```

`run` 步骤输出（STEP 重读行全列；造型由固定参数驱动，同一环境下每次运行逐字一致）：

```
== 参数化法兰体积对照（解析含倒角修正）==
[默认] od=100.0 t=10.0 c=1.5: CQ=104500.8 解析=104500.8 误差=0.0000%
        STEP 重读体积=104500.8 相对差=1.11e-15 (29560 bytes)
[小盘薄壁] od=80.0 t=8.0 c=1.5: CQ=60981.8 解析=60981.8 误差=0.0000%
        STEP 重读体积=60981.8 相对差=0.00e+00 (29542 bytes)
[大孔厚盘] od=120.0 t=14.0 c=2.0: CQ=195553.7 解析=195553.7 误差=0.0000%
        STEP 重读体积=195553.7 相对差=2.50e-14 (38391 bytes)

saved: output/flange_*.step
```

`verify` 步骤跑七条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_cadquery_param.py::test_volume_against_analytic[默认] PASSED        [ 14%]
test_cadquery_param.py::test_volume_against_analytic[小盘薄壁] PASSED    [ 28%]
test_cadquery_param.py::test_volume_against_analytic[大孔厚盘] PASSED    [ 42%]
test_cadquery_param.py::test_step_roundtrip[默认] PASSED                 [ 57%]
test_cadquery_param.py::test_step_roundtrip[小盘薄壁] PASSED             [ 71%]
test_cadquery_param.py::test_step_roundtrip[大孔厚盘] PASSED             [ 85%]
test_cadquery_param.py::test_parametric_reactiveness PASSED              [100%]
============================== 7 passed in 3.00s ===============================
```

诚实预期：体积对照误差 0.0000% 是精确断言——解析公式里倒角修正用 Pappus 定理（旋转体体积 = 截面积 × 形心周长）逐项可积，没有离散化近似；STEP 重读的 1e-15 来自浮点文本往返，属机器精度水平。

## How It Works

数据流分四步（对应上图泳道）：参数组实例化 → 实体造型与解析公式并行展开 → 体积/回环/响应三条校验路径 → 七条断言收口。

造型链的四个工序：

```python
base = cq.Workplane("XY").circle(r_disk).extrude(p.thickness)
base = base.edges("<Z").chamfer(p.chamfer)     # 底面外缘圆边：外缘 45° 倒角
hub = (cq.Workplane("XY").workplane(offset=p.thickness)
       .circle(r_hub).extrude(p.hub_h))
body = base.union(hub)
body = (body.faces("<Z").workplane()           # 孔操作挂在实体底面工作平面
        .polygon(p.n_bolts, 2 * ring_r, forConstruction=True)
        .vertices().circle(r_bolt).cutThruAll())
```

解析侧的核心是倒角修正——直接积分太繁，用 Pappus 定理（旋转体体积 = 截面积 × 形心即截面质量中心走过的周长）：

```python
c, R = p.chamfer, r_disk
v -= 2 * math.pi * (R - c / 3) * (c * c / 2)   # 直角三角形截面 A=c²/2，形心距外缘 c/3
```

你在输出里看到的"误差 0.0000%"，正是 Pappus 修正与 OCCT 倒角在数学上完全一致的结果——任何一方写错都会立刻变成可见的百分比。

## Pitfalls & Q&A

**坑 1：`edges("|Z")` 选不到可倒角的边。** 现象：`Standard_Failure: There are no suitable edges for chamfer or fillet`。

原因：圆柱外缘是光滑面，竖直方向只有接缝边，接缝不可倒角。解法：外缘倒角选底面外缘圆边 `edges("<Z")`。

**坑 2：`cutThruAll` 找不到实体。** 现象：`ValueError: Cannot find a solid on the stack or in the parent chain`。

原因：孔的草图建在全新 `Workplane` 上，父链里没有实体。解法：先 `body.faces("<Z").workplane()` 把工作平面挂到实体面上，再画孔轮廓。

**坑 3：倒角放在 union 之后。** 现象：底面外缘与轮毂、孔的边混在一起，选择器难以只命中外缘。解法：倒角在 union 前对底盘单独执行，此时底面只有一条外缘圆边。

**Q1：为什么体积对照能做到 0.0000%？** OCCT 布尔与倒角是 BRep（边界表示）上的精确运算，CQ 体积是精确积分；解析侧 Pappus 修正同样是精确公式——两边都没有离散化，差的只有浮点舍入。

**Q2：STEP 为什么比 STL 精确一个数量级？** STEP 是 BRep 格式，存的是解析面（圆柱面、平面）与精确参数；STL 只存三角面片顶点（float32），几何被离散化（项目 5 的 0.216% 误差即来源于此）。

**Q3：参数化与清单后面的项目怎么衔接？** 项目 9 的 Gmsh 可以直接读本实验导出的 STEP 做网格划分，"参数改了 → 几何重生 → 网格重生 → 仿真重生"的全自动链路从这一环开始成为可能。
