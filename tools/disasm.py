import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from upk import Package
from ubc import Decoder, parse_function

OPS = {
    0x00: "Local", 0x01: "Inst", 0x02: "Default", 0x03: "StateVar", 0x04: "Return", 0x05: "Switch",
    0x06: "Jump", 0x07: "JumpIfNot", 0x08: "Stop", 0x09: "Assert", 0x0A: "Case", 0x0B: "Nothing",
    0x0C: "LabelTable", 0x0D: "GotoLabel", 0x0E: "EatReturn", 0x0F: "Let", 0x10: "DynArrayElem",
    0x11: "New", 0x12: "ClassContext", 0x13: "MetaCast", 0x14: "LetBool", 0x15: "EndParmValue",
    0x16: "EndParms", 0x17: "Self", 0x18: "Skip", 0x19: "Context", 0x1A: "ArrayElem",
    0x1B: "VirtualFunc", 0x1C: "FinalFunc", 0x1D: "Int", 0x1E: "Float", 0x1F: "Str", 0x20: "Obj",
    0x21: "NameConst", 0x22: "Rot", 0x23: "Vect", 0x24: "Byte", 0x25: "IntZero", 0x26: "IntOne",
    0x27: "True", 0x28: "False", 0x29: "NativeParm", 0x2A: "NoObject", 0x2C: "IntByte",
    0x2D: "BoolVar", 0x2E: "DynCast", 0x2F: "Iterator", 0x30: "IterPop", 0x31: "IterNext",
    0x32: "StructEq", 0x33: "StructNe", 0x34: "UStr", 0x35: "StructMember", 0x36: "DynArrayLen",
    0x37: "GlobalFunc", 0x38: "PrimCast", 0x39: "DynArrayInsert", 0x3A: "ReturnNothing",
    0x3F: "EmptyDelegate", 0x40: "DynArrayRemove", 0x42: "DelegateFunc", 0x43: "DelegateProp",
    0x44: "LetDelegate", 0x45: "Cond", 0x46: "DynArrayFind", 0x47: "DynArrayFindStruct",
    0x48: "Out", 0x49: "DefParm", 0x4A: "EmptyParm", 0x4B: "InstDelegate", 0x51: "IfaceContext",
    0x52: "IfaceCast", 0x53: "EOS", 0x54: "DynArrayAdd", 0x55: "DynArrayAddItem",
    0x56: "DynArrayRemoveItem", 0x57: "DynArrayInsertItem", 0x58: "DynArrayIter", 0x59: "DynArraySort",
    0x5A: "FilterEditorOnly",
}

NATIVES = {}
_np = os.path.join(os.path.dirname(__file__), "..", "work", "natives.json")
if os.path.exists(_np):
    NATIVES = {int(k): v.split(" / ")[-1] for k, v in json.load(open(_np)).items()}


def fmt_field(pkg, kind, v):
    if kind == "obj":
        return "%s(%d)" % (pkg.full_name(v) if v else "None", v)
    if kind == "name":
        return "'%s'" % pkg.name(v[0], v[1])
    if kind == "str":
        return repr(v.rstrip(b"\0").decode("latin-1"))
    if kind in ("abs",):
        return "@%04x" % v
    if kind == "rel":
        return "+%d" % v
    return str(v)


def render(pkg, t, depth=0):
    name = OPS.get(t.op, "op%02x" % t.op)
    if t.native is not None:
        name = "Native[%s %d]" % (NATIVES.get(t.native, "?"), t.native)
    fs = ", ".join(fmt_field(pkg, k, v) for k, _, v in t.fields)
    kids = [render(pkg, k, depth + 1) for k in t.kids if k.op != 0x16]
    s = name
    if fs:
        s += "<" + fs + ">"
    if kids:
        s += "(" + ", ".join(kids) + ")"
    return s


def disasm(pkg, e):
    code_off, mem, stor = parse_function(pkg.data, e.off, e.size)
    code = bytes(pkg.data[code_off:code_off + stor])
    d = Decoder(code, pkg)
    stmts = d.statements()
    lines = []
    for s in stmts:
        lines.append("%04x/%04x  %s" % (s.mpos, s.pos, render(pkg, s)))
    return mem, stor, lines


if __name__ == "__main__":
    pkg = Package(sys.argv[1])
    for full in sys.argv[2:]:
        e = pkg.find(full)
        mem, stor, lines = disasm(pkg, e)
        print("== %s export %d mem %d stor %d" % (full, e.idx, mem, stor))
        print("\n".join(lines))
