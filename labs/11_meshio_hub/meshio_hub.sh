#!/usr/bin/env bash
# 主演示脚本：构造（带物理组网格）→ 观察（XDMF/VTU 回环）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "带物理组 gmsh 网格 → XDMF → VTU 三格式转换"
    "$PYTHON" meshio_hub.py
}

do_verify() {
    step "verify" "pytest 验收断言（roundtrip 逐项 / 物理组 / VTU / 接口方向）"
    "$PYTHON" -m pytest test_meshio_hub.py -v
}

do_clean() {
    step "clean" "清理运行缓存与 output/ 产物"
    rm -rf __pycache__ .pytest_cache output
    echo "已清理 __pycache__、.pytest_cache 与 output/"
}

main() {
    local target="${1:-all}"
    case "${target}" in
        run)    do_run ;;
        verify) do_verify ;;
        clean)  do_clean ;;
        all)    do_run; do_verify; do_clean ;;
        *) echo "可用: run | verify | clean | all" >&2; exit 1 ;;
    esac
}

main "$@"
