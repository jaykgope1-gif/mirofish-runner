#!/usr/bin/env bash
# Zip the user guide, presets and risk disclaimer for the Payhip product download.
# Optional: pass a compiled .ex5 to include it (only for unlocked / MQL5-style sales).
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$HERE/dist"; mkdir -p "$OUT"
TMP="$(mktemp -d)"; D="$TMP/SessionBreakoutEA"; mkdir -p "$D/Presets"
cp "$HERE/listing/SessionBreakoutEA_User_Guide.pdf" "$D/"
cp "$HERE/listing/Risk_Disclaimer.txt" "$D/"
cp "$HERE"/presets/*.set "$D/Presets/"
if [ "${1:-}" != "" ]; then cp "$1" "$D/"; fi
( cd "$TMP" && python3 -c "import shutil; shutil.make_archive('pack','zip','.','SessionBreakoutEA')" )
mv "$TMP/pack.zip" "$OUT/SessionBreakoutEA_Buyer_Pack.zip"; rm -rf "$TMP"
echo "Written: $OUT/SessionBreakoutEA_Buyer_Pack.zip"
