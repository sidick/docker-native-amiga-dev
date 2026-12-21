# Phase 0: Feasibility and Licence Survey

> Update, 21 Dec 2026: GCC 6.5 is now built from source by `tools/gcc65` and bundled (release `gcc65-20261221`); the table row below describes the earlier plan to fetch the Aminet binary.

**Status: complete, 21 Dec 2026. Decision: GO.** The outcome and the Phase 1 list are at the end of this file; results are in the licence table above and in `phase-0-survey.md`.

Part of `native-dev-image-proposal.md`. One weekend of work, plus a few days of waiting for replies.

## Goal

Decide whether the image can be built, and with what. Phase 0 produces three records: what each licence allows, what runs under volamos today, and what each failure needs. It builds nothing.

## Before the weekend

Send these first, because replies are asynchronous:

- [ ] Email the vbcc authors. Ask whether an unpacked copy of the unmodified archive inside a public image counts as redistribution without modification. Ask how the AmigaPorts GCC 16.2 release handles the same terms.
- [ ] NDK 3.2 is bundled: other projects include it with Hyperion's knowledge, and an explicit 3.3 licence is on Hyperion's list. No email needed. Record this basis in the licence table, and revisit when the 3.3 licence appears.
- [ ] Ask the AmigaPorts project whether an Amiga-hosted bebbo GCC 6.5 build exists.
- [ ] Install volamos (record the version), Docker, and a scratch directory for toolchains. Put each downloaded archive in its own empty directory.

## Stop condition

The image waits for volamos work, and nothing further is built, if either of these is true after Phase 0:

- fewer than three toolchains from different families run under volamos, or
- fewer than three C or C++ compilers, plus one E compiler, are expected to work after reasonable volamos fixes.

The second test matches the success criteria in the proposal. Without it, GCC, E-VO and PhxAss would pass Phase 0 and still miss the goal.

## Task 1: Licence survey (about 3 hours)

For each item, read the licence text in the archive itself, not a web page. Record the result in the table below.

Decision for each: **Bundle** (redistributable as-is), **Fetch** (free to download, not clearly redistributable), **Provide** (user supplies it), or **Drop**.

Filled in 21 Dec 2026 from four research passes that read the licence files themselves. Checksums are SHA-256 and abbreviated; the full values are in the agents' notes and must be re-fetched into the recipes in Phase 1. "Proposed" decisions are mine, for you to confirm.

| Item | Licence text found | Redistribution | Source and checksum | Proposed decision |
|---|---|---|---|---|
| AmigaPorts GCC 16.2 (native) | GCC GPLv3 + Runtime Library Exception 3.1; binutils GPLv3. Build repo COPYING is GPLv2. | Yes, with source. Source repos: AmigaPorts/gcc `amiga16.2`, binutils-gdb `amiga-2.47`, libnix. Pins come from master's `flake.lock`, not confirmed against the tag. | Tag `v16.2-rc28` (11 Dec 2026), 113.7 MB lha, `dd5394c6…d719` (GitHub digest). **No final 16.2 exists; every release is an `-rcN`.** Contents of the lha (whether it carries vbcc, vasm, vlink, NDK) not opened. | Bundle, pinned to rc28 with the release-candidate status stated. Open the lha before Phase 1. |
| bebbo GCC 6.5 (native) | GPL (gcc, binutils); libnix public domain; ixemul GPLv2. Repo moved to codeberg.org/bebbo/amiga-gcc (GitHub 404). | Yes for GPL, but the only binary is a third-party Aminet upload (`GCC6.5.0b-Native.lha`, 47 MB) with **no source and no written offer**. Needs 68020+, 32 MB fast RAM (64 MB for C++ or -O2), 15 MB single-block cc1. | `d4d6ccd5…113b` | Fetch (or build from source ourselves). Do not bundle the Aminet binary without a source offer. **Update (confirmed with the author):** franke.ms/git/bebbo/amiga-gcc is the official repo. `amiga6` is a branch of the separate `franke.ms/git/bebbo/gcc` repo (`9c34bdd1`), pulled in by `default-repos`; `amiga-gcc` itself has only `master` and `devel1` (both `80301e3c`). `native.mk` on master defines the native build (Canadian cross, `make native` / `make native-package`): 68020+, no FPU, 32 MB fast RAM, each executable switches to a 2 MB stack (`NATIVE_STACK`). `COPYING` is GPLv2; the README table says GPLv3 for gcc and binutils. No prebuilt package or source offer on the site. No native binary has been run yet. |
| vbcc 0.9h (68k AmigaOS archive) | Custom: "may be redistributed without modifications and used for non-commercial purposes"; commercial use allowed for M68k + AmigaOS; otherwise written consent. | Unmodified archive only. Contacts: vb@compilers.de, frank@phoenix.owl.de. vbcc site returned 403, so its current wording is unread. | `vbcc_bin_amigaos68k.lha` `0a75cf9d…b7be`; target archive `ec734d71…3289` | **Fetch via a build-time option; never in the shared image** (your decision, 21 Dec). Consent is no longer needed for the image to work, though asking the authors is still worth doing. |
| vasm 2.0f / vlink 0.18 (Frank Wille's fork) | **Two lineages since 2026** (Volker Barthelmann's account on EAB, 21 Dec): Volker's originals stay under the old licence (distributions at compilers.de/vasm.html); Frank Wille's fork for Amiga-like targets has a new licence (sun.hasenbraten.de). The vasm shipped in the GCC 16.2 package (`vasmm68k_mot`, banner `2.0f`, 2026 copyright on the 68k backend, Motorola syntax and hunk modules) is the **fork**. Fork licence (vasm.html s1.3, read in full): free use and distribution of the *unmodified* Software; no modified versions may be published or distributed; the Software and any modification "may not be used for the purpose of training or improving machine learning algorithms", and "any usage of the Software in an AI-training dataset is considered a breach". Section 1.2 separately says using vasm in a project that uses LLM generative AI "is strongly discouraged and gets no support" (a discouragement, not a licence term). The package ships no licence file for it. | Allowed unmodified. Open question: this project is openly AI-assisted and its public image could be scraped into a training set, which the fork's licence treats as a breach by anyone distributing it. | vasm.html (`sun.hasenbraten.de/vasm/release/vasm.html`) | **Decided 21 Dec: not in the shared image.** Removed from the GCC part; `--with vasm` fetches the fork (with its LICENSE), `--with vbcc` exposes Volker's original as `vasmm68k_mot-vbcc`. Older copies inside Free Pascal (and vbcc, ACE) are pre-split and carry their own LICENSE files. |
| GCC 2.95.3 (ADE, Aminet) | GPLv2 (+COPYING.LIB); libgcc special exception; ADE readme states no licence. ixemul: LGPLv2+ per its COPYRIGHT file, GPLv2 per repo (inconsistent). | Yes with source (adtools repo; match to ADE binaries unverified). Packaging is Aminet `ADE.lha`, not amigazen. | `ADE.lha` `24089a34…a2d3`; ixemul prerelease `v80.3-pre-20261217` | Stretch item, as the proposal says. Not for v1. |
| DICE 3.16 | Custom DICE-LICENSE (1997): free distribution, copyright messages and licence file kept intact, no selling the compiler. Compiled programs may be sold. | Yes. Archive has no source; original source not located. Its OS includes are not freely distributable (not needed). | `dice-3.16.lha` `07a73f92…78ac` | Bundle. |
| E-VO 3.10.0 | "Public domain … should not be sold for profit". No LICENSE file; GitHub licence null. Not a true public-domain grant. | Yes, not for sale. | `evo.lha` `29f0124a…` (Aminet); GitHub release V3.10.0 not fetched | Bundle. |
| Amiga E 3.3a (full EC) | Freeware. Unmodified only, no profit beyond disk+postage. `amigae33a.lha` is the **demo** (8 KB limit); the full EC is `ec33a.lha`. Source `ec33a_src.lha`, not formally GPL. | Yes, unmodified. | `ec33a.lha` `0b5f0a43…913c`; source `83b80a5e…d4cdd6` | Bundle `ec33a.lha` unmodified (your decision, 21 Dec). The modules in `amigae33a.lha` are a fetched part, switched on by a flag; that archive must be distributed whole. |
| Free Pascal 3.2.2 | GPL compiler; runtime modified LGPL (object files may be distributed without source). | Yes, with source (FPC Git). 40 MB. Needs 68020+, OS 3.0+. Ships vasm/vlink under their own terms (unmodified only). `docs/copying` not opened. | `fpc-3.2.2-m68k-amiga.lha` `3ebe3d12…af23` | Bundle if volamos runs it; archive must stay unmodified. |
| ACE 3.0.1 | GPL; **inconsistent**: GPLv3 in LICENSE, GPLv2 in README and headers ("or later"). Bundles vasm/vlink and SuperOptimizer; amiga.lib, vc.lib and `Nisselib.lha` provenance unchecked. | Yes with source. | `ace-basic.lha` `31bdad79…4b2e0e` | Bundle after checking the bundled third-party parts. |
| A68k 2.71 | "Freely Distributable … no fee … documentation included". Source carries Brian Anderson's 1985 notice: personal, non-commercial copying only. | Doubtful for the binary: the second notice may not be covered by Gibbs's grant. | `A68kGibbs.lha`, Aminet dev/asm | Fetch, or drop. PhxAss and vasm cover the need. |
| PhxAss 4.40 | Freeware; commercial distribution needs written permission. Terms live in `PhxAss.guide`, not the readme. | Yes for free, guide must ship. Local copy matches Aminet (154,187 bytes). | Aminet `dev/asm/PhxAss.lha` | Bundle with the guide. |
| NDK 3.2 (R4) | **No licence text in the archive.** Headers say "Copyright (C) 2020 Hyperion Entertainment CVBA. Developed under license." AmigaPorts lists it as "unknown license". Contains third-party BSD and GPL code (wget, tcpdump under the Roadshow sources). | Informal only, as you stated. GPL parts bring source obligations if the whole archive ships. | `NDK3.2.lha` `96cabd4a…09bb` | Bundle (your decision). Consider omitting the Roadshow `source_code` tree to avoid GPL source duty. Revisit on 3.3. |
| Clean-room `C:` commands (`os-replacement-wip`, author's own: `Delete` first, ~20 commands present) | Stated as permissively licensed in the README; **no LICENSE file; repo private and unreleased** | Only once released with an explicit licence and a tag. Provenance log and "oracle observations" must be described accurately in the contents file | `build/delete` 4,940 bytes (24 Jul); `build/commands.lha` | **Bundle.** `delete.c`, `vertag.h` and `provenance/delete.md` are vendored verbatim in `vendor/os-replacement-wip/` under MIT (your decision, 21 Dec; copyright line taken from your git identity, please confirm). Builds with the cross GCC (`-m68000 -Wall`, no warnings, 4,588 bytes). Re-vendor from the release tag once the upstream repo is published. |
| AROS m68k `C:` commands (nightly 20261214 boot floppy) | AROS Public License 1.1 (MPL-based) | Yes with source offered, but **the binaries crash immediately under volamos 0.27.0** (see survey) | `AROS-20261214-amiga-m68k-boot-floppy.lha` `3019cc79…924a` (SourceForge) | Drop for now. ARP 1.3 also dropped: obsolete, 1.3-only, unmodified-only. |
| M2AMIGA 4.4d (Modula-2) | MIT licence, copyright 1987-2004 A+L AG; keep the notice. Open-sourced by the authors in Nov 2000. | Yes, no conditions beyond the notice. Sources `sources-4.4.zip` on the same site. | `binaries-4.4.zip` `1f4c3d38…22a8` (https://m2amiga.claudio.ch/) | Bundle. Added 21 Dec after you pointed to it. |
| libnix 3.1 (amigazen) | Public Domain, with exceptions: BSD, ISC and Apache-2.0 code (`poll.c`), Moshier maths, and Olaf Barthel's `memchr`/`memcmp`/`bcopy` under custom terms not seen. | Yes. No release tags; HEAD `f103133` used. | repo `archive/libnix-bin.lha` | Bundle. Read Olaf Barthel's terms first. |

**Prior art (Task 2).** Nothing active bundles several native 68k compilers behind an API-level runtime. Nearest is your own `sidick/amiga-dev` (cross-toolchain plus test harness). Others are cross-compiler or plain amitools images: `walkero/docker4amigavbcc`, `amigadev/crosstools`, `liv2/amiga-gcc`, `vintagecomputingcarinthia/vbcc4vcc`. Aminet was not searched. Verdict: start fresh.

Also record for each GPL item where the matching source archive lives, so it can be pinned and published.

## Task 2: Prior-art search (about 1 hour)

- [ ] Search Docker Hub, GitHub and Aminet for images or projects that run native Amiga compilers under an API-level runtime (vamos, amitools, and similar).
- [ ] Record each find: name, URL, what it covers, last update.
- [ ] Decide whether this project overlaps enough to join one instead.

## Task 3: Try each toolchain under volamos (about 8 hours)

Do this by hand, outside Docker, for each toolchain whose licence allows trying it.

For each toolchain:

1. Run its version or help command.
2. Compile and link a hello-world program.
3. Compile a program that includes OS headers from the NDK.
4. Compile a two-file project with the toolchain's own make tool, where it has one.

Record, per toolchain:

| Field | Value |
|---|---|
| volamos version | |
| Binary's CPU and FPU needs | |
| Stack needed (from `--stack-report`) | |
| Sub-programs launched | |
| Result of each of steps 1–4 | |
| First unimplemented call (library and function) | |
| Extra libraries needed through `--libs-dir` | |
| Run time for hello world | |

Where a run fails, save the exact command line and the volamos message. File a volamos issue for each distinct gap.

Order of attempts, easiest first: PhxAss, A68k, E-VO, vbcc, DICE, Amiga E, ACE, native GCC 16.2, bebbo GCC, Free Pascal, GCC 2.95. Do not spend more than an hour on GCC 2.95 and ixemul; mark it as a stretch item and move on.

## Task 4: Open questions from the proposal (about 3 hours)

These are listed in the proposal as still to establish. Test each with whatever toolchain runs first.

- [ ] **Case.** Does an include lookup like `#include <Exec/Types.h>` find `exec/types.h` on a case-sensitive host?
- [ ] **File dates.** Does `make` see a rebuilt file as newer than its source, and an untouched file as unchanged?
- [ ] **Ctrl-C.** Does it reach the tool as a break signal, and does the tool stop?
- [ ] **Start-up cost.** Time 1,000 launches of a trivial tool. Record per-launch time on Linux, and on macOS under Docker Desktop if a Mac is the working machine.
- [ ] **Project-local config.** Confirm that a `.volamos` in the current directory overrides the one beside the program, and decide whether CI should ignore it.
- [ ] **Container check.** Run one toolchain inside a plain Linux container with a bind-mounted project directory. Note anything that differs, such as file ownership or speed.

## Task 5: Decisions to record (about 1 hour)

- [ ] Format of the description file (the proposal leaves this open). Write one real example for a toolchain and one for an SDK.
- [ ] Terms to use for the two meanings of "host" (Docker host and container-native), so the later documents are consistent.
- [ ] Whether macOS hosts are in scope for the first version.
- [ ] Final list of toolchains for Phase 1, from the licence and trial results.

## Deliverables

1. The licence table, filled in, with each decision.
2. The survey table from Task 3: one row per toolchain, with volamos version and what it still needs.
3. The prior-art notes.
4. Answers to the Task 4 questions.
5. A list of volamos issues filed.
6. A go or stop decision against the stop condition, and the Phase 1 toolchain list.

## Done when

All six deliverables exist, the go or stop decision is written down, and any unanswered email is marked as waiting with the fallback chosen (for vbcc, the fallback is "fetched").

## Outcome (21 Dec 2026)

### Decision: GO

The stop condition is met with room to spare. Nine toolchain families run under volamos today: PhxAss, A68k, E-VO, Amiga E (EC), DICE, M2AMIGA, Free Pascal, GCC 2.95 (both ixemul and `-noixemul`), bebbo native GCC 6.5, native GCC 16.2-rc28, vbcc and ACE (the last with two unmerged volamos fixes). That is more than three C or C++ compilers plus an E compiler. The native GCC 16.2 output is **byte-identical** to the cross compiler's on every case tried (assembly, objects, and a linked executable).

### What Phase 1 needs from volamos

- volamos **0.27.0 or newer**. 0.25.0 had two bugs that stopped GCC 16.2 and DICE (child launch and return).
- For ACE: PRs #676 (command-name buffer) and #677 (`AllocRemember`/`FreeRemember`) merged and released. Until then ACE is "works with a patched build".
- Undiagnosed: AROS m68k `C:` commands crash at start-up (`PC ran off the end of guest memory`). You plan to look at it later; nothing here depends on it.

### Phase 1 toolchain list

**Bundled in the shared image (v1)**

| Part | Run settings found in Phase 0 |
|---|---|
| PhxAss 4.40 (ship `PhxAss.guide` with it) | 68000; pass `NOEXE` for objects |
| E-VO 3.10.0 (own modules) | 68000; `EMODULES:` = its `Modules` directory |
| Amiga E 3.3a, `EC` only | 68000; modules are a *fetched* part (flag), from `amigae33a.lha`, inner `Modules.lha`; `EMODULES:` = inner `Modules` dir |
| DICE 3.16 | 68000; needs `bin -> abin`, the `DCC:`/`DINCLUDE:`/`DLIB:`/`DTMP:`/`DCCOPTS:` assigns, and `dcc -3.1` (or `-2.0`) |
| M2AMIGA 4.4d | 68000; `M2:` assign, one-line `M2:path` file containing `M2:`, `--libs-dir` = package, stdin from `/dev/null` |
| Free Pascal 3.2.2 | 68020+; repack the installer layout into `bin/m68k-amiga` (with `vasmm68k_std`, `vlink`) and `units/m68k-amiga`; 40 MB |
| AmigaPorts native GCC 16.2-rc28 (a release candidate; no final 16.2 exists) | **68040 (or 68060 with `--fpsp`)**, 256 MB RAM, 3 MB stack; not 68020+FPU |
| GCC 2.95.3 (ADE) | 68020+; reproduce ADE's startup assigns and path; `-noixemul` and default ixemul both work for `hello`; wider ixemul coverage untested |
| ACE 3.0.1 | 68020+ (yap); own wrapper replaces `bas` (steps `yap`, `ace`, `vasm`, `vlink`); needs volamos #676 and #677; tool `T:` must be separate from the source directory |
| libnix, NDK 3.2 (informal permission, see licence table) | NDK without the Roadshow `source_code` tree if GPL source duty is unwelcome |
| vasm 2.0f, vlink 0.18 (standalone) | unmodified copies only. The 2026 licence's clause against using the software to train machine-learning systems was reviewed by the author on 21 Dec and is not a concern for this project; the contents file should still quote it so image users see it |
| Clean-room `Delete` (vendored, MIT) | builds with `-m68000`; more commands later |

**Fetched by a build option, never in the shared image**: vbcc, the Amiga E modules, bebbo native GCC 6.5 (needs a 68020+ with 32 MB; the only binary has no source offer, so building from source is the cleaner route), A68k (licence doubt; may be dropped).

**User-supplied**: SAS/C, StormC, Maxon C++, Aztec C, Devpac.

**Dropped or deferred**: ARP 1.3 (obsolete, 1.3-only); AROS `C:` (crashes under volamos, to be revisited); Amiga E demo distribution as a whole.

### Wrapper and recipe requirements found

1. Each toolchain needs a **set of assigns**, not just a volume. The per-directory `.volamos` carries them (`VOLUME`, `ASSIGN`, `PATH`, `STACK`, `CPU`, `FPU`).
2. Some tools read the console: run with stdin from `/dev/null` unless the user is interactive.
3. volamos writes a `.uaem` sidecar beside each created file; the wrapper needs a policy (hide, ignore in `.gitignore`, or clean up).
4. AmigaDOS scripts (`ACE:bin/bas`, `ADE-Startup`, the vbcc `delete` call) cannot run without a Shell and ARexx: replace them with wrapper steps or the clean-room commands.
5. Compare objects only with identical output names, or the unit name differs (8 bytes).
6. Fetching needs mirrors and size/hash checks: aminet.net truncated one download and returned a 502; `ftp.fau.de/aminet` and SourceForge worked; `aros.org` failed TLS.
7. The image should run as the invoking user on Linux hosts. On Docker Desktop for macOS ownership is mapped for you.

### Task 5 decisions

- **Description-file format:** proposed, not yet decided: one small TOML file per part (`part.toml`) with `name`, `version`, `kind` (`bundled`/`fetched`/`provided`), `licence`, `source` (URL, size, sha256, mirrors), `wrappers`, and for SDKs the include/lib/FD directories; run-time settings stay in `.volamos`. Needs your OK.
- **"Host":** use **Docker host** for the machine running Docker and **container** for the Linux side inside it. Replace "host-native" with "container-native" in the proposal.
- **macOS:** in scope for v1 through Docker Desktop (ownership and launch cost checked). Native macOS volamos is out of scope for the image, though it works for development.
- **Phase 1 list:** above.

### Still open (yours)

1. ~~Read the vasm/vlink AI-training clause.~~ Done: not a concern for this project (21 Dec); quote the clause in the contents file.
2. Release `os-replacement-wip` under MIT and re-vendor from its tag; confirm the copyright line.
3. Merge and release volamos #676 and #677.
4. Optional: email the vbcc authors, and AmigaPorts about vbcc, vasm and vlink in their package (the contents of the GCC 16.2 lha were not fully checked for licence files).
5. Check Olaf Barthel's custom terms in libnix, and which GPL applies to ACE (v2 or v3).
