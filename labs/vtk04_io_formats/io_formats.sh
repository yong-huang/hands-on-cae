#!/usr/bin/env bash
# 主演示脚本：构造（源 PolyData）→ 观察（四格式 roundtrip + 头对比 + 错误观察者）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "STL/PLY/VTP/legacy VTK 四格式写读回环 + 错误观察者 + OBJ 读入"
    "$PYTHON" io_formats.py
}

do_verify() {
    step "verify" "pytest 验收断言（保真/标量语义/结构头/错误不崩/OBJ）"
    "$PYTHON" -m pytest test_io_formats.py -v
}

do_clean() {
    step "clean" "清理运行缓存与 output/ 产物（images/ 为交付证据，保留）"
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
