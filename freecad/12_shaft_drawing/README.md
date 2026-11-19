# 12 · 阶梯轴工程图：三视图、剖视与尺寸标注

> 工程图是把三维零件"翻译"给加工车间的语言。读完本篇你能：用 DrawPage 挂模板建图纸、用 ProjGroup 一键铺三视图、用 SectionView 剖示结构、给轴标总长与 Ø 直径尺寸，并用 DXF 图元数把图纸可交付性变成断言。

## Background

三维模型再漂亮，车间里能用的还是那张 A4 纸：三视图、尺寸、公差。早期 CAD 出图靠描图员手工投影——错一条线就是一批废件。

TechDraw 工作台把出图变成模型驱动的投影：视图是模型的"影子"，模型改了图纸自动跟随。但图纸有自己的语言规范（图框、剖切符号、Ø 前缀），这些不是投影算出来的，要人补。本篇把两者都覆盖：投影组自动铺视图，尺寸与剖切符号按制图惯例手工补。

## What

| 机制 | 作用 | 本例对应 |
|:---|:---|:---|
| DrawPage + 模板 | 图纸与图框 | A4 Landscape 标准模板 |
| DrawProjGroup（投影组） | 一键铺三视图 | 正视图锚定 + 俯/右自动对齐 |
| DrawViewSection（剖视） | 假想剖切后的视图 | A-A 剖过轴线 |
| 尺寸（Distance/FormatSpec） | 图上数字 | 总长 90 + Ø30（Ø 是直径符号）前缀 |

可以把投影组想成照相机环绕拍摄：锚定正视图后，俯视和右视是同一台相机按标准方位转出来的——三张图天然对齐。但和照相不同的是投影是"正交投影"（平行光），近大远小的透视被消除，这才是工程图的语言。

![阶梯轴工程图数据流](images/shaft-drawing.svg)

> 🌐 **交互版**：本地打开 [`images/shaft-drawing.html`](images/shaft-drawing.html)。

图从左到右四站：零件 → Page+模板 → 正视图+投影组+剖视 → 尺寸与 DXF 交付；底部两张卡片汇总视图清单与"无头 PDF 边界"。Ø 前缀由 FormatSpec 手写。

## When to Use

**典型场景**：加工图（车间拿去照着做）；装配图的前置（先会单件图）；DXF 交付给第三方看图软件。

**何时不用**：3D 打印（直接给 STL，项目 14）；概念草图；曲面造型的艺术表达（投影图表达不了雕塑面）。

| 方案 | 出图方式 | 交付 |
|:---|:---|:---|
| TechDraw 页面（本篇） | 模型投影 | PDF（GUI）/DXF（无头） |
| 视图截图 | 相机视角 | PNG（无比例） |
| 手绘 | 描图员 | 时代眼泪 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。

以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/12_shaft_drawing/shaft_drawing.sh all      # apply → observe → clean
```

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
saved: .../freecad/12_shaft_drawing/shaft_drawing.FCStd
views=6 dims=(Dimension:Distance, DimDia:Distance) dxf_bytes=22940 ents=110
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 视图数(脚本线) — page.Views=6（≥4）
[PASS] A2 剖视(脚本线) — SectionAA symbol=A
[PASS] A3 尺寸(脚本线) — 总长 Distance + Ø30（Distance+FormatSpec 前缀）
[PASS] A5 模板(脚本线) — A4 Landscape 路径有效
[PASS] A4 DXF 图元 — ENTITIES 段图元 110（≥50）
[SKIP] GUI 线 — 未找到 shaft_drawing_gui.FCStd，按 README 步骤画完后重跑 all（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）

5/5 PASS
```

诚实预期：脚本线 5 条断言逐次运行一致。无头模式**没有 PDF 导出 API**（本项目实测 TechDraw.DrawPage 无 exportPageAsPdf）——PDF 走 GUI 第 8 步导出，DXF 是无头的交付物。

GUI 线画完 `shaft_drawing_gui.FCStd` 后重跑 `all`，断言同口径。重跑必须用 `all`：clean 会删脚本线文件与 DXF。

**GUI 线八步**（含 PDF 交付）：

1. 打开 FreeCAD；工作台（按功能分组的工具面板集，右上角下拉）切到 **TechDraw**
2. 先打开一个含阶梯轴的文档（或按项目 5 的几何重画），然后 **Insert Default Page**——自动挂 A4 模板
3. **Insert View**：选轴零件，方向默认即正视图
4. 选中正视图 **Insert Projection Group**：加 Top 与 Right——三视图自动对齐
5. **Insert Section View**：BaseView 选正视图，剖切方向 Right，符号 A
6. **Insert Dimension**：两点标注总长 90；两条轮廓线间标注直径并把格式串改成 `Ø30`（工程惯例：Ø 前缀手写）
7. 调整视图位置与尺寸文字位置（拖动即可）
8. Page 上右键 **Export Page as PDF** 导出 PDF（无头做不到的交付物）；另存 `shaft_drawing_gui.FCStd` 到本目录，重跑 `all` 让断言变绿

## How It Works

投影组的对齐机制：Anchor（锚视图）是正视图，addProjection("Top")/("Right") 生成的子视图坐标由锚视图派生——三视图沿投影方向自动对齐，拖动锚视图全组跟随。A1 的 6 个视图对象 = 正视图 + 投影组（内含俯/右两个 ProjItem）+ 剖视 + 2 个尺寸。

Ø 前缀的由来：水平圆柱的正视图投影是矩形，圆边只在端面方向可见——正视图里没有可引用的圆，Diameter 尺寸类型用不上。工程图的真实做法是"两条轮廓线间的距离尺寸 + FormatSpec 手写 Ø 前缀"，A3 断言查的正是这个（FormatSpec 含 "Ø"）。

DXF 图元数的验收语义（清单验收原文）：一张能用的图至少要有视图轮廓线+图框+尺寸线——图元数是"图纸不是空的"的硬指标。实测 110 个图元（0 计数行），阈值 50 是清单预设的"有实质内容"线。

## Pitfalls & Q&A

**坑 1：无头导不出 PDF。** 现象：脚本里找不到任何 PDF 导出 API（本项目实测 DrawPage 无 exportPageAsPdf 属性）。原因：PDF 渲染依赖 GUI 打印管线。解法：DXF 走 writeDXFPage（无头可用、实测 110 图元），PDF 在 GUI 里导出。

**坑 2：Diameter 尺寸引用线段。** 现象：报 "2d reference is a Line"。原因：Diameter 类型只接受圆边，水平轴正视图没有圆。解法：改 Distance 跨两条轮廓线 + FormatSpec 手写 Ø。

**坑 3：剖视剖面选错方向。** 现象：剖视图空白或全黑。原因：SectionNormal 与视图方向共线时剖切面"顺着看"没有截面。解法：回转体的剖切面取过轴线的平面（本篇 SectionNormal 取 z 向），剖切方向 SectionDirection 决定看剖面的方向。

**Q1：投影组为什么比三个独立视图好？** 对齐是自动的且永久保持——独立视图挪一个就散架。工程制图的"长对正、高平齐、宽相等"三条规则被 Anchor 机制强制执行。

**Q2：DXF 里能带尺寸吗？** 能——writeDXFPage 导出的是整页（视图+尺寸+图框），第三方看图软件可直接量取。本篇 DXF 的 110 图元里就含尺寸线与文字。

**Q3：剖视对回转体有什么用？** 实心轴剖了等于没剖（对称）——剖视的价值在键槽、孔、退刀槽这类"表面看不到的结构"。本篇三段光轴的 A-A 剖视是教学演示，真实项目 5 的键槽轴剖开才能标注槽深。
