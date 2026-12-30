import json
import struct
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from upk import Package
from ubc import parse_function

out = {}
for path in sys.argv[2:]:
    pkg = Package(path)
    for e in pkg.exports:
        if pkg.class_name(e.idx) != "Function":
            continue
        code_off, mem, stor = parse_function(pkg.data, e.off, e.size)
        p = code_off + stor
        inative = struct.unpack_from("<H", pkg.data, p)[0]
        flags = struct.unpack_from("<I", pkg.data, p + 3)[0]
        q = p + 7
        if flags & 0x40:
            q += 2
        fi, fn = struct.unpack_from("<ii", pkg.data, q)
        if inative:
            out[inative] = pkg.full_name(e.idx) + " / " + pkg.name(fi, fn)
json.dump(out, open(sys.argv[1], "w"), indent=0, sort_keys=True)
print(len(out))
