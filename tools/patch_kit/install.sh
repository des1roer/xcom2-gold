#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"
MODE=${1:-install}
ADB=${ADB:-adb}
SER=()
if [ -n "${ANDROID_SERIAL:-}" ]; then SER=(-s "$ANDROID_SERIAL"); fi
"$ADB" "${SER[@]}" shell rm -rf /data/local/tmp/x2cheats
"$ADB" "${SER[@]}" push payload /data/local/tmp/x2cheats
"$ADB" "${SER[@]}" shell sh /data/local/tmp/x2cheats/apply.sh "$MODE"
"$ADB" "${SER[@]}" shell rm -rf /data/local/tmp/x2cheats
