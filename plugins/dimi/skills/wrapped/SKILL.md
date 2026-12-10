---
name: wrapped
description: Turn a year of work into a swipeable recap, in the style of a music-app year in review — full-screen slides and, on request, a vertical video of them (commits, busiest month and day, longest streak, where the time went, how much was written with an AI agent, time with Claude Code, what shipped) and a 1080x1920 share card, as one self-contained HTML file that opens offline. Every number is counted by a script from git history and the Claude Code transcripts on this machine, then checked before it is shared. Use at the end of a year, a quarter or a project, for a personal recap, a team retro or a post.
when_to_use: "Triggers: /dimi:wrapped, \"my year wrapped\", \"wrap up my year\", \"a year in review of what I built\", \"Claude Code wrapped\", \"recap of my commits this year\", \"make a share card of my year\", \"turn my wrapped into a video\", \"wrapped with Higgsfield backgrounds\", \"wrapped from my GitHub\"."
argument-hint: "[repo paths or --scan <folder> | --github [owner | owner/repo]] [--year YYYY] [--all-authors | --include-agents] [--hide-repo-names | --projects <file.json>] [--theme <file.json> | --design-system <path>] [--video] [--generated-backgrounds]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py *) Bash(node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js *) Bash(git *) Bash(gh api *) Bash(ffmpeg *) Bash(curl *)
---

# Wrapped: a year of work as a recap people tap through

A recap works when it is about the person and when it is true. This skill counts the year from what was committed and run, never from memory, and puts it on slides someone taps through in under a minute. The counting, the slides and the card are done by `${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py` (Python standard library; no network unless the author asks for `--github`); your part is choosing what to count, checking the numbers and adding the few lines only the author knows.

From `$ARGUMENTS`, the script takes repository paths, or `--scan <folder>` for every repository directly inside a folder, and `--year` (default: this year). With no path, the current repository is counted. `--github` counts repositories that are not cloned on this machine (next paragraph). `--video` and `--design-system <path>` are words for you, not flags of the script: take them out before running it (section 5 and "In the author's own design system").

## The recommended run

```
/dimi:wrapped --github --year <year> --video --generated-backgrounds
```

This is the full recap in one go: every repository of the signed-in GitHub account, the swipeable page, the share card, the vertical video, and generated moving backgrounds behind the slides. When someone asks how to run the skill, or runs it with no arguments and asks what is possible, show this line. Each part degrades on its own and you say which did:

| Part | Needs | Without it |
| --- | --- | --- |
| `--github` | `gh` installed and signed in | count local clones (paths or `--scan`) |
| `--video` | node with Playwright, ffmpeg | the page and the card only |
| `--generated-backgrounds` | a video generator connected, and the author's yes to the quoted cost | the built-in look, which costs nothing |

Typing the flag is not the yes to the cost: quote it and wait, every time.

With the flags combined, this order costs the least time and never pays for something that cannot be used:

1. The author list (section 1), and in the same step the preflight: `node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js --check`, whenever a video or generated backgrounds are asked for. If it says not ready, fix that or drop the part before going further.
2. The cost quote for the backgrounds (no generation yet).
3. One question to the author: everything in section 2, plus the quoted cost.
4. On their answers: generate the clips and build the page in parallel (the first build needs no clips), check the numbers, check the clips, rebuild with the clips, then the video and its contact sheet.

### When the repositories are not cloned here: `--github`

Local clones are the default and the better source: nothing leaves the machine, every branch that is checked out counts, and the hours are the author's own clock. When the author's work is spread over repositories they have not cloned (or they ask for "all my GitHub repos"), offer `--github` and use it only on a yes. It reads commit metadata through the GitHub CLI (`gh`) the author is already signed in to; no file contents, and nothing is cloned.

| Flag | Counts |
| --- | --- |
| `--github` | the signed-in account's own repositories, private ones included |
| `--github <owner>` | that user's or organisation's repositories that `gh` can see |
| `--github <owner>/<repo>` | one repository; repeat the flag for more, and mix freely with local paths |

Forks and repositories with no push since before the year are left out, and the script prints which were used. What changes, and what you say before sharing:

- Only each repository's default branch is read. Work on a branch that was never merged is not counted, and commits squashed on merge count once.
- GitHub reports times in UTC: days are UTC days (a late-evening commit can land on the next day), and the hour-based figures are dropped when every repository came from GitHub.
- "You" is the signed-in GitHub account (login, name, email, GitHub no-reply address) instead of a repository's git identity. `--author`, `--all-authors` and `--include-agents` work as usual.
- It needs `gh` installed and signed in, and one request per 100 commits: a large organisation takes a while. If `gh` is missing or signed out the script says so; fall back to local clones.

To check a figure in this mode, compare with `gh api "repos/<owner>/<repo>/commits?since=<year>-01-01T00:00:00Z&per_page=100"` rather than `git log`.

## 1. Decide what is counted

Run the author list first. It reads nothing but author names and counts:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py --list-authors <repos, --scan folder or --github ...> --year <year>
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
- How each project should appear. Show the table of counted repositories with their commits (from the author list, or `--print-projects`) and offer three answers per repository: its real name, a friendlier name ("Editude" for `uni-tracker-app`), or hidden (it shows as "Project 2"). Two repositories given the same name are counted as one project.
- Two to four things that shipped this year, each with one plain line, in the author's words. Never write these from repository names or commit messages. State the budget when you ask: a title of 22 characters at most, a line of 40 to 60, four entries at most. The script warns when a line will wrap.
- Whether to include Claude Code usage. It is read from the transcripts on this machine (structure only: turn types, timestamps, tool names; no prompt or file content reaches the output). The default is to include it: if the answer does not mention it, include it and say so in the hand-over. `--no-claude-history` leaves it out.

Write the naming answers to `wrapped-projects.json` beside the output, before the first build, and pass it as `--projects`. The author never edits this file; you do, and every rebuild reads it, so a name is never changed in the page by hand:

```json
{
  "uni-tracker-app": { "name": "Editude", "description": "Platform that helps students apply to UK universities" },
  "acme/internal-tool": { "hide": true }
}
```

Keys are repository names as the author list prints them (`owner/name` for one from GitHub also works). `description` is the project's shipped line: with no `--shipped` given, the described projects fill the shipped slide, most commits first, four at most. Use `--shipped "Title|Line"` for something that is not a repository. The script warns about a key that matched nothing, and lists the names that still appear as they are.

In a client repository, default to `--hide-repo-names` (every name becomes "Project N", whatever the file says) and read the client profile, when there is one, before anything is shared.

## 3. Build

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py <repos> --year <year> <filter> --name "<name>" --label "<label>" --projects <folder>/wrapped-projects.json --out <folder outside any public repository>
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

### Generated moving backgrounds (opt-in, `--generated-backgrounds`, "with Higgsfield backgrounds")

Off unless the author asks for it, and only when a video generator is connected as a tool in this session (Higgsfield's connector is the one this was built against; any generator that returns a short vertical clip works). It costs the author credits on their own account, so nothing is generated before they have seen the price and said yes. Without a connected generator, say so and build the normal look.

The split is fixed: the generator draws the moving shapes, the script draws every word and number. A video model asked to write slide text gets the big number right and misspells the sentence under it, and nobody finds that until it is posted. So never ask it for text, and never put a number, a name or a repository into a prompt: the prompts below carry colours and shapes only.

1. Get the prompts, one per palette of the theme in use: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py --background-prompts [--theme <file.json>]`. Each entry has the prompt, the file name to save the clip under (`palette-1.mp4`, ...) and the settings (9:16, 5 seconds, no audio). Slides take palettes in order and repeat, so a theme with three palettes needs three clips however many slides there are; the card uses `card_palette`.
2. Ask the generator's cost tool for a quote, if it has one, and tell the author the total and the model before spending. If they named no model, take the cheapest one that does text-to-video at 720p: the clip sits tinted behind the text, so resolution above that buys nothing. Do not quote every model in the list to find it: on Higgsfield start with Seedance 2.0 Mini, which was 5 credits for a five-second 720p clip when this was written, and quote that one to confirm, since prices and plans change. If the account shows a free or trial allowance that covers the clips, say so instead of a credit figure.
3. Generate the clips, wait for them, and download each to one folder under its file name. If the download host is blocked, say which host and stop there; do not look for the files elsewhere.
4. Look at every clip before using it: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py --check-clips <folder>` writes one strip of four frames per clip to `<folder>/check/` (it needs ffmpeg, which the preflight has already confirmed). Read each strip: stray letters, digits, a logo or a watermark, or bars down the sides or across the top, means the clip is not used. Both happened in the trials: a colour code written in a prompt came back printed on the picture, which is why the script's prompts name colours in words and you do not add codes to them. Say what was found and ask before paying for another; a palette with no clip keeps the built-in look, which is a fine outcome.
5. Rebuild with the folder: add `--backgrounds <folder>` to the same `wrapped.py` command. The script copies the clips to `<out>/backgrounds/`, plays each behind the slides of its palette and tints it with the slide's ground colour so text stays readable (`--background-dim 0-90`, default 55; raise it when a clip is busy behind text). Tell the author the page is no longer a single file: `wrapped.html` needs the `backgrounds` folder beside it. The share card stays a still image.
6. The video export picks the clips up by itself and plays each forward then backward, so a five-second clip never jumps.

In the hand-over, say which slides have a generated background, which model made them and what it cost.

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

It writes `wrapped.mp4` beside the page: 1080x1920, H.264, 30 frames a second, no sound, every slide in order with its transition (a circle opening, a slide up, a diagonal wipe), the entrances, the count-ups and the growing bars, then the card. Each frame is rendered at its exact time, so nothing stutters. Expect one to five minutes at full size on a laptop, less for a draft; the script prints the frame count as it starts, progress as it goes and the time it took, so quote its own figures and do not tell the author to wait longer than that. `--seconds <n>` sets how long each slide stays (default 4.5; the cover is shorter and the card longer), `--width 720` or `--width 540` renders a quicker draft to check the pacing (share the 1080 one), and `--fps`, `--workers` and `--out` do what they say.

It needs node with Playwright and its Chromium, and ffmpeg. `node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js --check` says which is missing and how to get it, and belongs at the start of the run, before any clip is paid for. Playwright is looked for beside the script and in the folder the command is run from, so install it there (`npm i playwright && npx playwright install chromium`). For ffmpeg the quick way is `npm i ffmpeg-static` in that same folder: a ready-made binary the script finds by itself. A package manager works too but can spend a long time compiling, so do not start one without saying so. `FFMPEG_PATH` and `CHROME_PATH` point at binaries elsewhere. If a part cannot be installed, pass that on and offer the fallback (open the page and record the screen).

To check the result, `node ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped-video.js <folder>/wrapped.html --contact-sheet` writes `contact-sheet.png`: one frame per slide, taken after everything on it has settled. Read every word and number on it before handing over. Frames pulled from the video at fixed times land on transitions and prove nothing. Music is the author's to add in the app they post from; never add a track.

## 6. Hand over

- Open `wrapped.html` (or give its path) and name the three numbers that stand out, with no adjectives.
- For a slide deck or a PDF, print the page from the browser: each slide prints as one page. For a video, section 5.
- Say where the folder is and that `stats.json` holds project names as shown on the slides and counts, and that `wrapped-projects.json` holds the real repository names, so it is the author's call whether it is committed anywhere.

## Not this skill

A report on a ticket, a release or a codebase is `/dimi:report`. A dashboard inside a product is `/dimi:build-report`. A customer-facing recap built from product data needs that data's owner and its own review; this script reads git and local transcripts only.
