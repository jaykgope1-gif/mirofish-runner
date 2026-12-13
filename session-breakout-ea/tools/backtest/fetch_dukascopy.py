"""Download Dukascopy M1 BID and ASK candles (one file per UTC day) and write
a CSV per symbol: utc_epoch,open,high,low,close,spread  (bid prices, ask-bid at close).
Minutes with no ticks (volume 0) are dropped, like MT5 which builds no bar without ticks.
Usage: python3 fetch_dukascopy.py SYMBOL SCALE START(YYYY-MM-DD) END(YYYY-MM-DD) OUT.csv"""
import sys, lzma, struct, datetime as dt, urllib.request, concurrent.futures as cf, time

sym, scale, start, end, out = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
d0 = dt.date.fromisoformat(start); d1 = dt.date.fromisoformat(end)
days = [d0 + dt.timedelta(n) for n in range((d1 - d0).days + 1)]
days = [d for d in days if d.weekday() != 5]            # Saturday UTC has no trading

def get(day, side):
    url = f"https://datafeed.dukascopy.com/datafeed/{sym}/{day.year}/{day.month-1:02d}/{day.day:02d}/{side}_candles_min_1.bi5"
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                raw = r.read()
            if not raw:
                return []
            data = lzma.decompress(raw)
            return [struct.unpack('>5if', data[i:i+24]) for i in range(0, len(data), 24)]
        except Exception as e:
            if attempt == 4:
                print("FAILED", url, e, file=sys.stderr); return None
            time.sleep(2 * (attempt + 1))

def day_rows(day):
    bid, ask = get(day, 'BID'), get(day, 'ASK')
    if bid is None or ask is None:
        return day, None
    base = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    askc = {a[0]: a[2] for a in ask}
    rows = []
    for t, o, c, l, h, v in bid:
        if v <= 0:
            continue
        spread = (askc.get(t, c) - c) / scale
        rows.append(f"{base+t},{o/scale:.6f},{h/scale:.6f},{l/scale:.6f},{c/scale:.6f},{max(spread,0):.6f}")
    return day, rows

results, failed = {}, 0
with cf.ThreadPoolExecutor(16) as ex:
    for i, (day, rows) in enumerate(ex.map(day_rows, days)):
        if rows is None: failed += 1; continue
        results[day] = rows
        if i % 100 == 0: print(sym, day, len(rows), flush=True)
with open(out, 'w') as f:
    for day in sorted(results):
        f.write("\n".join(results[day]) + ("\n" if results[day] else ""))
print(f"{sym}: {sum(len(r) for r in results.values())} bars, {len(results)} days, failed days {failed}")
