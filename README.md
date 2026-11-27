# 🏭 hands-on-cae：CAE 技术栈动手实验仓

> 2 条实验线 39 个实验，全部本机真机跑通（macOS Apple Silicon）、零付费依赖。每实验统一三件套：主脚本生命周期（apply→observe→clean）+ 六段式 README + 架构图三件套。

## 🗺️ 实验线总表

| 实验线 | 入口 | 技术栈 | 内容 | 进度 |
|:---|:---|:---|:---|:---|
| 🐍 labs（Python CAE 算法线） | [labs/README.md](labs/README.md) | numpy/scipy/skfem/gmsh/pyvista | 数值地基→计算几何→网格→FEM/CFD→验证交付全链 | **24/24**（[清单](docs/cae.md)） |
| 📐 freecad（参数化建模线） | [freecad/README.md](freecad/README.md) | FreeCAD 1.1 + freecadcmd | 草图约束→零件成形→装配→工程图→流水线全链 | **15/15**（[清单](docs/freecad.md)） |

两条线互补：labs 线写**算法**（求解器/几何谓词，是 CAE 的地基），freecad 线练**软件**（参数化建模全链）。labs 产出的几何算法思想与 freecad 的建模实践在"可断言验收"上汇合——两边都把"做对了"变成可执行的断言。

## 🚀 快速开始

```bash
# freecad 线：任意实验一条命令跑全生命周期
./freecad/15_param_pipeline/pipeline.sh all      # 收口流水线（推荐先看）
./freecad/01_corner_bracket/corner_bracket.sh all # 从第一个零件开始

# labs 线
cd labs/03_geom_algos && ./geom_algos.sh all
```

生命周期语义：`apply` 造出实验对象 → `observe` 跑验收断言（全绿才算过）→ `clean` 清理生成物恢复原状。GUI 线成果（`*_gui.FCStd`）clean 不删。

## ⚠️ 预期失败诚实标注

- freecad 线实测的无头边界（Joint 仅 GUI 可建、无 PDF 导出 API、SubtractiveHelix 无效几何）在各实验 README 的坑清单与"预期预期"段有据可查；
- 断言挂了先查基准再查对象——多数假差来自比对基准写错（项目 14 实测 71% 假差的教训）。

## 🔧 环境要求

- **freecad 线**：FreeCAD 1.1（本机 `/Applications/FreeCAD.app`，命令行工具 `freecadcmd` 随包附带，无需安装）
- **labs 线**：Python ≥3.10 + numpy/scipy/matplotlib/pytest（本机 conda 环境 `cae`）
- macOS Apple Silicon；全部本地运行，零云依赖
