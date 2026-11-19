# 15 · 🏁 参数化零件库流水线：一条命令出件出证

> 收口项目：把前十四篇的能力装进一条流水线。读完本篇你能：用一份 params.json 驱动三个零件（角码/法兰/轴）的重建、把每件的实测数据写进 manifest.json、用"参数变化方向"断言证明参数化真的生效，并交付 FCStd+STEP 双格式。

## Background

前面十四篇各自交付了零件，但每次改规格都要进各自的脚本改常量、逐个跑验收——零件一多，"重建一遍+验证一遍"就是手工灾难。

批处理时代的做法是写一堆独立脚本挨个跑，输出靠人翻。流水线（pipeline）把"重建→验证→登记"做成一条命令：参数集中一份 JSON、产出物登记一份 manifest、断言矩阵全绿才算交付。这就是清单标题里"全流程工程师"的最后一格。

## What

| 机制 | 作用 | 本例对应 |
|:---|:---|:---|
| params.json | 尺寸唯一来源 | 三件各自一组参数 |
| 流水线脚本 | build→verify 两步 | pipeline.sh all |
| manifest.json | 交付登记簿 | 每件体积/包围盒/参数 |
| STEP 打包 | 下游可读交付 | 三件各一份 .step |

可以把流水线想成厨房的出餐口：params.json 是订单，build 是炒菜，verify 是品控，manifest 是出餐小票。但和厨房不同的是，这里的"品控"是断言矩阵——九条检查任何一条红，流水线非零退出。

![参数化零件库流水线](images/param-pipeline.svg)

> 🌐 **交互版**：本地打开 [`images/param-pipeline.html`](images/param-pipeline.html)。

图从左到右四站：params.json → 三件重建 → manifest 登记 → 断言矩阵；底部两张卡片汇总解析账本与参数方向实测。"一份参数三件联动"是流水线的心脏。

## When to Use

**典型场景**：系列件批量出图出模型（改 params 一处，三件重出）；CI 里跑几何回归（断言矩阵就是测试集）；交付归档（manifest 就是发货清单）。

**何时不用**：单件一次性建模（直接画更快）；参数间毫无关联的散件库（建参数文件反而是负担）。

| 方案 | 改规格时 | 交付凭证 |
|:---|:---|:---|
| 逐项目改常量（P1-P14） | 进 N 个脚本 | 各自的断言输出 |
| 流水线（本篇） | 改 params.json 一处 | manifest+9 断言 |
| 手工重建 | 全手工重画 | 无 |

## Quick Start

前置：FreeCAD 1.1；`freecadcmd`（FreeCAD 自带的、不开图形界面直接跑 Python 脚本的命令行入口）用法见项目 1。

脚本默认找 macOS 的 `/Applications/FreeCAD.app` 下的 freecadcmd，其他安装位置用 `FREECADCMD=/路径/到/freecadcmd` 覆盖。以下命令在仓库根目录（`hands-on-cae/`）执行；若提示找不到目录，先 `ls` 确认能看到 `freecad/`。

```bash
./freecad/15_param_pipeline/pipeline.sh all      # build → verify
```

`build` 输出（脚本步骤头与 freecadcmd 横幅/进度条已省略）：

```
bracket: V=32640.00 bbox=(60,40,50) valid=True
flange: V=61261.06 bbox=(100,100,10) valid=True
shaft: V=46888.27 bbox=(88,30,30) valid=True
manifest: .../freecad/15_param_pipeline/manifest.json
```

`verify` 输出（脚本步骤头与 freecadcmd 横幅/进度条已省略）：

```
[PASS] A1 manifest — 三件齐、valid 全 True、体积在册
[PASS] A2 解析(bracket) — manifest 32640.00 vs 解析 32640.00
[PASS] A2 解析(flange) — manifest 61261.06 vs 解析 61261.06
[PASS] A2 解析(shaft) — manifest 46888.27 vs 解析 46888.27
[PASS] A3a 孔数 6→8 — ΔV=-1570.80（下降，期望 −500π=-1570.80）
[PASS] A3b 轴长 40→50 — ΔV=7068.58（上升，期望 +2250π=7068.58）
[PASS] A4 STEP(bracket) — 回读 32640.00 vs manifest 32640.00，差 0.0000%
[PASS] A4 STEP(flange) — 回读 61261.06 vs manifest 61261.06，差 0.0000%
[PASS] A4 STEP(shaft) — 回读 46888.27 vs manifest 46888.27，差 0.0000%

9/9 PASS
```

诚实预期：脚本线 9 条断言逐次运行一致；A3 的参数变化在内存中重建（不落盘）——params.json 保持原值，FCStd 与 manifest 始终对应原始参数。clean 只删生成物、params.json 永远保留。

**扩展流水线的三步**（把这套架子接到自己的零件上）：

1. params.json 加一组参数（如 `"gear": {"teeth": 18, "module": 2}`）
2. build.py 加一个 maker 函数（从 params 读数造几何）并注册进 makers 字典
3. verify.py 的 analytic() 加同参数的解析式——断言矩阵自动多一行

## How It Works

流水线的两段契约：build 只读 params 写 manifest（体积/包围盒/valid），verify 只读 params+manifest 做独立解析比对——两边对"什么是正确"的理解来自同一份参数文件，互不引用对方的计算结果。

你在 A2 输出看到的"manifest vs 解析"逐件吻合，就是这份契约的兑现。

参数方向断言（清单验收的核心）用内存重建：把法兰孔数 6→8 在内存里重新造一遍，体积必须下降且精确等于 −500π（两孔×250π）；轴段加长 10mm 体积必须上升 +2250π。方向对了、量也对了，"参数化真的生效"才不是口号——A3a/A3b 两条就是这份证明。

STEP 回读（A4）把交付闭环：manifest 登记的体积与 .step 回读值差 <0.1%，下游拿到的文件就是断言过的文件。

## Pitfalls & Q&A

**坑 1：圆柱方向默认立着。** 现象：轴的三段 fuse 后体积比解析小 1934、bbox 是 (73,30,40)。

原因：Part.makeCylinder 默认沿 +Z，三段全叠在 z0..max(l) 区域互相重叠。解法：显式给方向参数 `makeCylinder(r, l, base, App.Vector(1,0,0))`——本项目实测踩过，bbox 一眼看出来（轴向应 88 却是 40）。

**坑 2：期望公式手滑系数。** 现象：A3a 断言 FAIL 但实测方向正确（ΔV=−1570.80）。原因：期望写成了 4 孔（−1000π），实际加的是 2 孔（−500π）。解法：断言挂了先算解析、再查实测——两者差一个常数因子时先怀疑自己的期望式。

**坑 3：流水线产物进 git。** 现象：FCStd/STEP/manifest 被提交，仓库越滚越大。解法：clean 全删生成物（params.json 保留）；CI 里 build→verify→clean 三连，产物只在制品库。

**Q1：为什么断言在 verify 里独立解析而不是读 build 的打印？** 独立解析是"第二双眼睛"：build 与 verify 从同一份 params 出发各自算账，两边一致才证明参数→几何的链路无误。读 build 的打印等于自己抄自己。

**Q2：三件为什么选角码/法兰/轴？** 三种成形范式各一：基元 fuse（角码）、环-孔布尔（法兰）、分段旋转体（轴）——收口项目的断言矩阵覆盖了系列主干技法。

**Q3：这个流水线能接 FreeCAD 之外的求解器吗？** 能——流水线的"契约"只是 params+manifest 两份 JSON：把 build 换成任何能读参数出几何/数据的工具（cadquery、gmsh、求解器），verify 的解析比对逻辑原样保留。
