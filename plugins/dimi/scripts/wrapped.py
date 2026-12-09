#!/usr/bin/env python3
"""A year of work, counted and turned into a swipeable recap: one self-contained HTML file with
full-screen slides and a 1080x1920 share card, plus the numbers behind it as JSON.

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
def n(x): return f"{x:,}"
def e(x): return html.escape(str(x))
def nice(d): x = datetime.date.fromisoformat(d); return f"{x.day} {MONTHS[x.month - 1]}"
def hour_label(h): return f"{h:02d}:00"


def vbars(vals, labels, hi):
    m = max(vals) or 1
    return '<div class="vb">' + "".join(
        f'<div class="{"hi" if i == hi else ""}"><b>{v}</b><i style="height:{max(2, round(100 * v / m))}%"></i><span>{l}</span></div>'
        for i, (v, l) in enumerate(zip(vals, labels))) + "</div>"


def hbars(rows):
    m = rows[0][1] or 1
    return '<div class="hb">' + "".join(
        f'<div class="{"hi" if i == 0 else ""}"><p><span>{e(k)}</span><b>{n(v)}</b></p><i style="width:{max(2, round(100 * v / m))}%"></i></div>'
        for i, (k, v) in enumerate(rows)) + "</div>"


def slide(kicker, body, cls=""):
    return f'<section class="s {cls}"><div class="k">{e(kicker)}</div>{body}</section>'


def build_slides(S):
    g, c, year = S.get("git"), S.get("claude"), S["year"]
    out = [f'<section class="s cover"><div class="rule"></div><h1>{e(S["title"])}</h1><p class="sub">{e(S["subtitle"])}</p></section>']
    if g:
        bm = max(range(12), key=lambda i: g["months"][i]); bd = max(range(7), key=lambda i: g["weekdays"][i]); bh = max(range(24), key=lambda i: g["hours"][i])
        out.append(slide("The year in one number", f'<div class="big">{n(g["total"])}</div><h2>commits across {n(g["repos"])} {"repository" if g["repos"] == 1 else "repositories"}, on {g["active_days"]} different days.</h2><p class="note">Counted from {nice(g["first"])} to {nice(g["last"])} {year}. Merge commits and bots are left out.</p>'))
        out.append(slide("Busiest month", f'<h2><em>{MONTHS[bm]}</em>, with {n(g["months"][bm])} commits.</h2>{vbars(g["months"], [m[0] for m in MONTHS], bm)}<p class="note">The busiest single day was {nice(g["top_day"]["date"])}, with {g["top_day"]["commits"]} commits.</p>'))
        weekend = round(100 * (g["weekdays"][5] + g["weekdays"][6]) / g["total"])
        out.append(slide("The day it happens", f'<h2><em>{DAYS[bd]}</em>, with {n(g["weekdays"][bd])} commits.</h2>{vbars(g["weekdays"], [d[:3] for d in DAYS], bd)}<p class="note">Saturdays and Sundays together hold {weekend}% of the year. The busiest hour starts at {hour_label(bh)}.</p>'))
        if g["longest_streak"] > 1:
            out.append(slide("Longest streak", f'<div class="big">{g["longest_streak"]}</div><h2>days in a row with at least one commit.</h2>'))
        if g["repos"] > 1:
            out.append(slide("Where the time went", f'<h2>Most of it went into <em>{e(g["by_repo"][0][0])}</em>.</h2>{hbars(g["by_repo"][:6])}'))
        if g["with_agent"]:
            pct = round(100 * g["with_agent"] / g["total"]); a = g["agents"][0][0]
            rest = "" if len(g["agents"]) == 1 else " " + ", ".join(f"{e(k)} {n(v)}" for k, v in g["agents"][:4]) + "."
            out.append(slide("Who wrote them", f'<div class="big">{pct}%</div><h2>of the commits were written with an AI agent ({n(g["with_agent"])} of {n(g["total"])}), most of them with {e(a)}.</h2><p class="note">Counted from the commit author and the Co-authored-by line.{rest}</p>', "alt"))
    if c:
        bh = max(range(24), key=lambda i: c["hours"][i])
        out.append(slide("Time with Claude Code", f'<div class="big">{n(c["prompts"])}</div><h2>{"prompt" if c["prompts"] == 1 else "prompts"} across {n(c["sessions"])} {"session" if c["sessions"] == 1 else "sessions"} in {n(c["projects"])} {"project" if c["projects"] == 1 else "projects"}.</h2><p class="note">From the transcripts kept on this machine, which start on {nice(c["first"])}. Older ones may have been cleaned up, so the real number is at least this.</p>', "alt"))
        if c["top_tools"]:
            out.append(slide("What Claude did most", f'<h2>{n(c["tool_calls"])} tool calls, led by <em>{e(c["top_tools"][0][0])}</em>.</h2>{hbars(c["top_tools"])}<p class="note">Most prompts were sent in the hour from {hour_label(bh)}.</p>'))
    if S["shipped"]:
        out.append(slide("What came out of it", '<div class="rows">' + "".join(f"<div><b>{e(a)}</b><p>{e(b)}</p></div>" for a, b in S["shipped"]) + "</div>"))
    return out


def card_svg(S):
    g, c = S.get("git"), S.get("claude"); A = S["accent"]
    cells = []
    if g:
        cells += [(n(g["total"]), "commits"), (n(g["repos"]), "repositories"), (n(g["active_days"]), "days with a commit")]
        if g["with_agent"]:
            cells.append((f'{round(100 * g["with_agent"] / g["total"])}%', "written with an AI agent"))
    if c:
        cells += [(n(c["prompts"]), "prompts to Claude Code"), (n(c["sessions"]), "sessions")]
    cells = cells[:6]
    lines = []
    if g:
        lines += [("Busiest month", MONTHS[max(range(12), key=lambda i: g["months"][i])]), ("Busiest day of the week", DAYS[max(range(7), key=lambda i: g["weekdays"][i])])]
        if g["longest_streak"] > 1: lines.append(("Longest streak", f'{g["longest_streak"]} days'))
        if g["repos"] > 1: lines.append(("Most worked on", g["by_repo"][0][0]))
    if c and c["top_tools"]:
        lines.append(("Most used tool", c["top_tools"][0][0]))
    F = "font-family=\"system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920" {F}><rect width="1080" height="1920" fill="#12262F"/>',
         f'<rect x="80" y="150" width="120" height="8" rx="4" fill="{A}"/>',
         f'<text x="80" y="290" font-size="92" font-weight="700" fill="#fff">{e(S["title"])}</text>']
    for i, (big, small) in enumerate(cells):
        x, y = 80 + (i % 2) * 480, 520 + (i // 2) * 250
        p.append(f'<text x="{x}" y="{y}" font-size="112" font-weight="700" fill="{A if i == 0 else "#fff"}">{e(big)}</text><text x="{x}" y="{y + 56}" font-size="32" fill="#B8C4C9">{e(small)}</text>')
    y = 520 + ((len(cells) + 1) // 2) * 250 - 60
    for k, v in lines[:5]:
        p.append(f'<line x1="80" x2="1000" y1="{y}" y2="{y}" stroke="#fff" stroke-opacity=".2"/><text x="80" y="{y + 62}" font-size="34" fill="#B8C4C9">{e(k)}</text><text x="1000" y="{y + 62}" font-size="34" font-weight="600" fill="#fff" text-anchor="end">{e(str(v)[:28])}</text>')
        y += 100
    who = " · ".join(x for x in (S["name"], S["label"]) if x)
    p.append(f'<text x="80" y="1820" font-size="32" fill="#fff">{e(who)}</text></svg>')
    return "".join(p)


CSS = """*{box-sizing:border-box;margin:0}html,body{height:100%;background:#0B161B;color:#fff;font-family:system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
#stage{position:relative;height:100%;aspect-ratio:9/16;max-width:100vw;margin:0 auto;overflow:hidden;container-type:size;user-select:none}
.s{position:absolute;inset:0;padding:11cqh 8cqw 9cqh;display:none;flex-direction:column;background:#12262F}.s.on{display:flex}
.s.alt{background:#1E3A4A}.cover,.card{justify-content:center}
#bar{position:absolute;top:2.2cqh;left:4cqw;right:4cqw;display:flex;gap:1cqw;z-index:2}#bar i{flex:1;height:.45cqh;border-radius:9px;background:rgba(255,255,255,.25)}#bar i.d{background:#fff}
.k{font-size:2.3cqh;color:#B8C4C9;margin-bottom:3.5cqh}
h1{font-size:7.5cqh;line-height:1.05;font-weight:700;letter-spacing:-.02em}.sub{font-size:2.7cqh;line-height:1.4;color:#B8C4C9;margin-top:3cqh}
.rule{width:14cqw;height:.7cqh;border-radius:9px;background:var(--a);margin-bottom:4cqh}
h2{font-size:3.7cqh;line-height:1.22;font-weight:600}h2 em{font-style:normal;color:var(--a)}
.big{font-size:15cqh;line-height:1;font-weight:700;letter-spacing:-.04em;color:var(--a);margin-bottom:2.5cqh}
.note{font-size:2.1cqh;line-height:1.45;color:#B8C4C9;margin-top:auto}
.vb{display:flex;align-items:flex-end;gap:1.2cqw;height:34cqh;margin-top:5cqh}.vb div{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:.8cqh;font-size:1.6cqh;color:#B8C4C9}
.vb b{font-weight:500}.vb i{display:block;width:100%;background:rgba(255,255,255,.22);border-radius:.6cqh .6cqh 0 0}.vb .hi i{background:var(--a)}.vb .hi{color:var(--a)}
.hb{margin-top:4.5cqh;display:flex;flex-direction:column;gap:2.6cqh}.hb p{display:flex;justify-content:space-between;gap:3cqw;font-size:2.5cqh}.hb span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hb i{display:block;height:1.3cqh;border-radius:9px;background:rgba(255,255,255,.22);margin-top:.9cqh}.hb .hi i{background:var(--a)}.hb .hi p{color:var(--a)}
.rows{display:flex;flex-direction:column;gap:3.5cqh}.rows b{font-size:3.4cqh;color:var(--a)}.rows p{font-size:2.3cqh;line-height:1.4;color:#B8C4C9;margin-top:.6cqh}
.card{padding:6cqh 10cqw;align-items:center;gap:2.5cqh}.card svg{width:auto;height:74cqh;border-radius:1.5cqh;box-shadow:0 0 0 1px rgba(255,255,255,.15)}
button{font:inherit;font-size:2.3cqh;font-weight:600;color:#12262F;background:var(--a);border:0;border-radius:99px;padding:1.4cqh 3.2cqh;cursor:pointer}
@media print{html,body{height:auto}#stage{aspect-ratio:auto;height:auto}#bar,button{display:none}.s{display:flex!important;position:relative;height:100vh;page-break-after:always}}"""

JS = """var S=[].slice.call(document.querySelectorAll('.s')),B=document.getElementById('bar'),i=0;
S.forEach(function(){B.appendChild(document.createElement('i'))});
function go(k){i=Math.max(0,Math.min(S.length-1,k));S.forEach(function(s,j){s.classList.toggle('on',j==i)});[].forEach.call(B.children,function(b,j){b.classList.toggle('d',j<=i)})}
document.getElementById('stage').addEventListener('click',function(e){if(e.target.closest('button'))return;var r=this.getBoundingClientRect();go(i+((e.clientX-r.left)<r.width*.3?-1:1))});
addEventListener('keydown',function(e){if(e.key=='ArrowRight'||e.key==' ')go(i+1);if(e.key=='ArrowLeft')go(i-1)});
document.getElementById('save').addEventListener('click',function(){var svg=document.querySelector('.card svg'),x=new XMLSerializer().serializeToString(svg),im=new Image();
im.onload=function(){var c=document.createElement('canvas');c.width=1080;c.height=1920;c.getContext('2d').drawImage(im,0,0,1080,1920);var a=document.createElement('a');a.download='wrapped-card.png';a.href=c.toDataURL('image/png');a.click()};
im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(x)});go(0);"""


def render(S):
    slides = build_slides(S)
    slides.append(f'<section class="s card">{card_svg(S)}<button id="save" type="button">Save card as PNG</button></section>')
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(S["title"])}</title>'
            f'<style>:root{{--a:{S["accent"]}}}{CSS}</style><body><div id="stage"><div id="bar"></div>{"".join(slides)}</div><script>{JS}</script></body></html>')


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
    ap.add_argument("--accent", default="#61D1A9"); ap.add_argument("--out", default="")
    a = ap.parse_args()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", a.accent):
        sys.exit("wrapped: --accent must be a colour like #61D1A9")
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
