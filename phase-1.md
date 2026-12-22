# Phase 1 status

Started 21 Dec 2026. Goal: the build system, launcher and wrappers, and a first
image containing the toolchains that already run.

## Done

- **Build tool** (`build.py`, stdlib Python): reads `parts/*/part.toml`; fetches
  with mirrors, size and SHA-256 checks and a local cache; unpacks `.lha` (with
  `lhasa`) and `.zip`; applies link, copy and write steps; verifies expected
  files; normalises permissions; generates wrappers and `CONTENTS.json/.txt`;
  builds and labels the image.
- **Three part kinds**: bundled, fetched (`--with`), provided (`--provide ID=DIR`),
  proved end to end by one private image holding vbcc (fetched) and SAS/C
  (provided from `~/amiga/sasc`).
- **Publish guard**: `image --publish` refuses, before downloading anything,
  if any fetched or provided part would be included. Private images are
  labelled `amiga.native.redistributable=no`.
- **Contents**: `native-parts`, `--json`, `--licences`; Docker labels with the
  volamos version, part list, per-part version/kind/licence and the
  redistributable flag.
- **Runtime** (`runtime/amiga-run`): WORK: mapped to the cwd, limited path
  translation, stdin from `/dev/null` unless a terminal, exit codes passed
  through (`AMIGA_WARN_OK`), `AMIGA_TIMEOUT`, per-invocation `TMPDIR`/`T:`,
  HOME fallback for `--user`, no globbing of guest arguments.
- **Version selector**: versioned names plus default aliases per family,
  `AMIGA_<FAMILY>` override, build-time collision check.
- **Parts** (bundled): PhxAss, E-VO, DICE, M2AMIGA, GCC 16.2-rc28 (with the
  NDK, libnix, vasm and binutils it ships), Amiga E (EC), Free Pascal 3.2.2,
  GCC 2.95.3 (ADE, with ixemul). **Fetched** (`--with`): vbcc, the Amiga E
  modules (`ec-modules`), bebbo GCC 6.5, A68k. **Provided** (`--provide`): SAS/C.
  With 16.2, 6.5 and 2.95 installed, `gcc` is 16.2 and `AMIGA_GCC=6.5` or
  `=2.95` selects the others.
- **Clean-room `Delete`** built in the Dockerfile from `vendor/os-replacement-wip`
  with the image's own GCC, into `/opt/amiga/shared/C`.
- **Tests**: `tests/smoke.sh` runs 37 checks on the public image and 48 on a
  private one with every optional part (`SMOKE_PRIVATE=1`): every part compiles and runs a hello world, version selection,
  `../` and absolute path translation, exit codes, file ownership, parallel
  compiles, timeout, vbcc and SAS/C. All pass.
- Images: public `native:dev` 715 MB (`gcc-16.2` 290 MB, `fpc` 134 MB, `gcc-2.95` 49 MB, the rest under 15 MB each).

## Notes on the new parts

- **Amiga E**: EC runs without modules; `MODULE` imports need the fetched
  `ec-modules` part (the archive's `Modules.lha` is nested inside it, so the
  recipe has an `unpack` step). A missing `EMODULES:` directory is harmless.
- **Free Pascal**: the installer layout is rebuilt at stage time (`bin/m68k-amiga`
  with `vasm` and `vlink`, `units/m68k-amiga` as a link). The wrapper passes
  `-Tamiga -Avasm`; the units come from its own `fpc.cfg`.
- **GCC 2.95**: ADE's startup assigns are written into the part's `.volamos`;
  `--libs-dir` (not a config key) is a wrapper argument. Default (ixemul) and
  `-noixemul` both compile and run; a result built with ixemul needs
  `--libs-dir .../ADE/Sys/Libs` to run.
- **bebbo GCC 6.5, A68k, vbcc, ec-modules** are fetched: only in private images.

## Found while building

1. **Parallel builds collided.** GCC writes `ccXXXXXX.s` into the working
   directory with the same name in every run, so four parallel compiles in one
   directory produced programs with each other's contents. Fixed by setting
   `TMPDIR`, `TMP` and `TEMP` to the per-process `T:` in the runtime. The test
   suite now covers it.
2. **Archive tool.** 7-Zip truncated `libsocket.a` (3,535 bytes instead of
   25,100) and mangled the names of linked files in the GCC 16.2 archive;
   `lha` extracts it correctly. The build uses `lha` only.
3. **Permissions.** `lha` unpacks some archives as mode 0600, which a
   non-root `--user` cannot read. The build normalises modes.
4. **`m2c` spins at end of input** when its source file is missing (it falls
   into its interactive prompt). Its wrapper has a 600 s default timeout;
   `AMIGA_TIMEOUT` replaces it.
5. **volamos rejects a repeated `--timeout`** (exit 2), so the part default and
   the caller's variable must not both reach it.
6. **`.uaem` sidecars** appear next to every file the guest creates. Not yet
   handled (see below).

## GCC 6.5 built from source (21 Dec)

Instead of fetching the third-party Aminet binary, `tools/gcc65/Dockerfile` builds
bebbo's native GCC 6.5 from `franke.ms/git/bebbo/amiga-gcc` (commit `80301e3`) and
its modules, pinned by commit in `tools/gcc65/pins.txt`. It builds a cross toolchain
(`make min ndk ndk13`), then the native package, and writes `MANIFEST.txt` (every
commit, plus the SHA-256 of each downloaded input) and one source archive per module,
the corresponding source for the GPL. First build: 11 minutes of compile in the cached
Docker VM; the package is 48.1 MB.
- **Works**: `gcc 6.5.0b 20261216163111` compiles and runs C (`-noixemul` and the default
  runtime), C++ and a program using the NDK headers, under volamos 0.27.0.
- **Differs from the Aminet package** only in extras: it lacks the AHI and CyberGraphX
  SDK headers (those came from `make all`'s libSDL12 build, which needs `aminet.net`,
  down at the time) and has bebbo's ixemul header tree. 2,932 files against 2,687.
- **Build problems met**: `aminet.net` returned 502 for the AHI SDK (avoided by not
  building libSDL12); `lbzip2` and `xxd` were missing in the build container.
- **Release published (21 Dec)**: `gcc65-20261221` in this repository holds the package, manifest, checksums and the 14 source archives; the `gcc-6.5` part is now bundled and fetches that asset by SHA-256, with the GPL texts and a source statement in its licences. (Superseded text follows.)
- **Not done (superseded)**: the release. `.github/workflows/gcc65.yml` (untested) builds this in CI
  and publishes the package, manifest and sources as a release; the `gcc-6.5` part
  would then fetch that asset by SHA-256 and become bundled. Until then `gcc-6.5`
  remains the optional Aminet download.
- **Rebuild from the pins (checked)**: a second build from `pins.txt` fetched
  byte-identical source (the `gcc`, `binutils` and `libnix` archives match) and produced
  a package with the same 2,932 files, of which four differ: the ixemul `libc.a`
  variants (`libc.a`, `libc_p.a`, and the `libb` and `libb32/libm020` copies),
  most likely member timestamps inside the `ar` archives. The compiler and
  tool binaries are identical, so the `.lha` as a whole differs only through those
  and archive timestamps. The manifest differs by one line: the freetype source
  archive, which only the first build downloaded (libSDL12's, not used by the
  package). So "same source, same compiler binaries", not "same bytes".

## Differential test and volamos pin (21 Dec)

`tests/differential.sh` compiles the same sources with the cross GCC 16.2 (AmigaPorts' Linux toolchain,
pinned in `tools/sdk/inputs.toml`, or any `m68k-amigaos-gcc` 16.2-rc28) and with the native one in the
image, and compares: the assembly for three sources under four option sets is identical (12 checks), and
the programs built both ways behave identically on a 68000 and a 68020 (6 checks). CI runs it after the
smoke test. `volamos-image` now carries the version tag with the digest and `renovate.json` has a rule
for it, so Renovate can propose bumps (not yet exercised: it needs Renovate to run).

## Shared SDK tree (21 Dec)

`tools/sdk` builds one tree of 19 SDKs (tiers 1 and 2 of `sdks.md`) with AmigaPorts' vendored
installer in an amd64 container (`build.py sdk-build`), with each SDK's original archive and
licence texts; the `sdk` part unpacks it to `/opt/amiga/sdk`, and GCC 6.5, SAS/C and vbcc use it
(tests: 51 on the public image, 58 on the private one). The 16.2 package keeps its own SDK copies.
**Published** as release `sdk-20261221` of this repository (the part pins `sdk.tar.xz` by SHA-256; the
public URL was checked to serve the pinned bytes). The GCC 16.2 part carries a notice that its
bundled SDKs have licences that are not all clear.

## Not done yet

- **vasm (decided 21 Dec): optional.** The vasm in the GCC 16.2 package is Frank
  Wille's 2026 fork, whose licence forbids use for machine-learning training and
  discourages use in projects that use generative AI; the package also shipped no
  licence text for it. It is now removed from the shared image (a `remove` step in
  the part), and a smoke test checks no vasm or vobjdump binary is present. People
  choose for themselves: `--with vasm` fetches the fork's official AmigaOS build
  (which carries its own `LICENSE`), or `--with vbcc` exposes Volker Barthelmann's
  original as `vasmm68k_mot-vbcc` with `vlink`. Nothing in the GCC package needs
  vasm (checked). The fork's release file is replaced in place upstream, so its
  pinned checksum will go stale when a new version is published.
  Volker Barthelmann's current vasm (source snapshot 14 Dec 2026 at compilers.de/vasm.html,
  the original lineage, no AI clause; terms: archive redistributable unmodified, non-commercial
  use, commercial use allowed for an M68k/AmigaOS target) has no AmigaOS binary on that page.
  An option would be a fetched part that downloads his source and builds it with the image's
  own cross GCC at the user's own build time (never shipped, since a compiled binary is not the
  unmodified archive), giving the current original-lineage vasm instead of vbcc's 2022 copy.
  Not built yet.

- **ACE** (added 22 Dec): volamos 0.28.0 contains the two fixes it needed (#676, #677) as well as
  `--no-sidecars` (#685). `parts/ace` is optional (`--with ace`), fetched from Aminet: its
  archive bundles amiga.lib, vc.lib and Nisselib whose terms are unchecked and its own licence
  text is inconsistent (GPLv2 or v3). ACE's `bas` driver is an AmigaDOS script needing a Shell and
  ARexx, so the part ships a shell version (`parts/ace/files/bas`: yap, ace, vasm, vlink, with one
  shared T: for the steps; `-S` for assembly only, `-m` for a module, `OPTION 2-` selects the 68000
  libraries). Its vasm and vlink are the 2025 builds, from before the 2026 fork. Tested: compile,
  assemble, link and `-S` inside the container, and the program run on a 68020 under volamos 0.28
  natively (the in-container run was cut off when Docker Desktop stopped). The result needs
  `--cpu 68020`. CI does not build private images, so ACE is only covered by a local run of
  `SMOKE_PRIVATE=1 tests/smoke.sh`.
- **NDK and libnix as separate parts**: not needed yet. GCC 16.2's package ships
  both, and no other compiler here uses them. Revisit if a compiler needs the
  NDK headers (for example SDK parts in Phase 3).
- **Standalone `vlink` and a standalone `vasm` download**: only the vasm that
  ships in the GCC 16.2 package is exposed (`vasmm68k_mot`); vlink is inside
  the vbcc and Free Pascal parts and is not exposed on its own.
- **Image size**: 715 MB. Free Pascal's `fcl`, `useful` and `docs` trees, and
  GCC's unused target libraries, could be pruned in a slimmer variant if size
  matters; the proposal says to do that only if someone asks.
- **Shared `C:`** holds only `Delete`; other clean-room commands to follow.
- **`.uaem` sidecars**: done and active since the pin moved to volamos 0.28.0 (22 Dec), which has
  `--no-sidecars` (#685). The Dockerfile records whether the image's volamos has the flag
  (`/opt/amiga/shared/has-no-sidecars`) and `amiga-run` then passes `--no-sidecars WORK` unless
  `AMIGA_SIDECARS=keep`. Tested: no `.uaem` files appear and `keep` restores them (smoke test,
  53 checks on the shared image). Images built on an older volamos skip those checks and write
  sidecars as before; v0.1.0 is such an image.
- **Multi-architecture**: done and tested for arm64 (native) and amd64
  (emulated on this machine): the amd64 image compiles and runs a program, and
  the output is byte-identical to the arm64 image's. The `Delete` stage runs on
  the build platform, so a multi-platform build does not emulate GCC. Compile
  time under emulation was 6 s against 2.5 s. The full smoke test has not been
  run on amd64.
- **`AMIGA_WARN_OK`** and `AMIGA_NO_PATH_TRANSLATION` have no test yet.
- **volamos version**: pinned by digest in the `volamos-image` file (the multi-architecture
  index of volamos 0.28.0, bumped from 0.27.0 on 22 Dec); `build.py`, the Dockerfile template (no default) and every CI job
  read it, and a manual or `volamos-release` run can override it. Move to a new volamos by
  editing that one line after running the smoke test against it.
- **Licence loose ends** from `phase-0.md` still apply: the NDK's informal
  grant, Olaf Barthel's terms in libnix, ACE's GPL version.
- **CI** is written (`.github/workflows/ci.yml`) but has never run: build and
  smoke test, publish-guard check, multi-platform build, and a publish job for
  `v*` tags (shared image only; pushes to `ghcr.io/<repo>`). It triggers on push,
  pull request, a weekly schedule, and `repository_dispatch` type
  `volamos-release` (payload `image`) for a volamos release. Actions are pinned
  by major tag, not SHA, and the volamos image by tag, not digest.
- **Version control**: `git init` done on `main`, remote `origin` is
  `git@github.com:sidick/docker-native-amiga-dev.git` (public, empty). Nothing is
  committed or pushed.
