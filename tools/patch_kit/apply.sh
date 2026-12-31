#!/system/bin/sh
PKG=com.feralinteractive.xcom2_android
D=${OBB_DIR:-/sdcard/Android/obb/$PKG}
F0=$D/main.76793.$PKG.obb
F1=$D/patch.76793.$PKG.obb
BS=65536
cd "$(dirname "$0")" || exit 1
mode=${1:-install}

size() { stat -c%s "$1" 2>/dev/null; }
if [ "$(size "$F0")" != 2146416270 ] || [ "$(size "$F1")" != 1741955141 ]; then
    echo "OBB not found or wrong size. Install the original APK and launch the game once."
    exit 1
fi

target() { if [ "$1" = 0 ]; then echo "$F0"; else echo "$F1"; fi; }
digest() { dd if="$1" bs=$BS skip="$2" count="$3" 2>/dev/null | sha1sum | cut -c1-40; }
older() { [ -f known.txt ] && grep -q "^$1 $2\$" known.txt; }

if [ -z "$OBB_DIR" ]; then am force-stop $PKG; fi

todo=""
while read -r file start count orig mod blob; do
    f=$(target "$file")
    cur=$(digest "$f" "$start" "$count")
    if [ "$mode" = install ]; then want=$mod; from=$orig; else want=$orig; from=$mod; fi
    if [ "$cur" = "$want" ]; then
        echo "$blob: already done"
    elif [ "$cur" = "$from" ] || older "$blob" "$cur"; then
        todo="$todo $blob"
    else
        echo "$blob: unexpected data, this is a different game version. Nothing changed."
        exit 1
    fi
done < regions.txt

while read -r file start count orig mod blob; do
    case " $todo " in *" $blob "*) ;; *) continue ;; esac
    f=$(target "$file")
    if [ "$mode" = install ]; then src=mod/$blob; want=$mod; else src=orig/$blob; want=$orig; fi
    dd if="$src" of="$f" bs=$BS seek="$start" conv=notrunc 2>/dev/null
    if [ "$(digest "$f" "$start" "$count")" = "$want" ]; then
        echo "$blob: written"
    else
        echo "$blob: write check FAILED"
        exit 1
    fi
done < regions.txt

if [ "$mode" = install ]; then echo "Cheats installed."; else echo "Original data restored."; fi
