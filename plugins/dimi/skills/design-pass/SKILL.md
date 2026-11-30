---
name: design-pass
description: "Take one screen or one flow that is already built, have it reviewed by a reviewer that did not build it, fix what the review finds in the actual code, and prove each fix with before and after captures, a second independent review and the repository's own checks. Bounded on purpose: one screen or flow per run, only Blocker and Should-fix findings, the existing design system kept (or, where there is none, a direction and tokens set for that screen first), no behaviour change without a test, two rounds at most. Ends with a definition of done in which every line has evidence or is marked not verified."
when_to_use: "Triggers: /dimi:design-pass, \"review and fix this screen\", \"polish what the agent built\", \"make this screen production quality\", \"design QA on this page\", \"the AI built this, is it any good\". To judge without changing code use ui-critique, or this skill with --review-only. To design a screen that does not exist yet use ui-design."
argument-hint: "<url or route of the screen, or the flow's first screen> [--review-only] [--rounds 1|2] [--commit] [--no-direction]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *) Bash(git status *) Bash(git diff *)
disable-model-invocation: true
---

# Design pass

"Implementation complete" from the agent that built a screen says nothing about whether the screen is good. This skill closes that gap: an independent review of the rendered screen, fixes in the real code, and a second independent look that confirms each fix and finds what the fixes broke. It ends when the evidence says the screen is done, not when the fixer believes it is.

It is deliberately narrow. Pointed at a whole application it would produce a diff nobody can review, restyle screens no ticket touched and break behaviour while fixing looks. One screen or one flow per run.

Subject: `$ARGUMENTS`. If it is empty, ask which screen and at what address before doing anything else.

## 0. What the repository already has

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/ui-surface.sh`

Read the token files, the shared components this screen uses and any design document listed. They are the standard the fixes must meet.

Decide from it which case this is, and say so in the contract:

- **A design system exists** (a component library, token files, shared components in use). Fixes fit it and add nothing beside it.
- **None exists** (raw values in the components, no tokens, no shared components). There is nothing to fit, and a pass that only repairs defects leaves a screen that works and still looks assembled from defaults. In this case the pass sets a direction first (§3b).

## 1. Contract

Settle these with the author before any review, in one short exchange. Write them at the top of the report.

- **Scope.** One screen, or one flow of at most three screens that complete one task. Name the files that render it. Everything else is out of scope and is only ever a control (§2).
- **Goal.** Who uses it, the task as a verb and an object, what counts as done for that person. Without a goal the review has nothing to judge against; if the author cannot give one, propose it and mark it `proposed`.
- **Where it runs.** The local address, how to start the app, and how to sign in (a storage-state file if the repo's e2e setup has one). The capture script refuses any address that is not local unless the author names the host.
- **Working tree.** Run `git status --short`. Fixes must be separable from the author's own uncommitted work: if the tree has changes in the files in scope, ask the author to commit or stash them first, or to accept that the fixes will be mixed in.
- **Design system.** Exists or none, from §0. With none, the author agrees now that the pass will set a direction and a token sheet for this screen before fixing (or passes `--no-direction` to repair defects only, in which case the report says the look was not addressed).
- **Commits.** By default the fixes are left uncommitted, grouped by finding in the report. With `--commit`, or if the author says yes now, each fix is one commit with explicit paths in the repository's message format. Never push; shipping is `/dimi:commit-push-pr`.
- **Cost, stated before anything runs.** Tell the author what this run will start, in one short block, and wait for a yes unless they already gave it: a full pass is two judge-tier reviews per round (one to review, one to verify) plus the fixing; `--rounds 1` halves the verification cost; `--review-only` is one judge call and changes no code. Name the models that will fill each tier here, and any tier that will run on a fallback (§9).
- **The done check**, written now and never relaxed later: the definition of done in [report.md](references/report.md), with any line that cannot apply to this screen struck out here, with the reason.

## 2. Baseline

Evidence of the state before anything changes. `<Out>` is a folder outside the repository: the session's scratchpad if it gives one, else a sibling of the repository named `design-pass-<repo>`. The script refuses a folder inside the repository, because a capture can show data that must not be committed.

```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-capture.sh shot <url> <Out> before
```

It writes six full-page captures (375, 768 and 1280 px wide, light and dark) and prints one line of facts for each: page height, horizontal overflow, console errors, failed requests. Pass a storage-state file as the fourth argument for a signed-in screen. If node or Playwright is missing it says so; then the author captures by hand and every later "verified by capture" becomes "verified by the author".

- **Each screen in the flow** gets its own label (`before-step2`).
- **States that matter** and that a plain page load does not show (an open dialog, a validation error, an empty list): capture them through the repository's own e2e runner, or record that they were not captured.
- **Controls.** Capture one or two screens outside the scope that share components with it (`control1-before`). They exist to catch a fix to a shared component changing a screen nobody looked at.
- **Checks.** Run the repository's typecheck, lint and the tests that cover the screen, and `bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-lint.sh --tree` when the screen is part of an uncommitted change, and record the result. What a deterministic check reports is not sent to the reviewer to rediscover; it goes straight to triage.
- **Feature map.** If the repository has one (a file that lists each feature as the user sees it, how they reach it and what proves it works), read this screen's entry and use its words in the contract. If it has none, write the entry for this screen in the report: the name users call it, the path to reach it, the one observation that proves it works. Offer it to the author as the first line of a feature map; a shared vocabulary stops "the thing in the sidebar" from being guessed at. A test that fails before the pass is noted as pre-existing, not fixed here.

Open the captures and look at them before going on.

## 3. Independent review

Delegate to the `design-reviewer` agent. Give it the goal from §1, the address, `<Out>` with the list of captures, the files in scope, and a diff file when the screen is part of an uncommitted or unmerged change. Do not give it your own opinion of the screen or the history of how it was built.

It applies `ui-critique`, `ui-states-review` (and `agent-ui-review` for a chat or agent screen), `ux-copy` and the scan and manual pass of `accessibility-audit`, and returns findings in the `pr-self-review` interchange format with strengths and what it checked clean.

If the session cannot run agents, do the review yourself with the same four skills, and say at the top of the report that the reviewer was **not independent**. That weakens every later claim; do not hide it.

With `--review-only`, stop here: write the report with the findings and the done table as it stands.

## 3b. Direction, when there is no design system

Follow `${CLAUDE_PLUGIN_ROOT}/skills/ui-design/SKILL.md` §1–§3 for the screen in scope: the brief (already in the contract), a direction statement of a few lines (type, colour roles, density, shape and depth, one distinctive decision), and a token sheet in the stack's own form. Unless the author asks otherwise the direction is that skill's default, a current product look (`${CLAUDE_PLUGIN_ROOT}/skills/ui-design/references/modern.md`), with its one open decision made for this product. Start the sheet from that skill's `references/tokens.css` and checked with its `tokens.check.mjs` where Playwright is available. Show the direction statement to the author with the triage (§4) and wait for the same yes.

The approved direction is the standard for this pass: "fit the design system" in §5 means fit this. It is scoped to the screen in the contract. Other screens are not restyled; adopting the tokens elsewhere is a follow-up.

## 4. Triage

Sort every finding into one of two lists and show both to the author. **Wait for a yes before editing code.**

**Fix now**: Blocker and Should-fix findings inside the scope whose fix is local.

**Defaults on the main path are Should fix, not Minor.** Content or styling that is there because nothing was decided, and that sits between the person and the task in the contract, is fixed in this pass: summary tiles with no bearing on the task, no primary action or several of equal weight, the task's own content pushed below decoration, every block boxed and centred so nothing is ranked. The same marks on a part of the screen the task does not pass through stay Minor.

**Not in this pass**, each with its reason:

| Reason | What happens to it |
| --- | --- |
| Minor | Listed in the report. The author may promote one by name. |
| Outside the scope (another screen, the global navigation) | Listed as a follow-up. |
| Needs a product decision (what the primary action is, what a metric means, whether a step should exist) | Asked as a question. Never guessed. |
| Needs a test with users to settle | Listed with the cheapest test that would settle it. |
| The fix changes a shared component or a token | Proposed with the list of screens it would touch. Fixed only when the author says so, and then the controls widen to those screens. |
| The fix changes behaviour and no test covers that behaviour | The test comes first (§5); if it cannot be written in this pass, the finding is deferred. |
| The fix is a rewrite (a new layout model for the application, a replaced component library, more than a few dozen changed lines for one finding) | Proposed as its own ticket. Applying an approved direction (§3b) to the screen in scope, and reordering that screen so the task comes first, are not rewrites: each is one fix with its own finding id. |

A deceptive pattern or a blocked main task is never deferred as Minor.

## 5. Fix

One finding at a time, in severity order. For each:

- **Fit, do not redesign.** Use the product's existing components, tokens and wording, or the direction approved in §3b where there was no system. A fix that introduces a value outside those (a new colour, a second button style, a one-off spacing value) or a new dependency has created the next finding.
- **Removing is a fix.** Content that does not serve the task in the contract is taken out or moved below the task, not restyled. Where removing it would lose information someone may rely on, ask; do not guess.
- **Prefer a fix that cannot recur.** In this order: change the component or its API so the mistake cannot be written; add a rule to the repository's linter, a type or a test so it is caught; only then fix the one instance. A defect patched in place is an example the next agent will copy.
- **Clean up what the next agent would copy.** When the same defect exists elsewhere in the files in scope, fix those occurrences too and say so; outside the scope, list them. Do not leave a comment explaining a workaround: a comment cannot stop the next change, and it makes the workaround look intended.
- **Fix the cause.** If six screens show the defect because one shared component has it, the fix is in the component, and that is a shared-component change (§4). Patching one caller is a copy of the defect waiting to drift.
- **The smallest change that removes the finding.** Do not tidy neighbouring code, rename things or reformat the file on the way through.
- **Behaviour is protected by a test.** Where a fix touches what a control does, what a request sends or what a state renders, a test that fails before the fix and passes after it exists first: write it in the repository's style, or hand it to the `spec-writer` agent. A visual-only fix needs no new test; its evidence is the capture.
- **Words live in the catalogue.** A copy fix edits the message catalogue, in every locale file that carries the key, with the other locales flagged for translation, never a literal in the component.
- **Both themes, every state.** A colour or spacing fix is checked in dark mode and in the control's other states before moving on.
- **Record it:** finding id, files changed, one line on what changed. With commits agreed, commit now with explicit paths.

If a fix turns out larger than the triage assumed, stop, move the finding to "not in this pass" with what was learned, and revert the partial change.

## 6. Verify

Nothing is fixed until something other than the fixer says so.

1. Run the repository's typecheck, lint and tests for the touched files, `ui-lint.sh --tree`, plus any spec added in §5. Compare with the baseline. A new `error` from the check is a regression.
2. Capture again under a new label, the screen and every control:
   ```bash
   bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-capture.sh shot <url> <Out> after
   bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-capture.sh compare <Out> before after
   bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-capture.sh compare <Out> control1-before control1-after
   ```
   `compare` prints, for each width and theme, the share of pixels that differ and writes a diff image where they do. On the screen in scope, open each diff image and account for every changed region with a finding id. On a control, the expected result is `identical`; any difference is a regression unless a shared-component fix the author approved explains it.
3. Give a **new** `design-reviewer` instance the list of findings marked fix-now, the before and after captures and the diff, and ask it to verify. It answers per finding (fixed, not fixed, partly fixed, made worse) and lists regressions. Do not reuse the first reviewer's context and do not tell the verifier what you expect.
4. Look at the after captures yourself.

## 7. Rounds

A second round fixes only what verification returned: findings not fixed or partly fixed, and regressions. It ends the same way the first did: all of §6, including a new `design-reviewer` instance. A round the session checked by itself is reported as self-verified, and its fixes do not count as verified in the definition of done. It opens no new scope and accepts no new findings except regressions; anything else the verifier noticed goes in the report as a follow-up. Default two rounds, `--rounds 1` for one.

Stop after the last round whatever the state. A finding that survived two attempts is reported as open, with both attempts described; a third attempt in the same session usually repeats the second. If a fix made something worse and the round is spent, revert that fix and report the finding as open.

## 8. Report

Write the report to `<Out>/design-pass-<screen>.md` using the template in [report.md](references/report.md), and summarise it in the reply. It carries:

- the contract from §1, whether the reviewer was independent, and which model ran the review, the fixes and the verification, with any fallback named;
- the definition of done, each line marked **verified** with its evidence (a capture path, a command and its result, a reviewer verdict, a `path:line`), **not verified** with the reason, or **not applicable** with the reason. A line is never marked verified because the work was done; only because something shows it;
- findings fixed, each with the files changed and the evidence;
- findings open, deferred or declined, each with its reason from §4 or §7;
- regressions found and what was done about each;
- the before, after and diff captures, by path;
- what to run next: `/dimi:tidy`, `/dimi:pr-self-review`, `/dimi:commit-push-pr`.

The verdict is one of: **done** (every applicable line verified), **done with open items** (listed), or **not done** (a Blocker remains or a regression is unresolved). Publish the report or the captures anywhere only if the author asks: they can show real data.

## 9. Models and cost

Tiers and the fallback ladder are in `${CLAUDE_PLUGIN_ROOT}/skills/model-routing/SKILL.md`; read it before the first delegation. For this skill:

| Step | Tier | Why |
| --- | --- | --- |
| §2 baseline: captures, checks, listing files | Runner, or the scripts alone | Mechanical, with a checkable result. Delegate it; keep the output out of the reviewer's context. |
| §3 review | **Judge** | The findings decide everything after. Never below the judge tier without telling the author first. |
| §3b direction | **Judge** | A direction is cheap to write and expensive to get wrong. |
| §4 triage | **Judge**, in the session | What is fixed and what is deferred is the pass's main decision. |
| §5 fixes | Builder | Each fix is specified by its finding. Go up a tier for a fix in a shared component or one that changes behaviour. |
| §6 verification | **Judge**, a fresh instance; the other provider's judge where the tool can call one | The check on the fixer must be at least as strong as the fixer, and independent of it. |
| §8 report | Builder | Assembling collected facts. |

Where quality and cost pull apart on a judge step, quality wins. Save on what surrounds it:

- Start with `--review-only` when the screen has never been reviewed; decide on the fix round from the findings.
- One reviewer applies all four checklists. Do not start one agent per checklist.
- Give the reviewer the captures and the files in scope, not the repository. It opens the reference file it needs, not all of them.
- Skip the second round when verification returned nothing to fix.
- Reuse the baseline captures; capture again only what a fix could have changed, plus the controls.

When the `design-reviewer` agent cannot start on its declared model, start it again on the session's model and record that. When no judge-tier model is available at all, the review runs on the best model there is, and the report states it beside the verdict: the done check's line 13 then reads "verified on a fallback model".

Never write a client's screens, captures, findings or product names into this plugin. They stay in `<Out>` and in that repository.
