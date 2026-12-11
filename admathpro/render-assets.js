// Renders the service deliverables with headless Chromium (Playwright):
//   onboarding.html     -> Client-Onboarding-Guide.pdf (1 page, A4)
//   service-cover.html  -> service-cover.png (exactly 1200x800)
// Usage: node render-assets.js
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch();
  const url = (f) => 'file://' + path.join(__dirname, f);

  // 1) Onboarding PDF
  const pdfPage = await browser.newPage({ viewport: { width: 794, height: 1123 } });
  await pdfPage.goto(url('onboarding.html'), { waitUntil: 'networkidle' });
  await pdfPage.evaluate(() => document.fonts.ready);
  const clash = await pdfPage.evaluate(() => {
    const extras = document.querySelector('.extras').getBoundingClientRect();
    const contact = document.querySelector('.contact').getBoundingClientRect();
    return Math.round(contact.top - extras.bottom);
  });
  console.log(clash > 0 ? `onboarding layout ok (${clash}px gap above contact box)` : `WARNING: content overlaps contact box by ${-clash}px`);
  await pdfPage.pdf({
    path: path.join(__dirname, 'Client-Onboarding-Guide.pdf'),
    format: 'A4', printBackground: true, preferCSSPageSize: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  console.log('wrote Client-Onboarding-Guide.pdf');

  // 2) Payhip cover PNG
  const cover = await browser.newPage({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
  await cover.goto(url('service-cover.html'), { waitUntil: 'networkidle' });
  await cover.evaluate(() => document.fonts.ready);
  await cover.screenshot({ path: path.join(__dirname, 'service-cover.png'), clip: { x: 0, y: 0, width: 1200, height: 800 } });
  console.log('wrote service-cover.png');

  await browser.close();
})();
