---
name: ui-critique
description: "Critique a screen, a flow or a UI change the way a senior product designer would: is the goal clear, can a person complete the task, does the hierarchy point at what matters, is it consistent with the rest of the product, and is anything on it deceptive. Walks the task step by step, applies usability heuristics, checks hierarchy, grouping, forms, tables, navigation and feedback, and returns ranked findings that each say what was observed, what it costs the user and what to change. Use to judge an existing screen, a mockup, a screenshot or a frontend diff before it ships."
when_to_use: "Triggers: /dimi:ui-critique, \"review this design\", \"critique this screen\", \"what do you think of this page\", \"is this UI any good\", \"design feedback\", \"UX review\", \"why does this feel off\", \"usability review\". For an existing dashboard use build-report --critique. For behaviour under loading, error and permission states use ui-states-review."
argument-hint: "[route, component path, screenshot or nothing = the current diff]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# UI critique

A critique that says "the spacing feels off" helps nobody. This one ties every finding to the goal of the screen: what was observed, what it costs the person using it, which principle it breaks, and what to change. It ranks the findings, says what works, and marks what only a test with real users can settle.

It judges whether a screen works for the person using it. Behaviour under failure states belongs to `ui-states-review`, the wording to `ux-copy`, conformance to `accessibility-audit`. Do not repeat their checks; name the follow-up.

## 0. Inputs

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/ui-surface.sh`

- **The subject.** A route in the running app, a component path, a screenshot or mockup, or the current change. For a change, build the diff first (the session's scratchpad path in the second argument if it gives one, else `''`):
  ```bash
  bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh build ui-critique '' '${user_config.default_branch}' '${user_config.demo_marker}' '${user_config.demo_branch}' '${user_config.ticket_regex}' '${user_config.local_checks}'
  ```
  It prints the Review context (`Top`, `Out`, `Diff`, `Base`, `Head`, options). Write those values literally into later commands; each Bash call is a fresh shell.
- **The product's own system**, from the listing above: its shared components, tokens and any design document. Consistency is judged against these, not against a preference.
- **See the screen.** If the app runs and the session has a browser tool or Playwright, open the screen with realistic data and capture it at a narrow and a wide viewport, and in dark mode if the product has one. Otherwise work from the code or the image and say so.
- **What a still image cannot show:** hover and focus, keyboard order, what happens after a click, loading and errors, real content lengths, responsiveness. Say which findings would need the running screen to confirm.

## 1. The goal comes first

Write three lines before judging anything. If the ticket, the author or the screen itself does not answer them, ask (one question at a time) or state the assumption at the top of the output.

- **Who** uses this, how often, and how expert they are.
- **The task** they came to do, as a verb and an object, and what counts as done.
- **The stage** of the work: an early sketch gets structure and flow feedback; a finished screen gets detail. Do not polish a layout whose flow is wrong.

Every finding later must trace to these lines. A finding that traces only to taste is deleted.

## 2. Passes

Run them in this order. Earlier passes find the expensive problems.

### 2a. First look

Look at the screen for five seconds, then answer without looking again: what is this screen for, what is the main thing I can do here, and where would I start. If those answers are wrong or slow, the hierarchy is the first finding. Then blur or squint: the two heaviest elements should be the page's subject and its primary action.

### 2b. Walk the task

List the steps a first-time user takes to complete the task from §1. At each step ask the four walkthrough questions:

1. Will the person be trying to do the right thing at this point?
2. Will they notice that the correct control exists?
3. Will they connect that control with what they want?
4. After acting, will they see that it worked?

A "no" at any step is a finding with the step number. Count the steps and the decisions; note any step that asks for something the system already knows.

### 2c. Heuristics

Check the screen against the ten usability heuristics in [heuristics.md](references/heuristics.md) §1. Report only violations a real user would hit on a realistic path, each with the heuristic's name. A heuristic with nothing to report is not listed.

### 2d. Visual structure

- **Hierarchy.** One primary action. Importance expressed by size, weight and colour together. Secondary content quieter than primary.
- **Grouping.** Related things closer than unrelated things; a label nearer to its own field than to the next one; boxes and dividers only where space alone fails.
- **Alignment and rhythm.** Few shared edges; spacing drawn from the product's scale; numbers that are compared right-aligned in tabular figures.
- **Type.** Readable body size and line length; a small number of sizes and weights; no long centred or justified text.
- **Colour.** Used for meaning, consistently; one accent; status colours mean one thing; nothing signalled by colour alone.
- **Density.** Matches the audience from §1: an expert's daily work surface should not waste rows; an occasional user's screen should not need a manual.
- **Consistency.** The same thing looks and behaves the same way as elsewhere in the product; shared components used; no one-off variant of a button, a table or a dialog. Name the existing component that should have been used.

### 2e. Interaction

Apply the parts that the screen contains; the evidence and thresholds are in [heuristics.md](references/heuristics.md) §4–§7.

- **Forms:** one column; visible labels outside the field; field width that hints at the input; required and optional marked one way; validation after the field is left, not while typing; the error next to the field and in a summary; entered data never lost; nothing asked twice.
- **Tables and lists:** the four jobs of a table are supported (find, compare, open one row, act on several); visible sort state; filters that show what they are filtering; bulk actions that say how many rows they will touch; truncation that still gives access to the full value.
- **Navigation:** the person can tell where they are and how to get back; labels are the user's words, not the team's; primary navigation is visible, not hidden behind an icon on a wide screen.
- **Dialogs:** used only when the work cannot continue without an answer; a confirmation names the object and the consequence; routine reversible actions get undo instead of a confirmation.
- **Feedback:** every action answers within the time limits in the reference; long work shows progress and can be cancelled; success is shown where the user is looking.
- **Efficiency for frequent users:** keyboard access to the main action, sensible defaults, bulk operations, state that survives a reload (filters, sort, position).

### 2f. Honesty

Check for deceptive patterns: a preselected option that costs money or privacy, a decline option worded to shame, a cancel path harder than the sign-up path, a countdown or stock claim not tied to a real limit, costs that appear late, consent bundled with something unrelated. The names and the laws that prohibit them are in [heuristics.md](references/heuristics.md) §8. Any of these is at least Should fix; one that affects consent, payment or cancellation is a Blocker.

## 3. Rank

Rate each finding from three factors: how **often** a person meets it, how much it **costs** them when they do, and whether it **persists** once known or bites only the first time.

| Severity | Meaning |
| --- | --- |
| **Blocker** | A realistic user cannot complete the task from §1, is misled about what an action will do, or loses work. Any deceptive pattern on consent, payment or cancellation. |
| **Should fix** | The task can be completed but with errors, confusion or needless steps on a common path; the primary action is not findable at first look; content or decoration that nobody chose stands between the person and the task (summary tiles unrelated to it, the task's content pushed down, everything boxed and centred so nothing is ranked); the screen contradicts the product's own patterns in a way users will notice. |
| **Minor** | Cosmetic or rare: an off-scale spacing value, an inconsistent icon, a label that could be clearer, a default look on a part of the screen the task does not pass through. |

A single reviewer's severity is an estimate. Say so where a rating is close, and never invent a score out of ten.

## 4. What an expert review cannot tell you

An inspection finds problems that follow from known principles. It cannot observe behaviour. List separately, as **questions for a test**, the things only real users can answer: whether the labels match their vocabulary, whether they understand the concept behind the feature, which of two workable layouts is faster. Suggest the cheapest test that would answer each (five users on the task; a first-click test on a screenshot).

## Quick greps for a diff (read around every hit)

```bash
grep -nE '^\+.*(<button|<Button|role="button")' <Diff>                       # how many actions were added, and which is primary?
grep -nE '^\+.*(variant|appearance|kind)=' <Diff>                            # button emphasis: more than one strongest-style action?
grep -nE '^\+.*(placeholder=)' <Diff>                                        # placeholder standing in for a label?
grep -nE '^\+.*(<Modal|<Dialog|<dialog|confirm\()' <Diff>                    # a dialog: is an answer really required here?
grep -nE '^\+.*(disabled)' <Diff>                                            # disabled with no explanation of why?
grep -nE '^\+.*(onChange|onInput).*(valid|error)' <Diff>                     # validating while the person is still typing?
grep -nE '^\+.*(defaultChecked|checked=\{?true|defaultValue)' <Diff>         # a preselected option: in whose interest?
grep -nE '^\+.*(text-(center|align:[[:space:]]*center))' <Diff>              # centred text that is read or compared?
grep -nE '^\+.*(<table|<Table|DataGrid|columns=)' <Diff>                     # a table: section 2e applies
```

## Output

1. **Goal** (the three lines from §1, with any assumption marked) and **what was looked at** (running screen, code or image; viewports; what could not be seen).
2. **Verdict** in one sentence: does the screen do its job for that person.
3. **What works**, as specific bullets. Decisions worth keeping are named so they survive the next change.
4. **Findings**, most severe first, in the `pr-self-review` interchange format with `category: usability`, ids `UC-<seq>`. Use the fields this way: `title` the defect ("Primary action below the fold on a laptop", not "layout issue"); `where` the file and line, or the region of the screen; `mechanism` what was observed; `consequence` what it costs the person from §1, with the step number from §2b when there is one; `fix` one concrete change, naming the existing component or pattern to use. Add the heuristic or principle in the mechanism line.
5. **Questions for a test** (§4).
6. **Follow-ups for other skills**, by command: `/dimi:ui-states-review`, `/dimi:ux-copy`, `/dimi:accessibility-audit`.

Keep it short enough to act on: the ten findings that matter beat forty that do not. Describe the problem before prescribing; where two fixes are reasonable, give both and say which you would choose.

**Models and cost.** A critique is judge-tier work from start to finish; run it on the strongest model available and in a context that did not build the screen. Collecting captures and running the greps is runner-tier. If only a weaker model is available, say so at the top of the output. Tiers and fallbacks: `${CLAUDE_PLUGIN_ROOT}/skills/model-routing/SKILL.md`.
