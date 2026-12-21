# Vendored from os-replacement-wip

Verbatim copies, not modified here. Upstream is the author's own clean-room
AmigaOS 3.1 replacement project (`sidick/os-replacement-wip`, private and
unreleased at the time of vendoring).

| File here | Upstream path | Upstream commit |
|---|---|---|
| `src/c/delete.c` | `src/c/delete.c` | `495cb538479ec5f71d4428d064078225d34048e7` (2026-10-21, last commit touching the file; repo HEAD `0e474ea6c48a03e5a8b1d396232d102adbef30a3`) |
| `src/c/common/vertag.h` | `src/c/common/vertag.h` | same repo HEAD |
| `provenance/delete.md` | `provenance/delete.md` | same repo HEAD |

- Vendored 21 Dec 2026. The upstream working tree had no uncommitted changes to
  these three files.
- Licence: MIT, copyright 2026 Simon Dick (see `LICENSE`). The author intends to
  release the upstream repository under MIT; `provenance/delete.md` already
  records "Licence of new code: MIT". The copyright line is taken from the
  author's git identity; the author should confirm it.
- **Not yet released upstream.** Until the upstream repository is tagged and
  published, this copy is the only public source of these files if the image is
  published. Re-vendor from the release tag once it exists, and replace the commit
  column above with the tag.
- `provenance/delete.md` describes behaviour observed on a real Kickstart 3.1
  system (the "oracle") and cites a translated Commodore manual. Check that
  wording before publishing; the image's contents file repeats the claim.
- No binary is vendored. Build from source (needs the NDK headers and any m68k
  C compiler in the image's build stage, for example GCC with `-noixemul`), or
  take the built `Delete` from the upstream release.
- Tested 21 Dec 2026 under volamos 0.27.0 using the upstream `build/delete`
  (4,940 bytes): see `phase-0-survey.md`.
