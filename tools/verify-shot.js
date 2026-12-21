// A screenshot of a page without a screen, for the verify skill:
//   node tools/verify-shot.js <file path or URL> <out.png> [width] [height]
// Prints where the PNG is and how many page errors the page raised; exits 1 when it raised any.
// Repository tooling, not shipped with the plugin. Needs Playwright with Chromium (present in cloud sessions).
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('verify-shot: Playwright is missing. Install it: npm install --global playwright && npx playwright install chromium'); process.exit(1); }
(async () => {
  const [target, out, w = '1280', h = '800'] = process.argv.slice(2);
  if (!target || !out) { console.error('usage: node tools/verify-shot.js <file path or URL> <out.png> [width] [height]'); process.exit(1); }
  const url = /^[a-z]+:\/\//.test(target) ? target : 'file://' + path.resolve(target);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: Number(w), height: Number(h) } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(url);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: out });
  await browser.close();
  console.log(`verify-shot: saved ${out}; page errors: ${errors.length}`);
  errors.forEach((e) => console.log('  ' + e));
  process.exit(errors.length ? 1 : 0);
})();
