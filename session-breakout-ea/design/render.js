// node render.js  -> listing/logo_200.png, listing/payhip_cover_1280x720.png
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const out = path.resolve(__dirname, '../listing');
  for (const [file, w, h, png, scale] of [
    ['logo.html', 200, 200, 'logo_200.png', 1],
    ['cover.html', 1280, 720, 'payhip_cover_1280x720.png', 1],
  ]) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale });
    await p.goto('file://' + path.resolve(__dirname, file));
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(out, png), clip: { x: 0, y: 0, width: w, height: h } });
  }
  await b.close();
})();

// guide PDF
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.resolve(__dirname, 'guide.html'));
  await p.waitForTimeout(400);
  await p.pdf({ path: path.resolve(__dirname, '../listing/SessionBreakoutEA_User_Guide.pdf'), format: 'A4',
                printBackground: true, displayHeaderFooter: true,
                headerTemplate: '<div></div>',
                footerTemplate: '<div style="font:8px JetBrains Mono,monospace;color:#64748b;width:100%;padding:0 18mm;display:flex;justify-content:space-between"><span>Session Breakout EA 1.00 · User guide</span><span class="pageNumber"></span></div>',
                margin: { top: '18mm', bottom: '20mm', left: '18mm', right: '18mm' } });
  await b.close();
})();
