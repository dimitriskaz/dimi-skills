# Interface text: patterns, examples and sources

**As of 2026-12-29.** Reference for `ux-copy`. The examples are invented for a generic product; swap in the product's own objects and terms.

How this was checked: the Microsoft, Carbon, GOV.UK Design System, Apple and W3C material was read from those projects' published sources during the session that compiled this file. Material, Atlassian, Polaris, Mailchimp, Nielsen Norman Group and ISO entries come from search summaries of the pages cited, and items marked † from recollection. The tool versions in §11 and the Apple page dates are the entries that go stale.

## 1. Where the major guides agree, and where they differ

| Point | Position | Source |
| --- | --- | --- |
| Capitalisation | Sentence case for interface text: Microsoft, IBM Carbon, Material 3, Atlassian, GOV.UK | https://learn.microsoft.com/en-us/style-guide/capitalization · https://carbondesignsystem.com/guidelines/content/writing-style/ · https://m3.material.io/foundations/content-design/style-guide/grammar-and-punctuation · https://atlassian.design/foundations/content/language-and-grammar |
| Capitalisation, the exception | Apple's guidance differs by page: title-style on buttons in general, sentence-style on alert buttons. Pick one and keep it | https://developer.apple.com/design/human-interface-guidelines/buttons and https://developer.apple.com/design/human-interface-guidelines/alerts |
| Person | Address the user as "you" (Carbon, Material). Apple: avoid "we"; "Unable to load content" rather than "We're having trouble loading this content" | https://developer.apple.com/design/human-interface-guidelines/writing |
| Voice and tense | Active voice, simple present, contractions allowed (Carbon, Microsoft) | https://carbondesignsystem.com/guidelines/content/writing-style/ |
| Brevity | "Use bigger ideas, fewer words"; "Get to the point fast"; skip full stops on short headings, titles and list items (Microsoft) | https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice |
| Reading level | GOV.UK writes for a reading age of 9 | https://www.gov.uk/guidance/content-design/writing-for-gov-uk |
| Plain language as a standard | ISO 24495-1:2023 judges a text by whether readers can find what they need, understand it and use it, not by a readability formula | https://www.iso.org/standard/78907.html |

A product follows its own guide where it has one. These are the defaults for a product that has none.

## 2. Buttons and links

| Instead of | Write | Why |
| --- | --- | --- |
| OK | Save changes | Names the result |
| Yes / No | Delete / Cancel | The answer makes sense without rereading the question |
| Submit | Send request | The person's word for the action |
| Click here to download the report | Download the report | The link text is the action |
| Learn more | How billing works | Makes sense in a list of links |
| Let's go! | Start import | A verb, not a mood |

- "When labeling buttons and links, it's almost always best to use a verb" (Apple). Avoid "OK" as the default title unless the alert only informs; avoid "Yes" and "No"; the cancelling button is always "Cancel". https://developer.apple.com/design/human-interface-guidelines/alerts
- Button text in sentence case, describing the action; "Save and continue" only when something is saved (GOV.UK). https://design-system.service.gov.uk/components/button/
- Lead with a strong verb; use the destructive style only for actions that delete data or are hard to recover from (Polaris). https://polaris.shopify.com/content/actionable-language
- Link purpose must be clear from the link text, or from the text with its immediate context: WCAG 2.2 SC 2.4.4, level A. https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context
- Do not reuse one link text for different destinations (Google developer style guide). https://developers.google.com/style/link-text

## 3. Validation messages

Templates in the style of the GOV.UK Design System, which publishes one per field type. https://design-system.service.gov.uk/components/error-message/

| Case | Template | Example |
| --- | --- | --- |
| Empty required text | Enter [what it is] | Enter your work email address |
| Too long | [What it is] must be [number] characters or fewer | Project name must be 60 characters or fewer |
| Out of range | [What it is] must be between [low] and [high] | Seats must be between 1 and 500 |
| Wrong characters | [What it is] must not include [characters] | Username must not include spaces |
| Not a number | [What it is] must be a number | Quantity must be a number |
| Nothing chosen | Select [what it is] | Select a billing period |
| Incomplete date | [The date] must include a [part] | Start date must include a month |
| Impossible date | [The date] must be a real date | Start date must be a real date |
| Date order | [The date] must be after [other date] | End date must be after the start date |

GOV.UK's list of words to keep out of errors: "An error occurred", "This field is required", codes, "forbidden", "illegal", "you forgot", "please" (it implies a choice), "sorry" (it does not help), "valid" and "invalid" (they add nothing), and "oops". The same wording appears beside the field and in the summary. Fields are never cleared.

Apple's two examples are worth keeping in mind: "Choose a password with at least 8 characters" rather than "That password is too short", and "Use only letters for your name" rather than "Don't use numbers or symbols". https://developer.apple.com/design/human-interface-guidelines/writing

Standard: an error is identified and described in text (WCAG 2.2 SC 3.3.1, level A), and a correction is suggested when one is known (SC 3.3.3, level AA). https://www.w3.org/WAI/WCAG22/Understanding/error-identification

## 4. Error messages

Structure: what happened, why if it is known and helps, what to do now.

| Cause | Weak | Better |
| --- | --- | --- |
| Network | Error: request failed | Your changes were not saved because the connection dropped. They are still here. Try again. |
| Timeout after a write | Something went wrong | We could not confirm the payment went through. Check your payments list before trying again. |
| No permission | 403 Forbidden | You do not have access to billing. Ask a workspace owner to add you. |
| Record gone | Not found | This invoice was deleted by another user. Return to the invoice list. |
| Conflict | Save failed | Someone else changed this record while you were editing. Review their changes, then save again. |
| Limit | Quota exceeded | Your plan includes 5 projects and all 5 are in use. Archive one, or upgrade to add more. |
| Unknown | Oops! Something went wrong | Something went wrong on our side and the report was not created. Try again in a few minutes. If it keeps happening, contact support and quote reference 7F3A. |

- Nielsen Norman Group's guidelines group under visibility (near the source, noticeable, not shown too early), communication (human-readable, precise, constructive, no blame) and efficiency (guard against likely mistakes, keep the person's input). https://www.nngroup.com/articles/error-message-guidelines/
- "If you don't know the reason for an error, don't make one up"; one or two sentences (Atlassian). https://atlassian.design/foundations/content/designing-messages/error-messages
- Carbon separates permission, system, configuration and unsupported-action errors, each with its own next step. https://carbondesignsystem.com/patterns/empty-states-pattern/ . Its notification guidance gives "Script failed to run. Check the log for more detail." as a good message and "503 Service Unavailable" as a bad one. https://carbondesignsystem.com/patterns/notification-pattern/
- GOV.UK keeps eligibility and permission out of validation messages; they are their own pages or states.

## 5. Labels and hints

- Every input has a visible label; short, direct, sentence case, no colon (GOV.UK). https://design-system.service.gov.uk/components/text-input/
- Placeholders are not labels, hints or examples: they vanish on typing and are not read by every screen reader (GOV.UK); they also strain memory and hide errors (NN/g). https://www.nngroup.com/articles/form-design-placeholders/
- Hint text is one short sentence with no link in it; screen readers read the whole hint and may not announce a link inside it.
- Units go in the label as words as well as in a prefix or suffix: "Cost, in pounds".
- Names: one "Full name" field, or "Given names" and "Family name" for an international audience; do not ask for a title. https://design-system.service.gov.uk/patterns/names/

## 6. Empty states

| Kind | Say | Example |
| --- | --- | --- |
| Nothing yet (first use) | What will appear here, and the first step | No projects yet. Create a project to start tracking work. → **Create project** |
| Nothing matches (filter or search) | That nothing matches, and how to widen | No invoices match "acme" in March. Clear the date filter or try another name. → **Clear filters** |
| Finished | That the work is done | You are up to date. New requests will appear here. |
| Could not load | That it failed, which is not the same as empty | The list could not be loaded. Try again. → **Try again** |

- Carbon names three types: no data, user action (no results) and error; "Start by adding data assets" rather than "You don't have any data assets"; no dead ends; no jokes. https://carbondesignsystem.com/patterns/empty-states-pattern/
- An empty state should show status, help the person learn the feature and offer a direct way into the task; never "no items" while loading (NN/g). https://www.nngroup.com/articles/empty-state-interface-design/

## 7. Confirmations, success, notifications

```
Title:   Delete "Q3 forecast"?
Body:    The project and its 14 reports will be deleted for everyone. This cannot be undone.
Buttons: Delete project · Cancel
```

- Do not show an alert for a common action that can be undone, even a destructive one; keep alerts for uncommon destructive actions that cannot. With a destructive action always offer Cancel, and do not give a destructive button the default role (Apple, https://developer.apple.com/design/human-interface-guidelines/buttons ). The exception is an action the person has just chosen on purpose, such as emptying the bin, where Return may confirm. https://developer.apple.com/design/human-interface-guidelines/alerts
- Confirmations interrupt, and overuse trains people to click through; be specific rather than "Are you sure?" (NN/g). https://www.nngroup.com/articles/confirmation-dialog/
- Notifications: inline messages under two lines, toasts no more than three, one action each; a message with an action stays until dismissed; nothing critical disappears by itself (Carbon). https://carbondesignsystem.com/patterns/notification-pattern/
- A success banner confirms that what the person expected to happen has happened; never use a banner for validation errors; one banner at a time (GOV.UK). https://design-system.service.gov.uk/components/notification-banner/
- A message that appears without moving focus must reach assistive technology as a status message (WCAG 2.2 SC 4.1.3, level AA), and one that disappears on a timer falls under timing (SC 2.2.1, level A) when there is no other way to get the information. https://www.w3.org/WAI/WCAG22/Understanding/status-messages

## 8. Tone

- Voice is constant; tone moves with the situation. Nielsen Norman Group describes tone on four dimensions: funny or serious, formal or casual, respectful or irreverent, enthusiastic or matter-of-fact. https://www.nngroup.com/articles/tone-of-voice-dimensions/
- Match the tone to the moment: the wording for a safety alert and for a streak reward are not the same (Apple).
- Keep a terminology list of preferred words and words not to use (Carbon, Apple). This is the single most effective consistency tool, and it belongs in the product's repository.
- Humour in an error reads as indifference to the person's problem.

## 9. Writing for translation

Text expansion from English into European languages, IBM's figures as published by the W3C. https://www.w3.org/International/articles/article-text-size

| English length (characters) | Expect |
| --- | --- |
| Up to 10 | 200–300% |
| 11–20 | 180–200% |
| 21–30 | 160–180% |
| 31–50 | 140–160% |
| 51–70 | 151–170% [unverified as of 2026-12-29: the W3C's draft source says 131–140%] |
| Over 70 | 130% |

- Write short, simple sentences; keep articles and "that"; avoid idioms and culture-specific references; avoid stacked modifiers (Microsoft). https://learn.microsoft.com/en-us/style-guide/global-communications/writing-tips
- Plurals follow the language's own categories (zero, one, two, few, many, other); use the message format's plural syntax†. https://cldr.unicode.org/index/cldr-spec/plural-rules
- Prefer input-neutral verbs ("select", "choose") to "click" or "tap" unless the product ships on one kind of device.
- Bias-free terms: "chair" not "chairman", "staff" not "manpower", singular "they", people before conditions; "stop responding" rather than "hang" (Microsoft). https://learn.microsoft.com/en-us/style-guide/bias-free-communication

## 10. Text around AI features

- Microsoft's eighteen guidelines for human-AI interaction, grouped by moment: initially (make clear what the system can do, and how well); during interaction; when wrong (support efficient dismissal and correction, make clear why the system did what it did); over time (notify users about changes, provide global controls). https://www.microsoft.com/en-us/haxtoolkit/library/
- Apple's generative AI guidance: identify where AI is used; never let someone think they are reading a person; set expectations about what the feature can and cannot do; say that output may contain errors; ask for confirmation before a significant action on someone's behalf; avoid automating destructive actions; name the work in progress instead of "Processing…". First published June 2025, updated June 2026. https://developer.apple.com/design/human-interface-guidelines/generative-ai
- Carbon for AI: a consistent AI label marks where a model is present; explanations appear when needed or asked for. https://carbondesignsystem.com/guidelines/carbon-for-ai/
- Google's People + AI Guidebook: help users calibrate trust, and decide deliberately whether and how to show confidence. https://pair.withgoogle.com/chapter/explainability-trust/

## 11. Tooling (versions checked against the npm registry on 2026-12-29)

| Tool | What it does | Status |
| --- | --- | --- |
| Vale | Prose linter driven by a style you configure; ships with no rules; Microsoft and Google style packages exist | Active, version 3 line |
| textlint | Pluggable text linter | Active (16.x) |
| eslint-plugin-i18next | Flags literal strings in components | Active (6.x) |
| eslint-plugin-formatjs, @formatjs/cli | Message syntax, descriptions and extraction for FormatJS | Active |
| @lingui/cli | Extraction and compilation for Lingui | Active |
| eslint-plugin-react `jsx-no-literals` | Flags literal strings in JSX | Slowing: last release April 2025, and it does not declare support for ESLint 10 |
| alex, write-good | Insensitive-language and style checks | Last released 2023 and 2021; treat as unmaintained |

Use what the repository already has. Proposing a linter is a suggestion for the author, not something this skill installs.
