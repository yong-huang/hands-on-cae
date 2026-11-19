# 🎬 VTK 可视化工具包 15 小项目学习清单 · Todo List

> 通过 15 个小项目（每项目 120-250 行代码）吃透 VTK 本体：管线心智模型、五大数据集、滤波器、渲染与交互，最终能不依赖 PyVista 写出 raw-VTK 后处理器
> 约束：全部本机可跑（Apple Silicon macOS，off-screen 出图）、零付费依赖；统一用 cae 环境（Python 3.12）
> 串联机制：知识体系型——五个阶段即五级能力，前段造的数据/素材向后传递，🏁 收口项目把全部能力装进一个 mini 后处理器
> 预计周期：10 周（每天 0.5-1 小时）

## 🤖 AI 辅助提示词速查

| 场景 | 提示词 |
|:---|:---|
| **开始一个新项目** | `我要开始 VTK 项目「[名称]」，目标是 [目标]。请给我完整 Python 代码约 [行数] 行，只用 vtk + numpy（不用 PyVista），macOS off-screen 渲染，含断言验证。只输出代码。` |
| **排障** | `我的 VTK 程序出现 [现象/截图异常]，代码：[粘贴]。请定位是管线未 Update、标量映射还是相机参数问题。` |
| **画面全黑/空白（本清单专属）** | `我的 VTK off-screen 渲染输出全黑 PNG。渲染窗口设置：[贴代码]。请按 SetOffScreenRendering、 lighting、camera clipping range、actor visibility 的顺序帮我排查。` |
| **管线不刷新（本清单专属）** | `我的 VTK 管线改了输入但画面没更新。对象连接方式：[贴代码]。请解释信息流方向和缺的 Update/Modified 调用。` |

## 📊 总进度

进度：░░░░░░░░░░░░░░░░░░░░ 0/15 (0%)

| 阶段 | 项目数 | 已完成 |
|:---|:---:|:---:|
| 第一阶段：管线与数据模型 | 3 | 0 |
| 第二阶段：读写与几何处理 | 4 | 0 |
| 第三阶段：标量场可视化 | 3 | 0 |
| 第四阶段：渲染与交互 | 3 | 0 |
| 第五阶段：高级专题与收口 | 2 | 0 |
| **合计** | **15** | **0** |

---

## 🗂️ 第一阶段：管线与数据模型（项目 1-3）

> **目标**：把"Source→Filter→Mapper→Actor→Renderer→Window"这条链从背下来变成能拆能装

### [ ] 项目 1： cone 管线解剖台

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | 管线五件套（vtkConeSource/vtkPolyDataMapper/vtkActor/vtkRenderer/vtkRenderWindow）、off-screen 渲染、惰性求值与缓存（Update 机制）、引用计数（vtkObject 引用语义） |
| **技术栈** | vtk ✅ 实测（见文末实测表） |
| **前置** | 无 |
| **验收标准** | 断言：off-screen 渲染 cone 并写出 PNG（文件 >5KB 且像素方差 >0，非空白）；同一窗口连续 Render 两次，给 filter 挂 observer 统计到的数据集执行次数 = 1（证明管线缓存，不重复算）；对 source 显式 Modified() 后再 Render，执行次数 = 2（证明修改触发重算） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「cone 管线解剖台」。请给我完整 Python 代码约 150 行：搭建 Source→Mapper→Actor→Renderer→RenderWindow 最小管线、SetOffScreenRendering(1) 出 PNG、给 filter 挂 observer 统计执行次数、做"连续两次 Render 只算一次 / Modified() 后重算"的惰性求值实验并打印结论，含 pytest 断言，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 2：五大数据集亲手造

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkImageData（均匀网格）、vtkStructuredGrid（结构网格）、vtkRectilinearGrid（矩形网格）、vtkUnstructuredGrid（非结构网格）、vtkPolyData（多边形数据）、点/单元分离的数据组织 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 1 |
| **验收标准** | 断言：从 numpy 数组构造五种数据集，各自 GetNumberOfPoints/GetNumberOfCells/维度与手工计算值逐一相等；同一解析球面分别用 structured 与 unstructured 表示，点坐标集合一致（排序后 allclose）；每种数据集各渲染一张 PNG 且全部非空白 |

**🤖 开始提示词**：
> `我要开始 VTK 项目「五大数据集亲手造」。请给我完整 Python 代码约 200 行：用 numpy 数组从零构造 vtkImageData/vtkStructuredGrid/vtkRectilinearGrid/vtkUnstructuredGrid/vtkPolyData 各一例（含点数组+单元数组+标量属性）、打印结构统计并与手工计算对照断言、每种各出一张 off-screen PNG，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 3：numpy 双向桥与属性挂载

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | vtk.util.numpy_support（numpy_to_vtk/vtk_to_numpy）、deep=False 零拷贝共享内存、vtkPointData/vtkCellData、vtkDataArray 类型系统、ActiveScalars 激活 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 2 |
| **验收标准** | 断言：deep=True 修改 numpy 原数组后 vtk 数组不变、deep=False 修改后同步变化（两种语义各断言一次）；同一标量数组分别挂 point data 与 cell data，渲染着色粒度不同（着色采样点数统计不同）；vtk_to_numpy(numpy_to_vtk(x)) 逐位还原（含 float32/float64/int 三种 dtype） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「numpy 双向桥与属性挂载」。请给我完整 Python 代码约 150 行：numpy_to_vtk/vtk_to_numpy 双向转换与 deep 语义实验、float32/float64/int 逐位还原断言、point data 与 cell data 分别挂标量并渲染对比着色粒度，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

## 🗂️ 第二阶段：读写与几何处理（项目 4-7）

> **目标**：数据进得来、出得去、修得动——PolyData 手术刀 + 等值面提取

### [ ] 项目 4：读写器矩阵

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~180 行 |
| **核心知识点** | vtkSTLReader/vtkPLYReader/vtkOBJReader/vtkXMLPolyDataReader/vtkXMLUnstructuredGridReader、legacy .vtk 与 XML .vtp/.vtu 格式差异、roundtrip 保真 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 3 |
| **验收标准** | 断言：同一 PolyData 写 STL/PLY/VTP 后读回，点数与单元数逐项相等、点坐标 allclose（VTP 另要求标量数组逐位一致）；写坏的文件路径触发 VTK 错误且程序不崩（错误观察者捕获，断言收到 ErrorEvent） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「读写器矩阵」。请给我完整 Python 代码约 180 行：同一 PolyData 写 STL/PLY/VTP 三格式并读回做逐项保真断言、legacy .vtk 与 XML 格式各写一遍对比文件结构、挂错误观察者捕获坏文件路径的 ErrorEvent 断言程序不崩，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 5：PolyData 清理与简化

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkCleanPolyData（合并重复点）、vtkDecimatePro（抽稀三角化）、vtkWindowedSincPolyDataFilter（光顺）、面片数/质量指标前后对比 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 4 |
| **验收标准** | 断言：对含重复点的噪声网格，CleanPolyData 后点数等于去重理论值；DecimatePro 目标缩减 80% 时实际面片数 ≤ 原数 ×0.25 且 bounding box 变化 <1%；光顺前后逐拉普拉斯能量单调下降；三步各出前后对比 PNG |

**🤖 开始提示词**：
> `我要开始 VTK 项目「PolyData 清理与简化」。请给我完整 Python 代码约 200 行：构造含重复点的噪声球面网格，依次做 CleanPolyData 去重、DecimatePro 抽稀（目标 20%）、WindowedSincPolyDataFilter 光顺，每步打印面片数/质量指标并断言阈值、每步出前后对比 PNG，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 6：法向、特征边与细分

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~180 行 |
| **核心知识点** | vtkPolyDataNormals（法向一致性）、vtkFeatureEdges（边界/锐特征/流形边）、vtkLoopSubdivisionFilter/vtkButterflySubdivisionFilter、点积符号判定朝向 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 5 |
| **验收标准** | 断言：Normals 求解后全部法向单位化（‖n‖ 偏差 <1e-9）且与球心外向点积 >0（一致朝外）；FeatureEdges 对立方体恰好提取 12 条锐边（按边数断言）；Loop 细分一次后面片数 =4 倍且顶点位置收敛到极限面（采样点偏差递减） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「法向、特征边与细分」。请给我完整 Python 代码约 180 行：vtkPolyDataNormals 单位化与朝向一致性断言、vtkFeatureEdges 提取立方体 12 条锐边断言、Loop/Butterfly 细分 4 倍增长与极限面收敛实验、渲染对比 PNG，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 7：隐函数与等值面（marching cubes）

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkImplicitFunction 组合（vtkSphere/vtkPlane/vtkImplicitBoolean）、vtkSampleFunction 体采样、vtkContourFilter 等值面、解析体积对照 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 2 |
| **验收标准** | 断言：球隐函数采样后取等值面，mass 属性（vtkMassProperties）体积与解析球体积误差 <2%；两球并集（Union）等值面体积 ≥ 单球体积且 ≤ 两球体积和；等值面 PNG 输出 |

**🤖 开始提示词**：
> `我要开始 VTK 项目「隐函数与等值面」。请给我完整 Python 代码约 200 行：vtkSphere/vtkPlane/vtkImplicitBoolean 组合隐函数、vtkSampleFunction 体采样、vtkContourFilter 提取等值面、vtkMassProperties 体积与解析值对照断言（单球 <2% 误差、并集体积夹逼断言）、渲染 PNG，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

## 🗂️ 第三阶段：标量场可视化（项目 8-10）

> **目标**：把三维场数据变成可读的图——色标、切片、阈值、流线是 CAE 后处理的四件套

### [ ] 项目 8：颜色映射与色标

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~150 行 |
| **核心知识点** | vtkLookupTable（离散分档）、vtkColorTransferFunction（连续渐变）、SetScalarRange/ScalarVisibility、vtkScalarBarActor |
| **技术栈** | vtk + numpy |
| **前置** | 项目 3 |
| **验收标准** | 断言：8 档 LUT 对给定标量值返回的颜色落在期望档位（GetColor 逐档抽查 RGB）；连续 CTF 在控制点处颜色精确相等、中点插值单调；同一数据集换 LUT 前后像素直方图分布变化（断言色标生效），scalar bar 渲染进 PNG |

**🤖 开始提示词**：
> `我要开始 VTK 项目「颜色映射与色标」。请给我完整 Python 代码约 150 行：8 档 vtkLookupTable 分档取色断言、vtkColorTransferFunction 控制点与插值单调性断言、同一数据集换两张 LUT 渲染并断言像素直方图变化、vtkScalarBarActor 色标叠加出图，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 9：切片、等值线与阈值提取

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkCutter（平面切片）、vtkContourFilter（2D 等值线）、vtkThreshold（按标量提取单元）、素材接入 CAE 产物（.vtu） |
| **技术栈** | vtk + numpy |
| **前置** | 项目 7、8 |
| **素材** | 默认合成解析场（三次多项式温度场）；若 labs 的 cae P13 已完成，改用其泊松解 .vtu 作为真实素材（接口不变） |
| **验收标准** | 断言：解析场平面切片面积与解析积分值误差 <2%；等值线取等值 f=c 时切片上场值偏离 c 的比例 <5%（按单元抽查）；阈值 [a,b] 提取出的全部单元标量落在区间内（逐单元断言） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「切片、等值线与阈值提取」。请给我完整 Python 代码约 200 行：合成解析标量场（留 .vtu 接口可换 CAE 真实数据）、vtkCutter 平面切片面积与解析积分对照、等值线等值性抽查、vtkThreshold 区间提取逐单元断言，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 10：流线与 Glyph 矢量场

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkStreamTracer（RK45/RK2 积分器、seed 源 vtkPointSource）、终止条件（最大步数/长度）、vtkGlyph3D（箭头/锥体缩放朝向）、矢量分量与速度模 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 9 |
| **素材** | 默认合成涡旋+均匀流矢量场；若 cae P20 方腔流已完成，用其速度场 .vtu 做真实素材 |
| **验收标准** | 断言：64 条流线全部产生 >50 个积分点（积分器没提前死掉）；改最大传播长度减半后流线弧长统计中位数 ≤ 原来的一半 ×1.1（终止条件生效）；Glyph 箭头朝向与局部速度方向夹角余弦 >0.95（抽样断言） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「流线与 Glyph 矢量场」。请给我完整 Python 代码约 200 行：合成涡旋+均匀流矢量场（留 .vtu 接口可换方腔流真实数据）、vtkStreamTracer 多 seed 流线与终止条件实验、vtkGlyph3D 箭头朝向断言、流线+箭头组合渲染 PNG，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

## 🗂️ 第四阶段：渲染与交互（项目 11-13）

> **目标**：镜头、事件、注释全部可编程——出出版级图、做可交互的程序

### [ ] 项目 11：相机与多视口

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~180 行 |
| **核心知识点** | vtkCamera（position/focal point/view up/view angle/clipping range）、透视与正交投影（SetParallelProjection）、多 renderer 分割 viewport、ResetCamera |
| **技术栈** | vtk + numpy |
| **前置** | 项目 1 |
| **验收标准** | 断言：设置 view angle=30° 后 GetViewAngle 与期望值一致且物体在画面中的像素高度变化可测（30° vs 60° 截图对比）；正交模式下改变相机距离画面中物体像素尺寸不变（平行投影语义断言）；2×2 四视口各渲染不同角度，PNG 按象限分别非空白 |

**🤖 开始提示词**：
> `我要开始 VTK 项目「相机与多视口」。请给我完整 Python 代码约 180 行：vtkCamera 全参数实验（view angle/距离/正交切换的像素尺寸断言）、2×2 viewport 四角度组合渲染、clipping range 包住场景 bounds 的断言、ResetCamera 行为验证，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 12：观察者与程序化拾取

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~220 行 |
| **核心知识点** | AddObserver 事件系统（RenderEvent/TimerEvent/ErrorEvent）、vtkCellPicker/vtkPointPicker、按屏幕坐标拾取、选中高亮（vtkSelection/vtkExtractSelection 思路）、回调闭包状态 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 11 |
| **验收标准** | 断言：对已知场景在已知屏幕坐标 Pick，返回 cell id 与预期一致（正/负两例：命中与未命中各断言一次）；TimerEvent 驱动物体旋转 10 帧后相机方位角累计变化符合步长设置；错误观察者捕获渲染期异常且程序不崩 |

**🤖 开始提示词**：
> `我要开始 VTK 项目「观察者与程序化拾取」。请给我完整 Python 代码约 220 行：AddObserver 挂 Render/Timer/Error 三类事件并断言触发、vtkCellPicker 对已知场景正/负例拾取断言、Timer 驱动旋转的方位角累计断言、选中单元高亮换色渲染，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 项目 13：注释组装与出版级出图

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~180 行 |
| **核心知识点** | vtkScalarBarActor 样式定制、vtkAxesActor + vtkOrientationMarkerWidget、vtkTextActor/vtkTextProperty、vtkCornerAnnotation、多层叠加渲染顺序 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 8、11 |
| **验收标准** | 断言：组装"云图+色标+三轴指示+四角注记"的完整出版图 PNG；从渲染窗口读回像素帧（vtkWindowToImageFilter→vtk_to_numpy），断言四角注记区域、色标区域、轴线区域各自含非背景像素（分区统计）；改标题文字后对应区域像素发生变化（文本真实渲染而非贴图缺失） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「注释组装与出版级出图」。请给我完整 Python 代码约 180 行：云图+定制色标+OrientationMarker 三轴+CornerAnnotation 四角注记组装、vtkWindowToImageFilter 读回像素帧、按区域统计非背景像素断言各注释元素真实渲染、文字修改前后区域像素变化断言，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

## 🗂️ 第五阶段：高级专题与收口（项目 14-15）

> **目标**：体渲染入门，收口为一个不依赖 PyVista 的 raw-VTK mini 后处理器

### [ ] 项目 14：体渲染入门

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~200 行 |
| **核心知识点** | vtkVolume + vtkVolumeProperty、颜色/不透明度传递函数（vtkColorTransferFunction + vtkPiecewiseFunction）、vtkSmartVolumeMapper、Composite 与 MIP 混合模式 |
| **技术栈** | vtk + numpy |
| **前置** | 项目 7、8 |
| **⚠️ 风险** | 体渲染走 GPU/OpenGL 路径，本机可用性待开工探活；若 GPU 路径不可用，fallback 用等值面序列（iso-slab 动画）表达体数据，学习点保留传递函数与混合模式概念 |
| **验收标准** | 断言：合成嵌套球体数据体渲染 PNG 非空白且半透明区域像素带 alpha 渐变（像素统计）；同一数据 Composite 与 MIP 两模式出图，逐像素差异显著（两图像素差 >阈值，证明混合模式真实生效）；渲染耗时打印（同数据两次取均值） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「体渲染入门」。请给我完整 Python 代码约 200 行：合成嵌套球体三维数据、vtkSmartVolumeMapper + vtkVolumeProperty 传递函数、Composite 与 MIP 两混合模式渲染并断言像素差异显著、alpha 渐变像素统计断言、耗时打印，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

### [ ] 🏁 项目 15：raw-VTK mini 后处理器

| 项目信息 | 详情 |
|:---|:---|
| **行数** | ~250 行 |
| **核心知识点** | 综合编排（读数据→四视口组合→注释→批量出图）、CLI 参数、素材自适应（.vtu 优先、合成数据兜底）、产物断言清单 |
| **技术栈** | vtk + numpy（全栈复用 P1-P14 能力） |
| **前置** | 项目 9、11、13（最好 10、14 也完成） |
| **素材** | 优先读取 labs 里 cae 清单 P13/P14 的 .vtu 输出；文件不存在时自动 fallback 到内置合成解（程序行为写死并断言） |
| **验收标准** | 断言：`python minivtk.py demo.vtu --out fig.png` 一条命令产出 2×2 组合图（网格线框+位移云图+标量等值面+切片色标+色标轴注），全程 <30s；PNG 按象限分区统计全部非空白；换一张不同尺寸的 .vtu 再跑一遍仍通过（接口通用性） |

**🤖 开始提示词**：
> `我要开始 VTK 项目「raw-VTK mini 后处理器」（收官项目）。请给我完整 Python 代码约 250 行：argparse CLI、读 .vtu（不存在则合成解兜底）、2×2 viewport 组合（线框/云图/等值面/切片+色标+四角注记）、分区像素断言与计时、换尺寸数据复跑的通用性断言，pytest 集成测试，附验收命令。只输出代码。`

**完成日期**：________
**踩坑记录**：________

---

## 📅 周计划

| 周次 | 内容 | 项目数 |
|:---|:---|:---:|
| **第 1 周** | 项目 1-3（管线 + 数据模型 + numpy 桥） | 3 |
| **第 2 周** | 项目 4-5（读写 + 清理简化） | 2 |
| **第 3 周** | 项目 6-7（法向细分 + 等值面） | 2 |
| **第 4 周** | 项目 8-9（颜色映射 + 切片阈值） | 2 |
| **第 5 周** | 项目 10（流线 Glyph） | 1 |
| **第 6 周** | 项目 11-12（相机 + 拾取） | 2 |
| **第 7 周** | 项目 13（注释组装） | 1 |
| **第 8 周** | 项目 14-15（体渲染 + 🏁 收口） | 2 |
| **第 9-10 周** | 缓冲：回头补 cae 清单进度、把 🏁 产出的后处理器接到 cae P21/P24 | — |

## 🏆 里程碑

- [ ] **完成项目 1-3** → 管线新手：五件套信手拈来，五种数据集知道各自适用场景
- [ ] **完成项目 4-7** → 几何行家：数据进出、网格手术、等值面提取全链路打通
- [ ] **完成项目 8-10** → 场可视化：色标/切片/阈值/流线四件套随手出图
- [ ] **完成项目 11-13** → 渲染掌控：镜头、事件、注释全部可编程，能出出版级图
- [ ] **全部完成** → 🏁 不依赖 PyVista 的 raw-VTK 后处理器，且理解 PyVista 帮你封装了什么

## 📝 每日日志

| 日期 | 项目 | 耗时 | 收获 | 踩坑 |
|:---|:---|:---:|:---|:---|
| | | | | |

## 🔧 环境配置

```bash
# 0. 已就绪（2026-11-17 实测）：cae 环境 ~/anaconda3/envs/cae（Python 3.12.16，清华镜像创建）
#    与 docs/cae.md 共用同一环境，不另建
conda activate cae
pip install vtk numpy pytest          # vtk wheel 约 90MB，走清华 pip 镜像
# 1. 每项目开工前统一检查：
python -c "import vtk; print('vtk', vtk.vtkVersion.GetVTKVersion())"
python -c "import numpy, pytest; print('base ok')"
# 2. off-screen 冒烟（任何渲染类项目开工前跑一次）：
python - <<'EOF'
import vtk, os
c = vtk.vtkConeSource(); m = vtk.vtkPolyDataMapper(); m.SetInputConnection(c.GetOutputPort())
a = vtk.vtkActor(); a.SetMapper(m); r = vtk.vtkRenderer(); r.AddActor(a)
w = vtk.vtkRenderWindow(); w.AddRenderer(r); w.SetOffScreenRendering(1); w.SetSize(200, 200); w.Render()
print("off-screen ok")
EOF
# 3. 注意：所有渲染必须在桌面会话下运行（SSH 无头环境 Cocoa 不可用）
```

## ⚠️ 与已有清单的关系（docs/cae.md）

| cae.md 已有内容 | 关系与分工 |
|:---|:---|
| 项目 21：PyVista 后处理工作台 | **互补**：P21 用 PyVista 高层封装速成后处理；本清单用 raw VTK 打同能力地基（切片/流线/注释在本清单 P9/P10/P13 有更底层版本）。做完本清单后回看 P21，应能说出 PyVista 每个便捷 API 对应的 vtk 类。P21 保留不删，作为"封装对比"复习项 |
| 项目 13/14/20 的 .vtu 产物 | **素材复用**：本清单 P9/P10/🏁 优先读取这些真实求解输出；未完成时用合成数据兜底，接口已预留 |
| 项目 24：mini-CAE 流水线 | **能力反哺**：本清单 🏁 的 raw-VTK 后处理器可作为 P24 可视化环节的替换实现（去 PyVista 依赖）；两边共用 cae 环境 |
| cae.md 第一阶段数值地基 | **无重叠**：本清单不涉及求解器，全部数据来自读文件或解析合成 |

## 🧪 工具支持度实测表（2026-11-17，osx-arm64 + cae 环境 py3.12）

| 工具 | 用途 | 实测结论 |
|:---|:---|:---|
| vtk (pip, arm64 wheel) | 全清单 | ✅ 实测：cae 环境 py3.12 安装成功（9.7.2），off-screen 渲染 cone 出非空白 PNG（6.9KB）+ numpy 双向桥探针全过 |
| numpy / pytest | 底座 | ✅ 实测：随 vtk 探针在 cae 环境安装并跑通 |
| PySide6（Qt 集成） | 不在范围 | — 本清单不含 GUI 集成项目，不实测 |

## 📚 来源

- [VTK Book（The Visualization Toolkit 官方著作）](https://vtk.org/book/)——管线与数据模型的理论底本
- [VTK Examples（examples.vtk.org）](https://examples.vtk.org/)——每个项目开工前查对应 Python 示例
- [VTK API 文档](https://vtk.org/doc/nightly/html/)——类查阅，Python 签名与 C++ 一致
- [PyVista 源码](https://github.com/pyvista/pyvista)——学完对照阅读"封装层怎么写的"，衔接 cae.md P21
- [VTK 外部发布说明 / Wiki](https://discourse.vtk.org/)——版本变更与 macOS 渲染坑的官方答疑区
