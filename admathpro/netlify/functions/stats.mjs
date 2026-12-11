// Private stats page: /.netlify/functions/stats?k=<STATS_KEY>
import { getStore } from "@netlify/blobs";

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = (a, b) => (b ? Math.round((a / b) * 100) + "%" : "–");

export default async (req) => {
  const url = new URL(req.url);
  const key = Netlify.env.get("STATS_KEY");
  if (!key || url.searchParams.get("k") !== key) return new Response("Not found", { status: 404 });

  const days = Math.min(Math.max(parseInt(url.searchParams.get("days") || "30", 10) || 30, 1), 365);
  const since = new Date(Date.now() - (days - 1) * 864e5).toISOString().slice(0, 10);

  const store = getStore({ name: "analytics", consistency: "strong" });
  const rows = [];
  for await (const page of store.list({ paginate: true })) {
    for (const b of page.blobs) {
      const parts = b.key.split("/");
      if (parts.length !== 7) continue; // ignore anything not in the day/event/page/source/result/device/id format
      const [day, e, p, s, r, dev] = parts;
      if (day >= since) rows.push({ day, e, p, s, r, dev });
    }
  }

  const count = (f) => rows.filter(f).length;
  const views = (p) => count((x) => x.e === "view" && x.p === p);
  const calcView = views("home"), serviceView = views("service");
  const calcs = count((x) => x.e === "calc"), losses = count((x) => x.e === "calc" && x.r === "loss");
  const clicks = (e) => count((x) => x.e === e);

  const byDay = {};
  for (const x of rows) {
    const d = (byDay[x.day] ||= { calc: 0, service: 0, runs: 0, playbook: 0, order: 0, wa: 0 });
    if (x.e === "view" && x.p === "home") d.calc++;
    else if (x.e === "view" && x.p === "service") d.service++;
    else if (x.e === "calc") d.runs++;
    else if (x.e === "click_playbook") d.playbook++;
    else if (x.e === "click_order") d.order++;
    else if (x.e === "click_whatsapp") d.wa++;
  }
  const tally = (f, k) => {
    const m = {};
    for (const x of rows.filter(f)) m[x[k]] = (m[x[k]] || 0) + 1;
    return Object.entries(m).sort((a, b) => b[1] - a[1]);
  };
  const sources = tally((x) => x.e === "view", "s");
  const devices = tally((x) => x.e === "view", "dev");
  const allViews = count((x) => x.e === "view");

  const fig = (label, n, sub) => `<div class="fig"><small>${label}</small><b>${n}</b>${sub ? `<span>${sub}</span>` : ""}</div>`;
  const dayRows = Object.keys(byDay).sort().reverse().map((d) => {
    const v = byDay[d];
    return `<tr><td>${d}</td><td>${v.calc}</td><td>${v.runs}</td><td>${v.playbook}</td><td>${v.service}</td><td>${v.order}</td><td>${v.wa}</td></tr>`;
  }).join("") || `<tr><td colspan="7">No visits yet.</td></tr>`;
  const list = (arr) => arr.map(([k, n]) => `<tr><td>${esc(k)}</td><td>${n}</td><td>${pct(n, allViews)}</td></tr>`).join("") || `<tr><td colspan="3">No visits yet.</td></tr>`;

  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>AdMathPro stats</title><style>
body{margin:0;background:#0f172a;color:#e2e8f0;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-variant-numeric:tabular-nums}
.wrap{max-width:960px;margin:0 auto;padding:24px 20px 64px}h1{color:#fff;font-size:1.8rem;margin:0 0 4px}h2{color:#fff;font-size:1.15rem;margin:36px 0 8px}
p{color:#94a3b8;margin:0}a{color:#38bdf8}.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-top:24px}
.fig{border-top:2px solid #e2e8f0;padding-top:8px}.fig small{display:block;color:#94a3b8}.fig b{font-size:2rem;color:#fff;line-height:1.2}.fig span{display:block;color:#94a3b8;font-size:.85rem}
table{width:100%;border-collapse:collapse}td,th{padding:7px 8px 7px 0;border-bottom:1px solid #334155;text-align:right}td:first-child,th:first-child{text-align:left}th{color:#94a3b8;font-weight:600;font-size:.88rem}
.scroll{overflow-x:auto}</style></head><body><div class="wrap">
<h1>AdMathPro stats</h1><p>Last ${days} days (since ${since}). Times are UTC. Show <a href="?k=${encodeURIComponent(key)}&days=7">7</a> · <a href="?k=${encodeURIComponent(key)}&days=30">30</a> · <a href="?k=${encodeURIComponent(key)}&days=90">90</a> days.</p>
<div class="figs">
${fig("Calculator visits", calcView)}
${fig("Calculations run", calcs, `${pct(calcs, calcView)} of visits · ${pct(losses, calcs)} showed a loss`)}
${fig("Playbook clicks", clicks("click_playbook"), `${pct(clicks("click_playbook"), calcView)} of calculator visits`)}
${fig("Service page visits", serviceView)}
${fig("Order clicks", clicks("click_order"), `${pct(clicks("click_order"), serviceView)} of service visits`)}
${fig("WhatsApp taps", clicks("click_whatsapp"))}
</div>
<h2>By day</h2><div class="scroll"><table><thead><tr><th>Day</th><th>Calculator visits</th><th>Calculations</th><th>Playbook clicks</th><th>Service visits</th><th>Order clicks</th><th>WhatsApp</th></tr></thead><tbody>${dayRows}</tbody></table></div>
<h2>Where visits came from</h2><table><thead><tr><th>Source</th><th>Visits</th><th>Share</th></tr></thead><tbody>${list(sources)}</tbody></table>
<p style="margin-top:8px">Add <b>?utm_source=instagram</b> (or tiktok, whatsapp…) to the links you post so each one shows up here by name. Instagram and TikTok often hide where a visit came from, so those land under "direct" without it.</p>
<h2>Devices</h2><table><thead><tr><th>Device</th><th>Visits</th><th>Share</th></tr></thead><tbody>${list(devices)}</tbody></table>
<p style="margin-top:28px">Counts clicks on the buttons, not purchases. Your sales are in Payhip.</p>
</div></body></html>`;
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex" } });
};
