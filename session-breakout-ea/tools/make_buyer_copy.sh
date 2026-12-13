#!/usr/bin/env bash
# Make a copy of the EA source locked to one buyer's MT5 login (for Payhip / direct sales).
# Usage:  tools/make_buyer_copy.sh 12345678
# Then open the new file in MetaEditor, press F7, and send the buyer ONLY the .ex5 file.
# Never use a locked copy for the MQL5 Market.
set -euo pipefail
LOGIN="${1:-}"
if ! [[ "$LOGIN" =~ ^[0-9]{3,20}$ ]]; then echo "Give the buyer's MT5 login number, e.g. $0 12345678"; exit 1; fi
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/MQL5/Experts/SessionBreakoutEA.mq5"
OUTDIR="$HERE/buyer_copies"; mkdir -p "$OUTDIR"
OUT="$OUTDIR/SessionBreakoutEA_$LOGIN.mq5"
grep -q '^#define LOCKED_ACCOUNT 0$' "$SRC" || { echo "Source must have '#define LOCKED_ACCOUNT 0'"; exit 1; }
sed "s/^#define LOCKED_ACCOUNT 0$/#define LOCKED_ACCOUNT $LOGIN/" "$SRC" > "$OUT"
grep -q "^#define LOCKED_ACCOUNT $LOGIN$" "$OUT"
echo "Locked copy written: $OUT"
echo "Next: copy it to MQL5/Experts in MetaEditor, press F7, send the buyer SessionBreakoutEA_$LOGIN.ex5"
