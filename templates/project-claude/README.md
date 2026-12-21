# Per-repo starter (`templates/project-claude/`)

Everything a plugin cannot carry, because it is about one repository:

| File | Why it lives in the repo, not the plugin |
| --- | --- |
| `.claude/settings.json` | Permission allow/deny lists (plugins cannot set permissions), `enabledPlugins` so collaborators get `dimi` on checkout, and one Stop hook for cloud sessions. The plugin registers every other hook. |
| `.claude/hooks/on-stop.sh` | The Stop hook for cloud sessions, where the plugin is not loaded: it runs `scripts/check.sh`, sends Claude back while it fails and gives up after three tries. It exits at once on your own machine, where the plugin's Stop gate does this job. |
| `scripts/check.sh` | Every check that has to pass before a pull request, in one script that the cloud Stop hook, CI and you all run. Replace its commands with the repository's own and keep it under about two minutes. |
| `.github/workflows/checks.yml` | Runs `scripts/check.sh` on every pull request, so a change is checked again whatever its session did. The Stop hook gives up after three tries; this is what still stands between failing code and a merge. |
| `prompt.txt` | The shape of a task handed to an unattended cloud session: what done means, what to do when blocked, what the pull request must say. Fill it in per task; it need not be committed. |
| `REVIEW.md` | What a reviewing agent should treat as a failure here, with style findings capped at five. |
| `.github/CODEOWNERS` | Who must approve a change to the files that decide what passes. It blocks nothing until the default branch's rules require a code owner review. |
| `.claude/rules/*.md` | Path-scoped judgement for this repo's folders. `/dimi:compound` writes here. Globs assume `apps/`, `services/`, `packages/`; adjust. |
| `CLAUDE.md.snippet` | Commands, Speed rules, the core loop, what done means, gotchas — merge into the repo's `CLAUDE.md`. Project threads in the cloud read `CLAUDE.md` but not the settings file, so the done and off-limits lines are repeated there in prose. |

## Install into a repo

1. Copy `.claude/`, `scripts/check.sh`, `REVIEW.md` and `.github/` (`CODEOWNERS`, `workflows/checks.yml`) into the repo root (merge with any existing `settings.json`; keep theirs if it already has permissions, add `enabledPlugins`, the deny rules and the Stop hook). Start Claude Code from the repo root: the settings file is only read from the folder it starts in.
2. Each collaborator once: `claude plugin marketplace add dimitriskaz/dimi-skills` then `claude plugin install dimi@dimi-skills --scope project`. (Committing `enabledPlugins` turns it on; it does not download it.)
3. `/plugin` → dimi → **Configure options**: ticket regex (`none` for repos without ticket keys), default branch, typecheck script, Python lint command, local checks line, and `demo_branch` if the repo has one.
4. Merge `CLAUDE.md.snippet` into `CLAUDE.md`; run `/doctor`.
5. Check the `paths:` globs in `.claude/rules/*.md` match the repo layout.
6. Add `.claude/.cache/` (the hooks' fallback state directory) and `.claude/worktrees/` (where the `implementer` agent's worktrees live until you `git worktree remove` them) to the repo's `.gitignore`.
7. Put the repository's own commands in `scripts/check.sh`, fill in the bracketed lines of `REVIEW.md`, and set the owner in `CODEOWNERS`. Add the repository's toolchain to `.github/workflows/checks.yml`, then require its `check` job by name and a code owner review in the default branch's rules. For an unattended run: fill in `prompt.txt`, push the branch, `claude --cloud "$(cat prompt.txt)"`, and break a test on purpose the first time to watch the hook send Claude back. To see the cloud hook work, run `CLAUDE_CODE_REMOTE=true bash .claude/hooks/on-stop.sh; echo $?` with a check broken on purpose: it prints the failure and exits 2.
8. Run `/verify` once after a real change and commit the `.claude/skills/verify/SKILL.md` it records: the steps that worked to build, start and drive this project, which later runs and cloud sessions then follow. The template ships no such file on purpose. A `verify` skill at the repo root replaces the bundled `/verify`, so a placeholder would replace a working command with blanks.
9. New session → `/hooks` shows five plugin hooks and this repository's Stop hook, `/agents` seven agents, `/dimi:` autocompletes thirty-four skills (`harness-reference`, `prose` and `model-routing` are background knowledge, not invocable).

The hooks read JSON with `jq`, `python3` or `node`, whichever is on PATH first; with none of them they exit quietly and the session banner says so. The Stop gate keeps its cache in the plugin data directory and falls back to `.claude/.cache/` when the scripts run outside the plugin. The Stop gate never blocks on a missing tool: a package manager or linter that is not installed is reported once as a warning and that check is skipped. The `Agent(fork)` deny rule in `settings.json` has not been tested against `context: fork` skills (`review-agent`, `harden-mcp`); if those fail to start, remove that rule.

## What the settings allow and deny

- **Allow** holds read-only git and `gh` commands and nothing else. In auto mode a specific allow rule runs without the classifier seeing the command, so a rule for a test runner or a linter lets any code that command starts run unchecked. Auto mode already approves the repository's own checks. In manual mode, add the commands you approve often to your own `.claude/settings.local.json`.
- **Deny** holds what cannot be taken back: force pushes, commands that throw away uncommitted work (`reset --hard`, `checkout --`, `restore`, `clean`, `stash drop`), merging a pull request, publishing a package, and reading `.env` and key files. Add the repository's own publish, deploy and delete commands. A Bash rule matches the text of a command only, so `git checkout .` or `sh -c '…'` are not matched; the plugin's Bash guard and the sandbox cover more.
- **Edit deny rules** protect the files that decide what passes: `.claude/hooks/`, `.claude/settings*.json`, `scripts/check.sh` and `tests/acceptance/`. To change one of them, edit it yourself or lift the rule for that change.
- Not carried by this file: what auto mode should trust (`autoMode` is read from `~/.claude/settings.json` only; `/auto-mode-setup` drafts it) and the sandbox (`/sandbox`, your own settings). Deny rules and the hook apply in a cloud session with one repository, not in a Project thread; there the pull request's CI and review have to catch it.
