#!/usr/bin/env bash
# 主演示脚本：构造（热传导半离散）→ 观察（显式发散/隐式稳定 + GIF）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "显式 1.5×dt_crit 发散 + 隐式稳定 + 稳态收敛 + 对比 GIF"
    "$PYTHON" transient_heat.py
}

do_verify() {
    step "verify" "pytest 验收断言（发散 / 单调 / 稳态 / 产物）"
    "$PYTHON" -m pytest test_transient_heat.py -v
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
