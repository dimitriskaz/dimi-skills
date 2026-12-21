---
name: cloud-ready
description: Check whether a repository is set up for long, unattended Claude Code sessions (a cloud session left running, a Project thread, an overnight run) and close the gaps - instructions that only say what the code cannot, deny rules for what cannot be undone, a Stop hook that runs the repository's checks, CI and code owners that guard those checks, a review file, and the settings only the author can change. Reports have, missing and to check by hand for ten points, the three riskiest gaps first.
when_to_use: "Triggers: /dimi:cloud-ready, \"set this repo up for cloud sessions\", \"can I leave Claude running on this\", \"is this repo ready for long-running sessions\", \"set up for unattended runs\"."
argument-hint: "[audit | fix]"
disable-model-invocation: true
allowed-tools: Read Grep Glob Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(git status *) Bash(git ls-files *) Bash(gh api *) Bash(gh repo view *)
---

# Ready for sessions nobody watches

When nobody approves each command or reads each change, something else has to steer, approve, refuse and check. The model and auto mode take the first two. This skill looks at the last two, which the repository and the author's settings have to carry: what is refused whatever the model decides, and what has to pass before anything merges.

Mode: `$ARGUMENTS` (`audit`, the default, changes nothing; `fix` proposes changes one at a time).

## State

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/cloud-ready.sh`

Each line is `have`, `missing` or `check` (something a script cannot see), numbered by the ten points in [references/settings.md](references/settings.md). That file holds the setting names and is dated: Claude Code changes fast, so where it and the installed version's documentation disagree, the documentation wins; say so.

## 1. Audit

Take the state as found; do not re-derive what it already says. Then read what it cannot judge:

- **Instructions** (`CLAUDE.md`, `.claude/rules/`, the repository's own skills): does each line say something the code cannot show? Flag folder tours, step-by-step instructions that are a goal in disguise, rules with no reason, and rules that cannot be broken but live only in prose (`/dimi:compound audit` sorts those).
- **What cannot be undone here.** Read the scripts, the CI configuration and the README for commands that publish, deploy or delete data, and check each has a deny rule. Say which other spellings of the command the rule would not match: a Bash rule only sees the text of a command.
- **The checks.** Does the check script run from a fresh clone, start what it needs, and finish in about two minutes? Is anything it should run left only to a person?
- **Branch rules**, read-only, when `gh` is signed in: whether the default branch requires a pull request, the CI job by name, and a code owner review, and whether that holds for admins.

Secrets stay closed. Never open `.env` files, key files or `~/.claude.json`. Ignored files are named by the state script, not read. From the author's own settings only the presence of a key is reported.

Ask what cannot be found, one question at a time with a best guess: what cannot be undone here, which paths are risky, who reviews, whether a merge or a comment can start a deploy, and which task goes first and what done means for it.

Report one table (point, have, missing, not applicable), then the three riskiest gaps and why each is one. A small setup the author understands is better than a complete one.

## 2. Fix (only in `fix` mode, or when the author says go)

Work on a new branch, after checking the tree is clean. Riskiest gap first. For each change: two sentences on what it protects against, the diff, and a yes before it is written.

- Missing files come from the per-repo starter, `${CLAUDE_PLUGIN_ROOT}/../../templates/project-claude/` when this plugin was installed from a checkout, else from the same folder of the dimi-skills repository: the Stop hook and its script, the check script, the workflow, the code owners file, the review file. Translate their commands to this repository's stack; a starter left with placeholders is a gap, not a fix.
- The verify skill is not copied: run `/verify` once and commit what it records. A placeholder there would replace a working command.
- Add deny rules last and in one edit. They apply at once and will block the session's own edits to the files they protect.
- Leave to the author, as a list with the exact snippet or steps: pushing, GitHub branch rules and environments, their own settings (`autoMode`, the sandbox, deny rules for keys in the home folder), the cloud environment and its network secrets.

If something is blocked, say what to do; do not work around it.

## 3. Show that it works

In a fresh clone in a temporary folder, so no ignored file is present: run the Stop hook script once as it is and once with a test broken on purpose, with the cloud variable set (`CLAUDE_CODE_REMOTE=true`). The statuses are 0 and then 2. Remove the try count it leaves in the temporary folder. Use only fake secrets and nothing that publishes, pushes or deploys.

## 4. End with what the author does next

The commands to run themselves (`/doctor prompt-audit`, `/permissions`, `/auto-mode-setup`, `/install-github-app`), what to set on GitHub and on claude.ai, the values for the cloud environment, a filled-in task prompt for the first run (the starter's `prompt.txt`), and what could not be checked.
