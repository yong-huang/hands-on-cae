# 13 · 法兰全套图纸：局部放大、公差与明细表

> 单页图纸交不了一套件——法兰要配 6 颗螺栓，图纸得有明细表。读完本篇你能：用 DrawViewDetail 局部放大孔区、用 DrawViewBalloon 挂零件序号、用注释对象写形位公差、把 Spreadsheet 明细表挂成第二页，并交付两页 DXF。

## Background

一张图纸上塞下所有信息是早期制图的常态：图密密麻麻，孔区的细节挤成一团，零件清单写在标题栏旁边的手绘表格里——漏一颗螺栓就是漏一份料。

工程制图的解法是"分页与引用"：主图标注序号（气泡 Balloon），细节看不清的地方局部放大（Detail View），零件清单独立成明细表页（BOM），形位公差用符号注释。TechDraw 把这四件事都做成可挂页的对象，本篇逐一落位。

## What

| 机制 | 作用 | 本例对应 |
|:---|:---|:---|
| DrawViewDetail（局部放大） | 放大锚点附近的区域 | 锚在螺栓孔 (35,0)、半径 15 |
| DrawViewBalloon（气泡） | 序号圈引用 | 挂主视图，圆圈样式 |
| DrawViewAnnotation（注释） | 多行文本标注 | 形位公差 ⌖ Ø0.1 A + 基准 A |
| DrawViewSpreadsheet | 表格挂页 | 第二页明细表（BOM） |

可以把明细表想成乐高套装的零件清单页：主图告诉你装什么、气泡告诉你这是几号件、清单页告诉你每号件用什么料。但和纸清单不同的是，表格是 Spreadsheet 对象——改一个单元格，挂页自动重排。

![法兰全套图纸数据流](images/flange-set.svg)

> 🌐 **交互版**：本地打开 [`images/flange-set.html`](images/flange-set.html)。

图从左到右三站：法兰俯视图 → 放大/气泡/公差三件套 → 明细表第二页与两页 DXF 交付；底部两张卡片汇总页面清单与"明细行数即零件数"的口径。

## When to Use

**典型场景**：带标准件的多件装配图（法兰+螺栓）；细节密集需要放大的复杂轮廓；采购/加工需要独立 BOM 页的交付。

**何时不用**：单件简单图（一页足够）；公差极简场合（尺寸公差写在尺寸 FormatSpec 里即可，不必形位符号）；概念草图。

| 方案 | 清单载体 | 与模型联动 |
|:---|:---|:---|
| 手写明细（图纸角落） | 纸 | ✗ |
| Spreadsheet+挂页（本篇） | 模型内表格 | ✓ 改格即改图 |
| 外部 Excel | 文件 | ✗ 要同步两处 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。

以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/13_flange_drawing_set/flange_drawing_set.sh all      # apply → observe → clean
```

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
saved: .../freecad/13_flange_drawing_set/flange_drawing_set.FCStd
pages: main=4 bom=1 | dxf=['flange_main.dxf(8126)', 'flange_bom.dxf(4122)'] | svg_text=True | bom_rows=3
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 主图页(脚本线) — views=4（俯视+局部放大+气泡+注释）
[PASS] A2 明细表(脚本线) — 行数 3 == 1 表头 + 2 零件（数据行 == 零件数）
[PASS] A5 公差注释(脚本线) — 文本：⌖ Ø0.1 A A
[PASS] A3 DXF(flange_main.dxf) — 8126 bytes
[PASS] A3 DXF(flange_bom.dxf) — 4122 bytes
[PASS] A4 SVG 文本 — projectToSVG 输出含数值文本（分布圆 70/外圆半径 50）

6/6 PASS
```

诚实预期：脚本线 6 条断言逐次运行一致；行数统计循环在遇到空单元格时按"Invalid cell address"异常收口（Spreadsheet get 的实测行为，verify.py 已防御）。

GUI 线画完 `flange_drawing_set_gui.FCStd` 后重跑 `all`，断言同口径；PDF 导出与标题栏核对人工完成。重跑必须用 `all`：clean 会删脚本线文件、两页 DXF 与 SVG。

**GUI 线八步**（含 PDF 交付与标题栏核对）：

1. 打开含法兰零件的文档；工作台（FreeCAD 按功能分组的工具面板集，界面右上角下拉切换）切到 TechDraw，Insert Default Page
2. Insert View 俯视（Direction z+，孔圆可见）
3. **Insert Detail View**：BaseView 选俯视，锚点落在螺栓孔 (35,0)，半径 15——孔区放大
4. **Insert Balloon**：挂主视图，拖气泡到图外空白处，序号 1
5. **Insert Annotation**：文本两行 `⌖ Ø0.1 A` 与 `A`——形位公差与基准符号（注释对象没有符号库，符号字符直接输入）
6. 新建 Spreadsheet：表头 + 两行零件（法兰/螺栓 M8×30）；**Insert Spreadsheet View** 挂到第二张 Page
7. Page 上右键 Export PDF，人工核对标题栏与明细表行
8. 另存 `flange_drawing_set_gui.FCStd` 到本目录，重跑 `all` 让断言变绿

## How It Works

局部放大的锚定机制：DetailView 有三要素——BaseView（从哪张图放大）、AnchorPoint（放大中心的三维点）、Radius（放大半径）。锚点给的是**三维坐标** (35,0,0)，不是图上坐标——放大的区域跟着模型走，模型动了放大窗跟着动。A1 断言的 4 个视图对象就是俯视+放大+气泡+注释。

明细行数即零件数（清单验收的口径）：表 3 行 = 1 表头 + 2 零件数据行——数据行数与 BOM 里登记的零件数一致，漏登记一件在断言里就是行数差 1。Spreadsheet 的 get 行为要小心：读空单元格抛 "Invalid cell address" 异常（本项目实测），行数循环要按异常收口。

公差注释的现状：TechDraw 没有原生形位公差符号库（截至 1.1），Annotation 对象靠文本字符直书（⌖ 等符号字符可用）。A5 断言查注释文本含 ⌖ 与基准字母 A——工程上完整标注还需框线，教学版以文本注释示意。

## Pitfalls & Q&A

**坑 1：Spreadsheet 读空单元格抛异常。** 现象：`sheet.get("A4")` 抛 "Invalid cell address"，脚本中断。原因：get 不接受未赋值单元格。解法：行数循环按异常收口（verify.py A2 的写法），或先用 getCellFromAlias 判存在。

**坑 2：DetailView 的属性名想当然。** 现象：`dv.Highlight = "Circle"` 报无此属性。原因：属性名是 ShowHighlight（布尔开关），高亮样式另有参数。解法：先 print(dv.PropertiesList) 再赋值——本项目实测踩过。

**坑 3：气泡锚到视图外。** 现象：Balloon 显示为孤零零一个圈，引线没指向零件。原因：SourceView 没指定或引线端点在几何外。解法：SourceView 必须选视图对象，气泡坐标是图面坐标——先靠近几何再拖出。

**Q1：形位公差为什么不用符号库？** TechDraw 1.1 尚无原生 GD&T 符号面板；工程做法是 Annotation 文本（本篇）或自定 SVG 模板嵌入符号块。完整 GD&T 建议在 CAD 专用工具补全后再标注。

**Q2：明细表为什么挂第二页而不是主图角落？** 分页让主图留给几何——BOM 行数随零件数增长，挤在主图会反复重排版。两页 DXF 也各自独立可发（A3 断言两页分别存在）。

**Q3：气泡序号和 BOM 行怎么对上？** 靠编号纪律：Balloon 文本写 1，BOM 的 Item 列就是 1——TechDraw 不自动关联两者（1.1 现状），大装配建议用 Assembly 的 BOM 工具生成后再贴。
