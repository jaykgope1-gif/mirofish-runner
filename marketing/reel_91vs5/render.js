// Render reel.html to PNG frames: node render.js <html> <outdir> [fps] [seconds]
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [html, out, fpsArg, secArg] = process.argv.slice(2);
  const fps = +(fpsArg || 30), secs = +(secArg || 18.5);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await p.goto("file://" + path.resolve(html));
  await p.evaluate(() => document.fonts.ready);
  const n = Math.round(fps * secs);
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => window.render(t), i / fps);
    await p.screenshot({ path: path.join(out, String(i).padStart(4, "0") + ".png") });
  }
  await b.close();
  console.log("frames:", n);
})();
