import argparse
import os
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import feralpak
import obbpatch
import patches
import upkcomp
from xpatch import Patcher

ORIG_MAIN = os.path.join(ROOT, "orig", "obb0")
ORIG_PATCH = os.path.join(ROOT, "orig", "obb1")
WORK = os.path.join(ROOT, "work")
OUT = os.path.join(ROOT, "out")
UPK = "/xcom2-warofthechosen/xcomgame/cookedpcconsole/xcomgame.upk"
ADB = r"C:\Android\Sdk\platform-tools\adb.exe"
PKG = "com.feralinteractive.xcom2_android"
DEV_OBB = "/sdcard/Android/obb/" + PKG
OBB_NAMES = ["main.76793.%s.obb" % PKG, "patch.76793.%s.obb" % PKG]
SERIAL = "19279312"


def extract_orig(name):
    entries, _ = feralpak.parse(ORIG_MAIN)
    for e in entries:
        if e.kind == 0 and e.name == name:
            with open([ORIG_MAIN, ORIG_PATCH][e.flag], "rb") as f:
                f.seek(e.offset)
                return f.read(e.size)
    raise KeyError(name)


def build_files():
    orig_comp = os.path.join(WORK, "xcomgame.orig.upk")
    raw = os.path.join(WORK, "upk", "xcomgame.upk")
    if not os.path.exists(orig_comp):
        open(orig_comp, "wb").write(extract_orig(UPK))
    if not os.path.exists(raw):
        os.makedirs(os.path.dirname(raw), exist_ok=True)
        upkcomp.decompress(orig_comp, raw)
    p = Patcher(raw)
    files = {}
    patches.apply(p, files, extract_orig)
    os.makedirs(OUT, exist_ok=True)
    patched = os.path.join(OUT, "xcomgame.upk.raw")
    p.write(patched)
    comp = os.path.join(OUT, "xcomgame.upk")
    reuse = upkcomp.original_blocks(orig_comp, raw)
    upkcomp.compress_best(patched, comp, (4, 6, 8, 9), reuse=reuse)
    upkcomp.decompress(comp, os.path.join(WORK, "rt.upk"))
    assert open(os.path.join(WORK, "rt.upk"), "rb").read() == bytes(p.data), "round-trip mismatch"
    os.remove(os.path.join(WORK, "rt.upk"))
    files[UPK] = open(comp, "rb").read()
    old_size = extract_orig(UPK + ".uncompressed_size")
    size = str(len(p.data)).encode() + b"\r\n"
    assert len(size) == len(old_size), (size, old_size)
    files[UPK + ".uncompressed_size"] = size
    print("modified exports:", len(p.modified))
    for m in p.modified:
        print("  ", m)
    return files


def adb(*args):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    subprocess.run([ADB, "-s", SERIAL] + list(args), check=True, env=env)


def push(outdir, meta):
    adb("shell", "am force-stop " + PKG)
    for m in meta:
        tmp = "/data/local/tmp/x2_" + m["blob"]
        adb("push", os.path.join(outdir, m["blob"]), tmp)
        adb("shell", "dd if=%s of=%s/%s bs=%d seek=%d conv=notrunc 2>/dev/null && rm %s"
            % (tmp, DEV_OBB, OBB_NAMES[m["file"]], obbpatch.BS, m["start"] // obbpatch.BS, tmp))
    adb("shell", "ls -l " + DEV_OBB)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--serial", default=SERIAL)
    ap.add_argument("--local", action="store_true")
    a = ap.parse_args()
    SERIAL = a.serial
    files = build_files()
    pdir = os.path.join(OUT, "obbpatch")
    meta = obbpatch.build(ORIG_MAIN, ORIG_PATCH, files, pdir)
    for m in meta:
        print("region file%d @%d len %d" % (m["file"], m["start"], m["len"]))
    if a.push:
        push(pdir, meta)
    if a.local:
        obbpatch.apply_local(ORIG_MAIN, ORIG_PATCH, pdir, os.path.join(OUT, "obb0"), os.path.join(OUT, "obb1"))
        print("local obbs written")
