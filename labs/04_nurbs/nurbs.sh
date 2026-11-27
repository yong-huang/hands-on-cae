#!/usr/bin/env bash
# 主演示脚本：构造（随机 clamped 节点向量）→ 观察（对照 scipy + 三图）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "Cox-de Boor 对照 scipy + NURBS 圆 + 张量积曲面 + 三张可视化"
    "$PYTHON" nurbs.py
}

do_verify() {
    step "verify" "pytest 验收断言（scipy 对照 / NURBS 圆 / 四角重合 / 产物）"
    "$PYTHON" -m pytest test_nurbs.py -v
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
