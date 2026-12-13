"""Turn SessionBreakoutEA.mq5 into C++ for the compile check / simulator.
mode 'const'  : inputs become const (catches code that writes to an input)
mode 'sim'    : inputs become plain globals the simulator can set
Only strips MQL5-only syntax; the logic is untouched."""
import re, sys
src, dst, mode = sys.argv[1], sys.argv[2], sys.argv[3]
lock = sys.argv[4] if len(sys.argv) > 4 else None
out = ['#include "mql5_shim.h"']
for line in open(src, encoding='utf-8'):
    s = line.rstrip('\n')
    t = s.strip()
    if t.startswith('#property') or t.startswith('#include <Trade') or t.startswith('input group'):
        out.append('// ' + s); continue
    if lock and t.startswith('#define LOCKED_ACCOUNT'):
        s = '#define LOCKED_ACCOUNT ' + lock
    if t.startswith('input '):
        s = s.replace('input ', 'const ' if mode == 'const' else '', 1)
    out.append(s)
open(dst, 'w').write('\n'.join(out) + '\n')
