# WCAG 2.2 A and AA: criteria, thresholds, patterns, tools, law

**As of 2026-12-29.** Reference for `accessibility-audit`. The tool versions were re-checked then; the UK rules, the VPAT version, WCAG-EM and the survey figures are as of 2026-11-29. Versions, statuses, legal dates and survey figures here go stale; re-check them before quoting when this file is more than six months old.

How this was checked: the W3C site could not be opened from the session that compiled this file. The texts of SC 1.4.10, 1.4.12, 2.4.11, 2.5.8 and 3.3.8, four of the ARIA Authoring Practices patterns, and the axe-core, Playwright, Storybook, pa11y, Lighthouse and eslint-plugin-jsx-a11y facts were read from those projects' own published documentation and source. News items, legal dates and survey figures come from search summaries of the pages cited. Entries marked † rest on recollection of the standard and were not re-read; confirm them against https://www.w3.org/TR/WCAG22/ before a formal report.

## 1. The standard

- **WCAG 2.2** is the current W3C Recommendation: published 5 October 2023, republished with editorial updates 12 December 2024. https://www.w3.org/TR/WCAG22/ . Approved as ISO/IEC 40500:2025 in October 2025. https://www.w3.org/WAI/news/2025-10-21/wcag22-iso
- **SC 4.1.1 Parsing** is obsolete and removed in 2.2.
- **WCAG 3.0** is a Working Draft (latest drafts March and September 2026). It does not replace WCAG 2 and is not expected to be finished for some years. https://www.w3.org/WAI/WCAG3
- **WAI-ARIA 1.2** is a Recommendation (6 June 2023); 1.3 is a Working Draft. https://www.w3.org/TR/wai-aria-1.2/

## 2. Success criteria, levels A and AA

"New" marks the criteria added in 2.2. "Auto" says how far a tool can check it: **yes** mostly detectable, **part** some failures detectable, **no** manual only. The lists are the standard's†.

### Perceivable

| SC | Name | Level | Auto | What to check |
| --- | --- | --- | --- | --- |
| 1.1.1 | Non-text Content | A | part | Images, icons and controls have a text alternative that serves the same purpose; decoration is hidden. A tool sees a missing alternative, not a wrong one |
| 1.2.1–1.2.3 | Prerecorded audio and video: alternatives, captions, audio description or transcript | A | no | Captions and a transcript exist and are accurate |
| 1.2.4, 1.2.5 | Captions (Live), Audio Description (Prerecorded) | AA | no | |
| 1.3.1 | Info and Relationships | A | part | Headings are headings, lists are lists, tables have header cells, fields have labels, groups have a legend |
| 1.3.2 | Meaningful Sequence | A | no | DOM order matches the visual reading order |
| 1.3.3 | Sensory Characteristics | A | no | Instructions do not rely on shape, colour, size or position alone |
| 1.3.4 | Orientation | AA | no | Works in portrait and landscape |
| 1.3.5 | Identify Input Purpose | AA | part | Personal-data fields carry the right `autocomplete` token |
| 1.4.1 | Use of Color | A | no | Colour is never the only signal for state, error or a link in text |
| 1.4.2 | Audio Control | A | no | Audio over 3 seconds can be stopped |
| 1.4.3 | Contrast (Minimum) | AA | part | Text 4.5:1; large text 3:1. Tools cannot judge text over images or gradients |
| 1.4.4 | Resize Text | AA | no | 200% zoom with no loss of content or function |
| 1.4.5 | Images of Text | AA | no | Real text, not pictures of text |
| 1.4.10 | Reflow | AA | part | No two-dimensional scrolling at 320 CSS px wide (1280 px at 400% zoom); data tables, maps and toolbars are exempt |
| 1.4.11 | Non-text Contrast | AA | no | Control boundaries, focus indicators and meaningful graphics 3:1 against adjacent colours |
| 1.4.12 | Text Spacing | AA | part | No clipping with line height 1.5, paragraph spacing 2, letter spacing 0.12 and word spacing 0.16 times the font size |
| 1.4.13 | Content on Hover or Focus | AA | no | Tooltips and popovers can be dismissed, hovered and stay until dismissed |

### Operable

| SC | Name | Level | Auto | What to check |
| --- | --- | --- | --- | --- |
| 2.1.1 | Keyboard | A | part | Everything works with the keyboard alone, including custom widgets and drag interactions |
| 2.1.2 | No Keyboard Trap | A | no | Focus can always leave a component |
| 2.1.4 | Character Key Shortcuts | A | no | Single-key shortcuts can be turned off or remapped |
| 2.2.1 | Timing Adjustable | A | no | Time limits can be turned off, adjusted or extended (session expiry, auto-dismissing messages) |
| 2.2.2 | Pause, Stop, Hide | A | no | Moving or auto-updating content lasting over 5 seconds can be paused |
| 2.3.1 | Three Flashes or Below Threshold | A | no | Nothing flashes more than three times a second |
| 2.4.1 | Bypass Blocks | A | part | A skip link or landmarks |
| 2.4.2 | Page Titled | A | part | A title that names the page; updated on client-side route changes |
| 2.4.3 | Focus Order | A | no | Tab order follows the meaning; focus is managed on dialogs, route changes and removed content |
| 2.4.4 | Link Purpose (In Context) | A | part | Link text makes sense with its context |
| 2.4.5 | Multiple Ways | AA | no | More than one way to find a page |
| 2.4.6 | Headings and Labels | AA | no | Headings and labels describe their content |
| 2.4.7 | Focus Visible | AA | no | Keyboard focus is always visible |
| 2.4.11 | Focus Not Obscured (Minimum) — new | AA | no | A focused control is not entirely hidden by a sticky header, footer, banner or chat widget |
| 2.5.1 | Pointer Gestures | A | no | Multi-point or path gestures have a single-pointer alternative |
| 2.5.2 | Pointer Cancellation | A | no | Actions fire on release, and can be aborted |
| 2.5.3 | Label in Name | A | part | The accessible name contains the visible label |
| 2.5.4 | Motion Actuation | A | no | Shake or tilt has a control alternative |
| 2.5.7 | Dragging Movements — new | AA | no | Anything done by dragging can be done with single clicks or taps |
| 2.5.8 | Target Size (Minimum) — new | AA | part | 24 × 24 CSS px, or spacing so that 24 px circles centred on each target do not overlap. Exempt: links in a sentence, an equivalent control elsewhere, browser-default controls, essential presentation |

### Understandable

| SC | Name | Level | Auto | What to check |
| --- | --- | --- | --- | --- |
| 3.1.1 | Language of Page | A | yes | `lang` on the root element |
| 3.1.2 | Language of Parts | AA | part | `lang` on passages in another language |
| 3.2.1 | On Focus | A | no | Focusing a control does not change context |
| 3.2.2 | On Input | A | no | Changing a value does not submit or navigate without warning |
| 3.2.3 | Consistent Navigation | AA | no | Navigation repeats in the same order across pages |
| 3.2.4 | Consistent Identification | AA | no | The same function has the same name and icon everywhere |
| 3.2.6 | Consistent Help — new | A | no | Help, contact or chat sits in the same relative place on every page |
| 3.3.1 | Error Identification | A | no | Errors are described in text and tied to their field |
| 3.3.2 | Labels or Instructions | A | part | Fields have labels; required format is stated up front |
| 3.3.3 | Error Suggestion | AA | no | The message says how to fix it when that is known |
| 3.3.4 | Error Prevention (Legal, Financial, Data) | AA | no | Such submissions can be reviewed, corrected or reversed |
| 3.3.7 | Redundant Entry — new | A | no | Information already given in the same process is not asked for again |
| 3.3.8 | Accessible Authentication (Minimum) — new | AA | no | No memory or puzzle test to log in unless there is an alternative; password managers and paste must work |

### Robust

| SC | Name | Level | Auto | What to check |
| --- | --- | --- | --- | --- |
| 4.1.2 | Name, Role, Value | A | part | Every control exposes a name, a role and its state; custom widgets use the right ARIA and keep it current |
| 4.1.3 | Status Messages | AA | no | Messages that appear without moving focus are announced through a live region that exists before the message does |

## 3. ARIA: rules and keyboard models

**Rules of use** (W3C, Using ARIA)†:

1. Use a native HTML element when one exists.
2. Do not change native semantics unless there is no alternative.
3. Every interactive ARIA control must work with the keyboard.
4. Never put `role="presentation"` or `aria-hidden="true"` on a focusable element.
5. Every interactive element has an accessible name.

**Accessible name, in order of precedence**†: `aria-labelledby`; `aria-label`; the native label (`<label>`, `alt`, `<caption>`, `<legend>`); the element's content for roles that allow it; `title` or placeholder as a last resort. The visible label must appear in the name.

**Keyboard models** from the ARIA Authoring Practices Guide. https://www.w3.org/WAI/ARIA/apg/patterns/ . A role without its keyboard model is a failure of 2.1.1 and 4.1.2.

| Pattern | Roles and state | Expected keys |
| --- | --- | --- |
| Dialog (modal) | `dialog`, `aria-modal="true"`, a name | Focus moves in on open; Tab and Shift+Tab stay inside; Escape closes; focus returns to the control that opened it |
| Tabs | `tablist`, `tab`, `tabpanel`, `aria-selected`, `aria-controls` | Tab enters on the active tab then moves to the panel; Left and Right move between tabs and wrap; Home and End optional; Space or Enter when activation is manual |
| Combobox | `combobox`, `aria-expanded`, `aria-controls`, `aria-autocomplete`; focus stays on the input with `aria-activedescendant` | Down opens and moves into the list; Enter accepts; Escape closes |
| Tooltip | `tooltip`, `aria-describedby` | Appears on focus as well as hover; Escape dismisses; focus stays on the trigger |
| Menu, menubar† | `menu`, `menuitem` | One tab stop; arrows move; Enter or Space activates; Escape closes and returns focus; Home, End and type-ahead |
| Listbox† | `listbox`, `option`, `aria-selected` | Up and Down; Home and End; type-ahead; Space toggles in multi-select |
| Grid† | `grid`, `row`, `gridcell` | One tab stop; arrows move by cell; Home, End, Page Up and Page Down |
| Tree† | `tree`, `treeitem`, `aria-expanded` | Up and Down; Right expands or enters; Left collapses or leaves; Home and End |
| Accordion, disclosure† | a `button` with `aria-expanded` and `aria-controls` | Enter or Space toggles |
| Switch† | `switch`, `aria-checked` | Space toggles |
| Slider† | `slider`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax` | Arrows step; Home and End for the limits; Page Up and Page Down for larger steps |
| Alert, status† | `alert` (interrupts) or `status` (waits) | Never moves focus; use `alertdialog` when an answer is required |

## 4. What a tool can and cannot find

- Deque's 2021 study of more than 13,000 pages reported that axe-core found 57% of issues by volume; this is a vendor's figure and counts issues, not criteria. The older common estimate is 20–30%. https://www.deque.com/automated-accessibility-coverage-report/
- The UK Government Digital Service planted 143 barriers on a test page; 42 were missed by all ten tools tried (2017). https://accessibility.blog.gov.uk/2017/02/24/what-we-found-when-we-tested-tools-on-the-worlds-least-accessible-webpage/
- Playwright's own documentation: automated tests cannot detect all types of WCAG violations. https://playwright.dev/docs/accessibility-testing

A clean scan means the machine-checkable rules pass. It is never a statement of conformance.

**Most common detectable failures**, WebAIM Million 2026 (home pages of the top million sites): 95.9% of pages had at least one; low-contrast text on 83.9%, missing alternative text on 53.1%, missing form labels on 51%, then empty links and empty buttons. https://webaim.org/projects/million/

**Screen readers in use**, WebAIM survey 10 (December 2023 to January 2024): JAWS with Chrome 24.7%, NVDA with Chrome 21.3%, JAWS with Edge 11.4%, NVDA with Firefox 10.0%, VoiceOver with Safari 7.0%. https://webaim.org/projects/screenreadersurvey10/ . On phones: VoiceOver with Safari on iOS, TalkBack with Chrome on Android†.

## 5. Tools

| Tool | Version as of this file | Notes |
| --- | --- | --- |
| axe-core | 4.14.1 | Tags: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`, `best-practice`, `ACT`, `section508`, `EN-301-549`, per-criterion tags such as `wcag143`. There is no `wcag22a` tag and no cumulative tag. The 2.2 `target-size` rule runs only when `wcag22aa` is requested. Results: `violations`, `incomplete` (could not decide: check by hand), `passes`, `inapplicable`. Impact: `minor`, `moderate`, `serious`, `critical`. |
| @axe-core/playwright | 4.14.1 | `new AxeBuilder({ page }).withTags([...]).include(sel).exclude(sel).analyze()`. Chain `include` and `exclude` once per selector. `.options()` overrides `withTags`. |
| Playwright | 1.63 (the version [accessibility.spec.ts](accessibility.spec.ts) was run against) | `getByRole(role, { name })` locates by accessible role and name. `expect(locator).toMatchAriaSnapshot()` pins the accessibility tree as YAML; partial match by default. https://playwright.dev/docs/aria-snapshots |
| eslint-plugin-jsx-a11y | 6.10.2 | Static checks on JSX; `recommended` and `strict` configs. Sees the code, not the rendered result. |
| Storybook accessibility addon | current | Runs axe per story; `parameters.a11y.test` is `'off'`, `'todo'` or `'error'`. Its default rule set stops at WCAG 2.1. https://storybook.js.org/docs/writing-tests/accessibility-testing |
| Lighthouse | 13.9.1 | Bundles axe-core; its accessibility score is a weighted subset of axe rules, not a conformance measure. |
| pa11y | 10 | Runners `htmlcs` and `axe`; no WCAG 2.2 standard option. |

axe-core's impact levels, for ranking what a scan returns: **critical** blocks access to fundamental features or content; **serious** is a major barrier; **moderate** causes difficulty without blocking; **minor** is a nuisance.

## 6. Law and procurement

The standard that applies is the client's decision and belongs in the client profile. These are the dated facts behind the common answers.

| Regime | Standard | Dates |
| --- | --- | --- |
| European Accessibility Act, Directive (EU) 2019/882 | EN 301 549 | Applies since 28 June 2025 to consumer e-commerce, banking, transport, e-books, telecoms and listed products; micro-enterprises providing services are exempt. https://eur-lex.europa.eu/eli/dir/2019/882/oj |
| EN 301 549 | V4.1.1, published 2 September 2026, references WCAG 2.2 A and AA | Until V4.1.1 is cited in the Official Journal, presumption of conformity rests on V3.2.1 (2021, WCAG 2.1). The citation was reported as expected in mid-December 2026: check whether it has happened [unverified as of 2026-12-29]. V3.2.1 is cited under the Web Accessibility Directive for public bodies; one secondary source says no version is cited under this Act, so have counsel confirm before relying on presumption of conformity. https://nda.ie/news/en301549-published |
| United States, ADA Title II (state and local government) | WCAG 2.1 AA | An interim final rule of 20 April 2026 moved compliance to 26 April 2027 for entities serving 50,000 people or more and 26 April 2028 for smaller ones. https://www.federalregister.gov/documents/2026/04/20/2026-07663/extension-of-compliance-dates-for-nondiscrimination-on-the-basis-of-disability-accessibility-of-web |
| United States, Section 508 (federal procurement)† | WCAG 2.0 A and AA | In force since January 2018 |
| United Kingdom, public sector bodies regulations 2018 | WCAG 2.2 AA | Monitored against 2.2 since October 2024. https://www.gov.uk/guidance/accessibility-requirements-for-public-sector-websites-and-apps |
| Procurement reports | VPAT 2.5 (WCAG, 508, EU and INT editions) | The filled-in template is an Accessibility Conformance Report. https://www.itic.org/policy/accessibility/vpat |

## 7. Method references

- **WCAG-EM**, the W3C's evaluation methodology: define the scope, explore the product, select a representative sample, audit the sample, report†. Version 2.0 was published as a Group Note in July 2026 and covers apps as well as sites. https://www.w3.org/WAI/test-evaluate/conformance/wcag-em/
- **ACT rules** are the W3C's format for writing testable rules; axe-core marks the rules that follow them with the tag `ACT`. https://www.w3.org/WAI/standards-guidelines/act/
