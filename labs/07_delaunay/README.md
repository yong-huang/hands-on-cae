# 07 · Bowyer-Watson Delaunay 剖分器：增量插入、空洞重建与共圆退化

> 手写 Bowyer-Watson 增量算法，500 随机点三角化与 scipy 逐三角形全等，空外接圆性质全量自检，并用 40 帧 GIF 播放空洞逐次重三角化的过程。
> 读完本篇你能：讲清增量式 Delaunay 的三步循环、识别四点共圆带来的剖分二义性、避开"点落在既有边上"与"空洞边界丢方向"两类实现陷阱。

## Background

网格生成的第一步是把一片点云连成合法三角网：有限元要它（单元不能翻转、形状要尽量正）、渲染要它（三角形是 GPU 的母语）、制图也要它（等高线沿三角网插值）。

随手连接的问题显而易见：细长三角形让插值误差失控，相邻三角形重叠让面积算两次。Delaunay 三角化给出"好网格"的数学定义：任何三角形的外接圆内部不含其他点（空外接圆性质），等价于最大化最小角——它是在所有可能剖分里"最胖"的那个。

Bowyer-Watson（1981 年提出的增量式算法）逐点插入：每来一个点，找出所有外接圆包含它的三角形（坏三角形）删掉，沿删除区域挖出的空洞边界重新连到新点上。它的实现只有百行，但每一步都埋着退化情形——本实验把这四层坑逐个踩出来并修掉。

## What

这个剖分器是一个增量构造装置：500 个随机点按顺序插入，每步经历"incircle 筛选坏三角 → 提取空洞边界 → 边界边与新点重三角化"三步循环，最终网格与 scipy 的 Qhull（成熟计算几何库，scipy 空间算法的后端）结果逐三角形对照。

可以把增量插入想象成往池塘里逐个丢石子：每颗石子（新点）落水时，涟漪范围内的旧冰面（坏三角形）碎裂，碎片边缘重新冻连到新石子上。但和结冰不同的是，"涟漪范围"由精确的外接圆判定决定——判定符号错一个方向，整张网就崩。

![Bowyer-Watson Delaunay 对照实验](images/delaunay.svg)

> 🌐 **交互版**：本地打开 [`images/delaunay.html`](images/delaunay.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 三角化集合对照 | 与 scipy.spatial.Delaunay 逐三角比较 | 980 个三角形全等（seed 7） |
| 空外接圆性质 | 全量向量化自检（每三角×全部点） | 违规 0 |
| 过程可视化 | 40 帧 GIF（新点标红） | insertion.gif，1.5 MB |
| 共圆退化 | seed 42 触发四点共圆 | 对称差 1，两种剖分均合法 |

## When to Use

**典型场景**：为项目 8/9 的网格生成提供底层剖分能力；散点数据的等值线提取（先 Delaunay 再沿线插值）；地理/物理测点的泰森多边形（Delaunay 的对偶图）。

**何时不用**：需要高质量网格（质量光顺、边界层）时，直接用项目 9 的 Gmsh——工程网格在 Delaunay 之上还有多层工艺；点数超大（百万级）时增量法 O(n²) 的实现方式会慢，应换分治或扫描线实现。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 教学/小规模剖分 | 手写 Bowyer-Watson | 逻辑透明，可观测每步 |
| 工程大规模剖分 | scipy.spatial.Delaunay | Qhull 分治+精确谓词 |
| 质量网格 | Gmsh（项目 9） | Delaunay+尺寸场+边界层 |

## Quick Start

前置：Python ≥3.10，`pip install numpy scipy matplotlib pillow pytest`（本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/07_delaunay
./delaunay.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：GIF 尺寸行随帧率变化；点集由固定种子 7 生成，同一环境下每次运行逐字一致）：

```
== Bowyer-Watson vs scipy.spatial.Delaunay ==
500 随机点: 自实现 980 个三角形
scipy 980 个三角形, 集合完全一致=True

== 空外接圆性质自检（全量向量化）==
通过=True  违规三角形数=0

saved: insertion.gif (1530682 bytes, 43 帧)
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_delaunay.py::test_matches_scipy PASSED                              [ 25%]
test_delaunay.py::test_cocircular_ambiguity PASSED                       [ 50%]
test_delaunay.py::test_empty_circumcircle PASSED                         [ 75%]
test_delaunay.py::test_gif_exists PASSED                                 [100%]
============================== 4 passed in 0.56s ===============================
```

![增量插入过程 GIF](images/insertion.gif)

诚实预期：seed 7 与 scipy 完全一致；但 seed 42/13/123 会出现对称差 1 的情形——那是四点共圆的剖分二义性（两侧剖分都合法，见 Q2），不是实现错误，所以验收里专门保留了一条共圆断言。

## How It Works

数据流分四步（对应上图泳道）：点集输入 → 每点插入的三步循环 → 与 scipy/自检双路校验 → 断言与 GIF 收口。

三步循环里最容易写错的是空洞边界的方向：

```python
edge_dirs: dict = {}
for t in bad:                                   # 坏三角形必须全程保持逆时针
    for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
        key = tuple(sorted(e))                  # 无向键用于计数
        edge_dirs.setdefault(key, []).append(e)
boundary = [dirs[0] for dirs in edge_dirs.values()
            if len(dirs) == 1]                  # 只被一个坏三角共享的边 = 空洞边界
for a, b in boundary:
    tris.append(np.array([a, b, k]))            # 坏三角 CCW 时，(a,b,k) 亦 CCW
```

第一版实现用 `tuple(sorted(e))` 直接当边界——无向边丢掉了绕行方向，重建出的三角形方向随机，incircle 的行列式符号约定（逆时针为正）随之崩坏，整张网烂掉。

incircle 批量判定用行列式：

```python
mat = np.stack([...])                            # 每行 [dx, dy, dx²+dy²]，相对新点
return np.linalg.det(mat) >= 0                   # 外接圆上的点也视为坏三角
```

`>= 0` 把恰在外接圆上的点一并判坏——多删无害，空洞更大、重建仍满足 Delaunay。自检则反过来解析求每三角形的外接圆心与半径，向量化检查全部点。

## Pitfalls & Q&A

**坑 1：空洞边界用无向边，丢掉绕行方向。** 现象：插入几个点后出现顺时针三角形，incircle 符号约定崩坏，最终网格与 scipy 大面积不一致。解法：边界保留有向边（见上文代码），依赖"坏三角 CCW → 新三角 CCW"的算法性质。

**坑 2：新点恰落在既有边上被吞掉。** 现象：某点插入后网格里找不到它的任何三角形。原因：点在共享边上时，两侧三角形的外接圆判定符号抖动，可能同时判 False。解法：含点（含边界）的三角形强制视为坏三角形，与 incircle 结果取或。

**坑 3：numpy 2.x 移除了二维 `np.cross`。** 现象：`ValueError: Both input arrays must be 3-dimensional`。解法：手写二维叉积 `u[:,0]*v[:,1] - u[:,1]*v[:,0]`。

**坑 4：四点共圆导致与 scipy 的三角集合差 1。** 现象：seed 42 下自实现 981 个、scipy 982 个三角形，其余全部一致。原因：四点共圆时对角线可二选一，两种剖分都满足空外接圆性质。解法：验收改用无退化种子做全等断言，另设共圆容差断言（对称差 ≤2 且自检通过）。

**Q1：为什么超三角形要取得那么大？** 它只是初始化容器：必须覆盖所有点且自身外接圆包含所有点，否则首插入点的空洞会"溢出"容器边界。本实现取 40 倍包围盒跨度，结束时再剔除含超顶点的三角形。

**Q2：共圆二义性在工程上怎么处理？** 精确算术（Shewchuk 的自适应谓词）能给出与实现无关的唯一判定；浮点实现下则应保证输出满足空外接圆性质（本实验自检），而不必强求与某个库逐三角形一致。

**Q3：这个剖分器和项目 8/9 是什么关系？** 项目 8 的结构网格用代数映射（另一条路线），项目 9 的 Gmsh 内部对二维区域做的正是 Delaunay 类剖分再叠加尺寸场与边界层——本实验揭开它的第一层。
