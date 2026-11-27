# 13 · 2D 泊松方程 scikit-fem 全链：弱形式、收敛阶与非结构网格

> 用 scikit-fem 声明式弱形式解 2D 泊松方程：P1/P2 收敛阶断言、gmsh 非结构网格接入（复用项目 11 接口）、解场云图。
> 读完本篇你能：写出正确的弱形式与 L2 误差泛函、把"收敛阶"从直觉变成 log-log 断言、看懂"误差对自由度拟合为什么会减半"。

## Background

项目 12 手搓了 1D 装配循环，但 2D 三角网格的装配（每单元 3 顶点 3 边的索引、面积分、边界提取）手写要上百行且极易出错。工程上 2D+ 的 FEM 都用声明式框架：弱形式写成 Python 函数，装配交给库。

弱形式本身就是"验证场"：把 -Δu=f 两边乘测试函数 v、分部积分，得到 ∫∇u·∇v = ∫fv——解析解代入必须精确成立。制造解方法（MMS）反其道而行：先指定一个光滑 u（如 sin(πx)sin(πy)，边界恰好为 0），算出对应的 f，再让数值解去逼近它——真值全程可解析。

scikit-fem 是这套思路的 Python 标准实现。本实验用它跑通"网格→弱形式→求解→L2 误差→收敛阶"，并以 gmsh 非结构网格验证接口的通用性。

## What

这个全链是一个双网格收敛装置：制造解与源项喂给 P1/P2 两套单元在均匀网格上做加密实验（拟合 L2 收敛阶），同一弱形式再吃一份 gmsh 非结构网格做"真实网格"对照。

可以把弱形式想象成加权表决：每个测试函数 v 是一位评委，要求"残差×权重"的积分票数为零；基函数就是评委名单。但和表决不同，评委的权重由 Sobolev 空间决定——P2 单元的评委能感知曲率，所以同一网格下精度高一档（收敛阶 2→3）。

![2D 泊松方程 skfem 全链对照实验](images/poisson-skfem.svg)

> 🌐 **交互版**：本地打开 [`images/poisson-skfem.html`](images/poisson-skfem.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| P1 L2 收敛阶 | 4 层加密对 h 拟合 | 2.152 ∈[1.8, 2.2] |
| P2 L2 收敛阶 | 同上 | 3.152 ∈[2.8, 3.2] |
| gmsh 非结构精度 | 与均匀网格节点误差对照 | 比值 0.25（反超 4 倍） |

## When to Use

**典型场景**：任何自洽椭圆问题（热传导、静电位、渗流）的快速求解原型；新求解器的交叉验证基准（本项目 12 手搓链的 2D 升级版）；给项目 14 线弹性铺路（同一装配-求解骨架）。

**何时不用**：对流主导问题（需要稳定化格式，见项目 18）；大规模 3D（scikit-fem 单核装配到百万自由度会吃力，那是项目 17 dolfinx+PETSc 的领地）。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 手搓理解装配 | 项目 12（1D） | 每行都可插桩 |
| 2D 声明式快速出解 | scikit-fem（本实验） | 弱形式 5 行、装配一行 |
| 并行大规模 | dolfinx（项目 17） | MPI+PETSc 生态 |

## Quick Start

前置：Python ≥3.10，`pip install scikit-fem gmsh meshio h5py numpy matplotlib pytest`（本仓库统一用 cae conda 环境）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/13_poisson_skfem
./poisson_skfem.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：网格由固定参数生成，同一环境下每次运行逐字一致）：

```
== P1 收敛实验（均匀网格 refined 2..5）==
  ndof=   25  L2 误差=7.596e-02
  ndof=  289  L2 误差=5.201e-03
  ndof= 1089  L2 误差=1.307e-03
P1 L2 收敛阶 = 2.152（期望 ∈[1.8, 2.2]）

== P2 收敛实验 ==
  ndof=  289  L2 误差=4.571e-04
  ndof= 4225  L2 误差=7.142e-06
P2 L2 收敛阶 = 3.152（期望 ∈[2.8, 3.2]）

== gmsh 非结构网格（经 P11 to_solver 接口）==
gmsh 非结构 377 自由度: 节点最大误差=7.991e-04
均匀网格   289 自由度: 节点最大误差=3.203e-03
比值（同量级应 <3）= 0.25

saved: poisson_cloud.png -> images
```

`verify` 步骤跑四条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_poisson_skfem.py::test_p1_convergence_order PASSED                  [ 25%]
test_poisson_skfem.py::test_p2_convergence_order PASSED                  [ 50%]
test_poisson_skfem.py::test_gmsh_unstructured_accuracy PASSED            [ 75%]
test_poisson_skfem.py::test_visuals_exist PASSED                         [100%]
============================== 4 passed in 0.32s ===============================
```

![gmsh 非结构网格上的解场云图](images/poisson_cloud.png)

诚实预期：P1 的 2.152 略超 2.0 是 refined 系列网格只有 4 档、渐近区未完全进入的正常表现；gmsh 非结构反超均匀 4 倍来自其 377 自由度略多且 meshio 三角化质量均匀，比值断言放宽到 <3 只要求"同量级"。

## How It Works

数据流分四步（对应上图泳道）：制造解与网格输入 → 弱形式装配求解 → L2 泛函对照 → 断言与云图收口。

弱形式五行（声明式的全部）：

```python
@BilinearForm
def laplace(u, v, _):
    return dot(grad(u), grad(v))

@LinearForm
def load(v, w):
    return f_source(w.x[0], w.x[1]) * v
```

L2 误差用泛函在高精度求积点上逐点对照：

```python
@Functional
def err2(w):
    return (u_exact(w.x[0], w.x[1]) - w.w) ** 2      # w.w 是 FE 解在场点的值
```

你在输出里看到的"收敛阶 3.152"，来自对 h 拟合——初版对自由度数 ndof 拟合得到 1.576（恰好减半，因 ndof~h⁻²），P2 理论阶 3 被"折半"成 1.5：误差本身是对的，拟合变量错了。

## Pitfalls & Q&A

**坑 1：helpers 的 grad 没导入。** 现象：`NameError: name 'grad' is not defined`（在装配深处的 kernel 里抛出）。解法：`from skfem.helpers import dot, grad`——报错栈远离出错点，先查 import。

**坑 2：对自由度数拟合收敛阶。** 现象：P2 拟合出 1.576 而不是 3。原因：err~h^p 而 ndof~h⁻²，对 ndof 拟合斜率恰为 p/2（实测 1.576≈3/2，理论自洽地错）。解法：换算 h=1/√ndof 后再拟合。

**坑 3：Functional 里写 w.w[0]。** 现象：P2 误差恒为 0.46（≈√mean u²，解像被当成了 0）。原因：skfem 12 的 w.w 已是场值数组，[0] 取到零号基函数分量。解法：直接用 w.w（P1/P2 通吃）。

**Q1：为什么制造解选 sin(πx)sin(πy)？** 单位方腔上边界恒为 0，齐次 Dirichlet 条件天然满足，不需要单独施加非齐次边值；f=-Δu 逐点解析，任何一处实现错误都会立刻显形。

**Q2：P2 的 3.152 为什么略超 3.0？** refined(2..5) 只有 4 档且最细网格刚进渐近区，舍入与超收敛样本让拟合略偏高；工程验收的区间 [2.8, 3.2] 就是为此留的余量。

**Q3：项目 11 的接口在这里怎么用？** `to_solver(msh, xdmf)` 两行把 gmsh .msh 变成 points+triangles，包装成 MeshTri 即可求解——P11→P13 的依赖方向在验收里被固定，接口签名变化会立刻破坏本实验。
