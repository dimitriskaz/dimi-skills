#!/usr/bin/env bash
# Deterministic checks on the lines a change adds to user-interface files. The design skills used to carry these as
# lists of greps for a model to run and interpret; a check that runs the same way every time is worth more than an
# instruction, and its message reaches the author at the moment the line is written.
#   ui-lint.sh <diff file>          a unified diff (review.sh build writes one)
#   ui-lint.sh --tree [base ref]    the working tree against a ref (default HEAD), untracked files included
# Prints one line per hit:  <level> <rule> <path>:<line>  <message>
#   error   the line is wrong as it stands; the message names the fix. Exit status 1 when any error is found.
#   review  a candidate that needs a person or a model to read around it. Never fails the run.
# Only added lines in UI files are checked; token and theme files, and lines that define a custom property, are
# exempt from the colour rule (that is where a colour literal belongs). Exit 0 with a note
# when there is nothing to check, so a skill or a hook that calls it is never aborted for lack of input.
. "$(dirname "$0")/lib.sh"

if [ "${1-}" = "--tree" ]; then
  T=$(top); [ -n "$T" ] || { echo "ui-lint: not a git repository"; exit 0; }
  cd "$T" || exit 0
  BASE="${2:-HEAD}"
  case "$BASE" in -*) echo "ui-lint: not a ref: $BASE" >&2; exit 2 ;; esac
  DIFF=$( { git_diff "$BASE" -- 2>/dev/null; git ls-files --others --exclude-standard -z 2>/dev/null | while IFS= read -r -d '' f; do git_diff --no-index -- /dev/null "$f" 2>/dev/null; done; } )
else
  [ -f "${1-}" ] || { echo "usage: ui-lint.sh <diff file> | --tree [base ref]" >&2; exit 2; }
  DIFF=$(cat -- "$1")
fi
[ -n "$DIFF" ] || { echo "ui-lint: no changes to check"; exit 0; }

# The pattern goes through the environment, not -v: -v would process its backslashes as escape sequences.
printf '%s\n' "$DIFF" | TOKEN_RE="$TOKEN_FILE_RE" MOTION_RE="$MOTION_RE" awk '
BEGIN { token_re = ENVIRON["TOKEN_RE"]; motion_re = ENVIRON["MOTION_RE"] }
function hit(level, rule, msg) { printf "%s %s %s:%d  %s\n", level, rule, path, line, msg; if (level == "error") errors++; else reviews++ }
/^\+\+\+ / { path = $0; sub(/^\+\+\+ (b\/)?/, "", path); sub(/\t.*$/, "", path)
  ui = (path ~ /\.(css|scss|sass|less|tsx|jsx|vue|svelte|astro|html|erb|hbs|twig)$/) && (path !~ /(^|\/)(tests?|__tests__|e2e|fixtures?|stories)\/|\.(test|spec|stories)\./)
  tokens = (tolower(path) ~ token_re); next }
/^@@ / { for (i = 1; i <= length($0); i++) if (substr($0, i, 1) == "+") { n = substr($0, i + 1); sub(/[^0-9].*$/, "", n); line = n - 1; break } ; next }
/^\+/ { line++; if (!ui) next
  s = substr($0, 2); files[path] = 1
  if (!tokens && path !~ /\.svg$/ && s ~ /(#[0-9a-fA-F][0-9a-fA-F][0-9a-fA-F]([0-9a-fA-F]([0-9a-fA-F][0-9a-fA-F]([0-9a-fA-F][0-9a-fA-F])?)?)?([^0-9a-zA-Z_-]|$))|((rgba?|hsla?|oklch|oklab)\([0-9. ])/ && s !~ /(href|src|url\(|id=|#[0-9a-fA-F]+["'"'"']?\))/ && s !~ /^[ \t]*--[a-zA-Z0-9-]+[ \t]*:/)
    hit("error", "raw-colour", "A colour written as a literal. Use a role token; if none fits, add one to the token file with its light and dark values.")
  if (s ~ /outline:[ \t]*["'"'"']?(none|0)([^0-9.a-z]|$)|(^|[" \t])(focus:)?outline-none([" \t]|$)/ && s !~ /focus-visible:|:focus-visible/)
    hit("error", "focus-removed", "The focus indicator is removed. Keyboard users cannot see where they are. Style :focus-visible instead of removing the outline.")
  if (s ~ /<(div|span|li|td|tr|img|p|section)[^>]*(onClick|@click|\(click\)|on:click)/ && s !~ /role=/)
    hit("error", "click-on-non-control", "A click handler on an element that is not a control: no keyboard access, no role, no name. Use a <button> for an action or an <a> for navigation.")
  if (s ~ /tab[iI]ndex=[{"'"'"' ]*[1-9]/)
    hit("error", "positive-tabindex", "A positive tabindex reorders focus for the whole page. Use 0, and put the element where it belongs in the document order.")
  if (s ~ /(Something went wrong|An error (has )?occurred|Oops|Uh-oh|Whoops)/)
    hit("error", "empty-message", "A message with no content. Say what happened, whether the work is safe, and what to do next; give each cause its own message.")
  if (s ~ />[ \t]*(Click here|click here)[ \t]*</)
    hit("error", "click-here", "Link text that says nothing out of context. Name the destination or the action.")
  if (s ~ /<img[ \t>]/ && s ~ />/ && s !~ /alt=/)
    hit("review", "img-alt", "An image tag with no alt on this line. Informative image: say what it shows. Decoration: alt=\"\".")
  if (s ~ /Are you sure/)
    hit("review", "unnamed-confirmation", "A confirmation that names nothing. Ask the question with the object in it and repeat the verb on the button.")
  if (s ~ /\(s\)/)
    hit("review", "hand-built-plural", "A plural built by hand. Use the message format plural rules.")
  if (s ~ /placeholder=/ && s !~ /(aria-label|aria-labelledby)=/)
    hit("review", "placeholder", "A placeholder: check the field also has a visible label, and that no instruction lives only here.")
  if (s ~ /role="(button|link|checkbox|tab|menuitem|option|switch|grid|listbox|combobox|tree|dialog)"/)
    hit("review", "aria-role", "An ARIA role: a native element is better; if the role stays, its keyboard model and state must come with it.")
  if (s ~ /(aria-hidden="true"|[ \t]inert[ \t>=])/)
    hit("review", "hidden-from-at", "Hidden from assistive technology: nothing focusable may be inside.")
  if (s ~ motion_re && !motion[path]++)
    hit("review", "motion", "Motion added in this file: durations from the scale, and a reduced-motion path. Anything that starts by itself and runs longer than five seconds needs a way to pause it.")
  if (s ~ /<[cC]anvas([ \t>\/]|$)|getContext\(["'"'"'](experimental-)?webgl|WebGLRenderer|["'"'"'](three|ogl|pixi\.js|@react-three\/fiber|@paper-design\/shaders-react|@rive-app\/[a-z0-9-]+)["'"'"']/ && !canvas[path]++)
    hit("review", "canvas", "Canvas or WebGL rendering added in this file. If it animates: a still version under reduced motion, and paused when off screen. Either way: nothing essential exists only in the canvas, because assistive technology cannot read it.")
  if (s ~ /backdrop-filter[ \t]*:|[bB]ackdropFilter["'"'"']?[ \t]*:|backdrop-blur/ && s !~ /[fF]ilter["'"'"']?[ \t]*:[ \t]*["'"'"']?none|backdrop-blur-none/ && !translucent[path]++)
    hit("review", "translucent-surface", "A see-through surface: check the contrast of its text and icons over the lightest and the darkest content that can pass behind it, and give it a solid background where the effect is unsupported or reduced transparency is requested.")
  if (s ~ /(margin|padding|gap|top|left|right|bottom|width|height)[^;:]*:[ \t]*([^;]*[^0-9.a-z-])?(1|3|5|7|9|11|13|15|17|19)px/ && !tokens)
    hit("review", "off-scale-spacing", "A pixel value that is not on a 4 px scale. Use a spacing token.")
  next }
/^[ ]/ { line++ }
END { n = 0; for (f in files) n++
  if (n == 0) { print "ui-lint: no user-interface files in this change"; exit 0 }
  printf "ui-lint: %d UI file(s), %d error(s), %d to review\n", n, errors + 0, reviews + 0
  exit (errors > 0) ? 1 : 0 }'
