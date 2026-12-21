#!/usr/bin/env bash
# Tests for the hooks that run on every turn or edit: scripts/stop-check.sh (Stop), scripts/guard-bash.sh (PreToolUse)
# and scripts/format-file.sh (PostToolUse),
# and for the Stop hook the per-repo template adds for cloud sessions.
#
#     bash tools/test-hooks.sh
#
# Each case builds a scratch git repository, feeds the hook the JSON it would get from Claude Code and compares the
# exit status (0 = allowed, 2 = blocked). The whole set runs once per JSON reader the scripts support (jq, python3,
# node), then once with no reader, where every hook must exit 0. Exit status 1 when any case fails.
# Repository tooling, not shipped with the plugin.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
SCRIPTS="$ROOT/plugins/dimi/scripts"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
FAILS=0; RAN=0

# Nothing from the caller's own configuration may leak into the cases.
for v in $(env | sed -n 's/^\(CLAUDE_PLUGIN_OPTION_[A-Z_]*\|GUARD_[A-Z_]*\|STOP_[A-Z_]*\)=.*/\1/p'); do unset "$v"; done
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid

# new_repo: a repository with one commit on main, an origin that has it, and a feature branch checked out.
new_repo() {
  REPO=$(mktemp -d "$WORK/repo.XXXXXX")
  export CLAUDE_PROJECT_DIR="$REPO" CLAUDE_PLUGIN_DATA="$REPO.data"
  (
    cd "$REPO" && git init -q -b main && echo base > base.txt && git add base.txt \
      && git commit -q -m 'chore(PROJ-1): init' && git remote add origin "$REPO" && git fetch -q origin \
      && git checkout -q -b feat/PROJ-2
  ) || { echo "could not create a scratch repository"; exit 1; }
}

# check <name> <expected status> <actual status> [<output> <text the output must contain>]
check() {
  RAN=$((RAN + 1))
  if [ "$2" != "$3" ]; then FAILS=$((FAILS + 1)); echo "FAIL [$READER] $1: expected exit $2, got $3${4:+ | $(printf '%s' "$4" | head -3 | tr '\n' ' ')}"
  elif [ -n "${5:-}" ] && ! printf '%s' "$4" | grep -qF -- "$5"; then FAILS=$((FAILS + 1)); echo "FAIL [$READER] $1: output lacks '$5'"
  fi
}

# stop <name> <expected status> [<text stderr must contain>] [<stop_hook_active>]
stop() {
  local out rc
  out=$(printf '{"stop_hook_active":%s}' "${4:-false}" | bash "$SCRIPTS/stop-check.sh" 2>&1); rc=$?
  check "stop: $1" "$2" "$rc" "$out" "${3:-}"
}

# cloud_stop <name> <expected status> <CLAUDE_CODE_REMOTE> [<text the output must contain>]: the template's Stop hook.
cloud_stop() {
  local out rc
  out=$(CLAUDE_CODE_REMOTE="$3" bash "$ROOT/templates/project-claude/.claude/hooks/on-stop.sh" 2>&1 </dev/null); rc=$?
  check "cloud stop: $1" "$2" "$rc" "$out" "${4:-}"
}

# fmt <name> <expected status> <file> [<text the output must contain>]: the format hook after an edit of <file>.
fmt() {
  local json out rc
  json=$(python3 -c 'import json, sys; print(json.dumps({"tool_input": {"file_path": sys.argv[1]}}))' "$REPO/$3")
  out=$(printf '%s' "$json" | bash "$SCRIPTS/format-file.sh" 2>&1); rc=$?
  check "format: $1" "$2" "$rc" "$out" "${4:-}"
}

# guard <expected status> <command>: the command is passed as JSON, from the scratch repository.
guard() {
  local json out rc
  json=$(python3 -c 'import json, sys; print(json.dumps({"tool_input": {"command": sys.argv[1]}, "cwd": sys.argv[2]}))' "$2" "$REPO")
  out=$(printf '%s' "$json" | bash "$SCRIPTS/guard-bash.sh" 2>&1); rc=$?
  check "guard: $2" "$1" "$rc" "$out"
}

run_cases() {
  # ---------------------------------------------------------------- Stop gate ----
  new_repo; cd "$REPO" || exit 1
  export CLAUDE_PLUGIN_OPTION_PY_LINT_CMD=none   # the lint itself is tested below with a stand-in command
  stop "nothing changed" 0
  echo 'export const a = 1' > a.ts
  stop "a clean change" 0
  stop "the same tree again (cached)" 0
  printf 'export const a = 1\ndebugger\n' > a.ts
  stop "debugger left in a TypeScript file" 2 "Debug leftovers"
  stop "already blocked once this turn" 0 "" true
  echo 'export const a = 1' > a.ts
  echo 'it.only("x", () => {})' > a.test.ts
  stop ".only in a test file" 2 "a.test.ts"
  rm a.test.ts
  mkdir -p e2e && echo 'export const pick = (s) => s.only("x")' > e2e/helper.ts
  stop ".only in a helper that is not a test file" 0
  echo 'breakpoint()' > b.py
  stop "breakpoint() in Python" 2 "b.py"
  echo 'model.fit(x)' > b.py
  stop "fit() in Python is not a leftover" 0
  echo 'console.log("DBG-probe1")' > c.js
  stop "a DBG- probe line" 2 "c.js"
  rm c.js

  new_repo; cd "$REPO" || exit 1
  git checkout -q main; printf 'export const a = 1\ndebugger\n' > old.ts; git add old.ts; git commit -q -m 'chore(PROJ-1): old'
  git fetch -q origin; git checkout -q feat/PROJ-2; git merge -q main
  printf 'export const a = 2\ndebugger\n' > old.ts
  stop "a leftover that predates the branch does not block" 0

  new_repo; cd "$REPO" || exit 1
  echo 'x = 1' > b.py
  export CLAUDE_PLUGIN_OPTION_PY_LINT_CMD='false {files}'
  stop "the Python lint command fails" 2 "Python lint failed"
  export CLAUDE_PLUGIN_OPTION_PY_LINT_CMD='true {files}'
  stop "the Python lint command passes" 0
  echo 'x = 2' > b.py
  export CLAUDE_PLUGIN_OPTION_PY_LINT_CMD='no-such-linter-xyz {files}'
  stop "the Python linter is not installed" 0
  export CLAUDE_PLUGIN_OPTION_PY_LINT_CMD=none

  new_repo; cd "$REPO" || exit 1
  mkdir -p pkg && echo '{"scripts":{"typecheck":"exit 1"}}' > pkg/package.json && echo 'export const a = 1' > pkg/a.ts
  stop "typecheck without installed dependencies is skipped" 0
  if command -v npm >/dev/null 2>&1; then
    mkdir -p pkg/node_modules && echo 'export const a = 3' > pkg/a.ts   # an edit: the skipped run cached this tree as passing
    stop "typecheck fails" 2 "Typecheck failed in pkg"
    echo '{"scripts":{"typecheck":"exit 0"}}' > pkg/package.json
    stop "typecheck passes" 0
    echo 'export const a = 2' > pkg/a.ts
    CLAUDE_PLUGIN_OPTION_TYPECHECK_SCRIPT=none stop "typecheck disabled" 0
  fi

  PLAIN=$(mktemp -d "$WORK/plain.XXXXXX"); cd "$PLAIN" || exit 1
  CLAUDE_PROJECT_DIR="$PLAIN" stop "not a git repository" 0

  # --------------------------------------------------------------- Bash guard ----
  new_repo; cd "$REPO" || exit 1
  guard 0 'ls -la'
  guard 0 'git status'
  guard 0 'git push -u origin feat/PROJ-2'
  guard 2 'git push origin main'
  guard 2 'git push origin feat/PROJ-2:main'
  guard 2 'git push origin :main'
  guard 2 'git push --force origin feat/PROJ-2'
  guard 2 'git push -f origin feat/PROJ-2'
  guard 2 'git push --force-with-lease origin feat/PROJ-2'
  guard 2 'git push origin +feat/PROJ-2'
  guard 2 'git push --all'
  guard 2 'git push --no-verify origin feat/PROJ-2'
  guard 2 'git checkout main && git push'
  guard 0 'echo "remember to git push origin main later"'
  guard 2 'git add -A'
  guard 2 'git add .'
  guard 2 'git commit -a -m "feat(PROJ-2): x"'
  guard 2 'git commit --no-verify -m "feat(PROJ-2): x"'
  guard 2 'git commit -m "no ticket here"'
  guard 0 'git commit -m "feat(PROJ-2): add x"'
  CLAUDE_PLUGIN_OPTION_TICKET_REGEX=none guard 0 'git commit -m "no ticket here"'
  echo 'export const a = 1' > a.ts; echo 'K=v' > .env; echo 'K=' > .env.example
  guard 0 'git add a.ts'
  guard 2 'git add .env'
  guard 0 'git add .env.example'
  guard 2 'git add -f a.ts'
  git add a.ts
  guard 2 'git reset --hard'
  guard 2 'git stash drop'
  git commit -q -m 'feat(PROJ-2): a'; rm .env .env.example
  guard 0 'git reset --hard'
  echo 'export const a = 2' > a.ts
  guard 2 'git checkout -- a.ts'
  guard 2 'rm a.ts'
  CLAUDE_PLUGIN_OPTION_GUARD_WORKING_TREE=0 guard 0 'git reset --hard'
  git checkout -q -- a.ts
  guard 0 'rm a.ts'
  git checkout -q main
  for c in 'git push' 'git push origin' 'git push origin HEAD' 'git push -u origin'; do guard 2 "$c"; done
  git checkout -q feat/PROJ-2
  CLAUDE_PLUGIN_OPTION_DEMO_BRANCH=demo guard 2 'git rebase demo'

  # ---------------------------------------------------------------- Stop gate: what Claude Code reads ----
  new_repo; cd "$REPO" || exit 1
  printf 'debugger\n' > a.ts
  RAN=$((RAN + 1)); [ "$(printf '{"stop_hook_active":false}' | bash "$SCRIPTS/stop-check.sh" 2>/dev/null)" = "Stop gate failed" ] \
    || { FAILS=$((FAILS + 1)); echo "FAIL [$READER] stop: a block must print one line on stdout, or stderr that says 'No such file' reads as a missing script"; }
  stop "second stop in the turn with the leftover still there: released, and said so" 0 "still failing after one retry" true
  rm a.ts
  RAN=$((RAN + 1)); [ -z "$(printf '{"stop_hook_active":true}' | bash "$SCRIPTS/stop-check.sh" 2>&1)" ] \
    || { FAILS=$((FAILS + 1)); echo "FAIL [$READER] stop: a second stop with nothing failing must say nothing"; }

  # ---------------------------------------------------------------- Format hook ----
  # A stand-in eslint in node_modules/.bin: its exit status is what the hook acts on.
  new_repo; cd "$REPO" || exit 1
  mkdir -p node_modules/.bin; echo 'const a = 1' > a.ts; echo x > notes.txt
  eslint_stub() { printf '#!/bin/sh\n%s\n' "$1" > node_modules/.bin/eslint; chmod +x node_modules/.bin/eslint; }
  eslint_stub 'echo "a.ts 1:7 error no-unused-vars"; exit 1'
  fmt "errors left after --fix are shown to Claude" 2 a.ts "no-unused-vars"
  fmt "a file eslint does not cover" 0 notes.txt
  CLAUDE_PLUGIN_OPTION_ESLINT_FIX_ON_EDIT=0 fmt "eslint turned off" 0 a.ts
  eslint_stub 'exit 0'
  fmt "clean after --fix" 0 a.ts
  eslint_stub 'echo "Oops! Something went wrong"; exit 2'
  fmt "a broken eslint config never blocks" 0 a.ts
  fmt "a file that is gone" 0 gone.ts

  # Input that is not what the hook expects must never block.
  RAN=$((RAN + 2))
  printf '' | bash "$SCRIPTS/guard-bash.sh" >/dev/null 2>&1 || { FAILS=$((FAILS + 1)); echo "FAIL [$READER] guard: empty input must exit 0"; }
  printf 'not json' | bash "$SCRIPTS/stop-check.sh" >/dev/null 2>&1 || { FAILS=$((FAILS + 1)); echo "FAIL [$READER] stop: input that is not JSON must exit 0"; }
}

command -v python3 >/dev/null 2>&1 || { echo "test-hooks: python3 is needed to build the hook input"; exit 1; }
READERS=""
for READER in jq python3 node; do
  command -v "$READER" >/dev/null 2>&1 || { echo "test-hooks: $READER is not installed, its run is skipped"; continue; }
  READERS="$READERS $READER"
  export _JSON_TOOL="$READER"   # scripts/lib.sh json_tool keeps a reader that is already chosen
  run_cases
done

# The template's Stop hook for cloud sessions (templates/project-claude/.claude/hooks/on-stop.sh). It reads no JSON.
# It keeps its try count in /tmp/check.tries, as the script a repository copies does.
READER=template
new_repo; cd "$REPO" || exit 1
mkdir scripts; rm -f /tmp/check.tries
printf 'echo "boom from the checks"; exit 1\n' > scripts/check.sh
cloud_stop "a local session never runs the checks" 0 ""
cloud_stop "failing checks send Claude back" 2 true "boom from the checks"
cloud_stop "second failure" 2 true "Checks failed"
cloud_stop "third failure" 2 true
cloud_stop "after three tries Claude may stop" 0 true "still failing after three tries"
cloud_stop "the count starts again" 2 true
printf 'exit 0\n' > scripts/check.sh
cloud_stop "passing checks let Claude stop" 0 true
RAN=$((RAN + 1)); [ ! -e /tmp/check.tries ] || { FAILS=$((FAILS + 1)); echo "FAIL [template] cloud stop: a pass must clear the try count"; }
rm -f scripts/check.sh
cloud_stop "a missing check script blocks, never reads as a broken hook" 2 true
rm -f /tmp/check.tries /tmp/check.log

# No JSON reader at all: the gate and the guard are inactive and must say nothing and exit 0.
READER=none; export _JSON_TOOL=
new_repo; cd "$REPO" || exit 1
printf 'debugger\n' > a.ts
stop "no JSON reader, a leftover present" 0
guard 0 'git push --force origin main'

cd "$ROOT" || exit 1
echo "test-hooks: $RAN checks over readers:${READERS:- none}, then with no reader; $FAILS failure(s)"
[ "$FAILS" -eq 0 ]
