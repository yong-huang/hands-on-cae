# 📐 freecad：FreeCAD 参数化建模 15 实验（GUI+无头双线）

> 清单来源 [docs/freecad.md](../docs/freecad.md)：五阶段从草图约束走到参数化流水线。与 labs 线互补（那边写算法、这边练软件）；与 cae.md 的 CadQuery 线互补（同一几何内核的两种范式）。
> 双线机制：每实验 GUI 手建一遍（教学）+ freecadcmd 无头脚本复现（可断言）——同一几何、同一组验收数字。

进度：**15/15 (100%)** ███████████████

## 🚀 快速开始

前置：FreeCAD 1.1（`freecadcmd` 随包附带）。从仓库根执行：

```bash
./freecad/01_corner_bracket/corner_bracket.sh all   # apply → observe → clean
```

诚实预期：`observe` 的断言全绿才算过；GUI 线成果按各实验 README 手建后重跑 `all` 会多出 GUI 断言。新手第一个失败点通常是 `freecadcmd` 找不到——用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。

## 📚 实验总表

| # | 实验 | 一句话产出 | 验收亮点 |
|:--|:---|:---|:---|
| [01](01_corner_bracket/README.md) | L 角码 | 双线建模节奏 + 5 条断言 | 体积 32640 精确、参数联动 +3200 |
| [02](02_gasket_sketch/README.md) | 垫片轮廓 | 18 DoF 恰好配平的完全约束草图 | 三个命名尺寸 setDatum 驱动 |
| [03](03_flange_cover/README.md) | 六孔法兰盖 | 构造圆+弦长均布、嵌套轮廓一次 Pad | 19500π 误差 0.000 |
| [04](04_l_bracket/README.md) | L 安装支架 | 9 节点特征树（Pad/Pocket/Hole/Chamfer） | 双驱动穿树 +7200/−370.83 |
| [05](05_step_shaft/README.md) | 阶梯传动轴 | Revolution+Groove+键槽（积分解析） | 断链剧本：删特征重建 +2250π |
| [06](06_pipe_bend/README.md) | 90° 弯管 | 相切路径扫掠+放样+表达式绑定 | FlangeR=PipeR×1.5 跨草图联动 |
| [07](07_param_flange/README.md) | 参数化法兰盘 | Spreadsheet 参数中心+阵列+抽壳 | 改单元格 HoleN 6→8 孔数联动 |
| [08](08_hex_bolt/README.md) | M8 六角螺栓 | V 环槽螺纹段（无头近似方案） | Pappus 沟体积 4×10.08 互证圈数 |
| [09](09_soap_box/README.md) | 香皂盒外壳 | 截面放样+抽壳薄壳 | 面引用存活实测（对比 05 棱断链） |
| [10](10_caster_assembly/README.md) | 万向轮 | 装配配合断言（同轴/无干涉） | 两两 common 全零 |
| [11](11_hinge_motion/README.md) | 合页铰链 | 三状态运动学验证 | 266 mm² 特征值互证开合方向 |
| [12](12_shaft_drawing/README.md) | 阶梯轴工程图 | 三视图+剖视+尺寸，DXF 交付 | DXF 110 图元 ≥50 阈值 |
| [13](13_flange_drawing_set/README.md) | 法兰全套图纸 | 局部放大+气泡+公差+明细表两页 | 行数即零件数、两页 DXF |
| [14](14_export_print/README.md) | 把零件发出去 | STEP/STL 导出+回读比对 | STEP 0.0000%、STL 0.546% |
| [15](15_param_pipeline/README.md) | 🏁 参数化流水线 | params.json→三件重建→manifest→9 断言 | 一条命令出件出证 |

## 🧭 学习路线

编号即顺序，五阶段递进：**草图手**（01-03，DoF=0）→ **建模工**（04-09，特征树九般武艺）→ **装配师**（10-11，配合与运动）→ **制图员**（12-13，出图交付）→ **全流程工程师**（14-15，互操作与流水线）。GUI 手建与脚本复现并行，节奏见各实验 Quick Start。

## 🖼️ 架构图

每实验 `images/` 下三件套：`*.dataflow.json`（图源）+ `*.html`（交互版，本地打开）+ `*.svg`（README 内嵌双主题）。

## ⚠️ 预期失败诚实标注

无头模式边界实测（均有断言与坑文背书）：Assembly::Joint 仅 GUI 可建（10/11 脚本线用 Placement 摆位+几何断言）；TechDraw 无 PDF 导出 API（12/13 走 DXF）。

SubtractiveHelix/makePipeShell 无头产出无效几何（08 用 V 环槽近似）；Mesh 无 isClosed（14 用 isSolid+非流形口径）。

## 🔧 环境要求

FreeCAD 1.1（实测 1.1.4 Revision 20260928）；`freecadcmd` 无头入口随包附带；macOS Apple Silicon 本机全跑通，零额外安装。
