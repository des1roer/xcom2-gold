import os
import shutil
import struct
import subprocess
import sys
import tempfile

TAG = 0x9E2A83C1
BLOCK = 0x200000
PAD = bytes(8)
TOOLS = os.path.dirname(os.path.abspath(__file__))


def wsl_path(p):
    p = os.path.abspath(p).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def run_ooz_batch(tmp, mode, names, level=4, keep_going=False):
    script = os.path.join(tmp, "run.sh")
    ooz = wsl_path(os.path.join(TOOLS, "bin", "ooz"))
    with open(script, "w", newline="\n") as f:
        f.write(("" if keep_going else "set -e\n") + "cd %s\n" % wsl_path(tmp))
        for n in names:
            if mode == "d":
                f.write("%s -d -f -q %s.in %s.out\n" % (ooz, n, n))
            else:
                f.write("%s -z -f -q --kraken -%d %s.in %s.out\n" % (ooz, level, n, n))
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    subprocess.run(["wsl", "-e", "sh", wsl_path(script)], check=not keep_going, env=env, stderr=subprocess.DEVNULL if keep_going else None)


def decompress(src, dst):
    data = open(src, "rb").read()
    tag, bsize, tcomp, tuncomp = struct.unpack_from("<IIII", data, 0)
    if tag != TAG:
        raise ValueError("not compressed")
    nblocks = (tuncomp + bsize - 1) // bsize
    blocks = [struct.unpack_from("<II", data, 16 + 8 * i) for i in range(nblocks)]
    pos = 16 + 8 * nblocks
    tmp = tempfile.mkdtemp(prefix="upk", dir=os.path.join(TOOLS, "..", "work"))
    names = []
    for i, (c, u) in enumerate(blocks):
        n = "b%03d" % i
        with open(os.path.join(tmp, n + ".in"), "wb") as f:
            f.write(struct.pack("<Q", u))
            f.write(data[pos:pos + c])
        pos += c
        names.append(n)
    run_ooz_batch(tmp, "d", names)
    with open(dst, "wb") as o:
        for n in names:
            o.write(open(os.path.join(tmp, n + ".out"), "rb").read())
    shutil.rmtree(tmp)
    print("decompressed", src, tuncomp)


def stored_stream(chunk):
    out = bytearray()
    for i in range(0, len(chunk), 0x40000):
        out += b"\xcc\x06"
        out += chunk[i:i + 0x40000]
    return bytes(out)


QUANTUM = 0x40000


def memset_quantum(value):
    return bytes([0x8C, 0x06, 0x07, 0xFF, 0xFF, value])


def segmented(tmp, raw, tag, levels):
    quanta = [raw[i:i + QUANTUM] for i in range(0, len(raw), QUANTUM)]
    runs = []
    for q in quanta:
        const = len(q) == QUANTUM and q.count(q[0]) == len(q)
        if const:
            runs.append(("m", q))
        elif runs and runs[-1][0] == "z":
            runs[-1] = ("z", runs[-1][1] + q)
        else:
            runs.append(("z", q))
    out = bytearray()
    for k, (kind, chunk) in enumerate(runs):
        if kind == "m":
            out += memset_quantum(chunk[0])
            continue
        best = None
        for lv in levels:
            n = "%s_r%d_l%d" % (tag, k, lv)
            with open(os.path.join(tmp, n + ".in"), "wb") as f:
                f.write(chunk)
            run_ooz_batch(tmp, "z", [n], level=lv, keep_going=True)
            p = os.path.join(tmp, n + ".out")
            if os.path.exists(p):
                b = open(p, "rb").read()[8:]
                if best is None or len(b) < len(best):
                    best = b
        if best is None:
            return None
        out += best
    n = tag + "_verify"
    with open(os.path.join(tmp, n + ".in"), "wb") as f:
        f.write(struct.pack("<Q", len(raw)) + out)
    run_ooz_batch(tmp, "d", [n], keep_going=True)
    p = os.path.join(tmp, n + ".out")
    if os.path.exists(p) and open(p, "rb").read() == raw:
        print("segmented block", tag, "ok", len(out))
        return bytes(out)
    print("segmented block", tag, "failed")
    return None


def original_blocks(orig_comp, orig_raw):
    d = open(orig_comp, "rb").read()
    raw = open(orig_raw, "rb").read()
    tag, bsize, tcomp, tuncomp = struct.unpack_from("<IIII", d, 0)
    n = (tuncomp + bsize - 1) // bsize
    sizes = [struct.unpack_from("<II", d, 16 + 8 * i) for i in range(n)]
    pos = 16 + 8 * n
    out = {}
    for i, (c, u) in enumerate(sizes):
        out[i] = (raw[i * bsize:i * bsize + u], d[pos:pos + c])
        pos += c
    return out


def compress_best(src, dst, levels=(4, 6, 8), reuse=None):
    data = open(src, "rb").read()
    tmp = tempfile.mkdtemp(prefix="upk", dir=os.path.join(TOOLS, "..", "work"))
    nblk = (len(data) + BLOCK - 1) // BLOCK
    best = [None] * nblk
    todo = []
    for i in range(nblk):
        raw = data[i * BLOCK:(i + 1) * BLOCK]
        if reuse and i in reuse and reuse[i][0] == raw:
            best[i] = reuse[i][1]
        else:
            todo.append(i)
    print("reused blocks:", nblk - len(todo), "recompress:", todo)
    for lv in levels:
        names = []
        for i in todo:
            n = "l%d_b%03d" % (lv, i)
            with open(os.path.join(tmp, n + ".in"), "wb") as f:
                f.write(data[i * BLOCK:(i + 1) * BLOCK])
            names.append(n)
        run_ooz_batch(tmp, "z", names, level=lv, keep_going=True)
        vnames = []
        for n in names:
            if not os.path.exists(os.path.join(tmp, n + ".out")):
                continue
            b = open(os.path.join(tmp, n + ".out"), "rb").read()
            with open(os.path.join(tmp, "v" + n + ".in"), "wb") as f:
                f.write(b)
            with open(os.path.join(tmp, "p" + n + ".in"), "wb") as f:
                f.write(b + PAD)
            vnames += ["v" + n, "p" + n]
        run_ooz_batch(tmp, "d", vnames, keep_going=True)
        for i, n in zip(todo, names):
            raw = data[i * BLOCK:(i + 1) * BLOCK]
            for prefix, extra in (("v", b""), ("p", PAD)):
                out = os.path.join(tmp, prefix + n + ".out")
                if not os.path.exists(out) or open(out, "rb").read() != raw:
                    continue
                b = open(os.path.join(tmp, n + ".out"), "rb").read()[8:] + extra
                if best[i] is None or len(b) < len(best[i]):
                    best[i] = b
                break
    for i in range(nblk):
        if best[i] is None:
            best[i] = segmented(tmp, data[i * BLOCK:(i + 1) * BLOCK], "s%03d" % i, levels)
    shutil.rmtree(tmp)
    blobs = []
    stored = 0
    for i in range(nblk):
        raw = data[i * BLOCK:(i + 1) * BLOCK]
        if best[i] is None:
            stored += 1
            blobs.append((stored_stream(raw), len(raw)))
        else:
            blobs.append((best[i], len(raw)))
    tcomp = sum(len(b) for b, _ in blobs)
    with open(dst, "wb") as o:
        o.write(struct.pack("<IIII", TAG, BLOCK, tcomp, len(data)))
        for b, u in blobs:
            o.write(struct.pack("<II", len(b), u))
        for b, _ in blobs:
            o.write(b)
    total = tcomp + 16 + 8 * len(blobs)
    print("compressed", dst, len(data), "->", total, "stored blocks", stored)
    return total


def compress(src, dst, mode="kraken"):
    data = open(src, "rb").read()
    tmp = tempfile.mkdtemp(prefix="upk", dir=os.path.join(TOOLS, "..", "work"))
    names = []
    for i in range(0, len(data), BLOCK):
        n = "b%03d" % (i // BLOCK)
        with open(os.path.join(tmp, n + ".in"), "wb") as f:
            f.write(data[i:i + BLOCK])
        names.append(n)
    if mode == "kraken":
        run_ooz_batch(tmp, "z", names)
    blobs = []
    stored = 0
    for i, n in enumerate(names):
        raw = data[i * BLOCK:(i + 1) * BLOCK]
        b = None
        if mode == "kraken":
            b = open(os.path.join(tmp, n + ".out"), "rb").read()
            with open(os.path.join(tmp, "v" + n + ".in"), "wb") as f:
                f.write(b)
            try:
                run_ooz_batch(tmp, "d", ["v" + n])
                if open(os.path.join(tmp, "v" + n + ".out"), "rb").read() != raw:
                    b = None
            except subprocess.CalledProcessError:
                b = None
        if b is None:
            stored += 1
            blobs.append((stored_stream(raw), len(raw)))
        else:
            blobs.append((b[8:], len(raw)))
    shutil.rmtree(tmp)
    print("stored blocks:", stored, "of", len(names))
    tcomp = sum(len(b) for b, _ in blobs)
    with open(dst, "wb") as o:
        o.write(struct.pack("<IIII", TAG, BLOCK, tcomp, len(data)))
        for b, u in blobs:
            o.write(struct.pack("<II", len(b), u))
        for b, _ in blobs:
            o.write(b)
    print("compressed", dst, len(data), "->", tcomp + 16 + 8 * len(blobs))


if __name__ == "__main__":
    {"d": decompress, "z": compress}[sys.argv[1]](sys.argv[2], sys.argv[3])
