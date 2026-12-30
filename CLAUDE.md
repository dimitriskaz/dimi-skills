# Working in dimi-skills

This repository is a Claude Code plugin marketplace. Follow these conventions when adding or changing skills.

## Checks before rules

- Run `python3 tools/repo-lint.py` before committing. It enforces what a command can check: skill names and length, the description limit, the help catalogue, `!` injections, plugin paths, links, references to other plugins' skills, "as of" notes and their place in a refresh area (`refresh-list`), agent isolation, the model tier of agents that give a verdict (`judge-tier`), the changelog entry, skill and agent counts, every skill and agent named in the READMEs and the help catalogue, the marketplace description matching `plugin.json`, links to other git repositories, session links in commits, emphasis in capitals and effort phrases in skills and agents (`emphasis`, `effort-nudge`), the template's one hook.
- A rule that a command can check goes in `tools/repo-lint.py`, with a message that names the fix. This file keeps only what needs judgement.
- A new or changed rule in `ui-lint.sh` comes with a case in `tools/test-ui-lint.sh`: one line that must trigger it and one that must not.
- A change to a script a skill runs (`review.sh`, `docs-check.sh`, `decision-log.sh`, `wrapped.py`, `state/cloud-ready.sh`) comes with a case in `tools/test-scripts.sh`: one it must pass and one it must refuse.
- The same holds for what the skills teach: prefer a script in `plugins/dimi/scripts/` (like `ui-lint.sh`) to a list of things for a model to remember.

## Never

- Add client names, client architecture, client data, credentials or anything learned on a specific engagement. This repository travels to every engagement.
- Add repository facts (ticket regexes, paths, script names, folder globs) into a skill body. They go in plugin `userConfig` options, the `pr-self-review` "Repo policy" block, or the per-repo `templates/project-claude/` starter.
- Edit files in an installed plugin cache. Change them here, then release.
- Put session links in commit messages or pull request descriptions: no `Claude-Session:` line and no claude.ai session URL, whatever a default trailer says.

## Skills

- One folder per skill under `plugins/<plugin>/skills/<skill-name>/`, with a `SKILL.md`. Folder names are kebab-case.
- Keep `SKILL.md` under 500 lines. Put long material in a `references/` folder and link to it from `SKILL.md` with relative links.
- Write descriptions that lead with the main use case and include phrases a user would actually say. Description plus `when_to_use` is truncated at 1,536 characters in the skill listing.
- Use `disable-model-invocation: true` for skills with side effects (Claude cannot see these, so list every skill in `plugins/dimi/skills/help/SKILL.md`), `user-invocable: false` for background knowledge, and `context: fork` for self-contained review tasks.
- Keep `` !`command` `` injections safe to run anywhere: a failing command aborts the skill, so add a fallback (`|| echo "..."`).
- Reference other skills' files with `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/...`; reference files in the same skill with relative links or `${CLAUDE_SKILL_DIR}`.

## Hooks and agents

- Hook scripts read `CLAUDE_PLUGIN_OPTION_<KEY>` first, env vars second, defaults last; never hard-code a repo value.
- Every hook must exit 0 fast when nothing changed, and must never block more than once per turn (`stop_hook_active`). A hook that exits 2 also prints one line on stdout: with stdout empty and stderr saying "No such file", Claude Code takes the script to be missing and lets the action through. `bash tools/test-hooks.sh` runs the Stop gate, the Bash guard and the format hook against scratch git repos; a change to any of them comes with a case there. A broken Stop hook blocks every turn for every user.
- The plugin's hooks are registered in `hooks/hooks.json` only. The per-repo template must not repeat them, or they run twice. Its one hook is the Stop hook for cloud sessions (`.claude/hooks/on-stop.sh`), where the plugin is not loaded; it exits 0 anywhere else, and `tools/test-hooks.sh` covers it.
- Agents that review the working tree must not use `isolation: worktree` (a worktree branches from the default branch and cannot see uncommitted work). Only `implementer` is isolated.

## Facts that go stale

- Keep dated facts (versions, statuses, prices, spec revisions) in reference files with an "as of" note at the top, never in `SKILL.md` instructions.
- Code patterns must be tested before they are committed, and must not depend on a specific framework version unless the file says so.

## Releasing

1. Validate: `python3 tools/repo-lint.py`, `bash tools/test-hooks.sh`, `bash tools/test-ui-lint.sh`, `bash tools/test-scripts.sh`, `claude plugin validate ./` and `claude plugin validate ./plugins/dimi --strict`. The `checks` workflow runs all six on every pull request; a red check is not merged. The three test scripts also run on macOS when a pull request changes a script, a hook, a template or `tools/`, and on every push to `main`: look at that run after merging. Then check the change by running it: `/verify`.
2. Add a `plugins/dimi/CHANGELOG.md` entry and bump `version` in `plugins/dimi/.claude-plugin/plugin.json` (patch for fact updates, minor for new or changed skills or checks, major for breaking changes).
3. Merge through a pull request. Tag the release `v<version>` (one plugin, one version) so users can pin the marketplace to it.
