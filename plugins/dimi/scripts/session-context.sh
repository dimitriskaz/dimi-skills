#!/usr/bin/env bash
# SessionStart (startup | resume | clear | compact | fork): print a compact orientation block.
# Plain stdout from a SessionStart hook is added to Claude's context, so this is how
# critical working state survives /clear, resume and compaction without bloating CLAUDE.md.

set -u
HERE=$(cd "$(dirname "$0")" 2>/dev/null && pwd -P) || exit 0   # before any cd: $0 may be relative
. "$HERE/lib.sh" 2>/dev/null || exit 0                    # json_get, project_key, LOCAL_STATE_RE
if ! json_tool; then
  echo "dimi: none of jq, python3 or node is on PATH, so the plugin's hooks (format on edit, Bash guard, Stop gate, session notes) are inactive until one is installed."
  exit 0
fi
INPUT=$(cat)
SOURCE=$(printf '%s' "$INPUT" | json_get source); SOURCE=${SOURCE:-startup}

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
cd "$(git rev-parse --show-toplevel 2>/dev/null)" 2>/dev/null || exit 0   # top-level-relative paths, same key as the other hooks

# ------------------------------------------------------------- configuration ----
DEFAULT_BRANCH="${CLAUDE_PLUGIN_OPTION_DEFAULT_BRANCH:-${STOP_DEFAULT_BRANCH:-}}"
[ -z "$DEFAULT_BRANCH" ] && DEFAULT_BRANCH=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||'); DEFAULT_BRANCH="${DEFAULT_BRANCH:-main}"
TICKET_REGEX="${CLAUDE_PLUGIN_OPTION_TICKET_REGEX-${GUARD_TICKET_REGEX-[A-Z][A-Z0-9]+-[0-9]+}}"
case "$TICKET_REGEX" in none|NONE|None) TICKET_REGEX="";; esac
TICKET_REGEX=$(printf '%s' "$TICKET_REGEX" | sed 's/\\d/[0-9]/g')   # grep -E has no \d
TICKET_WARN=""
if [ -n "$TICKET_REGEX" ] && ! valid_ere "$TICKET_REGEX"; then
  TICKET_WARN="WARNING: the ticket_regex plugin option /$TICKET_REGEX/ is not a valid extended regex; the Bash guard will refuse every commit until it is fixed or set to 'none'."
  TICKET_REGEX=""
fi
LOCAL_CHECKS="${CLAUDE_PLUGIN_OPTION_LOCAL_CHECKS:-see CLAUDE.md Commands section}"
DEMO_BRANCH="${CLAUDE_PLUGIN_OPTION_DEMO_BRANCH:-}"
# --------------------------------------------------------------------------------

BRANCH=$(git symbolic-ref --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null || echo "?")
TICKET=""; [ -n "$TICKET_REGEX" ] && TICKET=$(printf '%s' "$BRANCH" | grep -oE -- "$TICKET_REGEX" | head -1)
BASE=$(git merge-base "origin/$DEFAULT_BRANCH" HEAD 2>/dev/null || git merge-base "$DEFAULT_BRANCH" HEAD 2>/dev/null || git rev-parse HEAD 2>/dev/null)
BEHIND=$(git rev-list --count "HEAD..origin/$DEFAULT_BRANCH" 2>/dev/null || echo "?")
COMMITS=$(git rev-list --count "$BASE..HEAD" 2>/dev/null || echo 0)
CHANGED=$( { git diff --name-only "$BASE" 2>/dev/null; git ls-files --others --exclude-standard; } | grep -vE -- "$LOCAL_STATE_RE" | sort -u )
N_CHANGED=$(printf '%s\n' "$CHANGED" | grep -c . || true)
UNTRACKED=$(git ls-files --others --exclude-standard | grep -vE -- "$LOCAL_STATE_RE" | grep -c . || true)

echo "## Working state ($SOURCE)"
[ -n "$TICKET_WARN" ] && echo "$TICKET_WARN"
_notes="${CLAUDE_PLUGIN_DATA:-.claude/.cache}/sessions/$(project_key).log"
if [ "$SOURCE" != "compact" ] && [ -f "$_notes" ]; then echo "Last session here: $(tail -n 1 "$_notes")"; fi
echo "Branch: $BRANCH  ·  Ticket: ${TICKET:-none in branch name}  ·  Commits on branch: $COMMITS  ·  Behind $DEFAULT_BRANCH: $BEHIND"
echo "Changed vs $DEFAULT_BRANCH: $N_CHANGED files ($UNTRACKED untracked)"
if [ "$N_CHANGED" -gt 0 ]; then
  printf '%s\n' "$CHANGED" | head -30 | sed 's/^/  - /'
  [ "$N_CHANGED" -gt 30 ] && echo "  … and $((N_CHANGED - 30)) more"
fi
echo "Local checks: $LOCAL_CHECKS"
if [ -n "$TICKET_REGEX" ]; then
  echo "Rules: CLAUDE.md is authoritative. Stage explicit paths, never 'git add -A'. Commit as type(${TICKET:-KEY}): description."
else
  echo "Rules: CLAUDE.md is authoritative. Stage explicit paths, never 'git add -A'. Commit as type: description (no ticket key required here)."
fi
echo "Loop: /dimi:plan-from-ticket → (/dimi:grill-me) → build (new screen: /dimi:ui-design) → /dimi:ui-states-review (UI) → /dimi:tidy → /dimi:pr-self-review → /dimi:commit-push-pr → /dimi:address-review → /dimi:compound · red? /dimi:debug · docs: /dimi:walkthrough, /dimi:release-notes, /dimi:report · dashboards: /dimi:build-report · design, copy, accessibility: /dimi:ui-critique, /dimi:ux-copy, /dimi:accessibility-audit; review and fix a built screen: /dimi:design-pass · demo branch: /dimi:poc, /dimi:port · agents: /dimi:agent-evals. Most of these are manual-only: they are not in your skill list, so suggest the command (full list: /dimi:help). Rules in .claude/rules/ load per path."
if [ -n "$DEMO_BRANCH" ] && [ "$BRANCH" = "$DEMO_BRANCH" ]; then
  echo "This is the demo branch ($DEMO_BRANCH): merge-only, pushed with /dimi:poc push, never a PR base. Production work happens on a feature branch from $DEFAULT_BRANCH."
fi
_dl=".claude/.cache/decisions/$(project_key).tsv"   # fixed path: decision-log.sh runs without CLAUDE_PLUGIN_DATA
# byte ranges for the truncation below, as literal bytes (sed has no portable octal escape): a lead byte, a 3-byte lead
# with one continuation byte, a 4-byte lead with two, left dangling by a byte-based cut
_lead=$(printf '\300-\377'); _cont=$(printf '\200-\277'); _lead3=$(printf '\340-\377'); _lead4=$(printf '\360-\377')
if [ "$SOURCE" != "compact" ] && [ -s "$_dl" ] && [ "$(grep -c '' "$_dl")" -gt 1 ]; then echo "Decision log: $(awk -F'\t' 'NR == 1 { next } $2 == "start" { n = 0 } { n++ } END { print n + 0 }' "$_dl") rows in the current run, last: $(tail -n 1 "$_dl" | awk -F'\t' 'NF >= 6 { print substr($3 " " $6, 1, 120) }' | LC_ALL=C sed -E "s/[$_lead]\$//; s/[$_lead3][$_cont]\$//; s/[$_lead4][$_cont][$_cont]\$//") (read it: /dimi:decision-log read)"; fi
[ -f .claude/fde-client-profile.md ] && echo "Client profile present: .claude/fde-client-profile.md — its constraints override defaults."
if [ "$SOURCE" = "compact" ]; then
  echo "Context was just compacted: re-read the plan/notes for this ticket before continuing, and re-verify any claim you were relying on."
fi
exit 0
