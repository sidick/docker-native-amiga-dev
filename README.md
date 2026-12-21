# Amiga native development tools in a container

Classic Amiga compilers and assemblers, as the original 68k binaries, run on
Linux and macOS through [volamos](https://github.com/sidick/volamos). No Amiga
system is booted: each tool is a self-contained directory with its own
`.volamos` settings, and a small wrapper on `PATH` starts it.

```sh
docker run --rm -v "$PWD:/work" --user "$(id -u):$(id -g)" native:dev gcc hello.c -o hello
docker run --rm -v "$PWD:/work" --user "$(id -u):$(id -g)" native:dev volamos hello
docker run --rm native:dev native-parts              # what is installed
```

The current directory is mapped to the Amiga volume `WORK:` and becomes the
tool's current directory, so plain relative names work. Run as the invoking
user (`--user`) so files you create are yours.

## Building

```sh
./build.py list                       # parts and their kinds
./build.py check                      # validate every parts/*/part.toml
./build.py image --tag native:dev     # stage + docker build (shared image)
./build.py image --with vbcc --provide sasc=$HOME/amiga/sasc --tag native:private
./build.py image --publish ...        # refuses if any fetched/provided part is included
tests/smoke.sh native:dev             # SMOKE_PRIVATE=1 tests/smoke.sh native:private
```

Needs Python 3.11+, `lha` (lhasa; **not** 7-Zip, which corrupts some archives),
and Docker. `--platform linux/amd64` builds for another architecture; CI builds
both `linux/amd64` and `linux/arm64` (`.github/workflows/ci.yml`). Downloads are checked against the size and SHA-256 in each
`part.toml` and cached in `.cache/`.

## Parts

Every tool is a part, `parts/<id>/part.toml`, of one of three kinds:

| Kind | Built | Example |
|---|---|---|
| `bundled` | always; redistributable | GCC 16.2, E-VO, DICE, M2AMIGA, PhxAss |
| `fetched` | only with `--with ID`; downloaded from the official source | vbcc |
| `provided` | only with `--provide ID=DIR`; your own licensed files | SAS/C |

The shared image contains only bundled parts. An image with anything else is
labelled `amiga.native.redistributable=no` and must not be published.

## Several versions of one tool

Versioned names are always unique (`gcc-16.2`). The plain names (`gcc`, `g++`,
`m68k-amigaos-gcc`, ...) go to the default version; choose another per run with
`-e AMIGA_GCC=<version>`. `native-parts` lists the choices.

## Runtime settings

| Variable | Effect |
|---|---|
| `AMIGA_GCC` (`AMIGA_<FAMILY>`) | choose a version for a family |
| `AMIGA_TIMEOUT=SECONDS` | stop a runaway tool (exit 97); replaces a part's own default |
| `AMIGA_WARN_OK=1` | exit 0 when the tool returns the Amiga warning code 5 |
| `AMIGA_STDIN=keep` | keep stdin (default: `/dev/null` unless a terminal) |
| `AMIGA_SIDECARS=keep` | keep the `.uaem` metadata files volamos writes beside created files (default: none, when the image's volamos is 0.28 or later) |
| `AMIGA_NO_PATH_TRANSLATION=1` | pass arguments through untouched |
| `AMIGA_VOLAMOS_ARGS="-s"` | extra volamos flags (here: snoop) |
| `AMIGA_VERBOSE=1` | print the volamos command line |

Path translation is deliberately small: a whole argument that is an absolute
path under the mapped directory becomes `WORK:path`; a leading `./` is dropped
and each leading `../` becomes `/`. Nothing else is touched.

## Layout

```
parts/<id>/part.toml      what a part is, where it comes from, how it runs
parts/<id>/files/         optional files laid over the part
runtime/amiga-run         the script every wrapper calls
runtime/native-parts      lists what the image contains
vendor/                   third-party source kept in this tree (see its NOTICE.md)
build.py                  stage parts, generate wrappers, build and label the image
```

See `phase-0.md`, `phase-0-survey.md` and `phase-1.md` for the research behind
these choices.
