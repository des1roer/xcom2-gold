#!/bin/sh
set -e
SRC=/mnt/c/dev/reference/ooz-zao
OUT=/mnt/c/dev/xcom2-cheats/tools/bin
cd "$SRC"
python3 /mnt/c/dev/xcom2-cheats/tools/ooz_fix.py kraken.cpp /tmp/k1.cpp
python3 /mnt/c/dev/xcom2-cheats/tools/ooz_fix.py --debug /tmp/k1.cpp kraken_dbg.cpp
g++ -O1 -std=c++17 -w -Isimde -o "$OUT/ooz_dbg" \
  bitknit.cpp compr_entropy.cpp compr_kraken.cpp compr_leviathan.cpp \
  compr_match_finder.cpp compr_mermaid.cpp compr_multiarray.cpp compr_tans.cpp \
  compress.cpp kraken_dbg.cpp lzna.cpp
rm kraken_dbg.cpp
cd "$1"
"$OUT/ooz_dbg" -d -f "$2" /tmp/dbg.out 2>&1 | tail -12 || true
