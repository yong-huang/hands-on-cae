"""项目 15 验收断言：前 3 阶频率 vs EB、质量正交性、振型 GIF 产物。"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from modal import (  # noqa: E402
    IMG_DIR,
    assemble_km,
    eb_frequencies,
)

import scipy.sparse.linalg as spla  # noqa: E402


def _solve_modes():
    K, M, basis, keep = assemble_km()
    vals, vecs = spla.eigsh(K, k=5, M=M, sigma=1e-4, which="LM")
    order = np.argsort(vals)
    return np.sqrt(vals[order]) / (2 * np.pi), vecs[:, order], M, keep


def test_first_three_frequencies():
    """验收 1：前 3 阶固有频率与 EB 公式误差 <5%。"""
    freqs_fem, _, _, _ = _solve_modes()
    freqs_eb = eb_frequencies()
    errs = np.abs(freqs_fem[:3] - freqs_eb) / freqs_eb
    assert (errs < 0.05).all(), f"频率误差 {errs} 超阈"
    assert (np.diff(freqs_fem[:3]) > 0).all(), "频率未单调上升"


def test_mass_orthogonality():
    """验收 2：振型关于质量阵正交（|φiᵀMφj|/φiᵀMφi <1e-8, i≠j）。"""
    _, vecs, M, keep = _solve_modes()
    phi = vecs[:, :3]
    worst = 0.0
    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            num = abs(phi[:, i] @ (M @ phi[:, j]))
            den = phi[:, i] @ (M @ phi[:, i])
            worst = max(worst, num / den)
    assert worst < 1e-8, f"非对角比值 {worst:.2e} 超阈"


def test_gif_exists():
    """验收 3：振型 GIF 存在且 >50KB、帧数足够（由 demo run 生成）。"""
    from PIL import Image
    p = IMG_DIR / "modes.gif"
    assert p.exists(), "modes.gif 不存在（先运行 ./modal.sh run）"
    assert p.stat().st_size > 50_000, f"仅 {p.stat().st_size} 字节"
    with Image.open(p) as im:
        frames = getattr(im, "n_frames", 1)
    assert frames >= 20, f"GIF 仅 {frames} 帧"
