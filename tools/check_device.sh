#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd /c/dev/xcom2-cheats
A=/c/Android/Sdk/platform-tools/adb.exe
S=${SERIAL:-19279312}
P=com.feralinteractive.xcom2_android
D=/sdcard/Android/obb/$P
NAMES=("$D/main.76793.$P.obb" "$D/patch.76793.$P.obb")
python -I - <<'EOF' > work/regions.tsv
import json
for m in json.load(open("out/obbpatch/meta.json")):
    print(m["file"], m["start"], m["len"], m["blob"])
EOF
bad=0
while read -r file start len blob; do
    blob=${blob%$'\r'}
    l=$(sha1sum "out/obbpatch/$blob" | cut -c1-40)
    r=$("$A" -s "$S" shell "dd if=${NAMES[$file]} bs=65536 skip=$((start / 65536)) count=$((len / 65536)) 2>/dev/null | sha1sum" < /dev/null | cut -c1-40)
    if [ "$l" = "$r" ]; then echo "$blob OK"; else echo "$blob MISMATCH"; bad=1; fi
done < work/regions.tsv
exit $bad
