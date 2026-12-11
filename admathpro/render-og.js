// Renders og-calculator.png and og-service.png (1200x630) plus favicon-32.png and apple-touch-icon.png from ../playbook/logo.png.
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  for (const [v, out] of [['calc', 'og-calculator.png'], ['service', 'og-service.png']]) {
    await p.goto('file://' + path.join(__dirname, 'og.html') + '?v=' + v);
    await p.evaluate(() => document.fonts.ready);
    // check nothing spills out of its box
    const bad = await p.evaluate(() => [...document.querySelectorAll('.card:not([style*=none]) *')]
      .filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1) && getComputedStyle(e).display !== 'inline').map(e => e.className || e.tagName));
    const h1 = await p.evaluate(() => { const c = document.querySelector('body > .card:is(#calc,#service)[id="' + (document.body.className === 'calc' ? 'calc' : 'service') + '"]');
      const h = c.querySelector('h1').getBoundingClientRect(), pa = c.querySelector('.paper').getBoundingClientRect(), u = c.querySelector('.url, .sub').getBoundingClientRect();
      return { h1Right: Math.round(h.right), h1Bottom: Math.round(h.bottom), paperLeft: Math.round(pa.left), textBottom: Math.round(u.bottom) }; });
    console.log(out, JSON.stringify(h1), bad.length ? 'overflow: ' + bad.join(',') : 'no overflow');
    await p.screenshot({ path: path.join(__dirname, out) });
  }
  await b.close();
  const logo = path.join(__dirname, '..', 'playbook', 'logo.png');
  for (const [s, out] of [[32, 'favicon-32.png'], [180, 'apple-touch-icon.png']])
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', logo, '-vf', `scale=${s}:${s}:flags=lanczos`, path.join(__dirname, out)]);
  console.log('icons done');
})();
