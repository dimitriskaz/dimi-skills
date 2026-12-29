#!/usr/bin/env python3
"""Checks for this repository's own rules, so they are enforced by a command instead of remembered from CLAUDE.md.

    python3 tools/repo-lint.py

Each failure prints  <rule> <path>[:<line>]  <what is wrong and how to fix it>  and the exit status is 1.
A rule that can be checked belongs here; CLAUDE.md keeps only what needs judgement.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "dimi"
SKILLS = PLUGIN / "skills"
errors = []


def fail(rule, path, msg, line=None):
    where = str(Path(path).relative_to(ROOT)) + (f":{line}" if line else "")
    errors.append(f"{rule} {where}  {msg}")


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    if m:
        for raw in m.group(1).splitlines():
            k = re.match(r"^([A-Za-z-]+):\s*(.*)$", raw)
            if k:
                v = k.group(2).strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1].replace('\\"', '"')
                out[k.group(1)] = v
    return out


skills = sorted(p for p in SKILLS.iterdir() if p.is_dir())
names = {p.name for p in skills}
help_text = (SKILLS / "help" / "SKILL.md").read_text()
# Tokens that look like `namespace:name` and are not another plugin's skill.
NOT_A_SKILL = {"dimi", "path", "evals", "docs", "npm", "pnpm", "yarn", "node", "git", "http", "https", "file", "rollup"}

for d in skills:
    f = d / "SKILL.md"
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d.name):
        fail("skill-folder-name", d, "Skill folders are kebab-case.")
    if not f.is_file():
        fail("skill-file", d, "Every skill folder needs a SKILL.md.")
        continue
    text = f.read_text()
    lines = text.splitlines()
    fm = frontmatter(text)
    if fm.get("name") != d.name:
        fail("skill-name", f, f"`name` is {fm.get('name')!r}; it must match the folder {d.name!r}.")
    if len(lines) > 500:
        fail("skill-length", f, f"{len(lines)} lines. Keep SKILL.md under 500; move long material to references/.")
    listing = len(fm.get("description", "")) + len(fm.get("when_to_use", ""))
    if listing > 1536:
        fail("skill-description", f, f"description plus when_to_use is {listing} characters; the listing truncates at 1,536.")
    if not fm.get("description"):
        fail("skill-description", f, "No description: the skill cannot be found.")
    if f"| {d.name} |" not in help_text and d.name != "help":
        fail("skill-in-help", f, "Not in the help catalogue. Add a row to skills/help/SKILL.md; manual-only skills are invisible otherwise.")
    for i, ln in enumerate(lines, 1):
        if ln.startswith("!`") and not re.fullmatch(r"!`bash \$\{CLAUDE_PLUGIN_ROOT\}/scripts/[A-Za-z0-9_./-]+\.sh( [^`|;&]*)?`", ln):
            fail("skill-injection", f, "A `!` injection must be one plain `bash ${CLAUDE_PLUGIN_ROOT}/scripts/<script>.sh` call to a script that always exits 0; a compound command cannot be pre-approved and a failure aborts the skill.", i)
        for m in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/(skills/[A-Za-z0-9_./-]+|scripts/[A-Za-z0-9_./-]+\.(?:sh|mjs|py))", ln):
            target = PLUGIN / m.group(1).rstrip(".")
            if "<" not in m.group(1) and not target.exists():
                fail("plugin-path", f, f"{m.group(1)} does not exist in the plugin.", i)

md_files = [p for p in list(PLUGIN.rglob("*.md")) + list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md"] if p.name != "CHANGELOG.md"]
for f in md_files:
    text = f.read_text()
    for i, ln in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"`/?([a-z][a-z0-9-]+):([a-z][a-z0-9-]+)`", ln):
            if m.group(1) not in NOT_A_SKILL:
                fail("external-skill", f, f"`{m.group(1)}:{m.group(2)}` names a skill from another plugin. A user may not have it and cannot tell where it comes from: say what is out of scope, or point at a dimi skill.", i)
        # Links are checked in SKILL.md only: reference files carry example pages whose links are illustrations.
        for m in re.finditer(r"\]\(((?!https?:|#|mailto:)[^)#\s]+)", ln if f.name == "SKILL.md" else ""):
            if "<" not in m.group(1) and "$" not in m.group(1) and not (f.parent / m.group(1)).exists():
                fail("broken-link", f, f"The link target {m.group(1)} does not exist.", i)

for f in [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and p.suffix in {".md", ".json", ".sh", ".py", ".mjs", ".ts", ".css", ".snippet"} and p != Path(__file__).resolve()]:
    for i, ln in enumerate(f.read_text(errors="replace").splitlines(), 1):
        for m in re.finditer(r"https://(?:github\.com|raw\.githubusercontent\.com|gist\.github\.com)/([A-Za-z0-9_.-]+)", ln):
            if m.group(1) != "dimitriskaz":
                fail("other-repository", f, "A link to another git repository. Name the project in words; this repository links only to itself.", i)

refresh_text = (SKILLS / "refresh-harness" / "SKILL.md").read_text()
for f in SKILLS.glob("*/references/*.md"):
    text = f.read_text()
    head = "\n".join(text.splitlines()[:8]).lower()
    dated = len(re.findall(r"\b20[2-3][0-9]-[01][0-9]\b|\b(?:January|February|March|April|May|June|July|August|September|October|November|December) 20[2-3][0-9]\b", text))
    if dated >= 3 and "as of" not in head:
        fail("as-of", f, f"{dated} dated facts and no \"as of\" note in the first lines. Dated facts need the date they were checked.")
    if re.search(r"^(?:> |\*\*)?(?:From \*.*, )?as of\b", head, re.M) and str(f.relative_to(ROOT)) not in refresh_text:
        fail("refresh-list", f, "Has an \"as of\" note but no refresh area covers it, so nobody will re-check it. Add its path to the table in plugins/dimi/skills/refresh-harness/SKILL.md.")

for f in (PLUGIN / "agents").glob("*.md"):
    fm = frontmatter(f.read_text())
    if fm.get("isolation") == "worktree" and f.stem != "implementer":
        fail("agent-isolation", f, "Only `implementer` is isolated: a worktree branches from the default branch and cannot see uncommitted work.")

# model-routing: judgement that decides a verdict, and root-cause analysis, run on the judge tier at high effort.
JUDGES = {"reviewer", "design-reviewer", "verifier", "debugger"}
for name in sorted(JUDGES):
    f = PLUGIN / "agents" / f"{name}.md"
    fm = frontmatter(f.read_text()) if f.is_file() else {}
    if fm.get("model") not in {"opus", "fable"} or fm.get("effort") not in {"high", "xhigh", "max"}:
        fail("judge-tier", f, "This agent decides a verdict or a root cause, which model-routing puts on the judge tier: `model: opus` (or fable) and `effort: high` or above.")

# Instructions a model reads are plain sentences. Emphasis in capitals is applied too widely by current models, and
# an effort phrase is ordinary text: the effort level is a setting. Code spans and fenced blocks are not checked.
EMPHASIS = re.compile(r"(?<![A-Za-z_-])(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS)(?![A-Za-z_-])")
NUDGE = re.compile(r"think (hard|harder|step by step)|be thorough|ultrathink|don[\u2019']t be lazy", re.I)
instructions = [d / "SKILL.md" for d in skills] + sorted((PLUGIN / "agents").glob("*.md")) + [PLUGIN / "AGENTS.md"]
instructions += sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md")) + sorted((ROOT / "templates").rglob("CLAUDE.md.snippet"))
for f in instructions:
    if not f.is_file():
        continue
    fenced = False
    for n, raw in enumerate(f.read_text().splitlines(), 1):
        if raw.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        line = re.sub(r"`[^`]*`", "", raw)
        m = EMPHASIS.search(line)
        if m:
            fail("emphasis", f, f"`{m.group(1)}` in capitals. Write it as a plain sentence with the reason; a rule that cannot be broken is a hook, a deny rule or a check.", n)
        m = NUDGE.search(line)
        if m:
            fail("effort-nudge", f, f"\"{m.group(0)}\" is ordinary text to the model. Effort is a setting; say what done looks like.", n)

manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
changelog = (PLUGIN / "CHANGELOG.md").read_text()
if f"## {manifest['version']} " not in changelog:
    fail("changelog", PLUGIN / "CHANGELOG.md", f"No entry for version {manifest['version']}, which plugin.json declares.")

market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
for entry in market.get("plugins", []):
    if entry.get("name") == manifest["name"] and entry.get("description") != manifest["description"]:
        fail("marketplace-description", ROOT / ".claude-plugin" / "marketplace.json", "The marketplace entry's description differs from plugin.json's. Copy plugin.json's description.")
readmes = {"README.md": (ROOT / "README.md").read_text(), "plugins/dimi/README.md": (PLUGIN / "README.md").read_text()}
for d in skills:
    for label, text in readmes.items():
        if d.name not in text:
            fail("skill-in-readme", ROOT / label, f"The skill {d.name} is not mentioned.")
for a in (PLUGIN / "agents").glob("*.md"):
    for label, text in list(readmes.items()) + [("plugins/dimi/skills/help/SKILL.md", help_text)]:
        if a.stem not in text:
            fail("agent-in-docs", ROOT / label, f"The agent {a.stem} is not mentioned.")

guide = (ROOT / "docs" / "guide.md").read_text()
n_skills, n_agents = len(skills), len(list((PLUGIN / "agents").glob("*.md")))
for label, n in (("skills", n_skills), ("agents", n_agents)):
    m = re.search(rf"^\s*{label}/\s+(\d+) {label}", guide, re.M)
    if m and int(m.group(1)) != n:
        fail("count-drift", ROOT / "docs" / "guide.md", f"The folder layout says {m.group(1)} {label}; there are {n}.")

# The template may register one hook: a Stop hook that runs its own on-stop.sh, which does nothing outside a
# cloud session. Anything else would run beside the plugin's hooks on every local turn.
for f in (ROOT / "templates").rglob("*.json"):
    hooks = json.loads(f.read_text()).get("hooks", {})
    cmds = [" ".join([h.get("command", "")] + h.get("args", [])) for groups in hooks.values() for g in groups for h in g.get("hooks", [])]
    if set(hooks) - {"Stop"} or any(".claude/hooks/on-stop.sh" not in c for c in cmds):
        fail("template-hooks", f, "The per-repo template may register only a Stop hook that runs .claude/hooks/on-stop.sh; the plugin's hooks live in hooks/hooks.json or they run twice.")
    script = f.parent / "hooks" / "on-stop.sh"
    if hooks and not (script.is_file() and '[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0' in script.read_text()):
        fail("template-hooks", script, "The template's Stop hook must exit 0 outside a cloud session: keep the CLAUDE_CODE_REMOTE line, or it runs beside the plugin's Stop gate.")

log = subprocess.run(["git", "-C", str(ROOT), "log", "-30", "--format=%H%n%B"], capture_output=True, text=True).stdout
if re.search(r"Claude-Session:|claude\.ai/code/session_", log):
    fail("session-link", ROOT / "CLAUDE.md", "One of the last 30 commit messages carries a session link. Commit messages and PR bodies never do.")

for e in errors:
    print(e)
print(f"repo-lint: {n_skills} skills, {n_agents} agents, {len(errors)} failure(s)")
sys.exit(1 if errors else 0)
