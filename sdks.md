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

## Open questions

1. **Licences.** Each of these archives has its own terms. AmigaPorts redistributes them in its
   release package, and so would this image; the proposal expected many of them to be "fetch or
   user-supplied". Needs the same read-the-licence-file survey as the compilers had.
   Likely awkward: the CD32 and CDTV developer kits (Commodore material hosted by a third
   party), P96 and CyberGraphX, Poseidon, Warp3D, MUI.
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

