#!/usr/bin/env bash
# 主演示脚本：串行求解 → mpiexec 4 进程并行对照（同一 L2 断言）→ pytest → 清理
# 前置：专用 dolfinx 环境（见 README），PYTHON_DOLFINX 指向其 python
set -euo pipefail
cd "$(dirname "$0")"
PYTHON_DOLFINX="${PYTHON_DOLFINX:-$HOME/miniforge3/envs/dolfinx/bin/python}"

step() { echo; echo "=====> [$1] $2"; }

do_run() {
    step "serial" "串行（COMM_SELF 独立解 + 全局解）求解与 EB 对照"
    "$PYTHON_DOLFINX" dolfinx_beam.py
    step "parallel" "mpiexec -np 4 并行运行（同一断言）"
    "$HOME/miniforge3/envs/dolfinx/bin/mpiexec" -np 4 "$PYTHON_DOLFINX" dolfinx_beam.py
}

do_verify() {
    step "verify" "pytest 验收断言（EB 挠度 / 并行-串行 L2 / XDMF）"
    "$PYTHON_DOLFINX" -m pytest test_dolfinx_beam.py -v --no-header
}

do_clean() {
    step "clean" "清理运行缓存与产物目录"
    rm -rf __pycache__ .pytest_cache images/beam.xdmf images/beam.h5
    echo "已清理运行缓存与 beam.xdmf/beam.h5"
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
