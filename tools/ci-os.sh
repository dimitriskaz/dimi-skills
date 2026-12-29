#!/usr/bin/env bash
# Which systems the `hooks` job of the checks workflow runs on, as a JSON list.
#
#     bash tools/ci-os.sh <event> [base commit]
#
# macOS runners can take longer to arrive than the 15 minutes GitHub waits before it cancels a job. So a pull
# request asks for one only when it changes something those tests run; every push to main always does. When the
# changed files cannot be read, macOS is included: a check that is not needed costs less than one that was missed.
# Repository tooling, not shipped with the plugin.
set -u
BOTH='["ubuntu-latest","macos-latest"]'
[ "${1-}" = pull_request ] || { echo "$BOTH"; exit 0; }
files=$(git diff --name-only "${2-}...HEAD" 2>/dev/null) && [ -n "$files" ] || { echo "$BOTH"; exit 0; }
if printf '%s\n' "$files" | grep -qE '^(plugins/dimi/(scripts|hooks)/|templates/|tools/|\.github/workflows/)|\.(sh|py|mjs|js)$'; then
  echo "$BOTH"
else
  echo '["ubuntu-latest"]'
fi
