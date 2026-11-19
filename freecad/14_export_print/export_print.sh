#!/usr/bin/env bash
# 主演示脚本：apply（导出+回读）→ observe（断言）→ clean（清理全部生成物）
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "导出：STEP+两档STL+bolt STL，回读比对 -> 5 个交付文件"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：STEP回读/STL闭合/体积差/档位/文档"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理全部生成物（本篇无手绘文件）"
    rm -f parts.step soapbox_*.stl bolt.stl export.FCStd export.*.FCBak
    rm -rf __pycache__
    echo "已清理 STEP/STL/FCStd（重新 apply 即可再生成）"
}

main() {
    local target="${1:-all}"
    case "${target}" in
        apply)   do_apply ;;
        observe) do_observe ;;
        clean)   do_clean ;;
        all)     do_apply; do_observe; do_clean ;;
        *) echo "可用: apply | observe | clean | all" >&2; exit 1 ;;
    esac
}

main "$@"
