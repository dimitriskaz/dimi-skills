# Usability principles and evidence

**As of 2026-12-29.** Reference for `ui-critique`. Each entry names its source so a finding can cite something other than the reviewer's preference.

How this was checked: the source pages could not be opened from the session that compiled this file. Figures were taken from search summaries of the pages cited; items marked † rest on recollection of well-known sources and were not re-read. Open the page before quoting a figure to a client. The laws, enforcement actions and study editions in §5 and §8 are the entries that go stale.

## 1. The ten usability heuristics

Jakob Nielsen, developed with Rolf Molich in 1990 and refined in 1994; unchanged since. https://www.nngroup.com/articles/ten-usability-heuristics/

| # | Heuristic | What a violation looks like |
| --- | --- | --- |
| 1 | Visibility of system status | An action with no response; a save with no confirmation; a filter applied with nothing showing it is on |
| 2 | Match between the system and the real world | Internal names, codes or database terms in the interface; an order of steps that is the system's, not the user's |
| 3 | User control and freedom | No way back, no cancel, no undo; a flow that must be finished to be left |
| 4 | Consistency and standards | The same action named two ways; a control that looks like the platform's but behaves differently |
| 5 | Error prevention | Free text where a picker would do; a destructive action beside a routine one; no constraint until submit |
| 6 | Recognition rather than recall | The user must remember a value from another screen; an icon with no label; a format they must know in advance |
| 7 | Flexibility and efficiency of use | No shortcut, default or bulk action for something done fifty times a day |
| 8 | Aesthetic and minimalist design | Every element competing; rarely needed information at the same weight as the main content |
| 9 | Help users recognise, diagnose and recover from errors | A code instead of a sentence; a message that does not say what to do; an error far from its cause |
| 10 | Help and documentation | No explanation where a concept is new; help that is not about the task in hand |

## 2. Severity and how far one reviewer can be trusted

- **Factors:** frequency (how many users meet it), impact (how hard it is to overcome), persistence (once, or every time). https://www.nngroup.com/articles/how-to-rate-the-severity-of-usability-problems/
- **Nielsen's scale:** 0 not a problem; 1 cosmetic†; 2 minor†; 3 major†; 4 catastrophe, fix before release. `ui-critique` maps 4 to Blocker, 3 to Should fix, 1–2 to Minor.
- **One reviewer is not enough to trust a rating.** In Nielsen and Molich's studies single evaluators found between 20% and 51% of the known problems, and three to five evaluators are recommended. Later work on the "evaluator effect" found low overlap between evaluators†. https://www.nngroup.com/articles/how-to-conduct-a-heuristic-evaluation/ . Treat an inspection's findings as hypotheses ranked by likelihood, not as measurements.

## 3. Inspection methods

- **Cognitive walkthrough** (Wharton, Rieman, Lewis and Polson, 1994). At each step of a task: will the user try to achieve the right effect; will they notice the correct action is available†; will they associate it with the effect they want†; will they see progress after acting†. https://www.nngroup.com/articles/cognitive-walkthroughs/
- **PURE.** Each step of a task is rated 1 to 3 for difficulty by a panel; the task's score is the sum and its colour is its worst step. Useful for comparing two versions of a flow. https://www.nngroup.com/articles/pure-method/
- **First click.** In Bailey and Wolfson's analysis of twelve studies, a correct first click was followed by task success about 87% of the time, against about 46% after a wrong one; a later replication found a smaller effect. https://measuringu.com/?p=193 . A cheap test to run on a screenshot.
- **The five-second and squint tests** are practitioner habits with no primary study behind them. They are quick ways to see hierarchy, nothing more.

## 4. Time, choice and attention

| Principle | Statement | Use it for | Caveat |
| --- | --- | --- | --- |
| Response-time limits | About 0.1 s feels instant; 1 s keeps the flow of thought; 10 s is the limit of attention | Deciding when to show nothing, a spinner or progress | Miller 1968 and Card, Robertson and Mackinlay 1991, popularised by Nielsen†. https://www.nngroup.com/articles/response-times-3-important-limits/ |
| Progress indicators | Under 1 s none; a looping indicator for 2–10 s; percent-done and a way to cancel beyond 10 s; skeletons only for short full-page loads | Choosing the loading treatment | https://www.nngroup.com/articles/progress-indicators/ |
| Fitts's law (1954)† | Time to reach a target grows with distance and shrinks with size | Size and placement of frequent and destructive actions | Says nothing about whether the target is understood |
| Hick–Hyman law (1952–53)† | Decision time grows with the logarithm of the number of equally likely choices | Splitting a long set of choices into steps | Applies to choosing among known options, not to scanning an unfamiliar list |
| Working memory | Miller's "seven, plus or minus two" (1956) is better stated as about four chunks (Cowan, 2001)† | Not making people carry values between screens | It is not a rule that menus may have only seven items |
| Jakob's law† | People spend most of their time in other products and expect yours to work the same way | Preferring conventions over invention | |
| Aesthetic–usability effect (Kurosu and Kashimura, 1995)† | Attractive interfaces are judged more usable | Explaining why polish matters, and why praise for looks is not evidence of usability | |
| Gestalt grouping (Wertheimer, 1923; common region, Palmer, 1992)† | Proximity, similarity, common region, continuity, closure, figure and ground | Judging grouping in §2d | https://www.nngroup.com/articles/gestalt-proximity/ |

Scanning, from NN/g eye-tracking:

- People scan in recognisable patterns: F-shaped, spotted, layer-cake (headings only, the most effective to design for) and committed reading. https://www.nngroup.com/articles/text-scanning-patterns-eyetracking/
- On left-to-right pages about 80% of viewing time falls on the left half. https://www.nngroup.com/articles/horizontal-attention-leans-left/
- About 57% of viewing time is spent above the fold and 74% in the first two screenfuls (2018 study). https://www.nngroup.com/articles/scrolling-and-attention/
- Users learn to ignore anything that looks like an advert, including a right-hand rail. https://www.nngroup.com/articles/banner-blindness-old-and-new-findings/

## 5. Forms

- **One column.** Multi-column layouts cause skipped and misread fields. https://baymard.com/blog/avoid-multi-column-forms
- **Fewer fields.** Baymard's 2024 benchmark: the average checkout has 11.3 form fields where about 8 would do. https://baymard.com/blog/checkout-flow-average-form-fields
- **Inline validation**, after the person leaves the field and never while they are still typing; about a third of benchmarked sites have none. https://baymard.com/blog/inline-form-validation
- **Placeholders** disappear on input, strain memory and hide errors; keep the label outside the field. https://www.nngroup.com/articles/form-design-placeholders/
- **Required and optional.** NN/g: mark the required fields. GOV.UK asks only for what is needed and marks the optional ones, never the mandatory ones with an asterisk. Either works; mixing them does not. https://www.nngroup.com/articles/required-fields/
- **Radio buttons or a dropdown.** Show the options when there are few (the US Web Design System suggests under seven). https://www.nngroup.com/articles/dropdown-list
- **Error summary** (GOV.UK pattern): a summary at the top of the page that takes focus, the same message beside each field, "Error:" at the start of the page title, entered data kept. https://design-system.service.gov.uk/components/error-summary/

## 6. Navigation, dialogs, tables

- **Hidden navigation.** In NN/g's study of 179 participants, navigation hidden behind a menu icon was used in 27% of desktop cases against about half for visible navigation, with longer task times. https://www.nngroup.com/articles/hamburger-menus/
- **Modal dialogs** only for warnings that prevent a serious error, or for input the work cannot continue without. https://www.nngroup.com/articles/modal-nonmodal-dialog/
- **Confirmation dialogs** are not for routine actions; overuse trains people to click through. Be specific about the object and the consequence; prefer undo for reversible actions. https://www.nngroup.com/articles/confirmation-dialog/
- **Data tables** serve four tasks: find records that match criteria, compare data, view or edit one row, act on records. A side panel that keeps the table visible suits editing. https://www.nngroup.com/articles/data-tables/
- **Infinite scroll** suits browsing a long uniform feed and hurts finding one item or reaching the footer; "load more" is the middle course. https://www.nngroup.com/articles/infinite-scrolling-tips/
- **Complex applications.** NN/g's guidelines for expert tools include: promote learning by doing; reduce clutter without reducing capability; ease the transition between primary and secondary information; make important information visually salient. https://www.nngroup.com/articles/complex-application-design/

## 7. Feedback

- **Empty states** should state the system's status, help the person learn the feature and give a direct route into the main task; never show "nothing here" while data is still loading. https://www.nngroup.com/articles/empty-state-interface-design/
- **Toasts** fail many users: they vanish before they are read and are often not announced. Use them only for confirmations that need no action. https://adrianroselli.com/2020/01/defining-toast-messages.html
- **Error messages:** visible near the cause, in plain language, precise about the problem, constructive about the fix, and never at the cost of what the person typed. https://www.nngroup.com/articles/error-message-guidelines/

## 8. Deceptive patterns

- **Names.** Harry Brignull coined "dark patterns" in 2010; the catalogue is now published as deceptive patterns. Types include comparison prevention, confirmshaming, disguised ads, fake scarcity, fake social proof, fake urgency, forced action, hard to cancel, hidden costs, hidden subscription, nagging, obstruction, preselection, sneaking, trick wording and visual interference†; the site has since added addictive design [search summary only, confirm at the source]. https://www.deceptive.design/types
- **Prevalence.** Mathur and others (2019) crawled about 11,000 shopping sites and found 1,818 instances on 1,254 of them (about 11%), in 15 types across 7 categories. https://arxiv.org/abs/1907.07032
- **Taxonomy.** Gray and others (CHI 2018): nagging, obstruction, sneaking, interface interference, forced action; their 2024 ontology harmonises ten taxonomies into 64 types. https://arxiv.org/abs/2309.09640
- **European Union.** Digital Services Act, Regulation (EU) 2022/2065, Article 25: online platforms may not design interfaces that deceive, manipulate or materially distort a free and informed choice. Applies from 17 February 2024. https://eur-lex.europa.eu/eli/reg/2022/2065/oj . The Commission proposed a Digital Fairness Act in November 2026 that would ban listed dark patterns; it is a proposal, not law [search summary only, confirm at the source].
- **California.** The CPRA defines "dark pattern" and states that agreement obtained through one is not consent; effective 1 January 2023; the test is the effect on the user, not intent. https://www.cppa.ca.gov/pdf/enfadvisory202402.pdf
- **United States, federal.** The FTC's September 2022 staff report "Bringing Dark Patterns to Light"†, and its action against Amazon over Prime enrolment and cancellation, filed June 2023 and settled in September 2025 for USD 2.5 billion. https://www.ftc.gov/news-events/news/press-releases/2025/09/ftc-secures-historic-25-billion-settlement-against-amazon . The FTC's "click-to-cancel" rule is not in force: a court vacated it in July 2025 and the FTC reopened the rulemaking in March 2026 [search summary only, confirm at the source]. Do not cite it as a requirement; the Restore Online Shoppers' Confidence Act still applies.

The law that applies depends on the product's market. A client profile that names a jurisdiction decides which of these to cite; the skill reports the pattern either way.

## 9. Giving the critique

- Tie each point to the objective: what is the screen trying to achieve, which element relates to that, is it effective, and why (Connor and Irizarry, *Discussing Design*, 2015). https://www.oreilly.com/library/view/discussing-design/9781491902394/
- Describe the effect before proposing a fix. A critique that opens with a solution closes off better ones.
- Say what works. A team that is told only what is wrong removes good decisions by accident.
- The failures to avoid: reactions from preference, an unranked list, feedback with no link to the goal, and detail polish on a design whose flow is not settled.
