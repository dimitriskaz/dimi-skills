// Accessibility checks for one screen, as a Playwright spec. A starting point to copy into the repository's e2e
// folder and adapt: the route, the names of the controls and the expected structure are the repository's own.
// Needs @playwright/test and @axe-core/playwright (see wcag.md for the versions this was run against).
//
// What it proves: the rules a machine can check pass on this screen and inside its dialog, focus moves into the
// dialog and back, every control is reachable by Tab with a visible focus indicator, the page survives a 320 px
// viewport, and the screen's accessible structure is pinned. What it cannot prove is in the skill's manual pass.
import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const ROUTE = process.env.A11Y_ROUTE ?? '/';

// The conformance target as axe tags. axe has no cumulative tag, so each level and version is listed. wcag22aa
// must be present: the 2.2 target-size rule is off unless that tag (or the rule) is requested.
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

// One line per violation and element: rule id, impact, success-criterion tags, selector. A stable fingerprint to
// assert on; the full result goes to the report as an attachment.
async function scan(page: Page, scope?: string) {
  let builder = new AxeBuilder({ page }).withTags(WCAG_AA);
  if (scope) builder = builder.include(scope);
  const results = await builder.analyze();
  await test.info().attach(`axe-${scope ?? 'page'}.json`, { body: JSON.stringify(results, null, 2), contentType: 'application/json' });
  return {
    violations: results.violations.flatMap((v) =>
      v.nodes.map((n) => `${v.id} [${v.impact}] ${v.tags.filter((t) => /^wcag\d{3,}$/.test(t)).join(',')} ${n.target.join(' ')}`),
    ),
    // "incomplete" means axe could not decide: each one is a manual check, not a pass.
    needsReview: results.incomplete.map((v) => v.id),
  };
}

test('no automatically detectable WCAG A or AA violations', async ({ page }) => {
  await page.goto(ROUTE);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible(); // wait for the state under test, then scan
  expect((await scan(page)).violations).toEqual([]);
});

test('dialog: named, scanned while open, focus moves in, Escape closes, focus returns', async ({ page }) => {
  await page.goto(ROUTE);
  const opener = page.getByRole('button', { name: 'Open dialog' });
  await opener.focus();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Delete order?' }); // fails when the dialog has no accessible name
  await expect(dialog).toBeVisible();
  expect(await dialog.evaluate((el) => el.contains(document.activeElement))).toBe(true);
  expect((await scan(page, 'dialog')).violations).toEqual([]);
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
});

test('every control is reachable by Tab, in order, with a visible focus indicator', async ({ page }) => {
  await page.goto(ROUTE);
  const reached: string[] = [];
  for (let i = 0; i < 50; i++) {
    await page.keyboard.press('Tab');
    const info = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement | null;
      if (!el || el === document.body) return null;
      const s = getComputedStyle(el);
      const outline = s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0;
      return { name: el.id || el.getAttribute('aria-label') || el.textContent?.trim() || el.tagName.toLowerCase(), visible: outline || s.boxShadow !== 'none' };
    });
    if (!info || reached.includes(info.name)) break;
    expect(info.visible, `${info.name} shows no focus indicator`).toBe(true);
    reached.push(info.name);
  }
  // The expected order is the reading order of the screen. A control missing from this list cannot be reached.
  expect(reached).toEqual(['open', 'q']);
});

test('reflow: no horizontal scrolling at 320 CSS px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  await page.goto(ROUTE);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test('text spacing: nothing is clipped with the spacing overrides applied', async ({ page }) => {
  await page.goto(ROUTE);
  await page.addStyleTag({ content: '* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }' });
  const clipped = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('body *')]
      .filter((el) => el.childElementCount === 0 && el.textContent?.trim())
      .filter((el) => { const s = getComputedStyle(el); return s.overflow !== 'visible' && (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1); })
      .map((el) => el.textContent!.trim().slice(0, 40)),
  );
  expect(clipped).toEqual([]);
});

test('accessible structure of the main region', async ({ page }) => {
  await page.goto(ROUTE);
  await expect(page.getByRole('main')).toMatchAriaSnapshot(`
    - main:
      - heading "Orders" [level=1]
  `);
});
