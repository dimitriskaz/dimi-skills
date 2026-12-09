#!/usr/bin/env python3
"""A year of work, counted and turned into a swipeable recap: one self-contained HTML file with
full-screen slides (moving colour, glass panels, sparkles, numbers that count up, stories-style auto-advance) and a 1080x1920
share card, plus the numbers behind it as JSON.

  wrapped.py --list-authors [repo ...] [--scan DIR] [--year Y]     who committed, so the author filter can be chosen
  wrapped.py [repo ...] [--scan DIR] [--year Y] [--author REGEX]... [--all-authors] [--include-agents]
             [--name NAME] [--label TEXT] [--shipped "Title|Detail"]... [--hide-repo-names]
             [--no-claude-history | --claude-history DIR] [--accent HEX] [--out DIR]

Counts come from `git log` (author date, in the timezone each commit was made in; merges and bots left out)
and, when present, from the Claude Code transcripts on this machine (numbers only, no prompt or file content
is read into the output). Standard library only; no network; nothing is written outside --out."""
import argparse, collections, datetime, html, json, os, re, subprocess, sys

AGENTS = [("Claude", r"claude|anthropic"), ("Copilot", r"copilot"), ("Cursor", r"cursor"), ("Codex", r"codex|openai"),
          ("Devin", r"devin"), ("Aider", r"aider"), ("Gemini", r"gemini|jules"), ("Amazon Q", r"amazon q|amazonq"),
          ("Windsurf", r"windsurf|codeium"), ("OpenHands", r"openhands"), ("Manus", r"manus")]
BOT = re.compile(r"\[bot\]$|^dependabot|^renovate|^github-actions", re.I)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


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
    fmt = "%H%x1f%an%x1f%ae%x1f%ad%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x1e)%x1d"
    raw = git(repo, "log", "--no-merges", f"--format={fmt}", "--date=format:%Y-%m-%dT%H")
    for rec in raw.split("\x1d"):
        f = rec.strip("\n").split("\x1f")
        if len(f) < 5 or not f[3].startswith(str(year)):
            continue
        yield {"sha": f[0], "name": f[1], "email": f[2], "date": f[3][:10], "hour": int(f[3][11:13]), "co": f[4]}


def collect_git(repos, year, patterns, everyone, include_agents):
    seen, rows, shallow = set(), [], []
    for repo in repos:
        if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            shallow.append(os.path.basename(repo))
        mine = patterns or [re.escape(x) for x in (git(repo, "config", "user.email").strip(), git(repo, "config", "user.name").strip()) if x]
        rx = re.compile("|".join(mine), re.I) if mine else None
        for c in commits(repo, year):
            who = f"{c['name']} <{c['email']}>"
            if c["sha"] in seen or BOT.search(c["name"]):
                continue
            by_agent = agent_of(who)
            if not everyone and not (rx and rx.search(who)) and not (include_agents and by_agent):
                continue
            seen.add(c["sha"])
            c["repo"] = os.path.basename(repo)
            c["agent"] = by_agent or agent_of(c["co"])
            rows.append(c)
    return rows, shallow


def streak(dates):
    best = run = 0; prev = None
    for d in sorted(datetime.date.fromisoformat(x) for x in dates):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run); prev = d
    return best


def git_stats(rows, year, hide):
    if not rows:
        return None
    days = collections.Counter(r["date"] for r in rows)
    months = [0] * 12; wd = [0] * 7; hours = [0] * 24
    for r in rows:
        d = datetime.date.fromisoformat(r["date"])
        months[d.month - 1] += 1; wd[d.weekday()] += 1; hours[r["hour"]] += 1
    repos = collections.Counter(r["repo"] for r in rows).most_common()
    if hide:
        repos = [(f"Project {i + 1}", n) for i, (_, n) in enumerate(repos)]
    agents = collections.Counter(r["agent"] for r in rows if r["agent"]).most_common()
    top = days.most_common(1)[0]
    return {"total": len(rows), "repos": len(repos), "active_days": len(days), "longest_streak": streak(days),
            "months": months, "weekdays": wd, "hours": hours, "by_repo": repos,
            "top_day": {"date": top[0], "commits": top[1]}, "with_agent": sum(n for _, n in agents), "agents": agents,
            "first": min(days), "last": max(days)}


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

# One palette per slide: ground, three colours for the moving shapes, the accent for the one number that matters.
THEMES = [("#1B0B3A", "#FF3D81", "#7B2FF7", "#FFB347", "#FFE14D"), ("#03231F", "#1ED6A0", "#0B7A75", "#C6FF4D", "#C6FF4D"),
          ("#3A0519", "#FF4D6D", "#FF8A00", "#B5179E", "#FFE14D"), ("#07123A", "#2F6BFF", "#00D4FF", "#9B5CFF", "#7CF5FF"),
          ("#3A1400", "#FF6B00", "#FFC300", "#FF2E63", "#FFF275"), ("#160A33", "#9B5CFF", "#61D1A9", "#FF5CA8", "#61D1A9")]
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


def backdrop(i):
    rnd = random.Random(i * 7919 + 13)
    def spot():  # the side margins and the top strip, so a sparkle never sits on a word or a number
        k = rnd.random()
        if k < .4: return rnd.uniform(.5, 4.5), rnd.uniform(6, 94)
        if k < .8: return rnd.uniform(90, 95.5), rnd.uniform(6, 94)
        return rnd.uniform(30, 88), rnd.uniform(4.5, 8.5)
    spots = [spot() for _ in range(12)]
    stars = "".join(
        f'<svg class="st" viewBox="0 0 24 24" style="left:{x:.1f}%;top:{y:.1f}%;width:{rnd.choice([1.4, 1.8, 2.4, 3, 3.8])}cqh;--d:{rnd.uniform(0, 3):.2f}s;--t:{rnd.uniform(2.2, 4.5):.2f}s"><path d="{STAR}"/></svg>'
        for x, y in spots)
    return f'<div class="bg"><i class="blob b1"></i><i class="blob b2"></i><i class="blob b3"></i><i class="ring"></i><i class="ring r2"></i></div><div class="grain"></div><div class="sp">{stars}</div>'


def slide(kicker, body, i, accent, cls=""):
    b, c1, c2, c3, a = THEMES[i % len(THEMES)]
    kick = f'<div class="k r"><svg viewBox="0 0 24 24"><path d="{STAR}"/></svg>{e(kicker)}</div>' if kicker else ""
    return (f'<section class="s {cls}" style="--b:{b};--c1:{c1};--c2:{c2};--c3:{c3};--a:{accent or a}">{backdrop(i)}'
            f'<div class="in">{kick}{body}</div></section>')


def note(text): return f'<p class="note glass r">{text}</p>'


def build_slides(S):
    g, c, year, A = S.get("git"), S.get("claude"), S["year"], S["accent"]
    parts = []
    def add(kicker, body, cls=""): parts.append((kicker, body, cls))
    band = " ".join([f"{year} <b>wrapped</b> &#10022;"] * 8)
    who = " · ".join(x for x in (S["name"], S["label"]) if x)
    add("", f'<div class="band"><span>{band}</span></div><h1 class="r">{e(S["title"])}</h1><p class="sub r">{e(S["subtitle"])}</p>' + (f'<p class="who glass r">{e(who)}</p>' if who else "") + '<p class="hint r">Tap to start</p>', "cover")
    if g:
        bm = max(range(12), key=lambda i: g["months"][i]); bd = max(range(7), key=lambda i: g["weekdays"][i]); bh = max(range(24), key=lambda i: g["hours"][i])
        add("The year in one number", f'<div class="big r">{cnt(g["total"])}</div><h2 class="r">commits across {n(g["repos"])} {"repository" if g["repos"] == 1 else "repositories"}, on <em>{g["active_days"]}</em> different days.</h2>' + note(f'Counted from {nice(g["first"])} to {nice(g["last"])} {year}. Merge commits and bots are left out.'))
        add("Your busiest month", f'<h2 class="r">It was <em class="xl">{MONTHS[bm]}</em></h2><h3 class="r">{n(g["months"][bm])} commits in one month.</h3>{vbars(g["months"], [m[0] for m in MONTHS], bm)}' + note(f'The busiest single day was {nice(g["top_day"]["date"])}, with {g["top_day"]["commits"]} commits.'))
        weekend = round(100 * (g["weekdays"][5] + g["weekdays"][6]) / g["total"])
        add("The day it happens", f'<h2 class="r">You are a <em class="xl">{DAYS[bd]}</em> person.</h2><h3 class="r">{n(g["weekdays"][bd])} commits on {DAYS[bd]}s.</h3>{vbars(g["weekdays"], [d[:3] for d in DAYS], bd)}' + note(f'Saturdays and Sundays together hold {weekend}% of the year. The busiest hour starts at {hour_label(bh)}.'))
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
    return [slide(k, b, i, A, cls) for i, (k, b, cls) in enumerate(parts)]


def card_svg(S):
    g, c = S.get("git"), S.get("claude"); A = S["accent"] or "#FFE14D"
    cells = []
    if g:
        cells += [(n(g["total"]), "commits"), (n(g["repos"]), "repositories"), (n(g["active_days"]), "days with a commit")]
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
    F = "font-family=\"system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
    rnd = random.Random(4242)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920" {F}><defs>'
         '<radialGradient id="g1"><stop offset="0" stop-color="#FF3D81"/><stop offset="1" stop-color="#FF3D81" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="g2"><stop offset="0" stop-color="#7B2FF7"/><stop offset="1" stop-color="#7B2FF7" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="g3"><stop offset="0" stop-color="#FF8A00"/><stop offset="1" stop-color="#FF8A00" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".26"/><stop offset="1" stop-color="#fff" stop-opacity=".07"/></linearGradient></defs>'
         '<rect width="1080" height="1920" fill="#1B0B3A"/><circle cx="980" cy="180" r="620" fill="url(#g1)"/><circle cx="60" cy="900" r="700" fill="url(#g2)"/><circle cx="900" cy="1780" r="640" fill="url(#g3)"/>'
         '<circle cx="1010" cy="1010" r="330" fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="3"/><circle cx="1010" cy="1010" r="250" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width="3"/>']
    for k in range(18):  # margins, the top strip and the foot only: never on a panel
        s = rnd.choice([1, 1.4, 2, 2.6])
        x, y = [(rnd.randint(8, 34), rnd.randint(380, 1700)), (rnd.randint(1012, 1040), rnd.randint(380, 1700)),
                (rnd.randint(320, 980), rnd.randint(40, 170)), (rnd.randint(620, 1000), rnd.randint(1740, 1860))][k % 4]
        p.append(f'<path d="{STAR}" transform="translate({x} {y}) scale({s})" fill="#fff" fill-opacity="{rnd.choice([.35, .6, .9])}"/>')
    p.append(f'<path d="{STAR}" transform="translate(80 120) scale(3.4)" fill="{A}"/>'
             f'<text x="80" y="330" font-size="104" font-weight="900" letter-spacing="-3" fill="#fff">{e(S["title"])}</text>')
    for i, (big, small) in enumerate(cells):
        x, y = 80 + (i % 2) * 470, 420 + (i // 2) * 250
        p.append(f'<rect x="{x}" y="{y}" width="450" height="226" rx="36" fill="url(#gl)" stroke="#fff" stroke-opacity=".32" stroke-width="2"/>'
                 f'<text x="{x + 36}" y="{y + 124}" font-size="104" font-weight="900" letter-spacing="-3" fill="{A if i == 0 else "#fff"}">{e(big)}</text>'
                 f'<text x="{x + 36}" y="{y + 178}" font-size="30" fill="#fff" fill-opacity=".8">{e(small)}</text>')
    y = 420 + ((len(cells) + 1) // 2) * 250 + 20
    if lines:
        p.append(f'<rect x="80" y="{y}" width="920" height="{len(lines) * 96 + 24}" rx="36" fill="url(#gl)" stroke="#fff" stroke-opacity=".32" stroke-width="2"/>')
        for j, (k, v) in enumerate(lines):
            yy = y + 74 + j * 96
            p.append(f'<text x="116" y="{yy}" font-size="34" fill="#fff" fill-opacity=".8">{e(k)}</text><text x="964" y="{yy}" font-size="36" font-weight="800" fill="#fff" text-anchor="end">{e(str(v)[:26])}</text>')
    who = " · ".join(x for x in (S["name"], S["label"]) if x)
    p.append(f'<text x="80" y="1840" font-size="34" font-weight="600" fill="#fff">{e(who)}</text></svg>')
    return "".join(p)


CSS = """*{box-sizing:border-box;margin:0}html,body{height:100%;background:#07060B;color:#fff;font-family:"Inter Display",Inter,system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
#stage{position:relative;height:100%;aspect-ratio:9/16;max-width:100vw;margin:0 auto;overflow:hidden;container-type:size;user-select:none;-webkit-user-select:none;touch-action:manipulation}
.s{position:absolute;inset:0;display:none;background:var(--b);overflow:hidden}.s.on{display:block;z-index:2}
.s.out{display:block;z-index:1;animation:out .75s cubic-bezier(.7,0,.2,1) both}.s.tr0{animation:trC .75s cubic-bezier(.7,0,.2,1) both}.s.tr1{animation:trU .75s cubic-bezier(.7,0,.2,1) both}.s.tr2{animation:trD .75s cubic-bezier(.7,0,.2,1) both}
.in{position:absolute;inset:0;padding:11cqh 7.5cqw 7cqh;display:flex;flex-direction:column;z-index:2}.cover .in,.persona .in,.card .in{justify-content:center}
.bg,.grain,.sp{position:absolute;inset:0;pointer-events:none}
.blob{position:absolute;width:95cqw;aspect-ratio:1;border-radius:50%;filter:blur(9cqh);opacity:.85;animation:drift 14s ease-in-out infinite alternate}
.b1{background:var(--c1);left:-35cqw;top:-12cqh}.b2{background:var(--c2);right:-45cqw;top:28cqh;animation-duration:18s;animation-direction:alternate-reverse}.b3{background:var(--c3);left:-20cqw;bottom:-22cqh;width:80cqw;opacity:.6;animation-duration:22s}
.ring{position:absolute;right:-22cqw;bottom:14cqh;width:70cqw;aspect-ratio:1;border-radius:50%;border:.35cqh solid rgba(255,255,255,.16);animation:spin 40s linear infinite}
.ring:before{content:"";position:absolute;inset:6cqw;border-radius:50%;border:.35cqh dashed rgba(255,255,255,.14)}.r2{right:auto;left:-30cqw;bottom:auto;top:6cqh;width:55cqw;animation-direction:reverse}
.grain{opacity:.22;mix-blend-mode:overlay;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
.st{position:absolute;fill:#fff;filter:drop-shadow(0 0 1cqh rgba(255,255,255,.8));animation:twinkle var(--t) ease-in-out var(--d) infinite}
.glass{background:linear-gradient(135deg,rgba(255,255,255,.22),rgba(255,255,255,.06));-webkit-backdrop-filter:blur(22px) saturate(160%);backdrop-filter:blur(22px) saturate(160%);border:1px solid rgba(255,255,255,.32);border-radius:3cqh;box-shadow:inset 0 1px 0 rgba(255,255,255,.45),inset 0 -1px 0 rgba(255,255,255,.08),0 2.5cqh 6cqh rgba(0,0,0,.28)}
#bar{position:absolute;top:2.2cqh;left:4cqw;right:4cqw;display:flex;gap:1cqw;z-index:5}#bar i{flex:1;height:.5cqh;border-radius:9px;background:rgba(255,255,255,.28);overflow:hidden}
#bar i:before{content:"";display:block;height:100%;width:0;background:#fff;border-radius:9px}#bar i.d:before{width:100%}#bar i.c:before{animation:fill var(--dur,7s) linear forwards}#bar i.m:before{width:calc(var(--p)*100%)}.cap .hint,.cap button{display:none}.paused #bar i.c:before,.paused .blob,.paused .ring{animation-play-state:paused}
.k{display:inline-flex;align-items:center;gap:1.2cqh;align-self:flex-start;font-size:2cqh;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin-bottom:3.5cqh}.k svg{width:2.4cqh;fill:var(--a)}
h1{font-size:9.5cqh;line-height:.95;font-weight:900;letter-spacing:-.045em;text-wrap:balance}.pers{font-size:10.5cqh;color:var(--a);text-shadow:0 0 6cqh color-mix(in srgb,var(--a) 55%,transparent)}
.sub{font-size:2.6cqh;line-height:1.4;font-weight:500;opacity:.9;margin-top:3cqh;max-width:70cqw}.who{align-self:flex-start;margin-top:4cqh;padding:1.3cqh 2.6cqh;border-radius:99px;font-size:2.1cqh;font-weight:600}
.hint{position:absolute;left:0;right:0;bottom:6cqh;text-align:center;font-size:1.9cqh;font-weight:600;letter-spacing:.16em;text-transform:uppercase;opacity:.75;animation:rise .7s both 1.2s,pulse 1.8s ease-in-out 2s infinite}
.band{position:absolute;left:-10cqw;right:-10cqw;top:15cqh;transform:rotate(-7deg);background:var(--a);color:#111;padding:1.2cqh 0;overflow:hidden;white-space:nowrap;box-shadow:0 2cqh 5cqh rgba(0,0,0,.3)}
.band span{display:inline-block;font-size:2.6cqh;font-weight:500;letter-spacing:.08em;text-transform:uppercase;animation:slide 18s linear infinite}.band b{font-weight:900}
h2{font-size:4.1cqh;line-height:1.15;font-weight:800;letter-spacing:-.025em;text-wrap:balance}h2 em,h3 em{font-style:normal;color:var(--a)}h2 .xl{display:block;font-size:8.2cqh;line-height:1;font-weight:900;letter-spacing:-.045em;margin-top:.6cqh;overflow-wrap:anywhere;text-shadow:0 0 6cqh color-mix(in srgb,var(--a) 50%,transparent)}
h3{font-size:2.6cqh;font-weight:600;opacity:.92;margin-top:1.6cqh}
.big{font-size:19cqh;line-height:.9;font-weight:900;letter-spacing:-.06em;color:var(--a);margin:1cqh 0 3cqh;text-shadow:0 0 8cqh color-mix(in srgb,var(--a) 55%,transparent);font-variant-numeric:tabular-nums}
.note{font-size:2cqh;line-height:1.45;font-weight:500;margin-top:auto;padding:2cqh 2.4cqh;border-radius:2.4cqh}
.vb{display:flex;align-items:flex-end;gap:1.1cqw;height:30cqh;margin:3.5cqh 0;padding:2.4cqh 2cqh 1.6cqh}.vb div{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:.7cqh;font-size:1.5cqh;font-weight:600}
.vb b{font-weight:700;opacity:.85}.vb i{display:block;width:100%;background:rgba(255,255,255,.38);border-radius:99px 99px .6cqh .6cqh;transform-origin:bottom;animation:growY .9s cubic-bezier(.2,.9,.2,1) var(--d) both}.vb .hi i{background:var(--a);box-shadow:0 0 3cqh var(--a)}.vb .hi{color:var(--a)}
.hb{margin:3.5cqh 0;padding:2.6cqh;display:flex;flex-direction:column;gap:2.2cqh}.hb p{display:flex;justify-content:space-between;gap:3cqw;font-size:2.4cqh;font-weight:700}.hb span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hb i{display:block;height:1.3cqh;border-radius:99px;background:rgba(255,255,255,.38);margin-top:.9cqh;transform-origin:left;animation:growX .9s cubic-bezier(.2,.9,.2,1) var(--d) both}.hb .hi i{background:var(--a);box-shadow:0 0 2.4cqh var(--a)}.hb .hi p{color:var(--a)}
.rows{display:flex;flex-direction:column;gap:2cqh}.rows .glass{padding:2.4cqh 2.6cqh}.rows b{font-size:3.3cqh;font-weight:900;letter-spacing:-.02em;color:var(--a)}.rows p{font-size:2.1cqh;line-height:1.4;font-weight:500;margin-top:.5cqh}
.card .in{padding:6cqh 8cqw 4cqh;align-items:center;gap:2.4cqh}.card svg.c{width:auto;height:76cqh;border-radius:2.4cqh;box-shadow:0 0 0 1px rgba(255,255,255,.3),0 3cqh 8cqh rgba(0,0,0,.45);animation:pop .9s cubic-bezier(.2,1.3,.3,1) .3s both}
button{font:inherit;font-size:2.2cqh;font-weight:800;color:#111;background:#fff;border:0;border-radius:99px;padding:1.5cqh 3.4cqh;cursor:pointer;box-shadow:0 1.5cqh 4cqh rgba(0,0,0,.35)}
.cf{position:absolute;top:-4cqh;width:1.2cqh;height:2.2cqh;border-radius:.3cqh;z-index:4;pointer-events:none;animation:fall var(--t) cubic-bezier(.3,.2,.6,1) var(--d) both}
.on .r{animation:rise .8s cubic-bezier(.2,.9,.2,1) .35s both}.on .r:nth-child(2){animation-delay:.5s}.on .r:nth-child(3){animation-delay:.65s}.on .r:nth-child(4){animation-delay:.8s}.on .r:nth-child(5){animation-delay:.95s}.on .r:nth-child(6){animation-delay:1.1s}
.on .big.r,.on .pers.r{animation-name:slam}
@keyframes rise{from{opacity:0;transform:translateY(5cqh)}}@keyframes slam{from{opacity:0;transform:scale(1.7) rotate(-4deg);filter:blur(1.2cqh)}}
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
function confetti(s,k){[].forEach.call(s.querySelectorAll('.cf'),function(x){x.remove()});var R=rnd(k*977+5),c=['#FFE14D','#FF3D81','#61D1A9','#7CF5FF','#fff','#FF8A00'];for(var n=0;n<70;n++){var d=document.createElement('i');d.className='cf';d.style.cssText='left:'+R()*100+'%;background:'+c[n%c.length]+';--x:'+(R()*40-20)+'cqw;--rot:'+(R()*1400-700)+'deg;--t:'+(2.2+R()*2.4)+'s;--d:'+(.5+R()*1.2)+'s';s.appendChild(d)}}
function show(k,from,trans){S.forEach(function(s,j){s.classList.remove('out','tr0','tr1','tr2');s.classList.toggle('on',j==k)});if(trans&&from>=0&&from!=k){S[from].classList.add('out');S[k].classList.add('tr'+k%3)}}
function go(k){k=Math.max(0,Math.min(S.length-1,k));if(k==i)return;var from=i,s=S[k];i=k;clearTimeout(timer);show(k,from,auto);timer=setTimeout(function(){S.forEach(function(x){x.classList.remove('out')})},TR);
[].forEach.call(B.children,function(b,j){b.className='';void b.offsetWidth;b.className=j<i?'d':(j==i&&auto&&i>0&&i<S.length-1?'c':(j==i?'d':''))});
if(auto){var t0=performance.now()+450;counts(s,0);(function f(t){if(S[i]!==s)return;var p=(t-t0)/1300;counts(s,p);if(p<1)requestAnimationFrame(f)})(t0);if(party(s))confetti(s,k)}}
/* Frame-exact rendering for the video export: slide k at t ms into it, D its length, P the length of the one before. */
window.wrappedSlides=S.length;window.wrappedSeek=function(k,t,D,P){st.classList.add('cap');show(k,k-1,t<TR);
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
    slides = build_slides(S)
    card = card_svg(S).replace("<svg ", '<svg class="c" ', 1)
    slides.append(slide("", f'{card}<button id="save" type="button">Save card as PNG</button>', 0, S["accent"], "card"))
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{e(S["title"])}</title>'
            f'<style>{CSS}</style><body><div id="stage"><div id="bar"></div>{"".join(slides)}</div><script>{JS}</script></body></html>')


def checks(S):
    """One line per number with a command that reproduces it, so every figure can be checked before it is shared."""
    g, c, y = S.get("git"), S.get("claude"), S["year"]
    out = []
    if g:
        out += [f"commits            {g['total']:>7}   per repo: git log --no-merges --format='%an <%ae> %ad' --date=format:%Y | grep ' {y}$'   (then the author filter; bots dropped)",
                f"repositories       {g['repos']:>7}   " + ", ".join(f"{k} {v}" for k, v in g["by_repo"][:8]),
                f"days with a commit {g['active_days']:>7}   distinct author dates",
                f"longest streak     {g['longest_streak']:>7}   consecutive author dates",
                f"busiest month      {MONTHS[max(range(12), key=lambda i: g['months'][i])]:>9} {max(g['months'])}",
                f"busiest day        {g['top_day']['date']:>10} {g['top_day']['commits']}",
                f"with an AI agent   {g['with_agent']:>7}   author or Co-authored-by matches: " + (", ".join(f"{k} {v}" for k, v in g["agents"]) or "none")]
    if c:
        out += [f"Claude Code prompts{c['prompts']:>7}   user turns that are not tool results, main thread only, since {c['first']}",
                f"sessions           {c['sessions']:>7}   distinct session ids in {c['projects']} project folders",
                f"tool calls         {c['tool_calls']:>7}   " + ", ".join(f"{k} {v}" for k, v in c["top_tools"])]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repos", nargs="*"); ap.add_argument("--scan", action="append", default=[])
    ap.add_argument("--year", type=int, default=datetime.date.today().year)
    ap.add_argument("--list-authors", action="store_true"); ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--all-authors", action="store_true"); ap.add_argument("--include-agents", action="store_true")
    ap.add_argument("--name", default=""); ap.add_argument("--label", default=""); ap.add_argument("--title", default="")
    ap.add_argument("--shipped", action="append", default=[]); ap.add_argument("--hide-repo-names", action="store_true")
    ap.add_argument("--no-claude-history", action="store_true"); ap.add_argument("--claude-history", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--accent", default=""); ap.add_argument("--out", default="")
    a = ap.parse_args()
    if a.accent and not re.fullmatch(r"#[0-9a-fA-F]{6}", a.accent):
        sys.exit("wrapped: --accent must be a colour like #FFE14D")
    for pat in a.author:
        try: re.compile(pat)
        except re.error as err: sys.exit(f"wrapped: --author {pat!r} is not a valid regular expression ({err})")
    repos = find_repos(a.repos, a.scan)
    if a.list_authors:
        for repo in repos:
            cnt = collections.Counter(f"{c['name']} <{c['email']}>" for c in commits(repo, a.year))
            print(f"{os.path.basename(repo)} ({sum(cnt.values())} commits in {a.year}; you are: {git(repo, 'config', 'user.email').strip() or 'not set'})")
            for who, k in cnt.most_common(15):
                tag = " [bot, never counted]" if BOT.search(who.split(" <")[0]) else f" [agent: {agent_of(who)}]" if agent_of(who) else ""
                print(f"  {k:>6}  {who}{tag}")
        return
    rows, shallow = collect_git(repos, a.year, a.author, a.all_authors, a.include_agents)
    S = {"year": a.year, "title": a.title or f"My {a.year}, wrapped", "name": a.name, "label": a.label, "accent": a.accent,
         "subtitle": "Counted from what was actually committed and run, not from memory.",
         "shipped": [tuple((x.split("|", 1) + [""])[:2]) for x in a.shipped],
         "git": git_stats(rows, a.year, a.hide_repo_names),
         "claude": None if a.no_claude_history else claude_stats(a.claude_history, a.year)}
    if not S["git"] and not S["claude"]:
        sys.exit(f"wrapped: nothing to count for {a.year}. No commits matched the author filter in {len(repos)} repositories (run --list-authors to see who committed) and no Claude Code transcripts were found.")
    out = os.path.abspath(a.out or f"wrapped-{a.year}")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "wrapped.html"), "w", encoding="utf-8").write(render(S))
    open(os.path.join(out, "card.svg"), "w", encoding="utf-8").write(card_svg(S))
    json.dump(S, open(os.path.join(out, "stats.json"), "w", encoding="utf-8"), indent=1)
    print(f"Wrote {out}/wrapped.html, card.svg and stats.json\n\nCheck these numbers before sharing:")
    print("\n".join("  " + l for l in checks(S)))
    if shallow:
        print(f"\nWARNING: shallow clone, history is cut short, so the counts are too low: {', '.join(shallow)}. Run `git fetch --unshallow` there and rerun.")
    if S["git"] and not a.all_authors and not a.include_agents:
        print("\nNote: only commits whose author matches the filter were counted. If an agent commits under its own name in these repositories, rerun with --include-agents.")
    if S["git"] and not a.hide_repo_names:
        print("Note: repository names appear on the slides. Use --hide-repo-names if any of them is private or a client's.")


if __name__ == "__main__":
    main()
