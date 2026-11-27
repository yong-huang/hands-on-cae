#!/usr/bin/env bash
# 主演示脚本：构造（P1/P2 收敛 + gmsh 非结构）→ 观察 → 验证 → 清理
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "run" "P1/P2 收敛实验 + gmsh 非结构网格求解 + 云图"
    "$PYTHON" poisson_skfem.py
}

do_verify() {
    step "verify" "pytest 验收断言（收敛阶 / 非结构精度 / 产物）"
    "$PYTHON" -m pytest test_poisson_skfem.py -v
}

do_clean() {
    step "clean" "清理运行缓存（images/ 为交付证据，保留）"
    rm -rf __pycache__ .pytest_cache ../11_meshio_hub/output/square.*
    echo "已清理运行缓存与临时 square 网格"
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
