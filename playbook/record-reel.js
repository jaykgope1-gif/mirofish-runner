// Records day1-reel.mp4: 1080x1920, 30fps, 15s, H.264 + silent AAC track.
// Drives the live calculator frame by frame (real clicks and keystrokes), captures each frame,
// then encodes with ffmpeg.  Usage: node record-reel.js [url]
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const URL = process.argv[2] || 'https://admathpro.netlify.app';
const FPS = 30, SECONDS = 15, FRAMES = FPS * SECONDS;
const OUT = path.join(__dirname, 'day1-reel.mp4');
const FRAMES_DIR = process.env.FRAMES_DIR || fs.mkdtempSync(path.join(os.tmpdir(), 'reel-'));

// ---- action schedule (seconds) ----
const actions = [];
const at = (t, a) => actions.push({ f: Math.round(t * FPS), ...a });
function fill(sel, t, text, clear) {
  at(t, { click: sel });
  let f = t + 1 / FPS;
  if (clear) { at(f, { press: 'Control+A' }); f += 1 / FPS; at(f, { press: 'Backspace' }); f += 1 / FPS; }
  for (const ch of text) { at(f, { type: ch }); f += 2 / FPS; }
}
// 1) hook: rapid typing
fill('#price', 0.30, '50');
fill('#cost', 0.75, '20');
fill('#budget', 1.15, '1000');
fill('#rate', 1.75, '1.5', true);
fill('#cpc', 2.25, '1.00', true);
// 2) the loss
at(3.0, { click: '.calc-btn', submit: true, check: 'loss' });
// 3) the 1-tweak flip
at(8.0, { click: '#rate' });
at(8.15, { press: 'Control+A' });
at(8.5, { press: 'Backspace' });
at(8.65, { type: '4' }); at(8.8, { type: '.' }); at(8.95, { type: '0' });
at(9.8, { click: '.calc-btn', submit: true, check: 'gain' });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto(URL, { waitUntil: 'networkidle' });
  const font = fs.readFileSync(path.join(__dirname, 'fonts', 'archivo.woff2')).toString('base64');
  await page.addStyleTag({ content: `@font-face{font-family:"Archivo AMP";src:url(data:font/woff2;base64,${font}) format("woff2");font-weight:100 900;font-stretch:62% 125%;}` });
  // load the caption font before the overlay measures caption widths
  await page.evaluate(() => document.fonts.load('900 84px "Archivo AMP"'));
  await page.addScriptTag({ path: path.join(__dirname, 'reel-overlay.js') });
  await page.evaluate(() => document.fonts.ready);

  const checks = {};
  for (let f = 0; f < FRAMES; f++) {
    const t = f / FPS;
    const c = await page.evaluate((t) => window.__render(t), t);
    await page.mouse.move(c.x, c.y);
    for (const a of actions.filter((a) => a.f === f)) {
      if (a.click) {
        const p = await page.evaluate((s) => window.__point(s), a.click);
        await page.mouse.click(p.x, p.y);
        await page.evaluate((t) => window.__mark('clicks', t), t);
        if (a.submit) await page.evaluate((t) => window.__mark('submits', t), t);
      }
      if (a.press) await page.keyboard.press(a.press);
      if (a.type) await page.keyboard.type(a.type);
      if (a.check) {
        checks[a.check] = await page.evaluate(() => ({
          rate: document.getElementById('rate').value,
          roas: document.getElementById('roas').textContent,
          profit: document.getElementById('profit').textContent,
          loss: document.getElementById('profit').classList.contains('loss'),
        }));
      }
    }
    await page.evaluate((t) => window.__render(t), t);
    await page.screenshot({ path: path.join(FRAMES_DIR, `f${String(f).padStart(4, '0')}.png`) });
    if (f % 90 === 0) console.log(`frame ${f}/${FRAMES}`);
  }
  await browser.close();
  console.log('calculator state at each click:', JSON.stringify(checks));

  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error',
    '-framerate', String(FPS), '-i', path.join(FRAMES_DIR, 'f%04d.png'),
    '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=48000',
    '-map', '0:v', '-map', '1:a', '-shortest',
    '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.1', '-preset', 'slow', '-crf', '17',
    '-pix_fmt', 'yuv420p', '-r', String(FPS), '-g', String(FPS * 2),
    '-c:a', 'aac', '-b:a', '128k',
    '-movflags', '+faststart', OUT,
  ], { stdio: 'inherit' });
  console.log('wrote', OUT);
})();
