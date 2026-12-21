#!/bin/sh
# Differential test: the same sources through the CROSS GCC 16.2 (running on the host) and the
# NATIVE GCC 16.2 in the image (running under volamos). They are the same release (AmigaPorts
# 16.2-rc28), so with the same options the assembly must be identical, and the programs built
# from them must behave identically when run. A difference means a regression in either the
# compiler build or volamos.
#
#   tests/differential.sh IMAGE CROSS_GCC       e.g.  native:dev /opt/m68k-amigaos-gcc-16.2/bin/m68k-amigaos-gcc
#
# Needs docker. The sources are in tests/differential/.

IMAGE=${1:?usage: differential.sh IMAGE CROSS_GCC}
CROSS=${2:?usage: differential.sh IMAGE CROSS_GCC}
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/native-diff.XXXXXX") || exit 2
trap 'rm -rf "$tmp"' EXIT INT TERM
cp "$here"/differential/*.c "$tmp/"
pass=0; fail=0

nat() { docker run --rm --user "$(id -u):$(id -g)" -v "$tmp:/work" -e HOME=/tmp "$IMAGE" "$@"; }
check() { # check NAME EXPECTED ACTUAL
    if [ "$2" = "$3" ]; then pass=$((pass + 1)); echo "ok   $1"
    else fail=$((fail + 1)); echo "FAIL $1"; fi
}

for flags in "-O2 -m68020" "-O0 -m68000" "-Os -m68000" "-O2 -m68040 -mhard-float"; do
    tag=$(echo "$flags" | tr -c 'a-zA-Z0-9\n' '_')
    for src in hello tree maths; do
        # -g0 and no output name in the code: the assembly is then comparable byte for byte
        $CROSS -noixemul $flags -g0 -S "$tmp/$src.c" -o "$tmp/$src.$tag.cross.s" 2>"$tmp/cross.err"
        nat gcc-16.2 -noixemul $flags -g0 -S "$src.c" -o "$src.$tag.nat.s" 2>"$tmp/nat.err"
        if cmp -s "$tmp/$src.$tag.cross.s" "$tmp/$src.$tag.nat.s" && [ -s "$tmp/$src.$tag.nat.s" ]; then
            check "assembly identical: $src [$flags]" 1 1
        else
            check "assembly identical: $src [$flags]" 1 0
            diff "$tmp/$src.$tag.cross.s" "$tmp/$src.$tag.nat.s" 2>&1 | head -6
        fi
    done
done

# Run what each builds (soft-float, 68000 and 68020) and compare output and exit code.
for cpu in 68000 68020; do
    flags="-O2"; [ "$cpu" = 68020 ] && flags="-O2 -m68020"
    for src in hello tree maths; do
        $CROSS -noixemul $flags -g0 "$tmp/$src.c" -o "$tmp/$src.cross" 2>/dev/null
        nat gcc-16.2 -noixemul $flags -g0 "$src.c" -o "$src.nat" 2>/dev/null
        a=$(nat volamos --cpu $cpu "$src.cross" 2>&1; echo "rc=$?")
        b=$(nat volamos --cpu $cpu "$src.nat" 2>&1; echo "rc=$?")
        if [ "$a" = "$b" ] && [ -n "$a" ]; then check "same behaviour: $src on $cpu: $(echo "$a" | head -1)" 1 1
        else check "same behaviour: $src on $cpu" 1 0; echo "  cross: $a"; echo "  nat:   $b"; fi
    done
done

echo; echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
