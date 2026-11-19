#!/usr/bin/env bash
# 主演示脚本：apply（两页图纸+交付资产）→ observe（断言）→ clean（清理生成物）
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "全套图纸：主图页(放大/气泡/公差)+明细表页 -> FCStd + 两页 DXF + SVG"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：主图页/明细表/两页DXF/SVG文本/公差注释"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（*_gui.FCStd 是手绘成果，保留）"
    rm -f flange_drawing_set.FCStd flange_main.dxf flange_bom.dxf flange_top.svg flange_drawing_set.*.FCBak
    rm -rf __pycache__
    echo "已删除 FCStd/两页DXF/SVG 与缓存（重新 apply 即可再生成）"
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
