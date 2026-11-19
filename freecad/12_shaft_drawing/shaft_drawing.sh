#!/usr/bin/env bash
# 主演示脚本：apply（建图+DXF）→ observe（断言）→ clean（清理生成物，DXF 与 FCStd 均为生成物）
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "工程图：Page+投影组+剖视+尺寸 -> shaft_drawing.FCStd + shaft.dxf"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：视图数/剖视/尺寸/DXF 图元/模板"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（shaft_drawing_gui.FCStd 是手绘成果，保留）"
    rm -f shaft_drawing.FCStd shaft.dxf shaft_drawing.*.FCBak
    rm -rf __pycache__
    echo "已删除 shaft_drawing.FCStd/shaft.dxf 与备份/缓存（重新 apply 即可再生成）"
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
