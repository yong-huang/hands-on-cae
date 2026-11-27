# 17 · dolfinx 生产级并行 FEM：PETSc 求解、MPI 一致性与 EB 对照

> 装 dolfinx（conda-forge osx-arm64 全家桶），同一悬臂梁弱形式在全局域与串行独立域双路求解，L2 范数差钉进 1e-8，挠度对照 EB 理论。
> 读完本篇你能：在 Apple Silicon 上跑通 mpirun -np 4 的 FEM、写出并行安全的 DOF 统计（allreduce）、识别"域分解后右端不在本 rank"这类分布式陷阱。

## Background

scikit-fem（项目 13）单核可以解到几十万自由度，但真正的生产 CAE 需要跨进程并行：百万自由度的网格分到多核、PETSc 的 Krylov 求解器跨进程迭代。这一步的工具是 FEniCSx 生态（dolfinx + UFL + PETSc + MPI）。

Apple Silicon 上装 FEniCSx 曾是老大难：conda-forge 直连超时、PyPI 无 macOS wheel。

本实验用 TUNA 镜像 + mamba（libmamba 求解器）实测打通——fenics-dolfinx 0.11.0 全家桶（含 PETSc 3.25.6）真实可装，清单里的"待探活"标记就此翻案。

并行正确性有自己的验证范式：同一网格、同一弱形式，全局域（COMM_WORLD 分区求解）与串行独立域（COMM_SELF）各解一次，解的 L2 范数差必须钉在浮点舍入水平——这正是本实验的第二条断言。

## What

这个装置是双 comm 对照：全局域解（mpirun -np 4 分区）与串行解（COMM_SELF 独立域）从同一弱形式出发，L2 范数与端部挠度双指标对照，外加 PETSc 直接法的残差监控。

可以把域分解想象成把一张试卷撕成四份分给四个人各做一块：每人的"局部答案"只覆盖自己那块网格。但和分工不同，块与块的接缝必须严丝合缝——本实验踩到的坑正是"右端载荷的 DOF 全在别人那块上，本地统计出空数组"。

![dolfinx 生产级 FEM 对照实验](images/dolfinx-beam.svg)

> 🌐 **交互版**：本地打开 [`images/dolfinx-beam.html`](images/dolfinx-beam.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 并行/串行 L2 差 | COMM_WORLD 解 vs COMM_SELF 解 | 8.1e-10（阈值 1e-8） |
| 端部挠度 | 右端 uy 均值 vs PL³/3EI | 误差 0.60% |
| 直接法残差 | ‖b−Ax‖ | 2.8e-10 |
| XDMF 导出 | ParaView 可读 | 串行模式写出 ✓ |

## When to Use

**典型场景**：中大规模 FEM（>10 万自由度）的生产求解；需要 PETSc 求解器生态（多重网格、域分解预条件）的场景；把项目 13 的原型推到多核。

**何时不用**：万级自由度以内 scikit-fem 更轻；笔记本上跑 4 进程对小问题不会更快（通信开销大于收益）——并行收益从十万自由度起步。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 原型/教学 | scikit-fem（项目 13） | 纯 Python、安装零负担 |
| 生产并行 | dolfinx + PETSc（本实验） | MPI 分区 + Krylov 生态 |
| 专用求解器 API | dealii/FEniCS C++ | 更底层、更高性能上限 |

## Quick Start

前置：专用 dolfinx conda 环境（不要装进 cae 环境，避免 PETSc 依赖冲突）：

```bash
~/miniforge3/bin/mamba create -n dolfinx -y \
  -c https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge \
  python=3.12 fenics-dolfinx mpi4py pytest
```

以下命令从仓库根目录执行（第一条命令进入实验目录；FI_PROVIDER=tcp 是本机 MPI 网卡探测的必要参数）：

```bash
cd labs/17_dolfinx_parallel
PYTHON_DOLFINX=$HOME/miniforge3/envs/dolfinx/bin/python ./dolfinx_beam.sh all
```

`run` 步骤输出（节选：serial 段与 parallel 段各打印一遍；MPICH 退出时的 OFI Abort 噪声为已知无害现象）：

```
=====> [serial] 串行（COMM_SELF 独立解 + 全局解）求解与 EB 对照
== dolfinx 0.11.0 悬臂梁（P2 矢量, ν=0, L/h=10）==
全局自由度 11810  PETSc 直接法残差 2.79e-10
端部挠度 |FEM|=4.024047  EB=4.000000  误差=0.60%（阈值 <5%）
解 L2 范数：当前 comm=6.197024165694  串行对照=6.197024165694  差=0.00e+00（阈值 <1e-8）
ASSERTIONS OK

=====> [parallel] mpiexec -np 4 并行运行（同一断言）
解 L2 范数：当前 comm=6.197024168369  串行对照=6.197024167561  差=8.09e-10（阈值 <1e-8）
ASSERTIONS OK
```

`verify` 步骤跑三条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_dolfinx_beam.py::test_tip_deflection_vs_eb PASSED                   [ 33%]
test_dolfinx_beam.py::test_parallel_serial_l2 PASSED                     [ 66%]
test_dolfinx_beam.py::test_xdmf_saved PASSED                             [100%]
============================== 3 passed ===============================
```

诚实预期：并行/串行 L2 差在 4 进程下是 8.1e-10 而不是 0——不同分区下求和顺序不同，浮点舍入路径不同，这是并行计算的本质属性；阈值 1e-8 为它留出空间。MPICH 程序正常结束后仍打印 OFI Abort 栈（finalize 阶段的网卡探测噪声），不影响结果与退出语义。

## How It Works

数据流分四步（对应上图泳道）：专用环境就绪 → 全局/串行双路求解 → L2 与挠度双指标对照 → 断言收口。

并行安全的 DOF 统计是本实验的核心模式：

```python
right = np.isclose(dof_coords[:, 0], L)
local_sum = float(np.sum(uy_vals[right]))     # 本 rank 拥有的右端 dof
local_n = int(right.sum())
total = comm.allreduce(local_sum, op=MPI.SUM)  # 全局归约
count = comm.allreduce(local_n, op=MPI.SUM)
return total / count
```

域分解后右端 DOF 只属于部分 rank——其他 rank 的切片是空数组，`np.mean(空)` 得 NaN 并毒化整条链路。

shift-invert 无关，这里用 PETSc 直接法（PREONLY+LU）：

```python
solver.setType(PETSc.KSP.Type.PREONLY)
solver.getPC().setType(PETSc.PC.Type.LU)
```

你在输出里看到的"残差 2.79e-10"，来自 ‖b−Ax‖ 的 PETSc 归约范数；"差 8.09e-10"来自双 comm 解的 L2 对照——两条断言分别钉住"并行正确"与"物理正确"。

## Pitfalls & Q&A

**坑 1：mpiexec 默认 OFI provider 挂起。** 现象：`mpirun -np 4` 后进程全部卡死（探测 `bridge105` 网卡超时）。

原因：conda MPICH 的 libfabric 默认 provider 在桌面 macOS 不可用。解法：`mpiexec -genv FI_PROVIDER tcp ...`；单进程跑 python 也建议 `FI_PROVIDER=tcp` 前缀（退出时的 Abort 栈即源于此）。

**坑 2：域分解后局部统计出空数组。** 现象：并行挠度计算得到 NaN（RuntimeWarning: invalid value in scalar divide）。

原因：右端 DOF 全在其他 rank，本地切片为空。解法：局部求和 + allreduce（见上文代码），空数组安全。

**坑 3：P2 函数直接写 XDMF 报错。** 现象：`Degree of output Function must be same as mesh degree`。

解法：先 interpolate 到 P1 函数空间再写；且本机 HDF5 非并行构建，多进程写会死锁——导出仅在单进程模式执行。

**坑 4：skfem 习惯带来的 API 偏差。** `get_dofs()` → `locate_dofs_topological`；`sym_grad` → `ufl.sym(ufl.grad(...))`；`CellType.crossed` → `DiagonalType.crossed`（独立枚举）。

跨库写代码时先查目标库签名，勿靠记忆平移。

**Q1：为什么并行/串行 L2 差不是精确 0？** 全局归约的求和顺序与单进程不同，浮点加法不满足结合律，结果差在机器精度量级（本实验 8.1e-10，相对差 1.3e-10）。

任何声称"逐位一致"的并行验证都值得怀疑。

**Q2：diagonal=crossed 对精度有什么影响？** 矩形网格的斜边方向影响 P1 单元的各向异性；P2 下对挠度影响已到 0.6% 量级以下。只在需要严格网格收敛研究时才需要控制 diagonal 方向。

**Q3：这与清单收官项目什么关系？** 项目 24 的 mini-CAE 流水线里，"网格→求解→可视化"环节可替换为 dolfinx 链路（本项目产出的 beam.xdmf 正是 PyVista 可读格式）；两条求解链互为对照。
