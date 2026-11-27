"""项目 17 验收断言（须在 dolfinx 专用环境运行）：EB 挠度、并行/串行 L2 差。"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from mpi4py import MPI

sys.path.insert(0, str(Path(__file__).parent))

from dolfinx_beam import eb_tip, l2_norm, solve_stationary, tip_deflection


def test_tip_deflection_vs_eb():
    """验收 1：端部挠度与 EB 理论误差 <5%（串行域内独立求解）。"""
    _, _, uh, _, _ = solve_stationary(MPI.COMM_SELF)
    w_tip = abs(tip_deflection(uh))
    w_eb = eb_tip()
    err = abs(w_tip - w_eb) / w_eb
    assert err < 0.05, f"EB 挠度误差 {err:.2%} 超阈"


def test_parallel_serial_l2():
    """验收 2：全局 comm 解与串行 comm 解的 L2 范数差 <1e-8。"""
    _, _, uh_glob, _, _ = solve_stationary(MPI.COMM_WORLD)
    _, _, uh_self, _, _ = solve_stationary(MPI.COMM_SELF)
    diff = abs(l2_norm(uh_glob) - l2_norm(uh_self))
    assert diff < 1e-8, f"并行/串行 L2 差 {diff:.2e} 超阈"


def test_xdmf_saved():
    """验收 3 补充：demo 主程序产出 beam.xdmf（由 ./dolfinx_beam.sh run 生成）。"""
    p = Path(__file__).parent / "images" / "beam.xdmf"
    assert p.exists(), "beam.xdmf 不存在（先运行 ./dolfinx_beam.sh run）"
    assert (Path(__file__).parent / "images" / "beam.h5").exists(), "伴随 HDF5 缺失"
