#!/usr/bin/env bash
# 主演示脚本：apply（编程建完全约束草图）→ observe（验收断言）→ clean（清理生成物）
# GUI 线手建的 gasket_gui.FCStd 是人工成果，clean 不删它。
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "编程建草图：6 圆 + 16 约束吃光 18 自由度 -> gasket_script.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：完全约束/无冗余/几何完整/尺寸驱动（GUI 文件存在则一并检查）"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（gasket_gui.FCStd 是手建成果，保留）"
    rm -f gasket_script.FCStd gasket_script.*.FCBak
    rm -rf __pycache__
    echo "已删除 gasket_script.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
