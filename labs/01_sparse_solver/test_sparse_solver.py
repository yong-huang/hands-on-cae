"""项目 1 验收断言：CG 迭代数、ILU 提速比、GMRES 非对称收敛。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from sparse_solver import (  # noqa: E402
    ASYM_SIZE,
    TOL,
    build_asymmetric,
    build_laplacian_2d,
    cg,
    make_ilu,
    make_jacobi,
    run_gmres,
)


def _iters(hist: list[float], tol: float = TOL) -> int:
    """残差历史转迭代数：首个 < tol 的下标。"""
    below = np.nonzero(np.asarray(hist) < tol)[0]
    assert len(below) > 0, "CG 未在 maxiter 内收敛"
    return int(below[0])


def test_cg_converges_and_ilu_within_300():
    """验收 1：CG+ILU ≤300 次迭代达 ‖r‖/‖b‖ < 1e-8。"""
    A, b = build_laplacian_2d()
    _, hist = cg(A, b, M=make_ilu(A))
    assert hist[-1] < TOL
    assert _iters(hist) <= 300


def test_ilu_8x_faster_than_plain():
    """验收 2：ILU 迭代数 < 无预条件 CG 的 1/8。"""
    A, b = build_laplacian_2d()
    _, hist_plain = cg(A, b)
    _, hist_ilu = cg(A, b, M=make_ilu(A))
    plain, ilu = _iters(hist_plain), _iters(hist_ilu)
    assert ilu * 8 < plain, f"ILU {ilu} it 未达到 plain {plain} it 的 1/8"


def test_jacobi_and_gmres():
    """验收 3：GMRES 在随机非对称阵上达残差 <1e-8（Jacobi 记录对照，不设硬阈值）。"""
    A, b = build_laplacian_2d()
    _, hist_jac = cg(A, b, M=make_jacobi(A))
    assert hist_jac[-1] < TOL  # Jacobi 可收敛（对角恒定时与 plain 同速）

    A2, b2 = build_asymmetric(ASYM_SIZE)
    ghist, gres, info = run_gmres(A2, b2)
    assert info == 0, f"GMRES 返回 info={info}"
    assert gres < TOL
