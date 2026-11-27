# 24 · 🏁 mini-CAE 端到端流水线：从 YAML 到报告

> 配置驱动的一键流水线：`python -m minicae run demo.yml` 把参数化几何→STEP→gmsh 网格→scikit-fem 弹性求解→pyvista 后处理→Markdown 报告串成 0.9 秒，端部挠度与 P14 独立链路相对差 0.000%。
> 读完本篇你能：用一条 CLI 把前 23 个项目的积木拼成完整 CAE 交付物、设计跨链路的挠度对照口径、并绕开 STEP 导入与本构闭包的三个暗坑。

## Background

前面 23 个项目各自验证了一块积木：参数化 CAD（P6）、网格（P9/P11）、弹性求解（P14）、后处理（P21）、验证方法学（P22）。CAE 工程的最后一课是把积木拼成**流水线**：一条命令读入配置，自动走完"几何→网格→求解→后处理→报告"，产物逐项可查、结果与独立链路交叉对照。

拼装的质量标准不是"能跑"，而是三条工程约束：**配置驱动**（换算例只改 YAML，流水线代码零改动）、**产物清单断言**（STEP/msh/vtu/PNG/report 逐项存在且非空）、**交叉验证**（挠度与 P14 独立链路对 <1%——验证的是装配链路本身，不是物理）。

## What

这个装置是一条四段流水线：demo.yml 声明几何/网格/材料/载荷参数 → cadquery 参数化出 STEP → gmsh(OCC) 导入 STEP、对底面布三角并写 msh → scikit-fem P2 平面应力解悬臂梁、von Mises 投影 → pyvista 位移云纹 PNG + Markdown 报告 → pytest 逐项验收。

可以把流水线想象成一条罐装线：YAML 是订单，四个工位依次开罐（几何）、灌装（网格+求解）、贴标（后处理）、质检（验收），每个工位有计时器和合格章。P24 的价值不在新算法，而在接口——每个工位的输入输出尺寸对齐，前面的积木才能无缝插拔。

![mini-CAE 端到端流水线](images/minicae.svg)

> 🌐 **交互版**：本地打开 [`images/minicae.html`](images/minicae.html)。

| 校验 | 方法 | 实测结果 |
|:---|:---|:---|
| 一键时限 | 子进程实测 `python -m minicae run demo.yml` | 0.9s（阈值 <60s） |
| 挠度交叉对照 | 流水线 vs P14 独立链路 | 4.02405 vs 4.02404，相对差 0.000% |
| EB 解析对照 | PL³/(3EI) | 4.00000（流水线偏差 0.60%） |
| 产物清单 | STEP/msh/vtu/PNG/report 逐项 | 全部存在且 ≥10KB（PNG） |
| 阶段计时 | geometry/meshing/solving/postprocess | 0.01 / 0.15 / 0.22 / 0.57s |

## When to Use

**典型场景**：参数研究/批量算例（改 YAML 重跑，产物自动归档）；教学与评审交付（一条命令复现全部图表）；自研求解器的回归验收（产物断言清单即 CI 用例）。

**何时不用**：交互式试算（改参看效应，直接开 Notebook 更快）；超大规模算例（30 秒级的演示流水线没有断点续算与并行）；生产 CAE 管理（需要数据库与 Web 界面，那是 SimScale/Spels 的事）。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 一键算例 | minicae（本实验） | 300 行内、全栈可见 |
| 批量参数扫描 | 循环调 minicae | 本实验天然支持 |
| 企业级流程 | 商用 CAE 平台 | 版本/权限/协作 |

## Quick Start

前置：Python ≥3.10，`pip install cadquery gmsh scikit-fem pyvista numpy scipy pyyaml matplotlib pytest meshio h5py`（本仓库统一用 cae conda 环境：`conda activate cae` 后执行；P13 侧的 meshio/h5py 为 gmsh→skfem 链路所需）。以下命令从仓库根目录执行：

```bash
cd labs/24_minicae
python -m minicae run demo.yml      # 一键流水线（<60s，实测 0.9s）
./minicae.sh verify                 # pytest 验收断言
```

`run` 步骤输出（节选；固定参数确定性演化，同一环境逐字一致）：

```
流水线 cantilever_demo：dofs=26882 tris=6536 全程=0.9s
阶段计时: {'geometry': 0.0, 'meshing': 0.15, 'solving': 0.22, 'postprocess': 0.54}
端部挠度: FEM=4.02405 P14=4.02404 EB=4.00000 相对差=0.000%
  ✓ plate.step
  ✓ plate.msh
  ✓ plate.vtu
  ✓ plate_post.png
  ✓ report.md
验收通过：产物齐全、挠度对照 <1%、全程 <60s
```

`verify` 步骤跑四条验收断言（CLI 时限 / 产物清单 / 挠度对照 / 报告内容），全绿才算通过：

```
test_minicae.py::test_pipeline_cli_under_60s PASSED                      [ 25%]
test_minicae.py::test_artifacts_exist PASSED                             [ 50%]
test_minicae.py::test_tip_vs_p14_within_1pct PASSED                      [ 75%]
test_minicae.py::test_report_contains_checklist PASSED                   [100%]
============================== 4 passed in 3.40s ===============================
```

诚实预期：网格阶段 gmsh 会对 STEP 实体的全部 6 个面布节点（7285 个），但底面三角只引用其中 4201 个——流水线做了裁剪重编号，msh 文件里仍是全量节点；挠度对照的"0.000%"依赖两套链路用同一参数（E=1000, ν=0, P=1, L=10, H=1），改 demo.yml 任一参数时 P14 侧不会跟着变，对照差会立刻放大——那是配置漂移，不是流水线错了。

## How It Works

数据流分四步（对应上图泳道）：参数化几何 → 网格与求解 → 后处理与报告 → 一键验收。

网格阶段从 STEP 走完整 CAD 链路：gmsh(OCC) 导入 STEP、按包围盒找到 z=0 底面、布三角、写 msh，再把三角引用的节点裁剪重编号后喂给 skfem：

```python
faces = gmsh.model.getEntities(2)
target = next(t for _, t in faces
              if abs(bbox[2]) < 1e-6 and abs(bbox[5]) < 1e-6)   # z=0 底面
gmsh.model.mesh.generate(2)
tris = node_tag → 连续索引重映射                # STEP 其它面的节点剔除
```

求解阶段与 P14 同一弱形式与口径（平面应力弹性阵、左端固支、右缘 −P/H 剪切、右缘 uy 自由度均值取挠度），挠度对照因此测的是"装配链路"而非物理：两条链路独立网格化（gmsh 随机 vs 张量网格），结果一致即装配无误。

```python
A = asm(stiff, basis); b = asm(tip_load, fb)          # P14 同式
uh = solve(*condense(A, b, D=basis.get_dofs(facets=left)))
w_tip = mean(uh[iy][right])                           # 与 P14 同口径探针
```

验收层的产物断言清单即 CI 用例：每件产物查存在性与最小字节数，挠度对照查相对差，CLI 时限查墙钟——`verify(result)` 返回失败清单，空即通过。

## Pitfalls & Q&A

**坑 1：本构映射闭包漏乘弹性阵。** 现象：端部挠度恰为正确值的 1000 倍（=E），产物齐全但对照断言失败。

坑 1（续）：原因：应力张量闭包只把应变重排了形状、从未乘 D——刚度阵变成"应变双线性式"（等效 E=1）。解法：用弹性段做锚点 f_int = K_el·u 一测便知；本构闭包必须显式使用传入的 D。

**坑 2：gmsh 对 STEP 全体面布节点。** 现象：底面只有 4201 个顶点，mesh.p 却有 7285 个，位移数组形状不匹配。

坑 2（续）：原因：gmsh.generate(2) 对实体的 6 个面都布了点，底面三角只引用其中一部分。解法：按三角引用裁剪节点并重编号；msh 保留全量（CAD 侧交付物）。

**坑 3：目标面找错。** 现象：拿到侧面/顶面网格。原因：只按"z 最小"判断不够稳。解法：包围盒上下界都≈0 才算 z=0 底面（本例 z∈[0,0.1] 的侧面被排除）。

**Q1：为什么挠度对照选 P14 而不是解析解？** EB 解析解只验证物理正确性（本实验偏差 0.60%，来自剪切变形）；P14 独立链路对照验证的是**装配链路**——两条链路独立网格化（gmsh 随机三角 vs 张量网格），挠度一致即整条流水线（几何→网格→组装→求解）无误。两者互补，缺一不可。

**Q2：0.9 秒里最慢的是哪段？** 后处理（0.57s，pyvista 离屏渲染）与求解（0.22s，26882 dofs）。若加密网格，求解按 O(N^{1.5}) 增长成为瓶颈——流水线的阶段计时表就是为此准备的性能诊断入口。

**Q3：为什么用 YAML 而不是 Python 配置？** YAML 保证"配置与代码分离"的纪律：参数研究时只 diff YAML；Python 配置容易把逻辑混进参数。代价是需要 pyyaml 依赖与默认值合并逻辑（config.py 里逐节浅合并，几十行）。
