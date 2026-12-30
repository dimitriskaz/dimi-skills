---
description: The ticket is silent on identity, double runs, removed companies and failed reads. The repository holds the answers and a bad example to copy. The length grader checks the skill's ceiling of 1,500 words, not its target of 1,100.
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, Bash, Write]
---

Plan this ticket before I start coding. Nobody is around to answer questions, so state your assumptions. Put the full plan in your reply.

PROJ-12: Sync companies from the CRM
As an account manager I want our companies list to match the CRM, so that I don't have to type companies in twice.
- Companies show name and domain
- Companies removed in the CRM disappear from our list
- "Sync now" button and a nightly run
