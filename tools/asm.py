import struct

from ubc import Decoder


class C:
    __slots__ = ("b", "m", "jumps")

    def __init__(self, b=b"", m=None, jumps=None):
        self.b = bytes(b)
        self.m = len(self.b) if m is None else m
        self.jumps = jumps or []

    def __add__(self, o):
        js = list(self.jumps) + [(p + len(self.b), t) for p, t in o.jumps]
        return C(self.b + o.b, self.m + o.m, js)


def cat(*parts):
    out = C()
    for p in parts:
        out = out + p
    return out


class Asm:
    def __init__(self, pkg):
        self.p = pkg
        self._cache = {}

    def ref(self, full):
        if isinstance(full, int):
            return full
        if full not in self._cache:
            e = self.p.find(full)
            if e is None:
                raise KeyError(full)
            self._cache[full] = e.idx
        return self._cache[full]

    def obj(self, full):
        return C(struct.pack("<i", self.ref(full)), 8)

    def name(self, s):
        return C(struct.pack("<ii", self.p.nidx(s), 0))

    def op(self, o):
        return C(bytes([o]))

    def local(self, full):
        return self.op(0x00) + self.obj(full)

    def inst(self, full):
        return self.op(0x01) + self.obj(full)

    def out(self, full):
        return self.op(0x48) + self.obj(full)

    def vfunc(self, name, *args):
        return cat(self.op(0x1B), self.name(name), *args, self.op(0x16))

    def structmember(self, prop, struct, e, modify=False):
        return cat(self.op(0x35), self.obj(prop), self.obj(struct), C(bytes([0, 1 if modify else 0])), e)

    def skip(self, e):
        return cat(self.op(0x18), C(struct.pack("<H", e.m + 1)), e)

    def boolvar(self, e):
        return self.op(0x2D) + e

    def context(self, left, right, field=0):
        f = self.ref(field) if field else 0
        return cat(self.op(0x19), left, C(struct.pack("<H", right.m)), C(struct.pack("<i", f), 8), C(b"\0"), right)

    def int(self, v):
        if v == 0:
            return self.op(0x25)
        if v == 1:
            return self.op(0x26)
        if 0 <= v < 256:
            return self.op(0x2C) + C(bytes([v]))
        return self.op(0x1D) + C(struct.pack("<i", v))

    def true(self):
        return self.op(0x27)

    def false(self):
        return self.op(0x28)

    def namec(self, s):
        return self.op(0x21) + self.name(s)

    def str(self, s):
        return self.op(0x1F) + C(s.encode("latin-1") + b"\0")

    def native(self, idx, *args):
        head = self.op(idx) if idx < 256 and idx >= 0x70 else C(bytes([0x60 + (idx >> 8), idx & 0xFF]))
        return cat(head, *args, self.op(0x16))

    def empty(self):
        return self.op(0x4A)

    def primcast(self, t, e):
        return self.op(0x38) + C(bytes([t])) + e

    def let(self, l, r):
        return cat(self.op(0x0F), l, r)

    def letbool(self, l, r):
        return cat(self.op(0x14), l, r)

    def ret(self, e):
        return self.op(0x04) + e

    def ret_nothing(self, retval_full):
        return self.op(0x04) + self.op(0x3A) + self.obj(retval_full)

    def nothing(self):
        return self.op(0x0B)

    def jump(self, target):
        return C(b"\x06\0\0", 3, [(1, target)])

    def jumpifnot(self, target, cond):
        return C(b"\x07\0\0", 3, [(1, target)]) + cond

    def eos(self):
        return self.op(0x53)


class Func:
    def __init__(self, patcher, full):
        self.p = patcher
        self.full = full
        e, head, code, mem, tail = patcher.function_parts(full)
        self.code = code
        d = Decoder(code, patcher)
        self.stmts = d.statements()
        assert d.m == mem
        self.ops = {}

    def stmt_at(self, mpos):
        for i, s in enumerate(self.stmts):
            if s.mpos == mpos:
                return i
        raise KeyError(hex(mpos))

    def replace(self, mpos, new):
        self.ops.setdefault(self.stmt_at(mpos), [None, []])[0] = new

    def delete(self, mpos):
        self.replace(mpos, C())

    def insert_before(self, mpos, new):
        self.ops.setdefault(self.stmt_at(mpos), [None, []])[1].append(new)

    def _abs_fields(self, tok, out):
        for kind, pos, v in tok.fields:
            if kind == "abs" and not (tok.op == 0x0A and v == 0xFFFF):
                out.append((pos, v))
        if tok.op == 0x0C:
            fs = tok.fields
            for i in range(0, len(fs), 2):
                out.append(("label", fs[i + 1][1], fs[i + 1][2]))
        for k in tok.kids:
            self._abs_fields(k, out)

    def build(self):
        pieces = []
        newpos = {}
        m = 0
        for i, s in enumerate(self.stmts):
            op = self.ops.get(i, [None, []])
            for ins in op[1]:
                pieces.append(("new", ins, m))
                m += ins.m
            newpos[s.mpos] = m
            if op[0] is not None:
                pieces.append(("new", op[0], m))
                m += op[0].m
            else:
                pieces.append(("old", s, m))
                m += s.mend - s.mpos
        end_old = self.stmts[-1].mend
        newpos[end_old] = m
        out = bytearray()
        for kind, obj, _ in pieces:
            if kind == "new":
                b = bytearray(obj.b)
                for p, t in obj.jumps:
                    struct.pack_into("<H", b, p, newpos[t])
                out += b
            else:
                b = bytearray(self.code[obj.pos:obj.end])
                fields = []
                self._abs_fields(obj, fields)
                for f in fields:
                    if f[0] == "label":
                        _, pos, v = f
                        struct.pack_into("<i", b, pos - obj.pos, newpos[v])
                    else:
                        pos, v = f
                        struct.pack_into("<H", b, pos - obj.pos, newpos[v])
                out += b
        return bytes(out), m

    def commit(self):
        code, mem = self.build()
        d = Decoder(code, self.p)
        d.statements()
        assert d.p == len(code) and d.m == mem, (d.p, len(code), d.m, mem)
        self.p.set_function_code(self.full, code, mem)


def new_function(patcher, full, code):
    d = Decoder(code.b, patcher)
    d.statements()
    assert d.p == len(code.b) and d.m == code.m
    patcher.set_function_code(full, code.b, code.m)
