# 08 · M8 六角螺栓：螺纹段建模与无头模式的边界

> 螺栓是"六角头 + 杆 + 螺纹"三件套。读完本篇你能：用构造圆加等边约束画出 DoF=0 的正六边形、用 Groove 加 LinearPattern 做出 4 圈 V 牙螺纹段、用 Pappus 定理解析沟体积，并知道无头模式下哪些螺纹做法行不通（本项目逐一实测过）。

## Background

螺纹是紧固件的灵魂，也是 CAD 建模里出了名的"几何泥潭"：真螺纹是一条三角截面沿螺旋线扫出的螺旋体，截面小、圈数多、布尔面片数量爆炸。

脚本建模螺纹的正规工具是 SubtractiveHelix（沿螺旋线切除的特征）。本篇开工探活时它确实能算出螺纹——但产出的实体无效（isValid=False，布尔在螺旋起点/终点接缝处碎裂）。

换 Part 级的螺旋线扫掠（makePipeShell），扫出来的壳连实体都合不上。这些实测结论写在坑 1，GUI 里这两条路都可用，无头模式是边界。

教学级的替代方案：把"螺旋沟"近似成"一圈圈独立的 V 形环槽"——牙型参数（60° V、螺距 1.25、外 Ø8/小径 Ø6.64）全部真实，只是周向从螺旋变环形。这是螺纹量规的检查思路，断言可解析、几何必有保证。

## What

| 机制 | 作用 | 本例对应 |
|:---|:---|:---|
| 构造圆+等边约束 | 六边形的参数化画法 | 对边距 13 的六角头 |
| Groove（旋转切除） | 截面绕轴转出环形沟 | 1 个 V 牙槽（60° V、P1.25） |
| LinearPattern（线性阵列） | 一个特征沿轴复制 N 个 | 牙槽 ×4 圈（间距=螺距） |

可以把"环槽近似"想成用叠圈弹簧代替整根螺旋：每一圈形状正确，只是圈与圈之间少了螺旋的斜升。但和真螺纹不同的是，它没有导程角——拧不进真实螺母，只用于建模教学与图纸表达。

![螺栓建模数据流](images/hex-bolt.svg)

> 🌐 **交互版**：本地打开 [`images/hex-bolt.html`](images/hex-bolt.html)。

图从左到右四站（节点分上下两行）：光杆 → 六角头（等边草图）→ 单个 V 牙槽 Groove → LinearPattern 阵列 4 圈加倒角收尾；底部两张卡片是"解析账本"和"无头边界实测"。圈数一致由体积互证。

## When to Use

**典型场景**：紧固件类教学建模（本篇）；杆-头结构的任何回转+棱柱组合件；需要"一个特征复制 N 份"的等距结构（LinearPattern 本篇首次登场）。

**何时不用**：要真实装配的真螺纹件——直接用 Fasteners 工作台（FreeCAD 内置标准件库）生成，不手画；细牙/管螺纹等非标参数超出本篇近似范围。

| 方案 | 真实螺旋 | 可靠性（无头实测） |
|:---|:---|:---|
| SubtractiveHelix | ✓ | ✗ 无效几何（坑 1） |
| Part 螺旋扫掠 | ✓ | ✗ shell 合不上实体 |
| V 环槽+线性阵列（本篇） | ✗ 环形近似 | ✓ 可解析可断言 |
| Fasteners 工作台 | ✓ | ✓（本项目未用，见 Q3） |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/08_hex_bolt/hex_bolt.sh all      # apply → observe → clean
```

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
saved: .../freecad/08_hex_bolt/hex_bolt.FCStd
hex Full=True solve=0 | vol=2627.01 bbox=(15.01, 13.00, 38.0) valid=True
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 特征树(脚本线) — ShankSketch > Pad > HexSketch > PadHex > GrooveSketch > Groove > LinearPattern > Chamfer
[PASS] A2 解析体积(脚本线) — 2627.01 mm³（解析 2627.01，误差 0.000）
[PASS] A3 对边距(脚本线) — bbox=(15.01, 13.00, 38.0)——Y 向对边距 13
[PASS] A4 螺纹移除(脚本线) — 移除 51.82 mm³（1.93% > 0.5%）
[PASS] A5 圈数一致(脚本线) — Occurrences=4、沟体积 40.32 == 4×单圈 Pappus 10.08（互证圈数）
[PASS] A6 头高驱动(脚本线) — 头高 8→10 后 ΔV=292.72（期望 A_hex×2=292.72）
[SKIP] GUI 线 — 未找到 hex_bolt_gui.FCStd，按 README 步骤画完后重跑 all（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）

6/6 PASS
```

诚实预期：脚本线 6 条断言逐次运行一致；A4 的 1.93% 来自"V 环槽近似"——真实螺旋螺纹的移除量与它同量级但不相等（导程角差）。

GUI 线按八步画出 `hex_bolt_gui.FCStd` 后重跑 `all`，会多出 4 条 GUI 断言（A1-A4 同口径）。

重跑必须用 `all`：clean 会删脚本线文件。

**GUI 线八步**（对应脚本线的八节点树）：

1. 打开 FreeCAD，新建文档，工作台切到 Part Design，Create Body；杆草图 Ø8 完全约束，**Pad** 30
2. 头草图挂杆顶（z=30）：先点约束工具栏 **构造模式** 画 Ø15.01 辅助圆（外接圆，M8 对边距 13 → 外接圆 13/√3×2）
3. 切回普通模式画六边形：六个顶点都在构造圆上（每条边终点用 **点在线上** 挂圆）+ 首尾相接；对其中 **5 条边** 标 **距离** 约束 = 7.506（等边——第 6 条被其余约束自动确定）；构造圆直径改名 HexE、首顶点钉 X 轴
4. 状态栏 Fully Constrained 后 **Pad** 8 出六角头
5. 螺纹槽草图挂 XZ 平面（过轴线的半剖面）：三角形 (4, 2)→(3.32, 2.625)→(4, 3.25)，标 ThreadZ0=2、Pitch=1.25、MajorR=4、MinorR=3.32
6. **Groove** 绕草图竖直轴 360°——切出一圈 V 环槽
7. **LinearPattern**：方向选 Z 轴，Originals 选 Groove，间距 3.75、数量 4——四圈牙槽；**Chamfer** 选杆底棱 1×45° 收尾；八个节点 Label 改为 `ShankSketch/Pad/HexSketch/PadHex/GrooveSketch/Groove/LinearPattern/Chamfer`
8. 另存为 `hex_bolt_gui.FCStd`，重跑 `all` 让 GUI 断言变绿

## How It Works

等边六边形的约束账本：6 条边 24 个自由度 + 构造圆 3 个 = 27；六条链式重合 12、顶点挂圆 6、圆心定心 2、圆径 1、5 条等边 5、首顶点钉 X 轴 1——8 条几何关系共 27 个约束量恰好吃光。比"每条边都标角度"省 5 条约束，这就是构造圆方案的账本优势。

V 沟体积的解析是 Pappus 定理（回转体体积 = 截面积 × 截面形心走过的周长）：单圈沟 = 0.5×1.25×0.68 × 2π×3.773 = 10.08，4 圈 40.32。A5 的互证正是用它：总移除扣掉倒角后必须精确等于单圈×圈数——参数圈数与几何圈数不一致时这个等式立刻破。

A6 的驱动演示 TopoNaming 全链：改 PadHex.Length，其后 Groove（引用 XZ 基准面，不受影响）、LinearPattern、Chamfer（引用 LinearPattern.Shape 的杆底棱，位置不变）全部安全通过，ΔV 精确等于六边形面积×2——头高驱动的"安全路径"演示。

## Pitfalls & Q&A

**坑 1：无头模式的螺纹两条路都是死路。** 现象：SubtractiveHelix 切出螺纹但 `isValid=False`；Part 级 `makePipeShell` 只产出开放壳（solids=0）。

原因：螺旋布尔在起终点接缝处的拓扑碎片化，无头 recompute 不做修复。解法：无头用本篇的 V 环槽近似（可断言）；GUI 里 SubtractiveHelix 可用（自带收尾处理），要真螺纹在 GUI 画。

**坑 2：倒角选到沟起点的棱。** 现象：Chamfer 状态 Invalid。原因：螺纹段起点（z=2）处的杆面棱与牙型相交，倒角会切穿第一圈牙。解法：倒角只选杆底（z=0）的棱——build.py 的棱筛选注释里有标记。

**坑 3：六边形 wire 直接 extrude 得负体积。** 现象：Part 级建模时六棱柱体积 −780，fuse 报 Null shape。

原因：makePolygon 顶点序（逆时针）与 extrude 的壳法向不一致。解法：先 `Part.Face(wire)` 再 extrude——面填充会修正法向（本项目实测）。

**Q1：V 环槽的牙型是真 M8 参数吗？** 牙型角 60°、螺距 1.25、大径 Ø8、小径 Ø6.64 都是真实 M8 粗牙值；差别只在周向——真螺纹沿螺旋线、本篇是独立环槽。用于教学和图纸表达足够，拧不进真实螺母。

**Q2：为什么用体积互证圈数而不是数面？** 相邻 V 沟在谷点相接，OCC 可能合并共享锥面（本项目实测 4 圈只数出 5 个锥面）——面计数不可靠；体积是标量，Pappus 精确可算，误差容差 0.5 下圈数错一圈立刻破等式。

**Q3：真要拿去装配怎么办？** 用 Fasteners 工作台（FreeCAD 内置标准件库，GUI 菜单可直接放置 ISO 4014 螺栓）——它的螺纹是预生成的精模型；本篇教的是"螺纹几何从哪来"，不是"自己造标准件"。
