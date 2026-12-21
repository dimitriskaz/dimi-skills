#!/usr/bin/env bash
# State for /dimi:cloud-ready: what this repository already has for long, unattended sessions. One line per fact:
#   have | missing | check   <point>. <what>: <detail>
# "check" is something a script cannot see from here (GitHub branch rules, the cloud environment).
# Read-only. Rules are counted, never printed in full; ignored files are named, never opened; from personal
# settings only whether a key exists is reported. Always exits 0.
. "$(dirname "$0")/../lib.sh"

t=$(top)
if [ -z "$t" ]; then echo "not a git repository"; exit 0; fi
cd "$t" || exit 0
say() { printf '%-8s%s\n' "$1" "$2"; }
# rules <file> <allow|deny|ask>: one permission rule per line.
rules() {
  [ -f "$1" ] || return 0
  local i=0 r
  while [ "$i" -lt 400 ]; do r=$(json_get permissions "$2" "$i" < "$1"); [ -n "$r" ] || break; printf '%s\n' "$r"; i=$((i + 1)); done
}
count() { grep -c . || true; }
P=.claude/settings.json; L=.claude/settings.local.json
HOME_SETTINGS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"
json_tool || say check "0. no JSON reader (jq, python3 or node) on PATH: settings files were not read"

# 1. Instructions
if [ -f CLAUDE.md ]; then
  n=$(grep -c '' CLAUDE.md); caps=$(grep -cE '(^|[^`A-Za-z_-])(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS)([^A-Za-z_`-]|$)' CLAUDE.md || true)
  say have "1. CLAUDE.md: $n lines, $caps line(s) with emphasis in capitals"
  [ "$n" -gt 200 ] && say check "1. CLAUDE.md is past 200 lines: cut what the code already shows"
else say missing "1. CLAUDE.md at the repository root (cloud threads read it, and little else)"; fi

# 2. Auto mode: allow rules skip the classifier
a=$( { rules "$P" allow; rules "$L" allow; } | count)
# read-only git and gh commands are what an allow list is still for; anything else runs without the classifier seeing it
shell=$( { rules "$P" allow; rules "$L" allow; } | grep '^Bash(' | grep -cvE '^Bash\((git (status|diff|log|show|branch|fetch|merge-base|rev-parse|ls-files|check-ignore)|gh (pr (view|checks|diff)|run view))' || true)
say "$([ "$shell" -gt 0 ] && echo check || echo have)" "2. allow rules: $a in the repository's settings files, $shell of them for shell commands other than read-only git and gh (each skips the auto mode classifier)"
if [ -f "$HOME_SETTINGS" ]; then
  say "$([ -n "$(json_get autoMode < "$HOME_SETTINGS")" ] && echo have || echo missing)" "2. autoMode block in your own settings (what auto mode may trust; it is not read from the repository)"
else say check "2. your own settings file was not found: autoMode could not be checked"; fi

# 3. Deny rules for what cannot be undone
d=$(rules "$P" deny)
say "$([ -n "$d" ] && echo have || echo missing)" "3. deny rules in $P: $(printf '%s\n' "$d" | count)"
say "$(printf '%s\n' "$d" | grep -q '^Read(.*\.env' && echo have || echo missing)" "3. a Read deny rule for .env files"
say "$(printf '%s\n' "$d" | grep -qE '^Bash\(.*(--hard|checkout --|clean|restore|stash drop)' && echo have || echo missing)" "3. Bash deny rules for commands that throw away uncommitted work"
say "$(printf '%s\n' "$d" | grep -qE '^Bash\(.*(publish|deploy|merge)' && echo have || echo missing)" "3. Bash deny rules for publish, deploy or merge commands"
s=$(git ls-files --others --ignored --exclude-standard 2>/dev/null | grep -vE '(^|/)(node_modules|\.venv|venv|dist|build|\.next|target)/' | grep -iE -- "$NEVER_DUMP_RE" | grep -v '^\.claude/\.cache/' | head -20)
printf '%s\n' "$d" | grep -q '^Read(.*\.env' && s=$(printf '%s\n' "$s" | grep -vE '(^|/)\.env' || true)   # already covered
[ -n "$s" ] && say check "3. ignored files that look like secrets (names only; each needs a Read deny rule): $(printf '%s\n' "$s" | tr '\n' ' ')"

# 4. Sandbox
if [ -f "$HOME_SETTINGS" ]; then
  say "$([ "$(json_get sandbox enabled < "$HOME_SETTINGS")" = true ] && echo have || echo missing)" "4. sandbox enabled in your own settings"
else say check "4. your own settings file was not found: the sandbox could not be checked"; fi

# 5. Cloud environment
say check "5. cloud environment: network access, setup script, variables and network secrets are set on claude.ai, not in the repository"

# 6. Checks
say "$([ -f scripts/check.sh ] && echo have || echo missing)" "6. scripts/check.sh (the checks that must pass before a pull request)"
say "$([ -f .claude/skills/verify/SKILL.md ] && echo have || echo missing)" "6. a verify skill (.claude/skills/verify/SKILL.md): how to check a change by running the project"
say "$([ -d tests/acceptance ] && echo have || echo check)" "6. acceptance tests the author reviewed (tests/acceptance/, or wherever this repository keeps them)"

# 7. Stop hook and what protects it
say "$([ -f "$P" ] && [ -n "$(json_get hooks Stop < "$P")" ] && echo have || echo missing)" "7. a Stop hook in $P"
say "$([ -f .claude/hooks/on-stop.sh ] && echo have || echo missing)" "7. .claude/hooks/on-stop.sh"
for want in '.claude/hooks' '.claude/settings' 'scripts/check.sh'; do
  say "$(printf '%s\n' "$d" | grep -F -- "$want" | grep -q '^Edit(' && echo have || echo missing)" "7. an Edit deny rule for $want"
done

# 8. CI
w=$(grep -lsF 'scripts/check.sh' .github/workflows/*.yml .github/workflows/*.yaml 2>/dev/null | head -3 | tr '\n' ' ')
say "$([ -n "$w" ] && echo have || echo missing)" "8. a workflow that runs scripts/check.sh${w:+: $w}"
co=''; for f in .github/CODEOWNERS CODEOWNERS docs/CODEOWNERS; do [ -f "$f" ] && co=$f && break; done
say "$([ -n "$co" ] && echo have || echo missing)" "8. CODEOWNERS${co:+: $co}"
[ -n "$co" ] && for want in '.claude' 'scripts/check.sh' '.github'; do
  grep -qF -- "/$want" "$co" || say missing "8. CODEOWNERS has no line for /$want"
done
say check "8. default branch rules (a pull request, the CI job by name, a code owner review, also for admins): read them with gh, read-only"

# 9. Review
if [ -f REVIEW.md ]; then
  say have "9. REVIEW.md"
  say "$(grep -qiE 'nit|style' REVIEW.md && echo have || echo missing)" "9. REVIEW.md caps style findings"
  grep -qF '[' REVIEW.md && say check "9. REVIEW.md still has bracketed placeholders"
else say missing "9. REVIEW.md (what a reviewing agent treats as failure here)"; fi

# 10. Project threads read CLAUDE.md, not the settings file
say "$([ -f CLAUDE.md ] && grep -qF 'check.sh' CLAUDE.md && echo have || echo missing)" "10. CLAUDE.md says what done means (scripts/check.sh) for threads that do not load the settings"
exit 0
