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
        "blurb": "Open a question the viewer has to see answered. These work best when your feed is full of ads that look the same.",
        "tip": [
            "Make frame one look unexpected: an extreme close-up, an odd angle, or the product mid-motion. Never open on a logo.",
            "Put the hook on screen in bold text in the top third, so it reads with the sound off and clears the app’s buttons.",
            "Cut or change angle every one to two seconds for the first five seconds.",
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
        "blurb": "Describe the problem better than the buyer can. When they feel understood, they keep watching.",
        "tip": [
            "Show the problem before the product: the messy before, the sigh, the wasted receipt. Film it somewhere real, not a studio.",
            "Put the pain on screen in the buyer’s own words. Lift phrases from reviews and DMs.",
            "Show the fix between seconds three and five. Dwell on the problem longer and people swipe.",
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
        "blurb": "Let other buyers do the selling. Proof lowers the risk of buying, and that lifts your conversion rate.",
        "tip": [
            "Shoot it like a customer would: phone at arm’s length, natural light. Studio polish reads as an ad.",
            "Put the proof on screen: review screenshots, star ratings, order counts, before and after side by side.",
            "Use only real numbers and real reviews. Made-up results break ad policies and cost you trust.",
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
        "blurb": "Give people who are nearly ready a reason to buy today. Best for retargeting and launch windows.",
        "tip": [
            "Show a countdown or stock counter, and say the deadline in the first two seconds and again in the last frame.",
            "Cut faster, and keep one strong colour for the deadline text only.",
            "Only run real deadlines and real stock levels. Fake scarcity breaks consumer-protection rules and loses repeat buyers.",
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
        "blurb": "People buy from people. A true story outlasts a slick ad, and it’s the cheapest creative you can make.",
        "tip": [
            "Talk straight to camera in what feels like one take. Jump cuts are fine; reading-a-script voice is not.",
            "Cut in raw footage: packing orders, the workshop, the first prototype, the messy desk.",
            "Caption every word. Most people watch with the sound off.",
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
        "Choose 10 hooks from at least 3 categories",
        "Fill every [bracket] with a real audience, result and number",
    ]),
    ("Write the offer", [
        "Pick one CTA template and one landing page for the whole test",
        "Write one body script that every hook will share",
    ]),
    ("Film the openers", [
        "Shoot 3–5 versions of your top hooks (first 3 seconds only)",
        "Add on-screen text and captions; check it works with the sound off",
    ]),
    ("Launch the test", [
        "One campaign, the same budget and audience for every hook",
        "Name each ad by hook number (e.g. H07-v2) so results are easy to read",
    ]),
    ("Leave it alone", [
        "No edits today. Log hook rate, hold rate and CTR",
        "Read the comments and saves: they show which angle lands",
    ]),
    ("Cut and shift", [
        "Pause hooks under 20% hook rate or 0.8% CTR after real spend",
        "Move budget to your top 2–3 hooks and check cost per purchase",
    ]),
    ("Scale and repeat", [
        "Raise winning budgets 20–30% and film new versions of them",
        "Save winners to your swipe file and pick the next 10 hooks",
    ]),
]

PH = re.compile(r"\[([^\]]+)\]")


def fmt(text: str) -> str:
    """Escape text and mark [placeholders] as fill-in slots."""
    return PH.sub(r'<span class="ph">[\1]</span>', html.escape(text, quote=False))


def foot(n: int) -> str:
    return f'<footer class="foot"><span>{TITLE}</span><span>{n}</span></footer>'


TICK = ('<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" '
        'stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def cover() -> str:
    return f"""
<section class="page cover">
  <div class="cv-top"><span class="mark">AdMath<b>Pro</b></span><span class="edition">2026 Edition</span></div>
  <h1>The 50 Viral Ad Hooks Playbook</h1>
  <p class="cv-sub">{SUBTITLE}</p>

  <div class="cv-sum">
    <h2>Same $640 ad spend. Different hook.</h2>
    <table>
      <thead><tr><td></td><th>Weak hook</th><th>Winning hook</th></tr></thead>
      <tbody>
        <tr><td>Ad spend</td><td>$640</td><td>$640</td></tr>
        <tr><td>Link clicks</td><td>1,000</td><td>1,000</td></tr>
        <tr class="hl"><td>Conversion rate</td><td>1.0%</td><td>2.5%</td></tr>
        <tr><td>Sales at $80</td><td>10</td><td>25</td></tr>
        <tr><td>Gross profit at $40 a sale</td><td>$400</td><td>$1,000</td></tr>
        <tr class="net"><td>Net result</td><td><span class="fig loss">−$240</span></td><td><span class="fig gain">+$360</span></td></tr>
      </tbody>
    </table>
    <p class="cv-note">ROAS goes from 1.25x to 3.13x on the same budget. An illustrative example, not a promise of results.</p>
  </div>

  <ol class="contents">
    <li><span>The 3-second hook formula and quick-start testing cheat sheet</span><i>2</i></li>
    <li><span>The hook vault: 50 copy-and-paste hooks in 5 categories</span><i>3</i></li>
    <li><span>CTA templates and the 7-day ad testing checklist</span><i>8</i></li>
  </ol>
</section>"""


def formula_page() -> str:
    steps = "".join(f"<li><p>{fmt(t)}</p></li>" for t in QUICK_START)
    return f"""
<section class="page">
  <h2 class="pt">The 3-Second Hook Formula</h2>
  <p class="lead">Most people decide in under three seconds whether to keep watching. The hook is the only part of your ad
    everyone sees, so it does most of the work. A better hook lifts your conversion rate on the same budget, and that is how
    ROAS doubles without spending more.</p>

  <div class="eq">
    <p class="eq-line">Pattern interrupt <i>+</i> who it’s for <i>+</i> specific outcome <i>=</i> a scroll-stop</p>
    <p class="eq-ex">Hook 16 in the vault does all three: “<u>Stop boosting posts</u>—here is why your
      <u>[Product]</u> ads <u>aren’t converting</u>.”</p>
  </div>

  <div class="hhc">
    <h3>The Hook → Hold → Click framework</h3>
    <div class="hhc-cols">
      <div><span class="t">0–3 s</span><b>Hook</b><p>Stop the scroll. One bold line on screen, one unexpected visual, no logo.</p>
        <p class="kpi"><em>Hook rate</em> = 3-second plays ÷ impressions. Aim for 25% or more.</p></div>
      <div><span class="t">3–15 s</span><b>Hold</b><p>Deliver on the hook fast. Show the product working, prove the claim, stick to one idea.</p>
        <p class="kpi"><em>Hold rate</em> = ThruPlays ÷ impressions. Aim for 10% or more.</p></div>
      <div><span class="t">last 3 s</span><b>Click</b><p>Say exactly what to do next and why now. Use a CTA template from page 8.</p>
        <p class="kpi"><em>Link CTR</em> = link clicks ÷ impressions. Aim for 1% or more.</p></div>
    </div>
    <p class="hhc-note">These are starting points. Your own account’s averages are the real numbers to beat.</p>
  </div>

  <div class="two">
    <div>
      <h3>Quick-start testing cheat sheet</h3>
      <ol class="qs">{steps}</ol>
    </div>
    <div>
      <h3>How to fill the brackets</h3>
      <table class="legend">
        <tr><td><span class="ph">[Target Audience]</span></td><td>first-time Shopify sellers</td></tr>
        <tr><td><span class="ph">[Product]</span></td><td>your vitamin C serum</td></tr>
        <tr><td><span class="ph">[specific result]</span></td><td>clearer skin in 14 days</td></tr>
        <tr><td><span class="ph">[specific problem]</span></td><td>dull, tired-looking skin</td></tr>
        <tr><td><span class="ph">[X]</span> and <span class="ph">[Y]</span></td><td>real numbers only</td></tr>
      </table>
      <h3 class="mt">Three rules</h3>
      <ul class="rules">
        <li><b>Change one thing.</b> Same body, same offer. Swap only the first three seconds.</li>
        <li><b>Specific beats clever.</b> “Save 6 hours a week” beats “save time”.</li>
        <li><b>Judge on data.</b> Give every hook the same budget before you pick a winner.</li>
      </ul>
    </div>
  </div>
  {foot(2)}
</section>"""


def vault_page(ci: int, cat: dict) -> str:
    start = ci * 10
    rows = "".join(
        f'<li><span class="n">{start + i}</span><p>{fmt("“" + h + "”")}</p>'
        f'<span class="tb" title="Tested"></span></li>'
        for i, h in enumerate(cat["hooks"], 1)
    )
    tips = "".join(f"<p>{html.escape(t)}</p>" for t in cat["tip"])
    return f"""
<section class="page vault">
  <header class="vh">
    <span class="range">Hooks {start + 1}–{start + 10}</span>
    <h2>{html.escape(cat["name"])}</h2>
    <p>{html.escape(cat["blurb"])}</p>
  </header>
  <aside class="tip">
    <h3>Filming &amp; visual tip</h3>
    <div class="tip-cols">{tips}</div>
  </aside>
  <div class="tested-key">Tick the box once you’ve tested a hook.</div>
  <ol class="hooks">{rows}</ol>
  {foot(3 + ci)}
</section>"""


def final_page() -> str:
    ctas = "".join(
        f'<li><b>{fmt(n)}</b><p>{fmt("“" + t + "”")}</p></li>' for n, t in CTAS
    )
    days = "".join(
        f'<li><div class="dh"><span>Day {d}</span>{html.escape(title)}</div><ul>'
        + "".join(f'<li><span class="tb"></span><span>{fmt(item)}</span></li>' for item in items)
        + "</ul></li>"
        for d, (title, items) in enumerate(CHECKLIST, 1)
    )
    return f"""
<section class="page">
  <h2 class="pt">5 High-Converting CTA Templates</h2>
  <ul class="ctas">{ctas}</ul>

  <h2 class="pt mt">7-Day Ad Testing Checklist</h2>
  <p class="lead sm">Print this page and tick each box as you go.</p>
  <ol class="days">{days}
    <li class="win"><div class="dh"><span>After</span>Your winning hooks</div>
      <div class="lines"><span>Hook no.</span><span>Hook no.</span><span>Hook no.</span></div></li>
  </ol>

  <p class="closer">Use these hooks to double your ROAS without increasing ad spend. <b>Now go make magic! 🚀</b></p>
  {foot(8)}
</section>"""


CSS = r"""
@font-face{ font-family:"Archivo AMP"; src:url("fonts/archivo.woff2") format("woff2"); font-weight:100 900; font-stretch:62% 125%; }
:root{
  --navy:#0f172a; --navy-2:#1e293b; --ink:#0f172a; --muted:#475569; --rule:#cbd5e1; --paper:#eef2f6;
  --em:#22c55e; --em-d:#15803d; --em-l:#dcfce7; --red:#f87171; --red-d:#b91c1c;
}
@page{ size:A4; margin:0; }
*{ box-sizing:border-box; margin:0; padding:0; }
html{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }
body{ font-family:"Archivo AMP","Segoe UI",Arial,sans-serif; color:var(--ink); background:#cbd5e1;
  font-size:10pt; line-height:1.45; font-variant-numeric:tabular-nums; }
.page{ width:210mm; height:297mm; margin:10mm auto; background:#fff; position:relative; overflow:hidden;
  padding:17mm 18mm 0; break-after:page; page-break-after:always; }
.page:last-child{ break-after:auto; page-break-after:auto; }
@media print{ body{ background:#fff; } .page{ margin:0; } }
li, tr, .hhc, .eq, .tip{ break-inside:avoid; }
b{ font-weight:700; }
.ph{ background:var(--em-l); color:#166534; font-weight:600; border-radius:1mm; padding:0 .5mm; white-space:nowrap; }

.foot{ position:absolute; left:18mm; right:18mm; bottom:9mm; display:flex; justify-content:space-between;
  font-size:8pt; color:#64748b; border-top:.75pt solid var(--rule); padding-top:2.5mm; }
.foot span:last-child{ font-weight:700; color:var(--ink); }

h2.pt{ font-stretch:116%; font-weight:900; font-size:24pt; line-height:1.05; letter-spacing:-.02em; margin-bottom:4mm; }
h2.pt.mt{ margin-top:8mm; }
h3{ font-stretch:108%; font-weight:800; font-size:11.5pt; margin-bottom:3mm; }
h3.mt{ margin-top:6mm; }
.lead{ font-size:10.6pt; color:#334155; max-width:160mm; }
.lead.sm{ font-size:9.6pt; margin:-2mm 0 4mm; }

/* ---------- cover ---------- */
.cover{ background:var(--navy); color:#fff; padding:16mm 18mm 0; }
.cv-top{ display:flex; justify-content:space-between; align-items:center; }
.mark{ font-stretch:118%; font-weight:800; font-size:12pt; letter-spacing:-.01em; }
.mark b{ color:#38bdf8; font-weight:800; }
.edition{ background:var(--em); color:#052e16; font-weight:800; font-size:9pt; padding:1.6mm 3mm; border-radius:1mm; }
.cover h1{ font-stretch:120%; font-weight:900; font-size:60pt; line-height:.93; letter-spacing:-.03em; margin:20mm 0 7mm; max-width:176mm; }
.cv-sub{ font-size:16pt; line-height:1.3; color:#cbd5e1; max-width:150mm; }
.cv-sum{ margin-top:18mm; border-top:1.5pt solid #fff; padding-top:4mm; }
.cv-sum h2{ font-stretch:110%; font-weight:800; font-size:13pt; margin-bottom:2mm; }
.cv-sum table{ width:100%; border-collapse:collapse; }
.cv-sum th, .cv-sum td{ padding:2mm 0; border-bottom:.75pt solid #334155; text-align:right; font-size:10.5pt; }
.cv-sum th{ color:#94a3b8; font-weight:600; font-size:9.5pt; }
.cv-sum td:first-child{ text-align:left; color:#94a3b8; }
.cv-sum td + td, .cv-sum th + th{ width:28%; padding-left:4mm; }
.cv-sum tr.hl td{ color:#fff; font-weight:700; }
.cv-sum tr.hl td:first-child{ color:#fff; font-weight:400; }
.cv-sum tr.net td{ border-bottom:0; padding-top:4mm; vertical-align:bottom; }
.cv-sum tr.net td:first-child{ color:#fff; font-weight:700; font-size:11pt; }
.fig{ display:block; font-stretch:68%; font-weight:900; font-size:50pt; line-height:.9; letter-spacing:-.01em; }
.fig.loss{ color:var(--red); } .fig.gain{ color:var(--em); }
.cv-note{ font-size:8.5pt; color:#94a3b8; margin-top:3mm; }
.contents{ position:absolute; left:18mm; right:18mm; bottom:14mm; list-style:none; border-top:.75pt solid #334155; }
.contents li{ display:flex; justify-content:space-between; gap:6mm; padding:2.6mm 0; border-bottom:.75pt solid #334155; font-size:10.5pt; color:#e2e8f0; }
.contents i{ font-style:normal; font-weight:700; color:#fff; }

/* ---------- page 2 ---------- */
.eq{ margin:7mm 0 7mm; padding:5mm 0; border-top:1.5pt solid var(--ink); border-bottom:1.5pt solid var(--ink); }
.eq-line{ font-stretch:110%; font-weight:800; font-size:17pt; line-height:1.2; letter-spacing:-.01em; }
.eq-line i{ font-style:normal; color:var(--em-d); padding:0 1.5mm; }
.eq-ex{ margin-top:2.5mm; font-size:10pt; color:var(--muted); }
.eq-ex u{ text-decoration:none; border-bottom:1.5pt solid var(--em); color:var(--ink); }
.hhc{ background:var(--navy); color:#e2e8f0; border-radius:2mm; padding:5mm 6mm 4mm; }
.hhc h3{ color:#fff; }
.hhc-cols{ display:grid; grid-template-columns:repeat(3,1fr); }
.hhc-cols > div{ padding:0 5mm; border-left:.75pt solid #334155; }
.hhc-cols > div:first-child{ padding-left:0; border-left:0; }
.hhc-cols > div:last-child{ padding-right:0; }
.hhc .t{ display:block; font-stretch:70%; font-weight:800; font-size:12pt; color:var(--em); }
.hhc b{ display:block; font-stretch:116%; font-weight:900; font-size:17pt; color:#fff; line-height:1.1; margin-bottom:1.5mm; }
.hhc p{ font-size:9pt; color:#cbd5e1; }
.hhc .kpi{ margin-top:2.5mm; font-size:8.4pt; color:#94a3b8; }
.hhc .kpi em{ font-style:normal; color:#fff; font-weight:700; }
.hhc-note{ font-size:8pt; color:#94a3b8; margin-top:3.5mm; border-top:.75pt solid #334155; padding-top:2.5mm; }
.two{ display:grid; grid-template-columns:1.1fr 1fr; gap:9mm; margin-top:8mm; }
.qs{ list-style:none; counter-reset:q; }
.qs li{ counter-increment:q; display:grid; grid-template-columns:8mm 1fr; padding:0 0 3.5mm; font-size:9.3pt; }
.qs li::before{ content:counter(q); font-stretch:70%; font-weight:900; font-size:17pt; line-height:1; color:var(--em-d); }
.legend{ width:100%; border-collapse:collapse; font-size:9pt; }
.legend td{ padding:1.6mm 0; border-bottom:.75pt solid var(--rule); }
.legend td:last-child{ text-align:right; color:var(--muted); }
.rules{ list-style:none; font-size:9pt; }
.rules li{ padding:0 0 2mm; }

/* ---------- vault ---------- */
.vh .range{ font-size:9.5pt; color:var(--muted); font-weight:600; }
.vh h2{ font-stretch:116%; font-weight:900; font-size:25pt; line-height:1.05; letter-spacing:-.02em; margin:1mm 0 2.5mm; }
.vh p{ font-size:10.4pt; color:#334155; max-width:150mm; }
.tip{ margin-top:6mm; background:var(--paper); border-radius:2mm; padding:4mm 5mm 4.5mm; }
.tip h3{ font-size:10pt; margin-bottom:2mm; }
.tip-cols{ display:grid; grid-template-columns:repeat(3,1fr); gap:5mm; }
.tip-cols p{ font-size:8.8pt; color:#1e293b; line-height:1.42; }
.tested-key{ margin:6mm 0 1mm; font-size:8.3pt; color:var(--muted); text-align:right; }
.hooks{ list-style:none; display:grid; grid-template-columns:1fr 1fr; column-gap:9mm; }
.hooks li{ display:grid; grid-template-columns:11mm 1fr 6mm; column-gap:2mm; align-items:start;
  padding:4.2mm 0 4.6mm; border-top:1.2pt solid var(--ink); min-height:31mm; }
.hooks .n{ font-stretch:66%; font-weight:900; font-size:23pt; line-height:.9; color:var(--em-d); }
.hooks p{ font-size:11pt; line-height:1.42; font-weight:500; }
.tb{ display:inline-block; width:4.4mm; height:4.4mm; border:1.2pt solid var(--ink); border-radius:.8mm; margin-top:1mm; }

/* ---------- final page ---------- */
.ctas{ list-style:none; display:grid; grid-template-columns:1fr 1fr; column-gap:9mm; }
.ctas li{ padding:2.8mm 0 3mm; border-top:.75pt solid var(--rule); }
.ctas li:first-child{ grid-column:1 / -1; }
.ctas b{ display:block; font-size:10pt; }
.ctas p{ font-size:9.4pt; color:#334155; }
.days{ list-style:none; display:grid; grid-template-columns:1fr 1fr; column-gap:9mm; }
.days > li{ padding:2.6mm 0 3mm; border-top:1.2pt solid var(--ink); }
.dh{ font-weight:800; font-size:10pt; display:flex; gap:2.5mm; align-items:baseline; margin-bottom:1.5mm; }
.dh span{ font-stretch:70%; font-weight:900; font-size:12pt; color:var(--em-d); min-width:11mm; }
.days ul{ list-style:none; }
.days ul li{ display:grid; grid-template-columns:6.5mm 1fr; font-size:8.8pt; line-height:1.35; padding:.8mm 0; }
.days ul .tb{ margin-top:.2mm; border-color:var(--em-d); }
.days .win{ background:var(--em-l); border-top-color:var(--em-d); padding:2.6mm 3mm 3mm; }
.lines{ display:grid; grid-template-columns:repeat(3,1fr); gap:4mm; margin-top:4mm; }
.lines span{ border-bottom:1pt solid var(--em-d); font-size:8pt; color:#166534; padding-bottom:5mm; }
.closer{ margin-top:6mm; background:var(--navy); color:#cbd5e1; border-radius:2mm; padding:5mm 6mm; font-size:10.5pt; }
.closer b{ color:#fff; font-stretch:110%; font-weight:800; }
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
