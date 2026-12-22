#!/bin/sh
# Reproduce the IR and x86-64 excerpts in the implementation chapter.
set -eu
cd "$(dirname "$0")/.."
config=${LLVM_CONFIG:-$(command -v llvm-config-23 || echo llvm-config)}
bin=$("$config" --bindir)
out=build/examples
mkdir -p "$out"

example() {
    name=$1
    input=$2
    pipeline=$3
    "$bin/opt" -S -load-pass-plugin="build/$name.so" -passes="$pipeline,verify" \
        "$input" -o "$out/$name.ll"
    case "$pipeline" in
        inline-v*)
            mv "$out/$name.ll" "$out/$name.calls.ll"
            "$bin/opt" -S -passes='always-inline,function(instcombine),verify' \
                "$out/$name.calls.ll" -o "$out/$name.ll"
            ;;
    esac
    "$bin/llc" -mtriple=x86_64-pc-linux-gnu -O3 -x86-asm-syntax=intel \
        "$out/$name.ll" -o "$out/$name.s"
}

example ErrorHeuristic tests/ir/checks.ll error-names
example ParserInlineV1 tests/ir/parser-inline.ll inline-v1
example ParserInlineV2 tests/ir/parser-inline.ll inline-v2
example TransitionSplit tests/transition/check.ll transition-split
