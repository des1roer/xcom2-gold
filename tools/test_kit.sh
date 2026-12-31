#!/bin/sh
set -e
ROOT=/mnt/c/dev/xcom2-cheats
NEW=$ROOT/release/XCOM2_1.5.5RC2_cheats_patch.zip
OLD=$ROOT/work/kittest/XCOM2_1.5.5RC2_cheats_patch/payload
OLD11=$ROOT/work/kit11/XCOM2_1.5.5RC2_cheats_patch/payload
T=/tmp/x2kit
rm -rf "$T"
mkdir -p "$T/obb"
cd "$T"
unzip -q "$NEW"
K=$T/XCOM2_1.5.5RC2_cheats_patch/payload
P=com.feralinteractive.xcom2_android
F0=$T/obb/main.76793.$P.obb
F1=$T/obb/patch.76793.$P.obb
truncate -s 2146416270 "$F0"
truncate -s 1741955141 "$F1"
put() {
    dir=$1
    while read -r file start count orig mod blob; do
        if [ "$file" = 0 ]; then f=$F0; else f=$F1; fi
        dd if="$dir/$blob" of="$f" bs=65536 seek="$start" conv=notrunc 2>/dev/null
    done < "$K/regions.txt"
}
run() { echo "== $1"; OBB_DIR=$T/obb sh "$K/apply.sh" "$2" || echo "exit $?"; }
put "$OLD/mod"
run "1.0 -> new install" install
run "again" install
put "$OLD11/mod"
run "1.1 -> new install" install
put "$OLD/mod"
run "1.0 -> restore" restore
run "restore" restore
run "install on original" install
dd if=/dev/urandom of="$F1" bs=65536 seek=15701 count=1 conv=notrunc 2>/dev/null
run "foreign data" install
