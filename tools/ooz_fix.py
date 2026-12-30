import sys

args = sys.argv[1:]
debug = False
if args[0] == "--debug":
    debug = True
    args = args[1:]
src = open(args[0], encoding="latin-1").read()

if debug:
    src = src.replace("return -1;", '{ fprintf(stderr, "E%d\\n", __LINE__); return -1; }')
    src = src.replace("return false;", '{ fprintf(stderr, "F%d\\n", __LINE__); return false; }')
    for nl in ("\r\n", "\n"):
        src = src.replace(
            "  int src_used = -1;" + nl + "  switch (chunk_type) {",
            '  int src_used = -1; fprintf(stderr, "ct=%d src=%d dst=%d\\n", chunk_type, src_size, dst_size);' + nl + "  switch (chunk_type) {",
        )
else:
    old = "    memset(output, syms[0], output_size);\r\n    return src - src_end;"
    if old not in src:
        old = old.replace("\r\n", "\n")
    new = old.replace("return src - src_end;", "return (int)src_size;")
    assert src.count(old) == 1
    src = src.replace(old, new)
open(args[1], "w", encoding="latin-1", newline="").write(src)
