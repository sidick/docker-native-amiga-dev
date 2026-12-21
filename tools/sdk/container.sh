#!/bin/bash
# Runs inside the build container (see build.py sdk-build): installs each SDK with AmigaPorts'
# installer into a prefix of its own, then merges the prefixes into one tree and records, per
# SDK, the files it owns, the original archive and the licence texts found in it.
#
#   container.sh SDK...
# Mounts: /w = work (tc.tar.xz, dl/, projects/, licence/), /ap = tools/sdk/amigaports (read-only),
#         /out = output. Output: /out/sdk/{m68k-amigaos,FILES,archives,licences,MANIFEST.txt}.
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq rsync git xz-utils patch >/dev/null 2>&1

TC=/opt/tc
mkdir -p $TC && tar -xJf /w/tc.tar.xz -C $TC --strip-components=1
test "$($TC/bin/m68k-amigaos-gcc -dumpmachine)" = m68k-amigaos

cp -r /ap /work && cd /work
mkdir -p download projects
cp /w/dl/* download/ 2>/dev/null || true
[ -d /w/projects ] && cp -r /w/projects/. projects/

export LHA_FOR_BUILD=$TC/bin/lha SFDC_FOR_BUILD=$TC/bin/sfdc FD2SFD_FOR_BUILD=$TC/bin/fd2sfd
export TARGET_CC_FOR_BUILD=$TC/bin/m68k-amigaos-gcc TARGET_AR_FOR_BUILD=$TC/bin/m68k-amigaos-ar
export BUILD=/work/build

OUT=/out/sdk
rm -rf $OUT /out/prefix
mkdir -p $OUT/m68k-amigaos $OUT/FILES $OUT/archives $OUT/licences /out/prefix
: > $OUT/MANIFEST.txt
: > $OUT/CONFLICTS.txt
echo "# sdk  version  files  source  sha256" >> $OUT/MANIFEST.txt

for s in "$@"; do
    echo "=== $s"
    # The installer expects the sysroot's usual directories (include/lvo, include/proto, ...)
    # to exist, as in a real toolchain prefix. Give each SDK's empty prefix the same skeleton;
    # only files are ever recorded and merged, so empty directories leave no trace.
    ( cd $TC/m68k-amigaos && find . -type d ) | while read -r d; do
        mkdir -p "/out/prefix/$s/m68k-amigaos/$d"
    done
    if ! scripts/sdk-install "$s" "/out/prefix/$s" > "/tmp/$s.log" 2>&1; then
        echo "sdk-install $s FAILED:"; tail -15 "/tmp/$s.log"; exit 1
    fi
    # files and symbolic links (some descriptors make links, e.g. proto/muimaster.h)
    ( cd "/out/prefix/$s" && find . \( -type f -o -type l \) | sed 's#^\./##' | sort ) > "$OUT/FILES/$s.txt"
    n=$(wc -l < "$OUT/FILES/$s.txt")
    ver=$(sed -n 's/^Version:[[:space:]]*//p' "sdk/$s.sdk" | head -1)
    url=$(sed -n 's/^Url:[[:space:]]*//p' "sdk/$s.sdk" | head -1)
    sha=$(sed -n 's/^Sha256:[[:space:]]*//p' "sdk/$s.sdk" | head -1)
    echo "$s  ${ver:-?}  $n  ${url:-?}  ${sha:--}" >> $OUT/MANIFEST.txt

    # the original archive, kept whole
    case "$url" in
        git*) ;;
        *) f=$(basename "$url"); [ -f "download/$f" ] && cp "download/$f" "$OUT/archives/$f" ;;
    esac
    # licence texts found in the unpacked archive (or export)
    mkdir -p "$OUT/licences/$s"
    if [ -d "build/sdk/$s" ]; then
        ( cd "build/sdk/$s" && find . -type f \( -iname 'copying*' -o -iname 'licen[cs]e*' -o -iname 'copyright*' \
            -o -iname 'readme*' -o -iname '*.readme' -o -iname 'notice*' -o -iname 'read.me' -o -iname 'read me*' -o -iname 'disclaimer*' \) \
            -size -300k | sort | while read -r f; do
                flat=$(echo "${f#./}" | tr '/ ' '__')
                cp "$f" "$OUT/licences/$s/$flat"
            done )
    fi
    [ -f "/w/licence/$s"/* ] 2>/dev/null && cp /w/licence/$s/* "$OUT/licences/$s/" || true
done

# Merge the per-SDK prefixes into one sysroot-like tree. libstubs.a is an archive each SDK
# extends on its own, so those are merged member by member; any other file two SDKs both
# install is listed in CONFLICTS.txt (the first one wins).
M=$OUT/m68k-amigaos
mkdir -p /tmp/stubs
for s in "$@"; do
    P=/out/prefix/$s/m68k-amigaos
    while read -r f; do
        rel=${f#m68k-amigaos/}
        [ "$rel" = lib/libstubs.a ] && continue
        if [ -e "$M/$rel" ] || [ -L "$M/$rel" ]; then
            cmp -s "$P/$rel" "$M/$rel" || echo "$s: $rel differs from an earlier SDK's" >> $OUT/CONFLICTS.txt
        else
            mkdir -p "$(dirname "$M/$rel")"; cp -pP "$P/$rel" "$M/$rel"
        fi
    done < "$OUT/FILES/$s.txt"
    if [ -f "$P/lib/libstubs.a" ]; then
        mkdir -p "/tmp/stubs/$s" && ( cd "/tmp/stubs/$s" && $TC/bin/m68k-amigaos-ar x "$P/lib/libstubs.a" )
    fi
done
mkdir -p $M/lib
# Named libsdkstubs.a, not libstubs.a: a compiler has a libstubs.a of its own, and the linker
# uses the first one it finds, so a second, SDK-only libstubs.a on -L would shadow it.
ar_members=$(find /tmp/stubs -name '*.o' | sort)
if [ -n "$ar_members" ]; then
    rm -f $M/lib/libsdkstubs.a
    echo "$ar_members" | while read -r o; do $TC/bin/m68k-amigaos-ar r $M/lib/libsdkstubs.a "$o"; done
fi
echo "merged: $(find $M -type f | wc -l) files; conflicts: $(wc -l < $OUT/CONFLICTS.txt)"
