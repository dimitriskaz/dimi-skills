---
name: "pr-self-review"
description: "Pre-commit / pre-push self-review of your working tree (or an open PR) that runs the same four-stage gate your team's reviewers use — repo-policy compliance, correctness/scalability/conventions and maintainability, security/data-handling, plus agent/MCP domain reviews when they apply — and writes a reviewer-style report with Blocker / Should fix / Minor findings plus commit-message and PR-description drafts."
argument-hint: "[#pr | branch | nothing = working tree]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# Self-review before commit and push

Use when development is done and the author wants the review their teammates would give, **before** committing, pushing or opening the PR. Triggers: `/dimi:pr-self-review`, "review my changes before I commit", "self-review", "am I ready to push", "what would the reviewer find", "re-run the self-review", "review PR #42".

This is a **gate, not a GitHub action**. Never post reviews, comments or approvals to GitHub, never commit or push on the author's behalf unless asked in the fix loop. The report lives outside the repo.

Four stages, in this order:
1. **Compliance gate** (repo policy, mechanical, plus running CI's local equivalents) — section 5. When the diff has user-interface files, the gate also runs `bash ${CLAUDE_PLUGIN_ROOT}/scripts/ui-lint.sh <Diff>`: each `error` line is a Should-fix finding as it stands (`category: accessibility` for `focus-removed`, `click-on-non-control` and `positive-tabindex`; `usability` for `empty-message` and `click-here`; `conventions` for `raw-colour`), and no later stage re-derives it.
2. **Code review** (correctness, scalability, conventions) — load and follow `pr-correctness-scalability-review`.
   2b. **Structure review** (maintainability) — load and follow `pr-structure-review` against the same `Diff`; it returns findings in our severities and interchange format, ids `ST-`, `category: maintainability`. Skip it when no changed path has a source extension (only data, docs, fixtures or configuration changed).
3. **Security & data review** — load and follow `pr-security-data-review`. If the repo has its own security-review skill, run it too against the same working tree and include its result.
4. **Domain reviews when they apply** — if the diff touches agent/LLM code, run `/dimi:review-agent <changed paths>`; if it touches an MCP server, `/dimi:harden-mcp <path>`. Both run as forked subagents and return their report in this turn; wait for it. Fold their findings in, prefixed `RA-`/`HM-` (their check ids collide), mapping severities: Critical → Blocker; High → Should fix, promoted to Blocker when it meets a Blocker criterion in section 1; Medium → Minor, promoted to Should fix when it sits on a realistic path; Low → Minor. Their verdict "Ready with conditions" corresponds to our "Ready with notes". Do not re-derive their findings. If the diff has substantial frontend work (new or reworked screens, components or their loaders, not a copy or style tweak), load and follow `${CLAUDE_PLUGIN_ROOT}/skills/ui-states-review/SKILL.md` against the same `Diff` and fold its findings in prefixed `US-`. If one of those screens is model-backed (it renders a model's stream, shows the agent's tool calls, or asks a person to approve an action the agent proposed; a live dashboard on a WebSocket with no model behind it is not), also load `${CLAUDE_PLUGIN_ROOT}/skills/agent-ui-review/SKILL.md` for that screen and fold its findings in prefixed `AU-`. Both return findings in our severities and interchange format, so no mapping; neither repeats the other's checks. A finding `agent-ui-review` cross-references to a `review-agent` check id is reported once, on the side that should carry the fix. The design reviews are not part of the gate by default, because they need a rendered screen and a stated goal: run `${CLAUDE_PLUGIN_ROOT}/skills/accessibility-audit/SKILL.md` (findings prefixed `AX-`, `category: accessibility`) when `.claude/fde-client-profile.md` names an accessibility standard or the author asks, and `${CLAUDE_PLUGIN_ROOT}/skills/ui-critique/SKILL.md` (`UC-`, `category: usability`) or `${CLAUDE_PLUGIN_ROOT}/skills/ux-copy/SKILL.md` in review mode (`CP-`) only when the author asks. Otherwise, for a diff with new screens, name the three commands at the end of the report as reviews not run.

Then verify, classify, decide, report, offer the fix loop, and compound the lessons (sections 6–10).

## 0. Stance: you are not the author now

The person asking wrote this code. Review as the sceptical teammate who did not:
- Commit messages, comments, docstrings and the author's description are **claims**. Each is verified against code, tests or evidence, or reported as unverified.
- "I intended that" is not a defence; the code must show it and a test must pin it.
- Grade the consequence for a real tenant. Do not soften because the fix is tedious or the pattern predates the change (note the history separately).
- Do not skip a lens because "that part is fine". Familiarity hides asymmetries.
- Do not report what linters, type checkers and CI already catch — run them (section 5) and spend review time on what tools cannot see.
- Evidence from running the change outranks reading it. Where a test, a spec or a capture can show the behaviour, get that first and read the code for what evidence cannot show.
- A workaround is a finding even when it works: a quick fix, a suppression or a deferred timer, especially with a comment explaining why it is fine. The next agent copies it as the established pattern. Count the existing copies and say so.
- When the same kind of finding has come up before, say which check would have caught it (a lint rule, a type, a test, an API that removes the choice). Reading for it again next time is the expensive answer.

## 1. Severity and verdict (read first; it is what the rest serves)

Every finding gets **severity · category · confidence**. Categories: `correctness`, `scalability`, `conventions`, `maintainability`, `security`, `data-handling`, `usability`, `accessibility`.

**Blocker** — fix before push:
- Duplicate, lost or corrupted durable records at `SCALE` (untrimmed ids re-duplicating on re-import; inventory past a cap re-created every run; links dropped across chunks). With `RECORDS_DELETABLE = no`, any record-creation bug is a Blocker.
- Customer names/data or personal data committed, or flowing into run outputs, logs, exports or model context.
- A security gate bypassed by an alternate path; a tenant boundary at risk.
- The change fails its own headline promise for a real tenant (the bug it exists to fix recurs; an integration times out and never produces a result on a real-size account).
- A wrong key or model locked into durable records (dedupe keys, missing source-instance id on results, hard-coded sets gating generic logic).

**Should fix** — before push unless deferred with a ticket:
- Correctness bug on a realistic path; verify step passing on mismatch; old runs shown against current thresholds.
- Read/write pattern that degrades with history or tenant size; caps that silently truncate; N+1 or serial awaits in one request; polling without cache; read-then-write without lock.
- Missing server-side validation or audit for verdict-affecting settings.
- Copied plumbing; a second implementation of the same rule or metric.
- Behaviour change outside the ticket; shipped surface with no consumer (especially one that can return personal data).
- Required test or evidence missing; a local check failing.

**Minor** — fix or file:
- Edge cases unlikely at `SCALE` (clock skew, date-only parsing, mid-walk churn); dead code, dead flags, stale fixtures, dangling references; token/component drift, ARIA misuse, UI state nits, free-text inputs for constrained values; unrelated churn; pre-existing patterns kept.

**Verdict.** *Not ready* if any Blocker, **or** if the Should-fix set together means the change does not deliver what its title claims for a real tenant (zero Blockers but wrong headline numbers at scale is still Not ready). Otherwise *Ready with notes*. In PR mode use the team's words: *Request changes* / *Approve with comments*.

## 2. Inputs and modes

**Local mode (default).** No argument, or a branch name: review the current working tree — committed-on-branch **plus staged, unstaged and untracked** changes — against the base branch. This is what will become the PR.

**PR mode.** A PR number (`#42`) or `--pr`: review the open PR as GitHub sees it. Use when the code is already pushed, or to re-check after review comments.

**Stack mode.** Several PR numbers or a range: see Appendix A. Rare; do not optimise for it.

Before judging anything, read the repo rules: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE*`, and the job names and commands in `.github/workflows/*.yml`. They are authoritative; the Repo policy block in [references/diff-and-policy.md](references/diff-and-policy.md) §4 is resolved from them at run time — repo values go in the repo's `CLAUDE.md`/`AGENTS.md` (or `.claude/rules/`), never in the plugin's copy. If `<Top>/.claude/fde-client-profile.md` exists (an engagement profile; read it from the top level, not the cwd), its risk tiers, data classes and approval rules adjust severities; profile severities map as in stage 4 above.

## 3. Setup

Output goes to the session's scratchpad directory if it gives one, else `<top>/../self-review-<repo>/` next to the checkout — absolute, never inside the repo. Never write review files inside the checkout; keep the repo's own `.gitignore` untouched.

The mechanical steps run as one plain command each, so they need no approval prompt. Build the diff first — put the scratchpad path in the second argument (or leave `''`), and in PR mode append the PR number:
```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh build self-review '' '${user_config.default_branch}' '${user_config.demo_marker}' '${user_config.demo_branch}' '${user_config.ticket_regex}' '${user_config.local_checks}'
```
`build` saves the context to `<Out>/context.env` and prints a **Review context** block — `Top`, `Out`, `Diff`, `Base`, `Head` (PR mode: the fetched PR head ref; local mode: `working tree`), `Report`, the default branch, demo marker, demo branch, ticket regex and local checks — then the scope line and the report header line (`Branch: … · HEAD: … · Tree: …`). Every later `review.sh` step (`gates`, `notes`, `record`) takes **only the printed `Out` path**. Write those values **literally** into every later command (`grep -nE '…' <Diff>`; per file, local mode `git diff <Base> -- <path>`, PR mode `git diff <Base> <Head> -- <path>` and `git show <Head>:<path>`): each Bash call is a fresh shell, and a command that expands a variable cannot be pre-approved.

### Local mode
`build` writes the diff (committed + staged + unstaged, plus untracked files except secret and state files such as `.env*`, keys and `*.tfstate`, whose content is never written to it; `gates` lists their names) and `status.txt`, `commits.txt`, `untracked.txt`, `review.stat`, `behind.txt`, `main-moved.txt` into `Out`. It stops with a message when `origin/<default branch>` is missing: tell the author (fetch, or fix the `default_branch` option) instead of reviewing a partial diff. The diff is what every stage reads. Binary files appear as "Binary files differ": count them, never open them.

Tell the author up front what the review covers (the scope line: N commits, M staged, K unstaged, U untracked) — so they know what `git add -A` would sweep in. Untracked files that are **not** part of the change (scratch notes, `.env*`, exports, review reports, `.claude/.cache/`, Playwright auth state) are a gate finding, not part of the review.

### PR mode
Run `build` with the PR number appended. It writes `pr.json` and `checks.txt` into `Out` and the PR's own changes (three-dot, head fetched as `pull/<N>/head`, so fork PRs work; `gh pr diff` when the remote has no pull refs) into the diff, and prints the report header line from GitHub. Read the PR's code at `Head` (`git diff <Base> <Head> -- <path>`, `git show <Head>:<path>`), never the local working tree.

### Budget
- **Proportional depth.** The gate must not become the slow part. Under ~150 changed lines of code: run the compliance checks, apply only the lenses for the layers actually touched, skip stage 2b unless `bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh sizes '<Out>' '${user_config.max_file_lines}'` flags a file or a hunk adds a branch to a shared flow, no sub-agents, and aim to finish in a few minutes; the report can be short. 150–2,000 lines: full lenses, still in this session. Over ~2,000: delegate as below. A small diff with a long review is a sign the review is padding.
- **Local checks run one at a time**, scoped to the touched packages (`cd <pkg> && <pm> run …`, with the package manager the repo uses). Never launch two heavy commands in parallel shells and never fork agents to run checks; parallel Node processes fight for CPU and both get slower.
- Reading order by risk: routes/endpoints → data access and query builders → connectors/outbound calls → jobs/workers → schema, seeds, contracts → model/view-model code → UI → tests and fixtures → docs. Binaries are counted only.
- Read the diff per file (`git diff <Base> -- <path>`; PR mode `git diff <Base> <Head> -- <path>`), and for any hunk you doubt read the **whole function and its callers** in the working tree (PR mode: `git show <Head>:<path>`). Hunks alone produce lint, not review.
- Over ~2,000 changed lines of code: run stages 2 and 3 as two `reviewer` agents in parallel, one told "stages 2 and 2b only" (`pr-correctness-scalability-review`, then `pr-structure-review`), the other "stage 3 only" (`pr-security-data-review`), each given the `Diff` path (PR mode: also `Base` and `Head`), the resolved policy block, the `SCALE` line and the interchange format (section 7), returning finding blocks. Tell each that the compliance gate has already run lint, typecheck and tests, so it must **not** run them (two parallel heavy checks fight for CPU). Spot-check two CONFIRMED findings from each before accepting.

## 4. Understand before judging

Write one paragraph in your own words: what the change does, how (which layers), why the approach is or is not right. Then list **claims to verify**: from commit messages and the author's description, comments and docstrings ("read once", "only the lease prevents duplicates"), headers ("see otherModule.ts"), UI copy ("Nothing was linked"), runbooks ("grant permission X for test 4"). A performance claim ("2x faster", "no longer times out") is verified only by a measurement that answers the `debug` §6 questions (what limits it, same conditions on both sides, repeatable, the work inside the timed region); without one it is reported as unverified. Every claim is checked in stages 2–3.

## 5. Compliance gate

Output: a table `Rule | Status | Detail`. **Pass** meets policy. **Fail** blocks commit/push. **Note** = the reviewer must know (acceptable, or a product decision to confirm). Detail is concrete: the branch name, the commit count, which checks ran locally and which did not.

### Repo policy (resolved per repo; AGENTS.md/CLAUDE.md win)

The block lives in [references/diff-and-policy.md](references/diff-and-policy.md) §4: ticket format, forbidden paths, customer terms, ratchets, escape hatches, debug leftovers, required tests, forbidden deps, evidence dir, records deletable, local checks, never-stage list, demo branch and marker, and the `SCALE` line. Read it once, fill the *repo* values from `CLAUDE.md`/`AGENTS.md`, and print the resolved block at the top of the report. The *option* values are the ones `build` printed in the Review context (section 3).

### Checks — local mode

- **Mechanical gates first** — run `bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh gates '<Out>'`. It lists demo-only markers in the added lines (excluding `.claude/**`, `CLAUDE.md`, `AGENTS.md`, which name the marker), secret-shaped added lines (values masked), added files that match an ignore rule (force-added), and untracked secret/state files and working artefacts. A marker or a force-added ignored file → **Fail**; a secret → stop for a decision; stray untracked files → "do not stage".
- **Demo branch** — the branch equals the context's demo branch → **Fail** and stop: the demo branch is never reviewed by this gate; `/dimi:poc` keeps it honest and `/dimi:port` brings work to production. Skip when there is none.
- **Base freshness** — commits behind the default branch (`behind.txt` in `Out`); files in `main-moved.txt` that this change also touches (conflict and semantic-drift risk). Behind with overlap → Note "rebase before push".
- **Branch name** carries the ticket regex (skip when it is disabled).
- **Commits so far** — each headline matches `COMMIT_FORMAT` and carries the key. If the working tree is uncommitted, draft the commit message(s) in section 9 and check them against the format.
- **One change per commit** — if the diff holds several separable features (new route + UI + refactor + fixture churn), propose a commit split now, while it is cheap: list files per proposed commit with a headline each.
- **What `git add -A` would sweep in** — go through `untracked.txt` and `status.txt` (and the gates' untracked lists): review reports, `.env*`, scratch scripts, exports, local DB dumps, `.claude/.cache/`, Playwright auth state (`storageState|\.auth/`), IDE files, files over `MAX_FILE_BYTES`, generated files, evidence PNGs for *other* specs. Each is a Fail ("do not stage") or Note.
- **Forbidden paths and ignored files** — nothing under `FORBIDDEN_PATHS`; force-added ignored files come from the gates (the files the reviewed diff adds — in PR mode the PR's, not your working tree's) → Fail.
- **Ratchets only go down** — `git diff --name-only <Base>` (PR mode `<Base> <Head>`) touches no `RATCHET_BASELINES`; `grep -nE '^\+.*(<ESCAPE_HATCHES>)' <Diff>` adds none, or each is listed with its justification.
- **Working notes in code** — `bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh notes '<Out>' '<CUSTOMER_TERMS or empty>'` (the customer terms as one `a|b` regex) lists added comments that carry a ticket key, a customer term or session narrative ("as discussed", "per the review", "step 3", "added for", "for now"); also look for log strings, test names and identifiers that do, commented-out code and placeholder docstrings. Customer/person references → Fail; the rest → Note with the count. Ask the author to run `/dimi:tidy`, or follow `${CLAUDE_PLUGIN_ROOT}/skills/tidy/SKILL.md` §1–4 inline, before committing — a reviewer should never see the scaffolding.
- **Demo-only markers** — the gates' first list (the `<marker>(` shape `poc` writes, in the added lines). Any hit → **Fail**: a POC shortcut is about to reach the default branch. `/dimi:port` is the way across; hard-coded tenants, ids, fixture data or bypassed gates without the marker are the same Fail under the correctness/security checklists.
- **Debug leftovers** — `grep -nE '^\+.*(<DEBUG_LEFTOVERS>)' <Diff>`. `.only` or `debugger` → Fail; new `console.log`/`print` in src → Note unless it is the module's logging convention.
- **Customer names and data** — `grep -inE '<CUSTOMER_TERMS>' <Diff>` and the untracked list. Also judge content: catalogues or mappings "transcribed from a customer workbook", POC ticket ids inside keys or source refs, fixture org names that look real. History is permanent → Fail.
- **Required tests and evidence** — per `REQUIRED_TESTS`: a spec references the new feature; evidence exists and is fresh (the runner's last-run summary mentions the touched specs); a unit test or selfcheck exists and is wired into the test script.
- **Run CI's local equivalents** — from the context's local checks (else discover from `package.json` scripts, `Makefile`, `pyproject`, `.github/workflows`), run what applies to the changed packages: lint, typecheck, unit tests/selfchecks, and the browser specs for touched features (not the whole suite unless asked). Record each as `ran: pass|fail (duration)` or `not run: <why>`. A failing local check is a Fail. Anything CI runs that you could not run (CodeQL, IaC scan) is listed as "will run in CI".
- **Scope hygiene** — binary vs code file counts; evidence re-captured for other specs; unrelated locator tweaks; behaviour changes outside the ticket → Note.
- **Dependencies** — new entries in `package.json`/lockfiles/`pyproject`/`requirements`: one line each on why; `FORBIDDEN_DEPS` grep on added lines.
- **Author's description** — if a PR body draft exists (or the author describes the change), does it say what changed and why, how it was tested, what is deferred with tickets? Missing → Note; section 9 drafts it.

### Checks — PR mode (in addition)

- **PR title** matches `COMMIT_FORMAT`; body present and accurate.
- **Base** is the default branch (or the previous PR in a stack); three-dot diff holds only this ticket's work. Base **or head** equal to the demo branch (when set) → **Fail**: the demo branch never opens or receives PRs; `/dimi:port` brings the work across.
- **Draft state matches the body** — body says "draft"/"do not merge yet" while `isDraft=false` → Note.
- **No self-approval** — `author.login` has no APPROVED review. Name who still needs to approve.
- **CI** — every run check SUCCESS. List SKIPPED jobs and what they imply ("web build skipped by path filter → no browser e2e ran"). Skipped is not passed.
- **Evidence vs claim** — body's testing claims against the test runner's last-run summary, if the repo commits one (N of M specs; local vs CI).

## 6. Verify every finding

- Trace to `path:line` **in the working tree as it is now** (PR mode: at the PR head, `git show <Head>:<path>`), and to the other end of the mechanism (caller, consumer, store path, the data-layer doc that says how the read behaves).
- State as **mechanism → consequence → fix**, two to four sentences a reader who has not opened the code can follow.
- **CONFIRMED** = mechanism traced in code, both ends cited. **PLAUSIBLE** = depends on vendor behaviour, runtime volumes, a lease or config you could not see, or recollection of an external API — name what would confirm it.
- A Blocker or Should fix that is only PLAUSIBLE keeps its severity and names the confirm step; never downgrade to avoid the work.
- Predates the change but is perpetuated, made heavier or made reachable by it → still counts; say so.
- Drop anything you cannot phrase as a concrete consequence. Do not pad.
- **One finding, one place.** The same defect in server and UI is reported once where it should be fixed, with `also_affects`.

Then classify each finding with section 1 and decide the verdict.

## 7. Interchange format (what the checklist skills and sub-agents return)
```
FINDING
id: <branch-or-pr>-<seq>     # stable across re-runs: never renumber; retire ids instead
severity: Blocker | Should fix | Minor
category: correctness | scalability | conventions | maintainability | security | data-handling | usability | accessibility
confidence: CONFIRMED | PLAUSIBLE
title: <the defect, not the symptom>
where: path/to/file.ts:123 [, other/end.ts:456]
mechanism: <what the code does>
consequence: <what happens to a real tenant>
fix: <one clause>
confirm: <PLAUSIBLE only: what would confirm it>
predates: yes|no
also_affects: <optional>
END
```
Then `STRENGTHS:` bullets and `CHECKED_CLEAN:` bullets (category — one-line reason). Stage 2b's ids are `ST-<seq>`.

## 8. Report

Write the report to the context's `Report` path (`<Out>/self-review-<branch as one file-name component, or pr-N>.md`). Publish it as an artifact only if the author asks: it quotes the secret-looking lines and customer terms the gate exists to catch. Structure, exactly:
```
# Self-review: <branch or #N> (TICKET) — <title or draft title>
<repo> · reviewed <date> · local working tree | PR head · gate only, nothing posted
Branch: … · HEAD: … · Tree: …     # the header line `build` printed, verbatim
Scope: N commits · M staged · K unstaged · U untracked · +adds/−dels · F files (B binary)

## Verdict: Not ready | Ready with notes   (Blockers B · Should fix S · Minor M)   # PR mode: Request changes | Approve with comments
<One paragraph: what it does, what is right, what is wrong and why it matters.>

## Findings (K)
1 · Blocker · category · CONFIRMED            [id]
**Title**
`path:line` — mechanism. consequence. fix.

## Compliance gate
| Rule | Status | Detail |

## Local checks run
| Check | Result | Notes |

## Strengths
## Checked, nothing found
```
The verdict line uses one vocabulary per mode: local mode *Not ready* / *Ready with notes*; PR mode *Request changes* (= Not ready) / *Approve with comments* (= Ready with notes). `commit-push-pr` refuses on *Not ready* and *Request changes* alike, and checks the `Branch:` / `Tree:` line against the branch and tree it commits. Strengths and Checked-nothing-found are mandatory: they show coverage and tell the reviewer where not to spend time. List only what you actually checked.

Then record it as the newest report, wherever `Out` is: `bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh record '<Out>'` points the checkout's `LATEST` file (`<top>/../self-review-<repo>/LATEST`) at it, and fails with a message when the report is not written yet.
`commit-push-pr` reads it to refuse pushes over open Blockers; `compound` and `address-review` find the report through it.

**Re-run mode** is keyed on `LATEST`, never on `Out` (a session scratchpad changes every session; the pointer does not). `bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh latest '${user_config.default_branch}'` prints it; if it points at an existing report for this branch/PR (the same file name as the context's `Report`), load its finding ids and re-check each: `Fixed` (cite the commit or hunk), `Open`, `Deferred` (cite the ticket). If a `review-worklist-<same name part>.md` sits beside that report, or the author points at one (`address-review` writes it there, per branch or PR: the reviewer's points in the interchange format, ids `REV-n`), load those too and re-check each the same way. New findings get new ids. Write the new report to `Report`, run `record` again, and lead with the delta.

## 9. Fix loop, commit messages, PR description

Offer to fix. Severity order; one finding per commit with the ticket key; Minors never mixed into behaviour commits. Ask the author to run `/dimi:tidy`, or follow `${CLAUDE_PLUGIN_ROOT}/skills/tidy/SKILL.md` §1–4 inline, before the commits so working notes never reach the reviewer. After fixing, re-run the gate (including local checks) and update the report in re-run mode. Commit or push only when the author says so.

**Bounded.** Blockers and Should-fix findings are fixed; Minors are listed and fixed only when the author picks them, because a reviewer always finds something and fixing all of it adds commits and abstraction nobody asked for. The reviewers report five Minors at most. A re-run looks at what the fixes changed and at the open ids, not at the whole diff again. After two fix rounds, stop and give the author what is still open with the reason, instead of starting a third.

Then draft, ready to paste, by the rules in `${CLAUDE_PLUGIN_ROOT}/skills/prose/SKILL.md`:
- **Commit message(s)** in `COMMIT_FORMAT`, one per proposed commit, body listing the files and the why.
- **PR description**: what changed and why; how it was tested (which local checks ran, which specs, N of M; what CI will add); known limitations and deferred findings with ticket references; product decisions a reviewer should confirm (defaults, visibility choices). Reviewers trust a PR more when the author has already said where the bodies are.

If `commit-push-pr` is available, offer `/dimi:commit-push-pr` with these drafts (the author runs it).

## 10. Compound

The report is not finished until its lessons are captured. End by offering `/dimi:compound` (the author runs it): every Blocker and Should-fix becomes a candidate for a path-scoped rule in `.claude/rules/`, a hook (if it must never happen again) or a skill (if it is a procedure). A finding that reappears on a second branch despite a rule is escalated to a hook. Two minutes here is what makes the next ticket's self-review shorter than this one.

## Appendix A — Stacks (rare)

Order PRs by `baseRefName` (each PR's base is the previous head). Review each against **its own base**, never `main`. Review one PR at a time, writing `<Out>/pr-N.md` before starting the next; for more than two PRs, delegate each PR to a `reviewer` agent with the inputs from section 3 and the interchange format. Prepend a stack overview table (`PR | Ticket | Title | Verdict | Blockers | Should fix | Minor | Size`) and a **Themes across the stack** section: the same data in several places; the same cap or read pattern repeated; one metric defined two ways; a key or model fixed early that later PRs build on; copied plumbing; shipped-ahead tools; the same binaries churned in every PR; a claim repeated in every body. Note files a later PR needs that landed earlier, and references to files that only exist later. Merge strictly in stack order.
