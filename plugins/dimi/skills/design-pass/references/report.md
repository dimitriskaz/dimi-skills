# Design pass: definition of done and report template

Reference for `design-pass`. The definition of done is fixed in §1 of the skill, before the review, and is not relaxed afterwards. A line may be struck out there as not applicable, with the reason; it may not be struck out later because it turned out to be hard.

## Definition of done

Each line is **verified** only when the evidence named beside it exists. "I made the change" is not evidence; a capture, a command result or the second reviewer's verdict is.

| # | Check | Evidence that counts | Not verified when |
| --- | --- | --- | --- |
| 1 | The screen was rendered and looked at, before and after | Capture paths for every width and theme, opened by the session and by the reviewer | Any width or theme is missing, or the review was from code alone |
| 2 | The goal of the screen is stated and the main task can be completed | The goal lines; the reviewer's task walkthrough with no failed step | The goal is still marked `proposed` and the author has not confirmed it |
| 3 | Hierarchy is clear: one primary action, the subject and the action visible at first look | The reviewer's first-look result; the after capture | A hierarchy finding is open |
| 4 | Every value comes from the product's design system, or from the direction set in this pass where there was none | No raw colour, off-scale spacing or one-off component in the diff (the greps in `ui-design`); the reviewer's consistency check; the token check's result when a sheet was written | The repository has no system and `--no-direction` was passed: then the line reads "look not addressed" |
| 5 | Nothing on the task's path is there by default rather than by decision | The reviewer's findings on defaults along the main path are fixed, or declined by the author by name; the after capture shows the task's content first | A default on the main path was left as Minor, or declined without a reason |
| 6 | Primary interactions work | The tests covering them pass, with the command and result; or the reviewer drove them | Only reasoned from code |
| 7 | Loading, empty, error, permission and success states are handled and truthful | The `ui-states-review` matrix with no blank cell on a realistic path; a capture or a spec per risky state | A state exists in code and was never rendered |
| 8 | The layout holds at 375, 768 and 1280 px | Horizontal overflow of 0 px in the capture facts at every width; the captures | A width was not captured |
| 9 | Accessibility was checked | The scan result for the target level; the manual pass items done on the rendered screen, listed | Only the scan ran: then the line reads "scan only" and stays not verified |
| 10 | The words are clear and in the product's terms | The `ux-copy` review with no open Blocker or Should fix; new strings are in the catalogue | Strings were changed as literals in components |
| 11 | Nothing else regressed | Typecheck, lint, `ui-lint` and tests no worse than the baseline; each control screen `identical` in the comparison, or its difference explained by an approved shared-component fix | No control was captured, or the baseline was not recorded |
| 12 | Every Blocker and Should-fix finding is fixed or explicitly accounted for | The verifier's per-finding verdict; a reason from the triage table for each one not fixed | A finding has neither a verdict nor a reason |
| 13 | The result was re-inspected by a reviewer that did not make the fixes | The second reviewer's verification, from a fresh context, on a model at least as strong as the one that made the fixes | The session verified its own fixes: then the verdict cannot be "done". On a fallback model below the judge tier the line reads "verified on a fallback model" and the verdict is at most "done with open items" |

Lines 9 and 13 are the ones most often claimed without evidence. A screen-reader pass is a step for a person and is listed as such; it never appears as verified by this skill.

## Report template

```markdown
# Design pass: <screen or flow>
<repository> · <date> · rounds: <n> · reviewer: independent | NOT independent (<why>)
Models: review <model, tier> · fixes <model, tier> · verification <model, tier> · fallbacks: none | <step: wanted, used, why>

## Contract
- Scope: <screens> · files: <paths>
- Goal: <who> · <task> · <what counts as done>   [proposed | confirmed by the author]
- Runs at: <local address> · signed in as: <role, never a person>
- Design system: exists (<name or files>) | none: direction set in this pass | none: --no-direction
- Commits: left uncommitted | one commit per fix
- Lines of the definition of done struck as not applicable: <#, reason>

## Verdict
done | done with open items | not done — <one sentence>

## Definition of done
| # | Check | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Rendered and looked at | verified | <Out>/before-*.png, <Out>/after-*.png |
| … | | not verified | <reason> |

## Fixed
| Finding | Severity | What changed | Files | Evidence |
| --- | --- | --- | --- | --- |
| UC-2 Primary action below the fold at 1280 px | Should fix | Moved the action into the page header, using the existing header component | src/… | after-1280-light.png; verifier: fixed |

## Open, deferred or declined
| Finding | Severity | Status | Reason |
| --- | --- | --- | --- |
| AX-4 Custom select has no keyboard model | Blocker | open after two attempts | <what was tried, what remains> |
| UC-7 Table density | Minor | not in this pass | Minor |

## Regressions
| Where | What changed | Cause | Resolution |
| --- | --- | --- | --- |

## Questions for the author
- <a product decision the pass could not make>

## For a test with users
- <what only users can answer, and the cheapest test>

## Captures
- Before: <paths> · After: <paths> · Differences: <paths>

## Checks
| Command | Baseline | After |
| --- | --- | --- |

## Next
/dimi:tidy → /dimi:pr-self-review → /dimi:commit-push-pr
```

## Verdict rules

- **done**: every applicable line verified, and line 13 is among them.
- **done with open items**: no Blocker open, no unresolved regression, and every line is verified or carries its reason.
- **not done**: a Blocker remains, a regression is unresolved, or the screen was never rendered.
