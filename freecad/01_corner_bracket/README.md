# 01 · L 角码：第一个参数化零件与双线建模节奏

> L 角码（两块板焊成 L 的支架件）是参数化建模的第一课。读完本篇你能：用 Part Design 的 Body→Sketch→Pad 手工建出它，用 freecadcmd 无头脚本（不开图形窗口、直接在命令行跑 Python 脚本）复现它，并理解"GUI 造型 + 脚本断言"的双线节奏——后面 14 个项目全部沿用这条节奏。

## Background

用传统二维 CAD（AutoCAD 一类画线条的软件）画零件图时，每条线都是手工对齐的。把安装孔从 4 个改成 6 个，三视图里每一处孔的投影都要逐条找出来改，漏一处就出废件。

线条图还有个更根本的问题：它没有体积。画出来的"零件"不能算重量、不能判断两块板是否干涉、也进不了后续的有限元网格（把零件切成大量小块做受力仿真的前置数据）——它只是"看起来像零件的线"。

参数化三维 CAD（FreeCAD、SolidWorks 一类）的解法是：把零件存成一串带尺寸的特征操作，而不是线条。孔是"在某个面上钻一个 Ø5 深 10 的特征"，总长是"底板特征的一个参数"——改参数，模型自动重算，三视图自动跟随。本实验就从这个模型的最小样本开始。

## What

FreeCAD 的 Part Design 工作台（一组按建模流程组织的工具面板）用三层结构表达零件：

| 层 | 对象 | 类比 | 本实验对应 |
|:---|:---|:---|:---|
| 容器 | Body（零件体） | 乐高底盘 | CornerBracket |
| 轮廓 | Sketch（草图） | 剪纸样稿 | 底板矩形 / 立板矩形 |
| 特征 | Pad（拉伸成型） | 把纸样压成橡皮泥 | 两次拉伸出两块板 |

可以把特征树想象成录像带：每步操作都被记录，改早一步的尺寸，后面所有步骤自动重放。但和录像带不同的是它能往回改——这正是"参数化"三个字的含义。

本实验走双线：**GUI 线**手工练特征树，**脚本线**用 Part API（FreeCAD 里与 Part Design 并列的 Part 模块的 Python 接口，提供 Box 这类现成基本体和布尔运算，适合脚本直接造几何）造同样的几何并用 5 条断言验收。两条线的对象映射见 How It Works。

![L 角码双线建模数据流](images/corner-bracket.svg)

> 🌐 **交互版**：本地打开 [`images/corner-bracket.html`](images/corner-bracket.html)。

图从左到右四站：尺寸常量区 → 双线建模 → 各自产物 → 验收。上行 GUI 线手建出 `corner_bracket_gui.FCStd`，靠人工核对；下行脚本线（绿色主路径）落盘 `corner_bracket.FCStd`，交给 verify.py 跑 5 条断言。

两条线吃同一份尺寸常量，这是几何能完全对上的原因。

## When to Use

**典型场景**：

- 尺寸还会变的系列件（本实验两条线各验证一次联动：脚本线验收自动把底板长度 60→70，GUI 线第九步把立板高度 42→30）
- 要进装配、出工程图、进 CAE（Computer-Aided Engineering，计算机辅助工程仿真，典型如有限元受力分析）网格、用于实际制造的零件
- 同一零件要反复导出 STEP/STL（两种通用 3D 模型交换格式：STEP 给其他 CAD 软件，STL 给 3D 打印）给下游

**何时不用**：一次性概念草图直接纸上画更快；纯 2D 激光切割件用 Draft 工作台（FreeCAD 的二维制图模块）画 DXF（二维图纸交换格式）更省事；有机曲面雕刻造型属于 Sculpt/Blender 领域，参数化 CAD 不是合适工具。

| 需求 | 方案 | 差异 |
|:---|:---|:---|
| 交互建模教学 | Part Design 工作台 | 特征树可视化，改动即时可见 |
| 无头批量/断言 | Part API + freecadcmd | 无界面运行，几何可程序化验证 |
| 纯代码建模 | cadquery（用纯 Python 代码建 CAD 模型的开源库，属清单 cae.md 线） | 与 FreeCAD 同用 OpenCASCADE 几何引擎（见 How It Works），无 GUI 依赖 |

## Quick Start

前置：FreeCAD 1.1（本机在 `/Applications/FreeCAD.app`，命令行工具 `freecadcmd` 已随包附带）。以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认当前目录能看到 `freecad/`：

```bash
cd freecad/01_corner_bracket
./corner_bracket.sh all      # apply（建模）→ observe（验收）→ clean（清理）
```

`apply` 输出（freecadcmd 启动横幅与进度条已省略）：

```
saved: .../freecad/01_corner_bracket/corner_bracket.FCStd
volume=32640.00 mm^3  bbox=(60 x 40 x 50)  valid=True  faces=8
```

`observe` 输出（5 条断言全绿才算过；freecadcmd 横幅与进度条已省略）：

```
[PASS] A3 几何有效 — isValid=True solids=1
[PASS] A1 解析体积 — 32640.000 mm³（解析 32640，误差 0.000）
[PASS] A2 包围盒 — 60 × 40 × 50 mm
[PASS] A4a 参数联动增长 — Length 60→70 后 +3200.000 mm³（期望 +3200）
[PASS] A4b 参数恢复 — Length 恢复 60 后体积复原

5/5 PASS
```

诚实预期：体积与包围盒是确定性数字，逐次运行一致；`faces=8` 来自 L 形棱柱的 6 个侧面加前后端面。GUI 线没有自动断言，验收标准是：按下面十步建完，改 Pad 高度模型即时变化，保存的 FCStd 重新打开无修复警告。

**GUI 线十步**（对应脚本线的每个对象）：

1. 打开 FreeCAD，`Ctrl+N` 新建文档；顶部工作台下拉框切到 **Part Design**
2. 点工具栏 **Create Body**——Body 是特征树的根容器
3. 选中 Body，点 **Create Sketch**，默认挂在 XY 平面
4. 画矩形（快捷键 `R` 两次单击对角），加约束：按住 Ctrl 依次点选矩形左下角与原点，点约束工具栏的 **重合** 按钮；再分别选中底边与左边，点 DistanceX/DistanceY 按钮，双击数值改成 60 与 40
5. 左下角状态栏显示 *Fully Constrained*（自由度 DoF=0，即没有尺寸悬空的点）后关闭草图；若迟迟不显示，多半是漏了与原点的重合约束
6. 点 **Pad**，Length=`8` → 底板成形
7. 点选底板顶面，再 **Create Sketch**，画 `8×40` 矩形贴齐一边，同样完全约束
8. **Pad**，Length=`42`，方向沿 +Z → 立板成形
9. 特征树改 Pad 第二个的 Length 42→30：立板即时变矮——这就是"录像带回放"
10. 另存为 `corner_bracket_gui.FCStd`，重新打开核对无修复警告

## How It Works

脚本线三段结构：常量区（尺寸唯一来源）→ 对象区（造两个 Box）→ 引用区（fuse 焊接）。

```python
base = doc.addObject("Part::Box", "BasePlate")     # 尺寸是文档属性，不是写死的数
base.Length, base.Width, base.Height = 60.0, 40.0, 8.0
up = doc.addObject("Part::Box", "Upright")         # 第二个 Box，用 Placement 抬到底板上沿
up.Placement.Base = App.Vector(0, 0, 8.0)
fuse = doc.addObject("Part::MultiFuse", "CornerBracket")
fuse.Shapes = [base, up]                           # 存引用不存拷贝：改 Box 参数会传播到零件
```

用文档对象而非裸 `Part.makeBox().fuse()` 是脚本线的关键选择：裸 Shape 的尺寸烧死在几何里，文档对象的尺寸留在属性里。

verify.py 的 A4 断言（改 `BasePlate.Length=70` 后重算体积 +3200）依赖的正是这一点。

你在输出里看到的 `32640.00` 来自两段解析体积之和：底板 60×40×8=19200，立板 8×40×42=13440。断言容差 0.5 mm³ 而不是 0，是给 OCC 内核（OpenCASCADE，FreeCAD 的几何引擎）的浮点重算留余量。

GUI 线与脚本线对象映射：`Pad`↔`Part::Box`（都是"轮廓沿法线拉伸"）、特征树 fuse↔`Part::MultiFuse`、草图尺寸约束↔常量区数字。两条线产物不同（PartDesign 特征树 vs Part 基元，即无特征树的现成基本体拼装），但几何与验收数字完全一致——这就是双线互证。

## Pitfalls & Q&A

**坑 1：草图没做完全约束就 Pad。** 现象：改尺寸时矩形整体漂移或翻转。原因：欠约束的草图有悬空自由度（DoF>0），重算时解算器就近猜测。解法：每条边先定几何约束（水平/垂直/重合），再定尺寸约束，状态栏出现 *Fully Constrained* 才关闭草图。

**坑 2：Pad 报 "Profile 无效"。** 现象：点 Pad 没有反应或报错。原因：草图没建在 Body 里（挂在文档根上），Part Design 的特征只能消费 Body 内的草图。解法：先双击进入 Body 再建草图，或把草图拖进 Body。

**坑 3：在 freecadcmd 脚本里 `import FreeCADGui`。** 现象：无头模式直接崩或报模块缺失。原因：`freecadcmd` 是无 GUI 的精简入口，图形界面模块不存在。

解法：脚本只用 `FreeCAD`/`Part` 等无头可用的模块；要看界面用 `freecad`（GUI 入口）打开同一份 FCStd。

**Q1：脚本线为什么不用 PartDesign API 造 Pad？** 可以（`body.newObject("PartDesign::Pad", ...)`），但编程建草图约束是项目 2 的主题；本篇先用 Part 基元把"参数留档 + 几何断言"的节奏立起来，两线差异保持最小。

**Q2：改了参数模型树出现小对勾/报 touched 怎么办？** touched 是"该对象待重算"的标记，Ctrl+R（或脚本里 `doc.recompute()`）即消；若出现红色报错才是真问题，多半是坑 1/坑 2 的欠约束或断链。

**Q3：体积断言为什么用 mm³ 绝对容差？** FreeCAD 内部统一毫米。零件小时（32640 mm³）绝对容差 0.5 约等于百万分之十五，比相对容差更直观；零件大三个量级时改用相对容差（清单项目 14 的 1% 即相对口径）。
