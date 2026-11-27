#!/usr/bin/env bash
# 主演示脚本：三源场导出 → 五类渲染 PNG → 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "P13/P14/P20 场导出 + 标量云图/云纹/切片/等值面/流线（约 30 秒）"
    "$PYTHON" pv_workbench.py
}

do_verify() {
    step "verify" "pytest 验收断言（PNG >10KB / 三类 API 调用 / VTU 落盘）"
    "$PYTHON" -m pytest test_pv_workbench.py -v
}

do_clean() {
    step "clean" "清理运行缓存（images/ 与 data/ 为交付证据，保留）"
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
