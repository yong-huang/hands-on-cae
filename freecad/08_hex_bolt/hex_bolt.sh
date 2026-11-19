#!/usr/bin/env bash
# 主演示脚本：apply（六角头+螺纹段+倒角）→ observe（验收断言）→ clean（清理生成物）
# GUI 线手建的 hex_bolt_gui.FCStd 是人工成果，clean 不删它。
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "螺栓建模：六角头+V环槽螺纹段(4圈)+倒角 -> hex_bolt.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：特征树/解析体积/对边距/螺纹移除/圈数一致/对边距驱动"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（hex_bolt_gui.FCStd 是手建成果，保留）"
    rm -f hex_bolt.FCStd hex_bolt.*.FCBak
    rm -rf __pycache__
    echo "已删除 hex_bolt.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
