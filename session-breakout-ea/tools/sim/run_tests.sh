#!/usr/bin/env bash
# Compile-check and simulate SessionBreakoutEA.mq5 with g++ (dev tool, not MetaTrader).
# Usage: tools/sim/run_tests.sh   (from the session-breakout-ea folder or anywhere)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
EA="$HERE/../../MQL5/Experts/SessionBreakoutEA.mq5"
OUT="${TMPDIR:-/tmp}/sbea_sim"; mkdir -p "$OUT"
cp "$HERE/mql5_shim.h" "$OUT/"
python3 "$HERE/prep.py" "$EA" "$OUT/ea_const.cpp" const
echo "== strict compile check (inputs read-only)"
g++ -std=c++17 -fsyntax-only -Wall -Wextra -Wconversion -Wshadow -Wno-unused-parameter -Werror "$OUT/ea_const.cpp"
echo "   ok, 0 warnings"
python3 "$HERE/prep.py" "$EA" "$OUT/ea_sim.cpp" sim
cp "$HERE/sim_main.cpp" "$OUT/"
g++ -std=c++17 -O2 -w -o "$OUT/sim" "$OUT/sim_main.cpp"
"$OUT/sim"
