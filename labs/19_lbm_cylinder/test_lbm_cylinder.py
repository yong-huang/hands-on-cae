"""项目 19 验收断言：质量守恒、Strouhal 区间、GIF 产物。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from lbm_cylinder import IMG_DIR, estimate_strouhal, run_sim


@pytest.fixture(scope="module")
def diag():
    """整个模块共享一次 60000 步模拟（每轮 ~7 分钟）。"""
    return run_sim()


def test_mass_conservation(diag):
    """验收 1：归一化总质量每 10000 步相对漂移 <1e-3。"""
    assert diag["mass_drift"] < 1e-3, f"质量漂移 {diag['mass_drift']:.2e} 超阈"
    assert diag["drift_max_pre"] < 2e-3, "重归一前漂移应有界"


def test_strouhal_range(diag):
    """验收 2：Re=100 涡脱落 Strouhal 数落在可接受区间。"""
    st, n_cross = estimate_strouhal(diag["vortex_sample"], sample_stride=50)
    assert n_cross >= 4, f"过零计数不足（{n_cross}），未形成周期性涡脱落"
    assert 0.10 <= st <= 0.24, f"St={st:.4f} 超出可接受范围 [0.10, 0.24]"


def test_gif_exists():
    """验收 3：涡街 GIF 存在且 >50KB、帧数足够（由 demo run 生成）。"""
    from PIL import Image
    p = IMG_DIR / "vortex.gif"
    assert p.exists(), "vortex.gif 不存在（先运行 ./lbm_cylinder.sh run）"
    assert p.stat().st_size > 50_000, f"仅 {p.stat().st_size} 字节"
    with Image.open(p) as im:
        assert getattr(im, "n_frames", 1) >= 10, "GIF 帧数不足"
