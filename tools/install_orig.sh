#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
A=/c/Android/Sdk/platform-tools/adb.exe
S=${SERIAL:-19279312}
SRC=${1:-D:/chrome/xcom-2-collection-v1.5.5RC2-full-android-1.ru.apk}
PKG=com.feralinteractive.xcom2_android
"$A" -s "$S" uninstall "$PKG" || true
"$A" -s "$S" install "$SRC"
"$A" -s "$S" shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null
for i in $(seq 1 60); do
    sleep 5
    "$A" -s "$S" shell "ls -l /sdcard/Android/obb/$PKG/ 2>/dev/null" || true
    n=$("$A" -s "$S" shell "stat -c%s /sdcard/Android/obb/$PKG/*.obb 2>/dev/null" | tr -d '\r' | paste -sd' ')
    if [ "$n" = "2146416270 1741955141" ] || [ "$n" = "1741955141 2146416270" ]; then echo "obbs copied"; break; fi
done
