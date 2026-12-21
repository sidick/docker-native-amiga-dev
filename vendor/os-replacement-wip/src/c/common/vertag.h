/* $VER: version-tag convention every real Amiga binary carries, readable
 * by the VERSION command (Format: VERSION <file> FILE FULL -> prints
 * "<name> <version>.<revision> (<date>)", pulled straight from this
 * string -- amigados-command-reference skill, VERSION entry).
 *
 * The leading NUL disambiguates the real tag from any other occurrence
 * of the literal text "$VER:" in the binary (e.g. in a string constant),
 * matching the convention seen in every original Commodore file this
 * project has inspected (e.g. "exec 40.10 (15.7.93)", "AUX 40.1
 * (31.8.93)"). __attribute__((used)) stops the linker discarding an
 * otherwise-unreferenced string.
 *
 * Date format: dd.mm.yy -- day and month are always two digits, with a
 * leading zero if needed (e.g. "22.07.26", not "22.7.26").
 *
 * Usage: VERTAG("Name X.Y (dd.mm.yy)");
 */
#ifndef HARNESS_VERTAG_H
#define HARNESS_VERTAG_H

#define VERTAG(s) \
    static const char __attribute__((used)) __verstag[] = "\0$VER: " s

#endif
