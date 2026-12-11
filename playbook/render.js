// Renders playbook.html to 50-Viral-Ad-Hooks-Playbook.pdf with headless Chromium.
// Usage: node render.js [--png]   (--png also writes page previews to ./preview)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 1200 } });
  await page.goto('file://' + path.join(__dirname, 'playbook.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);

  // Fail loudly if any page's content overflows its A4 box.
  const overflow = await page.$$eval('.page', (pages) =>
    pages.map((p, i) => {
      const box = p.getBoundingClientRect();
      const stop = p.querySelector('.foot, .contents');
      const limit = stop ? stop.getBoundingClientRect().top - box.top : box.height;
      let maxBottom = 0;
      p.querySelectorAll('*').forEach((el) => {
        if (stop && (el === stop || stop.contains(el))) return;
        maxBottom = Math.max(maxBottom, el.getBoundingClientRect().bottom - box.top);
      });
      return { page: i + 1, maxBottom: Math.round(maxBottom), limit: Math.round(limit) };
    }).filter((r) => r.maxBottom > r.limit - 4)
  );
  if (overflow.length) console.warn('OVERFLOW:', JSON.stringify(overflow));
  else console.log('layout ok: no page overflows');

  if (process.argv.includes('--png')) {
    const dir = process.env.PREVIEW_DIR || path.join(__dirname, 'preview');
    fs.mkdirSync(dir, { recursive: true });
    const els = await page.$$('.page');
    for (let i = 0; i < els.length; i++) {
      await els[i].screenshot({ path: path.join(dir, `page-${i + 1}.png`) });
    }
  }

  await page.pdf({
    path: path.join(__dirname, '50-Viral-Ad-Hooks-Playbook.pdf'),
    format: 'A4',
    printBackground: true,
    preferCSSPageSize: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  console.log('wrote 50-Viral-Ad-Hooks-Playbook.pdf');
  await browser.close();
})();
