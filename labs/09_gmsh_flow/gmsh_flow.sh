#!/usr/bin/env bash
# 主演示脚本：构造（圆柱外流场）→ 观察（网格+边界层+二阶核对）→ 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "一阶网格（尺寸场+边界层）+ 二阶节点数逐数核对"
    "$PYTHON" gmsh_flow.py
}

do_verify() {
    step "verify" "pytest 验收断言（单元数/耗时/边界层分带/二阶节点数）"
    "$PYTHON" -m pytest test_gmsh_flow.py -v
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
