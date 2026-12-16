#!/usr/bin/env bash
# Shared helpers for the hook scripts, scripts/review.sh and the skill state scripts in state/.
#
# Skills call a script from a `!` injection or a bash block as one plain command, e.g.
#   !`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/<skill>.sh '${user_config.a}' '${user_config.b}'`
# pre-approved by `Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*)` in the skill's allowed-tools: inline compound
# shell fails Claude Code's injection check, and a command that expands a variable cannot be pre-approved.
# An option that is not configured arrives as the literal text `${user_config.<key>}`, so every value starting
# with `$` is treated as unset. State scripts must always exit 0: a failing injection aborts the skill.

# ---- options -------------------------------------------------------------------------------------------
# opt <value> [default]: the value, or the default when it is empty or an unsubstituted placeholder.
opt() { case "${1-}" in ''|'$'*) printf '%s' "${2-}" ;; *) printf '%s' "$1" ;; esac; }

# resolve_db <value>: configured default branch > origin/HEAD > main.
resolve_db() {
  local db; db=$(opt "${1-}")
  [ -z "$db" ] && db=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||')
  printf '%s' "${db:-main}"
}

# resolve_tr <value>: the ticket regex as POSIX ERE ('' when set to none); `\d` is read as [0-9] (grep -E has no \d).
resolve_tr() {
  local tr; tr=$(opt "${1-}" '[A-Z][A-Z0-9]+-[0-9]+')
  case "$tr" in none|NONE|None) tr='' ;; esac
  printf '%s' "$tr" | sed 's/\\d/[0-9]/g'
}

# resolve_marker <value>: the demo-only marker, DEMO-ONLY by default.
resolve_marker() { opt "${1-}" DEMO-ONLY; }

# valid_ere <regex>: true when grep -E accepts it (an invalid user regex must not read as "nothing found").
valid_ere() { printf 'x\n' | grep -E -- "$1" >/dev/null 2>&1; [ $? -le 1 ]; }

# ---- JSON (jq > python3 > node) ------------------------------------------------------------------------
# The hooks read their input and package.json through these, so they work on machines without jq.
# json_tool: the first working reader (jq, python3 or node), remembered for the script's lifetime; fails when none.
json_tool() {
  if [ -z "${_JSON_TOOL+x}" ]; then
    _JSON_TOOL=
    if command -v jq >/dev/null 2>&1 && jq -n '$ARGS' --args >/dev/null 2>&1; then _JSON_TOOL=jq   # jq 1.6+ ($ARGS)
    # A python3 that cannot run (the Windows Store stub) must not count.
    elif command -v python3 >/dev/null 2>&1 && python3 -c 'import json' >/dev/null 2>&1; then _JSON_TOOL=python3
    elif command -v node >/dev/null 2>&1; then _JSON_TOOL=node; fi
  fi
  [ -n "$_JSON_TOOL" ]
}

# json_get <key>…: the value at that key path in the JSON on stdin: strings raw, other values as JSON, nothing when
# the path is missing or null or the input is not JSON. Keys are separate arguments, so a key may contain dots.
json_get() {
  json_tool || return 0
  case "$_JSON_TOOL" in
    jq) jq -r 'reduce $ARGS.positional[] as $k (.; if type == "array" then (try .[$k | tonumber] catch null) elif type == "object" then .[$k] else null end)
      | if . == null then empty elif type == "string" then . else tojson end' --args "$@" 2>/dev/null ;;
    python3) python3 -c '
import json, sys
try:
    v = json.load(sys.stdin)
    for k in sys.argv[1:]:
        v = v[int(k)] if isinstance(v, list) else v[k]
except Exception:
    v = None
if v is not None:
    sys.stdout.write(v if isinstance(v, str) else json.dumps(v, separators=(",", ":")))
    sys.stdout.write("\n")' "$@" 2>/dev/null ;;
    node) node -e '
let v; try { v = JSON.parse(require("fs").readFileSync(0, "utf8")); for (const k of process.argv.slice(1)) v = v[k] } catch { v = undefined }
if (v !== undefined && v !== null) process.stdout.write((typeof v === "string" ? v : JSON.stringify(v)) + "\n")' "$@" 2>/dev/null ;;
  esac
}

# json_message <text>: {"systemMessage": text} on stdout (a hook's warning to the user); nothing without a reader.
json_message() {
  json_tool || return 0
  case "$_JSON_TOOL" in
    jq) jq -cn --arg m "$1" '{systemMessage: $m}' ;;
    python3) python3 -c 'import json, sys; print(json.dumps({"systemMessage": sys.argv[1]}))' "$1" ;;
    node) node -e 'console.log(JSON.stringify({systemMessage: process.argv[1]}))' "$1" ;;
  esac
}

# ---- repository ----------------------------------------------------------------------------------------
# top: the repository top level, or nothing outside a git repository.
top() { git rev-parse --show-toplevel 2>/dev/null; }

# branch_name: the current branch (also on an unborn branch), else detached-<sha>, else nothing.
branch_name() {
  git symbolic-ref --short HEAD 2>/dev/null && return 0
  local s; s=$(git rev-parse --short=12 HEAD 2>/dev/null) && printf 'detached-%s\n' "$s"
}

# safe_name <branch>: the branch as one file-name component, one-to-one and valid on Windows too
# (% first, then / \ : * ? " < > |), so feat/a-b and feat-a/b never share a report.
safe_name() {
  printf '%s' "$1" | sed -e 's/%/%25/g' -e 's|/|%2F|g' -e 's|\\|%5C|g' -e 's/:/%3A/g' -e 's/\*/%2A/g' \
    -e 's/?/%3F/g' -e 's/"/%22/g' -e 's/</%3C/g' -e 's/>/%3E/g' -e 's/|/%7C/g'
}

# hash_stdin: a hex hash of stdin (sha1sum > shasum > cksum: GNU, stock macOS, anything).
hash_stdin() {
  if command -v sha1sum >/dev/null 2>&1; then sha1sum | cut -c1-40
  elif command -v shasum >/dev/null 2>&1; then shasum -a 1 | cut -c1-40
  else cksum | awk '{ printf "%08x%08x\n", $1, $2 }'; fi
}
# project_key: the name the hooks share for this repository's state files. Run it from the top level.
project_key() { pwd | hash_stdin | cut -c1-12; }

# with_timeout <seconds> <cmd…>: GNU timeout > gtimeout > perl alarm > no timeout. Exit 124 on timeout;
# the perl path kills the whole process group, so a package manager's children die with it.
with_timeout() {
  local s="$1"; shift
  if command -v timeout >/dev/null 2>&1; then timeout "$s" "$@"
  elif command -v gtimeout >/dev/null 2>&1; then gtimeout "$s" "$@"
  elif command -v perl >/dev/null 2>&1; then
    perl -e 'my $s=shift; my $pid=fork; if(!$pid){ setpgrp(0,0); exec @ARGV } $SIG{ALRM}=sub{ kill "TERM", -$pid; waitpid $pid,0; exit 124 }; alarm $s; waitpid $pid,0; exit(($?>>8) & 255)' "$s" "$@"
  else "$@"; fi
}

# ---- the change ----------------------------------------------------------------------------------------
# NEVER_DUMP_RE: untracked files whose content never enters a diff or a scan output (listed by name only).
# LOCAL_STATE_RE: paths the tooling itself leaves in the repo (hook state, agent worktrees under .claude/worktrees/),
# never part of the change.
LOCAL_STATE_RE='^\.claude/(\.cache|worktrees)/'

NEVER_DUMP_RE='(^|/)\.env(\.|$)|(^|/)\.(npmrc|netrc|pypirc|pgpass)$|(^|/)id_(rsa|dsa|ecdsa|ed25519)|(^|/)credentials|\.(pem|key|p12|pfx|jks|keystore|kdbx|tfstate|sqlite|sqlite3|db|dump|bak)$|\.tfstate\.backup$|storageState|(^|/)\.auth/|^\.claude/\.cache/'

# git_diff <args…>: git diff in a fixed, parseable format whatever the user's config (paths unquoted, a/ b/
# prefixes, no colour, no external diff tool, no core.autocrlf "LF will be replaced by CRLF" warnings on stderr).
git_diff() { git -c core.quotePath=false -c core.safecrlf=false -c diff.noprefix=false -c diff.mnemonicPrefix=false -c color.ui=never diff --no-color --no-ext-diff "$@"; }

# change_diff <base>: the whole change against <base> — committed, staged, unstaged and untracked — as one
# diff, run from the top level. Untracked files join through a throwaway index (git add -N), never the real one;
# NEVER_DUMP_RE files and binaries are left out.
change_diff() {
  local base="$1" ix rc
  ix=$(mktemp 2>/dev/null) || { git_diff "$base"; return; }
  rm -f "$ix"; cp "$(git rev-parse --git-path index)" "$ix" 2>/dev/null   # no index yet: git starts an empty one
  git ls-files --others --exclude-standard 2>/dev/null | grep -vE -- "$NEVER_DUMP_RE" | grep -vE -- "$LOCAL_STATE_RE" \
    | GIT_INDEX_FILE="$ix" git add -N --pathspec-from-file=- 2>/dev/null
  GIT_INDEX_FILE="$ix" git_diff "$base"; rc=$?
  rm -f "$ix"; return $rc
}

# diff_added_lines: a unified diff on stdin -> "path:line:text" for each added line (file line numbers).
# Headers are read only between hunks: inside one, the @@ counts say how many lines belong to it, so an added
# line whose text starts with "++ " or "--- " is never mistaken for a file header.
diff_added_lines() {
  awk '
    function hunk(h,  a) { split(h, a, ","); n = substr(a[1], 2) + 0; nl = (2 in a) ? a[2] + 0 : 1 }
    ol > 0 || nl > 0 {
      c = substr($0, 1, 1)
      if (c == "+") { if (f != "") print f ":" n ":" substr($0, 2); n++; nl-- }
      else if (c == "-") ol--
      else if (c == " " || $0 == "") { n++; ol--; nl-- }
      next
    }
    /^\+\+\+ / { f = substr($0, 5); sub(/\t.*$/, "", f); if (f == "/dev/null") f = ""; else sub(/^b\//, "", f); next }
    /^@@ / { split($2, o, ","); ol = (2 in o) ? o[2] + 0 : 1; hunk($3) }'
}

# diff_new_files: NUL-separated paths of the files a unified diff (stdin) adds; binary and empty files included.
diff_new_files() {
  awk '
    function hunk(h,  a) { split(h, a, ","); nl = (2 in a) ? a[2] + 0 : 1 }
    ol > 0 || nl > 0 { c = substr($0, 1, 1); if (c == "+") nl--; else if (c == "-") ol--; else if (c == " " || $0 == "") { ol--; nl-- }; next }
    /^diff --git / { if (nf && p != "") print p; nf = 0; p = ""; d = substr($0, 12); h = int((length(d) - 1) / 2); if (substr(d, 1, 2) == "a/") p = substr(d, h + 4); next }
    /^new file mode/ { nf = 1; next }
    /^\+\+\+ / { if (nf) { p = substr($0, 5); sub(/\t.*$/, "", p); sub(/^b\//, "", p) }; next }
    /^@@ / { split($2, o, ","); ol = (2 in o) ? o[2] + 0 : 1; hunk($3) }
    END { if (nf && p != "") print p }' | tr '\n' '\0'
}

# tree_fingerprint <base>: a short hash of the content of every path the change touches against <base>
# (committed, staged, unstaged or untracked; deleted paths count as deleted). Content only, so committing
# reviewed work leaves it unchanged and any later edit changes it. One git process hashes all files.
tree_fingerprint() {
  local t; t=$(top) || return 0
  ( cd "$t" || exit 0
    L=$( { git -c core.quotePath=false diff --name-only --no-renames "$1" 2>/dev/null
           git -c core.quotePath=false ls-files --others --exclude-standard 2>/dev/null; } | grep -vE -- "$LOCAL_STATE_RE" | sort -u )
    E=$(printf '%s\n' "$L" | while IFS= read -r f; do [ -f "$f" ] && printf '%s\n' "$f"; done)
    { if [ -n "$E" ]; then printf '%s\n' "$E" | git hash-object --stdin-paths 2>/dev/null | paste -d' ' - /dev/fd/3 3<<EOF
$E
EOF
      fi
      printf '%s\n' "$L" | while IFS= read -r f; do [ -n "$f" ] && [ ! -f "$f" ] && printf 'deleted %s\n' "$f"; done
    } | hash_stdin | cut -c1-12 )
}

# secret_hits <base>: secret-shaped added lines of the whole change ("path:line:<redacted>"), at most 20.
secret_hits() {
  local t; t=$(top) || return 0
  ( cd "$t" && change_diff "$1" | diff_added_lines | grep -iE -- "$SECRET_RE" | redact | cut -c1-160 | cap 20 )
}

# ---- scans over "path:line:text" lines -----------------------------------------------------------------
# SECRET_RE: secret-shaped tokens; the only copy.
SECRET_RE='(-----BEGIN (RSA|EC|OPENSSH|DSA|PGP)? ?PRIVATE KEY.*|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,}|npm_[A-Za-z0-9]{36}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|Bearer [A-Za-z0-9._~+/-]{20,}|[A-Za-z][A-Za-z0-9+.-]*://[^/[:space:]:@]+:[^/[:space:]@]+@|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}(\.[A-Za-z0-9_-]+)?|(api[_-]?key|secret|password|passwd|token|private[_-]?key|access[_-]?key)["'"'"']?[[:space:]]*[=:][[:space:]]*("[^"]{8,}"|'"'"'[^'"'"']{8,}'"'"'|[A-Za-z0-9/+_=.~-]{8,}))'

# redact: mask secret-shaped lines ("path:line:text"). A line with `key = value` / `key: value` keeps the
# text up to the first = or : and loses the rest; any other line keeps only its path and line number.
redact() {
  sed -E -e '/^[^:]*:[0-9]+:[^=:]*[=:]/!s/^([^:]*:[0-9]+:).*$/\1<redacted>/' \
         -e 's/^([^:]*:[0-9]+:[^=:]*[=:][[:space:]]*).{4,}$/\1<redacted>/' \
         -e "s#$SECRET_RE#<redacted>#g"   # '#' as delimiter: SECRET_RE contains / and | but never #
}

# tracked_files: the tracked regular files, unescaped: no symlinks (mode 120000: a committed link to a device or a FIFO
# would hang any wc/grep that follows it, under a skill injection until the command timeout), no submodule gitlinks
# (160000), and no name git still quotes (a tab or newline in the path stays C-quoted whatever core.quotePath says).
tracked_files() { git -c core.quotePath=false ls-files -s 2>/dev/null | awk -F'\t' '$1 !~ /^(120000|160000)/ && $2 !~ /^"/ { print $2 }'; }
# count_reorder: "   12 path with spaces" (uniq -c, wc -l) → "path with spaces 12"; paths keep their spaces.
count_reorder() { sed -E 's/^ *([0-9]+) (.*)$/\2 \1/'; }
# cap <n>: the first n lines of stdin, then a count of the rest.
cap() { awk -v n="$1" 'NR <= n { print } END { if (NR > n) print "… and " NR - n " more" }'; }

# The dependencies a repository declares, for the state scripts that report which libraries it already uses.
# manifest_paths: the manifests among the tracked files on stdin, shallowest first, so the root ones survive a cap.
manifest_paths() {
  grep -E '(^|/)(package\.json|pyproject\.toml|requirements[^/]*\.txt|go\.mod|Cargo\.toml|Gemfile|composer\.json)$' | awk '{ print gsub("/", "/") "\t" $0 }' | sort -n | cut -f2-
}
# dep_names: dependency names from the manifests on stdin (the 40 nearest the root). Manifests only: a lockfile would
# also list transitive packages, which are not the repository's choice. package.json through its dependency keys, so
# a description or a script line never reads as a library; other manifests line by line, skipping prose fields.
dep_names() {
  head -40 | grep . | while IFS= read -r m; do
    case "$m" in
      *package.json|*composer.json)
        for k in dependencies devDependencies require require-dev; do json_get "$k" < "$m" | grep -oE '"[^"]+":' | tr -d '":'; done ;;
      *.toml)   # only the dependency tables: a [package] or [project] field called name or url is not a dependency
        awk '/^[[:space:]]*\[/ { skip = ($0 ~ /^[[:space:]]*\[(package|project|tool\.|build-system|workspace)/ && $0 !~ /dependencies/) } !skip' -- "$m" 2>/dev/null ;;
      *requirements*.txt) grep -vE '^[[:space:]]*(#|-)' -- "$m" 2>/dev/null ;;
      *) grep -vE '^[[:space:]]*#' -- "$m" 2>/dev/null ;;
    esac
  done | tr -d '"'
}
# match_deps <regex>: the names in $DEPS (dep_names output) that match, lower-cased, de-duplicated, on one line.
match_deps() { local m; m=$(printf '%s\n' "$DEPS" | grep -oiE -- "$1" | tr 'A-Z' 'a-z' | sed -E 's/^[^a-z@]+//; s/[^a-z0-9.-]+$//' | sort -u | tr '\n' ' '); printf '%s' "${m:-none found}"; }
# Shared by the state scripts that report the repository's UI stack.
UI_LIB_RE='(^|[^a-z0-9-])(@mui/material|@mantine/core|@chakra-ui/react|antd|@radix-ui/[a-z-]+|@headlessui/react|@shadcn/ui|shadcn|tailwindcss|styled-components|@emotion/react|@vanilla-extract/css|@stitches/react|bootstrap|primereact|@fluentui/react|@carbon/react)([^a-z0-9-]|$)'
# MOTION_RE: a line that makes something move: CSS, Tailwind classes, Motion (Framer Motion), GSAP, the Web Animations
# API, autoplay. Read by grep -E and by awk, so bracket expressions stand in for backslash escapes.
MOTION_RE="(^|[^a-zA-Z-]|-webkit-)(transition|animation)[[:space:]]*:|@keyframes"
MOTION_RE="$MOTION_RE|(^|[\"'\`: ])(animate-([a-mo-z[]|n[a-np-z])|transition-(all|colors|opacity|shadow|transform|[[])|transition duration-)"
MOTION_RE="$MOTION_RE|<motion[.][a-zA-Z]|gsap[.](to|from|fromTo|timeline)[(]|[.]animate[(]|useSpring[(]"
MOTION_RE="$MOTION_RE|<video[^>]*[[:space:]]auto[pP]lay|^[+]?[[:space:]]*auto[pP]lay([[:space:]=>/]|\$)"
TOKEN_FILE_RE='(^|/)[^/]*(tokens?|theme|palette|colou?rs?)[^/]*\.(ts|tsx|js|css|scss|json)$|tailwind\.config\.[a-z]+$'

# NOTE_RE: session narrative and working notes that do not belong in code comments (tidy, commit-push-pr).
# Narrative words are matched in their narrative shape only: "this session", "temporary fix", "quick hack",
# "Claude added"; a plain "session", "temporary", "hack" or "assistant" is product vocabulary (a session cookie,
# a temporary buffer, an in-app assistant) and is not flagged. A comment that cites a URL is a why-comment with
# its upstream reference (note_lines skips it for the narrative check, never for a ticket key or customer term).
NOTE_RE='as discussed|per the (ticket|workbook|customer|call|review)|for now|temporar(y|ily) (fix|hack|workaround|solution|measure|until|while)|(quick|temp|ugly|dirty|nasty) hack|hack(ed|y)? (in|together|for now)|quick fix|(claude|copilot|the assistant|the model) (added|changed|wrote|suggested|said|generated|made|did|removed)|claude code|(this|that|the|last|previous|current|earlier|next|pair) session|session (notes?|narrative|transcript)|step [0-9]|plan\.md|handoff|added (as part of|for|in)|updated (on|to)|changed (to|from)|20[0-9]{2}-[0-9]{2}-[0-9]{2}|see (above|below)|this (function|method|class|file) (does|is|handles|returns)'
# Comment-shaped text: a marker at the start or after whitespace (not the // of a URL, nor #fff).
COMMENT_RE='^[^:]*:[0-9]+:(.*[[:space:]])?(//|/\*|<!--|#([[:space:]]|$))|^[^:]*:[0-9]+:[[:space:]]*\*|"""'"|'''"

# note_lines <ticket regex> [customer terms]: comment lines on stdin ("path:line:text") that carry a ticket key
# (case-sensitive), a customer term or session narrative (case-insensitive). Candidates, not verdicts.
note_lines() {
  local tr="${1-}" terms="${2-}" c
  c=$(grep -E -- "$COMMENT_RE")
  [ -n "$c" ] || return 0
  { [ -n "$tr" ] && printf '%s\n' "$c" | grep -E -- "$tr"
    [ -n "$terms" ] && printf '%s\n' "$c" | grep -iE -- "($terms)"
    printf '%s\n' "$c" | grep -vE -- 'https?://' | grep -iE -- "($NOTE_RE)"; } | awk '!seen[$0]++'
}
