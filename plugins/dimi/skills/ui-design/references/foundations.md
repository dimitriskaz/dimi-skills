# Visual foundations: numbers and where they come from

**As of 2026-12-29.** Reference for `ui-design`. These are published values from named design systems and standards, collected so a direction can be argued from something other than taste. They are starting points for a product with no system; a product with a system uses its own values.

How this was checked: the Carbon, Polaris, Atlassian, Fluent, Material motion, Tailwind and GOV.UK values and the browser dates were read from those projects' published packages, and the WCAG and Apple figures from their own sources. The other figures were taken from search summaries of the page cited beside them. Figures marked † come from secondary sources or recollection only. Open the page before quoting a figure to a client. Browser-support dates and specification statuses go stale; re-check them when this file is more than six months old.

## 1. Type

| Guidance | Value | Source |
| --- | --- | --- |
| Body size on the web | 15–25 px | Butterick, Practical Typography, summary of key rules: https://practicaltypography.com/summary-of-key-rules.html |
| Line spacing | 120–145% of the size | same |
| Line length | 45–90 characters, spaces included | same |
| Reading-first public service | body 19 px on a 25 px line, all screen sizes | GOV.UK type scale: https://design-system.service.gov.uk/styles/type-scale |
| Dense product UI | body 14 px on 20 px; compact 14 px on 18 px | IBM Carbon type sets: https://carbondesignsystem.com/elements/typography/type-sets/ |
| Text spacing a layout must survive | line height 1.5, paragraph spacing 2, letter spacing 0.12, word spacing 0.16, each times the font size | WCAG 2.2 SC 1.4.12: https://www.w3.org/WAI/WCAG22/Understanding/text-spacing |

- **Scale.** A hand-picked scale suits interfaces better than a strict ratio: for example 12, 14, 16, 20, 24, 32, with no two steps closer than about a quarter†. Two weights are usually enough: regular for text, one stronger weight for emphasis† (Refactoring UI, https://refactoringui.com/).
- **Line height falls as size rises.** Body text near 1.5; large headings near 1.2.
- **Numbers that are compared** use tabular figures: `font-variant-numeric: tabular-nums` (in all major browsers; the font must contain tabular figures). https://developer.mozilla.org/docs/Web/CSS/font-variant-numeric
- **Font loading.** WOFF2 only; `font-display: swap` shows fallback text at once, `optional` avoids layout shift by dropping a slow font. Subset and self-host where the licence allows. https://web.dev/articles/font-best-practices
- **Fluid type.** A `clamp()` built from viewport units alone stops text from growing under browser zoom; mix a `rem` term with the viewport term. https://adrianroselli.com/2019/12/responsive-type-and-zoom.html
- **System stack.** `font-family: system-ui, sans-serif` costs nothing to load and looks native; it is a decision like any other, and a product meant to look like itself usually wants a chosen face.

## 2. Space and layout

| System | Base and scale | Breakpoints | Source |
| --- | --- | --- | --- |
| IBM Carbon | 8 px mini unit; 16 columns | 320, 672, 1056, 1312, 1584 px | https://carbondesignsystem.com/elements/2x-grid/overview/ |
| Shopify Polaris | 4 px base (`space-100` = 4 px) | 0, 490, 768, 1040, 1440 px, mobile first | Last token release, March 2025. Polaris for React is deprecated and its repository archived; Shopify now points to Polaris web components, so use these as sample values, not as a system to adopt. https://shopify.dev/docs/api/polaris |
| Atlassian | 8 px base (`space.100`), scale 0–80 px | six tiers | https://atlassian.design/foundations/spacing |
| Material | components on an 8 dp grid, icons and type on 4 dp | window size classes | https://m2.material.io/design/layout |

- A 4 px base with a short scale (4, 8, 12, 16, 24, 32, 48, 64) covers almost every case. The exact numbers matter less than using no value that is off the scale.
- **Proximity.** Items placed close together read as one group, and proximity can outweigh similarity of colour or shape. https://www.nngroup.com/articles/gestalt-proximity/
- **Density, table rows.** Carbon data table: 24, 32, 40, 48, 64 px, extra small to extra large; the toolbar is 48 px with the two largest row sizes and 32 px with the two smallest. https://carbondesignsystem.com/components/data-table/style . Material data table: 52 dp rows, 56 dp header. https://material.io/components/data-tables
- **Container queries** let a component respond to the space it is given instead of the viewport; size queries have been in all major browsers since February 2023. https://web-platform-dx.github.io/web-features-explorer/features/container-queries

## 3. Emphasis

| System | Levels | Source |
| --- | --- | --- |
| Material 3 buttons | filled (high); tonal, elevated, outlined (medium); text (low) | https://developer.android.com/develop/ui/compose/components/button |
| IBM Carbon buttons | primary; secondary (only beside a primary); tertiary; ghost; danger | https://carbondesignsystem.com/components/button/usage |

- One strongest-style action per view is a convention shared by these systems, not a quotation from one of them.
- Lower what is secondary before enlarging what is primary. Grey text on a coloured background reads as washed out; use a tint of the background's hue instead† (Refactoring UI).
- Material 3 separates surfaces by tone (surface container roles from lowest to highest) rather than by shadow alone. https://material.io/blog/tone-based-surface-color-m3

## 4. Colour

| Requirement | Floor | Source |
| --- | --- | --- |
| Text against its background | 4.5:1 | WCAG 2.2 SC 1.4.3: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum |
| Large text (18 pt, or 14 pt bold; about 24 px and 18.66 px) | 3:1 | same |
| Edges that identify a control, focus indicators, parts of a graphic needed to understand it | 3:1 against adjacent colours | SC 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast |
| Meaning carried by colour | a second cue is required; no ratio | SC 1.4.1: https://www.w3.org/WAI/WCAG22/Understanding/use-of-color |

- Inactive controls and pure decoration are exempt from the contrast floors. A placeholder that carries an instruction is not decoration.
- **Ramp sizes.** Radix: 12 steps with fixed jobs (1–2 page backgrounds, 3–5 component backgrounds, 6–8 borders, 9–10 solid fills, 11–12 text). https://www.radix-ui.com/colors/docs/palette-composition/composing-a-palette . Tailwind: 11 shades per hue, 50 to 950, defined in OKLCH since version 4. https://tailwindcss.com/docs/colors
- **OKLCH.** Equal lightness steps look equal across hues, which makes a ramp predictable. `oklch()` has been in all major browsers since May 2023; `color-mix()` likewise since 2023. https://developer.mozilla.org/docs/Web/CSS/color_value/oklch
- **Colour-vision deficiency** affects about 1 in 12 men and 1 in 200 women. https://www.nidirect.gov.uk/conditions/colour-vision-deficiency-colour-blindness
- **Dark theme.** Material's guidance: a dark grey surface (#121212) rather than black, lighter surfaces at higher elevation, desaturated accents that still meet 4.5:1. https://m2.material.io/design/color/dark-theme

## 5. Tokens

- **Format.** The Design Tokens Community Group published its first stable specification, version 2025.10, on 2025-10-28 (format, colour and resolver modules). It is a W3C Community Group report, not a W3C standard. https://www.designtokens.org/TR/2025.10/
- **Tiers.** Material names them reference (raw values), system (roles) and component. https://material-web.dev/theming/material-theming . Polaris, now deprecated, asked for semantic tokens over primitives.
- **`light-dark()`** takes a light and a dark value and follows `color-scheme`; available in all major browsers since May 2024. Without it, redefine the role properties inside `@media (prefers-color-scheme: dark)` and under the theme attribute. https://developer.mozilla.org/docs/Web/CSS/color_value/light-dark

## 6. Controls

| Guidance | Value | Source |
| --- | --- | --- |
| Minimum target, WCAG 2.2 level AA | 24 × 24 CSS px, or enough spacing that 24 px circles centred on each target do not overlap; links inside a sentence are exempt | SC 2.5.8: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum |
| Touch target, Apple | 44 × 44 pt default, 28 × 28 pt minimum (iOS and iPadOS) | https://developer.apple.com/design/human-interface-guidelines/accessibility |
| Touch target, Android and Material | 48 × 48 dp | https://support.google.com/accessibility/android/answer/7101858 |
| Corner radius, Fluent 2 | 4 px default; 2 px for small shapes; 8 and 12 px for large surfaces | https://fluent2.microsoft.design/shapes |

- `:focus-visible` shows the focus indicator for keyboard use without showing it on every mouse click; in all major browsers since March 2022. https://developer.mozilla.org/docs/Web/CSS/:focus-visible
- A focus indicator is a part of the control for SC 1.4.11: 3:1 against what surrounds it.

## 7. Motion

| Guidance | Value | Source |
| --- | --- | --- |
| Most interface animation | 100–500 ms; 200–300 ms for larger changes such as a dialog | https://www.nngroup.com/articles/animation-duration/ |
| IBM Carbon duration tokens | 70 ms (fast-01) to 700 ms (slow-02); 240 ms (moderate-02) | https://www.npmjs.com/package/@carbon/motion |
| Material 3 duration tokens | 50 ms (short1) to 1000 ms (extra-long4); Material also has a spring-based motion system | https://m3.material.io/styles/motion/easing-and-duration/tokens-specs |

- Animate `transform` and `opacity`; properties that trigger layout drop frames. https://web.dev/articles/animations-guide
- `prefers-reduced-motion` has been in all major browsers since 2020. https://developer.mozilla.org/docs/Web/CSS/@media/prefers-reduced-motion

## 8. Forms and tables

- **One column.** Baymard's testing found multi-column forms cause skipped and misread fields; two or three inputs may share a line only when they are one thing (a date, a card expiry, city and postcode). https://baymard.com/blog/avoid-multi-column-forms
- **Field width** hints at the expected input: fixed-length inputs just wide enough, variable inputs one shared generous width. https://baymard.com/blog/form-field-usability-matching-user-expectations
- **Placeholders are not labels.** https://www.nngroup.com/articles/form-design-placeholders/
- **Tables.** Right-align numbers that are compared. https://design-system.service.gov.uk/components/table/ . A frozen header and first column, light row borders and a hover highlight help people keep their place. https://www.nngroup.com/articles/data-tables/

## 9. The generic look

Opinion pieces from 2024 to 2026 agree on a list of marks of an interface assembled from defaults: a purple or indigo gradient, one typeface used for everything because it was the default, a centred hero with three feature tiles, a component library's untouched theme, glass and glow effects, emoji as icons, one radius and one shadow on every element. There is no systematic study behind the list, and reacting against it has produced its own cliché. Treat every item as a question ("was this chosen?") and never as a rule. One source for the underlying mechanism, that generated designs converge on the most common choices unless the dimensions are decided on purpose: https://platform.claude.com/cookbook/coding-prompting-for-frontend-aesthetics
