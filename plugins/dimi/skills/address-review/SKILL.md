---
name: address-review
description: Work through a colleague's review of your change — pasted comments, a PR number or an attached review report — by verifying each point against the code, fixing what is right, pushing back with evidence on what is not, validating with pr-self-review, and drafting replies for you to paste back.
argument-hint: "[#pr | paste the review comments or attach the report]"
disable-model-invocation: true
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# Address a review

Sits between `pr-self-review` (before the review) and `compound` (after it). Triggers: `/dimi:address-review` with the comments pasted, a report attached, or a PR number (`#42`); "work through this review"; "my colleague found these, fix them".

Input is whatever you give it: pasted GitHub comments, an exported review report (HTML/Markdown/PDF), a Slack thread, a numbered findings list — or a PR number, in which case the comments are fetched read-only (`gh pr view <n> --comments` and `gh api repos/{owner}/{repo}/pulls/<n>/comments` for inline review comments). Nothing is posted. You paste the replies back yourself.

Output goes to the session's scratchpad directory if it gives one, else `<top>/../address-review-<repo>/` next to the checkout — absolute, never inside the repo. Build with the scratchpad path second (else `''`), and when addressing a PR its number last (as `pr-self-review` does in PR mode), so the worklist is `review-worklist-pr-<N>.md`, beside `self-review-pr-<N>.md`. Build the diff of the change under review first:
```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh build address-review '' '${user_config.default_branch}' '${user_config.demo_marker}' '${user_config.demo_branch}' '${user_config.ticket_regex}' '${user_config.local_checks}'
```
It prints the Review context (`Top`, `Out`, `Diff`, `Base`, `Head`, `Report`, options); write those values literally into later commands — each Bash call is a fresh shell, and a command that expands a variable cannot be pre-approved. Later `review.sh` calls take only the printed `Out`. The worklist file name is the `Report` name with `self-review-` replaced by `review-worklist-`.

Stance: the reviewer is a colleague, not an oracle. **Every point is verified against the code before anything is changed**, and every point gets a disposition and a reply. Nothing is fixed silently, nothing is ignored silently.

## 1. Build the worklist

Read the whole input. Extract one row per distinct point, merging duplicates and restatements:

```
id | reviewer's severity (if any) | path:line (if cited) | claim in one line | kind
```
`kind`: **defect** (code is wrong) · **design** (approach should change) · **question** (needs an answer, not a change) · **nit** (style, naming) · **scope** (beyond the ticket) · **process** (tests, evidence, PR hygiene).

If the input is a structured report (numbered findings with severities and confidence), keep its ids and severities so replies can reference them. If a comment cites a line that has since moved, map it to the current code and note that in the reply.

Write the worklist to `<Out>/review-worklist-<name>.md` (one per branch, or per PR) in the `pr-self-review` interchange format (`${CLAUDE_PLUGIN_ROOT}/skills/pr-self-review/SKILL.md` §7) with ids `REV-1`, `REV-2`, …, and copy it beside the latest self-review report: the `LATEST` pointer (defined in `${CLAUDE_PLUGIN_ROOT}/skills/pr-self-review/references/diff-and-policy.md` §3) holds that report's absolute path:
```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh worklist '<Out>'   # copies it beside the latest self-review report, or says it stays in Out
```
`pr-self-review` re-run mode is keyed on the `LATEST` pointer and re-checks every row of `review-worklist-<name>.md` it finds beside the report. With no report, tell the author where the worklist is and that §5's self-review will start fresh rather than re-check the `REV-n` rows unless pointed at that file.

## 2. Verify every claim before touching code

For each row, read the cited code **and the other end of the mechanism** (caller, store path, consumer, test) as `pr-correctness-scalability-review` does. Record one of:
- **Confirmed** — the reviewer is right; one line on the mechanism.
- **Partly** — right in spirit, wrong in detail; say what is actually true.
- **Disagree** — already handled, or the premise is wrong; cite the evidence (`path:line`, the covering test).
- **Unclear** — you cannot tell what is being asked; draft the question.

Then group confirmed rows by **root cause**. Several comments often share one fix (an untrimmed id explains three "duplicate" comments). The fix list is by root cause, not by comment.

## 3. Propose dispositions, confirm once

Show the worklist with verification and a proposed disposition per row:
- **Fix now** — confirmed defects, design and process points inside the ticket's scope; nits under a minute.
- **Push back** — disagreements, with evidence and an alternative where useful. Never fix something you believe is wrong just to close the thread.
- **Answer** — questions.
- **Defer** — scope points, with a proposed follow-up ticket title.
- **Ask** — unclear items.

Reviewer's Blockers first, then Should-fix, then the rest. If the author is present, confirm the contested rows in one pass (AskUserQuestion). If not, proceed with confirmed "Fix now" rows only, leave the rest as drafts, and leave every fix uncommitted (the `Fixed (uncommitted)` path in §4): committing needs a yes from the author.

## 4. Fix

- One commit per root cause: `type(KEY): <what>`, body line `Addresses review: <ids>`. Stage explicit paths. If `CLAUDE.md` or the author says not to commit without asking, leave the fixes uncommitted, list the files per root cause with a drafted commit message for each, and write `Fixed (uncommitted)` where §6 expects a sha.
- For every fix, add or extend **the test that would fail without it**; the reviewer's comment is that test's description.
- Follow `.claude/rules/` and the canonical patterns in the repo. A review fix is not a licence for a quick hack; no escape hatches. Do not annotate fixes in code (`// per review`, `// reviewer asked`): provenance goes in the commit body; if any slipped in, ask the author to run `/dimi:tidy`, or follow `${CLAUDE_PLUGIN_ROOT}/skills/tidy/SKILL.md` §1–4 inline.
- Append commits; do not rebase, squash or force-push mid-review unless the team's convention says to. Ask if unsure.
- Run the narrowest check after each fix, then the touched packages' lint/typecheck/tests.

## 5. Validate

Before pushing, run `/dimi:pr-self-review` in local mode: its re-run mode follows the `LATEST` pointer to the last report and loads the `review-worklist-<name>.md` beside it; when none sits there (no earlier report, or a `pr-<N>` worklist), point it at `<Out>/review-worklist-<name>.md`. It must show every `REV-n` "Fix now" row as `Fixed` with its commit and pinning test, no new Blocker, and a green compliance gate. If the self-review finds a Blocker or a Should-fix the reviewer did not, fix it in this round and mention it in the summary; a new Minor is listed, not fixed. One validation run per round: if it is still not clean after the second, stop and hand the open rows to the author — reviewers appreciate not having to find it next time. Then push with `/dimi:commit-push-pr` if you want (it refuses on open Blockers and never force-pushes); on a PR, a PR-mode run (`#<N>`) after the push is a final check, not the validation.

## 6. Draft the replies

One reply per point, short and specific, by the rules in `${CLAUDE_PLUGIN_ROOT}/skills/prose/SKILL.md`, written to `<Out>/replies.md` for you to paste:
- Fixed: `Fixed in <sha>: <what changed>. Test: <name>.`
- Partly: `Right about X; Y is actually <evidence>. Fixed X in <sha>.`
- Disagree: `I don't think this applies: <evidence>. Happy to change if I'm missing something.`
- Answer / Defer (`Agree, out of scope for KEY — follow-up: <title>`) / Ask.

Plus a **summary** for the PR: what changed by root cause, what was pushed back on, what is deferred, what the self-review additionally caught, checks run (N of M specs, local vs CI).

## 7. Compound

The reviewer's comments are the best learning material you get. End by offering `/dimi:compound` (the author runs it) with this worklist: for each confirmed defect, first a code change that makes it impossible, then a lint rule, a type or a test that catches it, and a path-scoped rule only when neither can carry it. A comment the reviewer has made before is the strongest case for a check: nobody should have to write it a third time. Anything the reviewer caught that `pr-self-review` missed and no check can catch becomes an addition to the relevant checklist lens.

## Output

```
## Review round — <branch or PR>
| id | severity | claim | verified | disposition | commit / test | reply |
Self-review re-run: Fixed F · Open O · New N
Replies: <Out>/replies.md · Deferred: <titles>
```
