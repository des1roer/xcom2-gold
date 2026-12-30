import struct
import sys
import os

MAGIC = bytes.fromhex("ddddccccbbbbaaaa")


class Entry:
    __slots__ = ("index", "name", "kind", "pos", "flag", "offset", "size", "children", "rec_off")


def parse(path):
    with open(path, "rb") as f:
        head = f.read(0x100000)
        if head[:8] != MAGIC:
            raise ValueError("bad magic")
        count = struct.unpack_from("<Q", head, 0x18)[0]
        f.seek(0)
        need = 0xa8
        buf = bytearray()
        entries = []
        pos = 0xa8
        chunk = 1 << 22
        f.seek(0)
        data = f.read(0xa8 + chunk)

        def ensure(n):
            nonlocal data
            while len(data) < n:
                more = f.read(chunk)
                if not more:
                    raise EOFError
                data += more

        for i in range(count):
            e = Entry()
            e.index = i
            e.rec_off = pos
            ensure(pos + 8)
            ln = struct.unpack_from("<Q", data, pos)[0]
            pos += 8
            ensure(pos + ln + 64)
            e.name = data[pos:pos + ln].decode("utf-8", "replace")
            pos += ln
            e.kind = data[pos]
            pos += 1
            e.flag = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            if e.kind == 1:
                n = struct.unpack_from("<Q", data, pos)[0]
                pos += 8
                ensure(pos + 8 * n)
                e.children = list(struct.unpack_from("<%dQ" % n, data, pos))
                pos += 8 * n
                e.offset = e.size = 0
            else:
                e.offset, e.size = struct.unpack_from("<QQ", data, pos)
                pos += 16
                e.children = None
            entries.append(e)
        return entries, pos


def main():
    cmd = sys.argv[1]
    pak = sys.argv[2]
    entries, end = parse(pak)
    if cmd == "list":
        print("# entries", len(entries), "dir end", hex(end), file=sys.stderr)
        for e in entries:
            if e.kind == 0:
                print("%d\t%d\t%d\t%d\t%s" % (e.index, e.flag, e.offset, e.size, e.name))
    elif cmd == "extract":
        files = [pak, sys.argv[3]]
        outdir = sys.argv[4]
        pattern = sys.argv[5].lower()
        handles = [open(p, "rb") for p in files]
        n = 0
        for e in entries:
            if e.kind == 0 and pattern in e.name.lower():
                h = handles[e.flag]
                h.seek(e.offset)
                blob = h.read(e.size)
                dst = os.path.join(outdir, e.name.lstrip("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, "wb") as o:
                    o.write(blob)
                n += 1
        print("extracted", n)


if __name__ == "__main__":
    main()
