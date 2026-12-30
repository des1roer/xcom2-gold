import json
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from feralpak import parse

BS = 65536


def plan(orig_main, files):
    entries, dir_end = parse(orig_main)
    by_name = {e.name: e for e in entries if e.kind == 0}
    with open(orig_main, "rb") as f:
        header = bytearray(f.read(dir_end))
    writes = []
    for name, blob in files.items():
        e = by_name[name]
        if len(blob) > e.size:
            raise ValueError("%s grew: %d > %d" % (name, len(blob), e.size))
        rec = e.rec_off + 8 + len(e.name.encode("utf-8")) + 1
        struct.pack_into("<IQQ", header, rec, e.flag, e.offset, len(blob))
        writes.append((e.flag, e.offset, blob))
    writes.append((0, 0, bytes(header)))
    return writes


def aligned_regions(writes, origs):
    out = []
    for fi, off, blob in writes:
        start = off - off % BS
        end = off + len(blob)
        fsize = os.path.getsize(origs[fi])
        aend = min(fsize, end + (-end) % BS)
        with open(origs[fi], "rb") as f:
            f.seek(start)
            region = bytearray(f.read(aend - start))
        region[off - start:off - start + len(blob)] = blob
        out.append((fi, start, bytes(region)))
    return out


def build(orig_main, orig_patch, files, outdir):
    origs = [orig_main, orig_patch]
    regions = aligned_regions(plan(orig_main, files), origs)
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir)
    meta = []
    for k, (fi, start, region) in enumerate(regions):
        name = "r%02d_f%d_%d.bin" % (k, fi, start)
        with open(os.path.join(outdir, name), "wb") as f:
            f.write(region)
        meta.append({"file": fi, "start": start, "len": len(region), "blob": name})
    with open(os.path.join(outdir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    return meta


def apply_local(orig_main, orig_patch, outdir, main_out, patch_out):
    meta = json.load(open(os.path.join(outdir, "meta.json")))
    for src, dst in ((orig_main, main_out), (orig_patch, patch_out)):
        shutil.copyfile(src, dst)
    outs = [main_out, patch_out]
    for m in meta:
        with open(outs[m["file"]], "r+b") as f:
            f.seek(m["start"])
            f.write(open(os.path.join(outdir, m["blob"]), "rb").read())
