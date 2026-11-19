#!/usr/bin/env bash
# 主演示脚本：apply（参数化建模生成 FCStd）→ observe（验收断言）→ clean（清理生成物）
# GUI 线的手工建模步骤不走本脚本，见 README Quick Start；本脚本只驱动 freecadcmd 无头线。
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_apply() {
    step "apply" "参数化建模：Part::Box×2 + MultiFuse -> corner_bracket.FCStd"
    "$FREECADCMD" build.py
}

do_observe() {
    step "observe" "验收断言：解析体积 / 包围盒 / 几何有效 / 参数联动（4 条全绿才算过）"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理脚本线生成物（源码与 README 保留）"
    rm -f corner_bracket.FCStd corner_bracket.*.FCBak   # FCBak 是 saveAs 覆盖旧文件时 FreeCAD 自动留的备份
    rm -rf __pycache__
    echo "已删除 corner_bracket.FCStd 与备份/缓存（freecadcmd 重新 apply 即可再生成）"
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
