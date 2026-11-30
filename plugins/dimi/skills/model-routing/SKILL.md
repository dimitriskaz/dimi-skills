---
name: model-routing
description: Which model does which part of a dimi workflow, in any tool and with any provider — the strongest available model for judgement that decides the outcome (independent review, verification, triage, a design direction, security and accessibility verdicts), a mid-tier model for building to a clear instruction, a fast cheap model for mechanical steps — with a fallback ladder when a model is not available, and the cost levers that matter more than model choice. Quality wins the trade-off on critical steps. Background knowledge; loaded when a skill delegates work, spawns an agent, chooses a model or is asked what a run will cost.
user-invocable: false
---

# Model routing

A workflow spends most of its money on a few steps and gets most of its quality from a few others. They are not always the same steps. Route each step to the cheapest model that does it well, spend without hesitation where a wrong answer is expensive, and never let a missing model stop the work or quietly lower its quality.

This applies in any tool (Claude Code, Cursor, Codex, Gemini CLI or another) and with any provider. The skills name **tiers**, never model versions. Which model fills a tier today is in [models.md](references/models.md), which is dated; the rules below are not.

## Three tiers

| Tier | Use it for | Examples in the dimi skills |
| --- | --- | --- |
| **Judge** — the strongest reasoning model available | Work where the output is a judgement that decides what happens next, and a wrong one is costly or hard to notice | The independent review and the verification in `design-pass`; triage; setting a design direction; `ui-critique`; the manual pass and severity in `accessibility-audit`; `pr-self-review` stages 2 and 3; `review-agent`; `harden-mcp`; `plan-from-ticket`; root-cause analysis in `debug` |
| **Builder** — a strong general model at mid price | Building to an instruction that is already clear | Applying a triaged fix; writing a spec in the repository's style; writing interface text from a settled brief; `tidy`; drafting a report from collected facts |
| **Runner** — the fastest, cheapest capable model | Mechanical steps with a checkable result | Running scripts and captures; greps and file listing; collecting strings from a diff; reading logs; searching the codebase and returning `path:line` |

## Rules

1. **Quality wins on a critical step.** When a step's tier is in doubt and its result decides a verdict, a fix list or anything a client will see, go up a tier. The saving from a cheaper judge is small; the cost of a wrong verdict is the whole run.
2. **The checker is at least as strong as the maker.** A review or a verification never runs on a weaker model than the one that produced the work. If only one tier is available, review in a fresh context on that same model.
3. **Never trade away a critical step to save money.** The second independent verification, the done check and the tests in front of a behaviour change are not optional economies. Save on the mechanical steps around them.
4. **Runner work stays out of the judge's context.** Searches, logs and file dumps go to the runner tier and come back as conclusions. This saves more than any model swap, because the expensive model reads less.
5. **Say what ran where.** A report that carries a verdict names the tier and the model behind the review and the verification, and marks any step that ran on a fallback.

## When a model is not available

Not everyone has every model: a plan may exclude the top tier, an organization may allow one provider only, a model may be overloaded or retired. Work down this ladder and continue; do not stop to ask unless the last rung applies.

1. **The preferred model for the tier**, from [models.md](references/models.md) or from the tool's own configuration.
2. **The next model down in the same family** (for a judge step, the mid tier of the same provider) at its highest reasoning or thinking setting.
3. **The same tier from another provider** the user has access to. Equivalent tiers are in the reference.
4. **The session's own model**, in a fresh context for anything that must be independent.
5. **Only if a judge step would run on a runner-tier model:** say so before running it and let the user decide. A review by a model too weak for it produces confident, wrong findings, which is worse than no review.

Whenever a judge step ran below the judge tier, the report says so next to the verdict, in plain words ("reviewed on the mid tier because the top tier was not available"). A fallback is never silent.

How to tell a model is unavailable: the tool refuses the model name, the agent fails to start, or the provider returns an access or not-found error. An overloaded or rate-limited model is retried once before falling back.

## A second provider as the second opinion

Where the user has two providers, a verification by the other provider's judge tier is more independent than a second run of the same model: different models make different mistakes. Prefer it for the verification step of `design-pass` and for a second look at a Blocker when the tool can call it. It is an improvement, not a requirement; a fresh context on the same model remains valid.

## In Claude Code

- Agents declare a tier through the `model` field of their definition. In this plugin: `explore` is the runner; `verifier`, `spec-writer` and `debugger` are builders; `reviewer` and `design-reviewer` are judges, and `implementer` runs on the judge tier because it works unsupervised from start to commit.
- When an agent cannot start on its declared model, spawn it again with the model set to the session's model (the Agent tool takes a model for one call; `inherit` in a definition does the same permanently), and record the fallback.
- A user who cannot use a tier at all can set every agent's model once in their own settings instead of editing the plugin. The options the tool offers for that change; check its documentation, not memory.
- A session that is itself on the runner tier should not run a judge skill inline. Delegate the judge step to an agent on a higher tier, or tell the user.

## In other tools

The skills are plain instructions and work without agents. Where a tool has no subagents, "an independent reviewer" is a new chat or session with no history, given only the goal, the captures and the diff. Where a tool lets the user pick a model per chat, pick the judge tier for that chat and the builder tier for the fixing one. The ladder above applies unchanged.

## Cost levers, largest first

Model choice is the fourth lever, not the first.

1. **Scope.** One screen, one diff, one question. Cost grows with what is read, and a narrow scope is also what makes the result reviewable.
2. **Stop early.** Review before fixing (`--review-only`), plan before building, and let the author drop findings before any fix is paid for.
3. **Fewer, better judge calls.** One reviewer applying four checklists costs less than four reviewers and loses nothing. A second round runs only on what the first verification returned.
4. **The right tier per step**, as above.
5. **Do not repeat work.** Reuse the diff, the captures and the repository listing a script already produced. Do not re-run checks a previous stage ran.
6. **Proportional depth.** A small change gets the lenses for the layers it touches, not the full sweep.

## Before an expensive run

A workflow that will start more than one judge-tier agent, or more than a few minutes of model time, tells the user first: which steps run on which tier, how many judge calls, and what the cheaper mode is. Then it waits, unless the user already said to go ahead. Never start a run to demonstrate something the user did not ask to see.
