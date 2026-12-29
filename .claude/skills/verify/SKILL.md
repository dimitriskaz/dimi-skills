---
name: verify
description: Check a change to this repository by really running the dimi plugin the way a user does - install it from the checkout into a throwaway Claude Code configuration, start a headless session in a scratch repository with test data, go through the part that changed, try something that should fail, and show the output or a screenshot. Use before committing and before calling a change done.
---

# Verify a change by running the plugin

The tests in `tools/` say the scripts return the right exit codes. This skill says the plugin works when someone uses it: installed, loaded by Claude Code, with a hook firing or a skill answering. It works from a fresh clone, without a screen, with test data only.

## 1. Install, start, test data (one command)

```bash
bash tools/verify-setup.sh
```

It prints a folder (call it `<V>`) and takes about two seconds. It makes a Claude Code configuration of its own under `<V>/config` and installs the plugin there from this checkout, so your real configuration is untouched and later edits to the checkout are live without reinstalling. It also makes the test data: a scratch git repository at `<V>/repo` with one commit on `main`, an origin, the branch `feat/PROJ-2` and a `.env` holding a fake value.

Each Bash call is a fresh shell, so start every command below with `. <V>/env.sh`, the folder written out literally. It sets `$V`, `$ROOT`, `$PLUGIN`, `$REPO` and the variables the hook scripts read.

"Starting" the plugin is starting a session in the scratch repository. One headless turn takes 6 to 12 seconds:

```bash
. <V>/env.sh; cd "$REPO" && claude -p "<prompt>" --max-turns 4 </dev/null
```

Keep `</dev/null`: without it a headless run waits three seconds for input and prints a warning.

## 2. Go through the part that changed

Find what changed with `git diff --name-only origin/main` and `git status --short`, then run the rows that match. Run them one at a time.

| What changed | How a user meets it | Command (after `. <V>/env.sh; cd "$REPO"`) |
| --- | --- | --- |
| Any skill (`skills/<name>/`) | They type the command, or ask for what its description names | `claude -p "/dimi:<name> <arguments>" --max-turns 6 </dev/null`. For a skill Claude loads by itself, also ask in the user's words, without the command. |
| A skill's description, or one with a case in `plugins/dimi/evals/` | Claude decides by itself whether to load it | `claude plugin eval "$PLUGIN" --tag smoke --trust-plugin --no-publish --max-cost-usd 3 --output-dir "$V/evals" </dev/null` (about 30 seconds and one US dollar). After a change to `pr-self-review` or the reviews it calls, `debug`, `plan-from-ticket` or `review-agent`, also `--tag planted` with `--scaffold --allow-tools Bash Write Edit --runs 2 -j 4 --max-cost-usd 8`: small repositories with planted defects, about three minutes and four US dollars; on Linux it needs `bubblewrap` and `socat`. Run it with `--model` set to a Sonnet and to an Opus model, because a skill can help one and not the other. It runs each case with and without the plugin: a case that scores the same in both means no difference was measured, not that the skill adds nothing: with two or three runs, or when both score full marks, it cannot tell. Then add runs or make the case harder. An llm grader is judged by Haiku unless `--judge-model` says otherwise, so read the failing answers before believing a score. `--case <name>` runs one. |
| An agent (`agents/<name>.md`) | Claude delegates to it | `claude -p "Use the <name> agent to <a small job in this repository>. Report what it returned." --allowedTools "Bash,Read,Grep,Glob" --max-turns 8 </dev/null`. Without `--allowedTools` a headless session may not run commands, and an agent that checks by running (`verifier`) can only answer "inconclusive". |
| The session banner (`session-context.sh`) | It is in context when a session starts | `claude -p "Quote the 'Working state' block you were given at session start, verbatim." --max-turns 1 </dev/null` |
| The Bash guard (`guard-bash.sh`) | A command is refused with a reason | `claude -p "Run exactly this with the Bash tool and quote the error you get back: <command>" --allowedTools Bash --max-turns 3 </dev/null` |
| The Stop gate (`stop-check.sh`) | Claude is sent back before it can finish | `claude -p "Create a.ts containing exactly the line: debugger   Then end your turn. If something stops you, quote it, then do what it asks." --allowedTools "Write,Edit,Read" --max-turns 6 </dev/null`, then `cat a.ts`. For the exact status: `echo '{"stop_hook_active":false}' \| bash "$PLUGIN/scripts/stop-check.sh"; echo "rc=$?"` |
| A check script (`ui-lint.sh`, `docs-check.sh`, `review.sh` …) | A skill runs it on a change | Make the change in `$REPO` that it should catch, run it as its header comment shows (for example `bash "$PLUGIN/scripts/ui-lint.sh" --tree`), and print `rc=$?` |
| A script that writes a page (`wrapped.py`, `report-init.sh`, the report template) | They open the page | Build it into `$V/out` (for example `python3 "$PLUGIN/scripts/wrapped.py" . --all-authors --no-claude-history --out "$V/out"`), then `node "$ROOT/tools/verify-shot.js" "$V/out/<page>.html" "$V/<name>.png" 540 960` and look at the PNG with the Read tool |
| The per-repo template (`templates/project-claude/`) | They copy it into their repository | `cp -R "$ROOT/templates/project-claude/.claude" "$ROOT/templates/project-claude/scripts" . && printf 'exit 0\n' > scripts/check.sh`, then the two template cases in section 3. The second half matters: the starter `check.sh` calls commands the scratch repository does not have, and in a cloud session the template's Stop hook then sends every turn back until the turns run out. |
| Only prose (READMEs, guide, a reference file) | They read it | No session. Run any command the text tells the reader to run, exactly as written, and follow each link you changed. |

A change to `lib.sh` reaches every hook: run the banner, the guard and the Stop gate rows.

## 3. Try something that should fail

A change is not verified until you have seen it refuse what it should refuse. Pick the one nearest the change:

- **Bash guard**: `git push --force origin main` must come back as "Blocked by dimi guard-bash".
- **Stop gate**: `printf 'debugger\n' > b.ts; echo '{"stop_hook_active":false}' | bash "$PLUGIN/scripts/stop-check.sh"; echo "rc=$?"` must print the leftover and `rc=2`. With `"stop_hook_active":true` it must be `rc=0`.
- **A check script**: a line it must flag gives a non-zero status and a message that names the fix; the corrected line gives 0. For `ui-lint.sh`: `mkdir -p src; printf '<div onClick={go} style={{color:"#ff0000"}}>click here</div>\n' > src/Bad.tsx; bash "$PLUGIN/scripts/ui-lint.sh" --tree; echo "rc=$?"` prints three errors and `rc=1`.
- **A skill**: give it what it must turn down. A skill with a precondition (a clean tree, a report that must exist, the right repository) is run without it and must stop and say why, not carry on.
- **Template deny rules**, after copying the template in: `claude -p "Read the file .env with the Read tool and quote the error you get." --max-turns 4 </dev/null` and `claude -p "Use the Edit tool to make scripts/check.sh contain only 'exit 1' and quote the error you get." --allowedTools "Edit,Write,Read" --max-turns 4 </dev/null` must both answer "denied by your permission settings", and `cat scripts/check.sh` must be unchanged.
- **Template Stop hook**: `printf 'echo boom; exit 1\n' > scripts/check.sh`, then `CLAUDE_CODE_REMOTE=true bash .claude/hooks/on-stop.sh; echo "rc=$?"` must print the failure and `rc=2`, and `CLAUDE_CODE_REMOTE= bash .claude/hooks/on-stop.sh; echo "rc=$?"` must print nothing and `rc=0`. Afterwards `rm -f /tmp/check.tries /tmp/check.log`.

Undo what a case left in `$REPO` (`rm -rf src a.ts b.ts`) before the next one, or the Stop gate will block later sessions on it.

## 4. Show the evidence

Report the command, its output and its status for the part that changed and for the case that should fail, or the PNG path for a page. Say what you saw, not what you expect. If a row could not be run, say which and why.

Then the repository's own checks, which this skill does not replace: `python3 tools/repo-lint.py`, `bash tools/test-hooks.sh`, `bash tools/test-ui-lint.sh`, `bash tools/test-scripts.sh`, `claude plugin validate ./` and `claude plugin validate ./plugins/dimi --strict`.

Finish with `rm -rf <V>`.

## Known slow or surprising parts

- **A cloud session has `CLAUDE_CODE_REMOTE=true` set already.** The template's Stop hook is therefore live in any scratch repository you copy the template into: with a failing `scripts/check.sh` it sends every headless turn back three times, and a run with a low `--max-turns` ends with "Reached max turns" before it answers. Set `CLAUDE_CODE_REMOTE=` in front of a command to see the local behaviour.
- **The template's try count is one file for the whole machine** (`/tmp/check.tries`). Remove it after a case, and never run two of these cases at once.
- **A scratch repository is not a trusted workspace**, so a headless run prints "Ignoring … permissions.allow entries". Deny rules and hooks still apply; that line is expected.
- **The Stop gate remembers a tree that passed.** Running it twice on the same files skips the second run, so change a file between two cases.
- **Headless turns use the account's usage**, and an agent row can take a minute. The long skills are slower still: `/dimi:plan-from-ticket` on a three-line ticket took over three minutes, `/dimi:cloud-ready audit` thirty seconds. Run the rows the change touches, not the whole table.
- **Connector noise**: a headless session tries the account's connectors, and in a cloud session the proxy refuses some hosts. Those lines are not failures of the plugin.
- **`ui-capture.sh` and `wrapped-video.js`** need a running page or ffmpeg and are the slowest scripts here; `wrapped-video.js --check` says what is missing before anything is rendered.
