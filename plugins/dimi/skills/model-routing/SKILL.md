---
name: model-routing
description: How a dimi workflow spends effort and model budget, in any tool and with any provider — do less first (skip the step, reuse what is known, let a script or a check decide), then put the strongest model on the judgement that decides the outcome, spend freely on verification, and fall back visibly when a model is not available. Quality wins the trade-off on critical steps. Background knowledge; loaded when a skill delegates work, spawns an agent, chooses a model or is asked what a run will cost.
user-invocable: false
---

# Effort and model routing

Cost and quality come from the same place: what the work is built on. A model's judgement is the most expensive and least repeatable way to get something right, so use it last and use it well.

## Where trust comes from, cheapest and most reliable first

1. **The code itself.** An API, a type or a boundary that makes the mistake impossible to write. Decided once, never reviewed again.
2. **Deterministic checks.** Lints, types, compilers, tests, CI, and this plugin's scripts. The same answer every time, delivered when the line is written.
3. **Verification.** Running the thing and looking at the evidence: captures, specs, properties that must hold.
4. **Prose.** Rules and skills, for what needs judgement and nothing else can carry.
5. **A person reading the change.** The most expensive, kept for what the layers above cannot show.

When something goes wrong twice, the fix moves it **up** this list. A line added to a skill is the weakest fix available.

## The ladder, before any step runs

Stop at the first rung that holds:

1. **Does this step need to run?** A check an earlier stage already ran, a review of a file nothing touched, a second round with nothing to fix: skip it and say so.
2. **Is the answer already known?** In the conversation, in the diff, in a script's output, in a capture. Reuse it; do not regenerate it.
3. **Can a script or a check decide it?** Then it is not a model's job. Run the check and take its result as the finding.
4. **Can the cheapest capable model do it?** Mechanical work with a checkable result: searches, logs, listing, collecting.
5. **Is it building to a clear instruction?** A mid-tier model.
6. **Only then the strongest model**, for the judgement that decides what happens next.

Lazy about the amount of work, never about reading: understand the code and the real flow before deciding a step can be skipped.

## Three tiers

| Tier | For | In this plugin |
| --- | --- | --- |
| **Judge**: the strongest reasoning model available | Judgement that decides a verdict, a fix list or a design, where a wrong answer is costly or hard to notice | Reviews and verification, triage, plans, design direction, security and accessibility verdicts, root-cause analysis |
| **Builder**: a strong model at mid price | Building to an instruction that is already clear | Applying a triaged fix, writing specs and text from a settled brief, assembling a report |
| **Runner**: the fastest, cheapest capable model | Mechanical steps with a checkable result | Searches, logs, running scripts, collecting strings |

Which model fills each tier at Anthropic, OpenAI and Google is in [models.md](references/models.md), which is dated. The skills name tiers, never versions.

## Rules

- **Quality wins on a critical step.** In doubt, go up a tier. The saving from a cheaper judge is small; a wrong verdict costs the run.
- **Verification is where the budget belongs.** Expect it to take more than the building. Do not economise on the second independent look, the done check, or the test in front of a behaviour change; economise on everything around them.
- **Never cut:** validation at trust boundaries, data-loss handling, security, accessibility.
- **The checker is at least as strong as the maker,** and did not make the thing it checks.
- **Keep mechanical output out of the judge's context.** Searches and logs come back as conclusions. The expensive model reads less.
- **Fix the inner loop before multiplying it.** If one pass produces faulty work, running more agents produces more faulty work and more tokens spent on repairs.
- **End every run with what was skipped or not checked,** and which model ran the steps that carry a verdict.
- **Say before spending.** A workflow that will start more than one judge-tier agent states the steps, the tiers and the cheaper mode, then waits unless the user already said go. Never start a run to demonstrate something nobody asked to see.

## When a model is not available

Work down and continue; a fallback is never silent.

1. The next model in the same family, at its highest reasoning setting.
2. The same tier at another provider the user has.
3. The session's own model, in a fresh context for anything that must be independent.
4. If a judge step would land on a runner-tier model: stop and ask. A weak review produces confident wrong findings, which is worse than none.

A missing builder or runner falls **up**, not down. Where two providers are available, the other provider's judge is the better second opinion: different models make different mistakes.

In Claude Code, agents declare their tier in their definition; when one cannot start on its model, start it again on the session's model and record that. In a tool with no subagents, an independent reviewer is a new chat with no history, given only the goal, the evidence and the diff.
