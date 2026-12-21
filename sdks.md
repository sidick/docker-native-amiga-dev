# SDKs in the image

*Inventory, 21 Dec 2026.* Starting point for the SDK work: what the GCC 16.2 package already
carries. Nothing here has had its licence checked yet; see "Open questions" at the end.

The shared image runs AmigaPorts' native GCC 16.2-rc28. That package was built with every SDK
AmigaPorts defines (`sdk/*.sdk` at tag `v16.2-rc28`, 30 of them), so their headers, autodocs,
guides and link libraries are already in the compiler's include and library paths. No `-I` or
`-L` is needed: `#include <proto/reqtools.h>` just works with `gcc`, `g++` and the
`m68k-amigaos-*` names.

Beyond those 30, the package ships NDK 3.2 (`m68k-amigaos/ndk-include`, `ndk/lib`), a Kickstart 1.3
variant of the headers (`ndk13-include`), libnix, newlib, ixemul, clib2, libdebug and pthreads
(`libpthread.a`), SDI (a macro header set for portable compilers), and the network headers for
AmiTCP-style `bsdsocket` use (`libsocket.a` in libnix).

## What was checked

- Every file each SDK definition lists was looked up in the shipped package: **all 30 SDKs are
  present** (the only partial one, `pccard`, lacks 1 of 5 files).
- All 33 `proto/*.h` headers in the package compile (`gcc -fsyntax-only`) from the image, once the
  types they depend on are included first; the three that failed in isolation (`amisslmaster.h`,
  `guigfx_lib.h`, `whatis.h`) need `<utility/tagitem.h>` or `<libraries/whatis.h>` ahead of them, as
  in any real program.
- Nothing yet links against or runs a program that opens one of these libraries: the libraries
  themselves (`muimaster.library`, `amissl.library`, ...) are not in the image, only the developer
  files. They exist on a real Amiga or an emulator; volamos does not provide them.

## The 30 SDKs

Version, source and hash are from AmigaPorts' definitions. "Upstream hash" says whether AmigaPorts
pins the archive by SHA-256 (the two `no` entries are git checkouts).

| SDK | Version | What it is | Upstream source | Upstream hash | `proto/` headers | Docs and guides |
|---|---|---|---|---|---|---|
| `ahi` | 6.0 | retargetable audio library | http://aminet.net/driver/audio/m68k-amigaos-ahidev.lha | yes | `ahi.h`, `ahi_sub.h` | ahi.doc, ahi_sub.doc, ahi.guide, ahi_sub.guide, ahidev.guide |
| `amissl` | 6.2 | AmiSSL, OpenSSL 4.x for AmigaOS | https://github.com/jens-maus/amissl/releases/download/6.2/AmiSSL-6.... | yes | `amissl.h`, `amisslmaster.h` | amissl.doc, amisslmaster.doc |
| `camd` | 37.1 | CAMD developer kit for MorphOS | http://aminet.net/dev/c/camd-morphos-dev.lha | yes | `camd.h` | - |
| `cd32` | 40.15 | Commodore CD32 developer kit | https://www.cd32-allianz.de/downloads/software/CD32_DeveloperKit.lha | yes | - | - |
| `cdplayer` | 37 | Library to play audio from scsi-cdrom | http://aminet.net/dev/misc/CDPlayerlib37.lha | yes | `cdplayer.h` | cdplayer.doc, cdplayer.guide |
| `cdtv` | 2.0 | Commodore CDTV developer kit | https://www.cd32-allianz.de/downloads/software/CDTV_DeveloperKit.lha | yes | - | - |
| `cgx` | 4.2 | CyberGraphX retargetable graphics system | http://aminet.net/dev/misc/CGraphX-DevKit.lha | yes | `cybergraphics.h` | cybergraphics.doc |
| `codesets` | 6.22 | codesets.library, character set conversion | https://github.com/jens-maus/libcodesets/releases/download/6.22/cod... | yes | `codesets.h` | codesets.doc |
| `doomsound` | 38.0 | New Sound & Music Libraries for DOOM ports | http://aminet.net/game/shoot/DoomSndLibs.lha | yes | - | - |
| `filesysbox` | 54.10 | A set of C macro/defines to make amiga development easier. | git://github.com/salass00/filesysbox:V54.10 | no | `filesysbox.h` | - |
| `guigfx` | 20.0 | Application layer for pixel graphics | http://aminet.net/dev/misc/guigfxlib.lha | yes | - | guigfx.doc, guigfx.guide |
| `mcc_betterstring` | 11.36 | BetterString custom class for MUI | http://aminet.net/dev/mui/MCC_BetterString-11.36.lha | yes | - | MCC_BetterString.doc, MCC_HotkeyString.doc |
| `mcc_guigfx` | 19.2 | Guigfx MUI custom class | http://aminet.net/dev/mui/MCC_Guigfx.lha | yes | - | MCC_Guigfx.doc |
| `mcc_nlist` | 0.128 | NList custom classes for MUI | http://aminet.net/dev/mui/MCC_NList-0.128.lha | yes | - | MCC_NBalance.doc, MCC_NFloattext.doc, MCC_NList.doc, MCC_NListtree.doc, MCC_NListview.doc, NList_mcc.doc |
| `mcc_texteditor` | 15.56 | TextEditor custom class for MUI | http://aminet.net/dev/mui/MCC_TextEditor-15.56.lha | yes | - | MCC_TextEditor.doc, MCC_TextEditor.guide |
| `mcc_thebar` | 26.22 | Next Generation Toolbar MUI Custom Class | http://aminet.net/dev/mui/MCC_TheBar-26.22.lha | yes | - | MCC_TheBar.doc |
| `mhi` | 1.2 | mhi.library | http://aminet.net/driver/audio/mhi_dev.lha | yes | `mhi.h` | mhi.doc, MHI_Developer.guide |
| `mmu` | 47.12.1 | m68k MMU control library | http://aminet.net/docs/misc/MuManual.lha | yes | `68040.h`, `68060.h`, `680x0.h`, `disassembler.h` | 68040.doc, 68060.doc, 680x0.doc, disassembler.doc, exceptions.doc, fpsp.doc, memory.doc, mmu.doc, mmuexternals.doc, mmures.doc, 68040.guide, 68060.guide, 680x0.guide, disassembler.guide, fpsp.guide, memory.guide, mmu.guide, mmures.guide |
| `mui` | 5.0-2020R3 | Magic User Interface | https://github.com/amiga-mui/muidev/releases/download/MUI-5.0-2020R... | yes | - | MCC_Aboutbox.doc, MCC_BetterBalance.doc, MCC_Busy.doc, MCC_ColorSlider.doc, MCC_Crawling.doc, MCC_GIFAnim.doc, MCC_Hyperlink.doc, MCC_Lamp.doc, MCC_Listtree.doc, MCC_NumericList.doc, MCC_NumericString.doc, MCC_Popplaceholder.doc, MCC_Rawimage.doc, MCC_Urltext.doc, MUI_Application.doc, MUI_Area.doc, MUI_Argstring.doc, MUI_Balance.doc, MUI_Bitmap.doc, MUI_Bodychunk.doc, MUI_Boopsi.doc, MUI_Coloradjust.doc, MUI_Colorfield.doc, MUI_Cycle.doc, MUI_Datamap.doc, MUI_Dataspace.doc, MUI_Dirlist.doc, MUI_Dtpic.doc, MUI_Family.doc, MUI_Floattext.doc, MUI_Fontdisplay.doc, MUI_Gadget.doc, MUI_Gauge.doc, MUI_Group.doc, MUI_Image.doc, MUI_Keyadjust.doc, MUI_Knob.doc, MUI_List.doc, MUI_Listview.doc, MUI_Mccprefs.doc, MUI_Menu.doc, MUI_Menuitem.doc, MUI_Menustrip.doc, MUI_Notify.doc, MUI_Numeric.doc, MUI_Numericbutton.doc, MUI_Objectmap.doc, MUI_Palette.doc, MUI_Pendisplay.doc, MUI_Pixmap.doc, MUI_Popasl.doc, MUI_Poplist.doc, MUI_Popobject.doc, MUI_Poppen.doc, MUI_Popscreen.doc, MUI_Popstring.doc, MUI_Process.doc, MUI_Prop.doc, MUI_Rectangle.doc, MUI_Register.doc, MUI_Scale.doc, MUI_Scrollbar.doc, MUI_Scrollgroup.doc, MUI_Semaphore.doc, MUI_Slave.doc, MUI_Slider.doc, MUI_String.doc, MUI_Text.doc, MUI_Textdata.doc, MUI_Title.doc, MUI_Virtgroup.doc, MUI_Volumelist.doc, muimaster.doc |
| `openpci` | 40.16.1 | OpenPCI library development files | https://aminet.net/driver/other/openpci68k.lha | yes | `openpci.h` | openpci.doc, PCI.guide |
| `p96` | 3.6.1 | P96 retargetable graphics system | https://aminet.net/dev/misc/P96Develop.lha | yes | `Picasso96.h` | Picasso96API.doc |
| `p96card` | 3.6.1 | P96 graphics card driver development files | https://aminet.net/dev/misc/P96CardDevelop.lha | yes | `Picasso96_card.h`, `Picasso96_chip.h` | - |
| `pccard` | 1.1 | Library to parse PC Card information | http://aminet.net/util/libs/pccard.lha | yes | - | - |
| `poseidon` | 1.31 | poseidon usb stack | https://dump.platon42.de/files/PoseidonDev.lha | yes | `poseidon.h`, `usbclass.h` | lowlevel.doc, poseidon.doc, usbclass.doc, usbhardware.doc |
| `render` | 40.8 | Image processing kernel | http://aminet.net/dev/misc/renderlib.lha | yes | - | render.doc, render.guide |
| `reqtools` | 2.9 | reqtools.library | http://aminet.net/util/libs/ReqToolsDev.lha | yes | `reqtools.h` | ReqTools.guide |
| `sdi` | 1.7 | A set of C macro/defines to make amiga development easier. | git://github.com/AmigaPorts/SDI | no | - | - |
| `warp3d` | 4.2 | Driver system for 3D hardware on the Amiga | http://aminet.net/dev/misc/Warp3DDev-4.2a.lha | yes | - | Warp3D.doc, Warp3D.guide, Warp3D_Devel.guide |
| `whatis` | 4.0 | Shared lib that recognizes file types | http://aminet.net/util/cli/WhatIs.lha | yes | - | - |
| `xad` | V12.1 | Powerful unarchiving tool | http://aminet.net/util/arc/xadmasterdev.lha | yes | `xadmaster.h`, `xadmaster_lib.h` | xadmaster.doc, xadsub.doc, xadmaster.guide |

A `-` in the `proto/` column means no header of the same name was matched by my script, not that none
exists: MUI, Warp3D, render and guigfx have theirs under other names (`muimaster.h`, `Warp3D.h`,
`render_lib.h`, ...). Matching is by file name against each SDK's file list, so treat the columns as a
guide and the package's `include/` directory as the authority.

## Link libraries in the package

Most of these SDKs need no link library: their `proto/` headers call the library through inline
stubs, and the program opens the library at run time. The libraries that are linked in are:

| Library | For |
|---|---|
| `libmui.a` | MUI helper functions |
| `libamisslauto.a`, `libamisslstubs.a` | AmiSSL (OpenSSL 4.x): auto-opening and stubs |
| `libpthread.a` | POSIX threads |
| `libdebug.a` | debug output (kprintf and friends) |
| `libamiga.a`, `libstubs.a`, `libnix`, `libm`, `libc`, `libg` | the C and system support libraries |

## Using them

```sh
amiga gcc -O2 requester.c -o requester          # <proto/reqtools.h> found automatically
amiga gcc -O2 secure.c -o secure -lamisslauto   # AmiSSL
amiga gcc -O2 app.c -o app -lmui                # MUI helpers
```

Programs that open `muimaster.library`, `reqtools.library` and the rest cannot run under volamos
(it implements the system libraries, not third-party ones), so they are for building and then
running on an Amiga or an emulator.

## Licences (read from the archives, 21 Dec 2026)

Each pinned archive was downloaded, its SHA-256 checked against AmigaPorts' value (all matched), and every licence,
readme and notice read. This is a plain reading of the text, not legal advice. Four agents did the reading; I have not
read the archives again myself.

| Tier | Meaning | SDKs |
|---|---|---|
| 1 | keep, with notices | `sdi`, `amissl`, `codesets`, `mcc_betterstring`, `mcc_nlist`, `mcc_texteditor`, `mcc_thebar`, `pccard`, `p96`, `p96card`, `render`, `guigfx`, `ahi`, `filesysbox`, `warp3d` (15) |
| 2 | whole archive only: fetch it complete | `mui`, `mmu`, `openpci`, `reqtools` (4) |
| 3 | no stated grant: fetch, do not ship | `cgx`, `mcc_guigfx`, `mhi`, `camd`, `doomsound`, `cdplayer`, `xad`, `whatis` (8) |
| 4 | restricted: do not ship | `cd32`, `cdtv`, `poseidon` (3) |

| SDK | Terms found | Tier |
|---|---|---|
| `sdi` | Public domain (README and every header: 'Distribution: PD') | 1 |
| `amissl` | Apache-2.0, stated in each header and the docs; the SDK ships no LICENSE file, so the text must be added | 1 |
| `codesets` | LGPL-2.1+ (COPYING in the archive, notice in headers) | 1 |
| `mcc_betterstring` | LGPL-2.1 (COPYING and headers) | 1 |
| `mcc_nlist` | LGPL-2.1 | 1 |
| `mcc_texteditor` | LGPL-2.1 | 1 |
| `mcc_thebar` | LGPL-2.1 (not every Developer file carries the header) | 1 |
| `pccard` | Library GPL-2+; headers LGPL-2.1+; proto/inline headers carry no notice. The archive is pccard 2.2, not 1.1 as AmigaPorts labels it | 1 |
| `p96` | CC-BY 4.0 (readme): attribution required; some headers also say 'All Rights Reserved' (Kneer and Abt, 1996-98) | 1 |
| `p96card` | CC-BY 4.0 (readme), same caveat | 1 |
| `render` | BSD with the advertising clause (TEK neoscientists, COPYING) | 1 |
| `guigfx` | BSD with the advertising clause (same text as render) | 1 |
| `ahi` | '(L)GPL:ed' per the author, GPL and LGPL texts in the archive; headers say 'All Rights Reserved' with no grant of their own | 1 |
| `filesysbox` | Sources APL 1.1 (AROS licence, MPL-based); the SDK headers carry no notice, presumably the same licence | 1 |
| `warp3d` | Free to redistribute provided the package is free, not sold for profit, and 'README Developer' is included | 1 |
| `mui` | Developer archive may be redistributed 'complete and unmodified', not sold for profit; the package carries only parts of it | 2 |
| `mmu` | THOR-Software Licence v2: whole archive unmodified; a commercial organisation needs written permission if any payment is involved | 2 |
| `openpci` | THOR-Software Licence v3: whole archive verbatim; same commercial clause | 2 |
| `reqtools` | Freely distributable, but 'the entire package must be distributed as one whole', unmodified, nominal fee only | 2 |
| `cgx` | No licence text at all (credits only) | 3 |
| `mcc_guigfx` | No licence text; docs call it a 'public custom class' | 3 |
| `mhi` | No licence text anywhere | 3 |
| `camd` | No licence text; a MorphOS port of Commodore's CAMD headers | 3 |
| `doomsound` | No licence text (a 1998 credit line); only needed by Doom ports | 3 |
| `cdplayer` | 'Freeware, copyright stays with me', 'alle Rechte reserviert' (all rights reserved); no explicit redistribution grant | 3 |
| `xad` | Shareware for the library with 'no usage restrictions'; nothing about redistributing the headers; some sources GPL | 3 |
| `whatis` | Only 'Copyrighted but Freely Redistributable' in a catalogue file; no terms | 3 |
| `cd32` | Commodore/Amiga Inc. copyright, no grant; three files marked confidential or for licensed developers only | 4 |
| `cdtv` | Commodore copyright, some headers 'CONFIDENTIAL and PROPRIETARY'; no grant | 4 |
| `poseidon` | 'PLEASE DO NOT REDISTRIBUTE' in the readme; headers 'All Rights Reserved' | 4 |

**Tier 1** is allowed with conditions we can meet: keep the copyright notices and licence texts with the files, and for the LGPL/GPL items
keep the licence text (the SDK archives carry developer files, not the library binaries we would owe source for). Several archives lack a
licence file (AmiSSL's Apache text, for one), so the text has to be added. P96 and the BSD pair add an attribution or advertising condition.
Warp3D's "not sold for profit" and AHI's headers ("All Rights Reserved" beside an (L)GPL statement) are judgement calls.

**Tier 2** allows redistribution only of the complete, unmodified archive. The GCC package unpacks just headers, docs and libraries from
them, so it does not fit. They would be fetched whole from the official source.

**Tier 3** states no grant (or only an implied one). **Tier 4** is explicit: Commodore's CD32 and CDTV kits carry confidentiality text and
Poseidon says not to redistribute.

None of this changes the image yet. Where the package carries tier 2-4 files, they are in the shared image today (as AmigaPorts ships them).

## Options for the shared image

The SDK files are mixed into the GCC 16.2 package's `include`, `lib`, `doc` and `guide` directories, and
only that compiler sees them. Two separate problems follow: some SDKs should not ship (tiers 2-4), and the
others should be usable from more than one compiler.

**Taking tier 2-4 SDKs out**
- *A. Prune the shipped package.* Remove each SDK's files, using the file lists in AmigaPorts' `.sdk`
  definitions. Quick, but the lists name files in the SDK archives, not where they landed, so some files
  would be missed or shared names removed by mistake.
- *B. Build the 16.2 package ourselves, with only the chosen SDKs* (as `tools/gcc65` already does for
  GCC 6.5): pinned commits, a manifest, source archives, and the licence texts added where an archive has
  none. Precise and reproducible, and it also supplies the source and licence statement that the 16.2 part
  still lacks. It costs a long build (the 6.5 build took about ten minutes of compile time) and a larger
  release asset.

**Making SDKs usable from several compilers**
- Move the kept SDKs into a shared tree (for example `/opt/amiga/sdk/<name>/{include,lib,doc}`) mapped to
  an assign (`SDK:`) that each compiler's configuration and wrapper add to its include path.
- Record, per compiler, which SDKs it can use, and test it. GCC 6.5 can use the 16.2 headers; DICE and GCC
  2.95 cannot use NDK 3.2 headers at all (see above), so they would need headers they can parse.
- Tier 2-4 SDKs would be installed into the same tree by a fetch step that takes the archive whole from
  its official source (the user's own download), so the same `-I SDK:...` path works for them.

## The GCC 16.2 package's own SDKs

The 16.2 package is kept as AmigaPorts ships it, with all 30 SDKs in its own directories, so the 11 SDKs of
tiers 3 and 4 are in the image through it. The part carries a notice saying so
(`NOTICE-SDKS.txt`, printed by `native-parts --licences`) and its `basis` line in `native-parts` says that
the SDK licences are not all clear. Pruning them (the per-SDK file lists from `sdk-build` would make that exact)
is possible later.

## The shared tree (built 21 Dec 2026)

`/opt/amiga/sdk` (part `sdk`, built by `build.py sdk-build` from `tools/sdk`) holds the 19 tier 1 and
tier 2 SDKs, installed with AmigaPorts' own SDK installer into one tree for every compiler:
538 files, no conflicts between SDKs, 16.5 MB as a release asset, plus the 17 original archives
whole (15 MB), the file list of each SDK and the licence texts found in each archive. The 16.2
package is left as it is, with its own copies of all 30 SDKs, for simplicity (so the tier 3 and
4 SDKs are still in the image through it, as they are in AmigaPorts' release).

Found while building it:
- The installer expects a real sysroot's directory skeleton (`include/lvo`, ...), the patch files
  named by `patch :` lines (Picasso96, Guigfx, MUI) and the `symlink` steps (MUI's
  `proto/muimaster.h`). Dropping any of them gave an SDK that installed but did not compile.
- Each SDK's own `libstubs.a` would shadow the compiler's `libstubs.a` on `-L`, which broke every link
  with `undefined reference to DOSBase`. The merged stub library is named `libsdkstubs.a` instead.

Which compilers use it (tested with a ReqTools program; GCC 6.5 also with all proto headers and a MUI program):

| Compiler | Result |
|---|---|
| GCC 16.2 | its own package copies (unchanged) |
| GCC 6.5 | works; flags `-idirafter SDK:include -LSDK:lib` in its wrapper |
| SAS/C | works with its own NDK headers; `INCLUDEDIR=SDK:include` in its wrapper |
| vbcc | works with NDK 3.2 from the GCC 16.2 package (`NDK:`) and `-ISDK:include`, both in its wrapper |
| DICE | does not: NDK 3.2's `__stdargs` |
| GCC 2.95 | does not: NDK 3.2's `dosextens.h` |

## Open questions

1. **Licences.** Surveyed above: 15 SDKs are fine with conditions, 4 need the whole archive, 8 state
   no grant and 3 are restricted. What to do about the 15 that are not (tiers 2-4) is set out in
   "Options for the shared image" above; nothing has been removed yet.
2. **Staleness.** Aminet files get replaced in place; the SHA-256 values above are AmigaPorts'
   at v16.2-rc28.
3. **Other compilers (tested 21 Dec, partly).** The headers choose glue by compiler:
   `proto/*.h` includes `inline/*.h` for GCC, `inline/*_protos.h` for vbcc and
   `pragmas/*_pragmas.h` for anything else (SAS/C, DICE), and all three sets are in the package.
   Compiling a small ReqTools program against the package's trees (`-I` for `include` and
   `ndk-include`):
   - GCC 16.2: works (its own tree).
   - GCC 6.5 (the source-built package, which lacks AHI and CyberGraphX): works, with only
     harmless warnings, so the 16.2 SDK headers can be shared with it.
   - DICE: fails. NDK 3.2's `exec_protos.h` uses `__stdargs`, which DICE does not know, so DICE
     cannot use NDK 3.2 headers unchanged, and so not the SDKs that include them.
   - GCC 2.95: fails inside NDK 3.2's `dosextens.h`.
   - vbcc and SAS/C: not tried yet.
   So "an SDK usable from every compiler" is not free: a compiler needs system headers it can
   parse, and the SDK headers sit on top of them. Where it fails, the compiler would need its own
   NDK-era headers plus SDK headers that compile against them, and that is per-pair work.
   Design consequence: SDKs should live in a shared area (not inside the GCC 16.2 part), with a
   recorded, tested list of which compilers can use which, not an assumption.
4. **Which belong in the shared image** if any turn out not to be redistributable: remove from the
   package with a `[[remove]]` step and offer an `amiga-sdk add`-style fetch for those.

