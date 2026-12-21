/* C:Delete replacement (W1, issue #18).
 *
 * Spec: amigados-command-reference skill (Format/Template/Path/behaviour,
 * translated from Commodore's 1993 AmigaOS 3.1 DOS manual, German
 * edition) -- see provenance/delete.md for the full source table and
 * oracle observations.
 *
 * FILE/M/A is matched via MatchFirst()/MatchNext() (dos/dosasl.h's
 * AnchorPath/AChain), same as copy.c's FROM/M -- the manual's own
 * examples rely on wildcard patterns being central to this command
 * ("DELETE T#?/#?(1|2)"). ap_BreakBits is set to SIGBREAKF_CTRL_C (per
 * amigados-rkrm, pattern-matching.md) so a Ctrl-C during the scan is
 * handled by MatchFirst()/MatchNext() themselves (ERROR_BREAK), per
 * the manual's stated "can abort with Ctrl-C" behaviour -- unlike
 * copy.c, which left ap_BreakBits at 0.
 *
 * dos.library has no recursive delete: DeleteFile()'s own autodoc
 * states "all the files within a directory must be deleted before the
 * directory itself can be deleted." ALL is therefore hand-rolled here,
 * bottom-up (empty each subdirectory before deleting it) -- and per
 * spec/dos-library-gotchas.md's "functions that recurse once per
 * directory depth must not stack-allocate their per-level locals"
 * lesson (found the hard way in copy.c/list.c), the recursive scratch
 * here is AllocMem()'d from the start, not stack-declared.
 *
 * FORCE clears the FIBB_DELETE protection bit (via SetProtection())
 * before retrying a failed delete -- SetProtection()'s own autodoc:
 * "the low order four bits ... are low-active", i.e. FIBB_DELETE SET
 * means delete-protected.
 *
 * Direct dos.library I/O (ReadArgs, MatchFirst/MatchNext, DeleteFile,
 * SetProtection), no C stdio, per docs/open-workbench-plan.md's
 * implementation discipline.
 */

#include <exec/types.h>
#include <dos/dos.h>
#include <dos/dosasl.h>
#include <dos/dosextens.h>
#include <proto/exec.h>
#include <proto/dos.h>
#include <string.h>

#include "common/vertag.h"
VERTAG("Delete 1.0 (23.07.26)");

/* amigados-rkrm, elementary-concepts.md: pads a stack object so it can
 * be manually long-word-aligned, for BCPL-derived structures (like
 * FileInfoBlock/AnchorPath) that dos.library requires to be aligned
 * but that a plain stack declaration does not guarantee. */
#define D_S(type, name) \
    char a_##name[sizeof(type) + 3]; \
    type *name = (type *)((ULONG)(a_##name + 3) & ~3UL)

#define TEMPLATE "FILE/M/A,ALL/S,QUIET/S,FORCE/S"

enum { ARG_FILE, ARG_ALL, ARG_QUIET, ARG_FORCE, ARG_COUNT };

/* Severity levels this command reports via $RC -- oracle-confirmed
 * (see provenance/delete.md) that "not found" and "couldn't delete"
 * are genuinely different severities, not both a flat pass/fail:
 * RETURN_OK on full success, RETURN_WARN (5) when a FILE argument (or
 * wildcard pattern) matched nothing at all, RETURN_FAIL (20) when
 * something was found but could not actually be deleted (delete-
 * protected without FORCE, a non-empty directory without ALL, etc).
 * Severity only ever escalates (OK < WARN < FAIL), never regresses,
 * across every FILE argument processed. */
struct DeleteOpts {
    BOOL all, quiet, force;
    LONG severity;
    BPTR console;        /* progress/error text goes here, not Output() --
                          * same console-vs-Output() split as copy.c
                          * (see provenance/copy.md); oracle-confirmed
                          * a plain >AUX: redirect shows none of this
                          * command's "Deleted"/"Not Deleted" text
                          * either. */
    BOOL console_opened;
};

static void wr(BPTR out, CONST_STRPTR s)
{
    /* A real bug caught here: no guard against a BNULL `out` -- if
     * Open("*") below fails (no console attached, e.g. launched
     * detached), every subsequent wr() call here was Write(0, ...),
     * undefined per the dos.library autodocs. A silently-skipped
     * message beats undefined behavior. */
    if (!out)
        return;
    Write(out, (APTR)s, strlen((char *)s));
}

static void escalate(struct DeleteOpts *opts, LONG severity)
{
    if (severity > opts->severity)
        opts->severity = severity;
}

static void print_fault_with_progname(LONG code)
{
    UBYTE name[108];
    if (GetProgramName(name, sizeof(name)))
        PrintFault(code, name);
    else
        PrintFault(code, NULL);
}

/* "<path>  Not Deleted: <fault text>\n" -- this command's own error
 * text for an object that was found but could not be deleted
 * (delete-protected without FORCE, a non-empty directory without ALL,
 * etc) -- oracle-confirmed exact wording and spacing (see
 * provenance/delete.md): two spaces before "Not Deleted:", and the
 * fault text is the ordinary Fault() message (bare, no header) for
 * the failing IoErr() code -- not a custom phrase, despite reading
 * like one. `path` is the full matched path, not the bare name --
 * oracle-confirmed via a pattern match showing the resolved path, not
 * the original FILE argument. Written to the console like the
 * "Deleted" progress line, for the same reason (see the file header
 * comment); unlike the "Deleted" line, this is NOT suppressed by
 * QUIET (oracle-confirmed: QUIET only suppresses the success line). */
static void print_not_deleted(BPTR console, CONST_STRPTR path, LONG code)
{
    UBYTE msgbuf[100];

    if (!console)
        return;
    wr(console, path);
    wr(console, (STRPTR)"  Not Deleted: ");
    if (Fault(code, NULL, msgbuf, sizeof(msgbuf)) > 0)
        wr(console, msgbuf);
    wr(console, (STRPTR)"\n");
}

/* "No file to delete\n" -- this command's own message when a FILE
 * argument (literal or wildcard pattern) matched nothing at all --
 * oracle-confirmed exact wording (see provenance/delete.md): no path
 * shown at all (unlike print_not_deleted()'s per-object message), and
 * RETURN_WARN (5), not RETURN_FAIL -- a genuinely different severity
 * from every other failure this command reports. Not suppressed by
 * QUIET (same as print_not_deleted()). */
static void print_no_file_to_delete(BPTR console)
{
    if (!console)
        return;
    wr(console, (STRPTR)"No file to delete\n");
}

/* Attempts to delete `path` (whose Examine()'d fib is `fib`), clearing
 * FIBB_DELETE first and retrying if FORCE is given and the first
 * attempt failed with the delete-protected error. Reports "<path>
 * Deleted" (progress, suppressed by QUIET) or "<path>  Not Deleted:
 * ..." (failure, always shown) to the console. Returns TRUE on
 * success. */
static BOOL delete_one(CONST_STRPTR path, struct FileInfoBlock *fib, struct DeleteOpts *opts)
{
    if (DeleteFile((STRPTR)path))
        goto ok;

    if (opts->force) {
        LONG err = IoErr();
        if (err == ERROR_DELETE_PROTECTED || err == ERROR_WRITE_PROTECTED) {
            SetProtection((STRPTR)path, fib->fib_Protection & ~FIBF_DELETE);
            if (DeleteFile((STRPTR)path))
                goto ok;
        }
    }

    print_not_deleted(opts->console, path, IoErr());
    escalate(opts, RETURN_FAIL);
    return FALSE;

ok:
    if (!opts->quiet && opts->console) {
        wr(opts->console, path);
        wr(opts->console, (STRPTR)"  Deleted\n");
    }
    return TRUE;
}

/* Per-recursion-level scratch for delete_directory_contents() --
 * heap-allocated (see below), not stack-allocated, so this doesn't
 * compound with recursion depth (see the file header comment and
 * spec/dos-library-gotchas.md). */
struct DeleteScratch {
    struct FileInfoBlock fib;
    UBYTE path[256];
};

/* A real bug caught here: the separator was unconditionally inserted
 * regardless of `dir`'s own last character, so a dir argument ending
 * in ':' or '/' (a bare volume/device root, or an already-terminated
 * path) produced e.g. "RAM:/file" -- in AmigaDOS, a '/' immediately
 * after ':' means "parent of root", which is invalid. Now skips the
 * separator when it's already implied (found via the 2026-07-24 code
 * review, shared verbatim across six commands -- see provenance.md). */
static void join_path(UBYTE *buf, LONG bufsize, CONST_STRPTR dir, CONST_STRPTR name)
{
    LONG dlen = strlen((char *)dir);
    LONG nlen = strlen((char *)name);
    BOOL need_sep = dlen > 0 && dir[dlen - 1] != ':' && dir[dlen - 1] != '/';

    if (dlen > bufsize - 2)
        dlen = bufsize - 2;
    CopyMem((APTR)dir, buf, dlen);
    if (need_sep)
        buf[dlen++] = '/';
    if (dlen + nlen >= bufsize)
        nlen = bufsize - dlen - 1;
    CopyMem((APTR)name, buf + dlen, nlen);
    buf[dlen + nlen] = '\0';
}

/* Empties `dirpath` (recursing bottom-up into subdirectories, deepest
 * content first) so it can then be deleted itself by the caller --
 * DeleteFile() itself refuses a non-empty directory. Without ALL, this
 * does not touch anything: a directory with any entry at all is left
 * alone entirely (oracle-confirmed -- "if you try to delete a
 * directory that contains files, an error is shown", no partial
 * deletion), matching plain DeleteFile()'s own all-or-nothing refusal.
 * Returns TRUE if the directory is now actually empty and safe to
 * delete (which without ALL only happens when it already was). */
static BOOL delete_directory_contents(BPTR lock, CONST_STRPTR dirpath, struct DeleteOpts *opts)
{
    struct DeleteScratch *s;
    BOOL ok = TRUE;

    s = AllocMem(sizeof(*s), MEMF_ANY);
    if (!s)
        return FALSE;

    if (!Examine(lock, &s->fib)) {
        FreeMem(s, sizeof(*s));
        return FALSE;
    }

    if (!opts->all) {
        BOOL has_entry = ExNext(lock, &s->fib);
        FreeMem(s, sizeof(*s));
        return !has_entry;
    }

    while (ExNext(lock, &s->fib)) {
        join_path(s->path, sizeof(s->path), dirpath, s->fib.fib_FileName);

        if (s->fib.fib_DirEntryType > 0) {
            BPTR sub = Lock(s->path, ACCESS_READ);
            if (sub) {
                BOOL emptied = delete_directory_contents(sub, s->path, opts);
                UnLock(sub);
                if (!emptied || !delete_one(s->path, &s->fib, opts))
                    ok = FALSE;
            } else {
                ok = FALSE;
            }
        } else {
            if (!delete_one(s->path, &s->fib, opts))
                ok = FALSE;
        }
    }

    /* A real gap caught here: a genuine ExNext() error (not normal
     * end-of-scan) terminated this loop indistinguishably from a
     * clean finish, with `ok` left unchanged -- a mid-scan read error
     * silently reported success for a partially-deleted tree. Cache
     * IoErr() immediately after the loop exits (per
     * spec/dos-library-gotchas.md's IoErr-caching entry) and treat
     * anything but the expected ERROR_NO_MORE_ENTRIES as a failure. */
    if (IoErr() != ERROR_NO_MORE_ENTRIES)
        ok = FALSE;

    FreeMem(s, sizeof(*s));
    return ok;
}

int main(void)
{
    LONG args[ARG_COUNT];
    struct RDArgs *rdargs;
    struct DeleteOpts opts;
    STRPTR *filelist;
#define PATH_BUFSIZE 256
    char a_ap[sizeof(struct AnchorPath) + PATH_BUFSIZE + 3];
    struct AnchorPath *ap = (struct AnchorPath *)((ULONG)(a_ap + 3) & ~3UL);
    LONG i;
    BOOL broken = FALSE;

    for (i = 0; i < ARG_COUNT; i++)
        args[i] = 0;

    rdargs = ReadArgs((STRPTR)TEMPLATE, args, NULL);
    if (!rdargs) {
        print_fault_with_progname(IoErr());
        return RETURN_FAIL;
    }

    opts.all = args[ARG_ALL] ? TRUE : FALSE;
    opts.quiet = args[ARG_QUIET] ? TRUE : FALSE;
    opts.force = args[ARG_FORCE] ? TRUE : FALSE;
    opts.severity = RETURN_OK;
    opts.console = 0;
    opts.console_opened = FALSE;
    /* A real bug caught here: this used to only open the console when
     * QUIET was absent -- but per this file's own comments (and
     * oracle confirmation), QUIET suppresses only the "Deleted"
     * success line; "Not Deleted: ..." and "No file to delete" are
     * NOT suppressed by QUIET and must still print. With console left
     * NULL whenever QUIET was given, print_not_deleted()/
     * print_no_file_to_delete()'s own `if (!console) return;` guard
     * silently dropped those too. The console is now always opened;
     * QUIET only gates the "Deleted" line itself, below. */
    {
        struct Process *me = (struct Process *)FindTask(NULL);
        opts.console = me->pr_CES;
        if (!opts.console) {
            opts.console = Open((STRPTR)"*", MODE_OLDFILE);
            /* Only set TRUE on an actual successful Open -- it used to
             * be set unconditionally, so a failed Open left
             * console_opened TRUE with opts.console still 0, and the
             * eventual cleanup called Close(0). */
            if (opts.console)
                opts.console_opened = TRUE;
        }
    }

    filelist = (STRPTR *)args[ARG_FILE];

    ap->ap_BreakBits = SIGBREAKF_CTRL_C;
    ap->ap_Flags = 0;
    ap->ap_Strlen = PATH_BUFSIZE;

    for (i = 0; filelist[i] && !broken; i++) {
        LONG err = MatchFirst(filelist[i], ap);
        BOOL found_any = FALSE;

        while (err == 0) {
            D_S(struct FileInfoBlock, fib);
            found_any = TRUE;
            CONST_STRPTR matchpath = (STRPTR)ap->ap_Buf;
            *fib = ap->ap_Info;

            if (fib->fib_DirEntryType > 0) {
                BPTR sub = Lock(matchpath, ACCESS_READ);
                if (sub) {
                    BOOL emptied = delete_directory_contents(sub, matchpath, &opts);
                    UnLock(sub);
                    if (!emptied) {
                        print_not_deleted(opts.console, matchpath, ERROR_DIRECTORY_NOT_EMPTY);
                        escalate(&opts, RETURN_FAIL);
                    } else {
                        delete_one(matchpath, fib, &opts);
                    }
                } else {
                    escalate(&opts, RETURN_FAIL);
                }
            } else {
                delete_one(matchpath, fib, &opts);
            }

            err = MatchNext(ap);
            if (err == ERROR_BREAK) {
                broken = TRUE;
                escalate(&opts, RETURN_FAIL);
                break;
            }
        }

        /* A real gap caught here: Ctrl-C landing before/at the very
         * first match of this FILE argument (surfaced directly from
         * MatchFirst() above, not MatchNext()) was completely
         * unhandled -- the while loop body never runs when err is
         * already nonzero, and the generic failure branch below
         * explicitly excludes ERROR_BREAK, so neither `broken` nor
         * `opts.severity` was ever touched and the outer FILE loop
         * silently moved on to the next argument, unlike the
         * MatchNext()-surfaced break case just above. The `!broken`
         * guard avoids double-escalating when this err==ERROR_BREAK
         * already came from that MatchNext() path instead. */
        if (err == ERROR_BREAK && !broken) {
            broken = TRUE;
            escalate(&opts, RETURN_FAIL);
        }

        /* ERROR_NO_MORE_ENTRIES covers two different situations --
         * amigados-rkrm, pattern-matching.md: a non-wildcard name that
         * doesn't exist gets ERROR_OBJECT_NOT_FOUND directly from
         * MatchFirst(), but a wildcard pattern matching nothing at all
         * *also* surfaces as ERROR_NO_MORE_ENTRIES from MatchFirst()
         * itself -- indistinguishable, on the error code alone, from
         * MatchNext() ending normally after at least one real match.
         * `found_any` (set the moment the loop body first runs)
         * disambiguates: no match at all (either error code, with
         * found_any still FALSE) means "No file to delete" and
         * RETURN_WARN, oracle-confirmed as a genuinely different,
         * milder severity than every other failure this command
         * reports (see provenance/delete.md). */
        if (!found_any && (err == ERROR_OBJECT_NOT_FOUND || err == ERROR_NO_MORE_ENTRIES)) {
            print_no_file_to_delete(opts.console);
            escalate(&opts, RETURN_WARN);
        } else if (err != ERROR_NO_MORE_ENTRIES && err != ERROR_BREAK) {
            print_not_deleted(opts.console, (STRPTR)filelist[i], err);
            escalate(&opts, RETURN_FAIL);
        }
        MatchEnd(ap);
    }

    if (opts.console_opened)
        Close(opts.console);

    FreeArgs(rdargs);
    return opts.severity;
}
