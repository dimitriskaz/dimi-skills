# Which model fills each tier

**As of 2026-12-29.** Reference for `model-routing`. Model names, prices and availability change every few months; this file is the first thing to go stale in the plugin. `refresh-harness` lists it. Before quoting a model name or a price to anyone, open the provider's own models page, linked below.

How this was checked: the Anthropic row and prices were read on Anthropic's own pages. The OpenAI and Google rows were read in a documentation mirror's copy of those providers' pages, because the pages themselves could not be opened; the copy can lag. Google does not publish these tiers: which of its models fills the builder row is this file's judgement. Treat a specific version here as a lead to verify on the page linked below, never as a fact.

## Tiers by provider

| Tier | Anthropic | OpenAI | Google |
| --- | --- | --- | --- |
| **Judge** (strongest reasoning) | Claude Fable or Claude Opus, the newest available (Fable 5.2, Opus 5.6) | The model the models page names as flagship (GPT-6.3 Astra) | The flagship reasoning model on the Gemini API models page (Gemini Carbon, `gemini-4-carbon`; it replaced Gemini 4 Argon in December 2026) |
| **Builder** (strong, mid price) | Claude Sonnet, the newest available (Sonnet 5.6) | The balanced model, which the deployment checklist recommends, at medium effort, as the start for most API work (GPT-6.2 Sol) | The newest stable mid-price model (Gemini Helium; Gemini Neon is the step up. Gemini 3.8 Flash is now the previous generation) |
| **Runner** (fast, cheap) | Claude Haiku, the newest available (Haiku 5.5) | The cost-sensitive, high-volume model (GPT-6 Luna) | Gemini Flash-Lite, the newest stable (Gemini 3.5 Flash-Lite) |

Sources to read for the current answer:

- Anthropic: https://docs.claude.com/en/docs/about-claude/models/overview
- OpenAI: https://developers.openai.com/api/docs/models and https://developers.openai.com/api/docs/pricing
- Google: https://ai.google.dev/gemini-api/docs/models and https://ai.google.dev/gemini-api/docs/pricing

## How to recognise a tier when the names have changed

A provider's lineup keeps the same shape while the names move. Use the shape:

- **Judge:** the model the provider itself recommends for complex reasoning, coding or agentic work, usually its most expensive general model. If it has a reasoning or thinking setting, use the high setting for judge steps.
- **Builder:** the model the provider describes as balanced, or as its default for most tasks, typically a few times cheaper than the judge.
- **Runner:** the model described as fastest or cheapest, meant for high-volume and simple tasks.

A model marked preview, experimental or deprecated is not a default for any tier. Use it only when the user asks for it.

## Equivalents for the fallback ladder

The fallback list in the skill moves down a provider's family first, then across a row of the table: an unavailable judge is replaced by the same provider's builder at its highest reasoning setting, then by the judge at another provider the user has access to.

| Wanted | First fallback (same provider) | Second fallback (other provider, same tier) | Last resort |
| --- | --- | --- | --- |
| Judge | Builder at its highest reasoning setting | Another provider's judge | The session's model in a fresh context, with the weaker review stated in the report |
| Builder | Judge (costs more, loses nothing) | Another provider's builder | The session's model |
| Runner | Builder | Another provider's runner | The session's model |

Note the asymmetry: a missing builder or runner falls **up**, because quality is preferred over cost. Only a missing judge falls down, and that is the case the report must state.

## Rough cost shape

Standard rates seen on the date above, in US dollars per million input / output tokens. They change often, including announced prices that end on a fixed date: use them to rank options, and read the pages above before budgeting.

| Tier | Anthropic | OpenAI | Google |
| --- | --- | --- | --- |
| Judge | Fable 5.2: 8 / 40; Opus 5.6: 4 / 20 | GPT-6.3 Astra: 8 / 40 | Carbon: 4 / 20 |
| Builder | Sonnet 5.6: 2 / 10 | GPT-6.2 Sol: 2 / 10 | Helium: 1.50 / 7.50; Neon: 3 / 15 |
| Runner | Haiku 5.5: 0.10 / 0.50 (0.50 / 2.50 above 100,000 prompt tokens) | GPT-6 Luna: 0.10 / 0.50 | Gemini 3.5 Flash-Lite: 0.30 / 2.50 |

As ratios: a judge costs two to four times the builder. That is a real saving per token, but judge steps are few and a wrong verdict costs the run, so it is not where to economise. A builder costs up to twenty times the runner, so moving searches and logs to the runner is where the saving is. A long prompt can cost more per token (above 272,000 input tokens at OpenAI). Output tokens cost several times input tokens, and reasoning or thinking tokens are billed as output, so a judge step that thinks at length costs more than its visible answer suggests.

## What a design pass costs, as a shape

One measured run of `design-pass` on a single small static page, two rounds, builder-tier session with judge-tier reviewers: about 2.50 US dollars. One round: about 1.80. A real screen with a build, tests and sign-in will cost more, mostly from what the reviewers read. `--review-only` runs one judge call instead of two to four and changes no code.
