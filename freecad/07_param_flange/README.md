# 07 · 参数化散热法兰盘：Spreadsheet 参数中心

> 散热法兰盘（带一圈螺栓孔的薄壳盘）是把"参数化"三个字做满的零件。读完本篇你能：用 Spreadsheet 建参数中心、把草图约束和特征参数全部绑定到别名、用 PolarPattern 阵列孔位、用 Thickness 抽出薄壳，并让"改一个单元格"驱动整个模型。

## Background

前六篇的零件，尺寸散落在各处约束（草图里锁定几何位置与尺寸的规则）和特征参数里：孔径在孔草图、厚度在 Pad（Pad=拉伸特征，把草图截面沿法向长成实体）、分布圆在孔位。改规格要逐处找——孔数从 6 改 8，得找到阵列参数；外径从 100 改 110，得找到草图直径。零件越复杂，"找一个参数"的成本越高。

表格时代的老办法是把尺寸写在图纸角落的参数表里，人工对照逐处改图——参数表只是记录，没有驱动能力。Spreadsheet 工作台把这张表搬进模型并接上表达式引擎：单元格起别名（alias），任何约束都能写公式引用它。参数从此有了唯一的家，改一处，全模型重算。

本篇把七个参数（外径/内径/厚度/壁厚/孔径/分布圆/孔数）全部收进一张表，验收标准就是清单原文的联动断言：改孔数 6→8，模型自动多出两个孔。

## What

| 机制 | 作用 | 本例对应 |
|:---|:---|:---|
| Spreadsheet 别名 | 命名单元格供引用 | Params.OuterD=100 等七项 |
| 表达式绑定 | 约束/属性写成公式 | OuterDia = Params.OuterD |
| PolarPattern（极轴阵列） | 一个孔绕轴复制 N 个 | Occurrences = Params.HoleN |
| Thickness（抽壳） | 实体挖成定壁厚薄壳 | 顶面开口、壁 3 |

可以把参数中心想成乐高图纸上的零件清单：每种积木用多少块写在清单上，搭错了对清单改一处就行。但和纸清单不同的是，这里的"清单"直接指挥模型——单元格是变量，表达式是赋值语句。

抽壳的几何语义值得单独一句：开口朝上的抽壳不是"整体缩一层"，而是从开口面向材料内偏移出空腔——腔的范围是 (R−t)..(r+t) 半径、(h−t) 深度。本例 Ø100×Ø40×10 的盘抽壁 3，腔是 Ø94..Ø46、深 7。

![参数化法兰数据流](images/param-flange.svg)

> 🌐 **交互版**：本地打开 [`images/param-flange.html`](images/param-flange.html)。

图从左到右四站：参数中心 → 表达式分发给草图与特征 → 抽壳与阵列成形 → 联动验证。

底部两张卡片，左「解析账本」（抽壳腔公式、内孔衬、ΔV=−471.24），右「顺序纪律」（抽壳先于阵列、无头设 Tip、Pocket 要反转）；第 4 站的"三路驱动断言"节点对应三条实测。"所有尺寸绑别名"是本篇的主线。

## When to Use

**典型场景**：规格会变的系列件（本篇验收就是改孔数/孔径/外径三个规格）；需要给别人改参数的自助模型（对方只动表格，不碰草图）。

**何时不用**：一次性零件，直接标尺寸更快；参数间毫无关联的散件，建表反而是负担；外观雕刻件无参数可言。

| 方案 | 改规格时 | 适用 |
|:---|:---|:---|
| 逐处改约束（项目 3 的做法：不用表格，每个孔位按弦长公式在草图里算死坐标） | 找 N 处 | 固定规格 |
| 表达式绑定 Sketch 内部 | 改 1-2 处 | 单零件少参数 |
| Spreadsheet 参数中心（本篇） | 改 1 个单元格 | 多参数联动 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/07_param_flange/param_flange.sh all      # apply → observe → clean
```

下文"脚本线"指 build.py 生成的 `param_flange.FCStd` 及其断言，"GUI 线"指按本节八步手画的 `param_flange_gui.FCStd` 及其断言，verify.py 对两个文件跑同一套检查。

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
saved: .../freecad/07_param_flange/param_flange.FCStd
vol=27614.60 valid=True tip=PolarPattern
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1a 参数中心(脚本线) — 别名 OuterD, BoreD, Thick, ShellT, HoleD, PcdD, HoleN
[PASS] A1b 特征树(脚本线) — BaseSketch > Pad > Thickness > HoleSketch > Pocket > PolarPattern
[PASS] A2 解析体积(脚本线) — 27614.60 mm³（解析 8790π=27614.60，误差 0.000）
[PASS] A3 表达式绑定(脚本线) — OuterDia=100.0 mm BoreDia=40.0 mm（由 Params 驱动）
[PASS] A4 孔数驱动(脚本线) — HoleN 6→8：r5 圆柱面=8、ΔV=-471.24（期望 -471.24，体积下降）
[PASS] A4b 恢复(脚本线) — 恢复 HoleN=6：r5=6、体积复原
[PASS] A5a 孔径驱动(脚本线) — HoleD 10→12 后 ΔV=-622.04（期望 -622.04）
[PASS] A5b 外径驱动(脚本线) — OuterD 100→110：bbox=110、ΔV=5607.74（期望 5607.74）
[SKIP] GUI 线 — 未找到 param_flange_gui.FCStd，按 README 步骤画完后重跑 all（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）

8/8 PASS
```

诚实预期：脚本线 8 条断言逐次运行一致；A4/A5 驱动 Spreadsheet 单元格后恢复原值，FCStd 保持 build 原状。

GUI 线按八步画出 `param_flange_gui.FCStd` 后重跑 `all`，会多出 4 条 GUI 断言（A1a/A1b/A2/A3，与脚本线同口径），总计 12/12 PASS。重跑必须用 `all`：clean 会删脚本线文件。

输出块里的 r5 圆柱面=半径 5mm 的孔壁面；bbox=包围盒（模型外接长方体边长）。

**GUI 线八步**（对应脚本线的六节点树）：

1. 打开 FreeCAD，新建文档；工作台切到 **Spreadsheet**，新建表，A1..B7 填七个参数名与值，逐个选中 B 列数值格后在属性面板设别名（OuterD/BoreD/Thick/ShellT/HoleD/PcdD/HoleN）
2. 切 Part Design，Create Body，环草图 Ø100/Ø40 完全约束；选中直径约束值，在表达式栏输入 `Params.OuterD` 与 `Params.BoreD`
3. **Pad** 10，Length 表达式栏填 `Params.Thick`
4. **Thickness**：选顶面大平面为开口面，Value 表达式填 `Params.ShellT`——盘变浅盆
5. 孔草图挂底面（z=0），画 Ø10 圆于 x=35，直径约束的表达式填 `Params.HoleD`（若加的是半径约束则填 `Params.HoleD / 2`），位置约束的表达式填 `Params.PcdD / 2`；**Pocket** 类型"穿透全部"并勾选 **反转方向**（材料在草图上方）
6. **PolarPattern**：轴线选 Z 轴，Originals 选刚做的 Pocket，Occurrences 表达式填 `Params.HoleN`
7. 体积核对 8790π=27614.60；七个对象的 Label 改为 `Params/BaseSketch/Pad/Thickness/HoleSketch/Pocket/PolarPattern`（第一个是参数表，后六个与脚本线六节点树同名同序）
8. 另存为 `param_flange_gui.FCStd`，重跑 `all`；把 B7 改 8 体验孔数联动（A4 剧本），改回 6。注意：别在 B7=8 的状态下保存文件，否则下次 verify 的 A2 体积断言会按 6 孔期望值报失败；改回 6 后保存或直接关闭不保存均可

## How It Works

表达式绑定的一行式：`sk.setExpression("Constraints.OuterDia", "Params.OuterD")`。左边是被绑定的属性路径，右边是引用别名的公式——绑定后该约束不再接受直接赋值，值永远等于公式算出的结果。

A3 断言查的正是这个：datum（约束当前的尺寸读数，即 getDatum 的返回值）与别名值一致。

极轴阵列的消费方式：`pp.Originals = [poc]` 声明"复制谁"，`pp.Axis` 指旋转轴（Body 的 Z 轴），`pp.Occurrences` 是份数——本例绑到 `Params.HoleN`。

A4 的实测是本篇的题眼：单元格 6→8，recompute 一次，圆柱面统计从 6 变 8、体积精确降 471.24——这就是"清单指挥模型"的完整链路。

抽壳体积的解析（本篇最易错的一笔）：开口=顶环面时，腔从开口向内偏 t——半径方向内外各让出 t（腔从 r+t 到 R−t），深度方向留底 t（腔深 h−t）。所以：

V = π(R²−r²)h − π((R−t)²−(r+t)²)(h−t) − N·π(D/2)²·t

其中 R=外半径 50、r=内孔半径 20、h=总厚 10、t=壁厚 3、D=孔径 10、N=孔数 6（即 Ø100×Ø40×10、壁 3、6×Ø10 孔）。

代值 8790π = 27614.60，与实测逐位吻合。常见的错误解析是把内孔也想成"扩大 t"（算成 7500π，差 1290π）——内孔面偏移出的是衬（r20..23 仍是材料），孔本身不扩大。

## Pitfalls & Q&A

**坑 1：无头模式（即 freecadcmd 这种不开图形界面的运行方式）Tip 不前进。** Tip 是 Body 的特征树末端指针，Body 的形状就是 Tip 指向特征的结果。现象：`newObject(PolarPattern)` 后体积不变、body.Tip 仍指向 Pocket。

原因：脚本创建 Transformed 特征（PolarPattern 这类"复制已有特征"的变换类特征）时 Tip 不自动设置（GUI 会自动）。解法：显式 `body.Tip = pp` 后再 recompute——build.py 里有注释标记。

**坑 2：Pocket 切进空气。** 现象：孔草图挂在底面（z=0）后 Pocket 体积纹丝不动。原因：Pocket 默认沿草图法向负方向切除，材料在 +Z。解法：`poc.Reversed = True`（GUI 里勾"反转方向"）。

**坑 3：抽壳放在阵列之后。** 现象：改 HoleN 后 Thickness 报断链（面引用失效）。原因：阵列重建会改变后续特征引用的面编号。解法：抽壳放在阵列**之前**——本篇树序 Thickness→Pocket→PolarPattern 让改孔数不摇抽壳的引用。

**Q1：绑定表达式后还能 setDatum 吗？** 不能——值已被公式接管，setDatum 会报错或被忽略。要改值就改公式源头（Spreadsheet 单元格）或用 setExpression 换公式。这是"参数中心"模式的纪律：所有改动走表格。

**Q2：PolarPattern 和项目 3 的弦长方案怎么选？** 弦长方案（项目 3 的做法：孔数固定时按"相邻孔直线距离=弦长"公式在草图里直接算出各孔坐标）在孔数固定且少（≤8）时直观；孔数会变时阵列+参数是唯一正解——本篇 A4 改一个单元格就完成项目 3 里要逐孔重算坐标的事。

**Q3：抽壳壁厚能不能大于底部特征尺寸？** 不能，偏移越过轴线/对面会自交报错。本例壁 3 相对 Ø100 很安全；薄小零件抽壳前先算最大可行壁厚。
