#!/usr/bin/env bash
# 主演示脚本：J2 塑性增量-迭代求解 → 载荷-位移曲线 → 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "40 步加载-卸载 Newton-Raphson（约 1-2 分钟）"
    "$PYTHON" newton_plasticity.py
}

do_verify() {
    step "verify" "pytest 验收断言（二次收敛/塑性残留/平台/产物）"
    "$PYTHON" -m pytest test_newton_plasticity.py -v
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
