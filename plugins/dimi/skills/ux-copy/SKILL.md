---
name: ux-copy
description: "Write or review the words in an interface: button and link labels, form labels and hints, validation and error messages, empty states, confirmation and destructive dialogs, toasts and banners, loading text, onboarding, permission prompts and the text around AI features. Works in the product's own vocabulary and message catalogue, keeps one term per concept, writes for translation and for screen readers, and returns the strings ready to paste with the reason for each change. Use when naming a button, wording an error or a dialog, filling an empty state, or checking the copy of a screen or a diff."
when_to_use: "Triggers: /dimi:ux-copy, \"what should this button say\", \"write the error message\", \"review the copy\", \"wording for this dialog\", \"empty state text\", \"microcopy\", \"UX writing\", \"is this message clear\", \"rewrite these strings\". For PR descriptions, release notes and reports the prose rules apply instead; for public product documentation use release-notes."
argument-hint: "[screen, component, catalogue file or the text itself; --review to judge without rewriting]"
allowed-tools: Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/*) Bash(grep *)
---

# UX copy

Interface text is read in a hurry by someone trying to do something else. It works when the person knows what happened, what they can do next and what a control will do before they press it. This skill writes and reviews that text: in the product's words, one term per concept, short enough to scan, and able to survive translation and a screen reader.

It covers the words on the screen. Whether an error state exists at all belongs to `ui-states-review`; the layout the words sit in to `ui-design`; text alternatives as a conformance matter to `accessibility-audit`.

## 0. What the product already says

!`bash ${CLAUDE_PLUGIN_ROOT}/scripts/state/ui-surface.sh`

Before writing a word, read:

- **The message catalogue** for the default language, or the strings in neighbouring components where there is none. The product's existing wording is the style guide: its capitalisation, its person, its names for things.
- **Any glossary, voice or content guide** listed above, and `.claude/fde-client-profile.md` if present (languages, regulated wording, terms the client requires or forbids).
- **The screen itself**, running if possible. Text is judged where it appears: beside which control, after which action, at what width.

Then record the conventions the product already follows, in five lines: sentence or title case; how the user is addressed; contractions or not; full stops on single sentences or not; the names of the product's main objects. Where the product is inconsistent, pick the majority form and say so. Follow these over any default below.

**Where strings live.** In a repo with a message catalogue, new text goes in the catalogue under a key named for its purpose (`orders.empty.title`), with a note for translators where the meaning is not obvious, never as a literal in a component. A literal string in a component of such a repo is a finding.

## 1. Rules that hold everywhere

- **Say the thing.** Lead with the word that carries the meaning; people read the first two words of a line and decide. Cut every word the sentence survives without.
- **The user's words.** Name things as the person using the product names them, not as the code or the team does. No internal identifiers, status enums or error codes as the message.
- **One term per concept.** If it is a "workspace" on one screen it is a workspace everywhere; do not alternate with "project" or "space" for variety. The same action has the same verb on the button, in the dialog title and in the confirmation.
- **Plain and direct.** Present tense, active voice, the person addressed as "you". Short common words. No idiom, no humour where something went wrong, no exclamation marks except for real good news.
- **Sentence case** unless the product does otherwise. Capitals only for proper names and for the product's own named features.
- **Specific over polite.** "Enter a date after 1 March" helps; "Please enter a valid date" does not. Drop "please", "sorry", "simply", "just", "successfully", "valid" and "invalid" unless the product's guide asks for them.
- **No blame.** Describe the situation and the way out, not what the person did wrong.
- **Numbers** as numerals; dates, times, currency and units formatted by the locale library, never assembled by hand.
- **Read it aloud.** If it sounds like a form letter or a machine, rewrite it.

## 2. By element

The patterns with examples are in [patterns.md](references/patterns.md). The short form:

| Element | Rule |
| --- | --- |
| **Button** | A verb, or verb and object, that names the result: "Save changes", "Delete project". Never "OK", "Yes" or "Submit" where the action has a name. One or two words where the product allows. |
| **Link** | Makes sense read alone, out of its sentence: the destination or the action, never "click here" or "learn more" by itself. Two links with the same text go to the same place. |
| **Form label** | A short noun phrase, visible, outside the field. No colon unless the product uses one. A question where the answer is a choice. |
| **Hint** | One short sentence under the label for format or reason: the example, the unit, why it is asked. Never in the placeholder. |
| **Validation message** | What is needed, in the terms of that field: "Enter your email address", "Start date must be before the end date". The same words beside the field and in any summary. |
| **Error message** | What happened, why if it is known and useful, and what to do now. If the cause is unknown, say so and give the next step; never invent a cause. |
| **Empty state** | Which kind is it: nothing yet, nothing matches, or could not load. Say which, then give the one next action. |
| **Confirmation dialog** | The title asks the question with the object's name: "Delete 'Q3 forecast'?". The body states the consequence and whether it can be undone. The buttons repeat the verb: "Delete", "Cancel". |
| **Success message** | What was done, to what: "Invoice sent to 3 recipients". Only when the result is not already visible. |
| **Toast or banner** | One or two short lines. Nothing the person must act on or read later goes in a message that disappears. |
| **Loading text** | Only for waits long enough to wonder; then name the work: "Importing 2,400 rows". |
| **Permission denied** | What the person cannot do, and who can grant it or what to do instead. Not a validation error. |
| **Tooltip** | Supplementary only. Nothing required to complete the task lives in a tooltip. |

## 3. Messages by cause

An error message is only as good as the distinction behind it. Before wording one, establish which case it is, from the code that raises it:

- **The person can fix it** (validation, a conflict, a missing choice): say what is needed, beside the control.
- **The person cannot fix it, and retrying may work** (network, timeout, a busy service): say it did not go through, that their input is kept, and offer the retry.
- **The person cannot fix it, and retrying will not work** (no permission, a deleted record, a limit reached): say what is so and what the alternative is. No retry button.
- **Unknown**: say that something went wrong on the product's side, what state their work is in, and how to get help, with a reference they can quote if support needs one.

One message serving several of these cases is a finding: it will be wrong for most of them.

## 4. Text around AI features

Where a model generates content, takes actions or answers questions:

- **Say that it is generated**, where the content appears, in plain words. Never present generated text as written by a person.
- **Set expectations before use:** what the feature can do, and that its output can be wrong and should be checked where it matters.
- **Name the work while waiting:** "Summarising 12 documents", not "Thinking…".
- **Uncertainty is stated once, plainly,** and only where the product has a real signal. No invented confidence figures.
- **Before an action on the person's behalf,** the prompt states exactly what will happen, to what, and whether it can be undone; the button repeats the verb.
- **When output is blocked or fails,** say what could not be done and what to try, without blaming the person or the model.
- **Sources are named** where the answer rests on them, and "no sources found" is different from "could not search".
- **No personality the product has not decided to have.** The assistant does not claim feelings, apologise at length or speak about itself more than the task needs.

## 5. For translation and for screen readers

- **No sentence built from pieces.** Never concatenate fragments or insert a word into a fixed sentence; word order and agreement differ by language. Use one message with named placeholders.
- **Plurals and counts** go through the message format's plural rules, never "item(s)" or an `if count === 1`.
- **Leave room.** Short English strings grow most in translation; a one-word button can double or triple in length. Do not design the label to the pixel.
- **No meaning from position, colour or shape alone:** not "the button on the right" or "the red field". Name the control.
- **Every control has a name.** An icon-only button has an accessible name that says what it does. Where a visible label exists, the accessible name starts with the same words.
- **Images:** a text alternative that gives the information the image gives in that place; an empty alternative when it is decoration; the destination or action when the image is a link or a button.
- **Abbreviations and symbols** are spelt out where a screen reader or a translator would stumble. Emoji never carry the meaning.

## 6. Review mode

With `--review`, or when the input is a diff or a screen, judge before rewriting. For a diff, build it first (the session's scratchpad path in the second argument if it gives one, else `''`):

```bash
bash ${CLAUDE_PLUGIN_ROOT}/scripts/review.sh build ux-copy '' '${user_config.default_branch}' '${user_config.demo_marker}' '${user_config.demo_branch}' '${user_config.ticket_regex}' '${user_config.local_checks}'
```

It prints the Review context (`Top`, `Out`, `Diff`, `Base`, `Head`, options); write those values literally into later commands. Then:

1. Collect every user-facing string the change adds or alters, with its key and where it appears.
2. Check each against §1–§5 and the product's conventions from §0.
3. Check the set: one term per concept, the same verb through a flow, consistent case and punctuation, every cause in §3 with its own message.

```bash
grep -nE '^\+.*(Something went wrong|An error occurred|Oops|Uh-oh|Whoops)' <Diff>          # a message with no content
grep -nE '^\+.*([Ii]nvalid|[Pp]lease |[Ss]orry|[Ss]uccessfully|[Ss]imply )' <Diff>          # words that add nothing
grep -nE '^\+.*>(OK|Ok|Yes|No|Submit|Click here|Learn more|Read more)<' <Diff>             # labels that do not name the action
grep -nE '^\+.*(Are you sure)' <Diff>                                                      # a confirmation that names nothing
grep -nE '^\+.*(\$\{[^}]+\}[[:space:]]+[a-z]+\(s\)|\(s\))' <Diff>                           # a plural built by hand
grep -nE '^\+.*(["'"'"'`][^"'"'"'`]*["'"'"'`][[:space:]]*\+[[:space:]]*[a-zA-Z_.]+[[:space:]]*\+)' <Diff>   # a sentence concatenated from pieces
grep -nE '^\+.*(placeholder=)' <Diff>                                                      # instructions in a placeholder?
grep -nE '^\+.*(aria-label=|alt=|title=)' <Diff>                                           # names and alternatives: do they say what it does?
grep -nE '^\+.*(above|below|left|right|red|green)[^a-z]' <Diff>                            # meaning from position or colour
grep -nE '^\+.*>[A-Z][a-z]+( [A-Z][a-z]+){2,}<' <Diff>                                     # title case where the product uses sentence case?
```

Read around every hit; each is a candidate, not a verdict.

## Output

**Writing.** A table of strings: key or location, the text, and a one-line reason where the choice is not obvious. For anything with real alternatives (a button label, a dialog title), give two or three options and say which you recommend and why. Add the strings to the catalogue in the product's format when the author asked for the change to be made. List any term you introduced so it can go in the glossary.

**Reviewing.** The product's conventions as found (§0); then findings in the `pr-self-review` interchange format with `category: usability` for unclear, misleading or inconsistent text and `category: accessibility` for missing names and alternatives, ids `CP-<seq>`. In each: `title` the defect ("Delete dialog does not name what is deleted"), `where` the key and file, `mechanism` the current text quoted exactly, `consequence` what the person cannot tell, `fix` the replacement text. A message that misstates what an action will do, or hides a loss of data, is a Blocker; unclear or inconsistent text on a common path is Should fix; style drift is Minor. End with `STRENGTHS:` and the terms that need a glossary entry.

Never put a client's product names, terminology or message text into this plugin. They live in that repository's catalogue and glossary.

**Models and cost.** Collecting strings from a diff or a catalogue is runner-tier; writing text from settled conventions is builder-tier; choosing a product's terms, wording a destructive or consent prompt, and the text around an AI feature are judge-tier. Tiers and fallbacks: `${CLAUDE_PLUGIN_ROOT}/skills/model-routing/SKILL.md`.
