---
name: accessibility-audit
description: "Audit a screen, a flow or a UI change for accessibility against WCAG 2.2 level A and AA: run the automated scan, then do the checks no tool can do (keyboard and focus, names and roles, zoom and reflow, contrast in every state, forms and errors, status messages, motion, custom widgets and their keyboard models), and report each failure with its success criterion, who it blocks and the fix, plus the specs that keep it fixed. Use before shipping a screen that must conform, when a client or a tender asks for WCAG, EN 301 549 or Section 508, or when asked whether something is accessible."
when_to_use: "Triggers: /dimi:accessibility-audit, \"accessibility audit\", \"check a11y\", \"is this accessible\", \"WCAG check\", \"screen reader test\", \"keyboard navigation check\", \"contrast check\", \"does this meet AA\", \"prepare for an accessibility review\". ui-states-review and agent-ui-review carry a quick keyboard pass only; this is the full audit."
argument-hint: "[route, component paths or nothing = the current diff; optional --level A|AA, --scan-only]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# Accessibility audit

An automated scan finds a minority of accessibility failures, and the ones it misses are the ones that lock people out: a dialog that traps the keyboard, a custom dropdown a screen reader cannot read, an error nobody is told about. This skill runs the scan and then does the rest by hand, criterion by criterion, and reports failures by who they block.

It audits against a standard. Visual quality belongs to `ui-critique`, wording to `ux-copy`, behaviour under failure states to `ui-states-review`.

## 0. Inputs and target

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/ui-surface.sh`

- **The target standard.** WCAG 2.2 level AA unless `--level` or `.claude/fde-client-profile.md` says otherwise. Read the profile: a client bound by a named regime (EN 301 549, Section 508, a public-sector regulation) may be held to a different WCAG version; the versions and dates are in [wcag.md](references/wcag.md) §6. State the target at the top of the report.
- **The scope.** A route, a list of components, or the current change. For a change, build the diff first (the session's scratchpad path in the second argument if it gives one, else `''`):
  ```bash
  bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh build accessibility-audit '' '${user_config.default_branch}' '${user_config.demo_marker}' '${user_config.demo_branch}' '${user_config.ticket_regex}' '${user_config.local_checks}'
  ```
  It prints the Review context (`Top`, `Out`, `Diff`, `Base`, `Head`, options); write those values literally into later commands. A changed component is audited where it renders: list the screens that use it and pick the ones that exercise every variant.
- **The sample**, for anything larger than one screen: the pages every user passes through (sign-in, navigation, the main task from start to finish), one of each distinct template or component type, and each state that changes the page (open dialog, error shown, expanded row, empty, loaded). Say what was sampled and what was not.
- **A running screen.** The audit needs the rendered page. If the app runs and the session has Playwright or a browser tool, use it. If nothing can render, do the code pass only (§2, §4 greps), label every finding `PLAUSIBLE`, and say plainly that this was a code review, not an audit.

## 1. Automated scan

Use what the repository already has (listed above). If it has none and Playwright is present, [accessibility.spec.ts](references/accessibility.spec.ts) is a tested starting point to adapt; proposing a new dependency is the author's call.

- Scan each sampled screen **in each state**, not only on load: with the dialog open, the menu expanded, the error shown. A scan of the initial page says nothing about what appears later.
- Request the tags for the target level; for WCAG 2.2 AA with axe that is every A and AA tag from 2.0, 2.1 and 2.2 ([wcag.md](references/wcag.md) §5 has the exact strings and what each leaves out).
- Record three lists: **violations** (failures), **incomplete** (the tool could not decide; each becomes a manual check), and what was scanned. Do not report passes.
- Run the lint plugin if the repo has one; it reads the code and catches what never rendered.

With `--scan-only`, stop here and say that a clean scan is not conformance.

## 2. Manual pass

Work through these on the rendered screen. Each names the criteria it covers; the full list with thresholds is in [wcag.md](references/wcag.md) §2. Where the session can drive a browser, do each check with real key presses and computed styles; where it cannot, say which checks were reasoned from code.

**Keyboard and focus** (2.1.1, 2.1.2, 2.4.3, 2.4.7, 2.4.11, 3.2.1)
- Put the mouse away. Tab from the top to the bottom: every control is reached, in an order that follows the meaning, and none is reached that is hidden or inert.
- Operate everything: Enter and Space on buttons, arrows inside composite widgets, Escape to close. Nothing needs a pointer, hover or a drag.
- Focus is visible on every stop, and the focused control is not hidden behind a sticky header, footer, banner or chat button.
- Open and close every dialog, menu and popover: focus moves in, stays in while it is modal, and returns to the control that opened it. Nothing traps focus.
- After a client-side route change, a deleted row or a closed panel, focus lands somewhere sensible, not on the top of the document or on nothing.

**Names, roles, states** (1.1.1, 1.3.1, 2.5.3, 4.1.2)
- Read the accessibility tree, not the markup: every control has a role and a name that says what it does; icon-only buttons included.
- The accessible name contains the visible label.
- State is exposed and updates: expanded, selected, checked, pressed, invalid, busy, current.
- Images that inform have an alternative that carries the information; decoration is hidden; an image that is a link names the destination.
- Structure is real: one `h1`, headings in order, lists as lists, landmarks for the page regions, data tables with header cells.
- Custom widgets follow the keyboard model of their role ([wcag.md](references/wcag.md) §3). A `role` without its keys is a failure, and a native element usually removes the need for both.

**Seeing it** (1.4.1, 1.4.3, 1.4.4, 1.4.10, 1.4.11, 1.4.12, 1.4.13, 1.3.4)
- Contrast of text and of control boundaries, measured on computed colours, in every state: default, hover, focus, disabled-looking-but-active, error, selected, placeholder that carries meaning, text over images, both themes.
- Nothing is signalled by colour alone: errors, required fields, status, links inside text, the selected tab.
- Zoom to 200%: nothing lost. Narrow to 320 CSS px: no horizontal scrolling except in tables, maps and the like.
- Apply the text-spacing overrides: no clipped or overlapping text.
- Content shown on hover or focus can be dismissed, can be hovered itself, and stays until dismissed.
- Turn on a forced-colours or high-contrast mode if the platform is in scope: controls and focus stay visible.

**Forms and errors** (1.3.5, 3.3.1, 3.3.2, 3.3.3, 3.3.4, 3.3.7, 3.3.8)
- Every field has a visible, programmatically attached label; groups have a legend; required and format are stated before the field, not only after failure.
- Submit the form wrong: each error is text, is attached to its field, says how to fix it, and is announced. Focus goes to the summary or the first error. Entered data survives.
- Personal-data fields carry `autocomplete`. Nothing already entered in the flow is asked for again.
- Sign-in allows paste and password managers and sets no puzzle or memory test without an alternative.
- Legal, financial or destructive submissions can be reviewed, corrected or undone.

**Change and time** (2.2.1, 2.2.2, 2.3.1, 4.1.3, 3.2.2)
- Anything that appears without moving focus (a toast, a saved indicator, a result count, an inline error, a loading state) is announced through a live region that was in the page before the message.
- Nothing important disappears on a timer; session timeouts warn and can be extended.
- Moving, blinking or auto-updating content can be paused. With reduced motion requested, large movement stops.
- Changing a control's value does not submit or navigate without warning.

**Pointer** (2.5.1, 2.5.2, 2.5.7, 2.5.8)
- Targets meet the minimum size or spacing.
- Every drag has a click or tap alternative: reorder, resize, sliders, drop zones.
- Actions fire on release and can be abandoned by moving away.

**Across pages** (2.4.1, 2.4.2, 2.4.5, 3.1.1, 3.2.3, 3.2.4, 3.2.6)
- The page has a language, a title that names it and is updated on route change, and a way past the repeated navigation.
- Navigation, naming of the same function, and the place of help are consistent from page to page.

**With a screen reader**, when one is available to the person running the audit: complete the main task with it, using the browser pairing people really use ([wcag.md](references/wcag.md) §4). This skill cannot do that part itself; list it as the step a person must take, with the task to perform, and never report it as done.

## 3. Rank by who is blocked

The WCAG level says what is required; severity says how bad the failure is for a person. Report both.

| Severity | Meaning |
| --- | --- |
| **Blocker** | Someone cannot complete the main task: a control unreachable or inoperable by keyboard, a keyboard trap, an unnamed control on the main path, an error or result that is never announced, a login that fails 3.3.8, content that is lost at 200% zoom. Also any level A or AA failure on the main path when the client profile makes conformance contractual. |
| **Should fix** | The task can be completed with significant difficulty, or the failure is on a secondary path: contrast under the floor, focus that is hard to see or lands in the wrong place, a missing label where context makes the purpose guessable, state not exposed, missing reflow. |
| **Minor** | An inconvenience or a best practice beyond the target level: a redundant alternative, a heading level skipped, a target a little under size with space around it. |

One defect in a shared component is one finding, with the screens it affects in `also_affects`. Fixing the component fixes them all; say so.

## 4. Quick greps (read around every hit)

```bash
grep -nE '^\+.*<(div|span|li|td|img)[^>]*(onClick|@click|\(click\)|on:click)' <Diff>   # a click handler on a non-control: keyboard, role, name?
grep -nE '^\+.*role="(button|link|checkbox|tab|menuitem|option|switch|grid|listbox|combobox|tree|dialog)"' <Diff>   # a role: its keyboard model and state?
grep -nE '^\+.*(tabIndex|tabindex)=\{?"?[1-9]' <Diff>                                # positive tabindex reorders focus
grep -nE '^\+.*(outline:[[:space:]]*['"]?(none|0)|outline-none)' <Diff>                    # focus indicator removed: what replaces it?
grep -nE '^\+.*(aria-hidden="true"|inert)' <Diff>                                     # hidden from assistive technology: is anything focusable inside?
grep -nE '^\+.*<img[^>]*>' <Diff> | grep -v 'alt='                                    # image with no alternative
grep -nE '^\+.*<(input|select|textarea)' <Diff>                                       # a field: label attached, autocomplete, error association?
grep -nE '^\+.*(placeholder=)' <Diff>                                                 # placeholder standing in for a label?
grep -nE '^\+.*(aria-live|role="(status|alert|log)")' <Diff>                          # a live region: present before the message, right politeness?
grep -nE '^\+.*(toast|snackbar|notify|setTimeout)' <Diff>                             # a message on a timer: announced, and long enough?
grep -nE '^\+.*(onMouse(Enter|Over|Leave)|:hover|onDrag|draggable|onPointerMove)' <Diff>   # hover- or drag-only behaviour: the keyboard and single-pointer path?
grep -nE '^\+.*(autoFocus|\.focus\(\))' <Diff>                                        # focus moved by code: to the right place?
grep -nE '^\+.*(onPaste|autocomplete="off"|autoComplete="off")' <Diff>                # paste or autofill blocked on a login or personal-data field?
grep -nE '^\+.*(<h[1-6]|<Heading)' <Diff>                                             # heading levels: in order, one h1?
```

## 5. Evidence

List the specs that keep each fixed failure fixed, in the repository's own e2e style: the scan per screen and state; focus into and out of each dialog; the Tab order of the main flow; the announcement of each status message (assert the live region's text); the form's error association; reflow at the narrow viewport. [accessibility.spec.ts](references/accessibility.spec.ts) shows each of these and was run against a page built to fail and a page built to pass. Offer the list to the `spec-writer` agent. A check that only a person with a screen reader can do is listed as a manual step, never as a spec.

## Output

1. **Target and scope:** the standard and level, what was sampled, in which states, by which means (rendered and driven, or code only), and what was left out.
2. **Result in one sentence.** Never "conforms" or "compliant": an audit of a sample by an assistant supports "no failures found in the sample by these methods" at most. A conformance claim needs the full method in [wcag.md](references/wcag.md) §7 and a person.
3. **Scan results:** violations by rule with counts, and the incomplete list with how each was resolved by hand.
4. **Findings**, most severe first, in the `pr-self-review` interchange format with `category: accessibility`, ids `AX-<seq>`. Use the fields this way: `title` the defect with its criterion ("Delete dialog does not return focus (2.4.3)"); `where` file and line, plus the screen; `mechanism` what the code or the rendered page does; `consequence` who is blocked and from what ("a keyboard user is left at the top of the page after every delete"); `fix` the smallest correct change, a native element before ARIA; `confirm` for anything not checked on a rendered page.
5. **Criteria checked clean** as `CHECKED_CLEAN:` lines, and **criteria not checked** with the reason. A criterion that does not apply (no media, no time limit) is listed as not applicable.
6. **Manual steps for a person:** the screen-reader task, and anything else the session could not do.
7. **Specs to add** (§5).

Keep a client's audit results, screens and standards out of this plugin. They belong in that repository's report and client profile.

**Models and cost.** Running the scan and the specs is runner-tier; the manual pass, the severity of each failure and any statement about the standard are judge-tier and never run on a weaker model without saying so in the report. Tiers and fallbacks: `${CLAUDE_PLUGIN_ROOT}/skills/model-routing/SKILL.md`.
