// Injected into the live calculator page (https://admathpro.netlify.app) while recording.
// Restyles the page into a 1080x1920 vertical canvas and draws captions, cursor and CTA.
// window.__render(t) is called once per frame with the time in seconds.
(() => {
  const ZOOM = 1.75;          // calculator scale on the 1080px-wide canvas
  const TOP = 470;            // calculator top edge (px) before panning
  const RESULTS_BOTTOM = 1500; // where the results box bottom settles after it opens

  const css = `
    html,body{ width:1080px; height:1920px; overflow:hidden; }
    body{ padding:0 !important; align-items:flex-start !important;
      background:#0f172a radial-gradient(900px 900px at 50% 58%, rgba(56,189,248,.10), rgba(15,23,42,0) 70%) !important; }
    *{ font-family:"Inter","Segoe UI",Roboto,-apple-system,sans-serif !important; }
    .container{ zoom:${ZOOM}; box-shadow:0 0 0 1px rgba(56,189,248,.25), 0 20px 60px rgba(0,0,0,.6) !important; }
    .callout{ display:none !important; }
    #results{ transform-origin:50% 0; }
    .res-row:last-child{ font-size:1.18rem; margin:6px -8px 0; padding:10px 8px !important; border-radius:8px; }
    .res-row:last-child.is-loss{ background:rgba(239,68,68,.14); box-shadow:inset 0 0 0 1px rgba(239,68,68,.55); }
    .res-row:last-child.is-gain{ background:rgba(34,197,94,.14); box-shadow:inset 0 0 0 1px rgba(34,197,94,.6); }
    #profit{ display:inline-block; transform-origin:100% 50%; }
    #profit.loss{ color:#ef4444 !important; }
    #profit:not(.loss){ color:#22c55e !important; }
    #profit:not(.loss)::before{ content:"+"; }

    #rb{ position:fixed; left:0; right:0; top:0; height:470px; z-index:20; pointer-events:none;
      background:linear-gradient(#0f172a 0%, #0f172a 86%, rgba(15,23,42,0) 100%); }
    .bn{ position:absolute; left:0; right:0; top:170px; display:none; text-align:center; }
    .ln{ display:table; margin:0 auto; white-space:nowrap; font-family:"Inter Display","Inter",sans-serif !important;
      font-weight:900; font-size:82px; line-height:1.08; letter-spacing:-.02em; color:#fff;
      text-shadow:0 6px 24px rgba(0,0,0,.6); }
    .w{ display:inline-block; margin:0 .13em; will-change:transform; }
    .cy{ color:#38bdf8; } .rd{ color:#ef4444; } .gr{ color:#22c55e; }

    #cursor{ position:fixed; left:0; top:0; width:54px; height:54px; z-index:40; pointer-events:none;
      filter:drop-shadow(0 4px 8px rgba(0,0,0,.6)); }
    .ripple{ position:fixed; z-index:39; pointer-events:none; border-radius:50%;
      border:5px solid #38bdf8; transform:translate(-50%,-50%); }

    #cta{ position:fixed; left:50%; top:1560px; z-index:30; pointer-events:none; opacity:0;
      transform:translateX(-50%); text-align:center; white-space:nowrap;
      background:#0b1324; border:4px solid #22c55e; border-radius:999px; padding:22px 56px 24px; }
    #cta .c1{ font-family:"Inter Display","Inter",sans-serif !important; font-weight:900; font-size:52px;
      color:#fff; letter-spacing:-.01em; line-height:1.1; }
    #cta .c2{ font-weight:700; font-size:38px; color:#38bdf8; margin-top:4px; letter-spacing:.01em; }
  `;
  const style = document.createElement('style');
  style.textContent = css;
  document.head.appendChild(style);

  const W = (txt, cls = '') => txt.split(' ').map((w) => `<span class="w ${cls}">${w}</span>`).join(' ');
  const rb = document.createElement('div');
  rb.id = 'rb';
  rb.innerHTML = `
    <div class="bn" data-start="-0.3">
      <span class="ln">${W('WHY 90% OF ADS')}</span>
      <span class="ln">${W('LOSE MONEY 📉', 'cy')}</span>
    </div>
    <div class="bn" data-start="3.1">
      <span class="ln">${W('1.5%', 'cy')} ${W('CONVERSION =')}</span>
      <span class="ln">${W('-$550 LOSS ❌', 'rd')}</span>
    </div>
    <div class="bn" data-start="9.85">
      <span class="ln">${W('BETTER AD HOOK')} ${W('(4%)', 'cy')} ${W('=')}</span>
      <span class="ln">${W('+$200 PROFIT ✅', 'gr')}</span>
    </div>`;
  document.body.appendChild(rb);

  const cursor = document.createElement('div');
  cursor.id = 'cursor';
  cursor.innerHTML = `<svg viewBox="0 0 24 24" width="54" height="54"><path d="M4 2.5v17.2l4.6-4.3 3 6.6 3.1-1.4-3-6.5h6.3z"
    fill="#fff" stroke="#0f172a" stroke-width="1.4" stroke-linejoin="round"/></svg>`;
  document.body.appendChild(cursor);

  const cta = document.createElement('div');
  cta.id = 'cta';
  cta.innerHTML = `<div class="c1">TEST YOUR NUMBERS FREE 👆</div><div class="c2">admathpro.netlify.app</div>`;
  document.body.appendChild(cta);

  const ripples = [];
  const marks = { clicks: [], submits: [] };
  window.__mark = (kind, t) => { marks[kind].push(t); };

  // shrink any banner line that would exceed the 960px safe width
  document.querySelectorAll('.bn').forEach((b) => { b.style.display = 'block'; });
  document.querySelectorAll('.ln').forEach((l) => {
    let fs = 82;
    while (l.getBoundingClientRect().width > 960 && fs > 40) { fs -= 2; l.style.fontSize = fs + 'px'; }
  });
  document.querySelectorAll('.bn').forEach((b) => { b.style.display = 'none'; });

  const clamp = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
  const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
  const easeInOut = (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const back = (x) => { x = clamp(x); const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };

  const point = (k) => {
    if (k.x !== undefined) return { x: k.x, y: k.y };
    const r = document.querySelector(k.sel).getBoundingClientRect();
    const fx = k.sel === '.calc-btn' ? 0.5 : 0.62;
    return { x: r.left + r.width * fx, y: r.top + r.height * 0.5 };
  };
  window.__point = (sel) => point({ sel });

  // cursor path: be at each target by its time, moving from the previous keyframe
  const path = [
    [0, '#price'], [0.3, '#price'], [0.6, '#cost'], [0.75, '#cost'], [1.0, '#budget'], [1.15, '#budget'],
    [1.55, '#rate'], [1.75, '#rate'], [2.1, '#cpc'], [2.6, '#cpc'], [2.95, '.calc-btn'],
    [7.5, '.calc-btn'], [7.95, '#rate'], [9.2, '#rate'], [9.7, '.calc-btn'], [12.0, '.calc-btn'],
    [12.6, { x: 940, y: 1380 }],
  ].map(([t, s]) => ({ t, ...(typeof s === 'string' ? { sel: s } : s) }));
  const cursorAt = (t) => {
    if (t <= path[0].t) return point(path[0]);
    for (let i = 0; i < path.length - 1; i++) {
      const a = path[i], b = path[i + 1];
      if (t <= b.t) {
        const p = easeInOut((t - a.t) / (b.t - a.t || 1));
        const pa = point(a), pb = point(b);
        return { x: pa.x + (pb.x - pa.x) * p, y: pa.y + (pb.y - pa.y) * p };
      }
    }
    return point(path[path.length - 1]);
  };

  const container = document.querySelector('.container');
  const results = document.getElementById('results');
  const profit = document.getElementById('profit');
  const profitRow = profit.parentElement;
  const rate = document.getElementById('rate');
  const btn = document.querySelector('.calc-btn');
  let pan = 0, panTarget = null;

  window.__render = (t) => {
    // --- camera pan once results open, so the results box sits above the CTA area
    const s1 = marks.submits[0];
    if (s1 !== undefined && panTarget === null) {
      const bottom = results.getBoundingClientRect().bottom - pan;
      panTarget = Math.min(0, RESULTS_BOTTOM - bottom);
    }
    pan = panTarget === null ? 0 : panTarget * easeOut((t - s1 - 0.15) / 0.6);
    container.style.marginTop = (TOP + pan) / ZOOM + 'px';

    // --- results pop + profit emphasis
    if (s1 !== undefined) {
      const p = back((t - s1) / 0.35);
      results.style.transform = `scale(${0.85 + 0.15 * p})`;
      results.style.opacity = clamp((t - s1) / 0.15);
    }
    const loss = profit.classList.contains('loss');
    profitRow.classList.toggle('is-loss', s1 !== undefined && loss);
    profitRow.classList.toggle('is-gain', s1 !== undefined && !loss);
    const s2 = marks.submits[1];
    const flip = s2 !== undefined ? t - s2 : (s1 !== undefined ? t - s1 : -1);
    const bump = flip >= 0 && flip < 0.5 ? 1 + 0.35 * Math.sin(Math.PI * clamp(flip / 0.5)) : 1;
    const glowCol = loss ? '239,68,68' : '34,197,94';
    const pulse = s1 !== undefined ? 0.55 + 0.45 * Math.sin(t * 6) : 0;
    profit.style.transform = `scale(${bump})`;
    profit.style.textShadow = s1 !== undefined ? `0 0 ${10 + 10 * pulse}px rgba(${glowCol},.85)` : 'none';

    // --- highlight the conversion-rate box during the tweak
    if (t >= 7.6 && t < 9.8) {
      const g = 0.6 + 0.4 * Math.sin((t - 7.6) * 8);
      rate.style.boxShadow = `0 0 0 3px rgba(56,189,248,${0.5 + 0.3 * g}), 0 0 ${14 + 10 * g}px rgba(56,189,248,.8)`;
      rate.style.borderColor = '#38bdf8';
    } else {
      rate.style.boxShadow = 'none';
      rate.style.borderColor = '';
    }

    // --- button press feedback
    const lastSubmit = marks.submits.length ? marks.submits[marks.submits.length - 1] : -9;
    btn.style.transform = t - lastSubmit >= 0 && t - lastSubmit < 0.12 ? 'scale(.96)' : 'none';

    // --- kinetic banner
    const bns = [...document.querySelectorAll('.bn')];
    let active = 0;
    bns.forEach((b, i) => { if (t >= +b.dataset.start) active = i; });
    bns.forEach((b, i) => {
      b.style.display = i === active ? 'block' : 'none';
      if (i !== active) return;
      const start = +b.dataset.start;
      b.querySelectorAll('.w').forEach((w, j) => {
        const p = (t - start - j * 0.06) / 0.3;
        const e = back(p);
        w.style.opacity = clamp(p * 2.5);
        w.style.transform = `translateY(${(1 - e) * 46}px) scale(${0.55 + 0.45 * e})`;
      });
    });

    // --- cursor + click ripples
    const c = cursorAt(t);
    const fade = 1 - clamp((t - 12.0) / 0.5);
    cursor.style.transform = `translate(${c.x - 9}px, ${c.y - 5}px)`;
    cursor.style.opacity = fade;
    marks.clicks.forEach((ct, i) => {
      if (!ripples[i]) {
        const r = document.createElement('div');
        r.className = 'ripple';
        r.dataset.x = c.x; r.dataset.y = c.y;
        document.body.appendChild(r);
        ripples[i] = r;
      }
      const r = ripples[i];
      const p = (t - ct) / 0.45;
      const size = 20 + 90 * easeOut(p);
      Object.assign(r.style, { left: r.dataset.x + 'px', top: r.dataset.y + 'px', width: size + 'px',
        height: size + 'px', opacity: p >= 0 && p < 1 ? 1 - p : 0 });
    });

    // --- CTA pill
    const cp = (t - 12.0) / 0.45;
    const ce = back(cp);
    const glow = 0.5 + 0.5 * Math.sin((t - 12.0) * 5);
    cta.style.opacity = clamp(cp * 2);
    cta.style.transform = `translateX(-50%) translateY(${(1 - ce) * 80}px) scale(${0.8 + 0.2 * ce})`;
    cta.style.boxShadow = `0 0 ${30 + 30 * glow}px rgba(34,197,94,${0.45 + 0.35 * glow}), 0 0 0 ${6 + 6 * glow}px rgba(34,197,94,.18)`;

    return c;
  };
})();
