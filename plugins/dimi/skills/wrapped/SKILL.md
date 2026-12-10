---
name: wrapped
description: Turn a year of work into a swipeable recap, in the style of a music-app year in review — full-screen slides and, on request, a vertical video of them (commits, busiest month and day, longest streak, where the time went, how much was written with an AI agent, time with Claude Code, what shipped) and a 1080x1920 share card, as one self-contained HTML file that opens offline. Every number is counted by a script from git history and the Claude Code transcripts on this machine, then checked before it is shared. Use at the end of a year, a quarter or a project, for a personal recap, a team retro or a post.
when_to_use: "Triggers: /dimi:wrapped, \"my year wrapped\", \"wrap up my year\", \"a year in review of what I built\", \"Claude Code wrapped\", \"recap of my commits this year\", \"make a share card of my year\", \"turn my wrapped into a video\"."
argument-hint: "[repo paths or --scan <folder>] [--year YYYY] [--all-authors | --include-agents] [--hide-repo-names] [--theme <file.json> | --design-system <path>] [--video]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py *) Bash(node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js *) Bash(git *)
---

# Wrapped: a year of work as a recap people tap through

A recap works when it is about the person and when it is true. This skill counts the year from what was committed and run, never from memory, and puts it on slides someone taps through in under a minute. The counting, the slides and the card are done by `${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py` (Python standard library, no network); your part is choosing what to count, checking the numbers and adding the few lines only the author knows.

From `$ARGUMENTS`, the script takes repository paths, or `--scan <folder>` for every repository directly inside a folder, and `--year` (default: this year). With no path, the current repository is counted. `--video` and `--design-system <path>` are words for you, not flags of the script: take them out before running it (section 5 and "In the author's own design system").

## 1. Decide what is counted

Run the author list first. It reads nothing but author names and counts:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py --list-authors <repos or --scan folder> --year <year>
```

Then pick the filter from what it shows, and say which one you picked:

| The list shows | Use |
| --- | --- |
| Only the author and agents committing for them (solo repositories) | `--all-authors` |
| The author, plus an agent that commits under its own name on their behalf | `--include-agents` (the author's commits and every agent-authored commit) |
| Teammates too | the default (git `user.email` and `user.name` of each repository), or `--author <regex>` once per identity the author uses (work and personal emails) |

The list's `you are:` line is the git identity set in that repository. When it is an agent's address (a cloud session often commits as the agent), the default filter would count the agent and not the author: use one of the first two rows, or `--author` with the author's own identities.

If the list shows two names that may be the same person, or agent commits in a shared repository that may belong to someone else, ask once (AskUserQuestion) rather than guess. Bots are never counted.

A shallow clone cuts history short and the script warns about it: fetch the full history before trusting the count.

## 2. Ask for what a script cannot know

One question, all at once, each optional:

- The name and one-line label for the card (`--name`, `--label`).
- Two to four things that shipped this year, each with one plain line (`--shipped "Title|What it is"`, repeated). Use the author's words. Never write these from repository names or commit messages.
- Whether any repository name must stay off the slides: private, a client's, unreleased (`--hide-repo-names` replaces them with "Project 1", "Project 2").
- Whether to include Claude Code usage. It is read from the transcripts on this machine (structure only: turn types, timestamps, tool names; no prompt or file content reaches the output). `--no-claude-history` leaves it out.

In a client repository, default to `--hide-repo-names` and read the client profile, when there is one, before anything is shared.

## 3. Build

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py <repos> --year <year> <filter> --name "<name>" --label "<label>" --shipped "<Title>|<line>" --out <folder outside any public repository>
```

It writes `wrapped.html` (the slides and the card, tap or arrow keys to move, a button that saves the card as a PNG), `card.svg` and `stats.json`. Slides with nothing behind them are left out, so a run without Claude Code transcripts or with one repository simply has fewer slides.

The look is the script's job, not yours: a colour palette per slide with slow-moving shapes, glass panels, sparkles kept to the margins, numbers that count up, bars that grow, a different transition from slide to slide, stories-style auto-advance (hold to pause, tap the left third to go back), a closing label for the year and confetti on it and on the card. It honours reduced-motion and prints one slide per page. Do not restyle the HTML by hand; `--accent <#hex>` sets one highlight colour for every slide and `--title` replaces "My <year>, wrapped".

### In the author's own design system

The default look stays unless the author asks for theirs ("in my brand", "use our design system", a path to tokens, `--theme`, `--design-system`). Then the look comes from a theme file, never from edits to the page:

1. Find the source they mean: a tokens file (CSS custom properties, a Tailwind config, a tokens JSON), a design-system document, or the client profile's brand source. Read it; do not infer a brand from a logo or a product name.
2. Write `wrapped-theme.json` next to the output from it, following [references/theme.md](references/theme.md): the palettes (ground, text, the one accent, optional shape colours), the fonts (an installed family, or a font file to embed), which effects are on, the panel fill and corner, label case, transitions. Map only what the source states. What it is silent on keeps the default, and what it forbids (gradients, glow, motion, all capitals) is switched off. [references/theme-example.json](references/theme-example.json) is a flat, quiet theme to start from.
3. Build with `--theme wrapped-theme.json`. The script refuses a theme with an unknown key, a bad colour or a missing font file and names the fix.
4. Check the text against its ground on every palette (the accent on the ground too) before showing it, and say which tokens you used and which defaults you kept.

The video and the card follow the theme with nothing more to do.

The closing label ("The weekend builder", "The night owl", "The early bird", "The streak keeper", "The steady hand") is picked by a fixed rule from the weekday and hour counts, and the slide states the number behind it. If the commits were made on a machine in another timezone (a cloud session commits in UTC), the hour-based labels are wrong for the person: say so, and offer to rebuild from a local clone.

## 4. Check every number

A wrong number on a slide someone shares is worse than a missing slide. The script prints one line per figure on the slides with how it was counted, the closing label and its rule included. Before handing over:

1. Re-count at least the total and the busiest month independently with `git log` on one repository, and compare.
2. Read the caveats aloud to the author, in plain words: dates are the commit author dates in the timezone each commit was made in; merges and bots are out; "written with an AI agent" is the commit author or a `Co-authored-by` line naming one, so agent work committed under the author's own name with no trailer is not counted; Claude Code numbers cover only the transcripts still on disk (the slide says since when), so they are a floor.
3. Check that no slide shows a name that should not leave the machine.
4. If the script warns that most commits carry a UTC offset, the hours are a server's clock, not the author's. Rebuild with `--no-hours`, which drops the busiest hour and keeps the closing label off the hour rules, unless the author says they work in UTC.

Never adjust a number by hand in the HTML. If one is wrong, fix the filter and rebuild.

## 5. The video, when asked for (`--video`, "as a video", "for a reel")

Only after the numbers are checked, because a video cannot be corrected by hand:

```bash
node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js <folder>/wrapped.html
```

It writes `wrapped.mp4` beside the page: 1080x1920, H.264, 30 frames a second, no sound, every slide in order with its transition (a circle opening, a slide up, a diagonal wipe), the entrances, the count-ups and the growing bars, then the card. Each frame is rendered at its exact time, so nothing stutters, and that is why it takes minutes, not seconds: say so before starting it, and run it in the background. `--seconds <n>` sets how long each slide stays (default 4.5; the cover is shorter and the card longer), `--width 720` or `--width 540` renders a quicker draft to check the pacing (share the 1080 one; even a draft takes a few minutes, so it also runs in the background), and `--fps`, `--workers` and `--out` do what they say. On a machine without a graphics card expect ten minutes or more at full size.

It needs node with Playwright and its Chromium, and `ffmpeg`; set `CHROME_PATH` to use another Chrome or Chromium binary. When one is missing it says which and writes nothing: pass that on, and offer the fallback (open the page and record the screen). Watch the video once, or read back three frames from it, before handing it over. Music is the author's to add in the app they post from; never add a track.

## 6. Hand over

- Open `wrapped.html` (or give its path) and name the three numbers that stand out, with no adjectives.
- For a slide deck or a PDF, print the page from the browser: each slide prints as one page. For a video, section 5.
- Say where the folder is and that `stats.json` holds repository names (or "Project 1", "Project 2" with `--hide-repo-names`) and counts, so it is the author's call whether it is committed anywhere.

## Not this skill

A report on a ticket, a release or a codebase is `/dimi:report`. A dashboard inside a product is `/dimi:build-report`. A customer-facing recap built from product data needs that data's owner and its own review; this script reads git and local transcripts only.
