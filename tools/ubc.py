import struct

OBJ = "obj"
NAME = "name"
U8 = "u8"
U16 = "u16"
I32 = "i32"
F32 = "f32"
ABS = "abs"
REL = "rel"

NATIVE_NAMES = {}


class Tok:
    __slots__ = ("op", "pos", "mpos", "end", "mend", "fields", "kids", "native")

    def __init__(self, op, pos, mpos):
        self.op = op
        self.pos = pos
        self.mpos = mpos
        self.fields = []
        self.kids = []
        self.native = None


class Decoder:
    def __init__(self, code, pkg=None):
        self.c = code
        self.p = 0
        self.m = 0
        self.pkg = pkg
        self.objrefs = []
        self.absjumps = []

    def rd(self, kind, tok):
        c = self.c
        p = self.p
        if kind == OBJ:
            v = struct.unpack_from("<i", c, p)[0]
            self.objrefs.append(p)
            self.p += 4
            self.m += 8
        elif kind == NAME:
            v = struct.unpack_from("<ii", c, p)
            self.p += 8
            self.m += 8
        elif kind == U8:
            v = c[p]
            self.p += 1
            self.m += 1
        elif kind in (U16, ABS, REL):
            v = struct.unpack_from("<H", c, p)[0]
            if kind == ABS:
                self.absjumps.append(p)
            self.p += 2
            self.m += 2
        elif kind == I32:
            v = struct.unpack_from("<i", c, p)[0]
            self.p += 4
            self.m += 4
        elif kind == F32:
            v = struct.unpack_from("<f", c, p)[0]
            self.p += 4
            self.m += 4
        tok.fields.append((kind, p, v))
        return v

    def cstr(self, tok, wide):
        c = self.c
        start = self.p
        if wide:
            while c[self.p] or c[self.p + 1]:
                self.p += 2
            self.p += 2
        else:
            while c[self.p]:
                self.p += 1
            self.p += 1
        n = self.p - start
        self.m += n
        tok.fields.append(("str", start, bytes(c[start:self.p])))

    def params(self, tok):
        while self.c[self.p] != 0x16:
            tok.kids.append(self.expr())
        tok.kids.append(self.expr())

    def expr(self):
        c = self.c
        op = c[self.p]
        t = Tok(op, self.p, self.m)
        self.p += 1
        self.m += 1
        rd = self.rd
        E = self.expr
        if op <= 0x03 or op in (0x0E, 0x20, 0x29, 0x3A, 0x48):
            rd(OBJ, t)
        elif op in (0x04, 0x0D, 0x2D, 0x36, 0x51):
            t.kids.append(E())
        elif op == 0x05:
            rd(OBJ, t)
            rd(U8, t)
            t.kids.append(E())
        elif op == 0x06:
            rd(ABS, t)
        elif op == 0x07:
            rd(ABS, t)
            t.kids.append(E())
        elif op in (0x08, 0x0B, 0x15, 0x16, 0x17, 0x25, 0x26, 0x27, 0x28, 0x2A, 0x30, 0x31, 0x3F, 0x4A, 0x53):
            pass
        elif op == 0x09:
            rd(U16, t)
            rd(U8, t)
            t.kids.append(E())
        elif op == 0x0A:
            v = rd(ABS, t)
            if v != 0xFFFF:
                t.kids.append(E())
        elif op == 0x0C:
            while True:
                n = rd(NAME, t)
                rd(I32, t)
                if self.pkg is None or self.pkg.names[n[0]] == "None":
                    break
        elif op in (0x0F, 0x10, 0x14, 0x1A, 0x44):
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x11:
            for _ in range(5):
                t.kids.append(E())
        elif op in (0x12, 0x19):
            t.kids.append(E())
            rd(REL, t)
            rd(OBJ, t)
            rd(U8, t)
            t.kids.append(E())
        elif op in (0x13, 0x2E, 0x52):
            rd(OBJ, t)
            t.kids.append(E())
        elif op == 0x18:
            rd(REL, t)
            t.kids.append(E())
        elif op == 0x1B:
            rd(NAME, t)
            self.params(t)
        elif op == 0x1C:
            rd(OBJ, t)
            self.params(t)
        elif op == 0x1D:
            rd(I32, t)
        elif op == 0x1E:
            rd(F32, t)
        elif op == 0x1F:
            self.cstr(t, False)
        elif op == 0x34:
            self.cstr(t, True)
        elif op == 0x21:
            rd(NAME, t)
        elif op == 0x22:
            rd(I32, t)
            rd(I32, t)
            rd(I32, t)
        elif op == 0x23:
            rd(F32, t)
            rd(F32, t)
            rd(F32, t)
        elif op in (0x24, 0x2C):
            rd(U8, t)
        elif op == 0x2F:
            t.kids.append(E())
            rd(ABS, t)
        elif op in (0x32, 0x33):
            rd(OBJ, t)
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x35:
            rd(OBJ, t)
            rd(OBJ, t)
            rd(U8, t)
            rd(U8, t)
            t.kids.append(E())
        elif op == 0x37:
            rd(NAME, t)
            self.params(t)
        elif op == 0x38:
            rd(U8, t)
            t.kids.append(E())
        elif op in (0x39, 0x40):
            t.kids.append(E())
            t.kids.append(E())
            t.kids.append(E())
            t.kids.append(E())
        elif op in (0x3B, 0x3C, 0x3D, 0x3E):
            self.params(t)
        elif op == 0x42:
            rd(U8, t)
            rd(OBJ, t)
            rd(NAME, t)
            self.params(t)
        elif op == 0x43:
            rd(NAME, t)
            rd(OBJ, t)
        elif op == 0x45:
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
        elif op == 0x46:
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x47:
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x49:
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x4B:
            rd(NAME, t)
        elif op == 0x54:
            t.kids.append(E())
            t.kids.append(E())
            t.kids.append(E())
        elif op in (0x55, 0x56):
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x57:
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x58:
            t.kids.append(E())
            t.kids.append(E())
            rd(U8, t)
            t.kids.append(E())
            rd(ABS, t)
        elif op == 0x59:
            t.kids.append(E())
            rd(REL, t)
            t.kids.append(E())
            t.kids.append(E())
        elif op == 0x5A:
            rd(REL, t)
        elif 0x60 <= op < 0x70:
            b = rd(U8, t)
            t.native = ((op - 0x60) << 8) | b
            self.params(t)
        elif op >= 0x70:
            t.native = op
            self.params(t)
        else:
            raise ValueError("unknown token 0x%02x at %d" % (op, t.pos))
        t.end = self.p
        t.mend = self.m
        return t

    def statements(self):
        out = []
        while self.p < len(self.c):
            out.append(self.expr())
        return out


def parse_function(data, off, size, pkg=None):
    p = off
    p += 4
    p += 8
    p += 4
    p += 4
    p += 4
    p += 4
    p += 4
    p += 4
    p += 4
    mem = struct.unpack_from("<i", data, p)[0]
    stor = struct.unpack_from("<i", data, p + 4)[0]
    code_off = p + 8
    return code_off, mem, stor
