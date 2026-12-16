#!/usr/bin/env bash
# What the repository already has for its user interface, found mechanically so the design skills (ui-design,
# ui-critique, ux-copy, accessibility-audit) reuse it instead of inventing a second system: component and styling libraries,
# fonts, icons, tokens and how far the code strays from them, dark mode, shared components, stories, message
# catalogues and terminology files, accessibility tooling and tests, e2e setup, design documents.
# Called from the skills' `!` injection as  bash ui-surface.sh  — prints labelled lines; always exits 0.
. "$(dirname "$0")/../lib.sh"

block() { echo "- $1:"; if [ -n "$2" ]; then printf '%s\n' "$2" | sed 's/^/    /'; else echo "    none found"; fi; }

T=$(top)
if [ -z "$T" ]; then echo "- Repository: not a git repository; read the manifests and the styles by hand"; exit 0; fi
cd "$T" || exit 0
FILES=$(tracked_files)
SRC=$(printf '%s\n' "$FILES" | grep -vE '(^|/)(node_modules|dist|build|vendor|\.next|coverage|generated)/|\.(lock|min\.js|min\.css|map|snap)$|lock\.(json|yaml)$')
# Files that carry styling or markup; the counts below read at most 3,000 of them so a monorepo cannot stall the skill.
UI=$(printf '%s\n' "$SRC" | grep -E '\.(css|scss|sass|less|tsx|jsx|vue|svelte|astro|html|erb|hbs|twig)$' | grep -viE '(^|/)(tests?|__tests__|e2e|fixtures?|stories)/|\.(test|spec|stories)\.')
N_UI=$(printf '%s\n' "$UI" | grep -c .)
UI_READ=$(printf '%s\n' "$UI" | head -3000)
# count_files <ERE>: how many of those files contain a match.  top_files <ERE>: the five with the most matching lines.
count_files() { printf '%s\n' "$UI_READ" | grep . | tr '\n' '\0' | xargs -0 -r grep -lE -- "$1" -- 2>/dev/null | grep -c .; }
top_files() { printf '%s\n' "$UI_READ" | grep . | tr '\n' '\0' | xargs -0 -r grep -cE -- "$1" -- /dev/null 2>/dev/null | awk -F: '$NF > 0 { n = $NF; sub(/:[0-9]+$/, ""); print n "\t" $0 }' | sort -rn | head -5 | awk -F'\t' '{ print $2 " (" $1 ")" }'; }

echo "- Repository: $(basename "$T") · HEAD: $(git rev-parse --short HEAD 2>/dev/null || echo none) · branch: $(branch_name)"
json_tool || echo "- Note: none of jq, python3 or node is on PATH, so package.json and composer.json dependencies were not read"
MANIFESTS=$(printf '%s\n' "$FILES" | manifest_paths)
[ "$(printf '%s\n' "$MANIFESTS" | grep -c .)" -gt 40 ] && echo "- Note: more than 40 manifests; only the 40 nearest the root were read for dependencies"
DEPS=$(printf '%s\n' "$MANIFESTS" | dep_names)
echo "- UI files: $N_UI$([ "$N_UI" -gt 3000 ] && echo ' (the counts below read the first 3,000)')"

# Visual system
echo "- Framework: $(match_deps '(^|[^a-z0-9-])(react|next|remix|@remix-run/react|vue|nuxt|svelte|@sveltejs/kit|@angular/core|solid-js|astro|preact|lit|htmx\.org|django|flask|rails|laravel/framework)([^a-z0-9-]|$)')"
echo "- Component libraries and styling: $(match_deps "$UI_LIB_RE")"
echo "- Icon libraries: $(match_deps '(^|[^a-z0-9-])(lucide-react|lucide-vue-next|lucide|@heroicons/[a-z]+|@tabler/icons[a-z-]*|react-icons|@phosphor-icons/[a-z]+|@fortawesome/[a-z-]+|@mui/icons-material|@radix-ui/react-icons|@iconify/[a-z]+|@carbon/icons-react|feather-icons|@ant-design/icons)([^a-z0-9-]|$)')"
echo "- Motion, 3D and shader libraries: $(match_deps '(^|[^a-z0-9-])(framer-motion|motion|gsap|@react-spring/[a-z]+|react-spring|@formkit/auto-animate|animejs|lottie-web|lottie-react|@lottiefiles/[a-z-]+|@rive-app/[a-z0-9-]+|three|@react-three/[a-z]+|ogl|pixi\.js|@paper-design/shaders[a-z-]*|tailwindcss-animate)([^a-z0-9-]|$)')"
echo "- Font packages: $(match_deps '(^|[^a-z0-9-])(@fontsource(-variable)?/[a-z0-9-]+|geist|@next/font|typeface-[a-z0-9-]+)([^a-z0-9-]|$)')"
block "Font files in the repo" "$(printf '%s\n' "$FILES" | grep -iE '\.(woff2?|ttf|otf)$' | cap 8)"
block "Font families declared (most used first)" \
  "$(printf '%s\n' "$UI_READ" | grep . | tr '\n' '\0' | xargs -0 -r grep -ohiE -- 'font-family:[^;}]{2,80}|fontFamily:[^,}]{2,80}' -- 2>/dev/null | sed -E 's/[[:space:]]+/ /g' | sort | uniq -c | sort -rn | head -6 | count_reorder)"
block "Design tokens and theme files" "$(printf '%s\n' "$SRC" | grep -iE -- "$TOKEN_FILE_RE" | cap 15)"
echo "- Token use: files defining CSS custom properties: $(count_files '(^|[{;[:space:]])--[a-zA-Z0-9-]+[[:space:]]*:') · files reading var(--…): $(count_files 'var\(--')"
block "Raw colour literals outside token files (lines per file; each is a candidate, not a verdict)" \
  "$(UI_READ=$(printf '%s\n' "$UI_READ" | grep -viE -- "$TOKEN_FILE_RE") top_files '#[0-9a-fA-F]{3,8}([^0-9a-zA-Z_-]|$)|(rgba?|hsla?)\([0-9]')"
echo "- Distinct font sizes in px/rem: $(printf '%s\n' "$UI_READ" | grep . | tr '\n' '\0' | xargs -0 -r grep -ohE -- 'font-size:[[:space:]]*[0-9.]+(px|rem)' -- 2>/dev/null | tr -d ' ' | sort -u | grep -c .) · distinct border radii: $(printf '%s\n' "$UI_READ" | grep . | tr '\n' '\0' | xargs -0 -r grep -ohE -- 'border-radius:[[:space:]]*[0-9.]+(px|rem)' -- 2>/dev/null | tr -d ' ' | sort -u | grep -c .) (many values means no scale is enforced)"
echo "- Dark mode: files with prefers-color-scheme, color-scheme, light-dark(), a data-theme selector or dark: utilities: $(count_files 'prefers-color-scheme|color-scheme[[:space:]]*:|light-dark\(|\[data-theme|(^|[" ])dark:[a-z]')"
echo "- Reduced motion: files with prefers-reduced-motion, motion-reduce or a reducedMotion setting: $(count_files 'prefers-reduced-motion|motion-(reduce|safe):|[rR]educedMotion') · files that animate (CSS, Tailwind classes, Motion, GSAP, autoplay): $(count_files "$MOTION_RE")"
block "Shared components (the blocks to reuse before writing a new one)" \
  "$(printf '%s\n' "$SRC" | grep -iE '(^|/)(components?/ui|ui|design-system|packages/ui[^/]*|shared/components?|common/components?)/([^/]+/)?[^/]+\.(tsx|jsx|vue|svelte)$' | grep -viE '\.(test|spec|stories)\.' | cap 30)"
echo "- Stories: $(printf '%s\n' "$FILES" | grep -cE '\.stories\.(tsx|jsx|ts|js|mdx|svelte|vue)$') · Storybook config: $(printf '%s\n' "$FILES" | grep -E '(^|/)\.storybook/main\.[a-z]+$' | head -1 | grep . || echo none)"

# Words
echo "- Message libraries: $(match_deps '(^|[^a-z0-9-])(i18next|react-i18next|next-i18next|next-intl|react-intl|@formatjs/[a-z-]+|@lingui/[a-z-]+|vue-i18n|svelte-i18n|@ngx-translate/core|@angular/localize|typesafe-i18n|@inlang/paraglide-js|rosetta|polyglot|@fluent/[a-z-]+|babel|django|gettext|fluent[a-z.-]*)([^a-z0-9-]|$)')"
CATALOGUES=$(printf '%s\n' "$FILES" | grep -E '(^|/)(locales?|i18n|lang|translations?|messages)/.*\.(json|ya?ml|po|properties|ftl|xlf|arb)$|(^|/)en(-US|_US|-GB)?\.(json|ya?ml|po)$')
block "Message catalogues (interface text lives here; a string in a component is a finding)" "$(printf '%s\n' "$CATALOGUES" | grep . | cap 10)"
echo "- Locales (by catalogue name): $(printf '%s\n' "$CATALOGUES" | grep -oE '(^|[/._-])[a-z]{2}([-_][A-Z]{2})?(/|\.[a-z]+$)' | tr -d '/._' | sed -E 's/(json|yaml|yml|po|properties|ftl|xlf|arb)$//' | grep -E '^[a-z]{2}([-_]?[A-Z]{2})?$' | sort -u | tr '\n' ' ' | grep . || echo 'none found')"
block "Terminology, voice and content guides" "$(printf '%s\n' "$FILES" | grep -iE '(^|/)[^/]*(glossary|terminology|style-?guide|content-?guide|voice|tone|writing|microcopy|ux-?copy)[^/]*\.(md|mdx|txt|ya?ml|json)$|(^|/)\.vale\.ini$|(^|/)\.textlintrc[^/]*$|(^|/)\.alexrc[^/]*$' | cap 10)"

# Accessibility
echo "- Accessibility tooling: $(match_deps '(^|[^a-z0-9-])(axe-core|@axe-core/[a-z-]+|jest-axe|vitest-axe|cypress-axe|axe-playwright|eslint-plugin-jsx-a11y|eslint-plugin-vuejs-accessibility|eslint-plugin-svelte|@angular-eslint/eslint-plugin-template|eslint-plugin-lit-a11y|pa11y|pa11y-ci|lighthouse|@lhci/cli|@storybook/addon-a11y|react-aria|react-aria-components|@react-aria/[a-z-]+|@testing-library/[a-z-]+|guidepup|@guidepup/[a-z-]+)([^a-z0-9-]|$)')"
block "Accessibility tests and reports already in the repo" \
  "$(printf '%s\n' "$SRC" | grep -iE '(^|[/._-])(a11y|accessib[a-z]*|axe|wcag|vpat|acr)([/._-]|$)' | cap 10)"
echo "- ARIA use: files with a role= or aria-* attribute: $(count_files '(role|aria-[a-z]+)=') · files with a click handler on a div or span: $(count_files '<(div|span)[^>]*(onClick|@click|\(click\)|on:click)')"

# Evidence
block "Playwright and e2e configs" "$(printf '%s\n' "$FILES" | grep -E '(^|/)(playwright|cypress|wdio)[^/]*\.config\.(ts|js|mjs|cjs)$' | cap 5)"
echo "- e2e specs: $(printf '%s\n' "$FILES" | grep -cE '\.(spec|e2e)\.(ts|js)$|(^|/)(e2e|cypress)/.*\.(ts|js)$') · visual snapshots: $(printf '%s\n' "$FILES" | grep -cE '(-snapshots/|__image_snapshots__/).*\.png$')"
block "Design documents in the repo (read them before deciding anything)" \
  "$(printf '%s\n' "$FILES" | grep -iE '(^|/)(DESIGN|BRAND|UI|UX)[^/]*\.mdx?$|(^|/)docs?/[^/]*(design|brand|ui-|ux-|accessib|a11y)[^/]*\.mdx?$|(^|/)\.claude/rules/[^/]*(design|ui|ux|frontend|accessib|a11y|copy|content)[^/]*\.md$|(^|/)\.claude/report-theme\.css$' | cap 10)"
p="$T/.claude/fde-client-profile.md"
if [ -f "$p" ]; then echo "- Client profile: $p (brand, accessibility standard, languages and approvals come from it)"; else echo "- Client profile: none"; fi
exit 0
