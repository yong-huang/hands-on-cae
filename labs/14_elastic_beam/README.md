# 14 · 线弹性悬臂梁与 von Mises：矢量弱形式与应力恢复

> 用 P2 矢量单元解平面应力线弹性悬臂梁：端部挠度对照欧拉-伯努利理论、反力平衡断言、von Mises 应力 L2 投影出云图。
> 读完本篇你能：写矢量值弱形式与本构张量、解释"体积分点上取不到端面"的载荷施加坑、把积分点应力投影成节点云图。

## Background

项目 13 的泊松方程是标量问题；结构力学的主角是位移场 u=(ux,uy)——矢量场，且本构把应变张量映成应力张量。多一维自由度、多一层张量代数，坑也成倍出现。

验证的锚点还是材料力学：细长悬臂梁（L/h=10）端部挠度 PL³/3EI 是教科书公式。但弹性力学公式到 FEM 之间隔着三件事：泊松效应（ν≠0 时平面应力比梁理论刚）、剪切变形（L/h 越小越显著）、单元剪切锁死（线性三角形单元压不出弯应变，挠度被低估百分之几十）。

本实验用三个选择把对照做干净：ν=0 消除泊松增刚、P2 二次单元免疫锁死、L/h=10 让剪切变形退居千分位。于是 FEM 与 PL³/3EI 的差距只剩可预期的 0.6%。

## What

这个装置是一条矢量 FEM 链：材料矩阵 D 与几何（矩形 L/h=10）驱动 P2 矢量单元装配，左端固支、端面剪切载荷（合力 P），解出位移场后分三路校验——挠度对照 EB 理论、反力合力对照载荷、应力恢复成 von Mises 云图。

可以把 P2 矢量单元想象成"每个顶点和每条边中点都长着两只脚"的弹簧网：每只脚记录一个方向的位移。但和普通弹簧网不同，单元内部的应变由这些脚的位移差分插值出来——脚太稀（P1）时弯不下去（锁死），脚加倍（P2）后弯曲模式才能被表达。

![线弹性悬臂梁 von Mises 对照实验](images/elastic-beam.svg)

> 🌐 **交互版**：本地打开 [`images/elastic-beam.html`](images/elastic-beam.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 端部挠度 | 2754 自由度 vs PL³/3EI | 误差 0.60% |
| 反力平衡 | 固定端竖向反力合力 vs P | 残差 0.000% |
| von Mises | 固定端最大应力 | 57.5（梁理论 60） |
| 悬臂形状 | 固端零位移、端部最大 | 全部成立 |

## When to Use

**典型场景**：支架/托架/连接件的强度校核（von Mises 对比许用应力）；装配体变形评估（间隙与干涉）；给项目 23 非线性塑性打前站（弹性切线刚度的骨架）。

**何时不用**：细长杆系结构（梁壳单元效率高一个量级）；屈曲/接触等非线性问题（线性弹性只覆盖小变形）。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 二维连续体应力 | 本实验（P2 平面应力） | 通用、免锁死 |
| 细长梁系 | 梁单元（项目 12） | 自由度少两档 |
| 薄板壳 | 板壳单元 | 需要转角自由度 |

## Quick Start

前置：Python ≥3.10，`pip install scikit-fem numpy matplotlib pytest`（本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/14_elastic_beam
./elastic_beam.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：网格由固定参数生成，同一环境下每次运行逐字一致）：

```
== 线弹性悬臂梁（P2 矢量单元, ν=0, L/h=10）==
2754 自由度
端部挠度 |FEM|=4.024025  EB 理论 PL³/3EI=4.000000  误差=0.60%（阈值 <5%）
固定端竖向反力合力 vs 载荷 P 的残差 = 0.000%（阈值 <1%）
位移幅值范围 [0.0000, 4.0355]（固定端 0，端部最大）
von Mises 最大 57.5（应出现在固定端上下表面）

saved: elastic_clouds.png -> images
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_elastic_beam.py::test_tip_deflection_vs_eb PASSED                   [ 25%]
test_elastic_beam.py::test_reaction_balance PASSED                       [ 50%]
test_elastic_beam.py::test_displacement_shape PASSED                     [ 75%]
test_elastic_beam.py::test_visuals_exist PASSED                          [100%]
============================== 4 passed in 0.31s ===============================
```

![位移幅值与 von Mises 云图](images/elastic_clouds.png)

诚实预期：0.60% 的残差来自 P2 单元对固定端局部应力的离散（EB 理论本身忽略剪切变形贡献约 0.3%）；von Mises 峰值 57.5 略低于梁理论 60，因为三角网格在固定端角点的应力奇异被适度抹平——细化网格会缓慢逼近 60 但不会到达（自由端理论应力有奇异性）。

## How It Works

数据流分四步（对应上图泳道）：材料与几何输入 → P2 矢量装配与端面载荷 → 求解与三路校验 → 断言与双云图收口。

矢量弱形式的核心是把本构写成张量函数：

```python
def stress_tensor(ev, D):                     # ev = sym_grad(v)，(2,2,·) 应变张量
    sx = D[0,0]*ev[0,0] + D[0,1]*ev[1,1]
    sy = D[1,0]*ev[0,0] + D[1,1]*ev[1,1]
    txy = D[2,2]*(ev[0,1] + ev[1,0])          # γ = 2εxy
    return np.stack([[sx, txy], [txy, sy]])

@BilinearForm
def stiff(u, v, _):
    return ddot(sym_grad(u), stress_tensor(sym_grad(v), D))
```

端部载荷必须用 FacetBasis——体积分点的 x 坐标永远取不到端面值，`w.x[0] > L-ε` 的掩码在体积分上会得到全零载荷（解恒为 0 的根因）：

```python
right = mesh.facets_satisfying(lambda x: x[0] > L - 1e-9)
fb = FacetBasis(mesh, basis.elem, facets=right)
b = asm(tip_load, fb)
```

von Mises 在积分点上算出后是"每积分点一个值"，plot 无法直接用——L2 投影到 P2 节点：

```python
M = asm(mass, sb3)
f = asm(weighted, sb3, vmq=vm_q)              # vmq 与 sb3 求积点逐元对齐
vm_nodal = spsolve(M.tocsc(), f)
```

## Pitfalls & Q&A

**坑 1：sym_grad 返回的是 2×2 张量。** 现象：按 (εxx,εyy,γxy) 三分量索引报 `IndexError: size 2`。解法：按张量分量 ev[0,0]/ev[1,1]/ev[0,1]+ev[1,0] 取，γ 自己乘。

**坑 2：体积分点施加载荷得到零向量。** 现象：解恒为 0、von Mises 全 0。原因：掩码 `w.x[0] > L-ε` 在体积分点上永不成立。解法：面载荷用 FacetBasis（见上文代码）。

**坑 3：get_dofs() 默认夹死整个边界。** 现象：解恒 0（整个外边界都不动）。原因：无参 get_dofs() 返回全部边界自由度，而悬臂只需夹左端。解法：`get_dofs(facets=left_facets)`。

**坑 4：矢量基的 plot/draw 直接用会越界。** 现象：`IndexError: index 1380 out of bounds`。原因：矢量基的 refinterp 按标量分量工作。解法：标量量（位移幅值、投影后应力）画在标量 Basis 上。

**Q1：为什么 ν=0？** ν≠0 时固定端附近泊松约束产生额外刚度，EB 对照偏差从 0.6% 涨到 2~3%；本实验目标是验证弹性链路，ν=0 让"FEM vs 梁理论"的对照最干净。工程算例用真实 ν 即可，公式不需改动。

**Q2：反力残差为什么是 0.000%？** r=Ku-b 在固定端自由度上的值就是节点反力，竖向求和按线弹性平衡必须等于端部载荷 P——这是离散层面恒等式（只要载荷与反力统计口径一致），残差非零说明载荷向量装配有错。

**Q3：von Mises 为什么要投影而不是直接画？** 应力在积分点上最准（二次单元的应变是线性的，节点处反而超收敛差）；直接画积分点数组会因"数组长度≠基函数个数"而越界。L2 投影把它映射回节点，云图才能 gouraud 平滑。
