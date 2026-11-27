# 🐍 labs：Python CAE 算法实验（24/24 已完成）

> 清单来源 [docs/cae.md](../docs/cae.md)：从数值地基走到 FEM/CFD 求解链、验证与交付。与 freecad 线互补（那边练建模软件、这边写算法内核）。

进度：**24/24 (100%)** ████████████████████████

## 🚀 快速开始

前置：统一 cae conda 环境（Python 3.12），依赖见仓库根 [requirements.txt](../requirements.txt)；P17 dolfinx 用独立 conda 环境（见该实验 README）。从仓库根执行：

```bash
cd labs/24_minicae && ./minicae.sh all      # 🏁 收官：一键端到端流水线（推荐先看）
cd labs/01_sparse_solver && ./sparse_solver.sh all   # 从第一个实验开始
```

诚实预期：断言用固定种子（逐字可复现），计时数字随机器浮动——对照实验永远以数字为准。

## 📚 实验总表

### 第一阶段：数值地基（01-02）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [01](01_sparse_solver/README.md) | 稀疏线性求解工作台 | CG/GMRES + Jacobi/ILU 预条件对比 | 2000×2000 Laplacian CG+ILU ≤300 迭代达 1e-8 |
| [02](02_interp_quad/README.md) | 插值·积分·形函数 | Lagrange/Runge、Gauss 积分、等参映射 | 收敛阶断言 |

### 第二阶段：计算几何与 CAD（03-06）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [03](03_geom_algos/README.md) | 计算几何算法集 | 凸包/PIP/k-d 树 × 成熟库对照 | 5000/5000 最近邻一致 |
| [04](04_nurbs/README.md) | NURBS 曲线曲面 | Cox-de Boor + 有理化 vs scipy | NURBS 圆 2.2e-16 机器精度 |
| [05](05_trimesh_ops/README.md) | trimesh 实体操作 | 布尔/射线/SDF/最近点 | 布尔体积差 0.216% |
| [06](06_cadquery/README.md) | CadQuery 参数化建模 | 法兰盘 STEP/STL 双导出 | 三组参数体积 vs 解析 0.0000% |

### 第三阶段：网格生成（07-11）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [07](07_delaunay/README.md) | Delaunay 三角剖分 | 逐点插入算法 + 43 帧 GIF | 与 scipy 逐三角全等 |
| [08](08_structured_mesh/README.md) | 结构化网格 | TFI + NACA 翼型 + 距离场 | 雅可比全正 |
| [09](09_gmsh_flow/README.md) | gmsh 工作流 | 特征场网格加密 | 密度比 29.5× |
| [10](10_mesh_quality/README.md) | 网格质量优化 | 光顺+拓扑修复 | 最差角 19°→39.6° |
| [11](11_meshio_hub/README.md) | meshio 格式中枢 | msh→XDMF→VTU 转换枢纽 | 回环坐标 0 误差 |

### 第四阶段：有限元求解链（12-17）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [12](12_fem_1d/README.md) | 一维 FEM 手工实现 | 杆/梁刚度组装全流程 | 梁 PL³/3EI 误差 9.6e-14 |
| [13](13_poisson_skfem/README.md) | scikit-fem 泊松 | P1/P2 收敛 + gmsh 非结构 | P2 阶 3.15 |
| [14](14_elastic_beam/README.md) | 线弹性悬臂梁 | 平面应力弹性 + von Mises | 反力残差 0.000% |
| [15](15_modal/README.md) | 模态分析 | 广义特征值 + 振型 GIF | 前三阶频率误差 ≤2.6% |
| [16](16_transient_heat/README.md) | 瞬态热 | 显式/隐式/Crank-Nicolson 对比 | 隐式能量单调 |
| [17](17_dolfinx_parallel/README.md) | dolfinx 并行 FEM | MPI 域分解求解 | 并行/串行 L2 差 8.1e-10 |

### 第五阶段：CFD 入门（18-20）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [18](18_convection_cfl/README.md) | 对流方程与 CFL | 三格式 von Neumann + CFL 实测 | 中心差分 2.6e6× 发散对照 |
| [19](19_lbm_cylinder/README.md) | LBM 圆柱绕流 | D2Q9 涡街 + Strouhal 数 | 质量守恒 2.2e-16 |
| [20](20_cavity_flow/README.md) | 投影法方腔流 | MAC 交错网格 + Ghia 基准 | 散度 1e-13、Ghia 误差 2.6% |

### 第六阶段：验证与交付（21-24）

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [21](21_pyvista_workbench/README.md) | PyVista 后处理工作台 | 三源场数据五类渲染 | 三类 API 计数断言 |
| [22](22_mms_richardson/README.md) | MMS 收敛验证 | Richardson 外推 + GCI 报告 | 拟合斜率 1.996、外推误差 0.00006% |
| [23](23_newton_plasticity/README.md) | J2 塑性 Newton-Raphson | 一致切线 + 载荷-位移平台 | 塑性步残差比 1.2e-05 |
| [24](24_minicae/README.md) | 🏁 mini-CAE 端到端流水线 | YAML→几何→网格→求解→报告 | 0.9s 全程、vs P14 差 0.000% |

### 附：VTK 线（独立提纲 docs/vtk.md）

| # | 实验 | 一句话产出 |
|:--|:---|:---|
| [vtk04](vtk04_io_formats/README.md) | VTK io formats 矩阵 | 八种格式读写对照 |

## 🧭 学习路线

编号即顺序：数值地基（01-02）→ 计算几何与 CAD（03-06）→ 网格生成（07-11）→ FEM 求解链（12-17）→ CFD 入门（18-20）→ 验证与交付（21-24）。每阶段的验收口径与依赖关系见 [docs/cae.md](../docs/cae.md)。

## 🔧 环境要求

统一 cae conda 环境（Python 3.12，Apple Silicon）：numpy/scipy/matplotlib/pytest/gmsh/meshio/h5py/trimesh/cadquery/scikit-fem/pyvista/pyyaml（仓库根 requirements.txt 一键安装）；例外：P17 dolfinx 需独立 conda 环境（macOS 无 pip wheel）。
