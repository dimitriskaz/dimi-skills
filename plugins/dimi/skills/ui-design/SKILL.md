---
name: ui-design
description: "Set the visual design of a screen before and while building it, in the codebase's own stack: fit an existing design system or, where there is none, choose a direction (typeface, colour roles, density, one distinctive decision), put every value on a token scale, establish hierarchy and grouping, give every control its visual states, handle dark mode and motion, and render the result to check it. Use when building a new screen, page, component or product UI, restyling one, or when the result looks generic, cluttered or unfinished."
when_to_use: "Triggers: /dimi:ui-design, \"design this screen\", \"make this look good\", \"it looks generic\", \"style this page\", \"set up a theme\", \"add design tokens\", \"add dark mode\", \"build the UI for…\", \"polish the frontend\". For a dashboard or report use build-report, which carries its own layout rules. To judge a screen that already exists use ui-critique."
argument-hint: "[screen, component or ticket; optional --direction to choose a visual direction only]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# UI design

A screen looks unfinished for one of three reasons: nobody decided what matters most on it, its values come from no scale, or its defaults were never chosen by anyone. This skill makes those decisions on purpose, in the order that keeps them cheap: what the screen is for, what system it belongs to, tokens, hierarchy, components, then proof in a browser.

It decides how a screen looks. What the screen does under every state belongs to `ui-states-review`, its words to `ux-copy`, a conformance audit to `accessibility-audit`, and a judgement of the finished result to `ui-critique`.

## 0. What the repository already has

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/ui-surface.sh`

Read this before deciding anything, then read what it points at: the token and theme files, three or four shared components, any design document, and `.claude/fde-client-profile.md` if present (brand, accessibility standard, languages).

It decides the mode:

- **A system exists** (a component library, a token file, shared components in use). The direction is already chosen. The job is fit: use its components, its tokens and its density, and add nothing beside them. A new colour, a second button style or a one-off spacing value is a defect, not a design decision. Where the system lacks something, extend it in the system's own file and say so in the output.
- **No system** (raw values scattered through components, or an empty project). Set a direction (§2) and a token sheet (§3) first, then build on them.
- **A system that the code ignores** (token files present, many raw literals, many distinct sizes and radii). Do not start a third way. Build the new screen on the tokens and list the drift as a follow-up; do not restyle screens the ticket does not touch.

## 1. Brief

Write five lines before any markup. Ask the author for what the ticket does not say; one question at a time, with a recommended answer.

- **Who** uses the screen, and how often: a daily work surface and a screen seen once a quarter want different density and different amounts of explanation.
- **The one job** the screen exists for, as a verb and an object. Everything else on it is secondary and must look secondary.
- **The content**, real and at its real length: the longest name, the largest number, the empty case, forty rows and four thousand. Never design against placeholder text.
- **Where** it is used: viewport range, pointer or touch, bright room or dark, the languages it ships in.
- **What it sits beside**: the screens before and after it. A screen that looks unlike its neighbours costs the user a relearn.

## 2. Direction (only when no system exists)

Decide these in order and write them down as a short direction statement the author approves before code. With `--direction`, stop after this section.

**The default is a current product look**, set out as checkable decisions in [modern.md](references/modern.md): neutral-first colour with one accent, a chosen sans-serif at a modest scale, left-aligned content with structure from space, small radii, borders instead of shadows, quiet tables, fast functional motion. Start from it unless the author asks for something else or the audience calls for it (a public service read by everyone, a children's product, a brand with its own rules). It leaves one decision open on purpose: step 5.

1. **Type first.** The typeface, the size of body text and the scale carry most of a product's character. Pick one family for the interface (a second only for a clear job such as code or long reading), body size by density, and a short hand-picked scale. Ranges and named systems' values are in [foundations.md](references/foundations.md) §1.
2. **Colour roles, not colours.** One neutral ramp, one brand hue, and status hues for danger, success and warning. Decide what each is *for* (page, surface, text, muted text, border, accent, focus) before picking a value. Most of a product screen is neutral; the brand hue marks the primary action and little else.
3. **Density.** Comfortable or compact, chosen from §1's "who and how often", applied to row heights, control heights and spacing alike.
4. **Shape and depth.** One radius scale and one way to separate surfaces (border, background shift or shadow), used consistently.
5. **One distinctive decision.** A single considered choice that makes the product recognisable: the typeface, an accent used with restraint, a tight grid, a particular treatment of data. One, carried through everywhere; not five effects.

Consistency beats novelty in a product people work in. Follow the conventions of the platform and of products the audience already uses, and spend the distinctive decision where it does not cost learnability.

## 3. Tokens before components

Every value a component uses comes from a scale. Set the scales first.

- **Three tiers.** Primitives hold raw values. Roles say what a value is for and are the only thing components read. Component tokens exist only where a component needs its own value.
- **Scales to define:** type sizes with line heights, weights, spacing, radius, elevation or border, colour roles for both themes, motion durations and easing, breakpoints or container widths.
- **In the stack's own form:** CSS custom properties, the Tailwind theme, the component library's theme object. Never a parallel system beside the one in use.
- **No system yet:** start from [tokens.css](references/tokens.css), change its values to the direction, and run [tokens.check.mjs](references/tokens.check.mjs) on the result. The check renders the sheet in light and dark and fails any text or control pair under its contrast floor.
- Name tokens by role (`--color-text-muted`), never by value (`--grey-500` in a component is a primitive leaking).

## 4. Layout and hierarchy

- **One primary action per view.** It is the only control in the strongest style. Secondary actions are quieter; destructive actions are distinct but not the loudest thing on the screen unless destruction is the job.
- **Rank everything.** For each element decide primary, secondary or tertiary, then express the rank with size, weight and colour together. Lower the rest before raising the important thing: muted colour and regular weight on secondary text do more than a larger heading.
- **Group by space.** Things that belong together sit closer than things that do not. Space between groups is larger than space within them. Reach for a border or a box only when space alone is not enough.
- **Align to few edges.** Text left-aligned in left-to-right languages; numbers that are compared right-aligned in tabular figures; one left edge per column of content.
- **Width follows content.** Reading text is capped at a readable line length; forms are one column with field widths that hint at the expected input; data tables may use the full width.
- **Start with too much space** and remove it, rather than adding it to a cramped layout.
- **Squint test.** Blur the screen or step back: the primary action and the page's subject must still be the first two things visible. If everything has the same weight, nothing was ranked.

## 5. Components and their visual states

- Reuse the shared component. Write a new one only when none fits, and put it where the shared ones live.
- Every interactive control has a visible style for each of: default, hover, focus-visible, active, disabled, loading, selected, and error where it takes input. A missing state is a defect; hover alone does not count, because touch and keyboard users never see it.
- Focus is always visible and never removed without a replacement of at least the same strength.
- Targets are large enough to hit: see the sizes in [foundations.md](references/foundations.md) §6. Small icons get padding, not a smaller target.
- Icons come from one set, at one stroke weight and a small number of sizes. An icon that carries meaning has a text label or an accessible name. No emoji standing in for icons.
- Disabled is not an explanation. Where a control is unavailable, say why nearby or on focus.

## 6. Colour and dark mode

- Colour is never the only signal. Status, selection and errors carry a second cue: an icon, text or position.
- Text and control edges meet the contrast floors in [foundations.md](references/foundations.md) §4, in every state and both themes. Check computed colours, not the palette's names.
- Status colours mean one thing each across the product. Red is not also the brand accent.
- Dark mode is a second set of role values, not an inverted screenshot: a dark grey page rather than pure black, lighter surfaces for raised layers, accents lower in saturation, shadows replaced by lightness. Every new token gets both values in the same change.
- Charts and data colours follow `build-report`'s rules.

## 7. Motion

- Motion explains a change of state: where something came from, what just happened, what is loading. If it explains nothing, remove it.
- Short and consistent: durations and easing from the token scale, the same change animated the same way everywhere. Ranges in [foundations.md](references/foundations.md) §7.
- Animate transform and opacity. Never block input behind an animation.
- Honour the reduced-motion preference: transitions that move or scale are removed or reduced to a fade.

## 8. Defaults nobody chose

Before calling the screen done, look for the marks of a design assembled from defaults. Each is acceptable when chosen on purpose and a defect when it is there because nothing was decided.

- Everything in a card; cards inside cards; one radius and one shadow on every element.
- Everything centred, including text meant to be read or compared.
- A gradient, a glow or a glass effect with no job.
- The same weight on every element: no primary action, three headings of equal size.
- Grey text too light to read; a badge or a pill on every row.
- Icons from three sets; emoji as icons.
- A hero and three feature tiles on a work surface.
- The component library's untouched default theme, when the product is meant to have its own character.

## 9. Prove it

- Render it. Start the app and look at the screen with real content. If the session has a browser tool or Playwright, capture it at a narrow, a medium and a wide viewport, in light and dark, and look at the captures. If nothing can render, say that the result is unverified.
- Check: longest content does not break the layout; nothing overflows at the narrow viewport; zoom to 200% keeps everything reachable; Tab moves through the controls in a sensible order with focus visible; the squint test passes.
- Run the token check when tokens changed. Search the diff for raw values (below).
- Then the reviews that are not this skill's job: `/dimi:ui-states-review` for behaviour under every state, `/dimi:ux-copy` for the words, `/dimi:accessibility-audit` when the screen must conform, `/dimi:ui-critique` for a second opinion on the whole.

## Quick greps (read around every hit)

```bash
grep -nE '^\+.*#[0-9a-fA-F]{3,8}\b' <Diff>                                        # raw colour instead of a role token
grep -nE '^\+.*(rgba?|hsla?|oklch)\(' <Diff>                                      # same, functional notation outside the token file
grep -nE '^\+.*(margin|padding|gap|top|left|width|height)[^;]*[0-9]+px' <Diff>    # spacing off the scale
grep -nE '^\+.*font-(size|weight):' <Diff>                                        # type set by hand instead of a text style
grep -nE '^\+.*(outline:[[:space:]]*['"]?(none|0)|outline-none)' <Diff>                # focus removed: what replaces it?
grep -nE '^\+.*(box-shadow|border-radius|linear-gradient|backdrop-filter)' <Diff> # depth and shape: from the scale, and chosen?
grep -nE '^\+.*(transition|animation|@keyframes)' <Diff>                          # motion: token durations, reduced-motion handled?
grep -nE '^\+.*text-(center|align:[[:space:]]*center)' <Diff>                     # centred text that is read or compared?
```

## Output

- The brief (five lines) and the mode chosen in §0.
- With no existing system: the direction statement and the token sheet, with the check's result.
- The screen, built on shared components and tokens, with captures at the viewports and themes checked, or a plain statement that it was not rendered.
- What was added to the design system, and what drift was found and left alone.
- The follow-up reviews still to run, by command.

Write nothing about a client's brand, palette or screens into this plugin. A client's values live in that repository's token files.

**Models and cost.** Setting a direction and ranking a layout are judge-tier work; applying tokens and building to an approved direction are builder-tier; captures, greps and the token check are runner-tier or scripts. Tiers and fallbacks: `${CLAUDE_PLUGIN_ROOT}/skills/model-routing/SKILL.md`.
