#!/usr/bin/env python3
"""Stage Amiga parts into an image tree, then build the Docker image.

    build.py list                          list parts and their source kinds
    build.py hash ID                       download a part's sources, print size and sha256
    build.py stage [--with ID]... [--provide ID=DIR]...
    build.py image [--tag T] [--publish] [--with ID]... [--provide ID=DIR]...
    build.py check                         validate every part.toml (no network)

Parts live in parts/<id>/part.toml. A part's kind decides when it is built:

    bundled   in every build; its files may be redistributed
    fetched   only with --with ID; downloaded from the official source
    provided  only with --provide ID=DIR; copied from the user's own files

`image --publish` refuses to build if any fetched or provided part is
included, because such an image must not be redistributed.

Requires: Python 3.11+, the `lha` command (lhasa) for .lha archives, and
docker for `image`. Stdlib only.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(ROOT, "parts")
RUNTIME_DIR = os.path.join(ROOT, "runtime")
BUILD_DIR = os.path.join(ROOT, "build")
STAGE_DIR = os.path.join(BUILD_DIR, "stage")
DOCKERFILE = os.path.join(BUILD_DIR, "Dockerfile")
VOLAMOS_IMAGE_FILE = os.path.join(ROOT, "volamos-image")
CACHE_DIR = os.environ.get("NATIVE_CACHE", os.path.join(ROOT, ".cache"))
AMIGA = "opt/amiga"                      # inside the stage tree
LABEL_NS = "amiga.native"                # TODO: final name of the project
KINDS = ("bundled", "fetched", "provided")
# Commands that already exist on a Linux system; a wrapper with one of these
# names would shadow it, so it needs an explicit prefix.
RESERVED = {"as", "ld", "ar", "nm", "strip", "cc", "c++", "make", "sh", "cp", "mv",
            "rm", "ls", "cat", "echo", "type", "date", "wait", "which", "list"}


class BuildError(Exception):
    pass


def die(msg):
    print(f"build.py: error: {msg}", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------- parts ---

def load_parts():
    parts = {}
    if not os.path.isdir(PARTS_DIR):
        return parts
    for name in sorted(os.listdir(PARTS_DIR)):
        path = os.path.join(PARTS_DIR, name, "part.toml")
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as f:
            data = tomllib.load(f)
        part = data.get("part", {})
        pid = part.get("id")
        if pid != name:
            raise BuildError(f"{path}: part.id {pid!r} must equal the directory name {name!r}")
        parts[pid] = {"dir": os.path.dirname(path), "part": part,
                      "source": data.get("source", []), "link": data.get("link", []),
                      "copy": data.get("copy", []), "unpack": data.get("unpack", []), "remove": data.get("remove", []),
                      "write": data.get("write", []), "wrapper": data.get("wrapper", []),
                      "verify": data.get("verify", {}), "provided": data.get("provided", {})}
    return parts


def validate(parts):
    errors = []
    names = {}
    for pid, p in parts.items():
        part = p["part"]
        for key in ("name", "version", "kind", "licence"):
            if not part.get(key):
                errors.append(f"{pid}: part.{key} is required")
        if part.get("kind") not in KINDS:
            errors.append(f"{pid}: part.kind must be one of {KINDS}")
        if part.get("kind") in ("bundled", "fetched") and not p["source"]:
            errors.append(f"{pid}: {part.get('kind')} part needs at least one [[source]]")
        if part.get("kind") == "provided" and not p["provided"].get("files"):
            errors.append(f"{pid}: provided part needs [provided] files = [...]")
        for s in p["source"]:
            for key in ("url", "sha256", "size"):
                if not s.get(key):
                    errors.append(f"{pid}: [[source]] {s.get('url', '?')} needs {key}")
        if not p["wrapper"] and not part.get("data"):
            errors.append(f"{pid}: at least one [[wrapper]] is required (or part.data = true)")
        for w in p["wrapper"]:
            if not w.get("name") or not (w.get("program") or w.get("script")):
                errors.append(f"{pid}: every [[wrapper]] needs a name and a program or a script")
                continue
            for n in [w["name"]] + list(w.get("aliases", [])):
                if n in RESERVED:
                    errors.append(f"{pid}: wrapper name {n!r} would shadow a system command; "
                                  f"use a prefix such as 'ami-{n}'")
            if w["name"] in names:
                errors.append(f"wrapper name {w['name']!r} is claimed by both {names[w['name']]} and {pid}")
            names[w["name"]] = pid
    return errors


def select(parts, with_ids, provide):
    chosen = []
    for pid, p in parts.items():
        kind = p["part"]["kind"]
        if kind == "bundled":
            chosen.append(pid)
        elif kind == "fetched" and pid in with_ids:
            chosen.append(pid)
        elif kind == "provided" and pid in provide:
            chosen.append(pid)
    for pid in with_ids:
        if pid not in parts:
            die(f"--with {pid}: no such part")
        if parts[pid]["part"]["kind"] == "bundled":
            print(f"note: {pid} is bundled and always included", file=sys.stderr)
    for pid in provide:
        if pid not in parts or parts[pid]["part"]["kind"] != "provided":
            die(f"--provide {pid}: not a provided part")
    for pid, p in parts.items():
        if p["part"]["kind"] == "provided" and pid not in provide and pid in with_ids:
            die(f"{pid} is provided by you: use --provide {pid}=DIR")
    return chosen


# ---------------------------------------------------------------- fetch ---

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(source, pid):
    """Return the path of a verified copy of the source in the cache."""
    expect = source["sha256"]
    name = os.path.basename(source["url"].split("?")[0])
    cached = os.path.join(CACHE_DIR, expect, name)
    if os.path.isfile(cached) and sha256_of(cached) == expect:
        return cached
    os.makedirs(os.path.dirname(cached), exist_ok=True)
    last = "no URL tried"
    for url in [source["url"]] + list(source.get("mirrors", [])):
        tmp = cached + ".part"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "amiga-native-build/1"})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as out:
                shutil.copyfileobj(r, out)
        except Exception as e:  # network or HTTP error: try the next mirror
            last = f"{url}: {e}"
            continue
        size = os.path.getsize(tmp)
        digest = sha256_of(tmp)
        if (source.get("size") and size != source["size"]) or digest != expect:
            os.remove(tmp)
            last = (f"{url}: upstream changed or truncated ({size} bytes, sha256 {digest}; "
                    f"expected {source.get('size', '?')} bytes, {expect}). Not installed.")
            continue
        os.replace(tmp, cached)
        return cached
    raise BuildError(f"{pid}: could not fetch {source['url']}: {last}")


def extract(archive, fmt, dest):
    os.makedirs(dest, exist_ok=True)
    if fmt == "lha":
        # lhasa's `lha`; 7-Zip mangles names of linked files and truncated one
        # archive during Phase 0, so it is deliberately not used.
        if not shutil.which("lha"):
            raise BuildError("the 'lha' command (lhasa) is needed to unpack .lha archives")
        subprocess.run(["lha", f"-xqw={dest}", archive], check=True)
    elif fmt == "zip":
        with zipfile.ZipFile(archive) as z:
            z.extractall(dest)
    elif fmt == "tar":
        with tarfile.open(archive) as t:
            t.extractall(dest, filter="data")
    else:
        raise BuildError(f"unknown archive format {fmt!r}")


# ---------------------------------------------------------------- stage ---

def safe_join(base, rel):
    path = os.path.normpath(os.path.join(base, rel))
    if os.path.commonpath([base, path]) != os.path.normpath(base):
        raise BuildError(f"path {rel!r} escapes {base}")
    return path


def normalise_modes(root):
    """Make everything readable by any user (archives often unpack as 0600).

    The image runs as whatever user the caller passes with --user, so a part
    must not depend on who owns its files. Amiga binaries need only to be
    readable; directories need to be searchable.
    """
    for base, dirs, files in os.walk(root):
        os.chmod(base, 0o755)
        for name in files:
            path = os.path.join(base, name)
            if os.path.islink(path):
                continue
            mode = os.stat(path).st_mode
            os.chmod(path, 0o755 if mode & 0o100 else 0o644)


def stage_part(pid, p, provide, stage):
    pdir = os.path.join(stage, AMIGA, pid)
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
    os.makedirs(pdir)
    kind = p["part"]["kind"]
    if kind == "provided":
        src = provide[pid]
        for f in p["provided"]["files"]:
            if not os.path.exists(os.path.join(src, f)):
                raise BuildError(f"{pid}: provided directory {src} lacks {f}")
        shutil.copytree(src, pdir, dirs_exist_ok=True, symlinks=True)
    for s in p["source"]:
        archive = fetch(s, pid)
        fmt = s.get("format") or ("zip" if archive.endswith(".zip") else
                                  "tar" if archive.endswith((".tar.xz", ".tar.gz", ".tgz", ".tar")) else "lha")
        extract(archive, fmt, safe_join(pdir, s.get("into", ".")))
    for r in p["remove"]:
        target = safe_join(pdir, r["path"])
        if os.path.isdir(target) and not os.path.islink(target):
            shutil.rmtree(target)
        elif os.path.lexists(target):
            os.remove(target)
    for u in p["unpack"]:
        # an archive that was itself inside a source archive
        arc = safe_join(pdir, u["archive"])
        extract(arc, u.get("format") or ("zip" if arc.endswith(".zip") else "lha"),
                safe_join(pdir, u.get("into", ".")))
        if u.get("remove", True):
            os.remove(arc)
    for c in p["copy"]:
        src, dst = safe_join(pdir, c["from"]), safe_join(pdir, c["to"])
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True, symlinks=True)
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(src, dst)
    for l in p["link"]:
        dst = safe_join(pdir, l["path"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.lexists(dst):
            os.remove(dst)
        os.symlink(l["target"], dst)
    for w in p["write"]:
        dst = safe_join(pdir, w["path"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w") as f:
            f.write(w["content"])
        if w.get("executable"):
            os.chmod(dst, 0o755)
    # files/ is laid over the unpacked part first, so licence_files can name them
    if os.path.isdir(os.path.join(p["dir"], "files")):
        shutil.copytree(os.path.join(p["dir"], "files"), pdir, dirs_exist_ok=True, symlinks=True)
    normalise_modes(pdir)
    for rel in p["verify"].get("exists", []):
        if not os.path.lexists(safe_join(pdir, rel)):
            raise BuildError(f"{pid}: expected {rel} after staging but it is missing")
    # licence texts are copied next to the part's listing so the image can print them
    lic = os.path.join(stage, AMIGA, "licences", pid)
    os.makedirs(lic, exist_ok=True)
    for rel in p["part"].get("licence_files", []):
        src = safe_join(pdir, rel)
        if not os.path.isfile(src):
            raise BuildError(f"{pid}: licence file {rel} not found")
        shutil.copy(src, os.path.join(lic, os.path.basename(rel)))


# -------------------------------------------------------------- wrappers ---

WRAPPER = """#!/bin/sh
# generated by build.py from parts/{pid}/part.toml
exec /{amiga}/shared/amiga-run -x '/{amiga}/{pid}/{program}'{vargs}{pre} -- "$@"
"""

ALIAS = """#!/bin/sh
# generated by build.py: '{alias}' selects a {family} version.
# Set {var}=VERSION to choose; the default is {default}.
v=${{{var}:-}}
if [ -z "$v" ]; then v={default}; fi
case "$v" in
{cases}
*) echo "{alias}: no version '$v' installed (have: {have})" >&2; exit 127 ;;
esac
"""


def sel(p):
    """The version string a user types to pick this part (part.select, else part.version)."""
    return p["part"].get("select") or p["part"]["version"]


def shq(s):
    return "'" + s.replace("'", "'\\''") + "'"


def generate_wrappers(parts, chosen, stage):
    bindir = os.path.join(stage, AMIGA, "bin")
    if os.path.isdir(bindir):
        shutil.rmtree(bindir)
    os.makedirs(bindir)
    claims = {}                      # alias -> list of (pid, wrapper)
    for pid in chosen:
        for w in parts[pid]["wrapper"]:
            if w.get("script"):
                # a hand-written script from the part's files/: copied, not generated
                src = safe_join(os.path.join(stage, AMIGA, pid), w["script"])
                path = os.path.join(bindir, w["name"])
                shutil.copy(src, path)
                os.chmod(path, 0o755)
                if not w["name"].startswith("m68k-amigaos-"):
                    os.symlink(w["name"], os.path.join(bindir, "ami-" + w["name"]))
                for alias in w.get("aliases", []):
                    claims.setdefault(alias, []).append((pid, w))
                continue
            vargs = "".join(f" -v {shq(v)}" for v in w.get("volamos", []))
            if w.get("timeout"):
                vargs = f" -t {int(w['timeout'])}" + vargs
            pre = "".join(f" -a {shq(a)}" for a in w.get("args", []))
            path = os.path.join(bindir, w["name"])
            with open(path, "w") as f:
                f.write(WRAPPER.format(pid=pid, amiga=AMIGA, program=w["program"],
                                       vargs=vargs, pre=pre))
            os.chmod(path, 0o755)
            if not w["name"].startswith("m68k-amigaos-"):
                os.symlink(w["name"], os.path.join(bindir, "ami-" + w["name"]))
            for alias in w.get("aliases", []):
                claims.setdefault(alias, []).append((pid, w))
    problems = []
    aliases = {}
    for alias, cl in sorted(claims.items()):
        if alias in {w["name"] for pid in chosen for w in parts[pid]["wrapper"]}:
            problems.append(f"alias {alias!r} is also a wrapper name")
        families = {parts[pid]["part"].get("family") or pid for pid, _ in cl}
        if len(families) > 1:
            problems.append(f"alias {alias!r} is claimed by different families: {sorted(families)}")
            continue
        family = families.pop()
        defaults = [c for c in cl if c[1].get("default") or parts[c[0]]["part"].get("default")]
        if len(cl) == 1:
            default = cl[0]
        elif len(defaults) == 1:
            default = defaults[0]
        else:
            problems.append(f"alias {alias!r} is claimed by {[c[1]['name'] for c in cl]} and "
                            f"{'no' if not defaults else 'several'} default is named (set default = true on one)")
            continue
        var = "AMIGA_" + "".join(ch if ch.isalnum() else "_" for ch in family.upper())
        cases = "\n".join(
            f"  {sel(parts[pid])}|{w['name']}) exec /{AMIGA}/bin/{w['name']} \"$@\" ;;"
            for pid, w in cl)
        have = ", ".join(sel(parts[pid]) for pid, _ in cl)
        path = os.path.join(bindir, alias)
        with open(path, "w") as f:
            f.write(ALIAS.format(alias=alias, family=family, var=var,
                                 default=sel(parts[default[0]]),
                                 cases=cases, have=have))
        os.chmod(path, 0o755)
        aliases[alias] = {"family": family, "variable": var,
                          "default": sel(parts[default[0]]),
                          "versions": {sel(parts[pid]): w["name"] for pid, w in cl}}
    if problems:
        raise BuildError("wrapper conflicts:\n  " + "\n  ".join(problems))
    return aliases


# -------------------------------------------------------------- contents ---

def contents(parts, chosen, aliases, volamos_version):
    now = os.environ.get("SOURCE_DATE_EPOCH")
    when = (datetime.datetime.fromtimestamp(int(now), datetime.timezone.utc) if now
            else datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = []
    for pid in chosen:
        p = parts[pid]
        items.append({
            "id": pid, "name": p["part"]["name"], "version": p["part"]["version"],
            "kind": p["part"]["kind"], "licence": p["part"]["licence"],
            "basis": p["part"].get("basis", ""),
            "sources": [{"url": s["url"], "sha256": s["sha256"], "size": s["size"]}
                        for s in p["source"]],
            "wrappers": [w["name"] for w in p["wrapper"]],
            "aliases": sorted({a for w in p["wrapper"] for a in w.get("aliases", [])}),
        })
    return {"built": when, "volamos": volamos_version,
            "redistributable": all(i["kind"] == "bundled" for i in items),
            "parts": items, "aliases": aliases}


def write_contents(c, stage):
    base = os.path.join(stage, AMIGA)
    with open(os.path.join(base, "CONTENTS.json"), "w") as f:
        json.dump(c, f, indent=2)
        f.write("\n")
    lines = [f"Built {c['built']} with volamos {c['volamos']}",
             "Redistributable: " + ("yes" if c["redistributable"]
                                    else "NO (contains fetched or provided parts)"), ""]
    lines.append(f"{'part':<14}{'version':<12}{'kind':<10}wrappers   licence")
    for i in c["parts"]:
        lines.append(f"{i['id']:<14}{i['version']:<12}{i['kind']:<10}"
                     f"{' '.join(i['wrappers'])}   {i['licence']}")
        if i["basis"]:
            lines.append(f"{'':<36}basis: {i['basis']}")
    if c["aliases"]:
        lines += ["", "Names that select a version (set the variable to choose):"]
        for a, d in sorted(c["aliases"].items()):
            lines.append(f"  {a:<22} {d['variable']}  default {d['default']}  "
                         f"versions: {', '.join(sorted(d['versions']))}")
    with open(os.path.join(base, "CONTENTS.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def install_runtime(stage):
    shared = os.path.join(stage, AMIGA, "shared")
    os.makedirs(shared, exist_ok=True)
    for name in ("amiga-run", "native-parts"):
        shutil.copy(os.path.join(RUNTIME_DIR, name), os.path.join(shared, name))
        os.chmod(os.path.join(shared, name), 0o755)
    bindir = os.path.join(stage, AMIGA, "bin")
    os.symlink("../shared/native-parts", os.path.join(bindir, "native-parts"))


# ------------------------------------------------------------ SDK tree build ---

SDK_DIR = os.path.join(ROOT, "tools", "sdk")


def parse_sdk_descriptor(path):
    meta = {}
    with open(path, encoding="latin-1") as f:
        for line in f:
            m = re.match(r"^(Short|Version|Url|Sha256|FallbackUrl):\s*(.*)", line)
            if m:
                meta[m.group(1)] = m.group(2).strip()
            elif not line.strip():
                break
    return meta


def mirrors_for(url):
    """aminet.net is often down; the FAU mirror carries the same files."""
    m = re.match(r"https?://aminet\.net/(.*)", url)
    return [f"https://ftp.fau.de/aminet/{m.group(1)}"] if m else []


def do_sdk_build(args):
    """Install the vendored SDK set into one merged tree (in an amd64 container) and pack it."""
    with open(os.path.join(SDK_DIR, "inputs.toml"), "rb") as f:
        inp = tomllib.load(f)
    sdks = sorted(os.path.basename(p)[:-4]
                  for p in glob.glob(os.path.join(SDK_DIR, "amigaports", "sdk", "*.sdk")))
    work = os.path.join(BUILD_DIR, "sdk-work")
    if os.path.isdir(work):
        shutil.rmtree(work)
    for d in ("dl", "projects", "licence", "out"):
        os.makedirs(os.path.join(work, d))

    tc = fetch({"url": inp["toolchain"]["url"], "size": inp["toolchain"]["size"],
                "sha256": inp["toolchain"]["sha256"]}, "sdk-toolchain")
    shutil.copy(tc, os.path.join(work, "tc.tar.xz"))

    for sdk in sdks:
        meta = parse_sdk_descriptor(os.path.join(SDK_DIR, "amigaports", "sdk", sdk + ".sdk"))
        url = meta.get("Url", "")
        if url.startswith("git"):
            continue
        if not meta.get("Sha256"):
            raise BuildError(f"{sdk}: descriptor has no Sha256")
        urls = [url] + mirrors_for(url) + ([meta["FallbackUrl"]] if meta.get("FallbackUrl") else [])
        print(f"fetching {sdk}")
        got = fetch({"url": urls[0], "mirrors": urls[1:], "sha256": meta["Sha256"]}, sdk)
        shutil.copy(got, os.path.join(work, "dl", os.path.basename(url)))

    for g in inp.get("git", []):
        print(f"exporting {g['dir']} at {g['commit'][:10]}")
        tmp = os.path.join(work, "git-" + g["dir"])
        subprocess.run(["git", "clone", "-q", g["url"], tmp], check=True)
        subprocess.run(["git", "-C", tmp, "checkout", "-q", g["commit"]], check=True)
        dest = os.path.join(work, "projects", g["dir"])
        os.makedirs(dest)
        arc = subprocess.run(["git", "-C", tmp, "archive", g["commit"]], check=True,
                             capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", dest], input=arc, check=True)
        shutil.rmtree(tmp)

    for lic in inp.get("licence", []):
        got = fetch({"url": lic["url"], "size": lic["size"], "sha256": lic["sha256"]},
                    lic["sdk"] + " licence")
        d = os.path.join(work, "licence", lic["sdk"])
        os.makedirs(d, exist_ok=True)
        shutil.copy(got, os.path.join(d, lic["name"]))

    c = inp["container"]
    print(f"installing {len(sdks)} SDKs in {c['image']} ({c['platform']})")
    subprocess.run(["docker", "run", "--rm", "--platform", c["platform"],
                    "-v", f"{work}:/w", "-v", f"{os.path.join(SDK_DIR, 'amigaports')}:/ap:ro",
                    "-v", f"{os.path.join(work, 'out')}:/out",
                    "-v", f"{os.path.join(SDK_DIR, 'container.sh')}:/container.sh:ro",
                    c["image"], "bash", "/container.sh", *sdks], check=True)

    tree = os.path.join(work, "out", "sdk")
    conflicts = os.path.join(tree, "CONFLICTS.txt")
    if os.path.getsize(conflicts):
        print("file conflicts between SDKs (first one kept):")
        print(open(conflicts).read())
    out = os.path.join(BUILD_DIR, "sdk.tar.xz")
    with tarfile.open(out, "w:xz") as t:
        for base, dirs, files in os.walk(tree):
            dirs.sort()
            for name in sorted(files):
                full = os.path.join(base, name)
                ti = t.gettarinfo(full, arcname=os.path.relpath(full, tree))
                ti.uid = ti.gid = 0
                ti.uname = ti.gname = ""
                ti.mtime = 0
                ti.mode = 0o755 if ti.mode & 0o100 else 0o644
                if ti.isreg():
                    with open(full, "rb") as fh:
                        t.addfile(ti, fh)
                else:                       # a symbolic link: no data
                    t.addfile(ti)
    digest = sha256_of(out)
    print(f"{out}\n  size = {os.path.getsize(out)}\n  sha256 = \"{digest}\"")
    seed = os.path.join(CACHE_DIR, digest)
    os.makedirs(seed, exist_ok=True)
    shutil.copy(out, os.path.join(seed, "sdk.tar.xz"))
    print(f"cached as {seed}/sdk.tar.xz (a part whose source has this sha256 and the name sdk.tar.xz finds it)")


# ------------------------------------------------------------------ main ---

def do_stage(args):
    parts = load_parts()
    errors = validate(parts)
    if errors:
        raise BuildError("part errors:\n  " + "\n  ".join(errors))
    provide = dict(kv.split("=", 1) for kv in args.provide)
    chosen = select(parts, set(args.with_ids), set(provide))
    if os.path.isdir(STAGE_DIR):
        shutil.rmtree(STAGE_DIR)
    os.makedirs(STAGE_DIR)
    for pid in chosen:
        print(f"staging {pid} {sel(parts[pid])} ({parts[pid]['part']['kind']})")
        stage_part(pid, parts[pid], provide, STAGE_DIR)
    aliases = generate_wrappers(parts, chosen, STAGE_DIR)
    install_runtime(STAGE_DIR)
    c = contents(parts, chosen, aliases, args.volamos_version or "unknown")
    write_contents(c, STAGE_DIR)
    write_dockerfile(chosen)
    return c


def pinned_volamos_image():
    """The volamos image to build on: the digest-pinned line of volamos-image."""
    with open(VOLAMOS_IMAGE_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    raise BuildError(f"{VOLAMOS_IMAGE_FILE} names no image")


def detect_volamos_version(image):
    """Ask the volamos image for its version (`volamos X.Y.Z`); None if it cannot be run."""
    try:
        out = subprocess.run(["docker", "run", "--rm", image, "--version"], check=True,
                             capture_output=True, text=True, timeout=300).stdout.split()
        return out[1] if len(out) >= 2 else None
    except (subprocess.SubprocessError, OSError):
        return None


def write_dockerfile(chosen):
    """Write build/Dockerfile from Dockerfile.in: one COPY layer per part."""
    with open(os.path.join(ROOT, "Dockerfile.in")) as f:
        template = f.read()
    marker = "#PARTS#\n"
    if marker not in template:
        raise BuildError("Dockerfile.in has no #PARTS# marker")
    lines = "".join(f"COPY build/stage/{AMIGA}/{pid}/ /{AMIGA}/{pid}/\n" for pid in sorted(chosen))
    with open(DOCKERFILE, "w") as f:
        f.write(template.replace(marker, lines, 1))


def labels(c):
    lab = {
        "org.opencontainers.image.title": "Amiga native development tools under volamos",
        "org.opencontainers.image.created": c["built"],
        f"{LABEL_NS}.volamos": c["volamos"],
        f"{LABEL_NS}.redistributable": "yes" if c["redistributable"] else "no",
        f"{LABEL_NS}.parts": ",".join(f"{i['id']}={i['version']}" for i in c["parts"]),
    }
    for i in c["parts"]:
        lab[f"{LABEL_NS}.part.{i['id']}"] = f"{i['version']};{i['kind']};{i['licence']}"
    return lab


def do_labels(args):
    """Print the labels for the staged tree, one KEY=VALUE per line (for buildx --label)."""
    path = os.path.join(STAGE_DIR, AMIGA, "CONTENTS.json")
    if not os.path.isfile(path):
        die("no staged tree: run `build.py stage` first")
    with open(path) as f:
        c = json.load(f)
    if args.require_redistributable and not c["redistributable"]:
        die("the staged tree contains fetched or provided parts; refusing")
    for k, v in labels(c).items():
        print(f"{k}={v}")


def do_image(args):
    args.volamos_image = args.volamos_image or os.environ.get("VOLAMOS_IMAGE") or pinned_volamos_image()
    if not args.volamos_version:
        args.volamos_version = detect_volamos_version(args.volamos_image)
    if args.publish:
        # Refuse before downloading anything.
        parts = load_parts()
        provide = dict(kv.split("=", 1) for kv in args.provide)
        extra = [pid for pid in select(parts, set(args.with_ids), set(provide))
                 if parts[pid]["part"]["kind"] != "bundled"]
        if extra:
            raise BuildError(f"--publish refused: the image would contain fetched or provided "
                             f"parts {extra}; such an image must not be redistributed")
    c = do_stage(args)
    if args.publish and not c["redistributable"]:
        bad = [i["id"] for i in c["parts"] if i["kind"] != "bundled"]
        raise BuildError(f"--publish refused: the image contains fetched or provided parts {bad}; "
                         "such an image must not be redistributed")
    cmd = ["docker", "build", "-t", args.tag, "-f", DOCKERFILE,
           "--build-arg", f"VOLAMOS_IMAGE={args.volamos_image}"]
    if args.platform:
        cmd += ["--platform", args.platform]
    for k, v in labels(c).items():
        cmd += ["--label", f"{k}={v}"]
    cmd.append(ROOT)
    print("+", " ".join(cmd[:6]), "...")
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    sub.add_parser("sdk-build", help="build the shared SDK tree (needs docker, amd64 container)")
    lb = sub.add_parser("labels", help="print the image labels for the staged tree")
    lb.add_argument("--require-redistributable", action="store_true",
                    help="fail unless every part is bundled")
    h = sub.add_parser("hash")
    h.add_argument("id")
    for name in ("stage", "image"):
        sp = sub.add_parser(name)
        sp.add_argument("--with", dest="with_ids", action="append", default=[], metavar="ID")
        sp.add_argument("--provide", action="append", default=[], metavar="ID=DIR")
        sp.add_argument("--volamos-version", default=os.environ.get("VOLAMOS_VERSION"),
                        help="recorded in the contents and labels (default: ask the volamos image)")
        if name == "image":
            sp.add_argument("--tag", default="native:dev")
            sp.add_argument("--publish", action="store_true",
                            help="refuse unless every part is bundled")
            sp.add_argument("--platform", help="docker platform, e.g. linux/amd64 (one only; "
                            "multi-platform publishing is done by CI with buildx)")
            sp.add_argument("--volamos-image", default=None,
                            help="volamos image to build on (default: $VOLAMOS_IMAGE, else the "
                                 "digest pinned in the volamos-image file)")
    args = ap.parse_args()
    try:
        if args.cmd == "list":
            for pid, p in load_parts().items():
                print(f"{pid:<14}{p['part'].get('version', '?'):<12}{p['part'].get('kind', '?'):<10}"
                      f"{p['part'].get('licence', '?')}")
        elif args.cmd == "check":
            errs = validate(load_parts())
            for e in errs:
                print(e)
            print(f"{len(errs)} problem(s)")
            sys.exit(1 if errs else 0)
        elif args.cmd == "hash":
            parts = load_parts()
            if args.id not in parts:
                die(f"no such part {args.id}")
            for s in parts[args.id]["source"]:
                tmp = os.path.join(CACHE_DIR, "_hash")
                os.makedirs(tmp, exist_ok=True)
                dst = os.path.join(tmp, os.path.basename(s["url"]))
                for url in [s["url"]] + list(s.get("mirrors", [])):
                    try:
                        req = urllib.request.Request(url, headers={"User-Agent": "amiga-native-build/1"})
                        with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as out:
                            shutil.copyfileobj(r, out)
                        print(f"{url}\n  size = {os.path.getsize(dst)}\n  sha256 = \"{sha256_of(dst)}\"")
                        break
                    except Exception as e:
                        print(f"{url}: {e}", file=sys.stderr)
        elif args.cmd == "sdk-build":
            do_sdk_build(args)
        elif args.cmd == "labels":
            do_labels(args)
        elif args.cmd == "stage":
            do_stage(args)
        elif args.cmd == "image":
            do_image(args)
    except BuildError as e:
        die(str(e))
    except subprocess.CalledProcessError as e:
        die(f"command failed: {' '.join(map(str, e.cmd))}")


if __name__ == "__main__":
    main()
