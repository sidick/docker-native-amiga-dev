# Phase 0 survey: toolchains under volamos

Environment: macOS, Docker 29.8.0. Earlier trials used the installed volamos 0.25.0 (`~/.cargo/bin/volamos`). Trials marked 0.27.0 used a release build of the repo (`~/src/volamos/target/release/volamos`, not installed). **Use 0.27.0 or newer**: two failures below reproduce on 0.25.0 and are fixed on main.
Started 21 Dec 2026.

## Results

| Toolchain | volamos | CPU/FPU | Stack used | Hello/assemble | OS includes | Multi-file | Notes |
|---|---|---|---|---|---|---|---|
| PhxAss 4.40 | 0.25.0 | 68000, no FPU | 80 of 65536 bytes | Pass | not tried | not tried | See below |
| SAS/C 6.58 | 0.25.0 | not recorded | not recorded | Known to compile real C (volamos's own corpus) | | | Re-run and record in this survey |
| bebbo native GCC 6.5.0b (Aminet 20261201) | 0.25.0 | `--cpu 68020`, no FPU | 4,628 of 2 MB (driver only) | Pass: `gcc -noixemul -O1 hello.c` compiles and links in about 1 s; the 7,772-byte result prints `hello`, exit 0 | stdio only so far | not tried | See below |
| E-VO 3.10.0 (30 Nov 2026) | 0.25.0 | 68000, no FPU | 312 of 65536 bytes | Pass: `EVO hello` compiles and links in well under a second; the 876-byte result prints `hello`, exit 0 | `MODULE 'dos/dos'` loads from `EMODULES:` | not tried | See below |
| DICE 3.16 | 0.27.0 (fails on 0.25.0) | 68000 | not re-measured | Pass with `dcc -3.1`: 6,060-byte executable prints `hello`, exit 0. Without `-3.1` the link fails (`dlib:amigas.lib` missing) | stdio only | not tried | See below |
| native GCC 16.2-rc28 | 0.27.0 (fails on 0.25.0) | `--cpu 68040` (or `68060 --fpsp`); not 68020+FPU | not measured | Pass: `gcc -noixemul -O1 hello.c` compiles, assembles and links in 1.7 s; the 7,020-byte result prints `hello` on `--cpu 68000`, exit 0 | not tried beyond stdio | not tried | See below |
| Amiga E 3.3a (`ec33a.lha`, EC) | 0.27.0 | 68000, no FPU | 312 of 65536 bytes | Pass: `EC hello` compiles and links; the 676-byte result prints `hello from EC`, exit 0 | modules not tried (see notes) | not tried | See below |
| ACE 3.0.1 | 0.27.0 + PRs #676, #677 (unmerged) | `yap` needs 68020+ | `ace` 380 of 65536 | **Pass with the two PRs**: `yap`, `ace`, `vasm`, `vlink` run by hand; the 28,872-byte result prints `hello from ACE`, exit 0. Plain 0.27.0 fails (`ace` sees no arguments) | not reached | not tried | See below |
| A68k 2.71 | 0.27.0 | 68000 | 1,076 of 65536 bytes | Pass: assembles `moveq #0,d0; rts` to a 36-byte hunk object (`7000 4e75`) | n/a | not tried | See below |
| Free Pascal 3.2.2 | 0.27.0 | `--cpu 68020`; fails on 68000 | not measured | Pass: `ppc68k -Tamiga -Avasm` compiles, assembles (vasm) and links (vlink) `hello.pas` in 3.2 s; the 25,764-byte result prints `hello from FPC` | RTL units only | not tried | See below |
| GCC 2.95.3 (ADE) | 0.27.0 | `--cpu 68020` | not measured | Pass in **both** modes: `-noixemul` (24,276-byte result) and default ixemul (17,280 bytes, running against the real `ixemul.library` loaded from `--libs-dir`); both print `hello` | stdio only | not tried | See below |
| M2AMIGA 4.4d (Modula-2) | 0.27.0 | 68000 (compiler `68000, 4.4d`); output runs on 68000 | `m2c` 5,420 of 63,488 | Pass: `m2c hello.mod` then `m2l hello` gives an 8,928-byte executable printing `hello from M2AMIGA` on 68000 and 68020 | `InOut` from `sym/` | not tried | See below |
| vbcc 0.9h (68k AmigaOS archives) | 0.27.0 | 68000 (runs on 68000 and 68020) | not measured | Pass: `vc +aos68k hello.c -o hello` compiles, assembles and links to a 3,560-byte executable that prints `hello` | stdio only | not tried | See below |

## PhxAss notes

- Command: `volamos -V WORK:<dir> --cwd WORK: PhxAss/PhxAss t.s TO out.o`
- By default PhxAss writes a linked **executable** named after `TO` with `.o` stripped (`out`). An object file (`out.o`) needs `NOEXE`. A wrapper or recipe must pass `NOEXE` when an object is wanted.
- volamos writes a `.uaem` sidecar (protection bits) next to each created file, for example `out.o.uaem`. Project directories will collect these. Decide whether the wrapper hides them (`.gitignore` entry, or clean-up after the run).
- One unexplained result: a loop of five argument variants (`TO=out.o`, `FROM t.s TO out.o`, `NOEXE`, `OPT o`, `TO WORK:out.o`) returned exit 20 with no output file, but the same commands run singly later returned 0. The loop deleted files between runs; the cause is not yet found. Re-test before relying on exit codes.

## bebbo native GCC 6.5.0b notes

- Command: `volamos --cpu 68020 --ram 64M --stack 2M -V GCC:<pkg>/GCC -V C:<pkg>/C -V WORK:<dir> --cwd WORK: <pkg>/C/gcc -noixemul hello.c -o hello`. The package needs a `GCC:` volume (its driver finds `cc1`, `as`, `ld` through it) and ran with no other configuration.
- `-S` output is real GCC assembly, so `cc1` ran as a sub-program of the driver. Sub-program launching works here.
- The 4.6 KB stack figure is for the driver process only; per-pass stacks were not measured. The package's own executables switch to a 2 MB stack themselves.
- `--ram 64M` was used because the README says `cc1` loads as one 15 MB block; the minimum RAM that works was not tested.
- Download: aminet.net returned a silent 131,072-byte truncation, then a 502. The FAU mirror (`ftp.fau.de/aminet`) gave the full 47,066,233 bytes with SHA-256 `d4d6ccd5…113b`, matching the earlier agent's value. A fetch step needs size and hash checks and a mirror list.
- Not tried: OS includes, a multi-file build, C++, optimisation levels, timing against the cross compiler.

## AmigaPorts native GCC 16.2-rc28 notes (21 Dec 2026)

- Download: GitHub release asset, 113,709,153 bytes, SHA-256 `dd5394c6…d719`, matches GitHub's digest. 7zz reports two data errors (`libnix/lib/libsocket.a`, `libm020/libsocket.a`); not yet re-checked with `lha`.
- Contents: native 68k hunk binaries (`bin/gcc`, `ld`, `vasmm68k_mot`, `vobjdump`, `fd2sfd`, `mkstub`; `libexec/gcc/m68k-amigaos/16/cc1`, 29.7 MB). It includes the NDK (`m68k-amigaos/ndk`, `ndk-include`, `ndk13-include`) and vasm, so the NDK and vasm redistribution questions apply to this package too. No vbcc or vlink binary and no licence or COPYING file found in it.
- `bin/gcc --version` prints `gcc (AmigaDev 16.2-rc28) 16.2.1b`, but **only with an FPU**: plain `--cpu 68020` ends with Alert 0x00068881. It works on `--cpu 68020 --fpu`, 68040 and 68060.
- **Compiling fails.** `gcc -noixemul -O1 hello.c -o hello` exits 1 with no message and no output. The verbose log shows the driver does `LoadSeg` then `CreateNewProc` for `cc1`, waits, and stops.
- Running `cc1` directly:
  - `--cpu 68020 --fpu`: stops with `unexpected CPU stop at 0x003def06: FLine { opcode: 62012 }`. 0xF23C is an FPU instruction volamos does not handle on this model.
  - `--cpu 68060`: same F-line stop. `--fpsp` runs but prints nothing.
  - `--cpu 68040`: exits 0 in 0.07 s and prints nothing, not even for `--version`, so `cc1` is not really running.
- **Resolved (21 Dec, with `volamos-e3`; I re-ran it on 0.27.0).** The findings above were mostly my options, plus one real volamos bug:
  - The F-line at 0x3def06 is `F23C 5467`, `fdmuld #imm,fp0`. FDMUL and the other FS/FD-prefixed FPU ops exist only on the 68040/060. The binaries are built for a 68040 host, so `--cpu 68020 --fpu` correctly stops, as a real 68020+68882 would. Plain `--cpu 68020` alerting is also expected.
  - On 68060 the first stop is a 32-bit `mulu.l`/`divs.l` that the 060 leaves to its support package. Use `--cpu 68060 --fpsp`.
  - `cc1 --version` printing nothing is `cc1`'s own behaviour: it takes `-version`, which the driver passes.
  - The silent exit 1 from the driver on 68040 was a **real volamos bug in 0.25.0**, fixed by 0.27.0. The cause was not bisected; volamos-e3 suspects the child-launch work (#617, #619, #620, #636).
- Working command (0.27.0): `volamos --cpu 68040 --ram 256M --stack 3M -V GCC:<pkg> -V WORK:<dir> --cwd WORK: <pkg>/bin/gcc -noixemul -O1 hello.c -o hello`. The driver generates 68000 code by default, so the output runs on `--cpu 68000`.
- Consequence for the image: the native GCC 16.2 needs a **68040 or 68060** to run, which is stricter than the proposal's CPU/FPU note assumed. The toolchain's `.volamos` must set `CPU=68040` and a large stack.
- Differential test against the cross GCC 16.2 can now start.

## E-VO notes

- Command: `volamos -V EVO:<pkg> -V WORK:<dir> -a EMODULES:EVO:Modules --cwd WORK: <pkg>/Bin/EVO hello`. It needs an `EMODULES:` assign; otherwise no configuration.
- The Aminet file fetched from the FAU mirror (`dev/e/evo.lha`, 712,368 bytes) has SHA-256 `e46a929e…056fdc`, which does **not** match the `29f0124a…` the licence agent reported. Either Aminet replaced the file or one of the two reads was wrong. Both report v3.10.0, dated 30 Nov 2026 in the banner. Re-check before pinning a checksum.
- `EVO ?` and plain `EVO` print the banner; a bad argument gives "bad args (try: EVO ?)".

## DICE 3.16 notes

- The archive's `abin` directory is DICE's `bin`. Setting `DCC:` to the package root fails with "Unable to find executable dcpp resident, via your path or in DCC:BIN!", so I added a `bin -> abin` symlink in the scratch copy. A recipe must do the same (or assign `DCC:` to a layout that has `bin`).
- Command: `volamos -V DCC:<pkg> -V WORK:<dir> -a DINCLUDE:DCC:include -a DLIB:DCC:dlib -a DTMP:WORK: -a DCCOPTS:DCC:config -a C:DCC:bin --cwd WORK: <pkg>/abin/dcc hello.c -o hello`.
- On 0.25.0 the run stopped with `unhandled library call: opcode 0xa000 at 0x00000400` after the preprocessor child finished. `volamos-e3` reproduced it, and it is gone on 0.27.0 (child return path; not bisected).
- On 0.27.0 the default link then fails with "Unable to find dlib:amigas.lib": that file is built from the NDK at DICE install time and is not in this archive (`dlib` holds only `amiga20*.lib` and `amiga31*.lib`). Pass a version flag: `dcc -3.1 hello.c -o hello` (or `-2.0`).
- Working command (0.27.0): `volamos -V DCC:<pkg> -V WORK:<dir> -a DINCLUDE:DCC:include -a DLIB:DCC:dlib -a DTMP:WORK: -a DCCOPTS:DCC:config -a C:DCC:bin --cwd WORK: <pkg>/abin/dcc -3.1 hello.c -o hello`. The failed open of `DCCOPTS` (IoErr 205) in the log is harmless.
- OS includes and libraries beyond stdio are untested.

## Amiga E 3.3a notes

- `ec33a.lha` (52,366 bytes, SHA-256 `0b5f0a43…913c`, matches the licence agent's value) holds only the `EC` binary and a readme. Command: `volamos -V WORK:<dir> --cwd WORK: <pkg>/EC hello`.
- Its readme says EC needs the distribution archive `amigae33a.lha` for the modules, and that archive's licence says it must be distributed as a whole with no partial distributions. So a useful Amiga E install (with `MODULE` support) may mean shipping the whole demo-compiler distribution. Check this before relying on "bundle". E-VO ships its own module set and is the safer E compiler to bundle.
- **Modules tested (21 Dec, 0.27.0).** `amigae33a.lha` (1,692,229 bytes, SHA-256 `d0b8bb93…faa7f4`, matches the licence agent's value) unpacks to `E_v3.3a/` with `Bin`, `Docs`, `README`, `Src.lha` and a **nested `Modules.lha`**. Unpacking that gives `Modules/` with 382 `.m` files. With `-a EMODULES:<Modules dir>` set, `EC` compiles a program with `MODULE 'dos/dos'`, and the result prints `dir ok 42`, exit 0. Without the assign, EC fails with "could not read module correctly".
- The fetch recipe therefore needs two unpack steps (outer lha, then `E_v3.3a/Modules.lha`) and must point `EMODULES:` at the inner `Modules` directory, not its parent. Recording the wrong parent gave the same error as a missing module.
- A program importing several modules failed with E compile errors from my own E code (nested object syntax), not volamos; not pursued. A multi-file build was not tried.

## ACE 3.0.1 notes

- `ace-basic.lha` (4,136,074 bytes, SHA-256 `31bdad79…7fab`) matches the licence agent's value.
- The `bas` driver is an AmigaDOS script that uses `rx` (ARexx), `ALIAS`, `SKIP` and `SET`, so it cannot run under volamos without a Shell and ARexx. The image needs its own wrapper that runs the four steps (`yap`, `ace`, `vasm`, `vlink`) as `bas` does. The exact commands are in `bin/bas` lines 101–158.
- Needed assigns: `ACE:` (package root), `ACElib:`, `ACEinclude:`, `ACEbmaps:`, `ACEsubmods:` and a `T:` directory **separate from the source directory** (I overwrote my source by mapping `T:` onto it).
- `yap` stops on a 68000 with an odd-address access at `0xd85a`; on `--cpu 68020` it works and wrote a correct output file. Its stdout also carried a few binary bytes, which I did not investigate.
- `vasm` and `vlink` start and read their arguments. They failed only because `ace` produced no `.s` file.
- **Cause found by `volamos-e3`:** `ace` is built with vbcc's startup, which writes a NUL one byte past the command-name BSTR. volamos allocated that BSTR at exactly name-length+1 bytes, so the NUL landed on the first byte of the command line (`hello` became `\0ello`) and the startup saw an empty line (`argc == 1`). `yap` has a different startup. This is a **volamos bug**, fixed in PR #676 (sidick/volamos, not yet merged; branch `fix/cli-commandname-room`). 0.27.0 has the bug. No guest-side workaround is known.
- **Second gap, still open:** with #676, `ace hello` parses its arguments and then stops at `intuition.library/AllocRemember (-396) is not implemented`. ACE cannot compile `hello.b` until that call exists. volamos-e3 has not started it; it is your decision.
- **Fixed by PR #677** (`AllocRemember`/`FreeRemember`, open, not merged). With #676 and #677 both applied (the debug build at `~/src/volamos/target/debug/volamos`, 09:01), the whole `bas` pipeline run by hand works on `--cpu 68020`: `yap` → `ace T:hello` (`hello.b compiled with no errors`, 1,249-byte `hello.s`) → `vasm -Fhunk` (178 bytes code, 15 data, 4 bss) → `vlink -bamigahunk … ACElib:startup.lib db.lib amiga.lib` → a 28,872-byte `hello` that prints `hello from ACE`, exit 0. `yap` and the program also emit stray bytes `9B 30 20 70` / `9B 20 70`; those are the console's cursor-off and cursor-on sequences (`CSI 0 p`, `CSI 1 p`), not corruption. A wrapper writing to a non-console should expect them.
- Status: ACE works on volamos once #676 and #677 are in a release; the installed 0.27.0 has neither. The 68020 requirement comes from `yap`; programs compiled with `OPTION 2-` link against the 68000 runtime libraries.

## Clean-room `Delete` (os-replacement-wip) notes

- Tried the repo's built `build/delete` (4,940 bytes) under volamos 0.27.0 on 21 Dec. As `C:Delete` for vbcc: the compile is clean (no `delete ... failed`), and the 68000 result prints `hello`.
- Direct tests: `tree/#?.dat` deletes only the match (rc 0); a missing file prints `No file to delete`, rc 5; a non-empty directory without `ALL` prints `Not Deleted: Directory not empty`, rc 20; `tree ALL` removed a three-level, 24-file tree bottom-up, rc 0; `quiet <file>` works.
- Not tested: `FORCE` on a delete-protected file, Ctrl-C mid-scan, very deep trees, how it interacts with the `.uaem` sidecar files, or the other commands in the repo.
- Status: vendored 21 Dec under MIT in `vendor/os-replacement-wip/` (see its `NOTICE.md`). The vendored `delete.c` builds with the cross GCC (`-noixemul -O2 -m68000 -Wall`, no warnings, 4,588 bytes) and the result passes the wildcard, non-empty-directory, `ALL` and not-found checks under volamos 0.27.0.

## AROS m68k `C:` commands (nightly 20261214) notes

- Source: SourceForge `nightly2/20261214/Binaries/AROS-20261214-amiga-m68k-boot-floppy.lha`, 778,113 bytes, SHA-256 `3019cc79…924a`. It holds `bootdisk-amiga-m68k.adf` (880 KB, OFS), a `LICENSE` file (the AROS Public License) and `ACKNOWLEDGEMENTS`. aros.org itself failed TLS verification from this machine and was not used.
- `xdftool … unpack` gives a `C:` with Assign, Avail, Copy, Date, **Delete** (5,444 bytes), Dir, Eval, List, MakeDir, Protect, Rename, Touch, Type, Version, Wait, Which and others.
- **Does not run under volamos 0.27.0.** `Delete` (and also Date, Version, Avail, List, Wait, tried on 68000/68020/68040) stops at once with `unexpected CPU stop at 0xbffd2bf4: program counter ran off the end of guest memory`, before any library call appears in the verbose log. So the AROS m68k command binaries are not usable here as they are; the cause (AROS startup code expecting something volamos does not provide) is undiagnosed. A candidate for the volamos session if you want it pursued.
- Consequence: no stopgap `Delete` from AROS. The clean-room `Delete` remains the plan.

## vbcc 0.9h notes

- Fetched, not shipped (see `phase-0.md`). The two Aminet archives (`vbcc_bin_amigaos68k.lha` SHA-256 `0a75cf9d…`, `vbcc_target_m68k-amiga.lha` `ec734d71…`) match the values the licence agent reported. They must be merged into one tree: `bin/` and `config/` from the first, the target's `config/` and `targets/` from the second.
- Command: `volamos --cpu 68020 --ram 128M --stack 1M -V VBCC:<root> -V WORK:<dir> -a VINCLUDEOS3:VBCC:targets/m68k-amigaos/include -a VLIBOS3:VBCC:targets/m68k-amigaos/lib -a C:VBCC:bin --path VBCC:bin --cwd WORK: <root>/bin/vc +aos68k hello.c -o hello`, with stdin from `/dev/null`. The driver starts `vbccm68k`, `vasmm68k_mot` and `vlink` as sub-programs.
- The config (`config/aos68k`) expects the assigns `vincludeos3:` and `vlibos3:` and uses the AmigaDOS **`delete`** command to remove temporary files. Without a `Delete` on the path the build still produces the executable but reports `delete quiet "T:t_0_0.asm" failed`. **The image needs a `Delete` command** (none is free to ship from Workbench; volamos has none; a small replacement or a built-in is required). With the local Workbench `Delete` available the run was clean. The same missing command may affect other tools that shell out to AmigaDOS.
- Output runs on a 68000. Not tried: the NDK headers, `-O2`, a multi-file build, `vc` for 68020/FPU targets, the profiler.

## M2AMIGA 4.4d notes

- Source: https://m2amiga.claudio.ch/ (open-sourced Nov 2000 by its authors and A+L AG). `binaries-4.4.zip`, 1,420,477 bytes, SHA-256 `1f4c3d38c406170705e9596f842d9a9bebbed205d45a60ebb175999a812722a8`. Licence: **MIT**, copyright 1987-2004 A+L AG; no restrictions beyond keeping the notice. Unsupported by A+L AG; contact m2amiga@claudio.ch.
- Layout needed: `M2:` = the unpacked `M2Amiga-4.4` directory (it holds `m2c`, `m2l`, `m2amiga.library`, `sym/`, `obj/`, `ref/`). **`M2:path` must exist**, a text file of project directories, one per line; I created it with the single line `M2:`. Without it the compiler fails with 5 errors ("Fehler") on the modules `Arts` and `InOut`. The program's own `--libs-dir` must point at the package so the real `m2amiga.library` loads (it loaded "from disk").
- Commands: `volamos --cpu 68020 -V M2:<pkg> -V WORK:<dir> --cwd WORK: --libs-dir <pkg> <pkg>/m2c hello.mod`, then the same with `<pkg>/m2l hello`. Both read their console on stdin: with stdin attached to a terminal or left open, `m2c` waited forever (a run hung until killed). Run with stdin from `/dev/null`.
- Messages and docs are mostly German (`fertig` = done, `Fehler gefunden` = errors found); the HTML docs are German. An error file `hello.modE` is a binary hunk-like file, not text.
- Output files: `hello.obj`, `hello.ref`, then `hello`. Not tried: multi-module projects, `m2make`, the debugger, rebuilding the 4.4 sources (needs an older M2AMIGA, or the `bootstrap-4.4.zip` the site offers).

## A68k 2.71 notes

- Command: `volamos -V WORK:<dir> --cwd WORK: <pkg>/A68k t.s`. The default output is `t.o` beside the source; no assigns needed.
- The source must end with `END`, otherwise A68k reports "END statement is missing", counts one error and writes no object (my first test file had none). A wrapper should not hide that message.
- Licence doubt remains (Anderson's 1985 notice on the source); proposed decision stays "fetch or drop".

## Free Pascal 3.2.2 notes

- The archive is an installer layout, not a usable tree. I built `FPC:bin/m68k-amiga/` (the compiler's own `fpc`, `fpc.cfg`, `ppc68k`, plus `vasmm68k_std` and `vlink` copied from `3rdParty/`) and `FPC:units/m68k-amiga` pointing at `common/units/m68k-amiga` (the RTL, 48 MB with all packages). A recipe has to do the same.
- Command: `volamos --cpu 68020 --ram 256M --stack 2M -V FPC:<root> -V WORK:<dir> -a C:FPC:bin/m68k-amiga --cwd WORK: <root>/bin/m68k-amiga/ppc68k -Tamiga -Avasm -Fu'FPC:units/m68k-amiga/*' hello.pas`. I ran `ppc68k` directly; the `fpc` driver was not tried.
- The output runs on `--cpu 68020` and stops on a 68000 with an address error, matching the README's 68020+ requirement.
- Not tried: units beyond the RTL, a multi-unit program, performance on a larger program.

## GCC 2.95.3 (ADE) notes

- ADE only works once ADE's own startup assigns are reproduced: `ADE:`, `GG:`, `GNU:`, `USR:`, `BIN:`, `C:` (`ADE:bin` then `ADE:Sys/C`), `LIBS:` (`ADE:Sys/Libs`), `DEVS:`, `T:`, `TMP:`, `LOCAL:`, and the command path `ADE:bin` and `ADE:lib/gcc-lib/m68k-amigaos/2.95.3`. The packaged `ADE-Startup` is an AmigaDOS script (`Assign`, `Path`) that cannot run here, so a wrapper must set these through volamos instead. Without them gcc reports `cannot exec ld`, `cannot exec cpp0`/`cc1` and `cannot open libnix/ncrt0.o`.
- Command: `volamos --cpu 68020 --ram 128M --stack 1M -V ADE:<pkg> -V WORK:<dir> -V TT:<tmp> -a T:TT: -a TMP:T: -a GG:ADE: -a GNU:ADE: -a USR:ADE: -a BIN:ADE:bin -a C:ADE:bin+ADE:Sys/C -a LIBS:ADE:Sys/Libs -a DEVS:ADE:Sys/Devs -a LOCAL:T: --libs-dir <pkg>/Sys/Libs --path ADE:bin --path ADE:lib/gcc-lib/m68k-amigaos/2.95.3 --cwd WORK: <pkg>/bin/gcc [-noixemul] hello.c -o hello`.
- **The "hardest candidate" worry in the proposal did not hold**: the default ixemul build compiles, links, and runs with the real 68k `ixemul.library` (`--libs-dir`). Only `hello` was tried, so the wider ixemul surface (fork, signals, the UNIX file layer) is untested.
- Timings and stack use not measured. ADE's package is 20 MB; licence terms remain GPLv2 with the ADE readme silent.

## Container checks (Docker Desktop on macOS, `amiga-dev:local`, volamos 0.27.0, aarch64 Linux)

| Check | Result |
|---|---|
| volamos in the image | `amiga-dev:local` already contains volamos 0.27.0, `vamos` and the cross GCC |
| File ownership on a bind mount | Files created by the guest show as uid 0 inside the container when run as root, but as the invoking macOS user (501) on the host: **Docker Desktop's file sharing maps ownership**. As `--user 501:20` they are also 501. A Linux host would show root-owned files without `--user`, so the image should run as the invoking user |
| Running as a non-root user | Works. `HOME` unset also works (no volume directory needed) |
| Launch cost | 1,000 launches of the 676-byte E program: **1.4 s** from a bind mount and 1.4 s from the container filesystem (1.4 ms each, faster than native macOS at 6.4 ms) |
| Case, two files differing only in case (container fs) | `WORK:sub/mixedcase.txt` finds `mixedcase.txt` (exact match wins); `WORK:SUB/MIXEDCASE.TXT` found `MixedCase.Txt`, i.e. one of the two. When names differ only in case the choice is ambiguous; the project check should flag such clashes, as the proposal says |
| Case on the macOS bind mount | The host volume is case-insensitive, so it cannot hold both files; not testable there |

## GCC 16.2-rc28 differential test: native under volamos vs cross (21 Dec 2026)

- Cross compiler: `/opt/m68k-amigaos-gcc-16.2-rc28` (arm64 macOS), `16.2.1b 20261010182711`: the **same version string and build stamp** as the native package.
- Native: the unpacked rc28 lha under volamos 0.27.0 (repo release build), `--cpu 68040 --ram 256M --stack 3M`.
- Sources (`scratchpad/diff/`): `t1.c` hello world; `t2.c` a binary tree with `malloc`, recursion, a hash and `strlen` (2 KB object); `t3.c` double, float, 64-bit multiply, unsigned divmod and a loop.
- Common options: `-noixemul -O2 -m68020 -g0`.

| Comparison | Result |
|---|---|
| `-S` assembly, t1/t2/t3 | **Byte-identical** (134, 11,595 and 1,647 bytes) |
| `-c` object, t1/t2/t3 | **Byte-identical** when both write the same output name, in separate directories (108, 2,300 and 580 bytes). With different names (`t1.native.o` vs `t1.cross.o`) they differ in exactly 8 bytes: the HUNK_UNIT name records the output filename |
| t3 under `-O0`, `-O3`, `-Os -m68000`, `-O2 -m68040 -mhard-float`, `-O2 -m68020 -m68881 -ffast-math` | **Byte-identical** objects |
| Linked `t1` executable | **Byte-identical**; both print `hello` on `--cpu 68020` |

- Compile times under volamos: t1 0.9 s, t3 1.3 s, t2 10.4 s (the cross compiler is faster; not timed).
- No unexplained difference, so no volamos bug is indicated by these cases. The differences found were my test setup (the embedded unit name).
- **Caveat for the image's CI:** compile to the same output name from the same relative paths, or the unit name makes objects differ. Compare `-S` output as well, which has no such issue. Embedded paths with `-g` (debug info) were not tested (`-g0` throughout).
- Not tested: C++, `-flto`, larger real projects, `-g`.

## Task 4 results (21 Dec 2026, volamos 0.27.0 repo build, macOS)

| Question | Result |
|---|---|
| Case-insensitive lookup on a case-sensitive host | **Pass.** Tested on a case-sensitive APFS disk image (the Mac's own volume is case-insensitive, so it would prove nothing). `List WORK:sub/mixedcase.txt`, `WORK:SUB/MIXEDCASE.TXT` and `WORK:Sub` all find `Sub/MixedCase.Txt`. bebbo `gcc` compiled `#include "MYHDR.H"` against a file named `myhdr.h`; the program printed `42`. The Amiga-side name keeps its original case. Not tested: two files whose names differ only in case, or a Linux host. |
| File dates | **Pass.** Dates come from the host in local time (checked under UTC, New_York and Tokyo): `old.txt` set to 01-Jan-20 12:30:15 shows the same in `List`; `SetDate` writes through to the host; a file written by a guest (E-VO) is newer than its source. The Amiga side shows whole seconds; two files written 20 ms apart both show 08:57:23, so `make` cannot tell them apart within a second. |
| Ctrl-C | **Pass for programs that check for a break, not otherwise.** SIGINT to `Wait 20` printed `Break` and exited with code 5 within the 0.5 s after the signal. SIGTERM exits with 143. A guest that spins in a tight loop and never checks for a break (`for(;;);`) ignores SIGINT and had to be killed; this matches a real Amiga. CI runs need volamos's run-time limit as a backstop. Not tested: Ctrl-C reaching a compiler child process mid-compile. |
| Launch cost | **Low.** 1,000 launches of a 676-byte E program: 6.4 s, about 6.4 ms each. `bebbo gcc --version` 20 times: about 15 ms each (driver start only, no compile). Measured natively on macOS; the Docker cost has not been measured. |

Not yet checked here: behaviour inside a Linux container with a bind-mounted project directory (file ownership, mount speed); the Docker launch cost.

## Not yet done

- Licence reading (Task 1) and prior-art search (Task 2): done; see `phase-0.md`.
- vbcc: not downloaded; waits for the authors' written consent.
- Task 4 questions: done (see above). Not covered: Ctrl-C reaching a compiler child mid-compile; a Linux (not Docker Desktop) host.
- Emails (vbcc authors, AmigaPorts): not sent; they are yours to send.
- Unverified: the vbcc site's own wording (HTTP 403 to automated fetches), Olaf Barthel's custom terms in libnix, the vasm/vlink AI-training clause (read it), the licence text of the native GCC 16.2 package (none found).
- Open volamos items: PRs #676 and #677 (ACE) not yet merged or released.
