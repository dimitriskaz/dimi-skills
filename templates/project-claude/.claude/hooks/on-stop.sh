#!/bin/bash
# .claude/hooks/on-stop.sh: the Stop hook for cloud sessions, where the dimi plugin's own Stop gate is not loaded.
# Exit 0 lets Claude stop; exit 2 sends it back with what is on stderr; any other status reads as a broken hook.

# Cloud sessions only: hooks run outside the sandbox, and locally the plugin's Stop gate does this job.
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 2

# Passing checks: Claude may stop.
if bash scripts/check.sh > /tmp/check.log 2>&1 < /dev/null; then
  rm -f /tmp/check.tries; exit 0
fi

# Still failing after three tries: let Claude stop, so a check that cannot pass does not hold the session.
echo try >> /tmp/check.tries
if [ "$(wc -l < /tmp/check.tries)" -gt 3 ]; then
  rm -f /tmp/check.tries
  echo '{"systemMessage": "scripts/check.sh is still failing after three tries"}'
  exit 0
fi

# Failing: the end of the log goes to Claude on stderr, and exit 2 sends it back.
echo "scripts/check.sh failed:" >&2
tail -n 80 /tmp/check.log | tail -c 8000 >&2
echo "If a check is wrong or you can't reach something, don't work around it. Say what's blocking you." >&2
echo "Checks failed"
exit 2
