# dimi-skills

A Claude Code plugin marketplace with one plugin, `dimi`: a reviewer-grade development loop (skills, agents, hooks) and forward-deployed engineering know-how for LLM agents. One rule: generic, reusable know-how only. Anything specific to a repository or a client lives in that repository (`.claude/rules/`, `CLAUDE.md`, `.claude/fde-client-profile.md`).

## What you get

| Half | Skills | Also |
| --- | --- | --- |
| **Development loop** | `help`, `grill-me`, `plan-from-ticket`, `ui-design`, `ui-states-review`, `agent-ui-review`, `ui-critique`, `ux-copy`, `accessibility-audit`, `design-pass`, `tidy`, `pr-self-review` (+ `pr-correctness-scalability-review`, `pr-structure-review`, `pr-security-data-review`), `commit-push-pr`, `address-review`, `compound`, `debug`, `decision-log`, `cloud-ready`, `walkthrough`, `prose` and `model-routing` (background), `release-notes`, `report`, `build-report`, `wrapped`, `poc`, `port`, `agent-tool-design`, `agent-bootstrap`, `agent-evals` | 7 agents (`explore`, `reviewer`, `design-reviewer`, `verifier`, `spec-writer`, `implementer`, `debugger`); 5 hooks (format on edit, Stop gate, Bash guard, session banner, session-end note); check scripts the skills run instead of asking a model to remember (`ui-lint.sh` for added UI lines, `ui-capture.sh` for screen captures and their comparison); `AGENTS.md`, the same principles in compact form for tools that read a rules file |
| **Agent engineering** | `harness-reference`, `review-agent`, `harden-mcp`, `client-profile`, `refresh-harness` | reference library with "as of" dates; rubrics with tested fix patterns |

They compose: `pr-self-review` calls `review-agent`/`harden-mcp` when a diff touches agent or MCP code; `agent-bootstrap` reads `harness-reference`; every skill honours `.claude/fde-client-profile.md`. Details: [plugins/dimi/README.md](plugins/dimi/README.md) and [docs/guide.md](docs/guide.md).

## Install

In a Claude Code session:

```
/plugin marketplace add dimitriskaz/dimi-skills
/plugin install dimi@dimi-skills
```

Or from a shell:

```
claude plugin marketplace add dimitriskaz/dimi-skills
claude plugin install dimi@dimi-skills --scope user       # follows you to every repository; never committed into client code
claude plugin install dimi@dimi-skills --scope project    # team repositories: commit enabledPlugins so collaborators get it (see templates/project-claude)
```

Install at **user** scope by default. Use **project** scope in team repositories where everyone should get the same gate — and copy `templates/project-claude/` in too, because a plugin cannot carry permissions or `.claude/rules/`. The repository is public, so no GitHub login is needed to add the marketplace. Cloud sessions do not load plugins by themselves; install and use it from the terminal, VS Code or the desktop app (installed by hand in a cloud session it works the same). What the template puts in the repository does travel to a cloud session: its deny rules, a Stop hook that runs `scripts/check.sh`, and `REVIEW.md`.

### Updates and pinning

- Third-party marketplaces do not auto-update by default. Turn it on in `/plugin` → Marketplaces, or update manually: `claude plugin marketplace update dimi-skills`, then `claude plugin update dimi@dimi-skills`.
- The `version` in `plugins/dimi/.claude-plugin/plugin.json` controls updates: users stay on a version until it is bumped.
- To pin to a release, add the marketplace with a ref: `/plugin marketplace add dimitriskaz/dimi-skills#v1.8.0`.

## Using it on a repository

1. Install at project scope and copy [`templates/project-claude/`](templates/project-claude/README.md) into the repo (permissions, `enabledPlugins`, starter `.claude/rules/`, `CLAUDE.md` snippet, and for cloud sessions a Stop hook with `scripts/check.sh`, a CI workflow that runs it, `REVIEW.md`, `CODEOWNERS` and a `prompt.txt` for unattended runs). Set the plugin options: `/plugin` → dimi → **Configure options** (ticket regex, default branch, typecheck script, Python lint command, local checks line).
2. Not sure which skill fits? `/dimi:help [task]` lists them all, including the manual-only ones Claude cannot see on its own.
3. Per ticket: `/dimi:plan-from-ticket` → `/dimi:grill-me` (optional, pressure-test the plan; it also works on a fresh idea before planning) → build (`/dimi:ui-design` for a new screen) → `/dimi:ui-states-review` (UI; plus `/dimi:agent-ui-review` for chat or agent screens; `/dimi:ui-critique`, `/dimi:ux-copy` and `/dimi:accessibility-audit` when the screen needs a design, copy or accessibility pass; `/dimi:design-pass` to review and fix a built screen in one bounded run) → `/dimi:tidy` → `/dimi:pr-self-review` → `/dimi:commit-push-pr` → paste the review into `/dimi:address-review` → `/dimi:compound`. Something red at any point: `/dimi:debug`.
4. The hooks run on their own: format on edit, Stop gate, Bash guard, session banner, session-end note. If Claude feels slow or several shells appear, read [docs/guide.md](docs/guide.md) → "If Claude feels slow".

## Demo branch and productionising (FDE)

A long-lived demo branch is normal on an engagement. Keep it honest with `/dimi:poc`: `init` once, `mark` every shortcut (`DEMO-ONLY(<feature>): why`), `push` straight to the shared demo branch behind a light gate, `sync` the default branch in by merge (never rebase), `ledger` to set a row by hand, `status` for what is demo-only, owed, in review or ported. When a feature is ready for production, `/dimi:port <feature>` computes the real delta, builds a local integration worktree of main plus your open PRs, classifies each hunk as reuse / rewrite / drop, picks the base (main, or stacked one level on the PR it depends on) and hands the build to the normal loop. The marker can never reach main: `pr-self-review` fails on it.

## Using it on a client engagement

1. In the client repository, run `/dimi:client-profile <client name>` to create `.claude/fde-client-profile.md`. Commit it: it is part of your handover.
2. Work normally. `harness-reference` loads when Claude works on agent code and applies the client profile's rules first; `/dimi:agent-bootstrap` scaffolds a new agent against those constraints.
3. Before milestones, run `/dimi:review-agent` and, if the project has an MCP server, `/dimi:harden-mcp`.

Keep client-specific skills (deploy steps, runbooks, conventions) in the client repository's `.claude/skills/`, not here.

## Repository layout

```
.claude-plugin/marketplace.json      marketplace definition (one plugin: dimi)
docs/guide.md                        what every development-loop file is and why; habits and settings beyond the plugin
templates/project-claude/            per-repo starter: settings (permissions, enabledPlugins, cloud Stop hook), rules/, scripts/check.sh,
                                     REVIEW.md, CODEOWNERS, CLAUDE.md.snippet
plugins/dimi/
  .claude-plugin/plugin.json         manifest with userConfig options; bump version per release
  CHANGELOG.md · README.md
  skills/                            38 skills (33 development loop and agent building, 5 agent engineering)
  agents/                            explore, reviewer, design-reviewer, verifier, spec-writer, implementer, debugger
  evals/                             7 cases for `claude plugin eval` (3 smoke, 4 with planted defects)
  hooks/hooks.json                   5 hook registrations → scripts/
  scripts/                           5 hook scripts (format-file, stop-check, guard-bash, session-context, session-end-note),
                                     review helpers (review.sh), wrapped.py and wrapped-video.js (the wrapped skill), shared lib.sh, state/ (skills' pre-computed state)
```

## Maintaining

- Validate before merging: `python3 tools/repo-lint.py`, `bash tools/test-hooks.sh`, `bash tools/test-ui-lint.sh`, `bash tools/test-scripts.sh`, `claude plugin validate ./` and `claude plugin validate ./plugins/dimi --strict`. The `checks` workflow (`.github/workflows/checks.yml`) runs them on every pull request. The three test scripts also run on macOS for every push to `main`, and for a pull request that changes a script, a hook, a template or `tools/` (`tools/ci-os.sh` decides).
- `tools/test-ui-lint.sh` checks every `ui-lint.sh` rule against lines that must and must not trigger it.
- `tools/test-scripts.sh` runs the scripts the skills call (`review.sh`, `docs-check.sh`, `decision-log.sh`, `wrapped.py`, `state/cloud-ready.sh`) against scratch repositories, each with a case it must pass and one it must refuse. It also tests `repo-lint.py`, `registry-versions.py` and `ci-os.sh`.
- `plugins/dimi/evals/` measures whether skills help, with and without the plugin: `claude plugin eval ./plugins/dimi --tag smoke` takes about 30 seconds and one US dollar. The `planted` cases need more flags; see `.claude/skills/verify/SKILL.md`.
- `tools/test-hooks.sh` runs the Stop gate and the Bash guard against scratch git repositories, once per JSON reader (jq, python3, node) and once with none. The other hook scripts are still dry-run by hand (see the guide's "Testing the hooks"); a broken Stop hook blocks every turn for every user.
- Check a change by running it: `/verify` in this repository follows `.claude/skills/verify/SKILL.md`. `bash tools/verify-setup.sh` installs the plugin from the checkout into a throwaway configuration with a scratch repository, and the skill says which headless session or script to run for each kind of change and what must be refused.
- Refresh dated facts monthly (the first working day): `/dimi:refresh-harness` from a clean checkout of this repository. `python3 tools/registry-versions.py` shows in seconds which quoted package versions have moved.
- One plugin, one version: every release bumps `plugins/dimi/.claude-plugin/plugin.json`, adds a `CHANGELOG.md` entry and is tagged `v<version>`.
- See [CLAUDE.md](CLAUDE.md) for authoring conventions.
