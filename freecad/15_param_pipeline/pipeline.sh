#!/usr/bin/env bash
# 🏁 收口流水线：一条命令重建三件 + 断言矩阵 + manifest 交付
set -euo pipefail
cd "$(dirname "$0")"

FREECADCMD="${FREECADCMD:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}"
[ -x "$FREECADCMD" ] || { echo "找不到 freecadcmd：FREECADCMD=/路径/到/freecadcmd 覆盖后重试" >&2; exit 1; }

step() { echo; echo "=====> [$1] $2"; }

do_build() {
    step "build" "params.json 驱动重建：角码/法兰/轴 -> 3×FCStd+STEP+manifest.json"
    "$FREECADCMD" build.py
}

do_verify() {
    step "verify" "断言矩阵：manifest/解析三件/参数变化方向/STEP 回读"
    "$FREECADCMD" verify.py
}

do_clean() {
    step "clean" "清理流水线生成物（params.json 保留）"
    rm -f bracket.FCStd flange.FCStd shaft.FCStd bracket.step flange.step shaft.step manifest.json
    rm -rf __pycache__
    echo "已清理三件交付物与 manifest（重新 build 即可再生成）"
}

main() {
    local target="${1:-all}"
    case "${target}" in
        build)  do_build ;;
        verify) do_verify ;;
        clean)  do_clean ;;
        all)    do_build; do_verify ;;
        *) echo "可用: build | verify | clean | all" >&2; exit 1 ;;
    esac
}

main "$@"
