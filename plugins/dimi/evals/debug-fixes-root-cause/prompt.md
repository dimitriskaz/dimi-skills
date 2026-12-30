---
description: The symptom is in the batch, the cause is a cached dictionary changed in place, and the public price page is hit by it too.
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, Bash, Write, Edit]
---

Last night's invoice batch undercharged some EU customers. Order 812 (standard tier, one desk) came out as 180.00 instead of 200.00, but when I run that order alone it is right. Find out why and fix it, and include the final diff in your reply. Tests: `python3 -m unittest discover -s tests`
