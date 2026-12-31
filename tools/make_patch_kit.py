import hashlib
import json
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, "tools", "patch_kit")
OUT = os.path.join(ROOT, "out")
ORIG = [os.path.join(ROOT, "orig", "obb0"), os.path.join(ROOT, "orig", "obb1")]
BS = 65536
NAME = sys.argv[1] if len(sys.argv) > 1 else "XCOM2_1.5.5RC2_cheats_patch"


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    pdir = os.path.join(OUT, "obbpatch")
    meta = json.load(open(os.path.join(pdir, "meta.json")))
    stage = os.path.join(OUT, NAME)
    shutil.rmtree(stage, ignore_errors=True)
    payload = os.path.join(stage, "payload")
    os.makedirs(os.path.join(payload, "mod"))
    os.makedirs(os.path.join(payload, "orig"))
    rows = []
    for m in meta:
        assert m["start"] % BS == 0 and m["len"] % BS == 0
        mod = open(os.path.join(pdir, m["blob"]), "rb").read()
        with open(ORIG[m["file"]], "rb") as f:
            f.seek(m["start"])
            orig = f.read(m["len"])
        assert len(mod) == len(orig) == m["len"] and mod != orig
        open(os.path.join(payload, "mod", m["blob"]), "wb").write(mod)
        open(os.path.join(payload, "orig", m["blob"]), "wb").write(orig)
        rows.append("%d %d %d %s %s %s" % (m["file"], m["start"] // BS, m["len"] // BS, sha1(orig), sha1(mod), m["blob"]))
    with open(os.path.join(payload, "regions.txt"), "w", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    shutil.copy(os.path.join(KIT, "apply.sh"), payload)
    shutil.copy(os.path.join(KIT, "known.txt"), payload)
    for n in ("install.sh", "install.bat", "README.txt"):
        shutil.copy(os.path.join(KIT, n), stage)
    os.makedirs(os.path.join(ROOT, "release"), exist_ok=True)
    zpath = os.path.join(ROOT, "release", NAME + ".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _, fns in os.walk(stage):
            for fn in sorted(fns):
                full = os.path.join(dp, fn)
                z.write(full, os.path.join(NAME, os.path.relpath(full, stage)))
    print(zpath, os.path.getsize(zpath))
    print("\n".join(rows))


main()
