# The default direction: a current product look

**As of 2026-12-29.** Reference for `ui-design` §2 and `design-pass` §3b. This is the house default when a product has no design system and the author has not asked for something else. "Modern" is a moving target: these are the traits that read as current in product software at this date, written as decisions that can be checked. Review this file once a year; a look dates faster than a principle.

It is a default, not a brand. One product-specific decision (§9) still has to be made, or every product built from this file looks like the others.

## 1. Type

- One sans-serif family for the whole interface, in a variable font file, plus a monospace for identifiers, codes and figures in tables. Choose the family; do not inherit whatever the scaffold shipped.
- Body 14 px for a work surface used daily, 16 px for anything read at length or used occasionally. Line height about 1.5 for text, 1.2 to 1.3 for headings.
- A short scale: 12, 14, 16, 20, 24, 32. Page titles are modest (20 to 24 px, weight 600). Large display type belongs to marketing pages, not to tools.
- Two weights: 400 or 450 for text, 600 for emphasis. Headings tighten letter spacing slightly (about -0.01em); small uppercase labels, if used at all, open it.
- Tabular figures wherever numbers line up.

## 2. Colour

- **Neutral first.** Nine tenths of the screen is the neutral ramp: an off-white or near-black page, one step of difference for raised surfaces, a quiet border. Give the neutrals a trace of the brand hue instead of pure grey.
- **One accent**, used for the primary action, the current selection and focus. It does not colour headings, icons or backgrounds for decoration.
- **Status colours carry status only**, as a small dot, an icon or a tinted badge with text, never as a full-width coloured block.
- No gradient as a surface. No coloured drop shadows or glows.
- Dark theme designed with the light one: a dark grey page (not black), lighter steps for raised surfaces, the accent a step lighter and less saturated.

## 3. Space and layout

- A 4 px base; most gaps are 8, 12, 16, 24 and 32. Generous space between sections, tight space inside a group.
- Left-aligned content on a consistent left edge. Centred layout only for a single focused task such as sign-in or an empty state.
- The page has a clear frame: navigation (a side rail on wide screens), a page header with the title on the left and the primary action on the right, then the content. The task's content starts in the first screen.
- Reading text is capped near 70 characters. Data may use the full width.
- Structure comes from space and alignment first. A region gets a box only when it is a distinct object (a dialog, a card in a grid of like cards, a table).

## 4. Shape and depth

- Small radii: 6 px on controls, 8 to 10 px on containers, fully round only for avatars and pills. One scale, used consistently. A native-feeling app differs: Material offers fully round buttons.
- Borders do the separating: 1 px in a quiet neutral. Shadows are reserved for things that float above the page (menus, dialogs, toasts) and are soft and short.
- Flat surfaces. Elevation is shown by a slightly different surface tone, not by a heavier shadow.

## 5. Controls

- Heights of 32 px (compact) or 36 to 40 px (comfortable), one height across buttons, inputs and selects in the same row.
- One primary button per view in the accent. Secondary buttons are neutral with a border; tertiary actions are text or icon buttons. Destructive actions are neutral until confirmation, then red.
- Inputs have a visible border, a label above, and a focus ring in the accent with an offset.
- Icons from one outline set at one stroke weight, 16 or 20 px, always with a label or an accessible name.
- Every control has hover, focus-visible, active, disabled and loading styles.

## 6. Data

- Tables without zebra stripes: a light bottom border per row, a hover tint, a sticky header in small medium-weight text, row heights of 36 to 44 px. Text left, numbers right in tabular figures.
- Status as a dot or small badge with a word. The rows that need attention are sorted or filtered to the top, not just coloured.
- A summary figure earns a place only with its comparison (target, prior period) and only when it bears on the task; otherwise it is removed. See `build-report`.
- Filters and search sit directly above the data they act on and show their state.

## 7. Motion

- Fast and functional: 100 to 200 ms, ease-out, on opacity and transform. Menus and dialogs fade and move a few pixels; nothing bounces, nothing loads with a flourish. On Android, Material's spring motion is the platform convention for position changes; follow it there.
- Skeletons the shape of the content for short loads. No decorative animation. Reduced motion honoured.

## 8. What dates a screen now

Each of these read as current a few years ago and reads as dated or generated today. Avoid them unless the product chose them:

- Purple or indigo gradients on cards and headers; glass blur on cards and content panels; neon glows. A see-through floating navigation bar is fine where the platform uses one, if its text keeps its contrast over the lightest and darkest content that passes behind it.
- Heavy drop shadows on every card; large radii (16 px and up) on everything.
- Rows of large summary tiles above the actual work.
- Everything centred; a hero section on an internal tool.
- Emoji as icons; three icon sets on one screen.
- Light grey text on white; pill badges on every row.
- Oversized headings and "Welcome back" greetings that push the task down.

## 9. The one decision this file does not make

Pick one thing that belongs to this product and carry it everywhere: the typeface, the accent hue and where it is allowed, a distinctive treatment of the product's main object (how an order, a run or a document is drawn), or the density. Write it in the direction statement. Without it the result is correct and anonymous.

## Sources

The numeric ranges agree with the published systems cited in [foundations.md](foundations.md) (type and density from IBM Carbon and GOV.UK, spacing from Polaris, Atlassian and Material, radius from Fluent 2, motion from Nielsen Norman Group and Carbon, contrast from WCAG 2.2). The list in §8 summarises practitioner writing from 2024 to 2026 and is opinion, not measurement.
