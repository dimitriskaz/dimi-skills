#!/usr/bin/env node
// wrapped.html -> wrapped.mp4 (1080x1920, H.264), rendered frame by frame so every transition, count-up and
// bar lands exactly where the page puts it: no screen recording, no dropped frames.
//   node wrapped-video.js <wrapped.html> [--out file.mp4] [--seconds 4.5] [--fps 30] [--width 1080] [--workers 4]
// --width 720 (or 540) renders a faster draft; 1080 is the one to share.
// A page built with --backgrounds plays its clips here too: each clip is cut into stills with ffmpeg and shown
// frame by frame under the slide, forward then backward, so a short clip never jumps at its loop point.
// Needs node with playwright (and its Chromium) and ffmpeg on PATH; CHROME_PATH points it at another Chrome or
// Chromium binary. When a dependency is missing it says which and exits 0 with nothing written; a wrong page
// path exits 2. Frames go to a temporary folder that is removed at the end.
const fs = require("fs"), os = require("os"), path = require("path"), { spawnSync } = require("child_process");
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf("--" + k); return i < 0 ? d : args[i + 1]; };
const src = args.find((a, i) => !a.startsWith("--") && !(args[i - 1] || "").startsWith("--"));
if (!src || !fs.existsSync(src)) { console.log("wrapped-video: give the path of a wrapped.html built by wrapped.py"); process.exit(2); }
let chromium;
for (const from of [__filename, path.join(process.cwd(), "x.js")]) {
  try { chromium = require("module").createRequire(from)("playwright").chromium; break; } catch (e) { /* try the next place */ }
}
if (!chromium) { console.log("wrapped-video: node cannot find playwright, so no video was made. Install it (npm i -D playwright, then npx playwright install chromium) or record the page with a screen recorder."); process.exit(0); }
if (spawnSync("ffmpeg", ["-version"]).status !== 0) { console.log("wrapped-video: ffmpeg is not on PATH, so no video was made. Install ffmpeg and rerun."); process.exit(0); }

const fps = Math.max(10, Math.min(60, +opt("fps", 30) || 30)), secs = Math.max(2.5, Math.min(12, +opt("seconds", 4.5) || 4.5));
const width = [540, 720, 1080].includes(+opt("width", 1080)) ? +opt("width", 1080) : 1080;
const workers = Math.max(1, Math.min(8, +opt("workers", 4) || 4));
const out = path.resolve(opt("out", path.join(path.dirname(src), "wrapped.mp4")));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "wrapped-video-"));

(async () => {
  const launch = { args: ["--no-sandbox"] };
  if (process.env.CHROME_PATH) launch.executablePath = process.env.CHROME_PATH;
  const browser = await chromium.launch(launch);
  const open = async () => {
    const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: width / 540 });
    await page.goto("file://" + path.resolve(src));
    return page;
  };
  const first = await open();
  const n = await first.evaluate(() => window.wrappedSlides);
  if (!n || !(await first.evaluate(() => typeof window.wrappedSeek === "function"))) {
    console.log("wrapped-video: this page has no frame-exact mode. Rebuild it with the current wrapped.py and rerun.");
    await browser.close(); fs.rmSync(tmp, { recursive: true, force: true }); process.exit(0);
  }
  // The cover is short, the card stays long enough to read; every other slide gets --seconds.
  const dur = Array.from({ length: n }, (_, k) => (k === 0 ? 3000 : k === n - 1 ? 5000 : secs * 1000));
  const frames = [];
  dur.forEach((D, k) => { for (let f = 0; f < Math.round((D / 1000) * fps); f++) frames.push([k, (f * 1000) / fps, D, k ? dur[k - 1] : 0]); });
  // Background clips: one folder of stills per distinct clip, at the output frame rate.
  const bgs = (await first.evaluate(() => window.wrappedBackgrounds || [])) || [], stills = {};
  for (const rel of new Set(bgs.filter(Boolean))) {
    const clip = path.resolve(path.dirname(src), rel), dir = path.join(tmp, "bg" + Object.keys(stills).length);
    fs.mkdirSync(dir);
    const r = fs.existsSync(clip) ? spawnSync("ffmpeg", ["-y", "-loglevel", "error", "-i", clip, "-vf", `fps=${fps},scale=${width}:-2`, "-q:v", "3", path.join(dir, "%05d.jpg")]) : { status: 1 };
    const got = r.status === 0 ? fs.readdirSync(dir).sort().map((f) => "file://" + path.join(dir, f)) : [];
    if (!got.length) console.log(`wrapped-video: could not read the background clip ${rel}; that slide is rendered without it.`);
    stills[rel] = got.concat(got.slice(1, -1).reverse());
  }
  const still = (k, ms) => { const a = stills[bgs[k]] || []; return a.length ? a[Math.floor((ms / 1000) * fps) % a.length] : null; };
  const pages = [first];
  while (pages.length < workers) pages.push(await open());
  let done = 0;
  await Promise.all(pages.map(async (page, w) => {
    for (let i = w; i < frames.length; i += pages.length) {
      const [k, t, D, P] = frames[i];
      const u = still(k, t), pu = k > 0 && t < 750 ? still(k - 1, P + t) : null;
      if (u || pu) await page.evaluate(([k, u, pu]) => Promise.all([window.wrappedBackground(k, u), window.wrappedBackground(k - 1, pu)]), [k, u, pu]);
      await page.evaluate(([k, t, D, P]) => window.wrappedSeek(k, t, D, P), [k, t, D, P]);
      await page.screenshot({ path: path.join(tmp, String(i).padStart(6, "0") + ".jpg"), type: "jpeg", quality: 92 });
      if (++done % 150 === 0) console.log(`wrapped-video: ${done} of ${frames.length} frames`);
    }
  }));
  await browser.close();
  const r = spawnSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(fps), "-i", path.join(tmp, "%06d.jpg"),
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { encoding: "utf8" });
  fs.rmSync(tmp, { recursive: true, force: true });
  if (r.status !== 0) { console.log("wrapped-video: ffmpeg failed, no video was written.\n" + (r.stderr || "")); process.exit(0); }
  const total = dur.reduce((a, b) => a + b, 0) / 1000;
  console.log(`Wrote ${out}: ${n} slides, ${total.toFixed(1)} s, ${width}x${(width * 16) / 9} at ${fps} fps, no sound. Watch it once before sharing.`);
})().catch((e) => { fs.rmSync(tmp, { recursive: true, force: true }); console.log("wrapped-video: failed, no video was written. " + e.message); process.exit(0); });
