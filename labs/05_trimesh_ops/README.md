# 05 · trimesh 网格几何操作台：布尔、射线与距离场

> 把三角面片网格当一等公民操作：manifold3d 布尔交集、ray casting 命中解析、符号距离场采样，全部对解析真值断言。
> 读完本篇你能：为两实体做布尔并校验 watertight、解释为什么射线命中顺序是隐藏坑、用表面采样点验证零等值面。

## Background

解析几何时代，立方体就是六个不等式，体积一个公式直接算出。一旦几何进入网格流程（3D 打印、仿真、渲染），它变成一堆三角面片：只有顶点坐标和连接表，没有"体积""内部""最近距离"这些语义。

于是每个用网格的人都重造过三样轮子：手写体积积分、手写点面求交、手写内外判定——而且每个实现都可能在退化输入上出错。更麻烦的是两块网格做交集：顶点要重新缝合，处理不好就出现裂缝或自相交（非流形），后续一切计算失真。

trimesh（Python 的三角网格库）把这些操作库化，并把最容易出错的布尔运算交给 manifold3d 引擎（基于流形体的精确布尔库，保证输出仍是 watertight——任意封闭水密网格）。本实验为三个操作各配解析真值：布尔体积用球体积公式、射线命中用半边长、零等值面用球半径，让"操作正确"可断言。

## What

这个操作台是三操作的对照装置：watertight 的盒与球经布尔交集、射线探针、表面采样三条路径，分别对照解析体积、解析命中距离、解析半径。

可以把布尔交集想象成两块积木咬合后留下的公共部分：manifold3d 引擎像高精度锯，锯完的边界自动封胶。但和真实积木不同，输入若本身有裂缝（非 watertight），锯子会拒绝或产出垃圾——所以本实验所有输入都先断言 watertight。

![trimesh 网格几何操作台对照实验](images/trimesh-ops.svg)

> 🌐 **交互版**：本地打开 [`images/trimesh-ops.html`](images/trimesh-ops.html)。

| 操作 | 对照真值 | 实测结果 |
|:---|:---|:---|
| 布尔交集 box ∩ sphere | 球体积 4/3 π r³（球含于盒内） | 误差 0.216%，watertight=True |
| ray casting 中心 6 方向 | 命中距离 = 半边长 0.5 | 6/6 命中，距离全等 |
| SDF 零等值面采样 | 到球心距离 = 半径 | std 0.02%，内部点 SDF>0 |

## When to Use

**典型场景**：3D 打印前修复 STL（补洞、去重、布尔合并）；装配干涉检查（"两个零件是否相交"）。

点云或探针到表面的最近距离查询也会用到——清单 [docs/cae.md 项目 24](../../docs/cae.md) 收官流水线的几何环节会复用本实验的操作函数。

**何时不用**：几何还是解析形式（参数曲面、隐函数）时直接算，转网格是精度自损；超大点集的批量距离场建议用专门的 SDF 库或体素化方案。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 精确解析几何 | 解析式 | 零离散化误差，但表达力有限 |
| 网格布尔与修复 | trimesh + manifold3d | 引擎保证 watertight 输出 |
| 批量距离查询 | ProximityQuery | 表面采样/最近点/符号距离三合一 |

## Quick Start

前置：Python ≥3.10，`pip install trimesh manifold3d rtree numpy matplotlib pytest`（rtree 是 ray_triangle 求交后端的空间索引依赖，容易漏装）。

本仓库统一用 cae conda 环境。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/05_trimesh_ops
./trimesh_ops.sh all      # run + verify + clean 三步
```

`run` 步骤输出（源网格与三节实验全列；采样由固定种子 42 生成，同一环境下每次运行逐字一致；体积数字随细分层级变化）：

```
== 源网格 ==
box: 8 顶点 12 面 watertight=True
sphere: 2562 顶点 5120 面 watertight=True

== 布尔交集（box ∩ sphere, 球含于盒内）==
watertight=True  体积=3.047030  解析=3.053628  误差=0.2161%

== ray casting（单位立方体中心 6 方向）==
命中 6/6=True  命中距离=[0.5 0.5 0.5 0.5 0.5 0.5]  解析半边=0.5  一致=True

== SDF 零等值面（球体表面采样 5000 点，半径 0.90）==
到球心距离 std=0.000177（半径的 0.0197%，阈值 <1%）
内部点 SDF（trimesh 约定内部为正）: 0.899 > 0

saved: boolean_compare.png -> images
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_trimesh_ops.py::test_boolean_watertight_volume PASSED               [ 25%]
test_trimesh_ops.py::test_ray_six_faces PASSED                           [ 50%]
test_trimesh_ops.py::test_sdf_zero_isosurface PASSED                     [ 75%]
test_trimesh_ops.py::test_visuals_exist PASSED                           [100%]
============================== 4 passed in 0.42s ===============================
```

![布尔前后对比](images/boolean_compare.png)

诚实预期：布尔体积误差 0.216% 来自 icosphere 对球的离散化（内接多面体体积必然偏小），细分越高越接近解析值；射线与 SDF 数字是确定性结果，仅种子或细分变化时不同。

## How It Works

数据流分四步（对应上图泳道）：watertight 源网格输入 → 布尔/射线/距离场三条操作路径 → 解析真值对照 → 四条断言与对比图收口。

射线探针的核心是"按发射顺序重排"：

```python
index_tri, index_ray, locs = inter.intersects_id(
    origins, dirs, multiple_hits=False, return_locations=True)
order = np.argsort(index_ray)                     # 返回按命中顺序排，需恢复发射顺序
index_tri = np.asarray(index_tri)[order]
locs = np.asarray(locs)[order]
dist = np.linalg.norm(locs - origins[index_ray], axis=1)
return dist, mesh.face_normals[index_tri]
```

不加重排时，`face_normals[index_ray]` 会把第 k 条射线的命中结果错配到别的射线——实测正是六个"命中距离 0.5"全对、而法向断言全错的根因。

布尔链路一行核心：

```python
result = trimesh.boolean.intersection([box, sphere], engine="manifold")
```

manifold3d 引擎在流形体上做精确布尔（边与边严格求交、重新缝合拓扑），所以输出天然 watertight——这也是它比旧引擎可靠的原因。距离场用 `ProximityQuery.signed_distance`：表面采样点 |SDF|≈0 即零等值面，内部点符号为正（trimesh 约定）。

## Pitfalls & Q&A

**坑 1：射线返回顺序按命中顺序而非发射顺序。** 现象：距离全对、法向断言全错（错位配对）。原因：`intersects_id` 返回数组按内部命中顺序排列。解法：按 `index_ray` 重排后再取法向，见上文代码。

**坑 2：ray_triangle 后端缺 rtree。** 现象：`ModuleNotFoundError: No module named 'rtree'`。原因：纯 Python 求交后端用 rtree 做三角形的包围盒索引加速。解法：`pip install rtree`；用 embree 后端则不需要。

**坑 3：从内部射出时法向是"同向"不是"反向"。** 现象：法向断言写反了。原因：射线从盒中心打到外表面，命中面的外法向与射线方向一致；写"反向"是下意识套用了"打在正面"的直觉。解法：断言前先画清楚射线与面的相对位置。

**坑 4：断言写死理想值忽略参数。** 现象：球半径 0.9 时断言"平均距离≈1.0"失败（实测 0.899）。原因：真值应随参数走，不是背下来的常数。解法：从 mesh 的实际尺寸推导真值，测试参数化。

**Q1：为什么布尔体积偏小 0.216%？** icosphere 是球的内接多面体，顶点都在球面上、面片在弦上——内接多面体体积必然小于球。细分 5120 面时误差已降到 0.2%，翻倍细分误差约减半（收敛阶由面片形状决定）。

**Q2：manifold 引擎为什么能保证 watertight？** 它把网格先转成带符号距离的流形体（每个封闭区域有明确的内外），布尔后在流形域内重新生成拓扑——裂缝和自相交在入口就被拒绝或修复。

**Q3：这与项目 6 的 CadQuery 什么关系？** CadQuery 走 OCCT 的精确几何布尔（结果仍是 NURBS 面），trimesh 走网格离散布尔（结果仍是三角面片）。前者精度高、后者快且对任意三角网格都可用——按下游需求选。
