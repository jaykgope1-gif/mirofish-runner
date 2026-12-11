// Captures cover.html as a borderless 1200x800 PNG: payhip-cover.png
// Usage: node render-cover.js
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, 'cover.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: path.join(__dirname, 'payhip-cover.png'),
    clip: { x: 0, y: 0, width: 1200, height: 800 },
  });
  console.log('wrote payhip-cover.png');
  await browser.close();
})();
