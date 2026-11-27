"""项目 24 验收断言：一键流水线时限、产物清单、与 P14 独立链路对照。"""
import subprocess
import sys
import time
from pathlib import Path

import pytest

LAB = Path(__file__).parent
sys.path.insert(0, str(LAB))

PYTHON = sys.executable


def run_pipeline():
    """子进程执行 python -m minicae run demo.yml（真实 CLI 链路）。"""
    t0 = time.perf_counter()
    proc = subprocess.run(
        [PYTHON, "-m", "minicae", "run", "demo.yml"],
        cwd=LAB, capture_output=True, text=True,
        env={"PYTHONPATH": str(LAB), "PATH": "/usr/bin:/bin"},
    )
    elapsed = time.perf_counter() - t0
    return proc, elapsed


@pytest.fixture(scope="session")
def proc_info():
    proc, elapsed = run_pipeline()
    return proc, elapsed


def test_pipeline_cli_under_60s(proc_info):
    """验收 1：python -m minicae run demo.yml 全程 <60s 且退出码 0。"""
    proc, elapsed = proc_info
    assert proc.returncode == 0, f"CLI 失败：{proc.stdout[-500:]}{proc.stderr[-500:]}"
    assert elapsed < 60.0, f"流水线耗时 {elapsed:.1f}s 超出 60s"
    assert "验收通过" in proc.stdout


def test_artifacts_exist(proc_info):
    """验收 3：产物清单（STEP/msh/vtu/PNG/report）逐项存在且非空。"""
    out = LAB / "output"
    for name, min_size in (("plate.step", 500), ("plate.msh", 5000),
                           ("plate.vtu", 5000), ("plate_post.png", 10_000),
                           ("report.md", 200)):
        p = out / name
        assert p.exists(), f"{name} 不存在"
        assert p.stat().st_size >= min_size, f"{name} 仅 {p.stat().st_size} 字节"


def test_tip_vs_p14_within_1pct(proc_info):
    """验收 2：端部挠度与 P14 独立链路相对差 <1%。"""
    proc, _ = proc_info
    line = next(ln for ln in proc.stdout.splitlines() if "相对差" in ln)
    pct = float(line.split("相对差=")[1].rstrip("%"))
    assert pct < 1.0, f"与 P14 相对差 {pct:.3f}% ≥1%"


def test_report_contains_checklist(proc_info):
    """报告含挠度对照表与产物清单。"""
    report = (LAB / "output" / "report.md").read_text()
    assert "端部挠度对照" in report and "产物清单" in report
    assert "P14 独立链路" in report and "Euler-Bernoulli" in report
