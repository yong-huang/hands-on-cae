#!/usr/bin/env bash
# 主演示脚本：一键流水线 run → pytest 验收 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "python -m minicae run demo.yml（几何→网格→求解→后处理→报告，<60s）"
    "$PYTHON" -m minicae run demo.yml
}

do_verify() {
    step "verify" "pytest 验收断言（时限/产物/挠度对照/报告）"
    "$PYTHON" -m pytest test_minicae.py -v
}

do_clean() {
    step "clean" "清理运行缓存（output/ 与 images/ 为交付证据，保留）"
    rm -rf minicae/__pycache__ .pytest_cache
    echo "已清理 __pycache__ 与 .pytest_cache"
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
