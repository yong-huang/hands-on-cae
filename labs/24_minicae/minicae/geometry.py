"""几何阶段：cadquery 参数化悬臂板 → STEP。"""
from __future__ import annotations

from pathlib import Path

import cadquery as cq


def build_plate(length: float, height: float, thickness: float):
    """悬臂板实体：[0,L]×[0,H]×[0,T]（与 P14 弹性梁同域）。"""
    return (cq.Workplane("XY")
            .box(length, height, thickness, centered=(False, False, False)))


def export_step(length: float, height: float, thickness: float,
                step_path: Path) -> Path:
    """参数化建模并导出 STEP（P6 链路复用）。"""
    solid = build_plate(length, height, thickness)
    cq.exporters.export(solid, str(step_path))
    return step_path
