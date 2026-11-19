#!/usr/bin/env bash
# 主演示脚本：apply（装配摆放）→ observe（配合断言）→ clean（清理生成物）
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "装配建模：4 零件 Placement 摆放 + solve -> caster.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "配合断言：容器/同轴/覆盖/无干涉/孔轴配合"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（caster_gui.FCStd 是手装成果，保留）"
    rm -f caster.FCStd caster.*.FCBak
    rm -rf __pycache__
    echo "已删除 caster.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
