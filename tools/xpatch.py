import struct
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from upk import Package, Reader
from ubc import Decoder, parse_function


class Patcher(Package):
    def __init__(self, path):
        super().__init__(path)
        self.name_lookup = {}
        for i, n in enumerate(self.names):
            self.name_lookup.setdefault(n.lower(), i)
        self.none = self.name_lookup["none"]
        self.modified = []

    def nidx(self, s):
        return self.name_lookup[s.lower()]

    def set_export_data(self, e, blob):
        if len(blob) <= e.size:
            off = e.off
            self.data[off:off + len(blob)] = blob
        else:
            off = len(self.data)
            self.data += blob
        struct.pack_into("<i", self.data, e.entry_off + 32, len(blob))
        struct.pack_into("<i", self.data, e.entry_off + 36, off)
        e.size = len(blob)
        e.off = off
        self.modified.append(self.full_name(e.idx))

    def props_end(self, e, start=4):
        b = self.export_bytes(e)
        r = Reader(b, start)
        while True:
            pos = r.p
            ni = r.i32()
            r.i32()
            if ni == self.none:
                return pos
            ti = r.i32()
            r.i32()
            size = r.i32()
            r.i32()
            t = self.names[ti]
            if t == "BoolProperty":
                r.p += 1
            elif t in ("StructProperty", "ByteProperty"):
                r.p += 8
            r.p += size

    def add_bool_defaults(self, objname, props):
        e = self.find(objname)
        b = self.export_bytes(e)
        end = self.props_end(e)
        extra = b""
        for p in props:
            extra += struct.pack("<iiiiiiB", self.nidx(p), 0, self.nidx("BoolProperty"), 0, 0, 0, 1)
        self.set_export_data(e, b[:end] + extra + b[end:])

    def function_parts(self, full):
        e = self.find(full)
        if e is None:
            raise KeyError(full)
        code_off, mem, stor = parse_function(self.data, e.off, e.size)
        head = bytes(self.data[e.off:code_off - 8])
        code = bytes(self.data[code_off:code_off + stor])
        tail = bytes(self.data[code_off + stor:e.off + e.size])
        return e, head, code, mem, tail

    def set_function_code(self, full, code, mem):
        e, head, _, _, tail = self.function_parts(full)
        blob = head + struct.pack("<ii", mem, len(code)) + code + tail
        self.set_export_data(e, blob)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(self.data)


def code_mem_size(code, pkg):
    d = Decoder(code, pkg)
    d.statements()
    assert d.p == len(code)
    return d.m
