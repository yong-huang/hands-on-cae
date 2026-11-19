#!/usr/bin/env bash
# 主演示脚本：apply（铰链三零件）→ observe（三状态运动学断言）→ clean（清理生成物）
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "铰链建模：两叶+销（0° 合位落盘）-> hinge_closed.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "三状态断言：合位/90°开位/爆炸位/销孔配合"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（hinge_gui.FCStd 是手装成果，保留）"
    rm -f hinge_closed.FCStd hinge_closed.*.FCBak
    rm -rf __pycache__
    echo "已删除 hinge_closed.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
