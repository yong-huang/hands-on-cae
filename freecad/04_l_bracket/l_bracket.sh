#!/usr/bin/env bash
# 主演示脚本：apply（特征树建模）→ observe（验收断言）→ clean（清理生成物）
# GUI 线手建的 l_bracket_gui.FCStd 是人工成果，clean 不删它。
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "特征树建模：双Pad+Pocket+Hole+Chamfer 九节点 -> l_bracket.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：特征树/解析体积/Hole参数/圆柱面/长度驱动/圆角驱动"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（l_bracket_gui.FCStd 是手建成果，保留）"
    rm -f l_bracket.FCStd l_bracket.*.FCBak
    rm -rf __pycache__
    echo "已删除 l_bracket.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
