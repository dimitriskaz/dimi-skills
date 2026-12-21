#!/usr/bin/env bash
# Everything the verify skill needs to run the plugin the way a user does, in one throwaway folder:
#   - a Claude Code configuration of its own, with the dimi plugin installed from THIS checkout
#     (your real configuration is not touched; the install reads the checkout, so later edits are live)
#   - a scratch git repository with test data only: one commit on main, an origin, a feature branch, a fake .env
#   - env.sh, which every later command sources (each Bash call is a fresh shell)
#
#     bash tools/verify-setup.sh [folder]      prints the folder; default: a new temp folder
# Repository tooling, not shipped with the plugin.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
V=${1:-$(mktemp -d "${TMPDIR:-/tmp}/dimi-verify.XXXXXX")}
mkdir -p "$V" && V=$(cd "$V" && pwd -P)
[ -e "$V/env.sh" ] && { echo "verify-setup: $V is already set up; pass a new folder" >&2; exit 1; }
command -v claude >/dev/null 2>&1 || { echo "verify-setup: the claude CLI is missing. Install it: npm install --global @anthropic-ai/claude-code" >&2; exit 1; }

export CLAUDE_CONFIG_DIR="$V/config"
claude plugin marketplace add "$ROOT" >/dev/null
claude plugin install dimi@dimi-skills --scope user >/dev/null
claude plugin list | grep -A3 'dimi@dimi-skills' | sed 's/^/  /'

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
mkdir "$V/repo" && cd "$V/repo"
git init -q -b main
printf '.env\n' > .gitignore; echo base > base.txt
git add .gitignore base.txt && git commit -q -m 'chore(PROJ-1): init'
git remote add origin "$V/repo" && git fetch -q origin && git checkout -q -b feat/PROJ-2
printf 'SECRET=fake-value-for-tests\n' > .env

cat > "$V/env.sh" <<ENV
export V="$V" ROOT="$ROOT" PLUGIN="$ROOT/plugins/dimi" REPO="$V/repo"
export CLAUDE_CONFIG_DIR="$V/config" CLAUDE_PROJECT_DIR="$V/repo" CLAUDE_PLUGIN_ROOT="$ROOT/plugins/dimi" CLAUDE_PLUGIN_DATA="$V/plugin-data"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
ENV
echo "verify-setup: ready. In every command: . $V/env.sh"
