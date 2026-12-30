import struct
import sys


class Reader:
    def __init__(self, data, pos=0):
        self.d = data
        self.p = pos

    def i32(self):
        v = struct.unpack_from("<i", self.d, self.p)[0]
        self.p += 4
        return v

    def u32(self):
        v = struct.unpack_from("<I", self.d, self.p)[0]
        self.p += 4
        return v

    def u64(self):
        v = struct.unpack_from("<Q", self.d, self.p)[0]
        self.p += 8
        return v

    def u16(self):
        v = struct.unpack_from("<H", self.d, self.p)[0]
        self.p += 2
        return v

    def u8(self):
        v = self.d[self.p]
        self.p += 1
        return v

    def fstring(self):
        n = self.i32()
        if n == 0:
            return ""
        if n > 0:
            s = self.d[self.p:self.p + n - 1].decode("latin-1")
            self.p += n
        else:
            n = -n
            s = self.d[self.p:self.p + 2 * n - 2].decode("utf-16-le")
            self.p += 2 * n
        return s


class Export:
    __slots__ = ("idx", "cls", "sup", "outer", "name", "num", "arch", "flags", "size", "off",
                 "eflags", "entry_off")


class Import:
    __slots__ = ("idx", "cpkg", "cname", "outer", "name", "num")


class Package:
    def __init__(self, path):
        self.path = path
        self.data = bytearray(open(path, "rb").read())
        r = Reader(self.data)
        assert r.u32() == 0x9E2A83C1
        self.ver = r.u16()
        self.lic = r.u16()
        self.header_size = r.i32()
        self.folder = r.fstring()
        self.pkg_flags_off = r.p
        self.pkg_flags = r.u32()
        self.name_count_off = r.p
        self.name_count = r.i32()
        self.name_off = r.i32()
        self.export_count_off = r.p
        self.export_count = r.i32()
        self.export_off = r.i32()
        self.import_count = r.i32()
        self.import_off = r.i32()
        self.depends_off_pos = r.p
        self.depends_off = r.i32()
        self.parse_names()
        self.parse_imports()
        self.parse_exports()

    def parse_names(self):
        r = Reader(self.data, self.name_off)
        self.names = []
        for _ in range(self.name_count):
            self.names.append(r.fstring())
            r.u64()

    def name(self, idx, num=0):
        s = self.names[idx]
        if num:
            s += "_%d" % (num - 1)
        return s

    def parse_imports(self):
        r = Reader(self.data, self.import_off)
        self.imports = []
        for i in range(self.import_count):
            im = Import()
            im.idx = -(i + 1)
            im.cpkg = self.name(r.i32(), r.i32())
            im.cname = self.name(r.i32(), r.i32())
            im.outer = r.i32()
            ni, nn = r.i32(), r.i32()
            im.name = self.name(ni, nn)
            im.num = nn
            self.imports.append(im)

    def parse_exports(self):
        r = Reader(self.data, self.export_off)
        self.exports = []
        for i in range(self.export_count):
            e = Export()
            e.entry_off = r.p
            e.idx = i + 1
            e.cls = r.i32()
            e.sup = r.i32()
            e.outer = r.i32()
            ni, nn = r.i32(), r.i32()
            e.name = self.name(ni, nn)
            e.num = nn
            e.arch = r.i32()
            e.flags = r.u64()
            e.size = r.i32()
            e.off = r.i32()
            e.eflags = r.u32()
            n = r.i32()
            r.p += 4 * n
            r.p += 16 + 4
            self.exports.append(e)

    def obj(self, idx):
        if idx > 0:
            return self.exports[idx - 1]
        if idx < 0:
            return self.imports[-idx - 1]
        return None

    def obj_name(self, idx):
        o = self.obj(idx)
        return o.name if o else "None"

    def full_name(self, idx):
        parts = []
        while idx:
            o = self.obj(idx)
            parts.append(o.name)
            idx = o.outer
        return ".".join(reversed(parts))

    def class_name(self, idx):
        o = self.obj(idx)
        if isinstance(o, Import):
            return o.cname
        return self.obj_name(o.cls) if o.cls else "Class"

    def find(self, full):
        if not hasattr(self, "_by_name"):
            self._by_name = {}
            for e in self.exports:
                self._by_name.setdefault(self.full_name(e.idx).lower(), e)
        return self._by_name.get(full.lower())

    def export_bytes(self, e):
        return bytes(self.data[e.off:e.off + e.size])


if __name__ == "__main__":
    pkg = Package(sys.argv[1])
    cmd = sys.argv[2]
    if cmd == "info":
        print("ver", pkg.ver, pkg.lic, "names", pkg.name_count, "imports", pkg.import_count,
              "exports", pkg.export_count, "flags", hex(pkg.pkg_flags))
    elif cmd == "exports":
        flt = sys.argv[3].lower() if len(sys.argv) > 3 else ""
        for e in pkg.exports:
            fn = pkg.full_name(e.idx)
            if flt in fn.lower():
                print("%d\t%s\t%s\t%d\t%d" % (e.idx, pkg.class_name(e.idx), fn, e.off, e.size))
