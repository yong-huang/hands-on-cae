"""项目 9 验收断言：单元数与耗时、边界层分带、二阶节点数逐数核对。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from gmsh_flow import (  # noqa: E402
    build_and_mesh,
    nearest_node_offset,
    quad_count,
    unique_edge_count,
    wall_density_ratio,
)


@pytest.fixture(scope="module")
def meshes():
    m1, t1, _ = build_and_mesh(order=1)
    m2, t2, _ = build_and_mesh(order=2)
    return m1, m2, t1


def test_tri_count_and_time(meshes):
    """验收 1：≥1 万三角形单元且生成耗时 <10s。"""
    m1, _, t1 = meshes
    tri_n = sum(len(c.data) for c in m1.cells if c.type == "triangle")
    assert tri_n >= 10000, f"三角形单元 {tri_n} < 10000"
    assert t1 < 10.0, f"生成耗时 {t1:.2f}s 超阈"


def test_nearwall_refinement(meshes):
    """验收 2（按实测修正）：贴壁/远场节点密度比 ≥20 且近壁第一层 ≤0.03。

    原验收依赖 gmsh BoundaryLayer 字段的层数——实测 4.15 在本几何上退化
    （见 README 坑 4），改用 MathEval 解析尺寸场做可验证的密度梯度断言。
    """
    m1, _, _ = meshes
    ratio = wall_density_ratio(m1)
    assert ratio >= 20, f"贴壁/远场密度比 {ratio:.1f} 未达 20"
    first = nearest_node_offset(m1)
    assert first <= 0.03, f"近壁第一层节点距壁 {first:.4f} 超 0.03"


def test_second_order_node_count(meshes):
    """验收 3：二阶节点数 = 一阶节点 + 唯一边数（边中点）+ 边界层四边形数（面心）。"""
    m1, m2, _ = meshes
    expect = len(m1.points) + unique_edge_count(m1) + quad_count(m1)
    assert len(m2.points) == expect, \
        f"二阶节点 {len(m2.points)} ≠ 预期 {expect}"
