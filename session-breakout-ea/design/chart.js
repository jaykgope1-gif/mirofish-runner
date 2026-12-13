// One drawing used by the logo, the cover and the guide: the 08:00-10:00
// range box and the candle that breaks out of it. Prices are in arbitrary
// units: range low = 40, range high = 60.
const RANGE = [
  [50, 54, 46, 52], [52, 58, 49, 55], [55, 60, 51, 52], [52, 53, 43, 45],
  [45, 48, 40, 47], [47, 53, 45, 51], [51, 56, 48, 49], [49, 52, 44, 50],
];
const AFTER = [
  [50, 55, 47, 54], [54, 59, 52, 57], [57, 66, 56, 65], [65, 70, 62, 68],
  [68, 72, 64, 66], [66, 71, 63, 70], [70, 76, 68, 74], [74, 77, 69, 71],
  [71, 75, 67, 73], [73, 80, 71, 78], [78, 81, 74, 76], [76, 82, 75, 81],
];
const C = { bg: '#0f172a', grid: '#1e293b', candle: '#94a3b8', candleDim: '#475569',
            range: '#38bdf8', buy: '#22c55e', sell: '#ef4444', text: '#cbd5e1', mute: '#64748b' };

function chartSVG({ w, h, pad = [20, 20, 20, 20], after = 12, labels = false, bg = true,
                    stroke = 1.5, minP = 34, maxP = 84, gap = 0.34, rangeSel = null, lines = true }) {
  const RNG = rangeSel ? rangeSel.map(i => RANGE[i]) : RANGE;
  const [pt, pr, pb, pl] = pad;
  const n = RNG.length + after;
  const cw = (w - pl - pr) / n;
  const y = p => pt + (maxP - p) / (maxP - minP) * (h - pt - pb);
  const xc = i => pl + cw * (i + 0.5);
  const body = cw * (1 - gap);
  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">`;
  if (bg) s += `<rect width="${w}" height="${h}" fill="${C.bg}"/>`;

  const x0 = pl, x1 = pl + cw * RNG.length, xEnd = pl + cw * n;
  // range box
  s += `<rect x="${x0}" y="${y(60)}" width="${x1 - x0}" height="${y(40) - y(60)}" fill="${C.range}" fill-opacity="0.12" stroke="${C.range}" stroke-width="${stroke}"/>`;
  // range lines carried across the entry window
  const dash = `stroke-dasharray="${Math.max(2, stroke * 2)} ${Math.max(3, stroke * 2.5)}"`;
  if (lines) {
    s += `<line x1="${x1}" y1="${y(60)}" x2="${xEnd}" y2="${y(60)}" stroke="${C.buy}" stroke-width="${stroke}" ${dash}/>`;
    if (lines !== 'high')
      s += `<line x1="${x1}" y1="${y(40)}" x2="${xEnd}" y2="${y(40)}" stroke="${C.sell}" stroke-width="${stroke}" ${dash}/>`;
  }

  const all = RNG.concat(AFTER.slice(0, after));
  all.forEach(([o, hi, lo, c], i) => {
    const breakout = i === RNG.length + 2;
    const col = breakout ? C.buy : (i < RNG.length ? C.candle : C.candleDim);
    const up = c >= o;
    s += `<line x1="${xc(i)}" y1="${y(hi)}" x2="${xc(i)}" y2="${y(lo)}" stroke="${col}" stroke-width="${stroke}"/>`;
    const top = y(Math.max(o, c)), bh = Math.max(stroke, Math.abs(y(o) - y(c)));
    s += up
      ? `<rect x="${xc(i) - body / 2}" y="${top}" width="${body}" height="${bh}" fill="${breakout ? C.buy : C.bg}" stroke="${col}" stroke-width="${stroke}"/>`
      : `<rect x="${xc(i) - body / 2}" y="${top}" width="${body}" height="${bh}" fill="${col}" stroke="${col}" stroke-width="${stroke}"/>`;
  });

  if (labels) {
    const f = `font-family="JetBrains Mono, monospace" font-size="13"`;
    const bx = xc(RNG.length + 2);
    s += `<circle cx="${bx}" cy="${y(60)}" r="5" fill="${C.bg}" stroke="${C.buy}" stroke-width="2"/>`;
    s += `<text x="${bx + 12}" y="${y(60) + 18}" fill="${C.buy}" ${f}>Buy: Bid crosses the high</text>`;
    s += `<text x="${x0 + 6}" y="${y(60) - 10}" fill="${C.range}" ${f}>range high</text>`;
    s += `<text x="${x0 + 6}" y="${y(40) + 22}" fill="${C.range}" ${f}>range low</text>`;
    s += `<text x="${x1 + 8}" y="${y(40) + 22}" fill="${C.sell}" ${f}>Sell: Bid crosses the low</text>`;
    const ty = h - 8;
    s += `<text x="${x0}" y="${ty}" fill="${C.mute}" ${f}>08:00</text>`;
    s += `<text x="${x1}" y="${ty}" fill="${C.mute}" ${f} text-anchor="middle">10:00</text>`;
    s += `<text x="${xEnd}" y="${ty}" fill="${C.mute}" ${f} text-anchor="end">18:00</text>`;
    s += `<line x1="${x1}" y1="${pt - 6}" x2="${x1}" y2="${h - pb + 4}" stroke="${C.grid}" stroke-width="1"/>`;
  }
  return s + '</svg>';
}
