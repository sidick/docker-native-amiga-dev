#!/bin/sh
# Smoke test for the image: every bundled part compiles and runs a hello
# world, the version selector and path translation behave, and exit codes
# pass through.
#
#   tests/smoke.sh [IMAGE]        (default native:dev)
#   SMOKE_PRIVATE=1 tests/smoke.sh native:private   expects "not redistributable"
#                                 and also tests vbcc and SAS/C if present
#
# Needs docker. Works in a temporary directory that is mounted at /work.

IMAGE=${1:-native:dev}
tmp=$(mktemp -d "${TMPDIR:-/tmp}/native-smoke.XXXXXX") || exit 2
trap 'rm -rf "$tmp"' EXIT INT TERM
mkdir -p "$tmp/sub"
fail=0
pass=0

run() { # run IMAGE command in /work
    docker run --rm --user "$(id -u):$(id -g)" -v "$tmp:/work" -e HOME=/tmp -e AMIGA_TIMEOUT=${SMOKE_TIMEOUT:-120} "$@"
}
runin() { # runin DIR ARGS...: the same, starting in DIR (relative to /work)
    d=$1; shift
    docker run --rm --user "$(id -u):$(id -g)" -w "/work/$d" -v "$tmp:/work" -e HOME=/tmp "$@"
}
amiga() { run "$IMAGE" volamos "$@"; }
has() { run "$IMAGE" sh -c "command -v $1" >/dev/null 2>&1; }  # is a command in the image?

check() { # check NAME EXPECTED ACTUAL
    if [ "$2" = "$3" ]; then
        pass=$((pass + 1)); echo "ok   $1"
    else
        fail=$((fail + 1)); echo "FAIL $1: expected '$2', got '$3'"
    fi
}

printf '#include <stdio.h>\nint main(void){printf("hello from C\\n");return 0;}\n' > "$tmp/hello.c"
printf 'PROC main()\n  WriteF('"'"'hello from E\\n'"'"')\nENDPROC\n' > "$tmp/hello.e"
printf 'MODULE hello;\nFROM InOut IMPORT WriteString, WriteLn;\nBEGIN\n  WriteString("hello from M2"); WriteLn;\nEND hello.\n' > "$tmp/hello.mod"
printf '\tsection code,code\nstart:\n\tmoveq\t#0,d0\n\trts\n' > "$tmp/t.s"

# --- the listing command and labels
if [ "${SMOKE_PRIVATE:-}" = 1 ]; then want=no; line="Redistributable: NO (contains fetched or provided parts)"
else want=yes; line="Redistributable: yes"; fi
out=$(run "$IMAGE" native-parts | sed -n 2p)
check "native-parts says: $line" "$line" "$out"
lab=$(docker inspect "$IMAGE" --format '{{index .Config.Labels "amiga.native.redistributable"}}')
check "label redistributable=$want" "$want" "$lab"

# --- GCC (default 16.2): compile, link, run
run "$IMAGE" gcc -O1 hello.c -o hello_c >/dev/null 2>&1
check "gcc compiles" 0 $?
check "gcc result runs" "hello from C" "$(amiga hello_c 2>&1)"
run "$IMAGE" gcc-16.2 -O1 hello.c -o hello_c2 >/dev/null 2>&1
check "gcc-16.2 (versioned name) compiles" 0 $?
run "$IMAGE" m68k-amigaos-gcc -O1 hello.c -o hello_c3 >/dev/null 2>&1
check "m68k-amigaos-gcc compiles" 0 $?

# --- version selector
run -e AMIGA_GCC=99 "$IMAGE" gcc hello.c -o x >/dev/null 2>&1
check "unknown AMIGA_GCC fails with 127" 127 $?
run -e AMIGA_GCC=16.2 "$IMAGE" gcc -O1 hello.c -o hello_c4 >/dev/null 2>&1
check "AMIGA_GCC=16.2 selects 16.2" 0 $?

# --- path translation and working directory
cp "$tmp/hello.c" "$tmp/sub/inner.c"
runin sub "$IMAGE" gcc -O1 inner.c -o inner >/dev/null 2>&1
check "compile from a subdirectory" 0 $?
runin sub "$IMAGE" gcc -O1 ../hello.c -o ../up >/dev/null 2>&1
check "../ arguments are translated" 0 $?
[ -f "$tmp/up" ]; check "../ output landed one level up" 0 $?
run "$IMAGE" gcc -O1 /work/hello.c -o abs >/dev/null 2>&1
check "absolute /work path is translated" 0 $?
[ -f "$tmp/abs" ]; check "absolute path output exists" 0 $?

# --- exit codes
printf 'int main(void){ return undefined_name; }\n' > "$tmp/bad.c"
run "$IMAGE" gcc bad.c -o bad >/dev/null 2>&1
rc=$?
[ "$rc" -ne 0 ]; check "compile error gives a non-zero exit code" 0 $?

# --- ownership
owner=$(ls -ln "$tmp/hello_c" | awk '{print $3}')
check "output is owned by the invoking user" "$(id -u)" "$owner"

# --- .uaem sidecars (only when this image's volamos can suppress them)
if run "$IMAGE" test -e /opt/amiga/shared/has-no-sidecars; then
    n=$(find "$tmp" -name '*.uaem' | wc -l | tr -d ' ')
    check "no .uaem sidecar files in the work directory" 0 "$n"
    run -e AMIGA_SIDECARS=keep "$IMAGE" gcc -O1 hello.c -o hello_keep >/dev/null 2>&1
    [ -e "$tmp/hello_keep.uaem" ]; check "AMIGA_SIDECARS=keep brings them back" 0 $?
else
    echo "skip sidecar checks: this image's volamos has no --no-sidecars"
fi

# --- E-VO
run "$IMAGE" evo hello >/dev/null 2>&1
check "evo compiles" 0 $?
check "evo result runs" "hello from E" "$(amiga hello 2>&1)"

# --- DICE
run "$IMAGE" dcc hello.c -o hello_dice >/dev/null 2>&1
check "dcc compiles" 0 $?
check "dcc result runs" "hello from C" "$(amiga hello_dice 2>&1)"

# --- M2AMIGA
run "$IMAGE" m2c hello.mod >/dev/null 2>&1
check "m2c compiles" 0 $?
run "$IMAGE" m2l hello >/dev/null 2>&1
check "m2l links" 0 $?
check "m2 result runs" "hello from M2" "$(amiga hello 2>&1 | tr -d '\033' | head -1)"

# --- PhxAss
run "$IMAGE" phxass t.s TO t.o NOEXE >/dev/null 2>&1
check "phxass assembles" 0 $?
[ -s "$tmp/t.o" ]; check "phxass wrote an object" 0 $?

# --- Amiga E (EC) without modules
run "$IMAGE" ec hello >/dev/null 2>&1
check "ec compiles" 0 $?
check "ec result runs" "hello from E" "$(amiga hello 2>&1)"

# --- Free Pascal
printf 'program hello;\nbegin\n  writeln('"'"'hello from FPC'"'"');\nend.\n' > "$tmp/hellop.pas"
run "$IMAGE" ppc68k hellop.pas >/dev/null 2>&1
check "ppc68k compiles, assembles and links" 0 $?
check "ppc68k result runs on a 68020" "hello from FPC" "$(run "$IMAGE" volamos --cpu 68020 hellop 2>&1)"

# --- C++, a static library, and the NDK headers that ship with GCC 16.2
printf '#include <cstdio>\nstruct P { int x; P(int v):x(v){} int twice() const { return 2*x; } };\nint main(){ P p(21); std::printf("c++ says %%d\\n", p.twice()); return 0; }\n' > "$tmp/hello.cpp"
run "$IMAGE" g++ -O1 hello.cpp -o hello_cpp >/dev/null 2>&1
check "g++ compiles" 0 $?
check "g++ result runs" "c++ says 42" "$(amiga hello_cpp 2>&1)"
printf 'int add(int a,int b){return a+b;}\n' > "$tmp/add.c"
printf 'int add(int,int);\n#include <stdio.h>\nint main(void){printf("add=%%d\\n",add(2,3));return 0;}\n' > "$tmp/useadd.c"
run "$IMAGE" gcc -O1 -c add.c -o add.o >/dev/null 2>&1 \
    && run "$IMAGE" m68k-amigaos-ar rcs libadd.a add.o >/dev/null 2>&1 \
    && run "$IMAGE" gcc -O1 useadd.c -L. -ladd -o useadd >/dev/null 2>&1
check "ar builds a static library that gcc links" 0 $?
check "program linked against it runs" "add=5" "$(amiga useadd 2>&1)"
printf '#include <exec/types.h>\n#include <proto/exec.h>\nint main(void){ struct ExecBase *e = SysBase; return e ? 0 : 1; }\n' > "$tmp/ndk.c"
run "$IMAGE" gcc -O1 ndk.c -o ndk >/dev/null 2>&1
check "NDK headers (<proto/exec.h>) compile" 0 $?
amiga ndk >/dev/null 2>&1
check "NDK program runs" 0 $?

# --- the shared SDK tree, used here by GCC 6.5 (which has none of its own)
if has gcc-6.5 && run "$IMAGE" test -d /opt/amiga/sdk/m68k-amigaos/include; then
    cat > "$tmp/sdkall.sh" <<'SH'
ok=0; bad=0; : > /work/sdk-failed.txt
for h in /opt/amiga/sdk/m68k-amigaos/include/proto/*.h; do
    n=$(basename "$h")
    printf '#include <exec/types.h>\n#include <utility/tagitem.h>\n#include <proto/%s>\nint main(void){return 0;}\n' "$n" > t.c
    if gcc-6.5 -noixemul -fsyntax-only t.c >/dev/null 2>&1; then ok=$((ok+1)); else bad=$((bad+1)); echo "$n" >> /work/sdk-failed.txt; fi
done
echo "$ok $bad"
SH
    res=$(run "$IMAGE" sh /work/sdkall.sh 2>/dev/null | tail -1)
    set -- $res
    [ "${1:-0}" -ge 20 ] && [ "${2:-1}" -eq 0 ]; check "GCC 6.5 compiles every SDK proto header in the shared tree (>= 20, none failing)" 0 $?
    echo "     shared-tree proto headers: ${1:-?} compile, ${2:-?} fail ($(tr '\n' ' ' < "$tmp/sdk-failed.txt" 2>/dev/null))"
    printf '#include <exec/types.h>\n#include <proto/exec.h>\n#include <libraries/reqtools.h>\n#include <proto/reqtools.h>\nstruct Library *ReqToolsBase;\nint main(void){ReqToolsBase=OpenLibrary("reqtools.library",38); if(ReqToolsBase) CloseLibrary(ReqToolsBase); return 0;}\n' > "$tmp/rq.c"
    run -e AMIGA_GCC=6.5 "$IMAGE" gcc -noixemul -O1 rq.c -o rq >/dev/null 2>&1
    check "GCC 6.5 builds a ReqTools program with the shared SDK tree" 0 $?
    printf '#include <exec/types.h>\n#include <libraries/mui.h>\n#include <proto/muimaster.h>\nstruct Library *MUIMasterBase;\nint main(void){MUIMasterBase=OpenLibrary("muimaster.library",19); if(MUIMasterBase) CloseLibrary(MUIMasterBase); return 0;}\n' > "$tmp/mui.c"
    run -e AMIGA_GCC=6.5 "$IMAGE" gcc -noixemul -O1 mui.c -o mui -lmui >/dev/null 2>&1
    check "GCC 6.5 builds and links a MUI program with the shared SDK tree" 0 $?
fi

# --- GNU make drives the wrappers
mkdir -p "$tmp/mk" && cp "$tmp/hello.c" "$tmp/mk/hello.c"
printf 'all: hello_mk\nhello_mk: hello.c\n\tgcc -O1 hello.c -o hello_mk\n' > "$tmp/mk/Makefile"
runin mk "$IMAGE" make >/dev/null 2>&1
check "make runs a Makefile that calls gcc" 0 $?
check "make-built program runs" "hello from C" "$(runin mk "$IMAGE" volamos hello_mk 2>&1)"

# --- GCC 2.95 through the version selector
run -e AMIGA_GCC=2.95 "$IMAGE" gcc -noixemul -O1 hello.c -o hello295 >/dev/null 2>&1
check "gcc 2.95 (AMIGA_GCC=2.95, -noixemul) compiles" 0 $?
check "gcc 2.95 result runs" "hello from C" "$(run "$IMAGE" volamos --cpu 68020 hello295 2>&1)"
run "$IMAGE" gcc-2.95 -O1 hello.c -o hello295x >/dev/null 2>&1
check "gcc-2.95 (default ixemul) compiles" 0 $?
check "gcc 2.95 ixemul result runs with ixemul.library" "hello from C" \
    "$(run "$IMAGE" volamos --cpu 68020 --libs-dir /opt/amiga/gcc-2.95/ADE/Sys/Libs hello295x 2>&1)"
sel=$(run -e AMIGA_VERBOSE=1 -e AMIGA_GCC=2.95 "$IMAGE" gcc --version 2>&1 | head -1)
case $sel in *2.95*) check "AMIGA_GCC=2.95 really runs 2.95" ok ok ;;
             *) check "AMIGA_GCC=2.95 really runs 2.95" "2.95" "$sel" ;; esac
def=$(run "$IMAGE" gcc --version 2>&1 | head -1)
case $def in *16.2*) check "default gcc is 16.2" ok ok ;; *) check "default gcc is 16.2" "16.2" "$def" ;; esac

# --- the shared image must not carry the vasm fork (an optional part instead)
if [ "${SMOKE_PRIVATE:-}" != 1 ]; then
    # Free Pascal carries its own, older vasm (original licence, with LICENSE files).
    n=$(run "$IMAGE" sh -c 'find /opt/amiga/gcc-16.2 -name "vasm*" -o -name vobjdump | wc -l' | tr -d ' ')
    check "the GCC part carries no vasm or vobjdump (the fork is an optional part)" 0 "$n"
    run "$IMAGE" sh -c 'command -v vasmm68k_mot' >/dev/null 2>&1
    [ $? -ne 0 ]; check "no vasmm68k_mot command on PATH" 0 $?
fi

# --- parallel invocations do not collide on temporary files
for i in 1 2 3 4; do
    printf '#include <stdio.h>\nint main(void){printf("par %d\\n");return 0;}\n' "$i" > "$tmp/par$i.c"
done
for i in 1 2 3 4; do
    run "$IMAGE" gcc -O1 "par$i.c" -o "par$i" >/dev/null 2>&1 &
done
wait
ok=0; for i in 1 2 3 4; do [ "$(amiga "par$i" 2>&1)" = "par $i" ] && ok=$((ok + 1)); done
check "4 parallel gcc runs all produce a working program" 4 "$ok"

# --- a runaway tool is stopped by AMIGA_TIMEOUT (m2c spins on a missing file)
run -e AMIGA_TIMEOUT=5 "$IMAGE" m2c nosuchfile.mod >/dev/null 2>&1
check "AMIGA_TIMEOUT stops a runaway tool with 97" 97 $?

# --- optional parts, only when the image has them
has() { run "$IMAGE" sh -c "command -v $1" >/dev/null 2>&1; }
if has vc; then
    run "$IMAGE" vc hello.c -o hello_vc >/dev/null 2>&1
    check "vc compiles (clean-room Delete on the path)" 0 $?
    check "vc result runs" "hello from C" "$(amiga hello_vc 2>&1)"
    out=$(run "$IMAGE" vc hello.c -o hello_vc2 2>&1)
    case $out in *failed*) check "vc reports no failed temp-file deletes" "" "$out" ;;
                 *) check "vc reports no failed temp-file deletes" "" "" ;; esac
fi
if run "$IMAGE" test -d /opt/amiga/ec-modules; then
    printf 'MODULE '"'"'dos/dos'"'"'\nPROC main()\n  WriteF('"'"'sum \\d\\n'"'"',Mul(6,7))\nENDPROC\n' > "$tmp/mod.e"
    run "$IMAGE" ec mod >/dev/null 2>&1
    check "ec compiles a program that imports a module" 0 $?
    check "module program runs" "sum 42" "$(amiga mod 2>&1)"
fi
# GCC 6.5 is bundled (built from source), so this runs on every image
if has gcc-6.5; then
    run -e AMIGA_GCC=6.5 "$IMAGE" gcc -noixemul -O1 hello.c -o hello65 >/dev/null 2>&1
    check "gcc 6.5 compiles" 0 $?
    check "gcc 6.5 result runs" "hello from C" "$(amiga hello65 2>&1)"
fi
if has bas; then
    printf 'PRINT "hello from ACE"\nEND\n' > "$tmp/aceh.b"
    run "$IMAGE" bas aceh >/dev/null 2>&1
    check "bas (ACE BASIC) compiles, assembles and links" 0 $?
    # ACE's default runtime is 68020 code (OPTION 2- selects the 68000 libraries)
    out=$(run "$IMAGE" volamos --cpu 68020 aceh 2>&1 | LC_ALL=C tr -d '\033\233')
    case $out in *"hello from ACE"*) check "ACE result runs" ok ok ;; *) check "ACE result runs" "hello from ACE" "$out" ;; esac
    run "$IMAGE" bas -S aceh >/dev/null 2>&1
    [ -s "$tmp/aceh.s" ]; check "bas -S writes the assembly" 0 $?
fi
if has a68k; then
    printf '\tsection code,code\nstart:\n\tmoveq\t#0,d0\n\trts\n\tEND\n' > "$tmp/t68.s"
    run "$IMAGE" a68k t68.s >/dev/null 2>&1
    check "a68k assembles" 0 $?
    [ -s "$tmp/t68.o" ]; check "a68k wrote an object" 0 $?
fi
if has vasmm68k_mot; then
    run "$IMAGE" vasmm68k_mot -Fhunk -o t_vasm.o t.s >/dev/null 2>&1
    check "vasmm68k_mot (the fork, --with vasm) assembles" 0 $?
    [ -s "$tmp/t_vasm.o" ]; check "vasmm68k_mot wrote an object" 0 $?
fi
if has vasmm68k_mot-vbcc; then
    run "$IMAGE" vasmm68k_mot-vbcc -Fhunk -o t_vasm2.o t.s >/dev/null 2>&1
    check "vasmm68k_mot-vbcc (the original, via vbcc) assembles" 0 $?
    run "$IMAGE" vlink -bamigahunk -o t_linked t_vasm2.o >/dev/null 2>&1
    check "vlink (via vbcc) links an object" 0 $?
fi
# vbcc and SAS/C use the shared SDK tree too (vbcc with NDK 3.2 from the GCC 16.2 package)
printf '#include <exec/types.h>\n#include <proto/exec.h>\n#include <libraries/reqtools.h>\n#include <proto/reqtools.h>\nstruct Library *ReqToolsBase;\nint main(void){ReqToolsBase=OpenLibrary("reqtools.library",38); if(ReqToolsBase) CloseLibrary(ReqToolsBase); return 0;}\n' > "$tmp/rq2.c"
if has vc; then
    run "$IMAGE" vc rq2.c -o rq_vbcc >/dev/null 2>&1
    check "vbcc builds a ReqTools program from the shared SDK tree" 0 $?
fi
if has sc; then
    run "$IMAGE" sc rq2.c LINK TO rq_sasc >/dev/null 2>&1
    check "SAS/C builds a ReqTools program from the shared SDK tree" 0 $?
fi
if has sc; then
    run "$IMAGE" sc hello.c LINK TO hello_sc >/dev/null 2>&1
    check "sc compiles" 0 $?
    check "sc result runs" "hello from C" "$(amiga hello_sc 2>&1)"
fi

echo
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
