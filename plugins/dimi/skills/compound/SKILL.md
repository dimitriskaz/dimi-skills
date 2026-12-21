---
name: compound
description: Turn this change's review findings, corrections and surprises into durable rules in .claude/rules/ (path-scoped where possible), hooks for must-nevers, or skills for procedures — so the same mistake is never made twice. Run after pr-self-review or after a reviewer round, before merging.
argument-hint: "[pr number or branch | audit | history [n]]"
disable-model-invocation: true
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*)
---

# Compound: make the next ticket cheaper than this one

The fourth step of the loop Plan → Work → Assess → **Compound**. Planning and assessing are already covered by `plan-from-ticket` and `pr-self-review`; this skill closes the loop by writing what was learned somewhere Claude will read it next time. Triggers: `/dimi:compound`, "capture the learnings", "make sure this doesn't happen again", after merging a PR that had review findings.

Rules are advisory context; they are the right home for *judgement* Claude should apply, and they are the last resort, not the first. A correction that can be enforced is worth more than one that has to be remembered: prose is read sometimes, a check runs every time. So for each lesson ask, in this order, and stop at the first that works:

1. **Can the code make the mistake impossible?** A better API, a narrower type, a component that owns the tricky part, a directory boundary. The problem is then gone for good and nobody reviews for it again.
2. **Can a deterministic check catch it?** A lint rule, a type, a test, a CI step, an import-boundary rule, with a message that tells the author the real fix and not just what is forbidden.
3. **Can it be verified at run time?** A spec, a property the running app must hold.
4. **Only then: prose.** A rule for judgement that none of the above can carry.

Then **remove the old examples.** A workaround left in the codebase is copied by the next agent because it looks like the established pattern; a rule or a check that forbids new ones while forty old ones remain teaches the opposite. Clean them up in the same change, or file the cleanup with the count.

Keep that order or the rules directory becomes a second, ignored CLAUDE.md.

## 1. Collect the raw material

Gather, in this order, and list each item in one line:
1. **Findings from the latest self-review** for this branch (Blocker and Should-fix first). It is the one the checkout's `LATEST` pointer names (written by `pr-self-review`); its `Branch:` line must name this branch (or its PR), else it is another change's report. A reviewer worklist `review-worklist-<name>.md` (same name part as the report) from `address-review` may sit beside it. Find it, and the default branch to diff against, with:
   ```bash
   bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh latest '${user_config.default_branch}'
   ```
   Use the printed values literally in later commands (each Bash call is a fresh shell).
2. **Reviewer comments on the PR**: `gh pr view --comments` and `gh api repos/{owner}/{repo}/pulls/<n>/comments` (inline review comments). Include anything the reviewer had to explain.
3. **Corrections the author made this session**: ask once — "What did you have to correct me on, or redo, while building this?" — and accept a short answer.
4. **Plan vs reality**: where the implementation diverged from the `plan-from-ticket` plan, and why.
5. **Surprises**: anything that cost more than ten minutes to discover (a convention, a command, a quirk of the data layer).

## 2. Triage every item into exactly one bucket

| Bucket | Test | Destination |
|---|---|---|
| **One-off** | Would not recur on a different ticket | Drop it |
| **Design it out** | The mistake is possible only because an API, a type or a boundary allows it | Propose the code change (an API that removes the choice, a wrapper that owns the nuance, a directory split with an import rule). Never a rule |
| **Deterministic check** | A machine can tell right from wrong on the changed lines | A rule in the repository's linter, a type, a test or a CI step, with a message naming the real fix; plus cleanup of the existing occurrences. Never a prose rule |
| **Judgement** | Claude should *decide differently* next time in some area of the code, and no code change or check can carry it | `.claude/rules/<topic>.md`, path-scoped |
| **Cross-cutting judgement** | Applies to every file | `.claude/rules/<topic>.md`, no `paths` (rare; costs context every session) |
| **Must-never / must-always** | A rule Claude has now broken twice, or the cost of one violation is high | A hook (repo-specific: a `hooks` entry in the repo's `.claude/settings.json`; generic: a change to the dimi plugin's `scripts/`) or `permissions.deny` — propose it; do not write a rule for it |
| **Procedure** | A multi-step thing you'd want done the same way again | Skill (`.claude/skills/<name>/SKILL.md`) |
| **Review focus** | Something a reviewing agent should look for in this repository, which no check can catch | One line in the repository's `REVIEW.md` (what failure means here, what to check when an area changes) |
| **Repo fact** | A command, a path, a convention Claude can't infer | The repo's `CLAUDE.md`/`AGENTS.md` (Commands section, or the *repo* values the Repo policy block in `${CLAUDE_PLUGIN_ROOT}/skills/pr-self-review/references/diff-and-policy.md` §4 is resolved from at run time) or `.claude/rules/`; never edit the plugin's copy |
| **Engagement constraint** | A client/business rule: approved models, regions, risk tier for an action class, retention | `.claude/fde-client-profile.md` (via `/dimi:client-profile`), never a rule |

Be stingy. A rule nobody needed is context tax forever. If in doubt, drop it and see whether it recurs.

## 3. Write rules well

**File per topic**, named for the topic, not the incident: `data-reads.md`, `ui-states.md`, `connectors.md`, `imports.md`. Grep existing rules first (`grep -rn "<keyword>" .claude/rules/`) and **merge into an existing file** rather than adding a sibling; rewrite a rule rather than appending a second one about the same thing.

**Scope by path** to where the mistake happened, as narrowly as still useful:
```markdown
---
paths:
  - "services/**/*.ts"
  - "apps/*/src/**/*.{ts,tsx}"
---
```

**One rule = one line**, imperative, with the why in one clause and the shape of the mistake in one example:
```markdown
# Data reads

- Never read whole result history on a list/detail route or page load; it grows forever. Write a latest-per-key summary at collect time instead (e.g. latest result per key).
- Any read with a cap must either error past the cap or mark the numbers derived from it as partial. A banner with exact-looking numbers is wrong.
- Normalise ids (trim, case) with the same helper on store and on lookup. 'ABC-01 ' stored untrimmed is duplicated on every re-import.
```

**Budgets** (rules load into context): a path-scoped file stays under ~30 lines; the sum of unscoped rules stays under ~60 lines. When adding a rule would breach a budget, delete or merge one first. Suggest the author run `/context` or `/doctor` to see the rules' context cost.

**Prune on the way through**: for each existing rule in a file you touch, ask "would removing this cause a mistake today?" If Claude already behaves that way, delete it.

**Never** put non-rule content in `.claude/rules/` — every `.md` there is loaded. No README, no changelog (git history is the changelog), no examples longer than a line.

## 4. Escalate repeat offenders

If a finding appears in the self-review of two different branches **despite a rule**, the rule is not working. Write the hook instead (repo-level in `.claude/settings.json`, or propose a change to the plugin's `stop-check.sh` / `guard-bash.sh` if it is generic) and delete the rule. Say explicitly in the output that this escalation happened.

## 5. Output

- The diff of `.claude/rules/` (added, merged, deleted), each change tagged with the item that caused it.
- Hooks or skills proposed, with a one-line reason each, as separate follow-ups — do not write them silently.
- Items dropped as one-offs, in one line, so the author can object.
- Offer to commit as `chore(<KEY>): compound learnings from <PR or branch>`, staging explicit paths under `.claude/rules/` only — never `.claude/.cache/` (the hooks' cache dir) or anything matching `storageState|\.auth/`.

Two minutes at the end of every PR is the whole investment. Over a quarter it is the difference between a reviewer who keeps finding the same things and one who doesn't.

## Two more modes

Both only list. Nothing is written until the author picks rows and runs the normal flow above on them.

### `audit`: sort the hard rules that already exist

Read the repository's `CLAUDE.md` files, `.claude/rules/`, its own skills and agents, and list every hard rule: a line that says never, always, must or don't. For each one give the destination from the triage table in section 2:

- **Deny rule** when it forbids a tool call that can be matched (a read of a file, a command).
- **Hook** when it is a step that has to happen, or a refusal that needs the command parsed.
- **CI check** when it is about the result (a test, a lint rule, a required job).
- **Stays** when it needs judgement. Then it reads as a plain sentence with its reason, not in capitals.

Say when a rule only counts inside one skill or agent: a deny rule counts all the time, so it may be the wrong home. A rule that moves to a deny rule, a hook or a check keeps one plain sentence in `CLAUDE.md`, because auto mode and cloud threads read that file and may not load the settings. Flag instructions the current model no longer needs (a tour of the folders, a fix for a mistake from months ago) as candidates to delete, and suggest `/doctor prompt-audit` for the full pass.

### `history [n]`: what keeps getting through

Go through the review comments and reverts on the last `n` merged pull requests (default 50) with `gh`, read-only, and find the problems that came up in at least two of them. For each one that CI or `REVIEW.md` does not cover yet, propose a test or a lint rule, or one line for `REVIEW.md` if neither can catch it. Link the pull requests. Run it every few weeks, on a machine where `gh` is signed in.

