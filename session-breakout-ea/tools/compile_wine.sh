#!/usr/bin/env bash
# Compile SessionBreakoutEA.mq5 with the real MetaEditor under Wine on Linux (no Windows PC needed).
# Tested in a cloud container, 13 Dec 2026: MT5 build 6410, WineHQ 11.0, result "0 errors, 0 warnings".
# One-time setup (needs dl.winehq.org, download.mql5.com and api1..api15.mql5.net reachable):
#   - WineHQ stable 11 (Ubuntu's own wine 9.0 crashes here and trips MT5's debugger check)
#   - xvfb, then run mt5setup.exe /auto, then terminal64.exe /portable once to unpack MQL5/Include
# Gotcha: Wine aborts with "free(): invalid pointer" when TMPDIR=/tmp is set, so it is unset below.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
MT5="${MT5_DIR:-/root/.wine/drive_c/Program Files/MetaTrader 5}"
SRC="${1:-$HERE/MQL5/Experts/SessionBreakoutEA.mq5}"
NAME="$(basename "$SRC" .mq5)"
cp "$SRC" "$MT5/MQL5/Experts/$NAME.mq5"
rm -f "$MT5/MQL5/Experts/$NAME.ex5" "$MT5/compile.log"
pgrep Xvfb >/dev/null || (Xvfb :55 -screen 0 1280x800x24 >/dev/null 2>&1 &)
cd "$MT5"
env -u TMPDIR -u TEMP -u TMP WINEDEBUG=-all DISPLAY="${DISPLAY:-:55}" \
  /opt/wine-stable/bin/wine MetaEditor64.exe /portable /compile:"MQL5\\Experts\\$NAME.mq5" /log:"compile.log" || true
RESULT="$(iconv -f UTF-16LE -t UTF-8 "$MT5/compile.log" | tr -d '\r' | grep -E 'Result:|error|warning' || true)"
echo "$RESULT"
mkdir -p "$HERE/build"
[ -f "$MT5/MQL5/Experts/$NAME.ex5" ] && cp "$MT5/MQL5/Experts/$NAME.ex5" "$HERE/build/" && echo "Copied to build/$NAME.ex5"
echo "$RESULT" | grep -q "Result: 0 errors, 0 warnings"
