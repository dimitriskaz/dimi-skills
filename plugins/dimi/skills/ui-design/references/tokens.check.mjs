// Contrast check for a token sheet: renders it in Chromium in light and dark, reads the computed role colours and
// fails when a pair is under its floor. Run it from the repository that has Playwright installed (the package is
// resolved from the working directory, not from this file):
//   node <path to>/tokens.check.mjs <path to tokens.css>
// Edit PAIRS when the sheet's role names change. Floors: 4.5 for text, 3 for control edges, focus rings and
// status colours used on icons (WCAG 2.2 SC 1.4.3 and 1.4.11).
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const require = createRequire(join(process.cwd(), 'noop.js'));
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require('@playwright/test')); }

const PAIRS = [
  ['--color-text', '--color-bg', 4.5],
  ['--color-text', '--color-bg-subtle', 4.5],
  ['--color-text', '--color-surface-raised', 4.5],
  ['--color-text-muted', '--color-bg', 4.5],
  ['--color-text-muted', '--color-bg-subtle', 4.5],
  ['--color-text-muted', '--color-surface-raised', 4.5],
  ['--color-text-on-accent', '--color-accent', 4.5],
  ['--color-text-on-accent', '--color-accent-hover', 4.5],
  ['--color-accent', '--color-bg', 4.5],
  ['--color-danger', '--color-bg', 4.5],
  ['--color-success', '--color-bg', 4.5],
  ['--color-warning', '--color-bg', 4.5],
  ['--color-border-control', '--color-bg', 3],
  ['--color-border-control', '--color-surface-raised', 3],
  ['--color-focus-ring', '--color-bg', 3],
  ['--color-focus-ring', '--color-surface-raised', 3],
];

const css = readFileSync(process.argv[2] ?? new URL('./tokens.css', import.meta.url), 'utf8');
const browser = await chromium.launch();
let failed = 0;
for (const scheme of ['light', 'dark']) {
  const page = await browser.newPage({ colorScheme: scheme });
  await page.setContent(`<style>${css}</style><p>x</p>`);
  const rows = await page.evaluate((pairs) => {
    const ctx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    // Resolve any CSS colour (oklch, light-dark, var) to sRGB bytes by painting one pixel.
    const rgb = (name) => {
      const probe = document.createElement('i');
      probe.style.color = `var(${name})`;
      document.body.append(probe);
      const value = getComputedStyle(probe).color;
      probe.remove();
      ctx.clearRect(0, 0, 1, 1);
      ctx.fillStyle = '#000';
      ctx.fillStyle = value;
      ctx.fillRect(0, 0, 1, 1);
      return [...ctx.getImageData(0, 0, 1, 1).data].slice(0, 3);
    };
    const lum = (c) => {
      const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    return pairs.map(([fg, bg, floor]) => {
      const [a, b] = [lum(rgb(fg)), lum(rgb(bg))].sort((x, y) => y - x);
      return { fg, bg, floor, ratio: (a + 0.05) / (b + 0.05) };
    });
  }, PAIRS);
  for (const r of rows) {
    const ok = r.ratio >= r.floor;
    if (!ok) failed++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${scheme.padEnd(5)} ${r.ratio.toFixed(2).padStart(5)} (min ${r.floor})  ${r.fg} on ${r.bg}`);
  }
  await page.close();
}
await browser.close();
if (failed) { console.error(`${failed} pair(s) under the floor`); process.exit(1); }
