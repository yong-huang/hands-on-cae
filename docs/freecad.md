# 📐 FreeCAD 参数化建模 15 小项目学习清单 · Todo List

> 通过 15 个小项目（每项目 GUI 造型一遍 + 80-200 行 freecadcmd 脚本复现）从草图约束、零件成形一路画到装配、工程图与参数化交付流水线，覆盖"零件 + 装配 + 工程图"全链
> 约束：全部本机可跑（Apple Silicon macOS、FreeCAD 1.1.4 已装）、零付费、零云依赖；GUI 学操作，脚本线保证每个项目"可断言、可复现"
> 串联机制：知识体系型——五个阶段即五级建模能力，前段零件向后供装配与图纸使用，🏁 收口项目把全部能力装进一条参数化流水线
> 动手成果落仓库根目录 `freecad/NN_项目名/`（README 步骤 + build.py/verify.py + 成品 FCStd/STEP）
> 预计周期：10 周（每天 0.5-1 小时）

## 🤖 AI 辅助提示词速查

| 场景 | 提示词 |
|:---|:---|
| **开始一个新项目** | `我要开始 FreeCAD 项目「[名称]」，目标是 [目标]。请给我两部分：① GUI 操作步骤（工作台/工具/约束逐条列出）② freecadcmd 可跑的 build.py + verify.py（含体积/拓扑断言），macOS FreeCAD 1.1，约 [行数] 行。只输出代码与步骤。` |
| **排障** | `我的 FreeCAD [工作台/脚本] 出现 [现象]，报错或模型树状态：[粘贴]。请定位是草图欠约束、特征拓扑命名还是参数绑定问题。` |
| **约束死循环（本清单专属）** | `我的 Sketcher 草图加约束后出现 [过约束/冗余/求解器抖动]，约束列表：[粘贴]。请指出冗余约束并给最小修改方案。` |
| **改尺寸下游崩坏（本清单专属）** | `我在 [零件] 上游草图改了一个尺寸，下游特征报 [touched/error]。请按 FreeCAD 1.1 的 TopoNaming 规则给出演建模顺序的改法。` |

## 📊 总进度

进度：███████████████░░░░░ 15/15 (100%)

| 阶段 | 项目数 | 已完成 |
|:---|:---:|:---:|
| 第一阶段：地基——工作台与草图约束 | 3 | 3 |
| 第二阶段：零件成形十八般武艺 | 6 | 6 |
| 第三阶段：装配与运动 | 2 | 2 |
| 第四阶段：工程图 TechDraw | 2 | 2 |
| 第五阶段：交付、自动化与收口 | 2 | 2 |
| **合计** | **15** | **15** |

---

## 🗂️ 第一阶段：地基——工作台与草图约束（项目 1-3）

> **目标**：建立"Body→Sketch→Feature"的参数化心智模型，任意 2D 轮廓都能做到完全约束（DoF=0）

### [x] 项目 1：L 角码——界面巡礼与第一个参数化零件

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~80 行 |
| **核心知识点** | 工作台概念（Part Design vs Part）、视图导航鼠标手势、模型树与属性面板、Body/Sketch/Pad 层级、参数修改重跑 |
| **技术栈** | FreeCAD 1.1 GUI + freecadcmd 脚本线 ✅ 实测（Part 布尔/FCStd 存取通过） |
| **验收标准** | `freecadcmd freecad/01_corner_bracket/verify.py` 打开 build.py 生成的 FCStd：① L 形两段解析体积断言误差 ≤0.5mm³ ② 改 Length 类参数重跑体积线性变化；GUI 打开生成的 FCStd 无修复警告 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「L 角码」。请给我两部分：① GUI 步骤：Part Design 建 Body、底面矩形草图 Pad 出底板、侧面草图 Pad 出立板的逐条操作 ② freecadcmd 脚本约 80 行：Part API 造 L 形（box.cut）、保存 FCStd、verify.py 解析体积与包围盒断言，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-18
**踩坑记录**：fuse 两个面贴合的 Box 即可焊成单 Solid（isValid=True、体积精确命中），无需人为重叠；README 输出块必须标注 freecadcmd 横幅省略，否则算失真——小白评审第 1 轮揪出 10 项（术语括注/命令起点/省略标记），第 2 轮 PASS——详见 freecad/01_corner_bracket/README.md 坑 1-3

---

### [x] 项目 2：垫片轮廓——Sketcher 完全约束

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~100 行 |
| **核心知识点** | 约束分类（几何/尺寸）、自由度 DoF、过约束与冗余、Symmetric/Distance/Diameter 约束、FullyConstrained 属性 |
| **技术栈** | Sketcher GUI + Sketcher Python API ✅ 实测（无头 addGeometry 可用） |
| **前置** | 项目 1 |
| **验收标准** | GUI 画的 FCStd 与脚本生成的 FCStd 都被 verify.py 断言：`sk.FullyConstrained == True` 且 `sk.solve() == 0` 无冗余约束；外径/内径/孔径三个尺寸驱动生效 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「垫片轮廓完全约束」。请给我两部分：① GUI 步骤：画外圆+内圆并用同心/半径/距离约束做到 DoF=0 的逐条操作 ② freecadcmd 脚本约 100 行：addGeometry+addConstraint 编程复现同一草图、保存 FCStd，verify.py 打开两个 FCStd 断言 FullyConstrained 与 solve()==0，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-18
**踩坑记录**：freecadcmd 下 SystemExit(1) 会吞掉未 flush 的缓冲输出——失败时一行日志都不剩，verify.py 末尾必须 sys.stdout.flush()；A4c 断言曾错取升序最小半径（其余三孔仍是 3），应判"期望值在半径集合中"。小白评审 2 轮（第 1 轮 9 项 FAIL，含 clean 后 observe 必炸的实测复现）——详见 freecad/02_gasket_sketch/README.md 坑 1-3

---

### [x] 项目 3：六孔法兰盖——草图进阶与嵌套轮廓

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~120 行 |
| **核心知识点** | 构造几何（构造分布圆）、弦长=半径均布配平、对称约束镜像、嵌套轮廓（孔=内轮廓）、一次 Pad 多轮廓成形（外部几何借边与草图圆角挪至项目 4 的直线轮廓场景） |
| **技术栈** | Part Design GUI + 脚本线 |
| **前置** | 项目 2 |
| **验收标准** | verify.py 断言：草图 Shape 轮廓数 == 8（1 外圆 + 1 中心孔 + 6 螺栓孔）；Pad 后体积 == 19500π ≤0.5mm³；半径 5mm 圆柱面 == 6（外圆/中心孔圆柱面各 1）；孔径/厚度双驱动响应 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「六孔法兰盖」。请给我两部分：① GUI 步骤：外圆+中心孔+均布 6 孔草图（镜像/圆角/嵌套轮廓）并 Pad ② freecadcmd 脚本约 120 行：编程生成同草图、Pad 成实体、保存 FCStd，verify.py 断言轮廓数/解析体积/圆柱面数，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-18
**踩坑记录**：DoF 账本曾漏 6 个孔径（每圆 3 个自由度而非 2），Full=False 但 solve=0 图形完美——用"冗余探针"（试加候选约束看是否报 redundant）定位；镜像替代路径里孔 1/孔 4 都在 X 轴上，关于 X 轴对称会退化冲突，须走 Y 轴（评审真机复现揪出）。小白评审 3 轮共 9 项 FAIL 全修复——详见 freecad/03_flange_cover/README.md 坑 1-3

---

## 🗂️ 第二阶段：零件成形十八般武艺（项目 4-9）

> **目标**：Pad/Pocket/Hole/Revolution/Sweep/Loft/阵列/抽壳/螺纹/曲面九种成形技法全覆盖，出的零件能直接进装配

### [x] 项目 4：L 安装支架——拉伸·切除·打孔

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~130 行 |
| **核心知识点** | Pocket 切除、Hole 特征（M5 螺纹孔深度/沉头）、Chamfer 修饰、外部几何借边、草图圆角、特征顺序与重算链 |
| **技术栈** | Part Design GUI + 脚本线 |
| **前置** | 项目 3 |
| **⚠️ 风险** | 改上游草图触发下游 touched——第一次正面撞上 TopoNaming，遇到就按提示词速查表第 4 行处理 |
| **验收标准** | verify.py 断言：解析体积 ≤0.5mm³；Hole 特征 Diameter==5；`isinstance(f.Surface, Part.Cylinder)` 统计孔圆柱面 == 4 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「L 安装支架」。请给我两部分：① GUI 步骤：Pad 底板→Pocket 立板缺口→Hole 4×M5（沉头参数）→倒角 ② freecadcmd 脚本约 130 行：复现同零件、保存 FCStd，verify.py 断言解析体积/Hole 参数/圆柱面数，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-18
**踩坑记录**：真实坑四连——①Pocket 侧向 `Symmetric` 才是对称穿透，`Two sides` 只切 2000/3200；②Hole 默认带 118° 钻尖锥，体积解析每孔须补 9.83mm³；③属性读出是 Quantity 带量纲，减浮点抛 Unit mismatch 用 .Value；④Chamfer 棱索引属于上游 Hole.Shape 的编号空间，拿错树不报错直接"长肉"。GUI 改不了内部 Name，verify 对 GUI 线按 Label 匹配（评审三场景实测验证）。小白评审 2 轮 4 项 FAIL 全修复——详见 freecad/04_l_bracket/README.md 坑 1-3

---

### [x] 项目 5：阶梯传动轴——旋转体与修饰特征

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~140 行 |
| **核心知识点** | Revolution 旋转成形、轴类半剖面轮廓、Chamfer/Fillet 修饰、Groove 退刀槽、键槽 Pocket |
| **技术栈** | Part Design GUI + 脚本线 |
| **前置** | 项目 4 |
| **验收标准** | verify.py 断言：分段圆柱-键槽解析体积 ≤0.5mm³；质心落在轴线上（cx、cy ≈0）；Fillet 半径改参数重跑体积变化方向正确 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「阶梯传动轴」。请给我两部分：① GUI 步骤：半剖面轮廓 Revolution、Groove 退刀槽、键槽 Pocket、轴端 Chamfer/Fillet ② freecadcmd 脚本约 140 行：分段圆柱+键槽布尔复现、保存 FCStd，verify.py 断言解析体积/质心在轴线，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：________
**踩坑记录**：________

---

### [x] 项目 6：90° 弯管接头——扫掠·放样·表达式

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | AdditivePipe 沿辅助线扫掠、AdditiveLoft 放样、表达式引擎（属性绑定）、弯角半径参数联动 |
| **技术栈** | Part Design GUI + 脚本线 |
| **前置** | 项目 5 |
| **验收标准** | verify.py 断言：体积 == πr²×(L1+πR/2+L2) 解析值 ±1%；改 bend_radius 表达式 20→30 重跑，体积变化方向断言正确 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「90° 弯管接头」。请给我两部分：① GUI 步骤：截面圆+路径线 AdditivePipe，绑表达式让弯角半径驱动路径 ② freecadcmd 脚本约 150 行：Part.makePipe 复现、保存 FCStd，verify.py 用解析弧长公式断言体积并测表达式联动，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：AttachmentOffset 用面内局部坐标（YZ 面 local Z 才是全局 X）——offset 跑偏致两截面共面、Loft 体积归零；方→圆 Ruled Loft 不可靠，换圆→圆圆台；端点相切自带重合，叠加重合即 solve=-2——详见对应 freecad/ 实验目录 README

---

### [x] 项目 7：参数化散热法兰盘——阵列与 Spreadsheet

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | PolarPattern 极轴阵列、Mirrored 镜像、Thickness 抽壳、Spreadsheet 别名、表达式绑定全局参数 |
| **技术栈** | Part Design + Spreadsheet GUI + 脚本线 |
| **前置** | 项目 6 |
| **验收标准** | verify.py 打开 FCStd 改 Spreadsheet 孔数 6→8 → recompute → 断言圆柱面数 6→8 且体积下降；恢复 6 重算断言复原 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「参数化散热法兰盘」。请给我两部分：① GUI 步骤：建 Spreadsheet（孔数/孔径/外径别名）、草图约束绑表达式、PolarPattern、Thickness 抽壳 ② freecadcmd 脚本约 150 行：复现参数绑定，verify.py 改 alias 参数重算并断言孔数与体积联动，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：无头 PolarPattern 不自动设 Tip（体积纹丝不动）；Pocket 挂底面要 Reversed 否则切空气；抽壳腔语义 = 开口内偏 t（(R−t)..(r+t)×(h−t)），内孔面长衬不扩腔——错解差 1290π——详见对应 freecad/ 实验目录 README

---

### [x] 项目 8：M8×30 六角螺栓——螺纹建模

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~160 行 |
| **核心知识点** | 六角头（六边形草图拉伸）、SubtractiveHelix 螺旋切除、牙型三角轮廓、螺纹收尾 |
| **技术栈** | Part Design GUI + 脚本线 |
| **前置** | 项目 5 |
| **⚠️ 风险** | 全长螺纹几何量大模型卡——只做 3-4 圈局部螺纹段演示，完整螺纹选做；SubtractiveHelix 属 1.x 内置功能，开工先探活（fallback：Part 螺旋线+扫掠切除） |
| **验收标准** | verify.py 断言：螺纹件体积 < 光杆体积（差 >0.5%）；六角头对边距 bbox == 13mm；螺纹段圈数与螺旋圈数一致 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「M8×30 六角螺栓」。请给我两部分：① GUI 步骤：六边形草图拉伸头部、牙型轮廓 SubtractiveHelix 切 3 圈局部螺纹 ② freecadcmd 脚本约 160 行：复现并保存 FCStd，verify.py 断言体积差/对边距/圈数，macOS FreeCAD 1.1。开工前先跑 SubtractiveHelix 最小算例探活。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：SubtractiveHelix/makePipeShell 无头全产出无效几何——V 环槽近似（Pappus 可解析）；六棱柱 wire.extrude 负体积须 Part.Face 修正；Chamfer 选沟起点棱会切穿牙型——详见对应 freecad/ 实验目录 README

---

### [x] 项目 9：香皂盒外壳——曲面入门

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~160 行 |
| **核心知识点** | Surface 工作台放样曲面、截面线控制外形、StitchSurface 缝合、Thicken 加厚曲面→实体 |
| **技术栈** | Surface/Part GUI + 脚本线 |
| **前置** | 项目 6 |
| **⚠️ 风险** | 缝合可能得到非实体——fallback 走 Part.makeLoft(ruled=True) 实体路线，"截面驱动外形"学习目标不变 |
| **验收标准** | verify.py 断言：最终 Shape `isValid()==True`、`isClosed()==True`、Volume>0；GUI 曲面网格显示截图归档 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「香皂盒外壳」。请给我两部分：① GUI 步骤：3 条截面线放样曲面、缝合、加厚成壳体 ② freecadcmd 脚本约 160 行：Surface 放样+缝合复现，失败自动 fallback Part.makeLoft，verify.py 断言 isValid/isClosed/体积，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：Thickness 的面引用在 Loft 重建后存活（element map 按标识对回）——与项目 5 棱引用断链形成对比；跨距驱动是单边语义（盒只向右变长）——详见对应 freecad/ 实验目录 README

---

## 🗂️ 第三阶段：装配与运动（项目 10-11）

> **目标**：多零件约束装配 + 运动副驱动 + 爆炸图——前两个阶段造的零件在这里"动起来"

### [x] 项目 10：万向轮——Assembly 装配入门

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~130 行 |
| **核心知识点** | Assembly 工作台（1.x 核心）、插入零件与 Ground 接地、Fixed/Alignment/同轴约束、约束求解 |
| **技术栈** | Assembly GUI + 脚本线 ✅ 模块实测 import 通过 |
| **前置** | 项目 4、7 |
| **⚠️ 风险** | 1.x 核心 Assembly 较新，网上教程多为旧 A2plus/Assembly3——认准官方 wiki Assembly 文档；solve 的 Python API 返回值开工探活 |
| **验收标准** | verify.py 打开 FCStd 断言：零件对象 ≥3、约束 ≥3、solve() 无异常无冲突；GUI 拖动轮子绕轴自由转动 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「万向轮装配」。请给我两部分：① GUI 步骤：导入底板/轮架/轮子/轴 4 件、Ground 接地、同轴+贴合约束逐条操作 ② freecadcmd 脚本约 130 行：建装配+约束、保存 FCStd，verify.py 断言零件数/约束数并调 solve 探活返回值，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：Assembly::Joint 无法无头创建（GUI 层类型）——脚本线 Placement 摆位+几何配合断言；Part::Cut 的 Base 不是列表（链式三刀）；轴孔须贯穿叉板全长否则干涉 301.59 mm³——详见对应 freecad/ 实验目录 README

---

### [x] 项目 11：合页铰链——运动副与爆炸图

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | Revolute Joint 旋转副、驱动角度与拖动、干涉检查（截面法）、爆炸视图 |
| **技术栈** | Assembly GUI + 脚本线 |
| **前置** | 项目 10 |
| **⚠️ 风险** | 1.1 的爆炸视图功能入口开工探活；干涉检查无内置专用工具，用脚本 section 法兜底 |
| **验收标准** | verify.py 把活动板转到 0°/90° 两位置 solve 成功断言，且两板最小距离 >0（无穿模）；GUI 爆炸图截图归档 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「合页铰链运动」。请给我两部分：① GUI 步骤：两片+销轴装配、Revolute Joint、拖动旋转、爆炸视图 ② freecadcmd 脚本约 150 行：改驱动角 0°/90° 重解，verify.py 用 distToShape/section 断言两位置无干涉，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：真 bug：销轴偏心 2mm 嵌入固定叶 47.5 mm³ 而 A5 全绿——补销-孔同轴+零嵌入双断言；两叶 z 分层使 common 恒 0，方向摆反转飞都抓不住——A3 改 266 mm² 特征值互证（+90° 只剩 57）——详见对应 freecad/ 实验目录 README

---

## 🗂️ 第四阶段：工程图 TechDraw（项目 12-13）

> **目标**：出一张符合制图习惯的 A4 图纸——三视图、剖视、尺寸公差一个不少

### [x] 项目 12：阶梯轴图纸——三视图与剖视

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~140 行 |
| **核心知识点** | DrawPage 与 SVG 模板、正视图+ProjGroup 投影组、SectionView 剖视、直径/距离尺寸标注、居中线 |
| **技术栈** | TechDraw GUI + 脚本线 ✅ 无头 writeDXFPage 实测出 4.9KB 合法 DXF |
| **前置** | 项目 5、12 依赖的绘图知识无前置但复用 P5 零件 |
| **⚠️ 风险** | 无头环境无 PDF 导出 API（已探明）——PDF 走 GUI 导出，DXF/SVG 走脚本断言 |
| **验收标准** | verify.py 断言：page.Views ≥4；`TechDraw.writeDXFPage` 出 DXF 且 ENTITIES 段 ≥50 个图元（脚本数）；GUI 导出 PDF 人工核对尺寸无重叠 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「阶梯轴工程图」。请给我两部分：① GUI 步骤：建 Page 挂模板、正视图+投影组、A-A 剖视、标直径与长度尺寸 ② freecadcmd 脚本约 140 行：编程建 Page/View/尺寸、保存 FCStd，verify.py 调 writeDXFPage 断言 DXF 图元数与 Views 数，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：无头无 PDF 导出 API（实测 DrawPage 无 exportPageAsPdf）——DXF 走 writeDXFPage（110 图元）；Diameter 尺寸引用需圆边而正视图无圆——Distance+FormatSpec 手写 Ø——详见对应 freecad/ 实验目录 README

---

### [x] 项目 13：法兰全套图纸——局部放大·公差·明细表

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~160 行 |
| **核心知识点** | DetailView 局部放大、形位公差符号、Balloon 气泡、DrawViewSpreadsheet 明细表挂页、自定标题栏模板 |
| **技术栈** | TechDraw + Spreadsheet GUI + 脚本线 |
| **前置** | 项目 7、12 |
| **⚠️ 风险** | SVG 模板中文字体渲染——选系统字体或用内置模板改，开工探活 |
| **验收标准** | verify.py 断言：`projectToSVG` 输出含尺寸文本（grep ⌀/数值）；两页 DXF 均生成；明细表行数 == 零件数；GUI PDF 人工核对标题栏 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「法兰全套图纸」。请给我两部分：① GUI 步骤：DetailView 局部放大、形位公差标注、Balloon 气泡、Spreadsheet 明细表挂页、改标题栏 ② freecadcmd 脚本约 160 行：编程复现并导出，verify.py 断言 SVG 尺寸文本/DXF 生成/明细行数，macOS FreeCAD 1.1。附验收命令。只输出代码与步骤。`

**完成日期**：2026-11-19
**踩坑记录**：Spreadsheet get 空单元格抛 Invalid cell address——行数循环按异常收口；DetailView 属性是 ShowHighlight 不是 Highlight；形位公差无符号库用 Annotation 字符直书 ⌖——详见对应 freecad/ 实验目录 README

---

## 🗂️ 第五阶段：交付、自动化与收口（项目 14-15）

> **目标**：零件能"发出去"（互通格式+打印准备），全部能力收进一条参数化流水线

### [x] 项目 14：把零件发出去——互操作与 3D 打印准备

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~120 行 |
| **核心知识点** | STEP 导出选项、STL 网格偏差（Deviation/角偏差）、Mesh 闭合与流形检查、最小壁厚、测量与修复 |
| **技术栈** | Part/Mesh + freecadcmd ✅ 实测（exportStep/exportStl 通过） |
| **前置** | 项目 8、9 |
| **验收标准** | verify.py 断言：STL 重载 `is_closed()==True`；mesh 体积 vs BREP 体积差 <1%；STEP 导出→重导入体积差 <0.1% |

**🤖 开始提示词**：
> `我要开始 FreeCAD 项目「互操作与打印准备」。请给我 freecadcmd 脚本约 120 行：把螺栓与皂盒导出 STEP/STL，调 Deviation 重新网格化，Mesh 检查闭合/体积一致，STEP 重导入比对体积，verify.py 全断言，macOS FreeCAD 1.1。附验收命令。只输出代码。`

**完成日期**：2026-11-19
**踩坑记录**：Mesh.MeshObject 无 isClosed——闭合口径改 isSolid+非流形组合；verify 的 BREP 基准体积硬编码成实心盒导致 71% 假差——断言挂了先查基准——详见对应 freecad/ 实验目录 README

---

### [x] 🏁 项目 15：参数化零件库 mini 流水线——收口

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | 历史零件参数化改造、freecadcmd 批量构建、断言矩阵、DXF/SVG 图纸批量导出、manifest 交付清单 |
| **技术栈** | 全线整合（Spreadsheet + Part/TechDraw API + shell） |
| **前置** | 项目 5、7、12、14 |
| **验收标准** | `bash freecad/15_param_pipeline/pipeline.sh` 一条命令重建 3 零件（轴/法兰/角码）全绿，各产出 FCStd+STEP+DXF+体积断言；改共享参数（法兰孔数、轴长）重跑断言体积变化方向；manifest.json 含每件体积与包围盒 |

**🤖 开始提示词**：
> `我要开始 FreeCAD 收口项目「参数化零件库流水线」。请给我 build.py（参数驱动重建轴/法兰/角码 3 件）+ verify.py（每件体积/拓扑断言矩阵）+ TechDraw 批量出 DXF + 生成 manifest.json 的完整代码约 200 行 + pipeline.sh 一键入口，macOS freecadcmd FreeCAD 1.1。附验收命令。只输出代码。`

**完成日期**：2026-11-19
**踩坑记录**：makeCylinder 默认沿 Z：轴三段叠罗汉体积小 1934（bbox 一眼识破）；A3a 期望式手滑系数（−1000π vs 实测 −500π）——断言挂了先算解析再查实测——详见对应 freecad/ 实验目录 README

---

## 📅 周计划

| 周次 | 内容 | 项目数 |
|:---|:---|:---:|
| **第 1 周** | 项目 1-2（界面巡礼 + 完全约束草图） | 2 |
| **第 2 周** | 项目 3-4（嵌套轮廓 + 拉伸切除打孔） | 2 |
| **第 3 周** | 项目 5-6（旋转体 + 扫掠放样） | 2 |
| **第 4 周** | 项目 7-8（阵列参数表 + 螺纹） | 2 |
| **第 5 周** | 项目 9-10（曲面入门 + 装配入门） | 2 |
| **第 6 周** | 项目 11（运动副与爆炸图） | 1 |
| **第 7 周** | 项目 12（三视图与剖视） | 1 |
| **第 8 周** | 项目 13（全套图纸） | 1 |
| **第 9 周** | 项目 14（互操作与打印准备） | 1 |
| **第 10 周** | 项目 15（🏁 流水线收口） | 1 |

## 🏆 里程碑

- [x] **完成项目 1-3** → 草图手：任意 2D 轮廓做到完全约束（DoF=0）
- [x] **完成项目 4-9** → 建模工：九种成形技法全覆盖，零件能进装配
- [x] **完成项目 10-11** → 装配师：约束装配 + 运动副 + 爆炸图（无头边界实测：Joint 仅 GUI 可建）
- [x] **完成项目 12-13** → 制图员：出全套 A4 工程图（三视图/剖视/公差/明细表，DXF 无头交付）
- [x] **完成项目 14-15** → 全流程工程师：一条命令出件出图（params.json→manifest→9 断言）

## 📝 每日日志

| 日期 | 项目 | 耗时 | 收获 | 踩坑 |
|:---|:---|:---:|:---|:---|
| | | | | |

## 🔧 环境配置

```bash
# 0. 已就绪（2026-11-18 实测，FreeCAD.app 已装且功能齐全）
alias freecadcmd=/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
freecadcmd --version          # → FreeCAD 1.1.4 Revision: 20260928
ls /Applications/FreeCAD.app/Contents/Resources/bin/
#   freecad(GUI) ✅ freecadcmd ✅ ccx ✅ gmsh ✅ python ✅

# 1. 需安装：无（全部内置）
#    选做插件（GUI 内 Addon Manager）：SheetMetal（本清单未用）

# 2. 每项目开工前：统一验收命令
freecadcmd freecad/NN_项目名/verify.py
#    GUI 成品核对：open freecad/NN_项目名/*.FCStd
```

## ⚠️ 与已有清单的关系

| 已有清单 | 关系 |
|:---|:---|
| cae.md | 互补开线：cae.md P5/P24 用 CadQuery **代码**造 CAD 几何，本清单用 FreeCAD **GUI 交互建模** + freecadcmd 脚本复现——同一 OCCT 内核的两种范式，概念可互译（Pad↔extrude、Pocket↔cut）。cae.md 不涉及装配/工程图，本清单不涉及网格与求解；cae.md P6 的 gmsh 链可直接吃本清单 P14 导出的 STEP |
| vtk.md | 分工：本清单 P14/P15 导出的 STL/STEP 是 vtk.md 渲染管线的现成素材；本清单管造几何，vtk 清单管显示 |
| labs/01-03 | 无重叠：labs/ 是 Python 数值/几何**算法**实验；本清单动手成果在独立 `freecad/` 目录，是**软件应用**建模 |

## 📚 来源

- [FreeCAD 官方 Wiki](https://wiki.freecad.org)
- [Part Design 工作台文档](https://wiki.freecad.org/PartDesign_Workbench)
- [Assembly 工作台文档（1.x 核心）](https://wiki.freecad.org/Assembly_Workbench)
- [TechDraw 工作台文档](https://wiki.freecad.org/TechDraw_Workbench)

## ⚠️ 能力覆盖速查表（2026-11-18 实测）

| 能力 | 计划用途 | 实测结论 |
|:---|:---|:---|
| FreeCAD GUI 1.1.4 | 全部项目 | ✅ 已装，启动即用 |
| freecadcmd 无头脚本 | 全部脚本线 | ✅ Part 布尔/Sketcher API/FCStd 存取通过 |
| STEP/STL 导出 | P14、P15 | ✅ exportStep(8.3KB)/exportStl(235KB) 实测 |
| TechDraw 无头 DXF/SVG | P12-P13 验收 | ✅ writeDXFPage(4.9KB 合法 DXF)/viewPartAsSvg 实测通过 |
| TechDraw PDF | P12-P13 交付 | ✅ 走 GUI 导出；无头无 PDF API（已探明） |
| Assembly 模块 | P10-P11 | ✅ import 通过；solve 返回值 ⚠️ 开工探活 |
| SubtractiveHelix 螺纹 | P8 | ⚠️ 1.x 内置功能未跑算例，开工探活（fallback：Part 螺旋线+扫掠切除） |
| Surface 缝合 | P9 | ⚠️ 缝合→实体可能失败，fallback Part.makeLoft |
| SheetMetal | 未列入 | ❌ 未内置，外部插件（Addon Manager 可装） |
| FEM/ccx | 未列入 | ✅ ccx 已捆绑但未跑算例；FEM 归 cae.md 线 |
