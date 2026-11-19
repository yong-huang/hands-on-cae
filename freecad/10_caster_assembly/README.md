# 10 · 万向轮装配：配合关系与无头装配的边界

> 万向轮（底板+叉板+轮子+轴四件套）是装配的入门件。读完本篇你能：读懂配合关系（同轴/贴合/无干涉）如何用几何断言验证、知道 FreeCAD 1.1 无头装配的边界（Joint 必须在 GUI 里建）、并能在 GUI 里用 Ground+Revolute 完成可转动的真装配。

## Background

零件画完不等于产品做完：轮子装上叉板，孔对没对上、轴穿没穿过、件与件打没打架——这些"配合关系"要有人验证。

没有装配工具时靠嘴：把几个零件文件发出去，加工师傅按经验装配，干涉了才知道谁错了。三维 CAD 的装配功能把关系变成显式约束（Joint，两零件间的运动连接：固定、旋转、滑动），求解器把零件摆到位，还顺带告诉你哪里穿模。

本篇先用脚本试建 Joint（探活：开工前先验证 API 能不能用）发现（坑 1 详述）：1.1 的 Joint 无法无头创建。

脚本线退而求其次，用 Placement（FreeCAD 里描述对象位置与姿态的属性，相当于把零件平移/旋转到指定坐标）摆出装配位、配合关系交给几何断言；GUI 线才建真 Joint。这条边界本身就是本篇的教学内容。

## What

| 概念 | 作用 | 本例对应 |
|:---|:---|:---|
| Assembly 容器 | 装零件的树节点 | 四零件挂一棵装配树 |
| 配合关系（同轴/贴合/无干涉） | 零件间应满足的几何关系（谁与谁同轴、谁与谁贴合、哪些两两不穿模） | 轮孔↔轴 Ø8（Ø 是直径符号，即直径 8 mm）、轮落叉槽 |
| Revolute Joint（旋转副） | 允许绕轴转动的连接 | 轮绕轴转（GUI 线建） |

可以把配合关系想成插座与插头：孔径对上、深度够、不顶到别的件——对上了才能"通电"（转动）。但和插座不同的是，配合是可量化的几何断言：孔轴同轴度多少毫米、干涉体积多少立方毫米，verify.py 都能给出数字。

![万向轮装配数据流](images/caster.svg)

> 🌐 **交互版**：本地打开 [`images/caster.html`](images/caster.html)。

图从左到右四站：四个零件（各自几何）→ 摆放位（Placement/Joint）→ 配合断言（同轴/覆盖/无干涉/孔轴）→ 装配树验证；底部两张卡片汇总配合账本与无头边界实测。"孔轴 Ø8"是同轴断言的主角。

## When to Use

**典型场景**：多零件机构（万向轮、铰链、夹具）装配前检查；外包零件回厂后的入厂配合核验（拿着模型就能断言）；教学演示"哪两件应该同轴"。

**何时不用**：单零件无所谓装配；运动学仿真（多体动力学）超出装配范畴；外观渲染不需要配合精度。

| 方案 | 谁摆位 | 可断言 |
|:---|:---|:---|
| Placement 手摆（本篇脚本线） | 人/脚本 | ✓ 几何断言 |
| Joint 约束求解（本篇 GUI 线） | 求解器 | ✓ 同口径断言 |
| 文件随手发加工 | 无 | ✗ 打架了才知道 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/10_caster_assembly/caster.sh all      # apply → observe → clean
```

`apply` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
saved: .../freecad/10_caster_assembly/caster.FCStd
children=['Plate', 'Bore1', 'Bore2', 'ForkRaw', 'Slot', 'ForkStep1', 'ForkStep2', 'Fork', 'WheelOuter', 'WheelBore', 'Wheel', 'Axle'] solve()=0
```

`observe` 输出（脚本步骤头、clean 段输出与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 装配容器(脚本线) — children=['Plate', 'Bore1', 'Bore2', 'ForkRaw', 'Slot', 'ForkStep1', 'ForkStep2', 'Fork', 'WheelOuter', 'WheelBore', 'Wheel', 'Axle'] solve()=0
[PASS] A2 同轴(脚本线) — 横向偏差 0.00e+00、轴向差 0.00e+00（Center 落点沿轴可不同）
[PASS] A3 轴覆盖轮段(脚本线) — 轴 Y[4.0, 36.0] ⊇ 轮 Y[15.0, 25.0]
[PASS] A4 无干涉(脚本线) — 两两 common: Plate×Wheel=0.00, Fork×Wheel=0.00, Plate×Axle=0.00, Fork×Axle=0.00
[PASS] A5 孔轴配合(脚本线) — 轮孔 r=4.00 与轴 r=4.00（Ø8 配合）
[SKIP] GUI 线 — 未找到 caster_gui.FCStd，按 README 步骤装完后重跑 all（apply 会先重新生成脚本线文件，只跑 observe 会报找不到）

5/5 PASS
```

诚实预期：脚本线 5 条断言逐次运行结果一致（A1 明细里 children 的列出顺序两次可能不同——中间建构对象的排序不保证稳定，以 PASS/FAIL 为准）。

A2 的"横向偏差"只算垂直于轴线的分量——两个圆柱面的 Center 落点沿轴可以差很远（面从哪起算的事），同轴只看横向。GUI 线装完 `caster_gui.FCStd` 后重跑 `all`，配合断言同口径。重跑必须用 `all`：clean 会删脚本线文件。

**GUI 线八步**（Joint 装配，脚本线做不到的部分）：

1. 打开 FreeCAD，新建文档；工作台（FreeCAD 按功能分组的工具面板集）切到 **Assembly**（1.x 核心装配工作台）
2. Insert Component 依次插入本目录 `caster.FCStd` 里的四个零件（若刚跑完 all，文件已被 clean 删除，先重跑 `./caster.sh apply` 生成；或重画简化几何）
3. 选中底板点 **Ground**（接地——第一个零件固定不动）
4. 选轮子孔圆柱面与叉板右孔圆柱面，点 **Revolute Joint**（旋转副）——求解器自动对中
5. 选轴与叉板左孔圆柱面，用 **Fixed Joint** 固定（轴不该转，轮才绕轴转——这里不需要 Revolute）
6. 拖动轮子：绕轴自由转动、其余件不动——运动副生效
7. 求解无冲突后保存为 `caster_gui.FCStd`；装配树共 8 个对象（Assembly 容器 + 4 个零件 + Ground 与两个 Joint），其中 Plate/Fork/Wheel/Axle/Assembly 五个 Label（对象在树里显示的名字）必须与脚本线同名，verify 才认得到
8. 重跑 `all`：verify 对 GUI 文件跑同口径配合断言（Joint 求解后的 Placement 也满足同轴/无干涉）

## How It Works

配合断言的几何语言：同轴 = 两圆柱面轴线共线（把 Center 差投影到轴向以外的分量，横向为零即共线——你在 A2 输出看到的 0.00e+00 就是这个投影）。

无干涉 = 两实体 common（布尔交集）体积为零，贴合面恰好取 0，穿模为正数。四个数全零，配合就全对。

轴孔的贯穿细节（build.py 的拓扑明细：每个零件由哪些基本体经哪些布尔步骤得来）：叉板立板 8×40×30 被三刀切成 U 形带孔件——第一刀挖轮槽（跨 y15..25），第二三刀挖两个轴孔（各贯穿一片叉板全长）。

第一版 build.py 的孔只开 8 长，轴在叉板实心段 y12..15 与 y25..28 各撞出 150.80 mm³ 的干涉（Fork×Axle 一对合计 301.59，即坑 3 的 A4 数字）——A4 把"孔没打穿"量化到了立方毫米。

solve() 的实测：无头可调用、返回 0（收敛），输出里还打印 MbD（multibody dynamics，多体动力学）收敛日志——但 Joint 缺席时它只是"检查了一遍没有约束冲突"。真正的约束求解发生在 GUI 建 Joint 之后，这是脚本线与 GUI 线的能力分界。

## Pitfalls & Q&A

**坑 1：Joint 无法无头创建。** 现象：`doc.addObject("Assembly::Joint", ...)` 报 "not a document object type"，asm.newObject 同样拒绝。

原因：1.1 的 Joint 由 GUI 命令创建（内部类型注册在 GUI 层）。解法：脚本线用 Placement 摆位+几何断言（本篇）；真装配在 GUI 里建 Joint。

**坑 2：Part::Cut 的 Base 不是列表。** 现象：`cut.Base = [a, b]` 报 "Type must be App.DocumentObject"。

原因：Part::Cut 是"一 Base 一 Tool"的二元布尔（列表是 Part::MultiFuse/MultiCut 的事）。解法：链式 Cut 串起来——build.py 的 ForkStep1→2→Fork 就是三刀链。

**坑 3：孔没打穿叉板全长。** 现象：A4 干涉体积 301.59 mm³，轴在叉板里"卡住"。原因：孔高只给了 8，叉板实心段还剩 3。解法：孔长按"被贯穿件全长+出刀余量"给（本篇 17>15），干涉断言立刻归零。

**Q1：无干涉为什么不算 Plate×Fork？** 底板与叉板底面贴合（叉板立在底板顶），贴合面 common 恰为 0——但两件底面重叠区是"面接触"不是"体干涉"，断言关心体积。若把叉板沉到板里 1mm，common 立刻变正数，逃不过断言。

**Q2：同轴断言为什么只看横向分量？** 两个圆柱面的 Center 落点取决于面从哪开始（轮孔面 y15 起、轴面 y4 起，Center 差 11 全在轴向）——轴向差不代表不同轴。把 Center 差投影掉轴向分量后剩下的才是真偏差，本篇实测 0。

**Q3：GUI 建了 Joint，脚本断言还有意义吗？** 有——Joint 求解给出 Placement，但"配合对不对"仍是几何事实。verify 对 GUI 文件跑同口径断言：求解器摆错位（约束选错面）时断言照样抓出来。
