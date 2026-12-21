> As of 21 December 2026. Setting names and commands change with Claude Code releases: check each against the installed version's documentation (permissions, hooks, sandboxing, auto mode, Claude Code on the web) before proposing it.

# The ten points, and where each one lives

Taken from the Claude Code team's "Rethinking Claude Code best practices" (December 2026) and checked against the Claude Code documentation on the date above.

| # | Point | Where it lives | What good looks like |
| --- | --- | --- | --- |
| 1 | Instructions | `CLAUDE.md`, `.claude/rules/`, skills | Only what the code cannot show, plus the command that runs the tests. No folder tour, no capitals for emphasis, every rule with its reason. A rule that cannot be broken is a deny rule, a hook or a CI check. `/doctor prompt-audit` finds what the current model no longer needs. |
| 2 | Auto mode | `~/.claude/settings.json`, key `autoMode` (`environment`, `allow`, `soft_deny`, `hard_deny`) | Old allow rules pruned (`/permissions`): a specific one skips the classifier. Trusted repositories and hosts described in `autoMode.environment`, with `"$defaults"` kept in every list. Not read from the repository; not carried to a cloud session. `/auto-mode-setup` drafts it. |
| 3 | Deny rules | `.claude/settings.json`, `permissions.deny` | A `Read` rule for every ignored file that holds a secret; `Bash` rules for commands that discard uncommitted work, merge, publish, deploy or delete data. Keys in the home folder get a `Read` rule in the author's own settings. A `Bash` rule matches the text of the command only. |
| 4 | Sandbox | The author's own settings, key `sandbox` | `enabled` and `failIfUnavailable` true; `allowUnsandboxedCommands` and `autoAllowBashIfSandboxed` false; a deny entry under `credentials.envVars` for each token exported in the shell. Tests need an env file with fake values first. Not available on native Windows. |
| 5 | Cloud environment | claude.ai, per environment | Limited network access with only the domains needed; a setup script under about five minutes; test values as environment variables; real keys only as network secrets with the smallest scope. |
| 6 | Checks | The repository | Acceptance tests the author reviewed before any code; a `verify` skill recorded by `/verify`; one check script that runs from a fresh clone on Ubuntu, starts its own services, stays fast and exits with an error if anything fails. |
| 7 | Stop hook | `.claude/settings.json`, `hooks.Stop`, and its script | A command hook that runs the check script in a cloud session and exits 2 with the failure while it fails, with one line on stdout, giving up after three tries. `Edit` deny rules protect the hook folder, the settings files, the check script and the acceptance tests. |
| 8 | CI | `.github/` and GitHub settings | The check script on every pull request, plus what is too slow for the hook, in a job without conditions or deploy secrets. Code owners for every file that decides what passes and for the risky paths. The default branch requires a pull request, that job by name, a code owner review, resolved conversations and an up-to-date branch, for admins too. |
| 9 | Review | `REVIEW.md`, and a reviewer on pull requests | What failure means here; a file and a line as evidence; skip what CI checks; style findings capped. A reviewing agent that did not write the code, and a limit on rounds. |
| 10 | Project threads | Project instructions, `CLAUDE.md` | Cloud threads do not load the repository's deny rules or hooks. The instructions say what done means and what is off limits; CI has to catch the rest. |

## What reaches where

| | Own machine | Cloud session, one repository | Project thread in the cloud |
| --- | --- | --- | --- |
| `CLAUDE.md` at the root | Yes | Yes | Yes |
| Deny rules and hooks in the repository | Yes | Yes | No |
| Skills in the repository | Yes | Yes | Usually |
| The author's own settings (`autoMode`, sandbox) | Yes | No | No |
| CI on the pull request | Yes | Yes | Yes |
