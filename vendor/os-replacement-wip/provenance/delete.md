# Provenance: Delete

- **Component:** C:Delete (a real on-disk `C:` command, like Fault/Which/Wait/Date/List/Copy -- see spec/w1-command-locations.md)
- **Started:** 2026-07-23
- **Status:** tests green
- **Licence of new code:** MIT

## Sources used (document + edition, per behaviour)

| Behaviour / area | Source (edition) | Section / entry |
|---|---|---|
| Format, template, FILE/M/A pattern matching, ALL/QUIET/FORCE semantics and stated behaviour (Ctrl-C abort, non-empty-directory error, deletable-bit/FORCE) | `amigados-command-reference` skill, translated from *Amiga OS 3.1 DOS* (Commodore Electronics Limited, 1993, German edition) | Chapter 6, DELETE entry |
| Exact template `FILE/M/A,ALL/S,QUIET/S,FORCE/S` | Same skill, cross-checked against the real oracle `Delete ?` | Chapter 6, DELETE entry; rig capture, 2026-07-23 |
| `MatchFirst`/`MatchNext`/`MatchEnd`, `struct AnchorPath` (`dos/dosasl.h`), `ap_BreakBits`/`ERROR_BREAK` (Ctrl-C abort during a scan), the `ERROR_OBJECT_NOT_FOUND` (literal) vs. `ERROR_NO_MORE_ENTRIES` (wildcard-matched-nothing) distinction from `MatchFirst()` | `amigados-rkrm` skill (Richter's AmigaDOS Manual) | pattern-matching.md |
| `DeleteFile` ("all the files within a directory must be deleted before the directory itself can be deleted" -- no recursive delete built in), `SetProtection` (`FIBB_DELETE`/low-active `rwed` bits), `Fault`, `GetProgramName`, `FindTask`/`pr_CES` | NDK 3.2 R4 autodocs | `dos.library/DeleteFile`, `dos.library/SetProtection`, `dos.library/Fault`, `dos.library/GetProgramName`; `dos/dos.h`, `dos/dosasl.h` |

## Oracle observations

Observed real-3.1 behaviour that supplements or overrides the documents
(rule: the oracle wins). All captured via `tools/rig.py` against real
KS3.1 (40.63) on the `a600-ks31-testdisk` profile; test session in
`tests/golden/delete/`.

- **Exact template confirmed via `Delete ?`**: matches the skill's
  translated template exactly; the required-argument-missing header
  uses `GetProgramName()`, the same convention as Copy's (see
  `provenance/copy.md`), not `NULL`.
- **FILE is matched via `MatchFirst()`/`MatchNext()`, genuinely
  supporting wildcard patterns** -- confirmed via `Delete RAM:delp#?`
  deleting every matching file, and via the manual's own examples
  (`DELETE T#?/#?(1|2)`) relying on this.
- **`$RC` has three genuinely different severities, not a flat
  pass/fail** -- confirmed via `Echo RC IS $RC` after each scenario:
  - `RETURN_OK` (0) on full success.
  - **`RETURN_WARN` (5) when a FILE argument matched nothing at all** --
    confirmed for both a literal non-existent name
    (`ERROR_OBJECT_NOT_FOUND` from `MatchFirst()`) and a wildcard
    pattern matching zero objects (`ERROR_NO_MORE_ENTRIES` from
    `MatchFirst()` itself, before any match was ever found) -- both
    give `RC IS 5`, not 20. This is a real, easy-to-miss divergence
    from List/Copy, which both use `RETURN_FAIL` (20) for their own
    not-found cases.
  - **`RETURN_FAIL` (20) when something was found but could not
    actually be deleted** -- confirmed for a non-empty directory
    without `ALL`, and a delete-protected file without `FORCE`.
  - Implemented via a `severity` field that only ever escalates
    (`OK < WARN < FAIL`) across every FILE argument processed, never
    regresses once raised.
- **The "deleted" progress line format is exactly `"<path>  Deleted\n"`**
  (the full matched path -- not the bare filename, confirmed via a
  wildcard match showing the *resolved* path -- two spaces, capital
  `D`, no trailing period) -- confirmed via the oracle's own binary
  using the `<>AUX:` redirect to make this text visible for byte-exact
  comparison (see `provenance/copy.md`'s "the pr_CES/`<>` mystery" for
  why this only works for the oracle's own binary, not this
  implementation's -- screenshot comparison was used instead to
  confirm this implementation's on-screen text, byte-for-byte
  identical).
- **The "not deleted" error format is exactly `"<path>  Not Deleted:
  <fault text>\n"`** -- and, contrary to first appearances, `<fault
  text>` is *not* a custom phrase: it is the ordinary `Fault()` message
  for the failing `IoErr()` code. Confirmed directly: `Fault 216` (the
  oracle's own Fault command) prints `directory not empty`, and `Fault
  222` prints `object is protected from deletion` -- byte-identical to
  what Delete itself shows for `ERROR_DIRECTORY_NOT_EMPTY` and
  `ERROR_DELETE_PROTECTED` respectively. This command's own
  contribution is only the `"<path>  Not Deleted: "` wrapper, not the
  message text itself.
- **A FILE argument matching nothing at all gets a completely
  different, generic message: `"No file to delete\n"`, with no path at
  all** -- confirmed for both the literal-not-found and
  wildcard-matched-nothing cases; this is a distinct code path from
  `"<path>  Not Deleted: ..."`, not the same formatter with a
  different fault code.
- **`QUIET` suppresses only the "Deleted" success line, not any error
  message** -- confirmed directly: a delete-protected file's `Delete
  ... QUIET` (without `FORCE`) still showed `"<path>  Not Deleted:
  object is protected from deletion"` via `<>AUX:`, and a same-session
  non-`QUIET` vs. `QUIET` pair of successful deletes showed `"<path>
  Deleted"` only for the non-`QUIET` one.
- **`FORCE` clears just the `FIBB_DELETE` bit and retries, not a
  general "ignore all errors"** -- confirmed via a `-d`-protected file:
  plain `Delete` failed (`RC IS 20`, "object is protected from
  deletion"), `Delete ... FORCE` then succeeded (`RC IS 0`). Implemented
  by catching `ERROR_DELETE_PROTECTED`/`ERROR_WRITE_PROTECTED`
  specifically and calling `SetProtection()` with `FIBF_DELETE` cleared
  before retrying `DeleteFile()` once.
- **Without `ALL`, a directory with *any* entry at all is left
  completely untouched, not partially emptied** -- confirmed: a
  directory containing both a plain file and (once `ALL` was later
  used to build a deeper test) a subdirectory never had any of its
  contents touched by a non-`ALL` `Delete` call on the directory
  itself; matches the manual's own stated "if you try to delete a
  directory that contains files, a corresponding error message is
  displayed" (implying all-or-nothing, not partial deletion). Checked
  via a single peeked `ExNext()` (same technique `list.c` uses for its
  own "is this directory empty" check), not a full scan, when `ALL`
  isn't given.
- **`ALL` recurses bottom-up: deepest content first, each subdirectory
  only after it has been fully emptied, and the originally-named
  directory itself last** -- confirmed via a 2-level nested tree
  (`RAM:testdir/sub/nested`): the progress text (via `<>AUX:` and
  screenshot) showed `sub/nested` deleted, then `sub` itself, then the
  remaining top-level file, then `testdir` itself, in that order.
  Implemented per `spec/dos-library-gotchas.md`'s "functions that
  recurse once per directory depth must not stack-allocate their
  per-level locals" lesson (found the hard way in `copy.c`/`list.c`):
  this command's own recursive scratch (`struct DeleteScratch`, one
  `FileInfoBlock` and one path buffer) is `AllocMem()`'d from the
  start, never stack-declared, since `DeleteFile()` itself has no
  recursive-delete option and this command must hand-roll the descent
  (`DeleteFile()`'s own autodoc: "all the files within a directory must
  be deleted before the directory itself can be deleted").

## Post-close fixes

Found by an independent multi-pass code review of the full `src/c`
set (`docs/code-review-src-c-2026-07-24.md`, issue #43), verified
against the current source and fixed on 2026-07-24:

- **Shared `join_path` built parent-of-root paths for a volume-root
  dir argument.** The separator was unconditionally inserted
  regardless of `dir`'s own last character, so a dir ending in `:` or
  `/` produced e.g. `"RAM:/file"` — invalid in AmigaDOS, where a `/`
  immediately after `:` means "parent of root". Byte-identical across
  six commands (`copy.c`, `delete.c`, `search.c`, `rename.c`,
  `protect.c`, `mount.c`); oracle-confirmed and fixed in `copy.c`
  first (`Copy file TO RAM:` failed RC 20 before the fix, RC 0 after —
  see `provenance/copy.md`), then applied identically here. Existing
  golden test re-verified passing.
- **`QUIET` wrongly suppressed error messages this file's own comments
  document as oracle-confirmed NOT suppressed** (issue #48). The
  console handle was only opened when `QUIET` was absent, so
  `print_not_deleted()`/`print_no_file_to_delete()`'s own
  `if (!console) return;` guard silently dropped `"Not Deleted: ..."`
  and `"No file to delete"` too whenever `QUIET` was given — even
  though this file's own header comments (and the confirmed oracle
  behaviour) state only the `"Deleted"` success line should be
  suppressed. **Fixed** by always opening the console, gating only the
  `"Deleted"` line itself on `!opts.quiet` (as it already was).
  Verified via screenshot (this project's own established workaround
  for its documented `<>`/console-capture limitation, see
  `provenance/copy.md`'s "pr_CES mystery"): `Delete <protected-file>
  QUIET` now shows `"<file>  Not Deleted: object is protected from
  deletion"` on screen, RC 20, where it previously printed nothing at
  all. Existing golden test re-verified passing, byte-identical (it
  doesn't happen to exercise `QUIET` against a failing delete).

## Doc-vs-oracle divergences logged

- The manual does not document that `$RC` distinguishes "not found"
  (`RETURN_WARN`) from "found but couldn't delete" (`RETURN_FAIL`) --
  established entirely from oracle observation, and a genuine surprise
  given every other W1 filesystem command so far treats not-found as a
  flat `RETURN_FAIL`.
- The manual does not document the exact `"<path>  Deleted"`/`"<path>
  Not Deleted: ..."`/`"No file to delete"` text, the bottom-up `ALL`
  recursion order, or that `Not Deleted:`'s message text is literally
  `Fault()`'s own wording rather than a custom phrase -- all
  established from oracle observation.

## Known-untested edge cases and gaps (flagged for future thorough testing)

- **Ctrl-C (`SIGBREAKF_CTRL_C`) aborting a multi-file delete mid-scan**:
  `ap_BreakBits` is set correctly per `amigados-rkrm`, and the code
  path (`ERROR_BREAK` from `MatchNext()`) is implemented and escalates
  to `RETURN_FAIL`, but not exercised against the real oracle -- a
  scripted key sequence landing a real Ctrl-C *during* an in-progress
  multi-file scan (rather than before or after it) is timing-sensitive
  and wasn't attempted this session.
- **Multiple simultaneous "not found" FILE arguments**: only tested one
  not-found argument at a time; whether `"No file to delete"` prints
  once per not-found argument or is otherwise deduplicated across
  several in the same invocation is unconfirmed.
- **A FILE argument that matches at least one real object via a
  wildcard, where that specific match then fails to delete** (as
  opposed to the wildcard matching nothing at all): confirmed this
  takes the `RETURN_FAIL`/`"<path>  Not Deleted: ..."` path (not the
  `RETURN_WARN`/`"No file to delete"` one) via code review of the
  `found_any` tracking, but not independently oracle-verified with a
  live protected file inside a wildcard match.
- **Resident/purity**: not separately tested via `Resident ADD` for
  this command; the implementation has no static/global mutable state.

## 2026-10 follow-up: code-review pass, three findings

- **`ERROR_BREAK` surfacing directly from `MatchFirst()` (not just
  `MatchNext()`) was completely unhandled, confirmed real, fixed.**
  This file's own established `broken`-flag pattern only ever got set
  inside the `MatchNext()`-return check in the match loop; if Ctrl-C
  landed before/at the very first match of a FILE argument (so
  `MatchFirst()` itself returns `ERROR_BREAK`, never entering the
  `while (err == 0)` loop body at all), the generic failure branch
  right after the loop explicitly excludes `ERROR_BREAK`, so neither
  `broken` nor `opts.severity` was ever touched -- the outer FILE loop
  silently moved on to the next argument instead of stopping. Fixed by
  checking `err == ERROR_BREAK && !broken` right after the match loop
  and setting `broken`/escalating there too (the `!broken` guard avoids
  double-escalating when the break already came via the `MatchNext()`
  path). Attempted to oracle-probe the exact scenario directly
  (`Delete da db` with Ctrl-C sent as early as possible) but the rig's
  key-timing granularity couldn't reliably land the interrupt before
  the first match completed -- both files were deleted either way in
  every attempt. Not independently oracle-confirmed for the exact
  RC/text shape; the *not mutating the filesystem further after a
  user break* half of the fix is correct regardless.
- **`wr()`-on-`BNULL` and `console_opened` set unconditionally** --
  same pattern fixed across copy.c/delete.c/rename.c/join.c this
  session.
- **`ExNext()` error indistinguishable from clean completion** in the
  `ALL`-recursion loop -- same fix as copy.c/protect.c this session.

`tests/golden/delete/` re-recorded and independently re-run: PASS,
byte-identical (1007 bytes) after re-recording -- only naturally-
varying seconds-of-day timestamps differed from the pre-fix fixture;
none of the three fixes are exercised by this fixture's own script.

## Binary size

- **Original** (`local/oracle/wb31-tree/C/Delete`): 1972 bytes
- **This implementation** (`build/delete`, `-O2 -noixemul`): 4792 bytes

## Attestation

No disassembly of Commodore/Hyperion binaries; no leaked source trees; no
AmigaOS beta builds, documentation, or programme discussions were used or
referenced for this component. AROS implementation source was not
consulted for this component.
