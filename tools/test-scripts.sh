#!/usr/bin/env bash
# Tests for the scripts the skills run (review.sh, docs-check.sh, decision-log.sh, state/cloud-ready.sh, wrapped.py) and
# for this repository's own repo-lint.py, registry-versions.py and ci-os.sh.
#
#     bash tools/test-scripts.sh
#
# Each case runs a script against a scratch git repository and checks its exit status and what it printed; every
# script has a case it must pass and a case it must refuse. Exit status 1 when any case fails.
# Repository tooling, not shipped with the plugin.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
SCRIPTS="$ROOT/plugins/dimi/scripts"
WORK=$(mktemp -d); WORK=$(cd "$WORK" && pwd -P)
trap 'rm -rf "$WORK"' EXIT
FAILS=0; RAN=0

for v in $(env | sed -n 's/^\(CLAUDE_PLUGIN_OPTION_[A-Z_]*\|GUARD_[A-Z_]*\|STOP_[A-Z_]*\)=.*/\1/p'); do unset "$v"; done
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid

# new_repo: one commit on main, an origin that has it, a feature branch checked out. Each sits in its own folder,
# because review.sh writes beside the checkout.
new_repo() {
  local d; d=$(mktemp -d "$WORK/case.XXXXXX"); REPO="$d/app"; mkdir "$REPO"
  (
    cd "$REPO" && git init -q -b main && echo base > base.txt && git add base.txt \
      && git commit -q -m 'chore(PROJ-1): init' && git remote add origin "$REPO" && git fetch -q origin \
      && git checkout -q -b feat/PROJ-2
  ) || { echo "could not create a scratch repository"; exit 1; }
  cd "$REPO" || exit 1
}

# run <command…>: OUT (stdout and stderr) and RC of the command.
run() { OUT=$("$@" 2>&1); RC=$?; }
# rc <name> <expected status>: the last run's status.
rc() { RAN=$((RAN + 1)); [ "$RC" = "$2" ] || { FAILS=$((FAILS + 1)); echo "FAIL $1: expected exit $2, got $RC | $(printf '%s' "$OUT" | head -3 | tr '\n' ' ')"; }; }
# has <name> <text> / lacks <name> <text>: the last run's output.
has() { RAN=$((RAN + 1)); printf '%s' "$OUT" | grep -qF -- "$2" || { FAILS=$((FAILS + 1)); echo "FAIL $1: output lacks '$2' | $(printf '%s' "$OUT" | head -3 | tr '\n' ' ')"; }; }
lacks() { RAN=$((RAN + 1)); ! printf '%s' "$OUT" | grep -qF -- "$2" || { FAILS=$((FAILS + 1)); echo "FAIL $1: output has '$2'"; }; }
# file_has <name> <file> <text>
file_has() { RAN=$((RAN + 1)); grep -qF -- "$3" "$2" 2>/dev/null || { FAILS=$((FAILS + 1)); echo "FAIL $1: $2 lacks '$3'"; }; }

# ---------------------------------------------------------------- every script parses ----
# With the shell that runs it. On macOS that is bash 3.2, which reads some valid bash 5 as a syntax error (a case
# pattern or a parenthesis in a parameter expansion inside a command substitution); a script nothing else here runs
# would otherwise fail there for the first user.
for f in "$SCRIPTS"/*.sh "$SCRIPTS"/state/*.sh "$ROOT"/templates/project-claude/.claude/hooks/*.sh "$ROOT"/templates/project-claude/scripts/*.sh "$ROOT"/tools/*.sh; do
  run bash -n "$f"
  rc "parses: ${f#"$ROOT"/}" 0
done

# ---------------------------------------------------------------- review.sh ----
new_repo; OUTDIR="$(dirname "$REPO")/out"
echo 'export const a = 1' > tracked.ts; git add tracked.ts; echo 'export const b = 2' > untracked.ts
run bash "$SCRIPTS/review.sh" build self-review "$OUTDIR" main DEMO-ONLY '' '[A-Z]+-[0-9]+' ''
rc "review build" 0
has "review build prints the diff path" "Diff: $OUTDIR/review.diff"
has "review build prints the report path" "Report: $OUTDIR/self-review-feat%2FPROJ-2.md"
has "review build counts the untracked file" "1 untracked"
file_has "review build: a staged file is in the diff" "$OUTDIR/review.diff" "tracked.ts"
file_has "review build: an untracked file is in the diff" "$OUTDIR/review.diff" "untracked.ts"

run bash "$SCRIPTS/review.sh" gates "$OUTDIR"
rc "review gates, clean change" 0
lacks "review gates, clean change: no demo marker" "DEMO-ONLY("
printf '// DEMO-ONLY(checkout): hard-coded rate\nconst api_key = "sk_live_0123456789abcdefghij";\n' > shortcut.ts
printf 'TOKEN=x\n' > .env; echo notes > plan.md
bash "$SCRIPTS/review.sh" build self-review "$OUTDIR" main DEMO-ONLY '' '[A-Z]+-[0-9]+' '' >/dev/null 2>&1
run bash "$SCRIPTS/review.sh" gates "$OUTDIR"
rc "review gates, planted problems" 0
has "review gates report a demo marker" "shortcut.ts:1:// DEMO-ONLY(checkout)"
has "review gates report a secret-shaped line" "shortcut.ts:2:"
lacks "review gates mask the secret's value" "sk_live_0123456789abcdefghij"
has "review gates report an untracked secret file" ".env"
has "review gates report a working note" "plan.md"
RAN=$((RAN + 1)); ! grep -q 'TOKEN=x' "$OUTDIR/review.diff" || { FAILS=$((FAILS + 1)); echo "FAIL review build: the content of an untracked .env is in the diff"; }

run bash "$SCRIPTS/review.sh" notes "$OUTDIR" ''
rc "review notes" 0
echo '// PROJ-2: as discussed with the customer' > note.ts
bash "$SCRIPTS/review.sh" build self-review "$OUTDIR" main DEMO-ONLY '' '[A-Z]+-[0-9]+' '' >/dev/null 2>&1
run bash "$SCRIPTS/review.sh" notes "$OUTDIR" ''
has "review notes report a ticket key in a comment" "note.ts:1:"
run bash "$SCRIPTS/review.sh" notes "$OUTDIR" '(unclosed'
rc "review notes refuse a broken customer-terms regex" 1

awk 'BEGIN { for (i = 0; i < 12; i++) print "line " i }' > long.ts
run bash "$SCRIPTS/review.sh" sizes "$OUTDIR" 10
rc "review sizes" 0
has "review sizes flag a file past the limit" "long.ts  <-- crossed 10 in this change"
lacks "review sizes leave a short file alone" "tracked.ts  <--"

run bash "$SCRIPTS/review.sh" record "$OUTDIR"
rc "review record refuses before the report exists" 1
run bash "$SCRIPTS/review.sh" latest main
has "review latest, no report yet" "no self-review report for this checkout"
printf '# Self-review\nBranch: feat/PROJ-2 · HEAD: x · Tree: y\n' > "$OUTDIR/self-review-feat%2FPROJ-2.md"
run bash "$SCRIPTS/review.sh" record "$OUTDIR"
rc "review record" 0
run bash "$SCRIPTS/review.sh" latest main
has "review latest names the recorded report" "$OUTDIR/self-review-feat%2FPROJ-2.md"
has "review latest prints its branch line" "Branch: feat/PROJ-2"
run bash "$SCRIPTS/review.sh" worklist "$OUTDIR"
rc "review worklist refuses before the worklist exists" 1
echo rows > "$OUTDIR/review-worklist-feat%2FPROJ-2.md"
run bash "$SCRIPTS/review.sh" worklist "$OUTDIR"
rc "review worklist" 0
has "review worklist is already beside the report" "already beside"
run bash "$SCRIPTS/review.sh" gates "$WORK/nowhere"
rc "review gates refuse a folder with no context" 1
run bash "$SCRIPTS/review.sh" nonsense
rc "review refuses an unknown step" 2

# ---------------------------------------------------------------- docs-check.sh ----
D="$WORK/docs"; mkdir -p "$D/img"; printf 'png' > "$D/img/list.png"
printf -- '---\ntitle: Invoices\ndescription: How to send an invoice.\n---\n\nOpen **Invoices** and choose **New**.\n\n![The invoice list with one draft](img/list.png)\n' > "$D/invoices.md"
run bash "$SCRIPTS/docs-check.sh" "$D" '[A-Z]+-[0-9]+'
rc "docs-check, a clean page" 0
has "docs-check, a clean page: nothing to fix" "docs-check: 0 to fix in 1 pages and 1 images"
printf -- '---\ntitle: Setup\ndescription: First steps.\n---\n\nSee PROJ-12 and open http://localhost:3000 first.\n\n![](img/missing.png)\n' > "$D/setup.md"
run bash "$SCRIPTS/docs-check.sh" "$D" '[A-Z]+-[0-9]+'
rc "docs-check, a page with internal details" 1
has "docs-check reports the ticket key" "(ticket key)"
has "docs-check reports the local host" "(local or preview host)"
has "docs-check reports the missing image" "image img/missing.png does not exist"
has "docs-check reports the missing alt text" "has no alt text"
printf 'no front matter here\n' > "$D/setup.md"
run bash "$SCRIPTS/docs-check.sh" "$D" none
rc "docs-check, a page without front matter" 1
has "docs-check reports the missing front matter" "no front matter"
rm "$D/setup.md"; echo '{}' > "$D/scenes.json"
run bash "$SCRIPTS/docs-check.sh" "$D" none
rc "docs-check, an internal file in the published folder" 1
run bash "$SCRIPTS/docs-check.sh" "$WORK/no-such-folder" none
rc "docs-check refuses a folder that does not exist" 2

# ---------------------------------------------------------------- decision-log.sh ----
new_repo
run bash "$SCRIPTS/decision-log.sh" read
has "decision-log read before any row" "no decision log for this repository"
run bash "$SCRIPTS/decision-log.sh" start 'migrate the parser · done: zero callers'
rc "decision-log start" 0
LOG="$OUT"
run bash "$SCRIPTS/decision-log.sh" path
has "decision-log path matches start" "$LOG"
run bash "$SCRIPTS/decision-log.sh" add 'step 1' "$(printf 'two\tcells\nand a line')" '=SUM(A1)' 'a.ts:3' green
rc "decision-log add" 0
has "decision-log add counts the row" "logged row 2"
RAN=$((RAN + 1)); [ "$(awk -F'\t' 'NR == 3 { print NF }' "$LOG")" = 6 ] || { FAILS=$((FAILS + 1)); echo "FAIL decision-log add: a tab or newline in a cell must not add columns or rows"; }
file_has "decision-log add neutralises a formula" "$LOG" "'=SUM(A1)"
run bash "$SCRIPTS/decision-log.sh" add 'too' 'few'
rc "decision-log add refuses missing cells" 2
run bash "$SCRIPTS/decision-log.sh" 'done' 'probably fine' 'x'
rc "decision-log done refuses a verdict that is not met or not met" 2
run bash "$SCRIPTS/decision-log.sh" 'done' 'not met: two callers left' 'grep -c oldParser'
rc "decision-log done" 0
file_has "decision-log done, not met, stays open" "$LOG" "$(printf 'grep -c oldParser\topen')"
run bash "$SCRIPTS/decision-log.sh" read
has "decision-log read shows this run" "migrate the parser"
run bash "$SCRIPTS/decision-log.sh" read 0
rc "decision-log read refuses a count of zero" 2
run bash "$SCRIPTS/decision-log.sh" commit ../outside
rc "decision-log commit refuses a folder outside the repository" 2
run bash "$SCRIPTS/decision-log.sh" commit docs/evidence
rc "decision-log commit" 0
RAN=$((RAN + 1)); [ -f docs/evidence/decisions-feat%2FPROJ-2.tsv ] || { FAILS=$((FAILS + 1)); echo "FAIL decision-log commit: no copy in docs/evidence"; }

# ---------------------------------------------------------------- state/cloud-ready.sh ----
new_repo; printf '.env\n' > .gitignore; printf 'SECRET=fake\n' > .env; export CLAUDE_CONFIG_DIR="$WORK/no-config"
run bash "$SCRIPTS/state/cloud-ready.sh"
rc "cloud-ready on a bare repository" 0
has "cloud-ready: no check script" "missing 6. scripts/check.sh"
has "cloud-ready: no Stop hook" "missing 7. a Stop hook"
has "cloud-ready: no deny rule for .env" "missing 3. a Read deny rule for .env files"
has "cloud-ready names an ignored secret file" "ignored files that look like secrets"
lacks "cloud-ready never prints a secret file's content" "SECRET=fake"
cp -R "$ROOT/templates/project-claude/." . && cp CLAUDE.md.snippet CLAUDE.md
mkdir -p "$WORK/config" && echo '{"autoMode": {"allow": ["$defaults", "PRIVATE-TRUST-NOTE"]}, "sandbox": {"enabled": true}}' > "$WORK/config/settings.json"
CLAUDE_CONFIG_DIR="$WORK/config" run bash "$SCRIPTS/state/cloud-ready.sh"
rc "cloud-ready with the template copied in" 0
has "cloud-ready: check script found" "have    6. scripts/check.sh"
has "cloud-ready: Stop hook found" "have    7. a Stop hook"
has "cloud-ready: Edit deny rule for the check script found" "have    7. an Edit deny rule for scripts/check.sh"
has "cloud-ready: workflow found" "have    8. a workflow that runs scripts/check.sh"
has "cloud-ready: the template's own allow rules are not flagged" "0 of them for shell commands other than read-only git and gh"
has "cloud-ready: placeholders in REVIEW.md are flagged" "check   9. REVIEW.md still has bracketed placeholders"
has "cloud-ready: sandbox key seen" "have    4. sandbox enabled"
lacks "cloud-ready reports a personal key's presence, never its value" "PRIVATE-TRUST-NOTE"
lacks "cloud-ready: .env is covered once the deny rule exists" "ignored files that look like secrets"
unset CLAUDE_CONFIG_DIR
cd "$WORK" || exit 1
run bash "$SCRIPTS/state/cloud-ready.sh"
rc "cloud-ready outside a repository" 0
has "cloud-ready outside a repository says so" "not a git repository"

# ---------------------------------------------------------------- wrapped.py ----
if command -v python3 >/dev/null 2>&1; then
  new_repo; YEAR=$(date +%Y); W="$WORK/wrapped"
  echo one > one.txt; git add one.txt; git commit -q -m 'feat(PROJ-2): one'
  echo two > two.txt; git add two.txt; GIT_AUTHOR_NAME='dependabot[bot]' git commit -q -m 'chore: bump'
  git checkout -q main; git merge -q --no-ff -m 'Merge feat' feat/PROJ-2
  cd "$WORK" && mv "$REPO" "$(dirname "$REPO")/zebra-billing" && REPO="$(dirname "$REPO")/zebra-billing"   # a name no other word contains
  run python3 "$SCRIPTS/wrapped.py" "$REPO" --all-authors --no-claude-history --year "$YEAR" --out "$W"
  rc "wrapped builds" 0
  # init and one: two commits. The bot's commit and the merge are not counted.
  RAN=$((RAN + 1)); T=$(python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print(d.get("git", d).get("total"))' "$W/stats.json" 2>/dev/null)
  [ "$T" = 2 ] || { FAILS=$((FAILS + 1)); echo "FAIL wrapped: expected 2 commits (no bot, no merge), stats.json says ${T:-nothing}"; }
  run cat "$W/wrapped.html" "$W/stats.json"
  has "wrapped names the repository by default" "zebra-billing"
  run python3 "$SCRIPTS/wrapped.py" "$REPO" --all-authors --no-claude-history --year "$YEAR" --hide-repo-names --out "$W-hidden"
  rc "wrapped with hidden names" 0
  run cat "$W-hidden/wrapped.html" "$W-hidden/card.svg" "$W-hidden/stats.json"
  lacks "wrapped with hidden names keeps the repository name off the page, the card and the stats" "zebra-billing"
  has "wrapped with hidden names uses a neutral label" "Project 1"
  echo '{"no_such_key": 1}' > "$WORK/theme.json"
  run python3 "$SCRIPTS/wrapped.py" "$REPO" --all-authors --no-claude-history --year "$YEAR" --theme "$WORK/theme.json" --out "$W-theme"
  rc "wrapped refuses a theme with an unknown key" 1
  has "wrapped names the unknown key" "unknown key 'no_such_key'"
  RAN=$((RAN + 1)); [ ! -e "$W-theme/wrapped.html" ] || { FAILS=$((FAILS + 1)); echo "FAIL wrapped: a refused theme must write nothing"; }
  run python3 "$SCRIPTS/wrapped.py" "$REPO" --all-authors --no-claude-history --year 1999 --out "$W-empty"
  rc "wrapped refuses a year with no commits" 1
else
  echo "test-scripts: python3 is not installed, the wrapped.py cases are skipped"
fi

# ---------------------------------------------------------------- ci-os.sh ----
new_repo; B=$(git rev-parse HEAD)
mkdir -p plugins/dimi/skills/x plugins/dimi/scripts && echo text > plugins/dimi/skills/x/SKILL.md && git add -A && git commit -q -m 'docs(PROJ-2): text'
run bash "$ROOT/tools/ci-os.sh" pull_request "$B"
lacks "ci-os: a pull request with text only does not wait for a Mac" "macos"
has "ci-os: it still runs on Linux" "ubuntu-latest"
run bash "$ROOT/tools/ci-os.sh" push
has "ci-os: a push to main runs on macOS" "macos"
run bash "$ROOT/tools/ci-os.sh" pull_request no-such-commit
has "ci-os: an unreadable diff includes macOS" "macos"
echo 'true' > plugins/dimi/scripts/a.sh && git add -A && git commit -q -m 'feat(PROJ-2): script'
run bash "$ROOT/tools/ci-os.sh" pull_request "$B"
has "ci-os: a changed script runs on macOS" "macos"

# ---------------------------------------------------------------- repo-lint.py and registry-versions.py ----
# Against a copy of this checkout, broken in one place at a time.
if command -v python3 >/dev/null 2>&1; then
  C="$WORK/checkout"; mkdir "$C"
  (cd "$ROOT" && tar cf - --exclude=.git .) | (cd "$C" && tar xf -)
  run python3 "$C/tools/repo-lint.py"
  rc "repo-lint passes an unchanged checkout" 0
  REFRESH="$C/plugins/dimi/skills/refresh-harness/SKILL.md"; cp "$REFRESH" "$WORK/refresh.md"
  # Every dated file, not one example: the first version of the rule passed over nine of them.
  for f in $(cd "$C" && for r in plugins/dimi/skills/*/references/*.md; do head -8 "$r" | grep -qi 'as of' && echo "$r"; done); do
    python3 -c 'import sys; p, f = sys.argv[1:]; t = open(p).read(); open(p, "w").write(t.replace(f, "gone"))' "$REFRESH" "$f"
    run python3 "$C/tools/repo-lint.py"
    has "repo-lint refresh-list sees that $f has no area" "refresh-list $f"
    cp "$WORK/refresh.md" "$REFRESH"
  done
  sed 's/^model: opus/model: sonnet/' "$C/plugins/dimi/agents/verifier.md" > "$WORK/v.md" && cp "$WORK/v.md" "$C/plugins/dimi/agents/verifier.md"
  run python3 "$C/tools/repo-lint.py"
  has "repo-lint judge-tier refuses a verifier on a smaller model" "judge-tier"
  # No network: the registries are replaced by a table, so this tests the reading and comparing only.
  cat > "$WORK/versions.py" <<'PY'
import io, re, runpy, sys, contextlib, urllib.request
from pathlib import Path
script, change = sys.argv[1], sys.argv[2]
md = Path(script).parent.parent / "plugins/dimi/skills/harness-reference/references/frameworks.md"
text = md.read_text()
old = re.search(r"^\| CrewAI \| Python \| ([\d.]+)", text, re.M).group(1)
if change == "prerelease":
    md.write_text(text.replace(f"| {old} |", f"| {old}rc1 |"))
if change == "unlisted":
    md.write_text(text + "\n| New | Python | 9.9.9 |\n")
def fake(req, timeout=0):
    u = req.full_url
    if "/crewai/" in u:
        body = '{"versions": ["%s", "99.0.0"], "files": [{"filename": "crewai-%s.tar.gz", "yanked": false}, {"filename": "crewai-99.0.0.tar.gz", "yanked": "broken"}]}' % (old, old)
        return contextlib.closing(io.BytesIO(body.encode()))
    raise OSError("offline")
urllib.request.urlopen = fake
try:
    runpy.run_path(script, run_name="__main__")
finally:
    md.write_text(text)
PY
  run python3 "$WORK/versions.py" "$C/tools/registry-versions.py" none
  rc "registry-versions says when a registry was not read" 2
  has "registry-versions ignores a yanked release" "current  crewai"
  run python3 "$WORK/versions.py" "$C/tools/registry-versions.py" prerelease
  lacks "registry-versions does not read a prerelease as its final version" "current  crewai"
  run python3 "$WORK/versions.py" "$C/tools/registry-versions.py" unlisted
  has "registry-versions reports a version it has no row for" "UNLISTED 9.9.9"
fi

cd "$ROOT" || exit 1
echo "test-scripts: $RAN checks; $FAILS failure(s)"
[ "$FAILS" -eq 0 ]
