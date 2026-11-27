# 04 · 读写器矩阵：四格式写读回环与错误语义

> 用同一份带双标量的球面网格做四格式（STL/PLY/VTP/legacy VTK）写读回环实验，把"哪种格式丢什么"变成逐项可断言的事实。
> 读完本篇你能：为数据选对存储格式、写出不崩的错误处理、说清 VTK 错误为什么走事件流而不是异常。

## Background

三维模型文件随手就能拿到：网上下载 STL、建模软件导 PLY、仿真后处理存 VTK。很多人的做法是"哪个扩展名能用就用哪个"，保存了标量（附着在几何上的物理量，如温度、颜色）的数据换个格式再读回来才发现属性没了。

CAE 数据比普通模型多一层：除了几何（点坐标与连接关系），还有场数据（标量场/矢量场）。格式选错有两种代价：标量被悄悄丢弃（STL），或者精度下降而不自知（float32 单精度存储，相对误差约百万分之一）。

VTK（Visualization Toolkit，本系列可视化底座）提供了统一的数据模型与一整套读写器（reader/writer）。本实验让同一份数据走四个格式的"写→读"回环（roundtrip，指导出再导入的往返），把每种格式保留什么、丢什么、错什么逐项断言。

## What

这个矩阵是一个格式语义的对照装置：源 PolyData（VTK 的多边形数据集：点坐标 + 连接成面片的拓扑 + 点/单元上的属性数组）经四条写读链路后，与原始快照逐项对照。

可以把格式想象成快递包装：STL 是透明塑料袋——看得见几何，但贴在外面的标签（标量数组）会被撕掉；VTP 是带缓冲的原箱——几何和标签都原样送达。但和包装不同，有的箱子还会"重新摆放"内容（点序重排），收货时按清单核对要先排序。

![读写器矩阵：四格式写读回环](images/io-formats.svg)

> 🌐 **交互版**：本地打开 [`images/io-formats.html`](images/io-formats.html)。

| 格式 | 标量数组 | 坐标精度 | 点序 |
|:---|:---|:---|:---|
| STL | 丢失（格式无属性存储） | float32 | 可能重排 |
| PLY | 数值标量转颜色通道 | float32 | 可能重排 |
| VTP（XML） | 逐位一致 | float64 | 保序 |
| legacy .vtk（VTK 旧版格式，binary 模式） | 值集一致 | float32 | 可能重排 |

## When to Use

**典型场景**：与外部工具交换几何（STL 进 3D 打印、PLY 进点云工具）；CAE 流水线内部传数据（本系列清单 [docs/cae.md 项目 11](../../docs/cae.md) 的 XDMF——场数据加网格的通用交换格式——转换是同一问题的网格版）；给仿真结果选归档格式。

**何时不用**：只是临时中转几何、下一步还要跑算法时，直接在内存里传 `vtkPolyData` 对象即可，无需落盘。

| 需求 | 格式 | 理由 |
|:---|:---|:---|
| 只交换形状 | STL | 兼容面最广，接受丢标量 |
| 形状+颜色 | PLY | 颜色通道够用、体积小 |
| 形状+物理场 | VTP/VTU（非结构网格版 VTP） | 标量逐位保真、支持任意数组 |

## Quick Start

前置：Python ≥3.10 且装有 `vtk`（本仓库统一用 cae conda 环境：`conda activate cae` 后已自带 vtk 9.7.2；不用 conda 则 `pip install vtk numpy pytest`）。以下命令从仓库根目录执行（第一条命令进入实验目录）：

```bash
cd labs/04_io_formats
./io_formats.sh all      # run + verify + clean 三步
```

`run` 步骤输出（节选：roundtrip 表保留全部四行，"数值/解析"对照类输出从略；球面网格规模由 VTK 版本决定，数字可能随版本微调）：

```
== 源 PolyData ==
球面网格: 1442 点, 2880 三角形, 点标量 height + 单元标量 patch_id

== 写→读 roundtrip ==
stl   点数相等=True  单元相等=True  坐标误差(排序后)=0.0e+00  标量: 丢失（STL 格式无属性存储）
ply   点数相等=True  单元相等=True  坐标误差(排序后)=0.0e+00  标量: 数值标量丢失（PLY 把 active scalars 写成颜色通道）
vtp   点数相等=True  单元相等=True  坐标误差(排序后)=0.0e+00  标量: 逐位一致
vtk   点数相等=True  单元相等=True  坐标误差(排序后)=4.9e-07  标量: 值集一致（float32 存储，点序可能重排）

== 错误观察者 ==
读不存在文件 no_such_file.stl: 捕获 0 条错误文本 (ErrorCode=20002), 输出点数 0, 程序未崩

== OBJ 第三方读入 ==
box.obj: 8 顶点 12 面
```

`verify` 步骤跑五条验收断言（节选，仅列结果行；末行耗时随机器浮动），全绿才算通过：

```
test_io_formats.py::test_roundtrip_counts_and_coords PASSED              [ 20%]
test_io_formats.py::test_scalar_semantics PASSED                         [ 40%]
test_io_formats.py::test_legacy_and_xml_structure PASSED                 [ 60%]
test_io_formats.py::test_error_observer_no_crash PASSED                  [ 80%]
test_io_formats.py::test_obj_third_party PASSED                          [100%]
============================== 5 passed in 1.30s ===============================
```

诚实预期：STL/PLY 的坐标排序后误差实测为 0——float32 对半径 1 量级的坐标足够表达；误差不为零才是意外。错误观察者一节"捕获 0 条"也是正确输出：错误文本被全局静音后走 ErrorCode 通道，这正是下文要讲的双通道语义。

## How It Works

数据流分四步（对应上图泳道）：源 PolyData 构造（球面 + 点标量 height + 单元标量 patch_id）→ 四条写读链路 → 快照对照 → 五条断言收口。

快照对照的核心是"先排序再比较"：

```python
a_sorted = a[np.lexsort(a.T)]        # 按坐标字典序排序，消除点序重排的影响
b_sorted = b[np.lexsort(b.T)]
return float(np.max(np.abs(a_sorted - b_sorted)))
```

STL/PLY/legacy 读回可能重排点序（STL 格式逐三角形独立存储、无共享拓扑，读回时的合并顺序不可控），逐点直接比较会把正确的数据误判为错误。VTP 是唯一保序且 float64 的格式，所以"标量逐位一致"只对它成立。

错误处理是双通道设计：

```python
class _CapturingOutputWindow(vtk.vtkOutputWindow):
    def DisplayError(self, txt):      # 全局输出窗口：管线错误（由 vtkExecutive 发出）
        self.lines.append(f"[E] {txt}")

# 使用侧：两条通道都查
caught = len(collector.errors) >= 1 or reader.GetErrorCode() != 0
```

你在输出里看到的"ErrorCode=20002"，来自第二条通道：VTK 不抛异常，读失败时把错误码写在对象上、错误文本发到事件流。只挂对象级观察者会漏掉 executive（VTK 管线的调度器）发出的错误，所以要替换全局输出窗口。

## Pitfalls & Q&A

**坑 1：观察者回调签名不匹配。** 现象：observer 注册成功但收到错误时抛 `TypeError: missing argument`。原因：VTK 按 2 个参数调用回调（对象、事件名），消息是第三个可选参数。解法：`def cb(self, obj, event, message=None)`。

**坑 2：只挂对象观察者漏掉管线错误。** 现象：读坏路径后 collector 空空如也，stderr 却有 ERR 行。原因：错误由 vtkExecutive 发出而非算法对象。解法：替换全局 vtkOutputWindow 统一捕获。

**坑 3：逐点坐标断言遇上点序重排。** 现象：STL 读回后坐标"误差 1.0"（同一点集的不同排列）。解法：按坐标字典序排序后比较，如上文快照对照代码。

**坑 4：legacy writer 的 ASCII 模式精度损失。** 现象：roundtrip 后数值对不上第 7 位有效数字。原因：ASCII 文本按 `%g` 打印只有 6 位有效数字。解法：往返用 `SetFileTypeToBinary()`；ASCII 只留给"查看文件头"。

**Q1：为什么 STL 一定丢标量？** STL 是为 3D 打印设计的三角面片交换格式，文件里只有三角形与法向，没有属性数组的存储位——不是 VTK 不写，是格式写不下。

**Q2：既然 ErrorCode 最可靠，还要观察者做什么？** 错误码只告诉你"失败了"，事件流带文本说明"为什么"。排障时要文本，生产判断要错误码，双通道各取所需。

**Q3：这与网格生成线的格式转换什么关系？** 项目 9/11 的 gmsh→XDMF 链路是同一问题的"网格版"：那边交换的是单元拓扑与物理标签，本实验的"保真语义"结论（点序、精度、属性保留）在那边同样适用。
