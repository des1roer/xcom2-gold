#!/bin/sh
set -e
SRC=/mnt/c/dev/reference/ooz-zao
OUT=/mnt/c/dev/xcom2-cheats/tools/bin
mkdir -p "$OUT"
cd "$SRC"
python3 /mnt/c/dev/xcom2-cheats/tools/ooz_fix.py kraken.cpp kraken_fixed.cpp
g++ -O2 -std=c++17 -w -Isimde -o "$OUT/ooz" \
  bitknit.cpp compr_entropy.cpp compr_kraken.cpp compr_leviathan.cpp \
  compr_match_finder.cpp compr_mermaid.cpp compr_multiarray.cpp compr_tans.cpp \
  compress.cpp kraken_fixed.cpp lzna.cpp
rm kraken_fixed.cpp
echo built "$OUT/ooz"
