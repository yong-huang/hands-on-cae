#!/usr/bin/env bash
# 主演示脚本：创建（构造方程组）→ 观察（跑对比+出图）→ 验证（pytest 断言）→ 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "求解器对比：CG plain/Jacobi/ILU + GMRES 非对称阵"
    "$PYTHON" sparse_solver.py
}

do_verify() {
    step "verify" "pytest 验收断言（迭代数上限 / ILU 提速 8 倍 / GMRES 残差）"
    "$PYTHON" -m pytest test_sparse_solver.py -v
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
