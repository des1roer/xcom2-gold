#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd /c/dev/xcom2-cheats
A=/c/Android/Sdk/platform-tools/adb.exe
S=${SERIAL:-19279312}
D=/sdcard/Android/obb/com.feralinteractive.xcom2_android
check() {
    local local_file=$1 remote=$2 start=$3 len=$4
    local skip=$((start / 65536)) cnt=$((len / 65536))
    l=$(dd if="$local_file" bs=65536 skip=$skip count=$cnt 2>/dev/null | sha1sum | cut -c1-40)
    r=$("$A" -s "$S" shell "dd if=$remote bs=65536 skip=$skip count=$cnt 2>/dev/null | sha1sum" | cut -c1-40)
    echo "$remote @$start $l $r $([ "$l" = "$r" ] && echo OK || echo MISMATCH)"
}
check out/obb0 "$D/main.76793.com.feralinteractive.xcom2_android.obb" 0 4194304
check out/obb0 "$D/main.76793.com.feralinteractive.xcom2_android.obb" 20512768 262144
check out/obb1 "$D/patch.76793.com.feralinteractive.xcom2_android.obb" 1200160768 8060928
check out/obb1 "$D/patch.76793.com.feralinteractive.xcom2_android.obb" 1028980736 65536
