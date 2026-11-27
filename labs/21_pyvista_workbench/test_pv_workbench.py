"""项目 21 验收断言：三个来源项目的 PNG 产物 + 三类 API 实际调用。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import pv_workbench  # noqa: E402
from pv_workbench import CALLS, IMG_DIR, main  # noqa: E402


@pytest.fixture(scope="session")
def report():
    """整条流水线只跑一次（方腔 129 网格 39322 步约 20 秒）。"""
    return main()


def test_source_pngs_exist(report):
    """P13/P14/P20 的输出各产出 PNG 且 >10KB。"""
    expect = ["poisson_cloud.png", "beam_warp.png", "cavity_slice.png",
              "cavity_iso.png", "cavity_streamlines_pv.png"]
    for name in expect:
        p = IMG_DIR / name
        assert p.exists(), f"{name} 不存在"
        assert p.stat().st_size > 10_000, f"{name} 仅 {p.stat().st_size} 字节"
    assert len(report["pngs"]) == 5


def test_three_apis_called(report):
    """slice/streamlines/isosurface 三类 API 各实际调用 ≥1 次。"""
    for api in ("slice", "streamlines", "isosurface"):
        assert CALLS.get(api, 0) >= 1, f"{api} API 未被实际调用"


def test_vtu_exported(report):
    """三个求解器的场数据落盘 VTU（后续 lab 可复用）。"""
    for name in report["vtu"]:
        p = pv_workbench.DATA_DIR / name
        assert p.exists(), f"{name} 不存在"
        assert p.stat().st_size > 10_000, f"{name} 仅 {p.stat().st_size} 字节"
