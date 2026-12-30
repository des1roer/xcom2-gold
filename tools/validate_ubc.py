import collections
import sys
import traceback

sys.path.insert(0, __import__("os").path.dirname(__file__))
from upk import Package
from ubc import Decoder, parse_function

pkg = Package(sys.argv[1])
ok = 0
fails = collections.Counter()
examples = {}
for e in pkg.exports:
    if pkg.class_name(e.idx) != "Function":
        continue
    code_off, mem, stor = parse_function(pkg.data, e.off, e.size)
    code = bytes(pkg.data[code_off:code_off + stor])
    d = Decoder(code, pkg)
    try:
        d.statements()
        if d.p != stor or d.m != mem:
            key = "size mismatch"
            fails[key] += 1
            examples.setdefault(key, (pkg.full_name(e.idx), d.p, stor, d.m, mem))
        else:
            ok += 1
    except Exception as ex:
        key = str(ex).split(" at ")[0]
        fails[key] += 1
        examples.setdefault(key, (pkg.full_name(e.idx), repr(ex)))
print("ok", ok)
for k, v in fails.most_common(30):
    print(v, k, examples[k])
