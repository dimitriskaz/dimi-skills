# Which model fills each tier

**As of 2026-11-30.** Reference for `model-routing`. Model names, prices and availability change every few months; this file is the first thing to go stale in the plugin. `refresh-harness` lists it. Before quoting a model name or a price to anyone, open the provider's own models page, linked below.

How this was checked: the Anthropic row comes from the model list of the session that compiled this file. The OpenAI and Google rows come from web search summaries, and those summaries **disagreed with each other** about which generation is current, so those two rows give the family for each tier and the names seen, not one confirmed model. Treat a specific OpenAI or Google version here as a lead to verify, never as a fact.

## Tiers by provider

| Tier | Anthropic | OpenAI | Google |
| --- | --- | --- | --- |
| **Judge** (strongest reasoning) | Claude Fable or Claude Opus, the newest available (seen: Fable 5.2, Opus 5.5) | The model the provider lists first under "flagship" (seen in different sources: GPT-6 Astra; GPT-5.6 Sol) | The newest Gemini flagship or Pro model (seen: Gemini 4 Argon; Gemini 3.1 Pro) |
| **Builder** (strong, mid price) | Claude Sonnet, the newest available (seen: Sonnet 5.5) | The cost-balanced model one step below the flagship (seen: GPT-6.1 Sol; GPT-5.6 Terra) | Gemini Flash, the newest available (seen: Gemini 3.8 Flash) |
| **Runner** (fast, cheap) | Claude Haiku, the newest available (seen: Haiku 5.5) | The mini or nano model of the current generation (seen: GPT-5.4 mini, GPT-5.4 nano; a "Luna" low-cost tier) | Gemini Flash-Lite, the newest available |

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

Rung 3 of the ladder in the skill moves across a row of the table: an unavailable judge at one provider is replaced by the judge at another the user has access to, never by a lower tier at another provider while the same provider's builder is still available at its highest reasoning setting (rung 2 comes first).

| Wanted | First fallback (same provider) | Second fallback (other provider, same tier) | Last resort |
| --- | --- | --- | --- |
| Judge | Builder at its highest reasoning setting | Another provider's judge | The session's model in a fresh context, with the weaker review stated in the report |
| Builder | Judge (costs more, loses nothing) | Another provider's builder | The session's model |
| Runner | Builder | Another provider's runner | The session's model |

Note the asymmetry: a missing builder or runner falls **up**, because quality is preferred over cost. Only a missing judge falls down, and that is the case the report must state.

## Rough cost shape

Exact prices are on the pages above and change often, including announced introductory prices that end on a fixed date. The ratios are steadier: within one provider the judge tier has typically cost about three to five times the builder per token, and the builder about three to ten times the runner†. Output tokens cost several times input tokens, and reasoning or thinking tokens are billed as output, so a judge step that thinks at length costs more than its visible answer suggests.

† From recollection of several pricing generations, not from a current price list. Use it to rank options, not to budget.

## What a design pass costs, as a shape

One measured run of `design-pass` on a single small static page, two rounds, builder-tier session with judge-tier reviewers: about 2.50 US dollars. One round: about 1.80. A real screen with a build, tests and sign-in will cost more, mostly from what the reviewers read. `--review-only` runs one judge call instead of two to four and changes no code.
