// Captures cover.html as a borderless 1200x800 PNG: payhip-cover.png
// First snapshots page 1 of playbook.html as cover-face.png, the front of the 3D book.
// Usage: node render-cover.js   (run `python build.py` first if you changed the playbook)
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch();

  // 1) the real playbook cover, for the book face
  const pb = await browser.newPage({ viewport: { width: 900, height: 1200 }, deviceScaleFactor: 2 });
  await pb.goto('file://' + path.join(__dirname, 'playbook.html'), { waitUntil: 'networkidle' });
  await pb.evaluate(() => document.fonts.ready);
  await (await pb.$('.page')).screenshot({ path: path.join(__dirname, 'cover-face.png') });

  // 2) the Payhip cover itself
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
