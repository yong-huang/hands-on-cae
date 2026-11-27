# mini-CAE 报告：cantilever_demo

## 参数

| 项 | 值 |
|:---|:---|
| 几何 L×H×T | 10.0×1.0×0.1 |
| 网格尺寸 | 0.06 |
| 材料 E, ν | 1000.0, 0.0 |
| 端部载荷 P | 1.0 |

## 阶段计时

- geometry: 0.00s
- meshing: 0.13s
- solving: 0.22s
- postprocess: 0.52s

## 端部挠度对照

| 链路 | 挠度 | 相对 EB |
|:---|:---|:---|
| mini-CAE 流水线 | 4.02405 | 0.601% |
| P14 独立链路 | 4.02404 | 0.601% |
| Euler-Bernoulli 解析 | 4.00000 | — |
| 流水线 vs P14 相对差 | 0.000% | 阈值 <1% |

## 产物清单

- ✓ plate.step
- ✓ plate.msh
- ✓ plate.vtu
- ✓ plate_post.png
