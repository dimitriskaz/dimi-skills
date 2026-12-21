#!/usr/bin/env bash
# scripts/check.sh: every check that has to pass before a pull request. One script for three callers:
# the Stop hook in cloud sessions (.claude/hooks/on-stop.sh), CI on every pull request, and you.
# It runs from a fresh clone on Ubuntu, so it installs and starts what it needs, but only when that is missing.
# It runs every time Claude ends a turn in the cloud: keep it under about two minutes and leave slower checks to CI.
# Replace the commands below with this repository's own. Every check runs; the script exits 1 if any failed.
set -u
cd "$(dirname "$0")/.." || exit 1
FAILED=""

# run <label> <command...>: runs the command, keeps going on failure, remembers the label.
run() {
  local label="$1"; shift
  echo "== $label: $*"
  "$@" || FAILED="$FAILED $label"
}

# Dependencies and services, only when missing.
[ -d node_modules ] || run install pnpm install --frozen-lockfile
# pg_isready -q || run postgres service postgresql start

run lint pnpm lint
run typecheck pnpm typecheck
run test pnpm test
# run acceptance pnpm exec playwright test tests/acceptance

if [ -n "$FAILED" ]; then
  echo "check.sh: failed:$FAILED"
  exit 1
fi
echo "check.sh: all checks passed"
