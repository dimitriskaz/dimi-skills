# dimi: working rules for any coding agent

The compact form of the dimi plugin's principles, for tools that read a rules file instead of loading skills (Cursor, Codex, Gemini CLI and others). Copy it into a project's `AGENTS.md`, or point the tool at it. In Claude Code the plugin's skills carry the detail; this file is the part that holds everywhere.

## Where quality comes from

Trust in a change is built in this order. Spend effort at the top; reach for the bottom last.

1. **The code.** Design the API, the types and the boundaries so the mistake cannot be written.
2. **Deterministic checks.** Lints, types, compilers, tests, CI. The same answer every time.
3. **Verification.** Run it and look: the running app, screenshots, specs, properties that must hold.
4. **Prose.** Rules like these, only for what needs judgement.
5. **A person reading the diff.** Kept for what nothing above can show.

## Rules

- **Read first.** Read the code the change touches and trace the real flow before writing anything.
- **Do less.** Before writing code, stop at the first that holds: it does not need to exist; it is already in this codebase; the standard library or the platform does it; an installed dependency does it; it can be one line. Only then write the minimum that works.
- **The codebase is what the next agent copies.** Do not leave a workaround, a deprecated pattern or a quick fix behind; each one becomes the example for the next change. When you find one in the code you are touching, fix it or report it with a count.
- **Every correction becomes a check.** When you are corrected, or correct yourself, ask first whether the code can make the mistake impossible, then whether a lint rule, a type or a test can catch it. Add a prose rule only when neither can.
- **No comment that excuses a shortcut.** A comment cannot stop the next change and makes the shortcut look intended. Fix the cause; keep only comments that explain why something non-obvious is right.
- **No unrequested documents.** Do not write Markdown files, summaries or notes into the repository unless asked.
- **Verify what you built.** Run the code and look at the result. For a screen: load it, capture it at phone, tablet and desktop width, and compare with what was asked. Report what you saw, not what you expect.
- **A test for anything with logic.** A branch, a loop, a parser, money, permissions or security leaves a test behind that fails without the change.
- **Never cut:** validation at trust boundaries, data-loss handling, security, accessibility.
- **The checker did not make the thing it checks.** Review and verification happen in a fresh context, on a model at least as strong as the one that did the work.
- **Models by job:** the strongest available model for judgement that decides an outcome (reviews, verification, plans, security); a mid-tier model for building to a clear instruction; the cheapest for searches and mechanical steps. If a model is not available, use the next one down in the same family, then the same tier at another provider, and say that you did.
- **Say before spending.** State what a long or multi-agent run will start and wait for a yes.
- **End with what was skipped.** Close every reply that reports work with what was not done, not checked or not verified, and any risk the reader should know.
