#!/usr/bin/env bash
# Tests for plugins/dimi/scripts/ui-lint.sh.
#
#     bash tools/test-ui-lint.sh
#
# Each case is one added line (or a few) in a named file: hit says which rule must report it, miss which rule must
# not. The exit status is checked too: 1 for an error rule, 0 for a review rule.
# Repository tooling, not shipped with the plugin.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
LINT="$ROOT/plugins/dimi/scripts/ui-lint.sh"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
FAILS=0; RAN=0
fail() { FAILS=$((FAILS + 1)); echo "FAIL $1"; }

# lint <file> <content>: OUT and RC of the check on a diff that adds that content.
lint() {
  { printf -- '--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%s @@\n' "$1" "$(printf '%s\n' "$2" | grep -c '')"; printf '%s\n' "$2" | sed 's/^/+/'; } > "$WORK/d.diff"
  OUT=$(bash "$LINT" "$WORK/d.diff" 2>&1); RC=$?
}
# hit <level> <rule> <file> <content>: reported exactly once, at that level, with the matching exit status.
hit() {
  RAN=$((RAN + 1)); lint "$3" "$4"
  local n want=0; [ "$1" = error ] && want=1
  n=$(printf '%s\n' "$OUT" | grep -c "^$1 $2 ")
  [ "$n" = 1 ] || fail "$2 should report once, reported $n: $4"
  [ "$RC" = "$want" ] || fail "$2 should exit $want, exited $RC: $4"
}
# miss <rule> <file> <content>: that rule says nothing, and the check itself ran cleanly.
miss() {
  RAN=$((RAN + 1)); lint "$2" "$3"
  printf '%s\n' "$OUT" | grep -qE "^(error|review) $1 " && fail "$1 should not report: $3"
  printf '%s\n' "$OUT" | tail -1 | grep -q '^ui-lint: ' || fail "no summary line: $3"
}

hit  error raw-colour a.css '.a { color: #ff0000; }'
miss raw-colour a.css '.a { color: var(--color-text); }'
miss raw-colour tokens.css '  --red: #ff0000;'
hit  error focus-removed a.css '.a:focus { outline: none; }'
miss focus-removed a.tsx '<a className="outline-none focus-visible:ring-2" />'
hit  error click-on-non-control a.tsx '<div onClick={go}>Go</div>'
miss click-on-non-control a.tsx '<button onClick={go}>Go</button>'
hit  error positive-tabindex a.tsx '<button tabIndex={3}>Go</button>'
miss positive-tabindex a.tsx '<button tabIndex={0}>Go</button>'
hit  error empty-message a.tsx '<p>Something went wrong</p>'
miss empty-message a.tsx '<p>The file is larger than 10 MB</p>'
hit  error click-here a.html '<a href="/x">Click here</a>'
miss click-here a.html '<a href="/x">Read the guide</a>'

hit  review img-alt a.html '<img src="a.png">'
miss img-alt a.html '<img src="a.png" alt="">'
hit  review unnamed-confirmation a.tsx '<p>Are you sure?</p>'
miss unnamed-confirmation a.tsx '<p>Delete this report?</p>'
hit  review hand-built-plural a.tsx '<p>{n} file(s)</p>'
miss hand-built-plural a.tsx '<p>{n} files</p>'
hit  review placeholder a.html '<input placeholder="Name">'
miss placeholder a.html '<input aria-label="Name" placeholder="Name">'
hit  review aria-role a.tsx '<span role="button">Go</span>'
miss aria-role a.tsx '<p role="status">Saved</p>'
hit  review hidden-from-at a.tsx '<span aria-hidden="true">x</span>'
miss hidden-from-at a.tsx '<span aria-hidden="false">x</span>'
hit  review off-scale-spacing a.css '.a { margin: 7px; }'
miss off-scale-spacing a.css '.a { margin: 8px; }'

hit  review motion a.css '.a { transition: opacity 1s; }
.b { animation: spin 1s; }'
hit  review motion a.css '@keyframes spin {'
hit  review motion a.css '.a { -webkit-transition: opacity 1s; }'
hit  review motion a.tsx '<i className="animate-spin" />'
hit  review motion a.tsx '<i className="p-2 hover:transition-all" />'
hit  review motion a.tsx '<i className="transition duration-200" />'
hit  review motion a.tsx '<i className="animate-[wiggle_1s]" />'
hit  review motion a.tsx '<motion.div animate={{ x: 1 }} />'
hit  review motion a.tsx 'gsap.to(el, { x: 1 })'
hit  review motion a.tsx 'el.animate(frames, 200)'
hit  review motion a.html '<video src="a.mp4" autoplay muted></video>'
hit  review motion a.tsx '<video
  autoPlay
/>'
miss motion a.tsx '<i className="animate-none motion-reduce:transition-none" />'
miss motion a.tsx '<p>The transition is complete</p>'
miss motion a.tsx 'import { Panel } from "./animate-panel"'
miss motion a.html '<video src="a.mp4" controls></video>'

hit  review canvas a.html '<canvas id="c"></canvas>'
hit  review canvas a.vue '<canvas
  ref="c"'
hit  review canvas a.tsx "import { Canvas } from '@react-three/fiber'
<Canvas>"
hit  review canvas a.tsx 'const gl = el.getContext("webgl2")'
hit  review canvas a.tsx "import * as THREE from 'three'"
hit  review canvas a.tsx "import { useRive } from '@rive-app/react-canvas'"
miss canvas a.tsx '<CanvasToolbar title="three items" />'
miss canvas a.tsx 'import { x } from "./three-columns"'
miss canvas a.css '.canvas { display: block; }'

hit  review translucent-surface a.css '.a { backdrop-filter: blur(8px); }
.b { -webkit-backdrop-filter: blur(8px); }'
hit  review translucent-surface a.tsx '<nav className="backdrop-blur-md" />'
hit  review translucent-surface a.tsx "const s = { backdropFilter: 'blur(8px)' }"
miss translucent-surface a.css '.a { backdrop-filter: none; }'
miss translucent-surface a.tsx "const s = { backdropFilter: 'none' }"
miss translucent-surface a.tsx '<div className="backdrop-blur-none" />'

# Files the check leaves alone.
miss canvas a.ts "import * as THREE from 'three'"
miss click-here a.test.tsx '<a href="/x">Click here</a>'

echo "test-ui-lint: $RAN cases; $FAILS failure(s)"
[ "$FAILS" -eq 0 ]
