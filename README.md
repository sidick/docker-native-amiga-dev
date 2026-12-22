# Amiga native development tools in a container

Classic Amiga compilers, assemblers and linkers, run as the **original 68k
binaries** through [volamos](https://github.com/sidick/volamos), on Linux and
macOS. No Amiga system is booted and nothing is emulated beyond the CPU and
the OS calls the tools make: each tool is a self-contained directory, and a
small wrapper on `PATH` starts it.

Use it for tools that have no cross-compiler version (SAS/C, Amiga E, DICE,
Modula-2, Free Pascal), to build old projects with their original compiler and
Makefile, or to run a native GCC in CI.

```sh
# A shell alias makes every example below one short command.
alias amiga='docker run --rm -v "$PWD:/work" --user "$(id -u):$(id -g)" native:dev'

amiga gcc hello.c -o hello       # compile
amiga volamos hello              # run the result (prints: hello)
amiga make                       # or let make drive it
amiga native-parts               # what is installed
```

`native:dev` is the image you build with `./build.py image` (see
[Building](#building-the-image)). Once releases are published, use
`ghcr.io/sidick/docker-native-amiga-dev:<version>` instead.

Your current directory is mapped to the Amiga volume `WORK:` and becomes the
tool's working directory, so plain relative names (`hello.c`, `src/main.c`)
just work. Run as yourself (`--user`) so the files you create are yours.

## What is included

### In the shared image

| Tool | Version | Language | Commands | Licence |
|---|---|---|---|---|
| GCC (AmigaPorts native build) | 16.2-rc28 (release candidate) | C, C++ | `gcc` `g++` `gcc-16.2` `g++-16.2`, `m68k-amigaos-gcc`/`-g++`/`-ld`/`-ar`/`-nm`/`-objdump`/`-strip`/`-ranlib`/`-size` | GPLv3 + runtime exception |
| GCC (bebbo, native, built from source here) | 6.5.0b | C, C++ | `gcc-6.5` `g++-6.5` (also `gcc` with `AMIGA_GCC=6.5`) | GPLv3 + runtime exception |
| GCC (ADE) | 2.95.3 | C, C++ | `gcc-2.95` `g++-2.95` (also `gcc` with `AMIGA_GCC=2.95`) | GPLv2 |
| E-VO | 3.10.0 | E | `evo` | public domain, not for sale |
| Amiga E (EC) | 3.3a | E | `ec` | freeware, unmodified |
| DICE | 3.16 | C | `dcc` | DICE licence |
| M2AMIGA | 4.4d | Modula-2 | `m2c` `m2l` | MIT |
| Free Pascal | 3.2.2 | Pascal | `ppc68k` | GPL; run-time library modified LGPL |
| PhxAss | 4.40 | 68k assembler | `phxass` | freeware |
| GNU make | 4.4 | build tool | `make` | GPL |

The exact list, versions and licence for the image you are running:
`native-parts` (add `--json` or `--licences`).

### Optional parts (private images only)

Parts whose licences do not allow us to ship them are fetched from their
official source when *you* build the image, or you supply your own files. An
image built with any of them is labelled `amiga.native.redistributable=no`.

| Part | Build with | Commands |
|---|---|---|
| vbcc 0.9h | `--with vbcc` | `vc`, plus its own `vlink` and `vasmm68k_mot-vbcc` (Volker Barthelmann's originals) |
| vasm 2.0f, Frank Wille's fork | `--with vasm` | `vasmm68k_mot` (see [vasm](#vasm-your-choice)) |
| Amiga E modules (`MODULE` imports) | `--with ec-modules` | used by `ec` |
| A68k 2.71 | `--with a68k` | `a68k` |
| ACE BASIC 3.0.1 | `--with ace` | `bas` |
| SAS/C 6.58 (your licensed copy) | `--provide sasc=DIR` | `sc` `slink` `smake` |

### SDKs and libraries

| What | Where | Used by |
|---|---|---|
| **NDK 3.2** headers and link libraries | inside the GCC 16.2 package | `gcc`/`g++` 16.2, automatically (`#include <proto/exec.h>` works) |
| libnix, newlib | inside the GCC 16.2 package | GCC 16.2 (`newlib` is the default; `-noixemul` selects libnix) |
| ixemul.library | inside the GCC 2.95 package | GCC 2.95 (its default C library) |
| Free Pascal RTL and units | inside the Free Pascal package | `ppc68k` |
| E-VO modules | inside the E-VO package | `evo` |
| M2AMIGA symbol files | inside the M2AMIGA package | `m2c`, `m2l` |
| Amiga E modules | optional `ec-modules` part | `ec` |

**Shared SDK tree** (`/opt/amiga/sdk`): 19 third-party SDKs (MUI and its custom classes, AmiSSL, AHI,
Picasso96, Warp3D, ReqTools, codesets, render, guigfx, SDI and others) installed once and used by
several compilers, with each SDK's original archive kept whole in `archives/` and its licence
texts in `licences/`. GCC 6.5 and SAS/C use it by default, and vbcc too (with NDK 3.2 from the
GCC 16.2 package). DICE and GCC 2.95 cannot, because NDK 3.2's headers do not parse with them.

The GCC 16.2 package also carries its own copies of 30 SDKs, found by `gcc` automatically. **Note:** that is
how AmigaPorts ships it, and the licences of some of those SDKs are not clear (11 have no stated redistribution
grant or are restricted). `native-parts --licences` prints the notice. The 19 SDKs in the shared tree are the
ones we have checked.
See [`sdks.md`](sdks.md) for the list, the licence survey and which SDKs are in the shared tree.
A command to add further SDKs (`amiga-sdk add`) is planned.

## Examples

These commands have been run against the image; the main ones are checked on
every CI run by `tests/smoke.sh`. They assume the `amiga` alias from the top of
this page.

### C and C++ with GCC 16.2 (the default)

```sh
amiga gcc -O2 hello.c -o hello
amiga g++ -O2 hello.cpp -o hello_cpp
amiga gcc -O2 -m68020 -c util.c -o util.o          # ordinary GCC options
amiga m68k-amigaos-ar rcs libutil.a util.o         # a static library
amiga gcc main.c -L. -lutil -o main                # linked against it
amiga m68k-amigaos-gcc -O2 hello.c -o hello        # the cross-compiler name works too
```

Programs target a plain 68000 unless you ask otherwise (`-m68020`, `-m68040`,
`-mhard-float`, and so on).

```c
#include <exec/types.h>
#include <proto/exec.h>        /* NDK headers: no -I needed */
```

### Running what you built

```sh
amiga volamos hello                       # a 68000 program
amiga volamos --cpu 68020 hello           # one that needs a 68020 or later
amiga volamos --cpu 68040 --fpu hello     # with an FPU
```

Console programs only: no graphics, no custom chips. For a program with a GUI
use an emulator.

### Make

`make` runs inside the image, so a Makefile that calls the tools by name works
unchanged:

```make
CC = gcc
hello: hello.c
	$(CC) -O2 hello.c -o hello
```

```sh
amiga make
amiga make -j4              # parallel builds are safe: each run has its own temp directory
amiga make CC=gcc-2.95      # pick another compiler
```

### Several GCC versions

Versioned names are always unambiguous; plain `gcc` is the default (16.2).

```sh
amiga gcc-6.5 -noixemul hello.c -o hello        # GCC 6.5 (bebbo) with libnix
amiga gcc-2.95 -noixemul hello.c -o hello       # GCC 2.95 with libnix
amiga gcc-2.95 hello.c -o hello_ix              # GCC 2.95 with ixemul (the default there)
docker run --rm -e AMIGA_GCC=2.95 ... native:dev gcc hello.c -o hello   # choose by variable
amiga native-parts                              # shows each name that selects a version
```

A program built with ixemul needs the library to run:
`amiga volamos --cpu 68020 --libs-dir /opt/amiga/gcc-2.95/ADE/Sys/Libs hello_ix`.

### E

```sh
amiga evo hello           # E-VO: compiles hello.e to the executable hello
amiga ec hello            # Amiga E 3.3a (programs without MODULE imports)
```

`ec` needs the optional `ec-modules` part for `MODULE 'dos/dos'` and the like;
E-VO ships its own modules.

### DICE

```sh
amiga dcc hello.c -o hello
```

The wrapper adds `-3.1`, which selects the Amiga 3.1 libraries DICE ships;
without a version flag `dcc` fails to link because the archive lacks the library
it would otherwise use.

### Modula-2

```sh
amiga m2c hello.mod       # compile (writes hello.obj and hello.ref)
amiga m2l hello           # link to the executable hello
amiga volamos hello
```

The tools' messages and documentation are largely in German
(`fertig` = done, `Fehler` = errors).

### Pascal

```sh
amiga ppc68k hello.pas
amiga volamos --cpu 68020 hello      # Free Pascal output needs a 68020 or later
```

### Assembly

```sh
amiga phxass t.s TO t.o NOEXE                     # PhxAss; without NOEXE it writes an executable
amiga vasmm68k_mot -Fhunk -o t.o t.s              # vasm (optional part, see below)
```

### vbcc, A68k, ACE and SAS/C (private images)

```sh
amiga vc hello.c -o hello                 # vbcc, targeting AmigaOS 68k
amiga a68k t.s                            # writes t.o (the source must end with END)
amiga sc hello.c LINK TO hello            # SAS/C
amiga bas hello                           # ACE BASIC: hello.b to the executable hello (run it on a 68020)
```

## Settings

Set these with `docker run -e NAME=value`.

| Variable | Effect |
|---|---|
| `AMIGA_GCC` (`AMIGA_<FAMILY>`) | choose a version for a family: `AMIGA_GCC=2.95 gcc ...` |
| `AMIGA_TIMEOUT=SECONDS` | stop a runaway tool (exit code 97); replaces a part's own default |
| `AMIGA_WARN_OK=1` | exit 0 when the tool returns the Amiga warning code 5 |
| `AMIGA_STDIN=keep` | keep stdin (by default it is `/dev/null` unless a terminal) |
| `AMIGA_SIDECARS=keep` | keep the `.uaem` metadata files volamos writes beside created files (default: none with volamos 0.28 or later, which the image now uses) |
| `AMIGA_NO_PATH_TRANSLATION=1` | pass arguments through untouched |
| `AMIGA_VOLAMOS_ARGS="-s"` | extra volamos flags (here: log every file and library the tool opens) |
| `AMIGA_VERBOSE=1` | print the volamos command line |

Exit codes are the tool's own, unchanged, so `make` and CI stop on an Amiga
error (10 or 20). volamos itself uses 97 for a timeout and 98 for a failure to
run.

**Path translation** is deliberately small. A whole argument that is an
absolute path under your project directory becomes `WORK:path`; a leading `./`
is dropped and each leading `../` becomes `/` (the Amiga parent-directory
form). Nothing else is touched, so options and Amiga-style paths such as
`INCLUDE:foo.h` pass through as written.

### vasm: your choice

The shared image has no vasm. There are two lineages of it since 2026, and the
licences differ, so you pick:

| | Build with | Command | Terms |
|---|---|---|---|
| Frank Wille's fork (current, 2.0f) | `--with vasm` | `vasmm68k_mot` | unmodified redistribution only; may not be used to train or improve machine-learning systems; the author discourages use in projects that use generative AI. Text in `native-parts --licences`. |
| Volker Barthelmann's original ([compilers.de/vasm.html](http://www.compilers.de/vasm.html)) | `--with vbcc` | `vasmm68k_mot-vbcc`, and `vlink` | no AI clause. The archive may be redistributed without modifications and used for non-commercial purposes; commercial use is allowed when the target is M68k and the OS AmigaOS; otherwise his written consent. The copy in vbcc's archive is the older 2022 vasm. |

GCC and the other tools do not need either.

## Using it in CI

```yaml
- name: Build with the original compiler
  run: |
    docker run --rm -v "$PWD:/work" --user "$(id -u):$(id -g)" \
      ghcr.io/sidick/docker-native-amiga-dev:TAG make
```

## Building the image

```sh
./build.py list                       # parts and their kinds
./build.py check                      # validate every parts/*/part.toml
./build.py image --tag native:dev     # stage the parts and build the shared image
./build.py image --with vbcc --with vasm --with ec-modules --with a68k \
                 --provide sasc=$HOME/amiga/sasc --tag native:private
./build.py image --publish ...        # refuses if any fetched or provided part is included
tests/smoke.sh native:dev             # SMOKE_PRIVATE=1 tests/smoke.sh native:private
tests/differential.sh native:dev /path/to/m68k-amigaos-gcc   # cross GCC 16.2 against the native one
```

Needs Python 3.11+, `lha` (lhasa: **not** 7-Zip, which corrupts some archives)
and Docker. Downloads are checked against the size and SHA-256 in each
`part.toml` and cached in `.cache/`. The volamos the image runs on is pinned by digest
in the one-line file `volamos-image` (currently 0.28.0); `--volamos-image` or `$VOLAMOS_IMAGE`
overrides it, for example to test a newer release. `--platform linux/amd64` builds for another
architecture; CI builds `linux/amd64` and `linux/arm64`.

Every tool is a *part* (`parts/<id>/part.toml`) of one of three kinds:

| Kind | Built | Example |
|---|---|---|
| `bundled` | always; redistributable | GCC 16.2, E-VO, DICE, M2AMIGA, Free Pascal |
| `fetched` | only with `--with ID`; downloaded from the official source | vbcc |
| `provided` | only with `--provide ID=DIR`; your own licensed files | SAS/C |

The shared image contains only bundled parts.

## Licences and source

The code in this repository is MIT (`LICENSE`); `tools/sdk/amigaports` is GPL-2.0 and `vendor/` is MIT.
The image ships third-party software, each part under its own licence. In the image,
`native-parts --licences` prints every part's licence texts, and for the GPL compilers a `SOURCE.txt` saying
where the corresponding source is (GCC 16.2 and GCC 2.95 and Free Pascal in the upstream repositories named
there, GCC 6.5 in this repository's `gcc65-20261221` release, which carries the source archives). The
shared SDK tree keeps each SDK's original archive whole. `phase-0.md` and `sdks.md` record how each licence
was read, and what is still unclear (some SDKs inside the GCC 16.2 package).

## How it works

```
parts/<id>/part.toml      what a part is, where it comes from, how it runs
parts/<id>/files/         optional files laid over the part
runtime/amiga-run         the script every wrapper calls
runtime/native-parts      lists what the image contains
Dockerfile.in             template: build.py writes build/Dockerfile with one layer per part
vendor/                   third-party source kept in this tree (see its NOTICE.md)
build.py                  stage parts, generate wrappers, build and label the image
```

`/opt/amiga/<part>/` holds each tool with a `.volamos` file beside its
program (volumes, assigns, CPU, stack); the wrappers in `/opt/amiga/bin` call
`amiga-run`, which maps your directory to `WORK:`, starts volamos, and passes
the exit code through. A small shared `C:` holds the clean-room `Delete`
command that some tools (vbcc) call.

See `phase-0.md`, `phase-0-survey.md` and `phase-1.md` for the licence survey,
the trials of each tool under volamos, and the project status.
