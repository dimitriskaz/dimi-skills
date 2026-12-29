# dimi: what every file is, and why

A plain-language tour of the `dimi` plugin's development-loop half (skills, agents, hooks) and the per-repo starter in `templates/project-claude/`. The agent-engineering half (`harness-reference`, `review-agent`, `harden-mcp`, `client-profile`, `refresh-harness`) is documented in the plugin README. Skills are invoked as `/dimi:<name>`.

---

## The five kinds of thing

Claude Code can be extended in five ways. The bundle uses all five, and the distinction matters because each one runs at a different moment and is good for a different job.

| Kind | What it is | When it runs | Good for |
|---|---|---|---|
| **Skill** | A Markdown file of instructions Claude follows when you invoke it (`/name`) or when the task clearly matches its description | When you ask | A *method*: how to plan, how to review, how to design a tool. Advisory — Claude follows it as well as it follows any instruction. |
| **Hook** | A shell script Claude Code runs automatically at a lifecycle moment (after an edit, before a command, when a turn ends, when a session starts) | Every time, automatically | Things that must happen *every single time with no exceptions*. Deterministic — not up to the model. |
| **Subagent** | A separate Claude with its own context window, tools and model, which does a job and returns a summary | When Claude or you delegate to it | Work whose raw output you don't want in your main conversation (searches, test logs), or work that benefits from fresh eyes (review), or work that can run in parallel. |
| **Rule** | A short Markdown file in `.claude/rules/`, optionally scoped with `paths:` globs | Unscoped: every session. Scoped: only when Claude reads or edits a matching file | *Judgement* Claude should apply in one area of the code (how to read data, how UI states behave). Advisory, like `CLAUDE.md`, but modular and loaded only where relevant. |
| **Permission rule** | An allow/deny pattern for tools and commands in `settings.json` | Every tool call | Fewer "may I?" prompts for safe, repetitive commands; hard blocks for dangerous ones. |

Rule of thumb from the official docs: **if Claude ignores an instruction twice, it shouldn't be an instruction — make it a hook.**

---

## Folder layout

```
plugins/dimi/            (installed as a plugin; same for every repo)
  skills/        38 skills       — development loop, agent building and agent engineering
  agents/        7 agents        — delegates for search, review, design review, verification, specs, parallel work, debugging
  hooks/hooks.json               — registers the 5 hooks
  scripts/                       — 5 hook scripts (gates, context, session notes; configured via plugin options),
                                   review helpers (review.sh: build, gates, notes, record, worklist, latest, sizes), decision-log.sh, report-init.sh, wrapped.py (a year of work as slides and a share card, from local clones or GitHub), wrapped-video.js (those slides as a vertical video, frame by frame, with a preflight and a contact sheet), ui-capture.sh (screen captures and their comparison), ui-lint.sh (deterministic checks on added UI lines), shared lib.sh, state/ (skills' pre-computed state)
templates/project-claude/        (copied into each repo; about that repo)
  .claude/settings.json          — permission allow/deny, enabledPlugins, one Stop hook for cloud sessions
  .claude/hooks/on-stop.sh       — that hook: runs scripts/check.sh in a cloud session, exits at once anywhere else
  scripts/check.sh               — the checks that must pass before a pull request (cloud Stop hook, CI, you)
  REVIEW.md · .github/CODEOWNERS — what a reviewing agent treats as failure; who approves changes to the checks
  .github/workflows/checks.yml   — runs scripts/check.sh on every pull request
  prompt.txt                     — the shape of a task for an unattended cloud session
  .claude/rules/                 — 4 starter files of path-scoped judgement; grows via /dimi:compound
  CLAUDE.md.snippet              — lines to paste into the repo's CLAUDE.md
```

---

## Skills (`plugins/dimi/skills/<name>/SKILL.md`)

One plugin on purpose. The review skills call the agent-engineering ones (`pr-self-review` runs `review-agent` and `harden-mcp` when a diff touches agent or MCP code), most skills share `scripts/`, and one version means one thing to pin. Splitting it into several plugins would turn those calls into optional ones across plugins, which this repository's lint forbids.

Invoke with `/dimi:<name>`. Each is one file.

### `help` — the catalogue
**Purpose:** answer "how do I use dimi" and "is there a skill for X" with the right command.
**What it does:** lists every skill with its command and whether it is manual-only, and tells Claude to name the command instead of improvising the workflow.
**Why it exists:** skills marked `disable-model-invocation: true` (the ones that commit, push or write rules) are left out of the model's skill list, so Claude could not see them and would say dimi had no skill for, say, addressing a colleague's review. `help` is model-invocable, so Claude finds it and, through it, the rest.

### `pr-self-review` — the full gate before you commit or push
**Purpose:** reproduce the review your teammates would do, on your working tree, before they see it.
**What it does:** builds the diff of everything you've changed (committed on the branch, staged, unstaged *and untracked*) against `main`; runs a compliance table (ticket key in branch/commits, forbidden paths, customer names, escape hatches like `as any`, debug leftovers, required tests, what `git add -A` would sweep in); then loads the three checklist skills below as stages 2, 2b and 3; then stage 4, the domain reviews that apply (`review-agent` for agent code, `harden-mcp` for an MCP server, `ui-states-review` for frontend work, `agent-ui-review` for a model-backed screen), folded in with `RA-`/`HM-`/`US-`/`AU-` ids; then grades every finding **Blocker / Should fix / Minor**, each marked **CONFIRMED** (traced in code) or **PLAUSIBLE**; writes a report outside the repo with Strengths and "Checked, nothing found"; and finally drafts your commit message(s) and PR description.
**Why it exists:** in a real team review of a large change, most Blockers fall into the categories this gate checks — duplicates at scale, data that should never be committed, gates bypassed by a second path, headline claims that fail on a real tenant. Running it yourself saves a review round.
**Repo values:** the ticket regex is the plugin option `ticket_regex` (`/plugin` → dimi → **Configure options**); put the rest (forbidden paths, required tests, `SCALE` assumptions) in the repo's `CLAUDE.md`/`AGENTS.md` (or `.claude/rules/`). The **Repo policy** block is resolved from both at run time. Never edit the plugin's copy.

### `pr-correctness-scalability-review` — stage 2, usable alone
**Purpose:** find the bugs linters can't: logic that is wrong at real scale, or in the second run, or under failure.
**What it does:** eleven "lenses" applied to the diff — pairs that must agree (trim on lookup vs store), *run it twice* (idempotency, retry, concurrency), every constant is a cliff (what happens past a cap?), real scale (reads that grow with history), failure modes (unread vs empty), claims vs code, hard-coded/copied/shipped-ahead, data semantics, what the tests prove, frontend specifics.
**Why it exists:** these were the categories of the Blockers in the review — duplicates past a cap, untrimmed ids, whole-tenant reads in the browser.

### `pr-structure-review` — stage 2b, usable alone
**Purpose:** the question the other stages never ask: did this change make the code harder to change next time. **What it does:** first asks whether a reframing (a different state model, extending an existing abstraction, a default flow with fewer exceptions) would make most of the change unnecessary; then six lenses: branching bolted onto unrelated flows and one-off modes, logic in the wrong layer or a copy of a canonical helper, wrappers and casts that hide the invariant, files crossing `max_file_lines` (a plugin option, 1000 by default; `review.sh sizes` prints lines before and after for every file in the diff and marks the ones that crossed or grew past it) and functions mixing jobs, sequential async and non-atomic updates, hidden state a reader must hold. Few high-conviction findings, no style taste; the remedy that deletes is preferred. **Why it exists:** the self-review checked correctness, scale, security and states and never whether the code got uglier; that is the review a senior colleague gives last and remembers longest.

### `pr-security-data-review` — stage 3, usable alone
**Purpose:** security and data-handling for a multi-tenant product.
**What it does:** threat-models the diff first (new routes, new data flows, new outbound calls, new agent tools), then checks tenant isolation, authorization and gate bypass via alternate paths, server-side validation, injection (SQL/query DSL/CSV/XSS/prompt), SSRF, secrets and env flags, PII minimisation, customer data in the repo, unsafe defaults, dependencies. Secrets are checked first, including untracked files. It must end with a "checked, nothing found" list so you can see coverage.

### `plan-from-ticket` — before you write code
**Purpose:** answer the reviewer's questions *before* implementing, when changing the answer is free.
**What it does:** restates the problem and acceptance criteria; maps where the change lands and which existing code is canonical; forces written decisions on identity keys, idempotency, scale, failure modes, where settings live, security and reuse; lists the tests that would fail without the change; breaks the work into one-commit steps; lists follow-ups. Writes a two-page plan outside the repo.
**Why it exists:** most of the review's findings were design decisions, not typos. This is the review skills run forward.

### `ui-design` — while building a screen
**Purpose:** decide how a screen looks on purpose instead of by default.
**What it does:** `scripts/state/ui-surface.sh` lists what the repo already has (framework, component, icon, motion, 3D and shader libraries, fonts, token files and how far the code strays from them, dark mode, shared components, message catalogues, accessibility tooling, design documents). With a design system in place the job is fit: its components, tokens and density, nothing added beside them. With none, the skill writes a short direction (type first, colour roles, density, shape, one distinctive decision) and a token sheet before any component. Then hierarchy (one primary action, rank everything, group by space), every control's visual states, colour and dark mode, motion, a check for defaults nobody chose, and proof in a browser at three widths and both themes. `references/tokens.css` is a starter sheet in three tiers and `references/tokens.check.mjs` renders a sheet in light and dark and fails any pair under its contrast floor; `references/foundations.md` holds the published numbers with their sources, and `references/modern.md` is the default direction where no system exists: a current product look written as checkable decisions.
**Why it exists:** the plugin reviewed how a screen behaves and nothing covered how it looks, so screens were built on whatever the component library shipped.

### `ui-states-review` — before committing UI
**Purpose:** check every state a screen can be in, not just the happy path.
**What it does:** a state matrix per data source (loading, empty, **unread**, partial, truncated, stale, permission denied, large) and an action matrix (partial success, retryable vs permanent failure, stale-version 409), plus forms (pickers not free text), data truthfulness (labels mean what they count; thresholds shown are those of the run), design tokens, keyboard models, and the Playwright specs those states need.
**Why it exists:** several review findings were "failed read shown as 'none exist'" or "Reject says nothing was linked after links were written". A full accessibility audit (`accessibility-audit`), the wording (`ux-copy`) and a critique of the design (`ui-critique`) are separate skills; this one names them as follow-ups when a screen needs them.

### `ui-critique` — a designer's review of a screen
**Purpose:** say whether a screen works for the person using it, with reasons, before it ships.
**What it does:** fixes the goal first (who, the task, the stage of the work), then runs passes in the order that finds expensive problems first: a five-second look, a walk through the task asking the four cognitive-walkthrough questions at each step, the ten usability heuristics, visual structure (hierarchy, grouping, alignment, type, colour, density, consistency with the product's own components), interaction (forms, tables, navigation, dialogs, feedback, efficiency for frequent users) and a check for deceptive patterns. Findings are ranked by how often they bite, what they cost and whether they persist; each states what was observed, what it costs the user and one change. It says what works, and lists separately the questions only a test with users can answer. `references/heuristics.md` carries the principles, the evidence and the laws on deceptive design, with sources.
**Why it exists:** feedback like "the spacing feels off" cannot be acted on; a finding tied to the task can.

### `ux-copy` — the words on the screen
**Purpose:** interface text that tells a person what happened, what to do next and what a control will do.
**What it does:** reads the message catalogue, glossary and neighbouring strings first and records the product's own conventions; writes or reviews by element (buttons, links, labels, hints, validation, errors, empty states, confirmations, toasts, loading text, permission messages); separates error messages by cause (the person can fix it, a retry may work, a retry will not, unknown); covers the text around AI features (disclosure, expectations, naming the work, confirmation before an action); and applies the rules that keep text translatable and readable by a screen reader. Writing returns strings ready to paste with options where a choice is real; `--review` returns findings with the replacement text. `references/patterns.md` has the templates, examples and what the major style guides say.
**Why it exists:** "Something went wrong" and "Are you sure?" were getting through review because nothing owned the words.

### `accessibility-audit` — the full accessibility audit
**Purpose:** find who a screen locks out, against WCAG 2.2 A and AA or the standard the client profile names.
**What it does:** an automated scan of each sampled screen in each state (dialog open, error shown), then the manual pass tools cannot do: keyboard and focus, names, roles and states read from the accessibility tree, contrast in every state, zoom, reflow and text spacing, forms and errors, status messages and timing, pointer targets and drag alternatives, consistency across pages. Severity is by who is blocked, reported beside the WCAG level; one defect in a shared component is one finding. It never says "conforms": the screen-reader task is listed as a step for a person. `references/wcag.md` lists every A and AA criterion with what a tool can check, the ARIA keyboard models, tool versions and the dated legal facts; `references/accessibility.spec.ts` is a Playwright spec run against a page built to fail and a page built to pass.
**Why it exists:** `ui-states-review` carried a quick keyboard pass and pointed elsewhere for the audit; a client bound by an accessibility standard needs the audit itself.

### `design-pass` — review and fix one built screen, with proof
**Purpose:** "implementation complete" from the agent that built a screen says nothing about whether the screen is good. This runs the review, makes the fixes and proves them.
**What it does:** settles a contract first (one screen or one flow of at most three screens, the goal, where it runs, how fixes are kept apart from the author's own work, and the done check, which is never relaxed later). Takes a baseline with `scripts/ui-capture.sh shot`: full-page captures at 375, 768 and 1280 px in light and dark with page height, horizontal overflow, console errors and failed requests per capture, plus one or two control screens that share components, plus the repo's checks. Hands the review to the `design-reviewer` agent, which has not seen how the screen was built and applies `ui-critique`, `ui-states-review`, `ux-copy` and `accessibility-audit`. Shows the triage and waits for a yes: Blocker and Should-fix findings inside the scope are fixed; Minor ones, product decisions, questions for a user test, shared-component changes, untested behaviour changes and rewrites are listed with their reason. Fixes fit the existing design system, go to the cause, stay small and put a test in front of any behaviour change. Verification captures again, runs `ui-capture.sh compare` (the share of pixels that differ per width and theme, with a diff image) on the screen and on every control, and gives a new `design-reviewer` the findings to verify. Two rounds at most; a finding that survives both is reported open. The report marks each line of the definition of done verified with evidence, not verified with the reason, or not applicable. `--review-only` stops after the review.
**Why it exists:** four skills could say what was wrong with a screen and none took the findings, changed the code and checked the result. It is bounded on purpose: pointed at a whole application the same loop would produce a diff nobody can review and restyle screens no ticket touched.

### `model-routing` — effort and model routing (background)
**Purpose:** quality and cost from the same source: what the work is built on. A model's judgement is the most expensive and least repeatable way to get something right, so it is used last and used well.
**What it does:** orders where trust comes from: code that makes the mistake impossible, deterministic checks, verification, prose, a person reading the diff. When something goes wrong twice the fix moves up that list, never into another sentence in a skill. A ladder runs before any step: does it need to run, is the answer already known, can a script or a check decide it, can the cheapest capable model do it, is it building to a clear instruction, and only then the strongest model. Three tiers are named by role (judge, builder, runner), never by version. Verification is where the budget belongs; validation, data-loss handling, security and accessibility are never cut; the checker is at least as strong as the maker; every run ends with what was skipped. When a model is not available the work continues on the next one in the family, then the same tier at another provider, and says so. `references/models.md` maps the tiers to Anthropic, OpenAI and Google models with an as-of date.
**Why it exists:** an earlier version of this plugin appended a cost note to every skill, which made every skill longer and decided nothing. Cost and quality both come from doing only what the task needs, on top of checks that hold without being remembered.

### Checks the plugin ships (`plugins/dimi/scripts/`)
**`ui-lint.sh <diff file>` or `--tree`:** deterministic rules on the lines a change adds to user-interface files. Errors (exit 1): a colour literal outside the token files, a removed focus indicator, a click handler on a non-control, a positive tabindex, a message with no content, "click here". Review candidates: images without alt, unnamed confirmations, hand-built plurals, placeholders, ARIA roles, hidden regions, motion, canvas and WebGL rendering, see-through surfaces, off-scale spacing. Each line is `level rule path:line message`, and the message names the fix. The design skills run it instead of carrying lists of greps, and `pr-self-review` runs it in the compliance gate. `tools/test-ui-lint.sh` (this repository only, not shipped) tests every rule; a new or changed rule comes with a case there.
**`tools/repo-lint.py`** (this repository only, not shipped): enforces the plugin's own conventions, which used to be prose in `CLAUDE.md`: skill names, length and description limit, the help catalogue, injections, paths, links, references to other plugins' skills, "as of" notes and their refresh area, agent isolation, the model tier of agents that give a verdict, the changelog entry, skill and agent counts, session links.
**`plugins/dimi/AGENTS.md`:** the principles in compact form for tools that read a rules file instead of loading skills.

### `agent-ui-review` — before committing a chat or agent screen
**Purpose:** a screen with a model behind it has states `ui-states-review` does not know: an answer half written when the connection drops, a tool call forty seconds in, a proposal waiting for approval, a budget that ran out, a source that was never read.
**What it does:** an inventory of the conversation surface (transport and its event types, steps shown and hidden, approval points, limits, sources, actions and what can be undone); a stream-state table (connecting, streaming, stalled, stopped by the user, disconnected mid-answer, error after partial output, regenerated, reload mid-run) and a tool-call table; the approval-gate checks that keep the backend rule "writes are human-accepted proposals" honest on screen (the exact action shown, accept bound to that call, reject with a reason, no accidental accept, expiry as a state); each limit (step cap, budget, context compaction, rate limit, model or tool fallback) as a named state rather than an error; provenance (failed retrieval is not "no results", citations resolve, no invented confidence); rendering rules (model output is content, never markup; links and images from untrusted output are not auto-rendered); the audit trail and undo; input hygiene; a keyboard and live-region pass; and the mocked-stream specs that pin all of it.
**Why it exists:** the agent half of the plugin reviewed budgets, approvals and egress in the backend (`review-agent` A, B and D) and nothing reviewed the screen where those controls are kept or lost. `pr-self-review` calls it when a diff touches a stream consumer, tool-call renderer or approval dialog, and folds its findings in prefixed `AU-`.

### `tidy` — remove the scaffolding before anyone else sees it
**Purpose:** while working, Claude leaves itself breadcrumbs — `// added for PROJ-123`, `# per the customer's workbook`, `// step 3 of the plan`, a docstring that restates the signature, commented-out code "in case". Useful during the ticket, wrong at handover.
**What it does:** inventories every comment, docstring, log string, test name, identifier and scratch file the change added; classifies each as keep (explains *why*), rewrite (a why buried in narrative), delete (narrative, what-comment, commented-out code, debug, placeholder docstring), resolve (TODO → ticket or PR Deferred section), rename (ticket/customer in an identifier or test name) or untrack (plan/handoff files in the tree); applies the edits; then proves the diff is comment-only and the touched checks still pass.
**Why it exists:** ticket and customer context belong in the commit message and PR, not in code; a reviewer should never see the session. The source rule lives in `repo-hygiene.md`, the gate line in `pr-self-review`, the refusal in `commit-push-pr` — this is the fixer.

### `agent-tool-design` — when adding a tool a model can call
**Purpose:** get the *contract* right for anything your in-app assistant (or an MCP server) exposes.
**What it does:** description written for the model, strict input schema with no tenant/actor fields, bounded outputs with a truncation flag and PII projected out, structured error envelopes, reads tenant-scoped from claims, **writes as proposals** a human accepts, injection posture, per-tool tests and evals, and the rule that no tool ships without a consumer.
**Why it exists:** the review flagged tools shipped ahead of any consumer, one of which could return personal data.

### `agent-bootstrap` — when starting an agent project
**Purpose:** choose a framework on criteria and scaffold the things that are painful to add later.
**What it does:** first rule: fetch *current* docs (Context7 / web) before writing code — frameworks change faster than model training data. Then a short requirements interview, a scored framework choice (Claude Agent SDK, OpenAI Agents SDK, LangGraph, Pydantic AI, Google ADK, Vercel AI SDK, Mastra, or none), a scaffold with caps, tracing, human-in-the-loop, evals and tests from day one, and an ADR recording the docs consulted.

### `compound` — after a PR, make the lesson permanent
**Purpose:** the fourth step of Plan → Work → Assess → **Compound**. Planning and assessing exist already; this writes what was learned where Claude reads it next time.
**What it does:** collects the self-review findings, PR review comments, the corrections you made this session, and plan-vs-reality deviations; triages each into exactly one bucket — drop (one-off), **rule** (judgement → `.claude/rules/<topic>.md`, path-scoped), **hook** (must never happen again), **skill** (a procedure), or **repo fact** (`CLAUDE.md`); merges into existing rule files rather than adding siblings; prunes rules Claude already follows; escalates anything violated on two branches to a hook.
**Why it exists:** review findings cluster. The same handful of themes recur across a team's PRs until something writes them down where Claude reads them. Compounding is what stops a reviewer finding the same things next quarter. Manual-only (`disable-model-invocation`) so rules only change when you decide.

### `commit-push-pr` — the end-of-work command
**Purpose:** the thing you'll run most. Commit in the ticket format with explicit paths, push, open or update a draft PR.
**What it does:** pre-computes branch, status, ahead/behind, untracked files, demo markers and existing PR with one call to `scripts/state/commit-push-pr.sh` (no turn spent asking); refuses on the default/protected branch or the demo branch, on demo-marker hits, if behind `main` with overlaps, if a secret-looking string is in the diff, or if the latest self-review (which must be for this branch, its tree unchanged since, else a warning) has open Blockers; asks which untracked files to include; runs lint/typecheck; proposes the commit split and waits for a yes; pushes without force; creates or updates the PR with a body drafted from the diff and the self-review handover note. Never approves, comments or merges.
**Why it exists:** Claude Code's creator reports running his equivalent dozens of times a day; it removes the most repetitive prompt of the day and guarantees the hygiene rules on every commit.

### `address-review` — work through a reviewer's comments
**Purpose:** the step between the review arriving and the next round. Paste the comments, attach the report, or give a PR number (comments are then fetched read-only with `gh`); nothing is posted.
**What it does:** builds a worklist (one row per distinct point, duplicates merged); **verifies each claim against the code before changing anything** — Confirmed / Partly / Disagree / Unclear with evidence; groups confirmed items by root cause; proposes dispositions (fix now / push back / answer / defer / ask) and confirms the contested ones with you; fixes one root cause per commit with the test that would fail without it; re-runs `pr-self-review` to show every item `Fixed` and nothing new broken; writes reply text per comment plus a summary for you to paste; ends by offering `/dimi:compound`.
**Why it exists:** reviewers are colleagues, not oracles — good reviewers mark their own uncertain findings as plausible rather than confirmed. Fixing everything blindly is as wrong as ignoring it. And the reviewer's comments are the richest input `/dimi:compound` will ever get.

---

## Rules (`templates/project-claude/.claude/rules/*.md` → the repo's `.claude/rules/`)

Short files of judgement. `repo-hygiene.md` has no `paths:` and loads every session (keep it tiny). The other three load only when Claude touches a matching file:

| File | Loads when editing | Carries |
|---|---|---|
| `data-reads.md` | `services/**/*.{ts,py}`, `packages/**/*.ts` | history reads, caps, identity keys, run-it-twice, serial awaits, NULL logic, prefix matching, verify-must-fail, where thresholds live |
| `ui-states.md` | `apps/**/*.{tsx,ts}` | unread ≠ empty, partial success, permanent vs retryable errors, values of the run, labels mean what they count, pickers, tokens, blocks |
| `connectors.md` | `services/**/connectors/**`, `services/**/integrations/**` | read-only allowlists, SSRF, partial lists refused, PII projection, secrets, retry granularity, timeouts, runbook permissions |

All seeded from the review's recurring findings. Every `.md` in the directory is loaded, so nothing but rules goes there. Budgets: unscoped total under ~60 lines, each scoped file under ~30. `/dimi:compound` is the intended way to grow them; `/doctor` proposes cuts.

### `grill-me` — pressure-test the plan in conversation
**Purpose:** the interview version of `plan-from-ticket`: one question at a time, depth-first, with a recommended answer each time, until every decision the build depends on is made. Looks in the repo before asking. **Why:** the official guide's "have Claude interview you, then write the spec"; the team's "two Claudes: one plans, one reviews as a staff engineer".

### `debug` — root cause, with a log
**Purpose:** replace "try things" with a loop that knows where it is. Capture (with a done check) → reproduce as a failing test → baseline (first run the tests) → isolate at boundaries → one hypothesis at a time with the prediction written first → fix the cause → prove the regression test fails with the fix reverted → remove the probes; a performance number is checked (what limits it, same conditions on both sides, repeatable in alternating runs, no errors shortening the fast run, the work inside the timed region, end to end) before it is reported, else it is inconclusive. **Stop rule:** two killed hypotheses → step back and re-plan. **Why:** "correcting over and over" is the drift pattern; symptom fixes (catch-and-continue, widened types, escape hatches) are `pr-self-review` findings anyway. The `debugger` agent runs the same loop in its own context.

### `decision-log` — a trail for runs nobody watches
**Purpose:** make a cloud session, a `/loop` or an overnight run auditable from its evidence rather than its transcript. **What it does:** before the run, a contract at the top of the log (the goal; a done check that can pass or fail, never a duration, and never relaxed to declare victory; the permissions already answered; the escape hatch); during the run, `scripts/decision-log.sh add` appends one TSV row per fork, verified unit, pivot, revert, blocker or fixed gate (time, phase, decision, why, an evidence pointer, result), tabs and formulas neutralised, append-only with superseding rows for corrections; after it, `read` checks every row against what happened and summarises leading with what needs the person's attention, then the done check. The file lives under `.claude/.cache/decisions/` at the repository top and the session banner names it; `commit` copies it into the repo only when a reviewer needs the trail. `debug`, `port` and the `implementer` agent now write a done check up front for the same reason. **Why:** the session-end note is one line; a long run needs a trail a person can spot-check in five minutes.

### `cloud-ready` — is this repository set up for sessions nobody watches
**Purpose:** before a task is handed to a cloud session or a Project thread, find what would let a wrong command or a bad change through while nobody looks. **What it does:** `scripts/state/cloud-ready.sh` reports, read-only, what the repository has for ten points (rules counted, never printed; ignored files named, never opened; from your own settings only whether a key exists); the skill judges what a script cannot (does each instruction say something the code cannot show, which commands here cannot be undone, do the checks run from a fresh clone), asks what it cannot find, and names the three riskiest gaps. `fix` mode works on a new branch, one change at a time with its reason and diff, copying missing starters from `templates/project-claude/` and adding deny rules last. It ends with what only you can do: GitHub branch rules, your own settings, the cloud environment. Setting names live in a dated reference file. **Manual-only.**

### `agent-evals` — make prompt changes measurable
**Purpose:** golden tasks with expected tool sequences and outcomes; deterministic assertions first, a calibrated rubric judge only for what cannot be asserted; 3–5 trials with a tolerance (expressed in trials) against a committed baseline; replay mode (recorded fixtures and transcripts, no model call) as the CI regression gate, semi-live mode by hand, live mode behind a flag and a spend budget; injection fixtures paired with a non-injected twin. **Why:** `review-agent`'s rubric demands evals; nothing else in the toolkit built them.

### `walkthrough` — explain a flow so someone can follow it
**Purpose:** a linear document in the order the data moves: entry → steps with `path:line` → result; the data on the way through; invariants and the *why* behind decisions; where people trip; boundaries; how to change it safely; optional Mermaid diagram. Audience-tuned (newcomer / reviewer / client). Every claim verified by reading or marked unverified. **Why:** onboarding onto client repos; briefing teammates; the "linear walkthroughs" pattern.

### `release-notes` — public product documentation and release notes
**Purpose:** the documentation customers read on a public docs site, generated from the running app and regenerated each release so it never drifts. **What it does:** reads the repo (`scripts/state/release-notes.sh`: last tag, docs framework and its published root, Playwright and sign-in setup, e2e specs, locale files); writes task pages per module and feature (verb titles, before you begin, numbered one-action steps with UI labels in bold exactly as on screen, the result, related links), concept pages, getting started, roles and permissions, settings, limits, troubleshooting built from the product's own messages, a glossary, and public release notes per version, to the standard in `references/style.md` with templates and per-framework callout and navigation syntax in `references/pages.md`; plans one scene per screenshot in `tools/docs-capture/scenes.json` (self-contained, per role, clipped, the acted-on control outlined, personal data masked, dev and environment chrome removed) and captures them with tested files that `docs-init.sh` copies in (their own Playwright config, the repo's server and sign-in reused, host allowlist, demo-tenant check); looks at every image; and runs `docs-check.sh`, a gate that fails the published folder on any source path, PR or ticket number, commit hash, local or preview host, test id, working marker, internal file, missing image or alt text. Each release run also builds a Word release document to send customers, about the feature the release (or the ticket key given) delivers, with everything else in an appendix (`scripts/release-doc.sh`: pandoc, the company template named by the `release_doc_template` option or the plugin's neutral one, screenshots at their on-screen size with a border, the same gate, page previews when LibreOffice is installed), written outside the repository. The trail from each public sentence back to its PR lives in `tools/docs-capture/releases/<version>-trace.md`, outside the published folder. `--docs` covers the whole product; `--audience internal` writes a team changelog instead. **Why:** release notes with PR numbers and a screenshots folder next to its capture plan are an internal changelog, not documentation a customer can be sent.

### `report` — one page someone can read, send and keep
**Purpose:** a self-contained HTML report about a ticket, a codebase, a review, an investigation or a release, shaped for its reader (reviewer, newcomer, client, stakeholder): verdict and the one thing to do first, then what changed (commits, files with change bars scaled to the largest), how it works (the path with `path:line`, a diagram, one code excerpt), how it was tested (every check with its command and result, screenshots with captions saying what they prove), findings with a severity filter, risks and follow-ups with owners, a collapsed appendix. Facts come from `scripts/state/report.sh` (commits, files, lines, languages, churn hotspots, the latest self-review report) and from reading the code through the `explore` agent; nothing is recalled. The template in `references/template.html` is a complete example report with every component in use, tested at desktop and phone width in light and dark, readable offline (fonts fall back, the optional Mermaid block stays as source) and printable to PDF. A client report keeps file paths out of the body and honours the client profile. Written outside the repo; the author copies it into docs if wanted. **Why:** the walkthrough and the self-review are Markdown for the people in the loop; the people outside it (a client, a lead, a new teammate) need one page that answers the question on its own and looks like someone cared.

### `build-report` — a dashboard or report feature in the codebase's own stack
**Purpose:** build reporting inside the product the way a reviewer would accept it. `scripts/state/build-report.sh` lists what the repo already has (chart, table, component and date libraries from the manifests, the data layer, scheduler and mail, existing metric and report code, rollups and views, tokens, shared blocks, tenant and permission helpers, the `SCALE` line, test runners, fixtures) so nothing is added twice. Then: the question list (who asks, what they decide, how often) before any widget; the surface chosen from it (a screen in the app, a scheduled job that delivers CSV, XLSX, PDF or email, a dashboard-as-code definition for the BI tool the repo provisions, or an exploratory notebook that never becomes a route); one metric registry with a definition per metric (numerator, denominator, window and time zone, exclusions, source, freshness, when partial) and fixture tests with known answers; the data path designed against the `SCALE` line (rollups at collect time, bounded indexed queries with the plan in the PR body, caps that mark numbers partial, freshness shown, tenant scoping on every read, idempotent rollup jobs with backfill); the dashboard's role (strategic, analytical, operational) and what the overview will not answer; the screen with a KPI that carries its comparison and trend, scan path and restrained colour, chart-by-question, a table alternative per chart, every widget state (loading, empty, unread, partial, stale, denied, open period) and, for live screens, the operational status model (freshness, severity, owner, next action, suppression with an audit trail); filters in the URL and exports streamed from the registry; a `--critique` mode that judges an existing dashboard as a decision instrument; the tests that fail without the change; and the normal loop (`plan-from-ticket` → build → `ui-states-review` → `tidy` → `pr-self-review` → `commit-push-pr`). `references/metrics.md` holds the definition template, the chart table, the state table, the data-path patterns and the list of things reviewers reject. **Why:** dashboards are where tenant filters get forgotten, where the page and the export disagree on a number, and where a failed request renders as zero; the rules already name each of these, and this skill builds so they do not happen.

### `wrapped` — a year of work as a recap people tap through
**Recommended run:** `/dimi:wrapped --github --year <year> --video --generated-backgrounds`. **Purpose:** a personal or team recap that is true, for the end of a year, a quarter or a project. **What it does:** `scripts/wrapped.py --list-authors` shows who committed in the chosen repositories, so the author filter is picked from facts (solo repositories count everyone but bots; an agent that commits under its own name is included on request; in shared repositories only the author's identities count). The script then counts commits, active days, the longest streak, the busiest month, weekday, hour and day, commits per repository and the share written with an AI agent (commit author or `Co-authored-by`), and reads the Claude Code transcripts on the machine for prompts, sessions and tool calls (structure only, and only what is still on disk, which the slide says). It writes one self-contained HTML file (full-screen slides in a bold year-in-review style: a palette per slide, glass panels, sparkles, numbers that count up, auto-advance; tap or arrow keys; prints one slide per page), a 1080x1920 card with a save-as-PNG button, and the numbers as JSON; no network, no fonts to load. `scripts/wrapped-video.js` turns the page into a 1080x1920 video on request, rendering each frame at its exact time through the page's own frame-exact mode and encoding with ffmpeg (it needs node with Playwright and ffmpeg, and says so when one is missing). The default look can be replaced by the author's own design system through a theme file (`--theme`, documented in the skill's `references/theme.md`), which the page, the card and the video all follow. On request, and only with a video generator connected, short generated clips can play behind the slides (`--background-prompts`, `--backgrounds`): the generator draws text-free moving shapes in the palette colours after the author has seen the cost, and the script still draws every word and number. For work that is not cloned on the machine, `--github [owner | owner/repo]` counts through the GitHub CLI the author is signed in to (commit metadata only, default branches, UTC days, no hour-based figures). Each repository can appear under a display name or as "Project N" through a small projects file the skill writes from the author's answers (`--projects`). `wrapped-video.js --check` confirms the video tools are present before anything is paid for, and `--contact-sheet` gives one settled frame per slide to read. Lines only the author knows (what shipped) are asked for, never inferred. Every figure is printed with how it was counted and re-checked against `git log` before the hand-over; repository names can be replaced with "Project 1", "Project 2".

### `poc` — keep the demo branch alive and honest
**Purpose:** a demo branch is allowed shortcuts; it is not allowed to lose track of them. `init` sets the branch, marker and ledger; `mark` tags each shortcut `DEMO-ONLY(<feature>): <why>` and registers it; `push` commits and pushes straight to the shared demo branch behind a light gate (on the demo branch, secrets, customer data, unmarked shortcuts, ledger rows); `sync` merges the default branch in (never rebase, never force) resolving conflicts by the ledger and commits the ledger update; `ledger <feature> <status> [--pr n]` sets one row; `status` reports demo-only / owed / in-review / ported / drifted and lists drift (the author records it with `ledger <feature> drifted`; `sync` treats `drifted` like `ported`). Every subcommand except `status` refuses to run off the demo branch. **Why:** the FDE pattern — build fast on a demo branch, then productionise — fails when nobody knows which shortcuts are which.

### `port` — demo → production, deliberately
**Purpose:** compute the real feature delta (`git log --cherry-mark` removes what is already upstream by patch-id; hunks identical to your open PRs are excluded), build a throwaway **integration worktree** of main plus your unmerged PRs so the port is written against what will exist, classify every POC hunk as **reuse / rewrite / drop** against the house rules (expect mostly rewrite), choose the base — main, or stacked one level on the PR it depends on — then build through `plan-from-ticket` → `tidy` → `pr-self-review` → `commit-push-pr` and hand the author `/dimi:poc ledger <feature> in-review --pr <n>` for the demo worktree (the row becomes `ported` once the PR merges). The demo branch is only ever read. **Why:** cherry-picking a POC ports its shortcuts and its stale assumptions; this makes the POC the spec, not the code.

---

## Hooks (`plugins/dimi/scripts/*.sh`, registered in `hooks/hooks.json`)

All five read JSON with `jq`, falling back to `python3` and then `node` (with none of them they exit quietly and the session banner says so). Configure them once per repo in `/plugin` → dimi → **Configure options**; the scripts read those as `CLAUDE_PLUGIN_OPTION_*`, fall back to `STOP_*`/`GUARD_*` env vars, then to defaults.

### `format-file.sh` — runs after every file edit
**Moment:** `PostToolUse` on `Edit|Write`.
**Does:** prettier on the touched file (TS/JS/JSON/CSS/MD/YAML) when the repo has a prettier config or local install, `eslint --fix` on TS/JS (option `eslint_fix_on_edit`), `ruff format` + `ruff check --fix` on Python when a `ruff.toml`, `.ruff.toml` or `pyproject.toml` with `[tool.ruff]` covers the file. It never blocks, since the edit has already happened, and it swallows tool errors. One case speaks up: when ESLint still reports errors in the file after `--fix`, it exits 2, which shows those errors to Claude while it is still on that file (a broken ESLint config or a timeout stays silent). JavaScript lint is not part of the Stop gate, so this is where it is enforced.
**Why:** formatting and auto-fixable lint should never be what turns CI red.
**Tune:** set the plugin option `eslint_fix_on_edit` to `0` if your eslint is slow (env `HOOK_ESLINT_FIX=0` outside a plugin install).

### `stop-check.sh` — runs when Claude thinks it's finished
**Moment:** `Stop` (every time Claude ends a turn).
**Does:** if anything changed vs `main`: greps the lines the branch added for debug leftovers (`.only(`, `fit(`, `debugger`, `breakpoint()`, `DBG-` probe lines); runs the `typecheck` script **only for the packages whose `.ts` files changed, one at a time, under a time budget** (default 150 s — past it, it asks Claude once to run it scoped and then skips that package for the rest of the branch); runs your Python lint if any `.py` changed. On failure it exits 2 with the reason — Claude is **not allowed to stop** and must fix it. On pass it caches a signature of the tree so it doesn't re-run until something changes.
**Why:** this is the deterministic floor under "the fix loop". The failure arrives while Claude still has the context to fix it, not after push.
**Safety:** it blocks once in a turn. At the next stop (`stop_hook_active`) it runs the checks once more and lets Claude stop either way, so it cannot loop forever; if something still fails, you get a line naming it ("still failing after one retry") instead of silence. When it blocks it also prints one line on stdout: with stdout empty and stderr saying "No such file", which compilers and linters print, Claude Code takes the hook to be missing and lets Claude stop.
**Options:** typecheck script name, whole-repo fallback (ideally incremental `tsc -b`), budget seconds, Python lint command and path regex, default branch.

### `guard-bash.sh` — runs before every shell command
**Moment:** `PreToolUse` on `Bash`.
**Does:** blocks (exit 2 with reason) force pushes (`-f`, `--force`, `--force-with-lease`, `+refspec`), pushes to or deletes of protected branches in every spelling (`git push`, `git push origin`, `git push origin HEAD`/`@`, `--repo=`, `--all`/`--mirror`), `git -C <relative or hidden path>`/`--git-dir`/`--work-tree` with any guarded subcommand (an absolute `git -C /path`, as the `implementer` agent uses in its worktree, is checked as if run there), `--no-verify`/`-n`, sweeping staging (`git add -A|-u|.|./|:/|*`, `git stage`, `git commit -a`), `git commit` messages without the ticket key (`-m`, and `-F`/`--file` by reading the file or the heredoc), `git rebase`/`git pull --rebase` on the configured demo branch, staging a file that must never be committed (`.env*` except the `.env.example` templates, key and credential files, `*.tfstate`, Playwright auth state, `.claude/.cache/`, agent worktrees) and `git add -f` (it exists to add ignored files). It also refuses commands that would lose uncommitted work, judged against the tree as it is so a clean tree is never blocked: `git reset --hard` with changes pending, `git checkout -- <path>`/`git checkout .`/`git restore <path>` when those paths carry unsaved edits, `git clean -f` when its dry run would delete something, `git stash drop`/`clear`, `git branch -D` of a branch not merged into HEAD or the default branch (and any delete of a protected branch), `rm` of a tracked file with unsaved edits and `rm -r` of a folder holding untracked files (an ignored artefact folder such as `test-results/` passes). A literal `cd <dir>` earlier in the command moves these checks there. Quoted text that mentions these commands is ignored. A target hidden in a variable, `xargs` or `eval` is not seen: the guard is a seatbelt, not a security boundary. Everything else passes.
**Why:** the review's "unrelated evidence PNG churn" and "customer data committed" findings are what `git add -A` does. Cheap to prevent, expensive to undo.
**Options:** ticket regex (`none` disables), protected branches (names or shell globs, pipe-separated, e.g. `main|release/*`; the default branch is always included), default branch, demo branch, `guard_working_tree` (`0` turns off the lost-work group only).

### `session-context.sh` — runs when a session starts, resumes, or compacts
**Moment:** `SessionStart` with source `startup | resume | clear | compact | fork`.
**Does:** prints a short block into Claude's context: branch, ticket key, commits behind `main`, changed files, your local check commands, the three house rules, and (after compaction) a reminder to re-read the plan.
**Why:** `/clear` and compaction are the main defence against context drift, but they cost re-orientation. This makes them nearly free, without bloating `CLAUDE.md`.
**Options:** local checks line (display only), ticket regex, default branch. Also announces `.claude/fde-client-profile.md` when present.

---

### `session-end-note.sh` — runs when a session ends
**Moment:** `SessionEnd` (any reason: `/clear`, exit, logout).
**Does:** appends one line — time, reason, branch, uncommitted count, and the first line of Claude's last message (recorded by the Stop hook) — to a per-project log in the plugin data directory, kept to 20 lines. The next `SessionStart` banner prints "Last session here: …".
**Why:** resume without re-explaining; the deterministic half of a handoff. Runs in ~35 ms, well inside the SessionEnd budget.

## Subagents (`plugins/dimi/agents/*.md`)

Each is a Markdown file: frontmatter (name, model, tools, isolation…) plus a system prompt. Ask for them by name: *"use the explore subagent to find…"*, or Claude picks them from their descriptions.

| Agent | Model | Can edit? | Isolated worktree? | Use it when |
|---|---|---|---|---|
| **`explore`** | haiku (cheap, fast) | No | No | A broad search across many files, or several lookups at once: "where is X handled", "trace callers of Y". Returns conclusions with `path:line`. For one file or one symbol, reading it directly is quicker. |
| **`reviewer`** | opus, high effort | No | No | "Review my changes." Fresh context — it hasn't seen the reasoning that produced the code, which is why it catches things. Preloads the two review checklist skills and returns findings in the `pr-self-review` format. |
| **`design-reviewer`** | opus, high effort | No | No | "Review this screen as someone who did not build it." Opens the captures, drives the states the repo's e2e setup can reach, reads the code behind what it sees and applies the four design skills; in verification mode answers per finding (fixed, not fixed, partly, made worse) and lists regressions from the before and after comparison. `design-pass` uses two separate instances: one to review, one to verify. |
| **`verifier`** | opus | No | No | "Prove it works." Follows the repository's recorded `verify` recipe when there is one, runs lint/typecheck/tests/relevant specs for what changed, restates each claim so it can fail and compares base and change for a claimed fix. Returns a table of commands, exit codes and evidence and one verdict: ready, not ready or inconclusive. Never fixes — it is the independent check, and the thing to put behind a `/goal`. |
| **`spec-writer`** | sonnet | Only e2e + evidence dirs | No | A UI change needs its Playwright spec. Reads two existing specs first and matches their conventions; prioritises the risky states (failed read, 403, partial success). |
| **`implementer`** | opus | Yes | **Yes** — branches from `main` | One *independent* unit of work, start to commit, in parallel with others. Not for splitting a ticket you're mid-way through: its worktree can't see your uncommitted changes. |
| **`debugger`** | opus | Yes | No | A long or noisy debugging hunt. Runs the `debug` loop (preloaded) in its own context and returns root cause, fix, regression test and what was ruled out. Stage/commit nothing. |

Why "No" on worktree isolation for most of them: they need to see *your current working tree*, including uncommitted edits. An isolated worktree branches from `main` and wouldn't.

---

## `settings.json` (per repo, from the template)

**`enabledPlugins`** — `dimi@dimi-skills: true`, so collaborators get the plugin; each still runs `claude plugin install dimi@dimi-skills --scope project` once.

**`hooks`** — one entry: a Stop hook that runs `.claude/hooks/on-stop.sh`. The plugin registers every other hook, and declaring those here too would run them twice. This one exists because a cloud session does not load the plugin: there it runs `scripts/check.sh`, sends Claude back with the output while it fails, and lets Claude stop after three tries so a check that can never pass does not hold a session for hours. On your own machine it exits on its first line, because hooks run outside the sandbox and the plugin's Stop gate already covers local turns.

**`permissions`** —
- `allow`: read-only git (`status`, `diff`, `log`…) and `gh pr view/checks/diff`, nothing else. Auto mode is the default permission mode and approves a repository's own lint, typecheck and test commands by itself; a specific allow rule skips its classifier, so a rule for a test runner lets whatever that command starts run unchecked. In manual mode, add the commands you approve often to your own `.claude/settings.local.json`. A `*` in a rule matches any text, spaces included, so every allow rule ends with its wildcard (or has none), and the deny list names, per subcommand, the options that turn an allowed git command into a write, a command run or a secret read (`--output`, `--ext-diff` and any `.env` path on `diff`/`log`/`show`; `--no-index` on `diff`; `--upload-pack`, `--exec` on `fetch`/`pull`/`clone`/`ls-remote`; `+refspec`, `--force`, `-f` on `fetch`).
- `deny`: what cannot be taken back, plus the files that decide what passes. `Agent(fork)` (stops Claude spawning copies of itself on its own — fork mode is on by default since v2.1.302 and is the usual reason for "several shells working at once"; your named agents are unaffected); force pushes and `--no-verify`; commands that throw away uncommitted work (`reset --hard`, `checkout --`, `restore`, `clean`, `stash drop/clear`); `gh pr merge` and merges through `gh api`; `npm publish`/`pnpm publish`; reading `.env*` (at the root and in any folder; this also blocks reading `.env.example`, while writing it is unaffected) and key files; and edits to `.claude/hooks/`, `.claude/settings*.json`, `scripts/check.sh` and `tests/acceptance/`, so a check cannot be edited until it passes. Add the repository's own publish, deploy and delete commands. Bash rules are coarse matches on the command text — a reordered flag, `git checkout .` or `sh -c '…'` slips past them — so the backstops are the plugin's Bash guard hook, which parses the command, and the sandbox, which limits what a running command can reach.

Deny rules hold in every permission mode and are checked before the auto mode classifier. They and the hook come along to a cloud session with one repository; a Project thread in the cloud reads `CLAUDE.md` but not this file, so there the pull request's CI, `CODEOWNERS` and review are what stop a bad change.

---

## `CLAUDE.md.snippet`

Lines to merge into your `CLAUDE.md`: the commands, a **Speed** section (narrowest check, heavy commands one at a time, no agents or forks for checks, one task per session), the core loop (the full list is `/dimi:help`), what done means and which files are off limits (the lines a Project thread reads, since it does not load the settings file), the "after two failed corrections, `/clear`" habit, and three repo gotchas drawn from the review. Keep the whole `CLAUDE.md` under ~200 lines — the official guidance is that long files get ignored. Run `/doctor` after merging; it proposes cuts.

---

## How a ticket flows through all of this

1. `/dimi:plan-from-ticket PROJ-1234` → two-page plan with a test list and commit steps.
2. Implement. `format-file.sh` tidies every edit; `guard-bash.sh` stops the dangerous commands; `explore` takes the broad searches.
3. Claude says "done" → `stop-check.sh` runs typecheck/lint/leftovers; if red, Claude keeps going.
4. UI involved → `/dimi:ui-design` while building a new screen; `/dimi:ui-states-review` before committing; a chat or agent screen → `/dimi:agent-ui-review` as well; `/dimi:ui-critique`, `/dimi:ux-copy` and `/dimi:accessibility-audit` when the screen needs a design, copy or accessibility pass, or `/dimi:design-pass` to review and fix it in one bounded run; missing specs → `spec-writer`.
4b. `/dimi:tidy` → working notes out, why-comments kept, diff proven comment-only.
5. "use the verifier subagent" → evidence table.
6. `/dimi:pr-self-review` → report, commit messages, PR description. Fix Blockers.
7. `/dimi:commit-push-pr` → commits with explicit paths, push, draft PR with the drafted body. Your teammates review a PR that has already been reviewed once.
8. Review comes back → `/dimi:address-review` with the comments pasted: verify, fix by root cause, re-validate, paste the replies.
9. `/dimi:compound` → findings become path-scoped rules (or hooks, or skills). Next ticket starts smarter.

If you ever wonder "where should this new rule go?": a *method* → skill; *judgement in one area of the code* → `.claude/rules/` (path-scoped); *must happen every time* → hook; *needs its own context or fresh eyes* → subagent; *a command Claude should or shouldn't run* → permissions.

---

## If Claude feels slow, or you see several shells working at once

Three usual causes, in order of likelihood, and what the plugin does about each:

1. **Fork mode** (on by default since v2.1.302): Claude spawns copies of itself for side tasks, each with its own shell, and while fork mode is on it can't wait for a subagent. The per-repo template's `settings.json` denies `Agent(fork)`; the named agents still work. Delete that line to allow forks again (or set `CLAUDE_CODE_FORK_SUBAGENT=0`).
2. **Parallel heavy commands**: typecheck in one shell, tests in another, lint in a third — Node processes fighting for CPU, each slower than alone. The `CLAUDE.md` snippet's **Speed** section, the `verifier` and `implementer` agents and `pr-self-review` all say: heavy checks one at a time, scoped to the touched package.
3. **Whole-repo checks on every turn**: the Stop hook typechecks **only the packages whose `.ts` files changed**, one at a time, under a time budget (option `typecheck_budget_s`, default 150 s). Past the budget it asks Claude once to run it scoped and then skips that package for the rest of the branch. If your packages have no `typecheck` script, set the whole-repo fallback option to something incremental (`pnpm exec tsc -b`), or the gate silently does nothing.

Then look at the session: `/usage` shows where the time and tokens went, by skill, plugin and subagent; `/context` shows what is loaded (a very long session on several unrelated tasks → `/clear`); `/effort` may be higher than the task needs; `/model` may be on Opus for a Sonnet-shaped task (`opusplan`). After two failed corrections on one issue, `/clear` and restate.

## Testing the hooks before a release

A broken Stop hook blocks every turn for every user. `bash tools/test-hooks.sh` covers the Stop gate and the Bash guard (exit status per case, once per JSON reader and once with none), and the `checks` workflow runs it on Linux for every pull request, and on macOS when one changes a script, a hook, a template or `tools/`; add a case there with any change to either script. For the other scripts, and for a look at the actual output, dry-run against a scratch repository:

```bash
T=$(mktemp -d); cd "$T"; git init -q -b main; git commit -q --allow-empty -m 'chore(PROJ-1): init'; git remote add origin "$T"; git fetch -q origin; git checkout -qb feat/PROJ-2
echo x > a.ts                                              # a change
export CLAUDE_PROJECT_DIR="$T" CLAUDE_PLUGIN_ROOT=<path to plugins/dimi> CLAUDE_PLUGIN_DATA=/tmp/pd
echo '{"stop_hook_active":false}' | bash "$CLAUDE_PLUGIN_ROOT/scripts/stop-check.sh"; echo "rc=$?"     # 0 = may stop, 2 = blocked with reason on stderr
echo '{"stop_hook_active":true}'  | bash "$CLAUDE_PLUGIN_ROOT/scripts/stop-check.sh"; echo "rc=$?"     # must be 0
printf '{"tool_input":{"command":"git push origin main"}}' | bash "$CLAUDE_PLUGIN_ROOT/scripts/guard-bash.sh"; echo "rc=$?"   # must be 2
git checkout -q main
for c in "git push" "git push origin" "git push origin HEAD" "git push -u origin" "git push origin :main" "git push --all"; do   # all must be 2 while on main
  printf '{"tool_input":{"command":"%s"}}' "$c" | bash "$CLAUDE_PLUGIN_ROOT/scripts/guard-bash.sh"; echo "$c rc=$?"; done
git checkout -q feat/PROJ-2
echo '{"source":"clear"}' | bash "$CLAUDE_PLUGIN_ROOT/scripts/session-context.sh"                                           # prints the banner
PATH=/usr/bin:/bin bash -c 'echo "{\"stop_hook_active\":false}" | bash "$CLAUDE_PLUGIN_ROOT/scripts/stop-check.sh"; echo "rc=$?"'  # pnpm/ruff absent: rc 0 plus a systemMessage, never 2
```
Also run them with `jq` off PATH and only `python3`, then only `node`: the results must match the `jq` run. Then with none of the three: every script must exit 0 (the guard and the gate are inactive, and the banner says so).
Run it twice: once with GNU tools on PATH and once with a PATH that lacks `timeout`, `sha1sum` and GNU `xargs` (stock macOS). The scripts carry fallbacks for all three; the test is what proves they still do. Keep stderr captures outside the repo, or they count as untracked changes.

## Beyond the plugin: habits and personal settings worth adopting

Nothing below lives in the repo. These are things you type, or set once on your machine. They are drawn from Anthropic's best-practices guide, the Claude Code team's own power-user tips and current practitioner write-ups, as of 21 December 2026. Grouped by the moment you'd use them.

### Starting work

| Habit | How | Why |
|---|---|---|
| **Plan before code, for anything you can't describe in one sentence** | `Shift+Tab` into plan mode (or `claude --permission-mode plan`), refine, `Ctrl+G` to edit the plan in your editor, then approve. Or `/dimi:plan-from-ticket`. | Separating exploration from execution avoids solving the wrong problem. Skip it for one-line fixes. |
| **Let Claude interview you for bigger features** | *"I want to build X. Interview me in detail using AskUserQuestion — technical, UX, edge cases, tradeoffs. Then write SPEC.md."* Then start a **fresh session** to implement from the spec. | The questions surface things you hadn't considered; the fresh session has clean context. |
| **Two-Claude plan review** | One session writes the plan; a second reviews it "as a staff engineer". | Fresh context catches what the author's context can't. |
| **Name sessions** | `claude --name "PROJ-1234-import-links"`, or `/rename` later. | `claude --resume` becomes usable when you have many. |

### While working

| Habit | How | Why |
|---|---|---|
| **Ask for fixes as a goal, not a prompt** | `/goal pnpm typecheck exits 0 and the touched tests pass; stop after 20 turns` | A separate evaluator re-checks after each turn; Claude iterates without you re-prompting. The Stop hook is the floor; `/goal` is the ceiling. |
| **Delegate for a reason** | *"use the explore subagent to find…"* for a broad search, parallel independent work, or a review by an agent that has not seen the reasoning. | A subagent is not a smarter answer: it runs the same model or a smaller one, starts cold and spends tokens from the same usage. It pays when the work is parallel, the output is noisy, or independence is the point. |
| **Side questions without polluting context** | `/btw <question>` | Answered from current context, never enters history. |
| **Correct early; after two failed corrections, stop** | `Esc` to interrupt. `Esc Esc` / `/rewind` to restore code and conversation to a checkpoint. After two failed corrections: `/clear`, then one better prompt incorporating what you learned. | Failed attempts stay in context and skew later reasoning. A clean session with a better prompt almost always beats a long session with accumulated corrections. |
| **Clear between unrelated tasks** | `/clear` (or `/clear <name>` so `/resume` finds it). `/compact focus on <X>` when one long task must go on. | Current models hold a large window and compact by themselves, so context no longer needs managing turn by turn. An unrelated task still rides along on every request and blurs the session; a rule said only in conversation can be lost at a compaction, so a rule that matters lives in a deny rule or a hook. |
| **Re-plan instead of patching** | When a session goes sideways, go back to plan mode rather than correcting mid-stream. | The Claude Code team's rule. |
| **Have Claude show evidence, not claims** | *"Run the tests and show me the output"*; *"diff behaviour between main and this branch"*; *"take a screenshot and compare to the design, list the differences, fix them"*. Or *"use the verifier subagent"*. | Reviewing evidence is faster than re-running checks yourself, and it works for sessions you weren't watching. |
| **Don't accept the first answer** | *"Validate your understanding before opening a PR"*; after a weak attempt: *"discard this and implement the elegant solution"*; `/simplify` after a change. | The first draft is rarely the one you'd merge. |
| **Point at patterns and files** | `@path/to/file`, *"follow the pattern in X"*, paste screenshots, `cat error.log \| claude -p "explain"`. | Precision in the prompt is fewer corrections later. |
| **Speak, don't type** | `/voice` (hold space) in the CLI; mic button on desktop; `fn fn` on macOS. | The team reports ~3× faster input and more detailed prompts. |

### Working in parallel

| Habit | How | Why |
|---|---|---|
| **One ticket, one worktree, one tab** | `claude --worktree PROJ-1234` (or `-w`). 3–5 at once is the team's rhythm; practitioners put the quality ceiling at 3–4 concurrent *tasks*. Keep a spare "scratch" worktree for logs and investigations. | Sessions can't trip over each other. You switch between them instead of waiting on one. |
| **Background a long task** | `Ctrl+B` moves a running task to the background; `claude --bg "…"` starts one; `claude agents` shows them; `/fork` copies the conversation into a background session. | Don't watch a test suite run. |
| **Writer / Reviewer across sessions** | Session A implements; Session B: *"Review @src/… for edge cases, races, consistency with existing middleware."* Feed B's output to A. | Fresh context reviews better than the author's. Same reason the `reviewer` agent exists. |
| **Fan out only when the work is many identical units** | `/batch <instruction>` (5–30 worktree subagents, each opens a PR) or a `claude -p` loop over a file list. | Right for "migrate every component"; wrong as a default — token-heavy. |

### Model and cost

| Setting | How | Why |
|---|---|---|
| **Leave the default model** | `/model` only when a task calls for it: a stronger model for a hard problem, a smaller one for routine work or simple subagents. | The default handles most coding. Fewer corrections beats faster tokens, and cheaper tokens beat an oversized model on a rename. |
| **Effort is the control** | Default (medium) for most work. `/effort high` or `xhigh` for a subtle case (a bug in unfamiliar code, a flaky test, a schema change with many readers); `low` for quick back-and-forth; `max` for hard problems run without you, per session only. | "Think hard" and "be thorough" in a prompt are ordinary text; the effort level is what changes the thinking. Higher levels overthink ordinary tasks and burn usage. |
| **`opusplan`** | `/model opusplan` — Opus plans, Sonnet executes. | Cheaper middle of a ticket. |
| **Fast mode for tight loops** | `/fast` on Opus — up to 2.5× faster at a higher per-token price. | Interactive debugging, not long runs. |
| **Switch per task, not per message** | Changing model, effort or fast mode invalidates the prompt cache. | Caching is where speed and cost come from. |
| **Cost trap** | In `/model`, `Enter` changes your default for all sessions; `s` changes this session only. | Easy to pay Opus prices by accident everywhere. |

### Personal setup (once)

| Setting | How | Why |
|---|---|---|
| **Let auto mode approve; deny what cannot be undone** | Auto mode is the default: a classifier approves routine actions and blocks risky ones, so an allowlist is rarely needed; a specific allow rule skips the classifier, so prune old ones in `/permissions`. Put what cannot be undone in deny rules (the per-repo template does this), `/auto-mode-setup` to say which repositories and hosts you trust, `/sandbox` to limit what a running command can reach. | Fewer prompts without `--dangerously-skip-permissions`, and the rules that matter do not depend on a model. |
| **Chrome extension** | `claude --chrome`, `/chrome` for status. Desktop app has a built-in browser. | The team uses it on every web task to look at the UI and console after a change. Keep Playwright as the repeatable suite. |
| **Code-intelligence plugin for TypeScript** | `/plugin` → code intelligence. | Symbol navigation and error detection right after edits. |
| **GitHub app + Code Review** | `/install-github-app`; add a `REVIEW.md` mirroring the `pr-self-review` policy block. Then `@claude fix the failing check` on PRs. | Automatic first-pass review post-push — the safety net behind your pre-push gate. |
| **Auto-memory and `CLAUDE.md` as a learning log** | End corrections with *"update CLAUDE.md so this doesn't happen again"*. `/memory` to see what Claude saved. `/doctor` proposes cuts when `CLAUDE.md` grows. | The team calls this "compounding engineering": the error rate falls over months. |
| **Status line and notifications** | `/statusline`, `/color` to tell sessions apart, terminal notifications on. `/usage` shows where usage went, by skill, plugin and subagent. | With several sessions running, the question is which one needs you and which one is spending. |
| **Output styles when learning a codebase** | `/config` → *Explanatory* (shows reasoning) or *Learning*. | Useful in unfamiliar code; turn off for speed. |
| **Routines and loops** | `/loop 10m check CI on this PR and fix failures` (local, session-scoped). `/schedule` for cloud jobs that run with the laptop closed (nightly triage, docs from yesterday's PRs). | Babysitting is a machine's job. |
| **Remote control** | `claude remote-control` / the mobile app's Code tab; `--teleport` to move a cloud session to your machine. | Nudge a long run from your phone. |

### What you can stop doing

| Old habit | Why it is no longer needed | What does the job now |
|---|---|---|
| Managing the context window turn by turn | Large windows and automatic compaction | `/clear` between unrelated tasks |
| `IMPORTANT`, `NEVER`, all caps in `CLAUDE.md` or a skill | Current models apply emphasis too widely and go off track | A plain sentence with the reason; a rule with no exceptions is a deny rule, a hook or a CI check |
| "Think hard", "be thorough", "keep going" | Ordinary text to the model | The effort level; `/goal` or a Stop hook for unattended runs |
| Delegating to a subagent for a better answer | Same model, cold start, more tokens | Delegate for parallel work, noisy output or an independent review |
| Describing the architecture and folders in `CLAUDE.md` | Claude reads the code, and the description goes stale | Only what the code cannot show: commands, decisions, traps |
| Approving every command, or skipping permissions | Auto mode's classifier approves routine actions | Deny rules for what cannot be undone, the sandbox, a cloud session for long runs |
| A long allow list | A specific allow rule skips the classifier | Prune it in `/permissions` |

This repository's own lint (`tools/repo-lint.py`, rules `emphasis` and `effort-nudge`) keeps the second and third rows out of the skills. Run `/doctor prompt-audit` on a repository's `CLAUDE.md` and skills whenever the model changes: that is when instructions go stale.

### Three failure patterns to recognise (official list)

1. **Kitchen-sink session** — unrelated tasks in one context. *Fix:* `/clear` between tasks.
2. **Correcting over and over** — context full of failed approaches. *Fix:* after two, `/clear` and a better prompt.
3. **Trust-then-verify gap** — plausible code, unhandled edge cases. *Fix:* always give Claude a check it can run; if you can't verify it, don't ship it.

### Where to look next

Claude Code ships weekly. Once a month: skim the [what's new](https://code.claude.com/docs/en/whats-new) page and the [best practices](https://code.claude.com/docs/en/best-practices) guide, run `/doctor`, and prune `CLAUDE.md`. The Claude Code team's own habits are in their [power user tips](https://support.claude.com/en/articles/14554000-claude-code-power-user-tips).

If you maintain skills of your own, check that they still earn their place: `claude plugin eval` runs a plugin's cases with and without it and reports the difference. This plugin's cases are in `plugins/dimi/evals/`: `claude plugin eval ./plugins/dimi --tag smoke` runs the quick ones. The `planted` ones need more flags, given in `.claude/skills/verify/SKILL.md`; without them they run in an empty folder and score zero.

---

## What the well-known voices add

Checked against four widely cited sources: Boris Cherny (Claude Code's creator), Simon Willison ("Agentic Engineering Patterns"), Kieran Klaassen ("compound engineering"), and Sébastien Dubois (practitioner guide, updated Oct 2026). Most of what they say is already above — which is the point: the consensus is real. What they add, and where it now lives:

| Voice | Idea | Where it lives now |
|---|---|---|
| Klaassen | **Plan → Work → Assess → Compound.** The loop only improves if learnings are written somewhere Claude reads next time. | `/dimi:compound` skill; `.claude/rules/`; the Compound step at the end of `pr-self-review`. |
| Willison | **First run the tests** — know the baseline before you change anything; a failure you didn't cause is a follow-up, not a detour. **Red/green TDD** with the agent: failing test, watch it fail, commit it, implement. | `plan-from-ticket` §4, first paragraph. |
| Cherny | **`/dimi:commit-push-pr`** as a daily command, with a state script pre-computing git state so no turn is wasted asking. | `/dimi:commit-push-pr` skill. |
| Cherny | **Normalise abandoning sessions** (he reports 10–20% of his remote sessions get abandoned). | Permission to `/clear` sooner — see "after two failed corrections". |
| Cherny | **Don't over-customise.** He runs Claude Code mostly out of the box. | A standing rule for this bundle: anything that hasn't earned its keep in two weeks gets deleted. |
| Cherny | **Code Simplifier and Verify App subagents** after the main work. | Built-in `/simplify`; `verifier` agent. |
| Klaassen | **Review agents with roles**, findings triaged by priority; **Playwright MCP as the QA team**. | `reviewer` agent with the two checklist skills; Playwright MCP is worth adding for the real-screen states in `ui-states-review`. |
| Willison | **"Hoard things you know how to do"** — every solved procedure becomes a skill. | The test for what deserves a skill: *would I want this exact procedure again?* |
| Willison | **Linear walkthroughs / interactive explanations** to understand unfamiliar code. | Pair with the *Explanatory* output style when onboarding to a module. |
| Dubois | **`HANDOFF.md` then a fresh session** beats `/compact`, which summarises when the session is least sharp. | "Compact deliberately" row above; the `SessionStart` hook automates the mechanical half. |

Caveats: Willison's guide was readable only as pattern headings, so his reasoning is summarised from the titles; Klaassen's interview is partly paywalled. Cherny's habits come from two independent write-ups that agree with each other.

Sources: InfoQ, *Claude Code creator's workflow* (Jan 2026) · *How the creator of Claude Code actually uses it* (Feb 2026) · Simon Willison, *Agentic Engineering Patterns* (Feb 2026) · Kieran Klaassen, *How to make Claude Code better every time* (Feb 2026) · Sébastien Dubois, *Claude Code Tips and Best Practices* (updated 17 Oct 2026) · Anthropic, *Best practices for Claude Code* · Claude Code team, *Power user tips*.
