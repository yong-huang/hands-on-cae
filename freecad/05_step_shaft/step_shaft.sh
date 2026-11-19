#!/usr/bin/env bash
# 主演示脚本：apply（旋转成形+槽+键槽+倒角）→ observe（验收断言）→ clean（清理生成物）
# GUI 线手建的 step_shaft_gui.FCStd 是人工成果，clean 不删它。
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "旋转成形建模：Revolution+Groove+键槽Pocket+Chamfer -> step_shaft.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：特征树/解析体积/质心/圆柱面/长度驱动+TopoNaming恢复/半径驱动"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（step_shaft_gui.FCStd 是手建成果，保留）"
    rm -f step_shaft.FCStd step_shaft.*.FCBak
    rm -rf __pycache__
    echo "已删除 step_shaft.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
