// Captures logo.html as a borderless 500x500 PNG: logo.png
// Usage: node render-logo.js
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 500, height: 500 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, 'logo.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);

  // Report how far the artwork reaches from the centre (circle crop radius is 250px).
  const reach = await page.$eval('.mark', (m) => {
    let max = 0;
    m.querySelectorAll('.amp span, .trend, .label').forEach((el) => {
      const r = el.getBoundingClientRect();
      for (const [x, y] of [[r.left, r.top], [r.right, r.top], [r.left, r.bottom], [r.right, r.bottom]]) {
        max = Math.max(max, Math.hypot(x - 250, y - 250));
      }
    });
    return Math.round(max);
  });
  console.log(`artwork reaches ${reach}px from centre (crop radius 250px, ring 223px)`);

  await page.screenshot({ path: path.join(__dirname, 'logo.png'), clip: { x: 0, y: 0, width: 500, height: 500 } });
  console.log('wrote logo.png');
  await browser.close();
})();
