# 04 · B 样条与 NURBS 引擎：Cox-de Boor 递推与机器精度对照

> 从节点向量出发手写 Cox-de Boor 递推，搭出 B 样条曲线、张量积曲面与有理 NURBS 整圆，全程对照 scipy 做机器精度断言。
> 读完本篇你能：解释节点重复度如何控制曲线光滑度、用权因子 1/√2 让二次曲线精确画出圆、避开"u=t_max 处基函数全为 0"这类端点约定坑。

## Background

描述一条自由曲线，课本方法是用一根高次多项式穿过所有型值点，或者用许多短直线段折线逼近。

两种做法在 CAD 里都不合格：高次多项式对圆弧这类基本形状只能近似（多项式是有理函数的特例，画不出精确圆），而且牵一发动全身——动一个型值点整条曲线都变形；折线则在放大后暴露棱角，且数据量随精度线性膨胀。

B 样条（Basis spline，用一组局部支撑的基函数加控制点表达的曲线）给出了第三条路：曲线只被附近的控制点影响（局部控制），升阶与加密节点都不破坏已有形状。

它的有理化版本 NURBS（Non-Uniform Rational B-Spline，非均匀有理 B 样条）更进一步——引入权因子后，二次曲线可以精确表示圆。

NURBS 因此成为 CAD 交换标准（STEP）的几何内核语言，也是清单项目 6 中 CadQuery 底层 OCCT（OpenCASCADE，开源几何造型内核）的表达方式。

## What

这个引擎是一个对照实验装置：随机 clamped 节点向量（首尾节点重复度 degree+1、内部节点自由的节点序列）驱动 Cox-de Boor 递推生成全部基函数，再分别构造曲线、张量积曲面与有理 NURBS 圆，逐项对照 scipy。

可以把 B 样条想象成滑轨上的一串关节：每个控制点是一根可拖动的连杆，曲线像被几根弹性杆牵着的路径，动一个控制点只改变附近一小段。但和真实滑轨不同，"关节之间衔接的光滑度"由节点向量的重复度决定——节点重复两次，衔接处就会折出尖角。

![B 样条与 NURBS 引擎对照实验](images/nurbs.svg)

> 🌐 **交互版**：本地打开 [`images/nurbs.html`](images/nurbs.html)。

| 构造 | 输出 | 对照基准 | 实测误差 |
|:---|:---|:---|:---|
| B 样条曲线 | 500 采样点 | scipy.interpolate.BSpline | 6.7e-16 |
| 基函数矩阵 | 500×7 | scipy design_matrix | 3.3e-16 |
| 张量积曲面 | 40×40 网格 | scipy.interpolate.NdBSpline | 6.7e-16 |
| NURBS 全圆 | 400 采样点 | 解析圆半径 r=1 | 2.2e-16 |

## When to Use

**典型场景**：写 CAD 类工具时的轮廓表达（圆弧、倒角、光滑过渡）；曲面片拼装（清单项目 8 的结构网格边界正是参数曲面）；需要"改一处不动全局"的可控造型。

**何时不用**：只求穿过散点的拟合（该用最小二乘或样条插值+节点反算）；控制点 massively 多而曲率简单的场景，折线反而更省。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 精确圆弧/圆锥曲线 | NURBS（有理化） | 多项式 B 样条做不到 |
| 自由曲面片 | 张量积 B 样条 | 双向局部控制 |
| 穿过型值点 | 插值型样条（反算节点） | 本引擎是逼近型，控制点不落在曲线上 |

## Quick Start

前置：Python ≥3.10 且装有 scipy ≥1.12（NdBSpline），`pip install numpy scipy matplotlib pytest`（本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/04_nurbs
./nurbs.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节点向量由固定种子 5 生成，同一环境下每次运行逐字一致；耗时类数字随机器浮动）：

```
== Cox-de Boor 对照 scipy.interpolate.BSpline ==
随机 3 次 clamped 曲线（1 组内节点×3）: 500 点最大误差 = 6.66e-16
基函数矩阵对照 design_matrix: 最大误差 = 3.33e-16

== NURBS 全圆（二次有理化）==
400 采样点半径误差 max = 2.22e-16（解析圆 r=1）

== 张量积曲面对照 scipy.interpolate.NdBSpline ==
40×40 采样点最大误差 = 6.66e-16
四角与控制网格角点重合误差 = 0.00e+00

saved: basis.png / circle.png / surface.png -> images
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_nurbs.py::test_cox_de_boor_matches_scipy PASSED                     [ 25%]
test_nurbs.py::test_nurbs_circle_radius PASSED                           [ 50%]
test_nurbs.py::test_surface_corners_and_scipy PASSED                     [ 75%]
test_nurbs.py::test_visuals_exist PASSED                                 [100%]
============================== 4 passed in 0.55s ===============================
```

![NURBS 整圆与控制多边形](images/circle.png)

诚实预期：对照误差在 1e-16 量级是机器精度（双精度浮点的舍入极限），不同平台可能显示为 0 或略大；NURBS 圆的 2.2e-16 同理。四角重合为 0.0 是精确断言——clamped 端点的基函数退化为 Kronecker δ（只在对应控制点处取 1，其余处取 0）。

## How It Works

数据流分四步（对应上图泳道）：节点向量输入 → Cox-de Boor 从 0 次指示函数逐阶递推 → 三种构造分别组装 → 对照 scipy 与三张可视化收口。

递推的主循环（重复节点保护是关键）：

```python
dl = knots[i + p] - knots[i]
dr = knots[i + p + 1] - knots[i + 1]
term_l = ((u - knots[i]) / dl) * N[:, i] if dl > 0 else 0.0
term_r = ((knots[i + p + 1] - u) / dr) * N[:, i + 1] if dr > 0 else 0.0
newN[:, i] = term_l + term_r
```

区间长度为 0（重复节点）的项按 0 处理——这正是"重复度提升会折出尖角"的机制：递推里一侧贡献被归零，另一侧的基函数在衔接处不再衰减到 0。

端点约定是隐藏最深的一处：

```python
N[:, i] = ((u >= knots[i]) & (u < knots[i + 1])).astype(float)   # 半开区间
at_end = u == knots[-1]                                          # u=t_max 归入最后一个
if at_end.any():                                                 # 非零长度区间
    last_nz = np.nonzero(np.diff(knots) > 0)[0][-1]
    N[np.flatnonzero(at_end), last_nz] = 1.0
```

半开区间约定下，u=t_max 处所有 0 次基函数都是 0（最后区间 [t_max, t_max] 长度为 0，递推中被丢弃）。

不加 u=t_max 的特殊归入，clamped 端点的值会错成 0 而不是最后一个控制点——这正是实测中与 scipy 相差 1.0 的根因。

有理化把圆变成可能：分子 Σw_i N_i P_i 与分母 Σw_i N_i 相除后，权因子 1/√2 加在每段 90° 圆弧的中间控制点上，二次分段恰好扫出半径 1 的圆弧——4 段拼接、9 个控制点画完整圆。

## Pitfalls & Q&A

**坑 1：半开区间约定漏掉 u=t_max。** 现象：与 scipy 对照在端点误差 1.0（差一整个控制点的贡献），其余 499 点全对。原因：`u < right` 让 u=t_max 不属于任何 0 次区间，clamped 端基函数全 0。解法：见上文端点约定代码。

**坑 2：零长度区间的递推项除零。** 现象：重复节点处 nan 扩散。原因：`t_{i+p}-t_i = 0` 时除法未防护。解法：`if dl > 0 else 0.0` 双侧防护，缺一不可。

**坑 3： NdBSpline 的调用签名。** 现象：`TypeError: takes 2 positional arguments but 3 were given`。

原因：scipy 的 N 维 B 样条求值接受一个成对坐标数组 `xi`（形状 (…, ndim)），不支持 `(U, V)` 双参数网格写法。解法：`np.meshgrid` 后 `np.stack(..., axis=-1).reshape(-1, ndim)`。

**坑 4：可视化目录未创建。** 现象：数值断言全过、保存 PNG 时 `FileNotFoundError`。解法：每个出图函数开头 `path.parent.mkdir(parents=True, exist_ok=True)`。

**Q1：节点重复度为什么能制造尖角？** 重复度 m 让该节点处连续性从 C^{p-1} 降到 C^{p-m}；重复度等于次数 p 时基函数在该点取值 1 而邻位为 0，曲线被迫经过控制点并折角——B 样条转贝塞尔片段正是这么切出来的。

**Q2：权因子为什么选 1/√2？** 90° 圆弧的中间控制点距圆心为 sec(45°)=√2 倍半径，要让它与权 1 的端点加权平均后落回圆上，权重比必须是 1:cos(45°)。这是圆锥曲线有理表示的通则（权=sec(夹角/2)）。

**Q3：这张引擎与后面的项目怎么衔接？** 项目 8 的结构网格生成用代数方法铺点（另一条路线），而项目 6 CadQuery 的 OCCT 内核内部就是 NURBS——本引擎让你能读懂它导出的控制点与权重。
