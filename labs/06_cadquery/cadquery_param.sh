#!/usr/bin/env bash
# 主演示脚本：构造（三组参数法兰）→ 观察（体积对照+STEP 回环）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "三组参数法兰：CQ 体积 vs 解析公式 + STEP 回环"
    "$PYTHON" cadquery_param.py
}

do_verify() {
    step "verify" "pytest 验收断言（体积解析对照 / STEP 重读 / 参数化响应）"
    "$PYTHON" -m pytest test_cadquery_param.py -v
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
