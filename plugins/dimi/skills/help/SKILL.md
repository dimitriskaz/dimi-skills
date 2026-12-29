---
name: help
description: The full catalogue of dimi skills, including the manual-only ones Claude cannot see in its own skill list. Use when the user asks how to use the dimi plugin, what dimi can do, which dimi command fits a task, or whether dimi has a skill for something ("is there a skill for addressing review comments", "how do I commit with dimi", "what's in the dimi plugin").
when_to_use: "Triggers: /dimi:help, \"how do I use dimi\", \"what can the dimi plugin do\", \"does dimi have a skill for…\", \"which dimi command should I use\". Read it before telling the user dimi has no skill for a task."
argument-hint: "[task or question, or nothing = the whole catalogue]"
---

# dimi catalogue

Half of dimi's skills are **manual-only** (`disable-model-invocation: true`) because they commit, push, write files or change rules. Claude Code leaves those skills out of the model's skill list, so they never show up when Claude checks what it has. This file is the complete list. **Never tell the user dimi has no skill for a task without checking the table below.**

When the user's request matches a manual-only skill, do not improvise the workflow. Name the command, say what it will do in one line, and ask them to type it (you cannot run it yourself). If they would rather you do it without the skill, do that.

If an argument was given, answer it: name the one or two skills that fit and the exact command. With no argument, show the catalogue grouped as below, trimmed to what the user is likely to use. Explain the terms a newcomer might not know.

## Development loop

| Skill | Command | Manual-only | Use when |
| --- | --- | --- | --- |
| grill-me | `/dimi:grill-me [plan]` | no | Pressure-test a plan, design or idea one question at a time |
| plan-from-ticket | `/dimi:plan-from-ticket <ticket>` | no | Turn a ticket into a plan before coding: touchpoints, data model, failure modes, tests, commit breakdown |
| ui-design | `/dimi:ui-design [screen or ticket] [--direction]` | no | Set the look of a screen while building it: fit the existing design system or choose a direction, tokens first, hierarchy, component states, dark mode, motion, then render and check |
| ui-states-review | `/dimi:ui-states-review [paths]` | no | Check a UI change for every state (loading, empty, error, denied, partial), tokens, keyboard, specs needed |
| agent-ui-review | `/dimi:agent-ui-review [paths]` | no | Check a chat, copilot or agent screen: streaming and disconnects, tool calls in flight, approval gates, budget limits, citations, audit trail and undo, safe rendering of model output |
| ui-critique | `/dimi:ui-critique [route, path or screenshot]` | no | Judge a screen, mockup or frontend diff as a designer would: goal, task walkthrough, usability heuristics, hierarchy, forms, tables, deceptive patterns; ranked findings with the cost to the user and the fix |
| ux-copy | `/dimi:ux-copy [screen, file or text] [--review]` | no | Write or review interface text: buttons, labels, errors, empty states, dialogs, toasts, text around AI features; in the product's own terms, ready for translation and screen readers |
| accessibility-audit | `/dimi:accessibility-audit [route or paths] [--level A\|AA] [--scan-only]` | no | Full accessibility audit against WCAG 2.2 A and AA: automated scan plus the manual checks (keyboard, focus, names and roles, contrast, zoom, forms, status messages), findings by who is blocked, specs to add |
| design-pass | `/dimi:design-pass <url or route> [--review-only] [--rounds 1\|2] [--commit]` | **yes** | Review and fix one built screen or flow: before captures, a review by an agent that did not build it, fixes in the real code within fixed limits, after captures compared with before, a second independent verification, and a definition of done where every line has evidence |
| tidy | `/dimi:tidy [paths]` | **yes** | Remove working notes, ticket references, commented-out code and debug leftovers before handover |
| pr-self-review | `/dimi:pr-self-review [#pr]` | no | Full review of the working tree or a PR before committing; report plus commit and PR drafts |
| pr-correctness-scalability-review | `/dimi:pr-correctness-scalability-review` | no | Stage 2 of the self-review on its own |
| pr-security-data-review | `/dimi:pr-security-data-review` | no | Stage 3 of the self-review on its own |
| pr-structure-review | `/dimi:pr-structure-review` | no | Stage 2b on its own: did the change make the code harder to maintain (branching bolted on, wrong layer, wrappers, casts, files past the size limit, a reframing that deletes complexity) |
| commit-push-pr | `/dimi:commit-push-pr [headline] [--ready]` | **yes** | Commit with explicit paths in the ticket format, push, open or update a draft PR |
| address-review | `/dimi:address-review [#pr or pasted comments]` | **yes** | Work through a colleague's review: verify each comment against the code, fix by root cause, push back with evidence, draft replies to paste |
| compound | `/dimi:compound [#pr]` | **yes** | Turn review findings and corrections into `.claude/rules/`, hooks or skills |
| debug | `/dimi:debug <symptom>` | no | Find a bug's root cause: failing test first, a done check, one hypothesis at a time; a perf number is vetted before it is reported |
| decision-log | `/dimi:decision-log start\|add\|read\|commit` | no | Append-only log of decisions with evidence for long or unattended runs, with the done check and escape hatch up front, and a morning read that leads with what needs attention |
| cloud-ready | `/dimi:cloud-ready [audit\|fix]` | **yes** | Check a repository against ten points for long, unattended sessions (instructions, deny rules, Stop hook, CI, code owners, review file) and close the gaps, riskiest first |
| walkthrough | `/dimi:walkthrough <module or flow>` | no | Explain part of the system end to end with code references and a diagram |
| model-routing | (automatic) | n/a | How a workflow spends effort: do less first (skip, reuse, let a check decide), then the right model tier per step, verification as the main spend, visible fallback when a model is missing; background knowledge, not a command |
| prose | (automatic) | n/a | House rules for PR bodies, release notes, reports and replies; background knowledge, not a command |
| release-notes | `/dimi:release-notes [ticket key or range] [--docs] [--areas a,b]` | **yes** | Public product documentation and release notes: task pages per module and feature with a screenshot per step, getting started, roles, settings, limits, troubleshooting, glossary; a Word release document per release that explains the ticket's feature step by step with screenshots, the rest of the release in an appendix, written outside the repo; nothing internal in the published folder or the document, checked by a gate; `--docs` for the whole product, `--audience internal` for a team changelog |
| report | `/dimi:report [ticket, path, range or #pr]` | no | One self-contained HTML report about a ticket, codebase, review, investigation or release: verdict, what changed, how it works, evidence, findings, risks; reads offline, light and dark, prints to PDF |
| build-report | `/dimi:build-report [what the reader must decide] [--critique <route>]` | **yes** | Build a dashboard, reports page, scheduled report or BI definition inside the codebase, in its own stack: questions and the dashboard's role first, one tested metric registry, rollups that hold at real scale, KPIs with their comparison, charts by question, every widget state and the operational status model, exports from the same definitions; `--critique` judges an existing dashboard |
| wrapped | `/dimi:wrapped [repos or --scan <folder>] [--year YYYY]` | no | A year of work as a swipeable recap and a share card in one offline HTML file, and a vertical video of it on request, counted from git history and local Claude Code transcripts, with every number checked before it is shared |
| poc | `/dimi:poc init\|mark\|sync\|push\|ledger\|status` | **yes** | Keep a long-lived demo branch honest: mark shortcuts, ledger, merge main in, push |
| port | `/dimi:port <feature>` | **yes** | Bring a feature from the demo branch to the default branch properly |

Order: plan-from-ticket → (grill-me) → build (ui-design for a new screen) → ui-states-review (agent-ui-review too for chat or agent screens) → ui-critique, ux-copy and accessibility-audit when the screen needs them, or design-pass to review and fix in one bounded run → tidy → pr-self-review (stages 2, 2b, 3, 4) → commit-push-pr → address-review → compound. `debug` whenever something is red; `decision-log` whenever a run will not be watched.

## Building LLM agents

| Skill | Command | Manual-only | Use when |
| --- | --- | --- | --- |
| agent-bootstrap | `/dimi:agent-bootstrap [what it does]` | **yes** | Start an agent project: current docs, framework choice, scaffold with tracing, budgets, evals |
| agent-tool-design | `/dimi:agent-tool-design [tool]` | **yes** | Design or review a tool a model can call |
| agent-evals | `/dimi:agent-evals [agent]` | **yes** | Build or extend the eval harness for an agent or LLM feature |
| review-agent | `/dimi:review-agent [path]` | no | Production-readiness review of an agent codebase |
| harden-mcp | `/dimi:harden-mcp [path]` | no | Security and spec-compliance review of an MCP server |
| harness-reference | (automatic) | n/a | Background knowledge Claude loads itself; not a command |
| client-profile | `/dimi:client-profile [client]` | **yes** | Create the engagement profile the other skills read |
| refresh-harness | `/dimi:refresh-harness [area]` | **yes** | Update the plugin's dated facts and the advice they have overtaken; only from a checkout of dimi-skills |

## Also in the plugin

- **Hooks** run on their own: format on edit, a Bash guard against pushes to protected branches, `git add -A`, staging secret or state files, and commands that would discard uncommitted work (`reset --hard`, `checkout --` of edited files, `clean -f`, `stash drop`, `rm` of edited or untracked files), a Stop gate (typecheck, lint, debug leftovers), a session banner and a where-I-stopped note.
- **Agents** Claude can delegate to: `explore`, `reviewer`, `design-reviewer`, `verifier`, `spec-writer`, `implementer`, `debugger`.
- **Checks** the skills run instead of asking a model to remember: `scripts/ui-lint.sh` (added UI lines: raw colours, removed focus, click handlers on non-controls, empty messages) and `scripts/ui-capture.sh` (captures and their comparison). For tools without skills, `AGENTS.md` in the plugin root is the compact rules file.
- **Options**: `/plugin` → dimi → Configure options (ticket regex, default branch, checks).
