#!/usr/bin/env bash
# Screenshots of a running screen as evidence for a design pass, and a pixel comparison of two sets of them.
# One plain command each, so the skill can pre-approve them (`Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*)`).
#   ui-capture.sh shot    <url> <out dir> <label> [storage state file] [allowed host]
#       full-page PNGs at 375, 768 and 1280 px wide, light and dark, named <label>-<width>-<scheme>.png, plus one
#       line of facts per capture: page height, horizontal overflow, console errors, failed requests.
#   ui-capture.sh compare <out dir> <label a> <label b>
#       for each width and scheme captured under both labels: the share of pixels that differ, and a diff image
#       (<label a>-vs-<label b>-<width>-<scheme>.png) when they do.
# The url must be a local address unless its host is passed as the allowed host: a design pass captures the
# developer's own running app, never a deployed one by accident. The out dir must be outside the repository,
# because a screenshot can show data that must not be committed. Needs node with playwright; says so and exits 0
# when they are missing, so a skill that calls it is never aborted.
. "$(dirname "$0")/lib.sh"
CMD="${1-}"; [ $# -gt 0 ] && shift

need_node() {
  command -v node >/dev/null 2>&1 && node -e "require('playwright')" >/dev/null 2>&1 && return 0
  echo "node with playwright is not available: open the screen in a browser at 375, 768 and 1280 px, in light and dark, and look at it"
  return 1
}

outside_repo() {   # outside_repo <dir>: fails when the directory is inside the repository the command runs in
  local t d="$1"
  t=$(top); [ -n "$t" ] || { mkdir -p -- "$1" 2>/dev/null; return 0; }
  t=$(cd -- "$t" && pwd -P)
  case "$d" in /*) ;; *) d="$PWD/$d" ;; esac
  # Checked on the path as written before anything is created, then again on the real path once it exists (a symlink).
  case "$d/" in "$t"/*) echo "refusing to write captures inside the repository ($d): pass a directory outside it" >&2; return 1 ;; esac
  mkdir -p -- "$d" 2>/dev/null || { echo "cannot create $d" >&2; return 1; }
  d=$(cd -- "$d" && pwd -P)
  case "$d/" in "$t"/*) echo "refusing to write captures inside the repository ($d): pass a directory outside it" >&2; return 1 ;; esac
  return 0
}

case "$CMD" in
  shot)
    URL="${1-}"; OUT="${2-}"; LABEL="${3-}"; STATE="${4-}"; ALLOW="${5-}"
    [ -n "$URL" ] && [ -n "$OUT" ] && [ -n "$LABEL" ] || { echo "usage: ui-capture.sh shot <url> <out dir> <label> [storage state file] [allowed host]" >&2; exit 2; }
    printf '%s' "$LABEL" | grep -qE '^[A-Za-z0-9][A-Za-z0-9._-]*$' || { echo "label must be letters, digits, dot, dash or underscore: $LABEL" >&2; exit 2; }
    HOST=$(printf '%s' "$URL" | sed -nE 's#^https?://(\[[^]]+\]|[^/:?\#]+).*#\1#p')
    [ -n "$HOST" ] || { echo "not an http(s) url: $URL" >&2; exit 2; }
    case "$HOST" in
      localhost|127.0.0.1|'[::1]'|*.localhost) ;;
      *) [ -n "$ALLOW" ] && [ "$HOST" = "$ALLOW" ] || { echo "refusing to capture $HOST: not a local address. Pass the host as the fifth argument only if the author named it." >&2; exit 2; } ;;
    esac
    outside_repo "$OUT" || exit 2
    [ -z "$STATE" ] || [ -f "$STATE" ] || { echo "storage state file not found: $STATE" >&2; exit 2; }
    need_node || exit 0
    node -e '
process.stdout.on("error", () => process.exit(0));   // the reader closed the pipe (| head): stop quietly
const { chromium } = require("playwright"); const path = require("path");
const [url, out, label, state] = process.argv.slice(1);
(async () => {
  const browser = await chromium.launch();
  let failed = 0;
  for (const scheme of ["light", "dark"]) for (const width of [375, 768, 1280]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, reducedMotion: "reduce", ...(state ? { storageState: state } : {}) });
    const page = await ctx.newPage();
    let errors = 0, bad = 0;
    page.on("console", (m) => { if (m.type() === "error") errors++; });
    page.on("pageerror", () => errors++);
    page.on("requestfailed", () => bad++);
    page.on("response", (r) => { if (r.status() >= 400) bad++; });
    const file = path.join(out, `${label}-${width}-${scheme}.png`);
    try {
      await page.goto(url, { waitUntil: "load", timeout: 30000 });
      await page.waitForLoadState("networkidle", { timeout: 5000 }).catch(() => {});
      await page.evaluate(() => document.fonts && document.fonts.ready).catch(() => {});
      const m = await page.evaluate(() => ({ h: document.documentElement.scrollHeight, over: document.documentElement.scrollWidth - document.documentElement.clientWidth, title: document.title }));
      await page.screenshot({ path: file, fullPage: true, animations: "disabled" });
      console.log(`${file}\theight ${m.h}px\thorizontal overflow ${Math.max(0, m.over)}px\tconsole errors ${errors}\tfailed requests ${bad}\ttitle "${m.title.slice(0, 60)}"`);
    } catch (e) { failed++; console.log(`${file}\tNOT CAPTURED: ${String(e.message).split("\n")[0]}`); }
    await ctx.close();
  }
  await browser.close();
  if (failed === 6) console.log("nothing was captured: is the app running at that address?");
})().catch((e) => { console.log("capture failed: " + String(e.message).split("\n")[0]); });
' "$URL" "$OUT" "$LABEL" "$STATE"
    ;;
  compare)
    OUT="${1-}"; A="${2-}"; B="${3-}"
    [ -d "$OUT" ] && [ -n "$A" ] && [ -n "$B" ] || { echo "usage: ui-capture.sh compare <out dir> <label a> <label b>" >&2; exit 2; }
    outside_repo "$OUT" || exit 2
    need_node || exit 0
    node -e '
process.stdout.on("error", () => process.exit(0));   // the reader closed the pipe (| head): stop quietly
const { chromium } = require("playwright"); const fs = require("fs"); const path = require("path");
const [out, a, b] = process.argv.slice(1);
(async () => {
  const browser = await chromium.launch(); const page = await browser.newPage();
  let pairs = 0;
  for (const scheme of ["light", "dark"]) for (const width of [375, 768, 1280]) {
    const fa = path.join(out, `${a}-${width}-${scheme}.png`), fb = path.join(out, `${b}-${width}-${scheme}.png`);
    if (!fs.existsSync(fa) || !fs.existsSync(fb)) continue;
    pairs++;
    const r = await page.evaluate(async ([da, db]) => {
      const load = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
      const [ia, ib] = await Promise.all([load(da), load(db)]);
      const w = Math.max(ia.width, ib.width), h = Math.max(ia.height, ib.height);
      const px = (img) => { const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(img, 0, 0); return x.getImageData(0, 0, w, h); };
      const pa = px(ia), pb = px(ib); const d = document.createElement("canvas"); d.width = w; d.height = h; const dx = d.getContext("2d"); const dd = dx.createImageData(w, h);
      let n = 0;
      for (let i = 0; i < pa.data.length; i += 4) {
        const diff = Math.abs(pa.data[i] - pb.data[i]) + Math.abs(pa.data[i + 1] - pb.data[i + 1]) + Math.abs(pa.data[i + 2] - pb.data[i + 2]) + Math.abs(pa.data[i + 3] - pb.data[i + 3]);
        const g = (pb.data[i] + pb.data[i + 1] + pb.data[i + 2]) / 3;
        if (diff > 24) { n++; dd.data[i] = 220; dd.data[i + 1] = 30; dd.data[i + 2] = 60; dd.data[i + 3] = 255; }
        else { dd.data[i] = dd.data[i + 1] = dd.data[i + 2] = 255 - (255 - g) * 0.25; dd.data[i + 3] = 255; }
      }
      dx.putImageData(dd, 0, 0);
      return { n, total: w * h, a: `${ia.width}x${ia.height}`, b: `${ib.width}x${ib.height}`, png: n ? d.toDataURL("image/png") : "" };
    }, [fa, fb].map((f) => "data:image/png;base64," + fs.readFileSync(f).toString("base64")));
    const pct = (100 * r.n / r.total);
    let line = `${width}px ${scheme}\t${r.a} -> ${r.b}\t${r.n === 0 ? "identical" : pct.toFixed(pct < 0.1 ? 3 : 1) + "% of pixels differ"}`;
    if (r.png) { const f = path.join(out, `${a}-vs-${b}-${width}-${scheme}.png`); fs.writeFileSync(f, Buffer.from(r.png.split(",")[1], "base64")); line += `\t${f}`; }
    console.log(line);
  }
  await browser.close();
  if (!pairs) console.log(`no capture exists under both labels "${a}" and "${b}" in ${out}`);
})().catch((e) => { console.log("compare failed: " + String(e.message).split("\n")[0]); });
' "$OUT" "$A" "$B"
    ;;
  *) echo "usage: ui-capture.sh shot <url> <out dir> <label> [storage state file] [allowed host] | compare <out dir> <label a> <label b>" >&2; exit 2 ;;
esac
exit 0
