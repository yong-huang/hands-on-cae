"""项目 6 验收断言：法兰体积对照解析、STEP 重读一致、参数化重跑。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from cadquery_param import (  # noqa: E402
    CASES,
    OUT_DIR,
    FlangeParams,
    analytic_volume,
    build_flange,
    export_and_reload_volume,
)


@pytest.mark.parametrize("name,params", CASES, ids=[c[0] for c in CASES])
def test_volume_against_analytic(name, params):
    """验收 1+3：各组参数下法兰体积与解析公式误差 <1%（含参数化重跑）。"""
    body = build_flange(params)
    vol = body.val().Volume()
    ana = analytic_volume(params)
    err = abs(vol - ana) / ana
    assert err < 0.01, f"[{name}] 体积误差 {err:.4%} 超 1%"


@pytest.mark.parametrize("name,params", CASES, ids=[c[0] for c in CASES])
def test_step_roundtrip(name, params):
    """验收 2：导出 STEP 重读体积一致（相对差 <1e-6）。"""
    body = build_flange(params)
    vol = body.val().Volume()
    rv, size = export_and_reload_volume(body, OUT_DIR / f"test_{name}.step")
    rel = abs(rv - vol) / vol
    assert rel < 1e-6, f"[{name}] STEP 重读相对差 {rel:.2e} 超 1e-6"
    assert size > 10_000, "STEP 文件过小，疑似导出失败"


def test_parametric_reactiveness():
    """验收 3：改 3 个参数（外径/孔径/厚度）体积必须随之变化且仍与解析一致。"""
    base = FlangeParams()
    v0 = build_flange(base).val().Volume()
    v_od = build_flange(FlangeParams(od=base.od + 20)).val().Volume()
    v_bolt = build_flange(FlangeParams(bolt_d=base.bolt_d + 4)).val().Volume()
    v_t = build_flange(FlangeParams(thickness=base.thickness + 4)).val().Volume()
    assert v_od > v0, "增大外径体积应增大"
    assert v_bolt < v0, "增大孔径体积应减小"
    assert v_t > v0, "增大厚度体积应增大"
    for label, body, params in (("od", build_flange(FlangeParams(od=base.od + 20)),
                                 FlangeParams(od=base.od + 20)),
                                ("bolt", build_flange(FlangeParams(bolt_d=base.bolt_d + 4)),
                                 FlangeParams(bolt_d=base.bolt_d + 4)),
                                ("t", build_flange(FlangeParams(thickness=base.thickness + 4)),
                                 FlangeParams(thickness=base.thickness + 4))):
        vol = body.val().Volume()
        err = abs(vol - analytic_volume(params)) / analytic_volume(params)
        assert err < 0.01, f"改 {label} 后体积误差 {err:.4%} 超 1%"
