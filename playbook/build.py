"""Builds playbook.html (single source of content + styling).

Run:  python build.py          -> writes playbook.html
Then: node render.js           -> writes 50-Viral-Ad-Hooks-Playbook.pdf
"""
import html
import re
from pathlib import Path

HERE = Path(__file__).parent

TITLE = "The 50 Viral Ad Hooks Playbook"
SUBTITLE = "How to Double Your ROAS Without Increasing Ad Spend"

QUICK_START = [
    "Test 10 hooks on TikTok/Reels first using free tools like Meta’s Ad Library or Facebook Ads Manager to avoid wasting budget.",
    "Use A/B testing for 3–5 variations of the same hook (e.g., “How to [Product] in 5 mins” vs. “Why [Target Audience] are obsessed with [Product]”).",
    "Leverage existing followers by repurposing your best-performing posts into ad copy (e.g., turn a Reels video into a carousel ad with a hook like “This [Product] trick saved me $500”).",
]

CATEGORIES = [
    {
        "name": "Curiosity & Pattern Interrupt",
        "blurb": "Open a loop the viewer has to close. These hooks win when your feed is full of look-alike ads.",
        "tip": [
            "Frame one must look <b>unexpected</b>: an extreme close-up, an odd angle, or the product mid-motion. Never open on a logo.",
            "Put the hook as <b>bold on-screen text in the top third</b> so it reads with the sound off and clears the platform UI.",
            "Hard-cut or change angle every 1–2 seconds in the first 5 seconds to keep the pattern broken.",
        ],
        "hooks": [
            "What if [Target Audience] could [specific benefit] in 1 click?",
            "Why [Target Audience] are not using [Product] (and you will be).",
            "This [Product] trick is why [celebrity/influencer] never runs out of [specific need].",
            "How [Target Audience] are making [specific result] with [Product]—here’s how.",
            "You’ll never guess what [Product] does to [specific problem].",
            "Here’s the secret [Target Audience] won’t tell you about [Product].",
            "Why [Product] is the only [specific thing] you’ll ever need (and how to get it).",
            "This [Product] hack is why [Target Audience] are always winning.",
            "What if [Product] could [specific benefit] without [specific cost]?",
            "The 1 trick [Target Audience] use to [specific result]—and it’s free.",
        ],
    },
    {
        "name": "Pain Point & Problem-Agitation",
        "blurb": "Name the problem better than the buyer can. When they feel seen, they keep watching.",
        "tip": [
            "<b>Show the problem before the product</b>: the messy “before”, the frustrated sigh, the wasted receipt. Film it in a real setting, not a studio.",
            "Overlay the pain in the buyer’s own words (pull phrases from reviews and DMs).",
            "Reveal the fix between seconds 3 and 5. Agitate too long and viewers swipe away.",
        ],
        "hooks": [
            "You’re wasting [X] hours a week on [specific problem]—here’s how to fix it.",
            "Why [Target Audience] are still struggling with [specific problem] (and how to stop).",
            "[Specific problem] is costing you [X]—until you try [Product].",
            "How [Target Audience] are avoiding [specific problem] with [Product].",
            "You’re not [specific action]—and that’s why [specific result] is happening.",
            "Stop boosting posts—here is why your [Product] ads aren’t converting.",
            "If you’re spending money on [specific problem] without seeing sales, read this.",
            "You’re wasting [X] on [specific problem]—here’s how to save [Y].",
            "Why [Target Audience] are still stuck with [specific problem] (and how to break free).",
            "[Specific problem] is ruining your [specific goal]—here’s how to fix it.",
        ],
    },
    {
        "name": "Social Proof & Results",
        "blurb": "Let other buyers do the selling. Proof lowers risk, and lower risk lifts conversion rate.",
        "tip": [
            "Shoot <b>UGC-style</b>: a real customer, phone at arm’s length, natural light. Polished studio footage reads as an ad.",
            "Flash the proof on screen: review screenshots, star ratings, order counts, before/after split-screens.",
            "Use only <b>real, verifiable numbers and testimonials</b>. Invented results break ad policies and kill trust.",
        ],
        "hooks": [
            "9 out of 10 [Target Audience] say [Product] changed their [specific outcome].",
            "How [celebrity/influencer] used [Product] to [specific result] in 30 days.",
            "This [Product] is why [Target Audience] are always winning.",
            "[X] people tried [Product]—here’s what they got: [specific result].",
            "Why [Target Audience] are raving about [Product] (and you will too).",
            "[Product] helped [specific person] make [specific result] in [X] days.",
            "This [Product] is the only reason [Target Audience] are always successful.",
            "I tested 15 different ads for [Product]—this is the only angle that made a profit.",
            "Why [Target Audience] are obsessed with [Product] (and you will be).",
            "[Product] helped [specific person] save [X]—and you can too.",
        ],
    },
    {
        "name": "Urgency & Scarcity",
        "blurb": "Give fence-sitters a reason to act today. Best for retargeting warm audiences and launch windows.",
        "tip": [
            "Add a <b>countdown timer or stock counter</b> overlay, and say the deadline in the first 2 seconds and again on the last frame.",
            "Use faster cuts and one bold accent colour (red or amber) for the deadline text only.",
            "Only run <b>real deadlines and real stock levels</b>. Fake scarcity breaches consumer-protection rules and burns repeat buyers.",
        ],
        "hooks": [
            "Only [X] spots left! [Product] is selling out fast—get yours now.",
            "This [Product] is only available for [X] days—don’t miss out.",
            "Last chance! [Product] is going for [X]—only [Y] left.",
            "🚨 [Product] is only available for [X] hours—act fast!",
            "This [Product] is only available for [X] days—don’t miss your chance.",
            "🚨 [Product] is selling out—get yours before it’s gone.",
            "Only [X] people can get this [Product]—don’t miss out.",
            "We only restock [Product] twice a year—grab yours before the timer hits zero.",
            "Last chance! [Product] is only available for [X] hours.",
            "🚨 [Product] is only available for [X] days—don’t miss your chance.",
        ],
    },
    {
        "name": "Storytime & Behind-the-Scenes",
        "blurb": "People buy from people. A real story outlasts a slick ad, and it’s the cheapest creative to make.",
        "tip": [
            "Talk <b>straight to camera</b> in one continuous-feeling take. Jump cuts are fine; teleprompter voice is not.",
            "Cut in raw B-roll: packing orders, the workshop, the first prototype, the messy desk.",
            "Burn in captions on every word. Most people watch with the sound off.",
        ],
        "hooks": [
            "Here’s how [Target Audience] used [Product] to [specific result]—no filters.",
            "This is how [Product] changed my [specific outcome]—no script.",
            "The real story behind [Product]—and why you need it.",
            "How [Target Audience] used [Product] to [specific result]—no fluff.",
            "What [Product] really does (and why you’ll love it).",
            "This is how [Product] helped me [specific result]—no filters.",
            "The truth about [Product]—and why [Target Audience] are obsessed.",
            "How [Target Audience] used [Product] to [specific result]—no script.",
            "3 mistakes I made launching [Product] so you don’t waste your ad budget.",
            "Watch me turn a [Product] idea into a profitable ad campaign in 60 seconds.",
        ],
    },
]

CTAS = [
    ("“Start Now” Hook", "Click below to get your [Product] and [specific benefit] today."),
    ("“Get Your Free Guide”", "Download the [Product] cheat sheet—no credit card required."),
    ("“Join the [Target Audience]”", "Join [X] people who’ve already [specific result] with [Product]."),
    ("“Limited Time Offer”", "This [Product] is only available for [X] days—don’t miss out!"),
    ("“Proven Results”", "Join [X] people who’ve saved [Y] using [Product]—click to start."),
]

CHECKLIST = [
    ("Pick your hooks", [
        "Choose 10 hooks from at least 3 categories in the Vault",
        "Fill every [bracket] with a specific audience, result and real number",
    ]),
    ("Write the offer", [
        "Pick one CTA template and one landing page for the whole test",
        "Write one body script that every hook will share",
    ]),
    ("Film the openers", [
        "Shoot 3–5 variations of your top hooks (first 3 seconds only)",
        "Add on-screen text and captions; check it works with sound off",
    ]),
    ("Launch the test", [
        "One campaign, equal budget per ad, same audience for every hook",
        "Name ads by hook number (e.g. H07-v2) so results are easy to read",
    ]),
    ("Hands off", [
        "Let ads spend without edits; log hook rate, hold rate and CTR",
        "Note comments and saves: they show which angle resonates",
    ]),
    ("Cut and shift", [
        "Pause hooks under 20% hook rate or 0.8% CTR after real spend",
        "Move budget to the top 2–3 hooks; check cost per purchase",
    ]),
    ("Scale and repeat", [
        "Raise winners’ budgets 20–30% and build new visuals around them",
        "Save winners to your swipe file and pick the next 10 hooks",
    ]),
]

PH = re.compile(r"\[([^\]]+)\]")


def fmt(text: str) -> str:
    """Escape text and highlight [placeholders] as fill-in chips."""
    return PH.sub(r'<span class="ph">[\1]</span>', html.escape(text, quote=False))


def footer(n: int) -> str:
    return (
        '<footer class="foot"><span>The 50 Viral Ad Hooks Playbook · 2026 Edition</span>'
        f'<span class="pno">{n:02d}</span></footer>'
    )


def cover() -> str:
    return f"""
<section class="page cover">
  <div class="cover-glow"></div>
  <div class="cover-inner">
    <div class="cover-top">
      <span class="badge">2026 Edition</span>
      <span class="cover-kicker">Copy-and-paste swipe file for paid social</span>
    </div>
    <h1>The <em>50</em> Viral<br>Ad Hooks<br>Playbook</h1>
    <p class="cover-sub">{SUBTITLE}</p>

    <div class="mock card">
      <div class="mock-head">
        <div>
          <div class="mock-eyebrow">The maths behind the promise</div>
          <div class="mock-title">Same $640 ad spend. Different hook.</div>
        </div>
        <div class="mock-roas"><span>ROAS</span><b>1.25x → 3.13x</b></div>
      </div>
      <table class="mock-table">
        <thead><tr><th></th><th>Weak hook</th><th class="win">Winning hook</th></tr></thead>
        <tbody>
          <tr><td>Ad spend</td><td>$640</td><td class="win">$640</td></tr>
          <tr><td>Link clicks</td><td>1,000</td><td class="win">1,000</td></tr>
          <tr class="hl"><td>Conversion rate</td><td>1.0%</td><td class="win">2.5%</td></tr>
          <tr><td>Sales at $80</td><td>10</td><td class="win">25</td></tr>
          <tr><td>Gross profit ($40 / sale)</td><td>$400</td><td class="win">$1,000</td></tr>
          <tr class="net"><td>Net result</td><td class="loss">−$240</td><td class="gain">+$360</td></tr>
        </tbody>
      </table>
      <div class="bars">
        <div class="bar-row"><span class="bar-lbl">1.0% CR</span>
          <div class="bar-track"><div class="axis"></div><div class="bar neg" style="width:30%"><b>−$240</b></div></div></div>
        <div class="bar-row"><span class="bar-lbl">2.5% CR</span>
          <div class="bar-track"><div class="axis"></div><div class="bar pos" style="width:45%"><b>+$360</b></div></div></div>
      </div>
      <p class="mock-note">Illustrative example. Not a guarantee of results.</p>
    </div>

    <div class="toc">
      <div><span>01</span>The 3-Second Hook Formula &amp; Quick-Start Testing Cheat Sheet</div>
      <div><span>02</span>The Hook Vault: 50 copy-and-paste hooks in 5 categories</div>
      <div><span>03</span>CTA Templates &amp; the 7-Day Ad Testing Checklist</div>
    </div>

    <div class="cover-stats">
      <div><b>50</b><span>proven hook<br>templates</span></div>
      <div><b>5</b><span>psychological<br>categories</span></div>
      <div><b>5</b><span>high-converting<br>CTA templates</span></div>
      <div><b>7</b><span>day testing<br>checklist</span></div>
    </div>
  </div>
</section>"""


def formula_page() -> str:
    steps = "".join(
        f'<li class="card"><span class="step-n">{i}</span><p>{fmt(t)}</p></li>'
        for i, t in enumerate(QUICK_START, 1)
    )
    return f"""
<section class="page">
  <div class="inner">
    <div class="eyebrow">Part 1 · Start here</div>
    <h2 class="h2">The 3-Second Hook Formula</h2>
    <p class="lead">Most viewers decide in under three seconds whether to keep watching. Your hook is the only
    part of the ad everyone sees, so it does most of the work. Better hooks lift conversion rate on the
    <b>same budget</b>: that is how ROAS doubles without spending more.</p>

    <div class="formula card">
      <div class="f-chip"><small>1</small>Pattern interrupt</div>
      <div class="f-op">+</div>
      <div class="f-chip"><small>2</small>Who it’s for</div>
      <div class="f-op">+</div>
      <div class="f-chip"><small>3</small>Specific outcome</div>
      <div class="f-op">=</div>
      <div class="f-chip f-res"><small>✓</small>Scroll-stop</div>
    </div>

    <div class="hhc card">
      <div class="hhc-title">The Hook → Hold → Click Framework</div>
      <div class="hhc-grid">
        <div class="hhc-col">
          <div class="hhc-time">0–3 sec</div>
          <div class="hhc-name">Hook</div>
          <p>Stop the scroll. One bold line on screen, one unexpected visual, no logo.</p>
          <div class="hhc-kpi"><span>Hook rate</span>3-sec plays ÷ impressions<b>Aim: 25%+</b></div>
        </div>
        <div class="hhc-arrow">→</div>
        <div class="hhc-col">
          <div class="hhc-time">3–15 sec</div>
          <div class="hhc-name">Hold</div>
          <p>Deliver on the hook fast. Show the product working, prove the claim, keep it to one idea.</p>
          <div class="hhc-kpi"><span>Hold rate</span>ThruPlays ÷ impressions<b>Aim: 10%+</b></div>
        </div>
        <div class="hhc-arrow">→</div>
        <div class="hhc-col">
          <div class="hhc-time">Last 3 sec</div>
          <div class="hhc-name">Click</div>
          <p>Tell them exactly what to do next and why now. Use a CTA template from the last page.</p>
          <div class="hhc-kpi"><span>Link CTR</span>link clicks ÷ impressions<b>Aim: 1%+</b></div>
        </div>
      </div>
      <p class="hhc-note">Benchmarks are starting points. Your own account’s averages are the real bar to beat.</p>
    </div>

    <div class="two">
      <div>
        <h3 class="h3">Quick-Start Testing Cheat Sheet</h3>
        <ol class="steps">{steps}</ol>
      </div>
      <div>
        <h3 class="h3">How to fill the brackets</h3>
        <table class="legend card">
          <tr><td><span class="ph">[Target Audience]</span></td><td>first-time Shopify sellers</td></tr>
          <tr><td><span class="ph">[Product]</span></td><td>your vitamin C serum</td></tr>
          <tr><td><span class="ph">[specific result]</span></td><td>clearer skin in 14 days</td></tr>
          <tr><td><span class="ph">[specific problem]</span></td><td>dull, tired-looking skin</td></tr>
          <tr><td><span class="ph">[X]</span> / <span class="ph">[Y]</span></td><td>real numbers only</td></tr>
        </table>
        <div class="rules card">
          <div class="rules-t">3 golden rules</div>
          <ul>
            <li><b>Change one thing.</b> Same body, same offer; swap only the first 3 seconds.</li>
            <li><b>Specific beats clever.</b> “Save 6 hours a week” beats “save time”.</li>
            <li><b>Judge on data.</b> Give every hook the same budget before you pick a winner.</li>
          </ul>
        </div>
      </div>
    </div>
  </div>
  {footer(2)}
</section>"""


def vault_page(ci: int, cat: dict) -> str:
    start = ci * 10
    cards = "".join(
        f'<div class="hook card"><span class="hn">{start + i:02d}</span>'
        f'<p>{fmt("“" + h + "”")}</p>'
        f'<span class="tested"><i></i>Tested</span></div>'
        for i, h in enumerate(cat["hooks"], 1)
    )
    tips = "".join(f"<li>{t}</li>" for t in cat["tip"])
    return f"""
<section class="page vault">
  <header class="vhead">
    <div class="eyebrow light">The Hook Vault · Category {ci + 1} of 5 · Hooks {start + 1:02d}–{start + 10:02d}</div>
    <h2>{html.escape(cat["name"])} Hooks</h2>
    <p>{html.escape(cat["blurb"])}</p>
  </header>
  <div class="vbody">
    <div class="tip card">
      <div class="tip-t"><span class="tip-ico">🎬</span>Filming &amp; Visual Tip</div>
      <ul>{tips}</ul>
    </div>
    <div class="hooks">{cards}</div>
  </div>
  {footer(3 + ci)}
</section>"""


def final_page() -> str:
    ctas = "".join(
        f'<div class="cta card"><span class="cta-n">{i}</span><div><div class="cta-name">{fmt(n)}</div>'
        f'<p>{fmt("“" + t + "”")}</p></div></div>'
        for i, (n, t) in enumerate(CTAS, 1)
    )
    days = "".join(
        f'<div class="day card"><div class="day-h"><span>Day {d}</span>{html.escape(title)}</div><ul>'
        + "".join(f"<li><i class='box'></i><span>{fmt(item)}</span></li>" for item in items)
        + "</ul></div>"
        for d, (title, items) in enumerate(CHECKLIST, 1)
    )
    return f"""
<section class="page">
  <div class="inner final">
    <div class="eyebrow">Part 3 · Close the sale</div>
    <h2 class="h2">5 High-Converting CTA Templates</h2>
    <div class="ctas">{ctas}</div>

    <h2 class="h2 mt">7-Day Ad Testing Checklist</h2>
    <p class="lead sm">Print this page and tick each box as you go.</p>
    <div class="days">{days}
      <div class="day card done">
        <div class="day-h"><span>Done</span>Your winners</div>
        <div class="lines"><div>Hook #</div><div>Hook #</div><div>Hook #</div></div>
      </div>
    </div>

    <div class="closer">
      <p>Use these hooks to double your ROAS without increasing ad spend.</p>
      <b>Now go make magic! 🚀</b>
    </div>
  </div>
  {footer(8)}
</section>"""


CSS = r"""
:root{
  --navy:#0B1B33; --navy2:#13294B; --navy3:#1E3A64;
  --em:#10B981; --em-d:#047857; --em-l:#D1FAE5; --em-xl:#ECFDF5;
  --ink:#0F172A; --slate:#475569; --line:#E2E8F0; --bg:#F5F7FA; --rose:#F43F5E;
}
@page{ size:A4; margin:0; }
*{ box-sizing:border-box; margin:0; padding:0; }
html{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }
body{ font-family:"Inter","Segoe UI",system-ui,-apple-system,Arial,sans-serif; color:var(--ink);
  background:#CBD5E1; font-size:9.6pt; line-height:1.45; -webkit-font-smoothing:antialiased; }
.page{ width:210mm; height:297mm; margin:10mm auto; background:#fff; position:relative; overflow:hidden;
  break-after:page; page-break-after:always; box-shadow:0 10px 30px rgba(15,23,42,.25); }
.page:last-child{ break-after:auto; page-break-after:auto; }
@media print{ body{ background:#fff; } .page{ margin:0; box-shadow:none; } }
.card{ break-inside:avoid; page-break-inside:avoid; }
b{ font-weight:700; }
.ph{ background:var(--em-l); color:var(--em-d); font-weight:600; border-radius:1.2mm; padding:0 .6mm;
  white-space:nowrap; }

/* ---------- shared ---------- */
.inner{ padding:15mm 16mm 0; }
.eyebrow{ font-size:7.8pt; font-weight:700; letter-spacing:.14em; text-transform:uppercase; color:var(--em-d); }
.eyebrow.light{ color:var(--em); }
.h2{ font-family:"Inter Display","Inter",sans-serif; font-size:23pt; line-height:1.1; font-weight:800;
  color:var(--navy); margin:1.5mm 0 3mm; letter-spacing:-.01em; }
.h2.mt{ margin-top:5mm; }
.h3{ font-size:11.5pt; font-weight:800; color:var(--navy); margin-bottom:3mm; }
.lead{ color:var(--slate); font-size:10pt; max-width:165mm; }
.lead.sm{ font-size:9.2pt; margin-top:-1.5mm; margin-bottom:3.5mm; }
.foot{ position:absolute; left:16mm; right:16mm; bottom:8mm; display:flex; justify-content:space-between;
  align-items:center; font-size:7.5pt; color:#94A3B8; border-top:1px solid var(--line); padding-top:2.5mm; }
.pno{ font-family:"JetBrains Mono",monospace; font-weight:700; color:var(--em-d); }

/* ---------- cover ---------- */
.cover{ background:var(--navy); color:#fff; }
.cover::before{ content:""; position:absolute; inset:0;
  background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);
  background-size:12mm 12mm; }
.cover-glow{ position:absolute; width:170mm; height:170mm; right:-60mm; top:-50mm; border-radius:50%;
  background:radial-gradient(circle,rgba(16,185,129,.38),rgba(16,185,129,0) 65%); }
.cover-inner{ position:relative; padding:17mm 18mm 0; height:100%; }
.cover-top{ display:flex; align-items:center; gap:4mm; }
.badge{ background:var(--em); color:var(--navy); font-weight:800; font-size:8.5pt; letter-spacing:.1em;
  text-transform:uppercase; padding:1.6mm 3.6mm; border-radius:10mm; }
.cover-kicker{ font-size:8.5pt; color:#A7B4C8; letter-spacing:.04em; }
.cover h1{ font-family:"Inter Display","Inter",sans-serif; font-weight:900; font-size:47pt; line-height:.98;
  letter-spacing:-.025em; margin:10mm 0 5mm; }
.cover h1 em{ font-style:normal; color:var(--em); }
.cover-sub{ font-size:15pt; line-height:1.3; color:#D5DEEA; font-weight:500; max-width:150mm;
  border-left:1.2mm solid var(--em); padding-left:4mm; }
.mock{ background:#fff; color:var(--ink); border-radius:4mm; margin-top:10mm; padding:6mm 7mm 4.5mm;
  box-shadow:0 18px 40px rgba(0,0,0,.45); }
.mock-head{ display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:3.5mm; }
.mock-eyebrow{ font-size:7.2pt; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:var(--em-d); }
.mock-title{ font-size:13pt; font-weight:800; color:var(--navy); }
.mock-roas{ text-align:right; background:var(--em-xl); border:1px solid var(--em-l); border-radius:2.5mm; padding:1.5mm 3mm; }
.mock-roas span{ display:block; font-size:6.8pt; font-weight:700; letter-spacing:.12em; color:var(--em-d); }
.mock-roas b{ font-size:11pt; color:var(--navy); }
.mock-table{ width:100%; border-collapse:collapse; font-size:9.2pt; }
.mock-table th{ font-size:7.5pt; text-transform:uppercase; letter-spacing:.08em; color:var(--slate);
  text-align:right; padding:1.5mm 3mm; border-bottom:2px solid var(--line); }
.mock-table th.win{ color:var(--em-d); }
.mock-table td{ padding:1.45mm 3mm; border-bottom:1px solid var(--line); text-align:right;
  font-family:"JetBrains Mono",monospace; font-size:8.8pt; }
.mock-table td:first-child{ text-align:left; font-family:"Inter",sans-serif; color:var(--slate); font-size:9pt; }
.mock-table td.win{ background:var(--em-xl); font-weight:700; color:var(--navy); }
.mock-table tr.hl td{ font-weight:700; color:var(--navy); }
.mock-table tr.net td{ border-bottom:none; font-weight:800; font-size:10.5pt; color:var(--navy); padding-top:2.2mm; }
.mock-table td.loss{ color:var(--rose); }
.mock-table td.gain{ color:#fff; background:var(--em); }
.bars{ margin-top:4mm; display:grid; gap:2mm; }
.bar-row{ display:flex; align-items:center; gap:3mm; }
.bar-lbl{ width:16mm; font-size:7.8pt; font-weight:700; color:var(--slate); }
.bar-track{ position:relative; flex:1; height:6.5mm; background:var(--bg); border-radius:1.5mm; }
.axis{ position:absolute; left:40%; top:-1mm; bottom:-1mm; width:.5mm; background:#94A3B8; }
.bar{ position:absolute; top:0; bottom:0; border-radius:1.5mm; display:flex; align-items:center;
  font-size:8pt; color:#fff; padding:0 2mm; }
.bar.neg{ right:60%; background:var(--rose); justify-content:flex-start; }
.bar.pos{ left:40%; background:var(--em); justify-content:flex-end; }
.mock-note{ margin-top:2.5mm; font-size:7pt; color:#94A3B8; }
.toc{ margin-top:8mm; display:grid; gap:2.2mm; }
.toc div{ display:flex; align-items:center; gap:3.5mm; font-size:10pt; color:#D5DEEA; font-weight:500; }
.toc span{ font-family:"JetBrains Mono",monospace; color:var(--em); font-weight:800; font-size:9pt;
  border:1px solid rgba(16,185,129,.5); border-radius:1.2mm; padding:.4mm 1.6mm; }
.cover-stats{ position:absolute; left:18mm; right:18mm; bottom:14mm; display:grid;
  grid-template-columns:repeat(4,1fr); border-top:1px solid rgba(255,255,255,.16); padding-top:5mm; }
.cover-stats div{ display:flex; align-items:center; gap:2.5mm; }
.cover-stats b{ font-family:"Inter Display","Inter",sans-serif; font-size:23pt; color:var(--em); font-weight:900; }
.cover-stats span{ font-size:7.8pt; line-height:1.25; color:#C4CFDD; }

/* ---------- formula page ---------- */
.formula{ display:flex; align-items:center; gap:2.5mm; margin:5mm 0 5mm; padding:4mm;
  background:var(--navy); border-radius:3.5mm; }
.f-chip{ flex:1; text-align:center; background:var(--navy2); border:1px solid var(--navy3); color:#fff;
  border-radius:2.5mm; padding:3mm 2mm; font-weight:700; font-size:9.6pt; }
.f-chip small{ display:block; font-family:"JetBrains Mono",monospace; color:var(--em); font-size:7.5pt; margin-bottom:.5mm; }
.f-op{ color:var(--em); font-weight:900; font-size:15pt; }
.f-chip.f-res{ background:var(--em); border-color:var(--em); color:var(--navy); }
.f-chip.f-res small{ color:var(--navy); }
.hhc{ border:1.5px solid var(--em); border-radius:3.5mm; padding:5mm 5mm 3.5mm; background:var(--em-xl); }
.hhc-title{ font-weight:800; color:var(--navy); font-size:12pt; margin-bottom:3.5mm; }
.hhc-grid{ display:flex; align-items:stretch; gap:2mm; }
.hhc-col{ flex:1; background:#fff; border:1px solid var(--line); border-radius:2.5mm; padding:3.5mm;
  display:flex; flex-direction:column; }
.hhc-time{ font-family:"JetBrains Mono",monospace; font-size:7.5pt; color:var(--em-d); font-weight:700; }
.hhc-name{ font-family:"Inter Display","Inter",sans-serif; font-weight:900; font-size:17pt; color:var(--navy);
  line-height:1.1; margin-bottom:1.5mm; }
.hhc-col p{ font-size:8.8pt; color:var(--slate); flex:1; }
.hhc-kpi{ margin-top:2.5mm; background:var(--navy); color:#C4CFDD; border-radius:2mm; padding:2mm 2.5mm;
  font-size:7.6pt; line-height:1.35; }
.hhc-kpi span{ display:block; color:#fff; font-weight:700; font-size:8.4pt; }
.hhc-kpi b{ display:block; color:var(--em); }
.hhc-arrow{ align-self:center; color:var(--em-d); font-weight:900; font-size:16pt; }
.hhc-note{ font-size:7.5pt; color:var(--slate); margin-top:2.5mm; }
.two{ display:grid; grid-template-columns:1.12fr 1fr; gap:7mm; margin-top:6mm; }
.steps{ list-style:none; display:grid; gap:2.5mm; }
.steps li{ display:flex; gap:3mm; background:var(--bg); border-radius:2.5mm; padding:3mm 3.5mm; font-size:9pt; }
.step-n{ flex:none; width:6.5mm; height:6.5mm; border-radius:50%; background:var(--em); color:#fff;
  font-weight:800; display:flex; align-items:center; justify-content:center; font-size:8.5pt; }
.legend{ width:100%; border-collapse:collapse; font-size:8.6pt; margin-bottom:3mm; }
.legend td{ padding:1.6mm 0; border-bottom:1px solid var(--line); }
.legend td:last-child{ color:var(--slate); text-align:right; }
.rules{ background:var(--navy); color:#D5DEEA; border-radius:2.5mm; padding:3.5mm 4mm; }
.rules-t{ color:var(--em); font-weight:800; font-size:8pt; letter-spacing:.12em; text-transform:uppercase; margin-bottom:1.5mm; }
.rules ul{ list-style:none; display:grid; gap:1.4mm; font-size:8.6pt; }
.rules b{ color:#fff; }

/* ---------- vault ---------- */
.vhead{ background:var(--navy); color:#fff; padding:12mm 16mm 7mm; position:relative; overflow:hidden; }
.vhead::after{ content:""; position:absolute; right:-25mm; top:-35mm; width:90mm; height:90mm; border-radius:50%;
  background:radial-gradient(circle,rgba(16,185,129,.35),rgba(16,185,129,0) 65%); }
.vhead h2{ font-family:"Inter Display","Inter",sans-serif; font-size:24pt; font-weight:900; line-height:1.1;
  margin:1.5mm 0 1.5mm; letter-spacing:-.01em; }
.vhead p{ color:#C4CFDD; font-size:9.6pt; max-width:160mm; }
.page.vault{ display:flex; flex-direction:column; }
.vbody{ flex:1; display:flex; flex-direction:column; padding:6mm 16mm 19mm; }
.tip{ background:var(--em-xl); border:1px solid var(--em-l); border-left:1.4mm solid var(--em);
  border-radius:2.5mm; padding:3.2mm 4.5mm; margin-bottom:5mm; }
.tip-t{ font-weight:800; color:var(--em-d); font-size:8pt; letter-spacing:.12em; text-transform:uppercase;
  display:flex; align-items:center; gap:2mm; margin-bottom:1.2mm; }
.tip-ico{ font-size:10.5pt; letter-spacing:0; }
.tip ul{ padding-left:4.5mm; display:grid; gap:.6mm; font-size:8.7pt; color:#1E293B; }
.tip li::marker{ color:var(--em); }
.hooks{ flex:1; display:grid; grid-template-columns:1fr 1fr; grid-template-rows:repeat(5,1fr); gap:3.6mm; }
.hook{ position:relative; border:1px solid var(--line); border-radius:3mm; padding:4mm 4mm 7mm 4mm;
  display:flex; gap:3.2mm; background:#fff; box-shadow:0 1px 0 rgba(15,23,42,.04); }
.hook::before{ content:""; position:absolute; left:0; top:4mm; bottom:4mm; width:.8mm; background:var(--em);
  border-radius:0 1mm 1mm 0; }
.hn{ flex:none; width:10.5mm; height:10.5mm; border-radius:2mm; background:var(--navy); color:var(--em);
  font-family:"JetBrains Mono",monospace; font-weight:800; font-size:9.5pt; display:flex;
  align-items:center; justify-content:center; }
.hook p{ font-size:11pt; font-weight:500; line-height:1.42; color:var(--ink); }
.tested{ position:absolute; right:3.5mm; bottom:2.4mm; font-size:6.8pt; color:#94A3B8; font-weight:600;
  letter-spacing:.06em; text-transform:uppercase; display:flex; align-items:center; gap:1.2mm; }
.tested i, .box{ display:inline-block; width:3mm; height:3mm; border:1.2px solid #94A3B8; border-radius:.6mm; flex:none; }

/* ---------- final ---------- */
.final{ padding-top:12mm; }
.ctas{ display:grid; gap:2mm; }
.cta{ display:flex; gap:3.5mm; align-items:center; border:1px solid var(--line); border-radius:2.5mm;
  padding:2mm 4mm; }
.cta-n{ flex:none; width:7mm; height:7mm; border-radius:50%; background:var(--em); color:#fff; font-weight:800;
  display:flex; align-items:center; justify-content:center; font-size:8.5pt; }
.cta-name{ font-weight:800; color:var(--navy); font-size:9.4pt; }
.cta p{ font-size:9pt; color:var(--slate); }
.days{ display:grid; grid-template-columns:1fr 1fr; gap:2.6mm; }
.day{ border:1px solid var(--line); border-radius:2.5mm; padding:2.3mm 3.5mm; background:#fff; }
.day-h{ font-weight:800; color:var(--navy); font-size:9.2pt; display:flex; align-items:center; gap:2mm; margin-bottom:1.3mm; }
.day-h span{ background:var(--navy); color:var(--em); font-family:"JetBrains Mono",monospace; font-size:7pt;
  padding:.6mm 1.8mm; border-radius:1mm; }
.day ul{ list-style:none; display:grid; gap:1mm; }
.day li{ display:flex; gap:2mm; font-size:8.3pt; color:#1E293B; line-height:1.35; }
.day li .box{ margin-top:.5mm; border-color:var(--em-d); }
.day.done{ background:var(--em-xl); border-color:var(--em-l); }
.day.done .day-h span{ background:var(--em); color:var(--navy); }
.lines{ display:grid; grid-template-columns:repeat(3,1fr); gap:3mm; margin-top:2.5mm; }
.lines div{ border-bottom:1.2px solid var(--em-d); font-size:7.5pt; color:var(--em-d); font-weight:700; padding-bottom:3mm; }
.closer{ margin-top:4mm; background:var(--navy); color:#D5DEEA; border-radius:3.5mm; padding:4.5mm 6mm;
  display:flex; justify-content:space-between; align-items:center; gap:5mm; font-size:10pt; }
.closer b{ color:var(--em); font-size:13pt; white-space:nowrap; }
"""


def build() -> str:
    pages = [cover(), formula_page()]
    pages += [vault_page(i, c) for i, c in enumerate(CATEGORIES)]
    pages.append(final_page())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{TITLE}: {SUBTITLE}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{CSS}</style>
</head>
<body>
{''.join(pages)}
</body>
</html>
"""


if __name__ == "__main__":
    assert sum(len(c["hooks"]) for c in CATEGORIES) == 50
    (HERE / "playbook.html").write_text(build(), encoding="utf-8")
    print("wrote playbook.html")
