"""项目 2 验收断言：Gauss 精度阶、基函数性质、等参 Jacobian、Runge 发散/收敛。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from interp_quad import (  # noqa: E402
    gauss_legendre,
    integrate_1d,
    integrate_2d_tensor,
    isoparametric_detJ,
    isoparametric_map,
    lagrange_basis,
    poly_integral,
    runge_experiment,
)


def test_gauss_1d_degree_13():
    """验收 1：1D 7 点对随机 13 次多项式积分误差 <1e-12（2n-1 精度）。"""
    rng = np.random.default_rng(7)
    coeffs = rng.uniform(-2, 2, 14)
    f = np.poly1d(coeffs[::-1])
    a, b = -1.2, 0.8
    err = abs(integrate_1d(f, a, b, n=7) - poly_integral(coeffs, a, b))
    assert err < 1e-12, f"7 点积分 13 次多项式误差 {err:.2e} 超阈"


def test_gauss_2d_biquintic():
    """验收 2：2D 3×3 张量积对双 5 次多项式误差 <1e-12。"""
    gx = np.array([3.0, -2.0, 1.0, 0.0, -7.0, 2.0])
    hy = np.array([1.0, 0.0, 4.0, 0.0, 0.0, 1.0])
    f = lambda x, y: np.polyval(gx[::-1], x) * np.polyval(hy[::-1], y)
    num = integrate_2d_tensor(f, -1.2, 0.8, -0.5, 1.5, n=3)
    ana = poly_integral(gx, -1.2, 0.8) * poly_integral(hy, -0.5, 1.5)
    assert abs(num - ana) < 1e-12, f"张量积误差 {abs(num - ana):.2e} 超阈"


def test_partition_and_delta():
    """验收 3：Lagrange 基函数 unit partition ≤1e-12 且 Kronecker δ 成立。"""
    nodes = np.linspace(-1.0, 1.0, 9)
    xs = np.linspace(-1.0, 1.0, 501)
    B = lagrange_basis(nodes, xs)
    assert np.max(np.abs(B.sum(axis=1) - 1.0)) <= 1e-12
    Bd = lagrange_basis(nodes, nodes)
    assert np.allclose(Bd, np.eye(len(nodes)), atol=1e-12)
    nodes2, _ = gauss_legendre(3)   # 非均匀节点上性质同样成立
    assert np.allclose(lagrange_basis(nodes2, nodes2), np.eye(3), atol=1e-12)


def test_isoparametric_and_runge():
    """验收 4：矩形等参映射 detJ=解析值；非仿射元 detJ 全正；Runge 全局发散/分段收敛。"""
    rect = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 3.0], [0.0, 3.0]])
    det = isoparametric_detJ(rect, np.array([[-0.5, -0.5], [0.5, 0.5]]))
    assert np.allclose(det, 1.5), f"矩形 detJ {det} ≠ 解析值 1.5"

    corners = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 3.0], [0.0, 3.0]])
    mapped = isoparametric_map(corners, np.array([[-1.0, -1.0], [1.0, 1.0]]))
    assert np.allclose(mapped, corners[[0, 2]], atol=1e-12)   # 角点映到角点

    skew = np.array([[0.0, 0.0], [2.0, 0.1], [1.8, 2.9], [0.1, 3.0]])
    grid = np.array([[x, y] for x in np.linspace(-0.9, 0.9, 7)
                     for y in np.linspace(-0.9, 0.9, 7)])
    assert isoparametric_detJ(skew, grid).min() > 0, "非仿射元出现负 Jacobian"

    g_res, p_res = runge_experiment()
    assert g_res[-1][1] > g_res[0][1], "全局高阶插值未发散（Runge 现象未复现）"
    assert p_res[-1][1] < p_res[0][1], "分段线性插值未收敛"
    assert p_res[-1][1] < 1e-2, "分段线性 80 段误差应已低于 1e-2"
