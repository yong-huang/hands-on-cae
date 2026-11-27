#!/usr/bin/env bash
# 主演示脚本：两档网格 Ghia 对照（起步 65 / 主档 129）→ 曲线图 → 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "65 起步档 + 129 主档 Ghia 对照（约 30 秒）"
    "$PYTHON" cavity_flow.py
}

do_verify() {
    step "verify" "pytest 验收断言（两档 Ghia 误差 / 散度 / 产物）"
    "$PYTHON" -m pytest test_cavity_flow.py -v
}

do_clean() {
    step "clean" "清理运行缓存（images/ 为交付证据，保留）"
    rm -rf __pycache__ .pytest_cache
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
