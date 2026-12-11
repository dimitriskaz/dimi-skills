#!/usr/bin/env python3
"""A year of work, counted and turned into a swipeable recap: one self-contained HTML file with
full-screen slides (moving colour, glass panels, sparkles, numbers that count up, stories-style auto-advance) and a 1080x1920
share card, plus the numbers behind it as JSON.

  wrapped.py --print-projects [same repositories and filter]        a starting --projects file: every counted repository with its commits
  wrapped.py --check-clips DIR                                      four frames of every .mp4 in DIR as one strip each, to read before using a clip
  wrapped.py --list-authors [repo ...] [--scan DIR] [--github [OWNER | OWNER/REPO]]... [--year Y]     who committed, so the author filter can be chosen
  wrapped.py [repo ...] [--scan DIR] [--github [OWNER | OWNER/REPO]]... [--year Y] [--author REGEX]... [--all-authors] [--include-agents]
             [--name NAME] [--label TEXT] [--shipped "Title|Detail"]... [--hide-repo-names] [--projects FILE.json]
             [--no-claude-history | --claude-history DIR] [--no-hours] [--theme FILE.json] [--accent HEX] [--out DIR]
             [--backgrounds DIR [--background-dim 0-90]]
  wrapped.py --print-theme                                          the default look as JSON, the starting point for a theme file
  wrapped.py --background-prompts [--theme FILE.json]               one prompt per palette for a text-free moving background (JSON)

Counts come from `git log` (author date, in the timezone each commit was made in; merges and bots left out)
and, when present, from the Claude Code transcripts on this machine (numbers only, no prompt or file content
is read into the output). Standard library only; nothing is written outside --out. No network, with one exception
the person asks for: --github counts repositories that are not cloned here, through the GitHub CLI (gh) they are
already signed in to. Bare --github means the signed-in account's own repositories, --github OWNER a user's or an
organisation's, --github OWNER/REPO one repository; forks and repositories untouched since before the year are left
out. Only the default branch is read, GitHub reports times in UTC (so days are UTC days and hour-based figures are
dropped), and only commit metadata is fetched, never file contents.

--backgrounds DIR is optional: a folder of short video clips named palette-1.mp4, palette-2.mp4, ... (made by any
video generator from the --background-prompts text) plays behind the slides that use that palette. The clips carry
no text; every word and number is still drawn by this script. Slides whose palette has no clip keep the built-in look."""
import argparse, collections, colorsys, datetime, html, json, os, re, shutil, subprocess, sys

AGENTS = [("Claude", r"claude|anthropic"), ("Copilot", r"copilot"), ("Cursor", r"cursor"), ("Codex", r"codex|openai"),
          ("Devin", r"devin"), ("Aider", r"aider"), ("Gemini", r"gemini|jules"), ("Amazon Q", r"amazon q|amazonq"),
          ("Windsurf", r"windsurf|codeium"), ("OpenHands", r"openhands"), ("Manus", r"manus")]
BOT = re.compile(r"\[bot\]$|^dependabot|^renovate|^github-actions", re.I)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def gh(path):
    """One GitHub REST call through the gh CLI the person is already signed in to. Returns parsed JSON, or None on any failure."""
    try:
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, errors="replace")
    except FileNotFoundError:
        sys.exit("wrapped: --github needs the GitHub CLI (gh) installed and signed in (gh auth login). Without it, count local clones instead.")
    if r.returncode != 0:
        gh.last = (r.stderr.strip().splitlines() or ["no reason given"])[-1][:160]
        return None
    try: return json.loads(r.stdout)
    except ValueError: return None


gh.last = ""


def gh_pages(path):
    """Every page of a list endpoint, 100 at a time, until a short page."""
    sep = "&" if "?" in path else "?"
    for page in range(1, 400):
        got = gh(f"{path}{sep}per_page=100&page={page}")
        if not isinstance(got, list):
            print(f"wrapped: gh could not read {path.split('?')[0]} ({gh.last}), skipped", file=sys.stderr); return
        yield from got
        if len(got) < 100: return


def gh_me():
    me = gh("user")
    if not isinstance(me, dict) or not me.get("login"):
        sys.exit("wrapped: gh is not signed in to GitHub, or cannot reach it. Run gh auth login, or count local clones instead.")
    return me


def find_github(targets, year):
    """--github values to a list of 'gh:owner/name'. A bare owner (or nothing: the signed-in account) means its own repositories,
    forks left out, that were pushed to in or after the year."""
    out, notes = [], []
    for t in targets:
        if "/" in t:
            out.append("gh:" + t.strip("/")); continue
        if t == "@me":
            listing, who = "user/repos?affiliation=owner", gh_me()["login"]
        else:
            kind = (gh(f"users/{t}") or {}).get("type")
            if not kind: notes.append(f"{t}: no such GitHub account, or gh cannot see it ({gh.last})"); continue
            listing, who = (f"orgs/{t}/repos?type=all" if kind == "Organization" else f"users/{t}/repos?type=owner"), t
        k = forks = old = 0
        if not isinstance(gh(listing + "&per_page=1"), list):
            notes.append(f"{who}: gh could not list the repositories ({gh.last}). Name them one by one as --github OWNER/REPO."); continue
        for r in gh_pages(listing):
            if r.get("fork"): forks += 1; continue
            if (r.get("pushed_at") or "")[:4] < str(year): old += 1; continue
            out.append("gh:" + r["full_name"]); k += 1
        notes.append(f"{who}: {k} repositories pushed to since {year}" + (f", {forks} forks left out" if forks else "") + (f", {old} untouched since before {year} left out" if old else ""))
    seen, uniq = set(), []
    for r in out:
        if r.lower() not in seen: seen.add(r.lower()); uniq.append(r)
    return uniq, notes


def gh_commits(repo, year):
    """The default branch of one GitHub repository. The API gives author dates in UTC, so days are UTC days and the
    hours are not the author's clock."""
    path = f"repos/{repo[3:]}/commits?since={year}-01-01T00:00:00Z&until={year + 1}-03-01T00:00:00Z"
    for c in gh_pages(path):
        a = (c.get("commit") or {}).get("author") or {}
        d = a.get("date") or ""
        if len(c.get("parents") or []) > 1 or not d.startswith(str(year)):
            continue
        co = "\x1e".join(m.group(1).strip() for m in re.finditer(r"(?im)^co-authored-by:(.*)$", (c.get("commit") or {}).get("message") or ""))
        yield {"sha": c.get("sha", ""), "name": a.get("name") or "", "email": a.get("email") or "", "date": d[:10], "hour": int(d[11:13] or 0), "utc": True,
               "co": co, "login": ((c.get("author") or {}).get("login") or "")}


def agent_of(text):
    for name, pat in AGENTS:
        if re.search(pat, text, re.I):
            return name
    return None


def find_repos(paths, scan):
    out = []
    for p in paths or ([] if scan else ["."]):
        top = git(p, "rev-parse", "--show-toplevel").strip()
        if top:
            out.append(top)
        else:
            print(f"wrapped: {p} is not a git repository, skipped", file=sys.stderr)
    for s in scan:
        for d in sorted(os.listdir(s)) if os.path.isdir(s) else []:
            full = os.path.join(s, d)
            if os.path.isdir(os.path.join(full, ".git")):
                out.append(os.path.abspath(full))
    seen, uniq = set(), []
    for r in out:
        if r not in seen:
            seen.add(r); uniq.append(r)
    return uniq


def commits(repo, year):
    if repo.startswith("gh:"):
        yield from gh_commits(repo, year); return
    fmt = "%H%x1f%an%x1f%ae%x1f%ad%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x1e)%x1d"
    raw = git(repo, "log", "--no-merges", f"--format={fmt}", "--date=format:%Y-%m-%dT%H%z")
    for rec in raw.split("\x1d"):
        f = rec.strip("\n").split("\x1f")
        if len(f) < 5 or not f[3].startswith(str(year)):
            continue
        yield {"sha": f[0], "name": f[1], "email": f[2], "date": f[3][:10], "hour": int(f[3][11:13]), "utc": f[3][13:] in ("+0000", "-0000", ""), "co": f[4]}


def collect_git(repos, year, patterns, everyone, include_agents):
    seen, rows, shallow, me = set(), [], [], None
    for repo in repos:
        remote = repo.startswith("gh:")
        if not remote and git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            shallow.append(os.path.basename(repo))
        if remote:  # the signed-in account stands in for the repository's git identity
            me = me or gh_me()
            mine = patterns or [re.escape(x) for x in (me.get("email"), me.get("name"), f"+{me['login']}@users.noreply.github.com") if x]
        else:
            mine = patterns or [re.escape(x) for x in (git(repo, "config", "user.email").strip(), git(repo, "config", "user.name").strip()) if x]
        rx = re.compile("|".join(mine), re.I) if mine else None
        for c in commits(repo, year):
            who = f"{c['name']} <{c['email']}>"
            if c["sha"] in seen or BOT.search(c["name"]):
                continue
            by_agent = agent_of(who)
            own = (rx and rx.search(who)) or (remote and not patterns and c.get("login") and c["login"].lower() == me["login"].lower())
            if not everyone and not own and not (include_agents and by_agent):
                continue
            seen.add(c["sha"])
            c["repo"] = os.path.basename(repo); c["full"] = repo[3:] if remote else c["repo"]
            c["agent"] = by_agent or agent_of(c["co"])
            rows.append(c)
    return rows, shallow


def streak(dates):
    best = run = 0; prev = None
    for d in sorted(datetime.date.fromisoformat(x) for x in dates):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run); prev = d
    return best


def load_projects(path):
    """--projects FILE.json: how each repository appears on the slides. {"<repo or owner/repo>": {"name": "...",
    "description": "...", "hide": true}}; every field optional. Keys are matched without case."""
    if not path:
        return {}
    try: raw = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as err: sys.exit(f"wrapped: cannot read --projects {path} ({err})")
    if not isinstance(raw, dict): sys.exit("wrapped: --projects must be a JSON object keyed by repository name")
    out = {}
    for k, v in raw.items():
        if not isinstance(v, dict): sys.exit(f"wrapped: --projects entry {k!r} must be an object with name, description and hide")
        bad = set(v) - {"name", "description", "hide", "commits"}
        if bad: sys.exit(f"wrapped: --projects entry {k!r} has unknown key(s): {', '.join(sorted(bad))}. Allowed: name, description, hide.")
        out[k.lower()] = {"key": k, "name": str(v.get("name") or "").strip(), "description": str(v.get("description") or "").strip(), "hide": bool(v.get("hide"))}
    return out


def apply_projects(rows, pm):
    """Rename each row's repository to its display name. Returns (names to show as 'Project N', descriptions by display name, unused keys)."""
    hidden, desc, used = set(), {}, set()
    for r in rows:
        m = pm.get(r["full"].lower()) or pm.get(r["repo"].lower())
        if not m: continue
        used.add(m["key"])
        if m["hide"]: hidden.add(r["repo"]); continue
        if m["name"]: r["repo"] = m["name"]
        if m["description"]: desc[r["repo"]] = m["description"]
    return hidden, desc, [m["key"] for m in pm.values() if m["key"] not in used]


def shipped_warnings(items):
    """The shipped slide holds four panels; a title past about 22 characters or a line past about 60 wraps and crowds it."""
    out = []
    if len(items) > 4: out.append(f"the shipped slide has {len(items)} entries; it is laid out for four at most, so the last ones may run off the slide")
    for t, d in items:
        if len(t) > 22: out.append(f"shipped title {t!r} is {len(t)} characters; keep it to 22 or it wraps")
        if len(d) > 60: out.append(f"shipped line for {t!r} is {len(d)} characters; keep it to 60 (two lines) or it wraps to three")
    return out


def check_clips(folder):
    """One strip of four frames per clip in a folder, so stray letters, digits, logos or bars can be read off before a clip is used."""
    ff = os.environ.get("FFMPEG_PATH") or "ffmpeg"
    clips = sorted(f for f in os.listdir(folder) if f.lower().endswith(".mp4")) if os.path.isdir(folder) else []
    if not clips: sys.exit(f"wrapped: --check-clips found no .mp4 in {folder}")
    dest = os.path.join(folder, "check"); os.makedirs(dest, exist_ok=True)
    for f in clips:
        png = os.path.join(dest, os.path.splitext(f)[0] + ".png")
        try:
            r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", os.path.join(folder, f), "-vf", "select='not(mod(n,36))',scale=360:-2,tile=4x1", "-frames:v", "1", "-vsync", "vfr", png], capture_output=True, text=True)
        except FileNotFoundError:
            sys.exit("wrapped: --check-clips needs ffmpeg on PATH (or FFMPEG_PATH set to the binary). Without it, open each clip and look.")
        print(f"{png}" if r.returncode == 0 else f"wrapped: could not read {f} ({(r.stderr.strip().splitlines() or ['unknown'])[-1][:120]})")
    print("Read every strip: reject a clip with letters, digits, a logo, a watermark, or bars at the sides.")


def git_stats(rows, year, hide, no_hours=False, hidden=()):
    if not rows:
        return None
    days = collections.Counter(r["date"] for r in rows)
    months = [0] * 12; wd = [0] * 7; hours = [0] * 24
    for r in rows:
        d = datetime.date.fromisoformat(r["date"])
        months[d.month - 1] += 1; wd[d.weekday()] += 1; hours[r["hour"]] += 1
    repos = collections.Counter(r["repo"] for r in rows).most_common()
    repos = [(f"Project {i + 1}" if hide or name in hidden else name, n) for i, (name, n) in enumerate(repos)]
    agents = collections.Counter(r["agent"] for r in rows if r["agent"]).most_common()
    top = days.most_common(1)[0]
    return {"total": len(rows), "repos": len(repos), "active_days": len(days), "longest_streak": streak(days),
            "months": months, "weekdays": wd, "hours": hours, "by_repo": repos,
            "top_day": {"date": top[0], "commits": top[1]}, "with_agent": sum(n for _, n in agents), "agents": agents,
            "first": min(days), "last": max(days),
            "utc_share": round(100 * sum(1 for r in rows if r["utc"]) / len(rows)), "no_hours": no_hours}


def claude_stats(root, year):
    """Numbers from Claude Code transcripts (<root>/<project>/*.jsonl). Reads structure only: types, timestamps, tool names."""
    if not root or not os.path.isdir(root):
        return None
    sessions, projects, tools, days, hours = set(), set(), collections.Counter(), set(), [0] * 24
    prompts = calls = 0; first = None
    for proj in os.listdir(root):
        pdir = os.path.join(root, proj)
        if not os.path.isdir(pdir):
            continue
        for fn in os.listdir(pdir):
            if not fn.endswith(".jsonl"):
                continue
            try:
                fh = open(os.path.join(pdir, fn), encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for line in fh:
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    ts = o.get("timestamp") if isinstance(o, dict) else None
                    if not isinstance(ts, str) or o.get("isSidechain"):
                        continue
                    try:
                        t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
                    except ValueError:
                        continue
                    if t.year != year:
                        continue
                    msg = o.get("message") if isinstance(o.get("message"), dict) else {}
                    content = msg.get("content")
                    if o.get("type") == "user" and not o.get("isMeta"):
                        typed = isinstance(content, str) or (isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in content)
                                                             and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content))
                        if typed:
                            prompts += 1; hours[t.hour] += 1
                    elif o.get("type") == "assistant" and isinstance(content, list):
                        for b in content:
                            if isinstance(b, dict) and b.get("type") == "tool_use":
                                n = str(b.get("name", "?"))
                                m = re.match(r"mcp__(.+?)__", n)
                                tools["MCP: " + m.group(1) if m else n] += 1; calls += 1
                    else:
                        continue
                    sessions.add(o.get("sessionId") or fn); projects.add(proj); days.add(t.date().isoformat())
                    first = min(first, t.date().isoformat()) if first else t.date().isoformat()
    if not sessions:
        return None
    return {"sessions": len(sessions), "projects": len(projects), "prompts": prompts, "tool_calls": calls,
            "top_tools": tools.most_common(5), "active_days": len(days), "hours": hours, "first": first}


# ---------- rendering ----------
import random

# The default look. A theme file (--theme) replaces any part of it; --print-theme writes this out as a starting point.
DEFAULT_THEME = {
    "palettes": [  # one per slide, in order, repeating: ground, up to three colours for the moving shapes, the accent, the text
        {"ground": "#1B0B3A", "shapes": ["#FF3D81", "#7B2FF7", "#FFB347"], "accent": "#FFE14D", "ink": "#FFFFFF", "on_accent": "#111111"},
        {"ground": "#03231F", "shapes": ["#1ED6A0", "#0B7A75", "#C6FF4D"], "accent": "#C6FF4D", "ink": "#FFFFFF", "on_accent": "#111111"},
        {"ground": "#3A0519", "shapes": ["#FF4D6D", "#FF8A00", "#B5179E"], "accent": "#FFE14D", "ink": "#FFFFFF", "on_accent": "#111111"},
        {"ground": "#07123A", "shapes": ["#2F6BFF", "#00D4FF", "#9B5CFF"], "accent": "#7CF5FF", "ink": "#FFFFFF", "on_accent": "#111111"},
        {"ground": "#3A1400", "shapes": ["#FF6B00", "#FFC300", "#FF2E63"], "accent": "#FFF275", "ink": "#FFFFFF", "on_accent": "#111111"},
        {"ground": "#160A33", "shapes": ["#9B5CFF", "#3DDCFF", "#FF5CA8"], "accent": "#B8F26B", "ink": "#FFFFFF", "on_accent": "#111111"}],
    "card_palette": 0,          # which palette the share card uses
    "backdrop": "#07060B",      # the page behind the 9:16 stage
    "fonts": {"display": "", "body": "", "display_weight": 900, "display_file": "", "body_file": ""},  # names of installed fonts, or .woff2/.ttf/.otf files to embed
    "effects": {"shapes": True, "rings": True, "grain": True, "sparkles": True, "glass": True, "glow": True, "confetti": True, "ribbon": True},
    "panel": "",                # panel fill when glass is off; empty = a tint of the text colour
    "radius": 3,                # panel corner, in hundredths of the slide height
    "uppercase_labels": True,
    "transitions": ["up", "wipe", "circle"],   # any of: up, wipe, circle, fade, none; used in rotation
    "confetti": ["#FFE14D", "#FF3D81", "#B8F26B", "#7CF5FF", "#FFFFFF", "#FF8A00"],
}
HEX = re.compile(r"#[0-9a-fA-F]{6}$")
SYSTEM_FONT = "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def load_theme(path, accent):
    """The default theme with the user's file laid over it. Every problem is reported with the key and the fix; nothing is guessed."""
    T = json.loads(json.dumps(DEFAULT_THEME)); errs = []
    if path:
        try:
            U = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as err:
            sys.exit(f"wrapped: cannot read the theme {path}: {err}")
        if not isinstance(U, dict):
            sys.exit("wrapped: the theme must be a JSON object. Run --print-theme for the shape.")
        for k, v in U.items():
            if k not in T:
                errs.append(f"unknown key {k!r} (known: {', '.join(T)})")
            elif isinstance(T[k], dict):
                if not isinstance(v, dict): errs.append(f"{k} must be an object"); continue
                for kk, vv in v.items():
                    if kk not in T[k]: errs.append(f"unknown key {k}.{kk} (known: {', '.join(T[k])})")
                    else: T[k][kk] = vv
            else:
                T[k] = v
        base = os.path.dirname(os.path.abspath(path))
        for f in ("display_file", "body_file"):
            if T["fonts"][f]:
                T["fonts"][f] = os.path.join(base, T["fonts"][f])
                if not os.path.isfile(T["fonts"][f]) or not T["fonts"][f].lower().endswith((".woff2", ".woff", ".ttf", ".otf")):
                    errs.append(f"fonts.{f}: {T['fonts'][f]} is not a .woff2, .woff, .ttf or .otf file (the path is relative to the theme file)")
    if not isinstance(T["palettes"], list) or not T["palettes"]:
        errs.append("palettes must be a list with at least one palette"); T["palettes"] = DEFAULT_THEME["palettes"]
    for i, P in enumerate(T["palettes"]):
        if not isinstance(P, dict): errs.append(f"palettes[{i}] must be an object"); continue
        for k, d in (("ink", "#FFFFFF"), ("on_accent", "#111111"), ("shapes", [])): P.setdefault(k, d)
        for k in ("ground", "accent", "ink", "on_accent"):
            if not HEX.match(str(P.get(k, ""))): errs.append(f"palettes[{i}].{k} must be a colour like #2F6BFF")
        if not isinstance(P["shapes"], list) or any(not HEX.match(str(c)) for c in P["shapes"]) or len(P["shapes"]) > 3:
            errs.append(f"palettes[{i}].shapes must be a list of up to three colours like #2F6BFF")
        if accent: P["accent"] = accent
    for k in ("backdrop",):
        if not HEX.match(str(T[k])): errs.append(f"{k} must be a colour like #07060B")
    if T["panel"] and not HEX.match(str(T["panel"])): errs.append("panel must be empty or a colour like #FFFFFF")
    if not isinstance(T["confetti"], list) or not T["confetti"] or any(not HEX.match(str(c)) for c in T["confetti"]): errs.append("confetti must be a list of colours")
    if not isinstance(T["transitions"], list) or not T["transitions"] or any(x not in ("up", "wipe", "circle", "fade", "none") for x in T["transitions"]):
        errs.append("transitions must be a list of: up, wipe, circle, fade, none")
    if not isinstance(T["radius"], (int, float)) or not 0 <= T["radius"] <= 8: errs.append("radius must be a number from 0 to 8")
    if not isinstance(T["card_palette"], int) or not 0 <= T["card_palette"] < len(T["palettes"]): errs.append("card_palette must be the index of one of the palettes")
    for k in ("display", "body"):
        if not re.fullmatch(r"[\w .,'\-]*", str(T["fonts"][k])): errs.append(f"fonts.{k} must be a plain font name")
    if not isinstance(T["fonts"]["display_weight"], int) or not 100 <= T["fonts"]["display_weight"] <= 900: errs.append("fonts.display_weight must be a number from 100 to 900")
    for k, v in T["effects"].items():
        if not isinstance(v, bool): errs.append(f"effects.{k} must be true or false")
    if errs:
        sys.exit("wrapped: the theme has problems, nothing was written:\n  - " + "\n  - ".join(errs))
    return T


def font_faces(T):
    """@font-face rules for font files named in the theme, embedded so the page and the card stay self-contained."""
    import base64
    out, fam = "", {}
    for role in ("display", "body"):
        f = T["fonts"][role + "_file"]
        if f:
            kind = {"woff2": "woff2", "woff": "woff", "ttf": "truetype", "otf": "opentype"}[f.rsplit(".", 1)[1].lower()]
            name = f"wrapped-{role}"
            out += f'@font-face{{font-family:"{name}";font-weight:100 900;src:url(data:font/{kind};base64,{base64.b64encode(open(f, "rb").read()).decode()}) format("{kind}")}}'
            fam[role] = f'"{name}",'
        elif T["fonts"][role]:
            fam[role] = f'"{T["fonts"][role]}",'
        else:
            fam[role] = ""
    return out, fam.get("display") or fam["body"], fam["body"]


STAR = "M12 0C12.8 7.5 16.5 11.2 24 12C16.5 12.8 12.8 16.5 12 24C11.2 16.5 7.5 12.8 0 12C7.5 11.2 11.2 7.5 12 0Z"


def n(x): return f"{x:,}"
def e(x): return html.escape(str(x))
def nice(d): x = datetime.date.fromisoformat(d); return f"{x.day} {MONTHS[x.month - 1]}"
def hour_label(h): return f"{h:02d}:00"
def cnt(v, suffix=""): return f'<span class="cnt" data-v="{v}" data-s="{suffix}">{n(v)}{suffix}</span>'


def persona(g):
    """A label for the year, from two numbers and nothing else. The slide states the rule."""
    weekend = round(100 * (g["weekdays"][5] + g["weekdays"][6]) / g["total"])
    late = round(100 * (sum(g["hours"][21:]) + sum(g["hours"][:5])) / g["total"])
    early = round(100 * sum(g["hours"][5:9]) / g["total"])
    if weekend >= 40: return "The weekend builder", f"{weekend}% of the commits landed on a Saturday or a Sunday."
    if g.get("no_hours"): late = early = 0  # the hours are not the author's own clock, so no label is drawn from them
    if late >= 35: return "The night owl", f"{late}% of the commits were made between 21:00 and 05:00."
    if early >= 25: return "The early bird", f"{early}% of the commits were made between 05:00 and 09:00."
    if g["longest_streak"] >= 14: return "The streak keeper", f"{g['longest_streak']} days in a row with a commit."
    return "The steady hand", f"{100 - weekend}% of the commits landed on a weekday, spread across {g['active_days']} days."


def vbars(vals, labels, hi):
    m = max(vals) or 1
    return '<div class="glass r vb">' + "".join(
        f'<div class="{"hi" if i == hi else ""}"><b>{v}</b><i style="height:{max(2, round(100 * v / m))}%;--d:{.8 + i * .05:.2f}s"></i><span>{l}</span></div>'
        for i, (v, l) in enumerate(zip(vals, labels))) + "</div>"


def hbars(rows):
    m = rows[0][1] or 1
    return '<div class="glass r hb">' + "".join(
        f'<div class="{"hi" if i == 0 else ""}"><p><span>{i + 1}. {e(k)}</span><b>{n(v)}</b></p><i style="width:{max(2, round(100 * v / m))}%;--d:{.85 + i * .1:.2f}s"></i></div>'
        for i, (k, v) in enumerate(rows)) + "</div>"


def backdrop(i, T, p=0):
    rnd = random.Random(i * 7919 + 13); E = T["effects"]; clip = T.get("_bg", {}).get(p)
    def spot():  # the side margins and the top strip, so a sparkle never sits on a word or a number
        k = rnd.random()
        if k < .4: return rnd.uniform(.5, 4.5), rnd.uniform(6, 94)
        if k < .8: return rnd.uniform(90, 95.5), rnd.uniform(6, 94)
        return rnd.uniform(30, 88), rnd.uniform(4.5, 8.5)
    spots = [spot() for _ in range(12)]
    stars = "".join(
        f'<svg class="st" viewBox="0 0 24 24" style="left:{x:.1f}%;top:{y:.1f}%;width:{rnd.choice([1.4, 1.8, 2.4, 3, 3.8])}cqh;--d:{rnd.uniform(0, 3):.2f}s;--t:{rnd.uniform(2.2, 4.5):.2f}s"><path d="{STAR}"/></svg>'
        for x, y in spots)
    if clip:  # a moving clip behind this slide: the video for the page, a still per frame for the export, a tint so text stays readable
        back = f'<div class="bg"><video class="bgv" src="{e(clip)}" muted loop playsinline preload="auto"></video><i class="bgf"></i><i class="bgd"></i></div>'
    else:
        back = ('<div class="bg">' + ('<i class="blob b1"></i><i class="blob b2"></i><i class="blob b3"></i>' if E["shapes"] else "")
                + ('<i class="ring"></i><i class="ring r2"></i>' if E["rings"] else "") + "</div>")
    return (back
            + ('<div class="grain"></div>' if E["grain"] else "") + (f'<div class="sp">{stars}</div>' if E["sparkles"] else ""))


def slide(kicker, body, i, T, cls="", palette=None):
    p = (i if palette is None else palette) % len(T["palettes"]); P = T["palettes"][p]
    sh = (P["shapes"] or [P["ground"]]) * 3
    kick = f'<div class="k r"><svg viewBox="0 0 24 24"><path d="{STAR}"/></svg>{e(kicker)}</div>' if kicker else ""
    return (f'<section class="s {cls}" style="--b:{P["ground"]};--c1:{sh[0]};--c2:{sh[1]};--c3:{sh[2]};--a:{P["accent"]};--ink:{P["ink"]};--ona:{P["on_accent"]}">{backdrop(i, T, p)}'
            f'<div class="in">{kick}{body}</div></section>')


def note(text): return f'<p class="note glass r">{text}</p>'


def build_slides(S):
    g, c, year, T = S.get("git"), S.get("claude"), S["year"], S["theme"]
    parts = []
    def add(kicker, body, cls=""): parts.append((kicker, body, cls))
    band = " ".join([f"{year} <b>wrapped</b> &#10022;"] * 8)
    who = " · ".join(x for x in (S["name"], S["label"]) if x)
    add("", (f'<div class="band"><span>{band}</span></div>' if T["effects"]["ribbon"] else "") + f'<h1 class="r">{e(S["title"])}</h1>' + (f'<p class="sub r">{e(S["subtitle"])}</p>' if S["subtitle"] else "") + (f'<p class="who glass r">{e(who)}</p>' if who else "") + '<p class="hint r">Tap to start</p>', "cover")
    if g:
        bm = max(range(12), key=lambda i: g["months"][i]); bd = max(range(7), key=lambda i: g["weekdays"][i]); bh = max(range(24), key=lambda i: g["hours"][i])
        add("The year in one number", f'<div class="big r">{cnt(g["total"])}</div><h2 class="r">commits across {n(g["repos"])} {"repository" if g["repos"] == 1 else "repositories"}, on <em>{g["active_days"]}</em> different days.</h2>' + note(f'Counted from {nice(g["first"])} to {nice(g["last"])} {year}. Merge commits and bots are left out.'))
        add("Your busiest month", f'<h2 class="r">It was <em class="xl">{MONTHS[bm]}</em></h2><h3 class="r">{n(g["months"][bm])} commits in one month.</h3>{vbars(g["months"], [m[0] for m in MONTHS], bm)}' + note(f'The busiest single day was {nice(g["top_day"]["date"])}, with {g["top_day"]["commits"]} commits.'))
        weekend = round(100 * (g["weekdays"][5] + g["weekdays"][6]) / g["total"])
        add("The day it happens", f'<h2 class="r">You are a <em class="xl">{DAYS[bd]}</em> person.</h2><h3 class="r">{n(g["weekdays"][bd])} commits on {DAYS[bd]}s.</h3>{vbars(g["weekdays"], [d[:3] for d in DAYS], bd)}' + note(f'Saturdays and Sundays together hold {weekend}% of the year.' + ("" if g.get("no_hours") else f' The busiest hour starts at {hour_label(bh)}.')))
        if g["longest_streak"] > 1:
            add("Longest streak", f'<div class="big r">{cnt(g["longest_streak"])}</div><h2 class="r">days in a row with at least one commit.</h2>')
        if g["repos"] > 1:
            add("Where the time went", f'<h2 class="r">Your top project was <em class="xl">{e(g["by_repo"][0][0])}</em></h2>{hbars(g["by_repo"][:5])}')
        if g["with_agent"]:
            pct = round(100 * g["with_agent"] / g["total"]); a = g["agents"][0][0]
            rest = "" if len(g["agents"]) == 1 else " " + ", ".join(f"{e(k)} {n(v)}" for k, v in g["agents"][:4]) + "."
            add("Who wrote them", f'<div class="big r">{cnt(pct, "%")}</div><h2 class="r">of the commits were written with an AI agent, most of them with <em>{e(a)}</em>.</h2>' + note(f'{n(g["with_agent"])} of {n(g["total"])}, counted from the commit author and the Co-authored-by line.{rest}'))
    if c:
        bh = max(range(24), key=lambda i: c["hours"][i])
        add("Time with Claude Code", f'<div class="big r">{cnt(c["prompts"])}</div><h2 class="r">{"prompt" if c["prompts"] == 1 else "prompts"} across <em>{n(c["sessions"])}</em> {"session" if c["sessions"] == 1 else "sessions"} in {n(c["projects"])} {"project" if c["projects"] == 1 else "projects"}.</h2>' + note(f'From the transcripts kept on this machine, which start on {nice(c["first"])}. Older ones may have been cleaned up, so the real number is at least this.'))
        if c["top_tools"]:
            add("What Claude did most", f'<h2 class="r">{n(c["tool_calls"])} tool calls, led by <em class="xl">{e(c["top_tools"][0][0])}</em></h2>{hbars(c["top_tools"])}' + note(f'Most prompts were sent in the hour from {hour_label(bh)}.'))
    if S["shipped"]:
        add("What came out of it", '<div class="rows">' + "".join(f'<div class="glass r"><b>{e(a)}</b><p>{e(b)}</p></div>' for a, b in S["shipped"]) + "</div>")
    if g:
        title, why = persona(g)
        add(f"Your {year} in two words", f'<h2 class="r">You were</h2><h1 class="r pers">{e(title)}</h1>' + note(e(why)), "persona")
    return [slide(k, b, i, T, cls) for i, (k, b, cls) in enumerate(parts)]


def card_svg(S):
    g, c, T = S.get("git"), S.get("claude"), S["theme"]
    P = T["palettes"][T["card_palette"]]; A, INK, E = P["accent"], P["ink"], T["effects"]
    faces, fd, fb = font_faces(T)
    cells = []
    if g:
        cells += [(n(g["total"]), "commits"), (n(g["repos"]), "repository" if g["repos"] == 1 else "repositories"), (n(g["active_days"]), "days with a commit")]
        if g["with_agent"]:
            cells.append((f'{round(100 * g["with_agent"] / g["total"])}%', "written with an AI agent"))
    if c:
        cells += [(n(c["prompts"]), "prompts to Claude Code"), (n(c["sessions"]), "session" if c["sessions"] == 1 else "sessions")]
    cells = cells[:6]
    lines = []
    if g:
        lines += [("Busiest month", MONTHS[max(range(12), key=lambda i: g["months"][i])]), ("Busiest day of the week", DAYS[max(range(7), key=lambda i: g["weekdays"][i])])]
        if g["longest_streak"] > 1: lines.append(("Longest streak", f'{g["longest_streak"]} days'))
        if g["repos"] > 1: lines.append(("Top project", g["by_repo"][0][0]))
    if c and c["top_tools"]:
        lines.append(("Most used tool", c["top_tools"][0][0]))
    lines = lines[:5]
    FB = f'font-family="{(fb + SYSTEM_FONT).replace(chr(34), chr(39))}"'; FD = f'font-family="{(fd + SYSTEM_FONT).replace(chr(34), chr(39))}"'
    W = T["fonts"]["display_weight"]; rx = round(T["radius"] * 12)
    rnd = random.Random(4242)
    sh = (P["shapes"] or [P["ground"]]) * 3
    panel = f'fill="url(#gl)" stroke="{INK}" stroke-opacity=".32" stroke-width="2"' if E["glass"] else f'fill="{T["panel"] or INK}" fill-opacity="{1 if T["panel"] else .08}" stroke="{INK}" stroke-opacity=".16" stroke-width="2"'
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920" {FB}><defs>' + (f"<style>{faces}</style>" if faces else "")
         + "".join(f'<radialGradient id="g{j + 1}"><stop offset="0" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>' for j, col in enumerate(sh[:3]))
         + f'<linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{INK}" stop-opacity=".26"/><stop offset="1" stop-color="{INK}" stop-opacity=".07"/></linearGradient></defs>'
         f'<rect width="1080" height="1920" fill="{P["ground"]}"/>']
    if E["shapes"]:
        p.append('<circle cx="980" cy="180" r="620" fill="url(#g1)"/><circle cx="60" cy="900" r="700" fill="url(#g2)"/><circle cx="900" cy="1780" r="640" fill="url(#g3)"/>')
    if E["rings"]:
        p.append(f'<circle cx="1010" cy="1010" r="330" fill="none" stroke="{INK}" stroke-opacity=".14" stroke-width="3"/><circle cx="1010" cy="1010" r="250" fill="none" stroke="{INK}" stroke-opacity=".1" stroke-width="3"/>')
    if E["sparkles"]:
        for k in range(18):  # margins, the top strip and the foot only: never on a panel
            s = rnd.choice([1, 1.4, 2, 2.6])
            x, y = [(rnd.randint(8, 34), rnd.randint(380, 1700)), (rnd.randint(1012, 1040), rnd.randint(380, 1700)),
                    (rnd.randint(320, 980), rnd.randint(40, 170)), (rnd.randint(620, 1000), rnd.randint(1740, 1860))][k % 4]
            p.append(f'<path d="{STAR}" transform="translate({x} {y}) scale({s})" fill="{INK}" fill-opacity="{rnd.choice([.35, .6, .9])}"/>')
        p.append(f'<path d="{STAR}" transform="translate(80 120) scale(3.4)" fill="{A}"/>')
    else:
        p.append(f'<rect x="80" y="150" width="120" height="8" rx="4" fill="{A}"/>')
    p.append(f'<text x="80" y="330" font-size="104" font-weight="{W}" letter-spacing="-3" fill="{INK}" {FD}>{e(S["title"])}</text>')
    for i, (big, small) in enumerate(cells):
        x, y = 80 + (i % 2) * 470, 420 + (i // 2) * 250
        p.append(f'<rect x="{x}" y="{y}" width="450" height="226" rx="{rx}" {panel}/>'
                 f'<text x="{x + 36}" y="{y + 124}" font-size="104" font-weight="{W}" letter-spacing="-3" fill="{A if i == 0 else INK}" {FD}>{e(big)}</text>'
                 f'<text x="{x + 36}" y="{y + 178}" font-size="30" fill="{INK}" fill-opacity=".8">{e(small)}</text>')
    y = 420 + ((len(cells) + 1) // 2) * 250 + 20
    if lines:
        p.append(f'<rect x="80" y="{y}" width="920" height="{len(lines) * 96 + 24}" rx="{rx}" {panel}/>')
        for j, (k, v) in enumerate(lines):
            yy = y + 74 + j * 96
            p.append(f'<text x="116" y="{yy}" font-size="34" fill="{INK}" fill-opacity=".8">{e(k)}</text><text x="964" y="{yy}" font-size="36" font-weight="800" fill="{INK}" text-anchor="end">{e(str(v)[:26])}</text>')
    who = " · ".join(x for x in (S["name"], S["label"]) if x)
    p.append(f'<text x="80" y="1840" font-size="34" font-weight="600" fill="{INK}">{e(who)}</text></svg>')
    return "".join(p)


CSS = """*{box-sizing:border-box;margin:0}html,body{height:100%;background:var(--page);font-family:var(--fb);-webkit-font-smoothing:antialiased}
#stage{position:relative;height:100%;aspect-ratio:9/16;max-width:100vw;margin:0 auto;overflow:hidden;container-type:size;user-select:none;-webkit-user-select:none;touch-action:manipulation}
.s{position:absolute;inset:0;display:none;background:var(--b);color:var(--ink);overflow:hidden}.s.on{display:block;z-index:2}
.s.out{display:block;z-index:1;animation:out .75s cubic-bezier(.7,0,.2,1) both}.s.trcircle{animation:trC .75s cubic-bezier(.7,0,.2,1) both}.s.trup{animation:trU .75s cubic-bezier(.7,0,.2,1) both}.s.trwipe{animation:trD .75s cubic-bezier(.7,0,.2,1) both}.s.trfade{animation:trF .75s ease both}
.in{position:absolute;inset:0;padding:11cqh 7.5cqw 7cqh;display:flex;flex-direction:column;z-index:2}.cover .in,.persona .in,.card .in{justify-content:center}
.bg,.grain,.sp{position:absolute;inset:0;pointer-events:none}
.bgv,.bgf,.bgd{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.bgf{display:none;background-size:cover;background-position:center}.cap .bgv{display:none}.cap .bgf{display:block}.bgd{background:color-mix(in srgb,var(--b) var(--dim,55%),transparent)}
.blob{position:absolute;width:95cqw;aspect-ratio:1;border-radius:50%;filter:blur(9cqh);opacity:.85;animation:drift 14s ease-in-out infinite alternate}
.b1{background:var(--c1);left:-35cqw;top:-12cqh}.b2{background:var(--c2);right:-45cqw;top:28cqh;animation-duration:18s;animation-direction:alternate-reverse}.b3{background:var(--c3);left:-20cqw;bottom:-22cqh;width:80cqw;opacity:.6;animation-duration:22s}
.ring{position:absolute;right:-22cqw;bottom:14cqh;width:70cqw;aspect-ratio:1;border-radius:50%;border:.35cqh solid color-mix(in srgb,var(--ink) 16%,transparent);animation:spin 40s linear infinite}
.ring:before{content:"";position:absolute;inset:6cqw;border-radius:50%;border:.35cqh dashed color-mix(in srgb,var(--ink) 14%,transparent)}.r2{right:auto;left:-30cqw;bottom:auto;top:6cqh;width:55cqw;animation-direction:reverse}
.grain{opacity:.22;mix-blend-mode:overlay;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
.st{position:absolute;fill:var(--ink);filter:drop-shadow(0 0 1cqh color-mix(in srgb,var(--ink) 80%,transparent));animation:twinkle var(--t) ease-in-out var(--d) infinite}
.glass{background:linear-gradient(135deg,color-mix(in srgb,var(--ink) 22%,transparent),color-mix(in srgb,var(--ink) 6%,transparent));-webkit-backdrop-filter:blur(22px) saturate(160%);backdrop-filter:blur(22px) saturate(160%);border:1px solid color-mix(in srgb,var(--ink) 32%,transparent);border-radius:var(--rad);box-shadow:inset 0 1px 0 color-mix(in srgb,var(--ink) 45%,transparent),inset 0 -1px 0 color-mix(in srgb,var(--ink) 8%,transparent),0 2.5cqh 6cqh rgba(0,0,0,.28)}
#bar{position:absolute;top:2.2cqh;left:4cqw;right:4cqw;display:flex;gap:1cqw;z-index:5}#bar i{flex:1;height:.5cqh;border-radius:9px;background:color-mix(in srgb,var(--bar) 28%,transparent);overflow:hidden}
#bar i:before{content:"";display:block;height:100%;width:0;background:var(--bar);border-radius:9px}#bar i.d:before{width:100%}#bar i.c:before{animation:fill var(--dur,7s) linear forwards}#bar i.m:before{width:calc(var(--p)*100%)}.cap .hint,.cap button{display:none}.paused #bar i.c:before,.paused .blob,.paused .ring{animation-play-state:paused}
.k{display:inline-flex;align-items:center;gap:1.2cqh;align-self:flex-start;font-size:2cqh;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin-bottom:3.5cqh}.plain .k,.plain .hint{text-transform:none;letter-spacing:.02em}.k svg{width:2.4cqh;fill:var(--a)}
h1,h2,.big,.rows b{font-family:var(--fd)}h1{font-size:9.5cqh;line-height:.95;font-weight:var(--fw);letter-spacing:-.045em;text-wrap:balance}.pers{font-size:10.5cqh;color:var(--a);text-shadow:0 0 6cqh color-mix(in srgb,var(--a) 55%,transparent)}
.sub{font-size:2.6cqh;line-height:1.4;font-weight:500;opacity:.9;margin-top:3cqh;max-width:70cqw}.who{align-self:flex-start;margin-top:4cqh;padding:1.3cqh 2.6cqh;border-radius:99px;font-size:2.1cqh;font-weight:600}
.hint{position:absolute;left:0;right:0;bottom:6cqh;text-align:center;font-size:1.9cqh;font-weight:600;letter-spacing:.16em;text-transform:uppercase;opacity:.75;animation:rise .7s both 1.2s,pulse 1.8s ease-in-out 2s infinite}
.band{position:absolute;left:-10cqw;right:-10cqw;top:15cqh;transform:rotate(-7deg);background:var(--a);color:var(--ona);padding:1.2cqh 0;overflow:hidden;white-space:nowrap;box-shadow:0 2cqh 5cqh rgba(0,0,0,.3)}
.band span{display:inline-block;font-size:2.6cqh;font-weight:500;letter-spacing:.08em;text-transform:uppercase;animation:slide 18s linear infinite}.band b{font-weight:900}
h2{font-size:4.1cqh;line-height:1.15;font-weight:800;letter-spacing:-.025em;text-wrap:balance}h2 em,h3 em{font-style:normal;color:var(--a)}h2 .xl{display:block;font-size:8.2cqh;line-height:1;font-weight:var(--fw);letter-spacing:-.045em;margin-top:.6cqh;overflow-wrap:anywhere;text-shadow:0 0 6cqh color-mix(in srgb,var(--a) 50%,transparent)}
h3{font-size:2.6cqh;font-weight:600;opacity:.92;margin-top:1.6cqh}
.big{font-size:19cqh;line-height:.9;font-weight:var(--fw);letter-spacing:-.06em;color:var(--a);margin:1cqh 0 3cqh;text-shadow:0 0 8cqh color-mix(in srgb,var(--a) 55%,transparent);font-variant-numeric:tabular-nums}
.note{font-size:2cqh;line-height:1.45;font-weight:500;margin-top:auto;padding:2cqh 2.4cqh;border-radius:2.4cqh}
.vb{display:flex;align-items:flex-end;gap:1.1cqw;height:30cqh;margin:3.5cqh 0;padding:2.4cqh 2cqh 1.6cqh}.vb div{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:.7cqh;font-size:1.5cqh;font-weight:600}
.vb b{font-weight:700;opacity:.85}.vb i{display:block;width:100%;background:color-mix(in srgb,var(--ink) 38%,transparent);border-radius:99px 99px .6cqh .6cqh;transform-origin:bottom;animation:growY .9s cubic-bezier(.2,.9,.2,1) var(--d) both}.vb .hi i{background:var(--a);box-shadow:0 0 3cqh var(--a)}.vb .hi{color:var(--a)}
.hb{margin:3.5cqh 0;padding:2.6cqh;display:flex;flex-direction:column;gap:2.2cqh}.hb p{display:flex;justify-content:space-between;gap:3cqw;font-size:2.4cqh;font-weight:700}.hb span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hb i{display:block;height:1.3cqh;border-radius:99px;background:color-mix(in srgb,var(--ink) 38%,transparent);margin-top:.9cqh;transform-origin:left;animation:growX .9s cubic-bezier(.2,.9,.2,1) var(--d) both}.hb .hi i{background:var(--a);box-shadow:0 0 2.4cqh var(--a)}.hb .hi p{color:var(--a)}
.rows{display:flex;flex-direction:column;gap:2cqh}.rows .glass{padding:2.4cqh 2.6cqh}.rows b{font-size:3.3cqh;font-weight:var(--fw);letter-spacing:-.02em;color:var(--a)}.rows p{font-size:2.1cqh;line-height:1.4;font-weight:500;margin-top:.5cqh}
.card .in{padding:6cqh 8cqw 4cqh;align-items:center;gap:2.4cqh}.card svg.c{width:auto;height:76cqh;border-radius:2.4cqh;box-shadow:0 0 0 1px color-mix(in srgb,var(--ink) 30%,transparent),0 3cqh 8cqh rgba(0,0,0,.45);animation:pop .9s cubic-bezier(.2,1.3,.3,1) .3s both}
button{font:inherit;font-size:2.2cqh;font-weight:800;color:var(--b);background:var(--ink);border:0;border-radius:99px;padding:1.5cqh 3.4cqh;cursor:pointer;box-shadow:0 1.5cqh 4cqh rgba(0,0,0,.35)}
.cf{position:absolute;top:-4cqh;width:1.2cqh;height:2.2cqh;border-radius:.3cqh;z-index:4;pointer-events:none;animation:fall var(--t) cubic-bezier(.3,.2,.6,1) var(--d) both}
.on .r{animation:rise .8s cubic-bezier(.2,.9,.2,1) .35s both}.on .r:nth-child(2){animation-delay:.5s}.on .r:nth-child(3){animation-delay:.65s}.on .r:nth-child(4){animation-delay:.8s}.on .r:nth-child(5){animation-delay:.95s}.on .r:nth-child(6){animation-delay:1.1s}
.on .big.r,.on .pers.r{animation-name:slam}
@keyframes rise{from{opacity:0;transform:translateY(5cqh)}}@keyframes slam{from{opacity:0;transform:scale(1.7) rotate(-4deg);filter:blur(1.2cqh)}}
.noglass .glass{background:var(--panel,color-mix(in srgb,var(--ink) 8%,transparent));-webkit-backdrop-filter:none;backdrop-filter:none;border-color:color-mix(in srgb,var(--ink) 16%,transparent);box-shadow:none}
.noglow h1,.noglow h2 .xl,.noglow .big{text-shadow:none}.noglow .hi i{box-shadow:none}.noglow .st{filter:none}
@keyframes trF{from{opacity:0}}
@keyframes out{to{transform:scale(.9);filter:brightness(.45)}}@keyframes trC{from{clip-path:circle(0 at 50% 62%)}to{clip-path:circle(125% at 50% 62%)}}@keyframes trU{from{transform:translateY(100%)}}@keyframes trD{from{clip-path:polygon(0 0,0 0,-40% 100%,-40% 100%)}to{clip-path:polygon(0 0,140% 0,100% 100%,-40% 100%)}}
@keyframes growY{from{transform:scaleY(0)}}@keyframes growX{from{transform:scaleX(0)}}@keyframes pop{from{opacity:0;transform:scale(.7) rotate(-5deg)}}
@keyframes drift{to{transform:translate(18cqw,10cqh) scale(1.25)}}@keyframes spin{to{transform:rotate(360deg)}}@keyframes slide{to{transform:translateX(-50%)}}
@keyframes twinkle{0%,100%{opacity:.15;transform:scale(.5) rotate(0)}50%{opacity:1;transform:scale(1.15) rotate(45deg)}}
@keyframes fill{to{width:100%}}@keyframes pulse{50%{opacity:.35}}@keyframes fall{from{opacity:1}to{transform:translate(var(--x),112cqh) rotate(var(--rot));opacity:.9}}
@media (prefers-reduced-motion:reduce){*,*:before{animation:none!important}}
@media print{html,body{height:auto}#stage{aspect-ratio:auto;height:auto;container-type:normal}#bar,button,.hint,.cf{display:none}.s{display:block!important;position:relative;height:100vh;page-break-after:always;-webkit-print-color-adjust:exact;print-color-adjust:exact}*,*:before{animation:none!important}}"""

JS = """var st=document.getElementById('stage'),S=[].slice.call(document.querySelectorAll('.s')),B=document.getElementById('bar'),i=-1,down=0,timer,TR=750,auto=!matchMedia('(prefers-reduced-motion:reduce)').matches;
S.forEach(function(){B.appendChild(document.createElement('i'))});
function rnd(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function counts(s,p){var q=1-Math.pow(1-Math.max(0,Math.min(1,p)),4);[].forEach.call(s.querySelectorAll('.cnt'),function(el){el.textContent=Math.round(+el.dataset.v*q).toLocaleString('en-US')+(el.dataset.s||'')})}
function party(s){return s==S[S.length-1]||s.classList.contains('persona')}
function confetti(s,k){[].forEach.call(s.querySelectorAll('.cf'),function(x){x.remove()});if(!CONF.length)return;var R=rnd(k*977+5),c=CONF;for(var n=0;n<70;n++){var d=document.createElement('i');d.className='cf';d.style.cssText='left:'+R()*100+'%;background:'+c[n%c.length]+';--x:'+(R()*40-20)+'cqw;--rot:'+(R()*1400-700)+'deg;--t:'+(2.2+R()*2.4)+'s;--d:'+(.5+R()*1.2)+'s';s.appendChild(d)}}
function show(k,from,trans){S.forEach(function(s,j){s.classList.remove('out','trup','trwipe','trcircle','trfade','trnone');s.classList.toggle('on',j==k);var v=s.querySelector('.bgv');if(v&&!st.classList.contains('cap')){if(j==k&&auto){var q=v.play();if(q&&q.catch)q.catch(function(){})}else v.pause()}});B.style.setProperty('--bar',getComputedStyle(S[k]).getPropertyValue('--ink'));var tr=TRS[k%TRS.length];if(trans&&from>=0&&from!=k&&tr!='none'){S[from].classList.add('out');S[k].classList.add('tr'+tr)}}
function go(k){k=Math.max(0,Math.min(S.length-1,k));if(k==i)return;var from=i,s=S[k];i=k;clearTimeout(timer);show(k,from,auto);timer=setTimeout(function(){S.forEach(function(x){x.classList.remove('out')})},TR);
[].forEach.call(B.children,function(b,j){b.className='';void b.offsetWidth;b.className=j<i?'d':(j==i&&auto&&i>0&&i<S.length-1?'c':(j==i?'d':''))});
if(auto){var t0=performance.now()+450;counts(s,0);(function f(t){if(S[i]!==s)return;var p=(t-t0)/1300;counts(s,p);if(p<1)requestAnimationFrame(f)})(t0);if(party(s))confetti(s,k)}}
/* Frame-exact rendering for the video export: slide k at t ms into it, D its length, P the length of the one before. */
window.wrappedSlides=S.length;
/* Background clips, for the export: the clip each slide plays (or null), and a way to show one frame of it as a still. */
window.wrappedBackgrounds=S.map(function(s){var v=s.querySelector('.bgv');return v?v.getAttribute('src'):null});
window.wrappedBackground=function(k,url){var f=S[k]&&S[k].querySelector('.bgf');if(!f||!url)return Promise.resolve();return new Promise(function(ok){var im=new Image();im.onload=im.onerror=function(){f.style.backgroundImage='url("'+url+'")';ok()};im.src=url})};
window.wrappedSeek=function(k,t,D,P){st.classList.add('cap');show(k,k-1,t<TR);
[].forEach.call(B.children,function(b,j){b.className=j<k?'d':(j==k?'m':'');b.style.setProperty('--p',j==k?Math.min(1,t/D):0)});
var s=S[k];if(party(s)&&!s.querySelector('.cf'))confetti(s,k);counts(s,(t-450)/1300);if(k>0)counts(S[k-1],1);void st.offsetWidth;
var prev=k>0&&t<TR?S[k-1]:null;document.getAnimations().forEach(function(a){var el=a.effect&&a.effect.target;a.pause();a.currentTime=prev&&el&&prev!==el&&prev.contains(el)?P+t:t})};
B.addEventListener('animationend',function(){go(i+1)});
st.addEventListener('pointerdown',function(){down=Date.now();st.classList.add('paused')});
addEventListener('pointerup',function(){st.classList.remove('paused')});
st.addEventListener('click',function(e){if(e.target.closest('button'))return;if(Date.now()-down>350)return;var r=st.getBoundingClientRect();go(i+((e.clientX-r.left)<r.width*.3?-1:1))});
addEventListener('keydown',function(e){if(e.key=='ArrowRight'||e.key==' ')go(i+1);if(e.key=='ArrowLeft')go(i-1)});
document.getElementById('save').addEventListener('click',function(){var svg=document.querySelector('svg.c'),x=new XMLSerializer().serializeToString(svg),im=new Image();
im.onload=function(){var c=document.createElement('canvas');c.width=1080;c.height=1920;c.getContext('2d').drawImage(im,0,0,1080,1920);var a=document.createElement('a');a.download='wrapped-card.png';a.href=c.toDataURL('image/png');a.click()};
im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(x)});go(0);"""


def render(S):
    T = S["theme"]; E = T["effects"]
    slides = build_slides(S)
    card = card_svg(S).replace("<svg ", '<svg class="c" ', 1)
    slides.append(slide("", f'{card}<button id="save" type="button">Save card as PNG</button>', 0, T, "card", T["card_palette"]))
    faces, fd, fb = font_faces(T)
    first = T["palettes"][0]
    root = (f':root{{--page:{T["backdrop"]};--fd:{fd}"Inter Display",Inter,{SYSTEM_FONT};--fb:{fb}"Inter Display",Inter,{SYSTEM_FONT};--fw:{T["fonts"]["display_weight"]};'
            f'--rad:{T["radius"]}cqh;--bar:{first["ink"]};--dim:{T.get("_dim", 55)}%;' + (f'--panel:{T["panel"]};' if T["panel"] else "") + "}")
    cls = " ".join(c for c, on in (("noglass", not E["glass"]), ("noglow", not E["glow"]), ("plain", not T["uppercase_labels"])) if on)
    conf = json.dumps(T["confetti"] if E["confetti"] else [])
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{e(S["title"])}</title>'
            f'<style>{faces}{root}{CSS}</style><body><div id="stage" class="{cls}"><div id="bar"></div>{"".join(slides)}</div>'
            f'<script>var TRS={json.dumps(T["transitions"])},CONF={conf};{JS}</script></body></html>')


def checks(S):
    """One line per number with a command that reproduces it, so every figure can be checked before it is shared."""
    g, c, y = S.get("git"), S.get("claude"), S["year"]
    out = []
    if g:
        out += [f"commits            {g['total']:>7}   per repo: git log --no-merges --format='%an <%ae> %ad' --date=format:%Y | grep ' {y}$'   (then the author filter; bots dropped)",
                f"repositories       {g['repos']:>7}   " + ", ".join(f"{k} {v}" for k, v in g["by_repo"]),
                f"days with a commit {g['active_days']:>7}   distinct author dates",
                f"longest streak     {g['longest_streak']:>7}   consecutive author dates",
                f"busiest month      {MONTHS[max(range(12), key=lambda i: g['months'][i])]:>9} {max(g['months'])}",
                f"busiest day        {g['top_day']['date']:>10} {g['top_day']['commits']}",
                f"with an AI agent   {g['with_agent']:>7}   author or Co-authored-by matches: " + (", ".join(f"{k} {v}" for k, v in g["agents"]) or "none")]
        bd = max(range(7), key=lambda i: g["weekdays"][i]); title, why = persona(g)
        out += [f"busiest weekday    {DAYS[bd]:>9} {g['weekdays'][bd]}   weekday of the author date",
                f"on a weekend       {round(100 * (g['weekdays'][5] + g['weekdays'][6]) / g['total']):>6}%   Saturday {g['weekdays'][5]} + Sunday {g['weekdays'][6]} of {g['total']}",
                f"closing label      {title}: {why}"]
        if not g.get("no_hours"):
            out.append(f"busiest hour       {hour_label(max(range(24), key=lambda i: g['hours'][i])):>7}   hour of the author date, in the timezone each commit was made in")
    if c:
        out += [f"Claude Code prompts{c['prompts']:>7}   user turns that are not tool results, main thread only, since {c['first']}",
                f"sessions           {c['sessions']:>7}   distinct session ids in {c['projects']} project folders",
                f"tool calls         {c['tool_calls']:>7}   " + ", ".join(f"{k} {v}" for k, v in c["top_tools"])]
    return out


MOTIFS = [  # one per palette, in rotation; {0} {1} {2} are the palette's shape colours
    "Large concentric rings centred in the frame, alternating {0} and {1} with one thin {2} ring, slowly pulsing outward and gently rotating.",
    "One thick wavy ribbon in {0} sweeps slowly across the lower half, with a thinner {1} ribbon behind it and a thin {2} line following.",
    "Stacked arches and concentric half rings in {0}, {1} and {2} rise slowly from the bottom edge and gently pulse.",
    "Three large overlapping circles in {0}, {1} and {2}, semi-transparent where they overlap, drift slowly around the lower third of the frame.",
    "A sunburst of wide rays in {0} and {1} radiates from the centre and rotates very slowly, with small {2} four-point sparkle stars near the edges.",
    "Large quarter circles and half circles in {0} and {1} slide slowly in from the corners and rotate, with one thin {2} arc.",
]


def colour_name(hx):
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)); h, l, sat = colorsys.rgb_to_hls(r, g, b); h *= 360
    if sat < .12: base = "white" if l > .9 else "black" if l < .1 else "grey"
    else: base = next(nm for top, nm in ((15, "red"), (40, "orange"), (65, "yellow"), (95, "lime green"), (150, "green"), (172, "emerald green"), (200, "teal"),
                                          (250, "blue"), (285, "purple"), (348, "magenta pink"), (361, "red")) if h < top)
    tone = "very dark " if l < .16 else "deep " if l < .32 else "pale " if l > .82 else "bright " if sat > .7 and l > .5 else ""
    return f"{tone}{base}"  # a name, never the hex code: a video model draws a code it is given as text on the picture


def background_prompts(T):
    """One prompt per palette. Only colours and shapes go into a prompt: no numbers, names or words from the recap."""
    out = []
    for i, P in enumerate(T["palettes"]):
        sh = [colour_name(c) for c in ((P["shapes"] or [P["accent"]]) * 3)[:3]]
        out.append({"palette": i + 1, "file": f"palette-{i + 1}.mp4", "aspect_ratio": "9:16", "seconds": 5, "audio": False, "prompt": (
            f"Vertical flat 2D motion graphics background, bold shapes, crisp edges, strictly no 3D, no glass, no bubbles. The picture fills the whole frame edge to edge, no borders, no bars, no frame. The whole ground is {colour_name(P['ground'])}. "
            + MOTIFS[i % len(MOTIFS)].format(*sh) + " The middle of the frame stays calm and uncluttered. Only these colours, nothing else. "
            "Absolutely no text, no letters, no numbers, no logos, no people. Static camera, slow smooth continuous motion.")})
    return out


def use_backgrounds(T, src, out, dim):
    """Copy palette-N.mp4 clips next to the page and remember which palette has one."""
    if not os.path.isdir(src): sys.exit(f"wrapped: --backgrounds {src} is not a folder")
    found = {}
    for i in range(len(T["palettes"])):
        f = next((os.path.join(src, f"palette-{i + 1}{x}") for x in (".mp4", ".webm", ".mov") if os.path.isfile(os.path.join(src, f"palette-{i + 1}{x}"))), None)
        if f: found[i] = f
    if not found: sys.exit(f"wrapped: no clips named palette-1.mp4 ... palette-{len(T['palettes'])}.mp4 in {src}. Run --background-prompts to see the names expected.")
    dst = os.path.join(out, "backgrounds"); os.makedirs(dst, exist_ok=True); T["_bg"] = {}; T["_dim"] = dim
    for i, f in found.items():
        if os.path.abspath(os.path.dirname(f)) != os.path.abspath(dst): shutil.copyfile(f, os.path.join(dst, os.path.basename(f)))
        T["_bg"][i] = "backgrounds/" + os.path.basename(f)
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repos", nargs="*"); ap.add_argument("--scan", action="append", default=[])
    ap.add_argument("--github", action="append", nargs="?", const="@me", default=[])
    ap.add_argument("--year", type=int, default=datetime.date.today().year)
    ap.add_argument("--list-authors", action="store_true"); ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--all-authors", action="store_true"); ap.add_argument("--include-agents", action="store_true")
    ap.add_argument("--name", default=""); ap.add_argument("--label", default=""); ap.add_argument("--title", default=""); ap.add_argument("--subtitle", default="")
    ap.add_argument("--shipped", action="append", default=[]); ap.add_argument("--hide-repo-names", action="store_true")
    ap.add_argument("--no-claude-history", action="store_true"); ap.add_argument("--claude-history", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--accent", default=""); ap.add_argument("--out", default=""); ap.add_argument("--no-hours", action="store_true")
    ap.add_argument("--theme", default=""); ap.add_argument("--print-theme", action="store_true")
    ap.add_argument("--background-prompts", action="store_true"); ap.add_argument("--backgrounds", default="")
    ap.add_argument("--background-dim", type=int, default=55)
    ap.add_argument("--projects", default=""); ap.add_argument("--print-projects", action="store_true"); ap.add_argument("--check-clips", default="")
    a = ap.parse_args()
    if a.print_theme:
        print(json.dumps(DEFAULT_THEME, indent=2)); return
    if a.check_clips:
        check_clips(a.check_clips); return
    projects = load_projects(a.projects)
    if a.accent and not re.fullmatch(r"#[0-9a-fA-F]{6}", a.accent):
        sys.exit("wrapped: --accent must be a colour like #FFE14D")
    for pat in a.author:
        try: re.compile(pat)
        except re.error as err: sys.exit(f"wrapped: --author {pat!r} is not a valid regular expression ({err})")
    if not 0 <= a.background_dim <= 90: sys.exit("wrapped: --background-dim must be between 0 and 90 (how strongly the slide colour tints the clip)")
    theme = load_theme(a.theme, a.accent)
    if a.background_prompts:
        print(json.dumps(background_prompts(theme), indent=1)); return
    remote, notes = find_github(a.github, a.year) if a.github else ([], [])
    repos = (find_repos(a.repos, a.scan) if a.repos or a.scan or not a.github else []) + remote
    for line in notes: print(f"GitHub: {line}")
    if a.github and not remote and not repos:
        sys.exit("wrapped: --github found no repository to count. Name one as owner/name, or check gh auth status.")
    if a.list_authors:
        for repo in repos:
            cnt = collections.Counter(f"{c['name']} <{c['email']}>" for c in commits(repo, a.year))
            you = f"@{gh_me()['login']} on GitHub" if repo.startswith("gh:") else git(repo, "config", "user.email").strip() or "not set"
            print(f"{repo[3:] if repo.startswith('gh:') else os.path.basename(repo)} ({sum(cnt.values())} commits in {a.year}; you are: {you})")
            for who, k in cnt.most_common(15):
                tag = " [bot, never counted]" if BOT.search(who.split(" <")[0]) else f" [agent: {agent_of(who)}]" if agent_of(who) else ""
                print(f"  {k:>6}  {who}{tag}")
        return
    rows, shallow = collect_git(repos, a.year, a.author, a.all_authors, a.include_agents)
    if a.print_projects:  # a starting point for --projects: every counted repository, most commits first
        by = collections.Counter(r["full"] for r in rows).most_common()
        print(json.dumps({k: {"name": k.split("/")[-1], "description": "", "hide": False, "commits": v} for k, v in by}, indent=1)); return
    hidden, desc, unused = apply_projects(rows, projects)
    shipped = [tuple((x.split("|", 1) + [""])[:2]) for x in a.shipped]
    if not shipped and desc and not a.hide_repo_names:  # the described projects, most commits first
        order = [k for k, _ in collections.Counter(r["repo"] for r in rows).most_common() if k in desc]
        shipped = [(k, desc[k]) for k in order[:4]]
    S = {"year": a.year, "title": a.title or f"My {a.year}, wrapped", "name": a.name, "label": a.label, "theme": theme,
         "subtitle": a.subtitle,
         "shipped": shipped,
         "git": git_stats(rows, a.year, a.hide_repo_names, a.no_hours or (bool(remote) and len(remote) == len(repos)), hidden),
         "claude": None if a.no_claude_history else claude_stats(a.claude_history, a.year)}
    if not S["git"] and not S["claude"]:
        sys.exit(f"wrapped: nothing to count for {a.year}. No commits matched the author filter in {len(repos)} repositories (run --list-authors to see who committed) and no Claude Code transcripts were found.")
    out = os.path.abspath(a.out or f"wrapped-{a.year}")
    os.makedirs(out, exist_ok=True)
    clips = use_backgrounds(theme, a.backgrounds, out, a.background_dim) if a.backgrounds else {}
    open(os.path.join(out, "wrapped.html"), "w", encoding="utf-8").write(render(S))
    open(os.path.join(out, "card.svg"), "w", encoding="utf-8").write(card_svg(S))
    theme.pop("_bg", None); theme.pop("_dim", None)
    json.dump({k: v for k, v in S.items() if k != "theme"}, open(os.path.join(out, "stats.json"), "w", encoding="utf-8"), indent=1)
    print(f"Wrote {out}/wrapped.html, card.svg and stats.json\n\nCheck these numbers before sharing:")
    print("\n".join("  " + l for l in checks(S)))
    if clips:
        miss = [str(i + 1) for i in range(len(theme["palettes"])) if i not in clips]
        print(f"\nBackground clips: palette{'s' if len(clips) > 1 else ''} {', '.join(str(i + 1) for i in sorted(clips))} play{'' if len(clips) > 1 else 's'} a clip from {out}/backgrounds/"
              + (f"; palette{'s' if len(miss) > 1 else ''} {', '.join(miss)} {'have' if len(miss) > 1 else 'has'} none and keep{'' if len(miss) > 1 else 's'} the built-in look" if miss else "")
              + ". wrapped.html now needs that folder beside it. Look at every clip for stray letters or digits before sharing.")
    if shallow:
        print(f"\nWARNING: shallow clone, history is cut short, so the counts are too low: {', '.join(shallow)}. Run `git fetch --unshallow` there and rerun.")
    if remote:
        print(f"\nGitHub: {len(remote)} repositor{'y was' if len(remote) == 1 else 'ies were'} counted through the GitHub API with the gh CLI: default branch only, days are UTC days"
              + (", and the hour-based figures are left out because GitHub reports times in UTC." if len(remote) == len(repos) else ".")
              + " Work on other branches that was never merged is not counted. For exact local days and hours, count local clones instead.")
    if S["git"] and S["git"]["utc_share"] >= 50 and not S["git"]["no_hours"]:
        print(f"\nWARNING: {S['git']['utc_share']}% of the commits carry a UTC offset, as commits made in a cloud session or on a server do, so the hours are not the author's own clock. "
              "The busiest hour and any hour-based closing label may be wrong for them: rerun with --no-hours unless the author works in UTC.")
    if S["git"] and not a.all_authors and not a.include_agents:
        print("\nNote: only commits whose author matches the filter were counted. If an agent commits under its own name in these repositories, rerun with --include-agents.")
    for w in shipped_warnings(shipped): print(f"\nWARNING: {w}.")
    if unused: print(f"\nWARNING: --projects names {', '.join(unused)}, which matched no counted repository. Check the spelling against --list-authors.")
    if S["git"] and not a.hide_repo_names:
        real = [k for k, _ in S["git"]["by_repo"] if not k.startswith("Project ") and k.lower() not in {m["name"].lower() for m in projects.values()}]
        if real: print(f"Note: these repository names appear on the slides as they are: {', '.join(real)}. Give them a display name or hide them with --projects, or use --hide-repo-names, if any is private or a client's.")


if __name__ == "__main__":
    main()
