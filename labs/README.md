# 🐍 labs：Python CAE 算法实验（3/24 进行中）

> 清单来源 [docs/cae.md](../docs/cae.md)：从数值地基走到 FEM/CFD 求解链。与 freecad 线互补（那边练建模软件、这边写算法内核）；已完成的 3 个实验是后续网格与求解项目的地基。

进度：**3/24 (13%)** ███░░░░░░░░░░░░░░░░░░

## 🚀 快速开始

前置：Python ≥3.10 + numpy/scipy/matplotlib/pytest。从仓库根执行：

```bash
cd labs/03_geom_algos && ./geom_algos.sh all   # run → verify → clean
```

诚实预期：断言用固定种子（逐字可复现），耗时数字随机器浮动——对照实验永远以数字为准。

## 📚 实验总表

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [01](01_sparse_solver/README.md) | 稀疏线性求解工作台 | CG/GMRES + Jacobi/ILU 预条件对比 | 2000×2000 Laplacian CG+ILU ≤300 迭代达 1e-8 |
| [02](02_interp_quad/README.md) | 插值·积分·形函数 | Lagrange/Runge、Gauss 积分、等参映射 | 收敛阶断言 |
| [03](03_geom_algos/README.md) | 计算几何算法集 | 凸包/PIP/k-d 树 × 成熟库对照 | 5000/5000 最近邻一致 |

## 🧭 学习路线

编号即顺序：数值地基（01-02）→ 计算几何（03）→ 后续按 [docs/cae.md](../docs/cae.md) 推进网格生成与 FEM 链。

## 🔧 环境要求

Python ≥3.10；numpy/scipy/matplotlib/pytest（本机 conda `cae` 环境）。
