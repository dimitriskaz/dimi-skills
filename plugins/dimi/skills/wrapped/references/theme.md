# Theme file for `wrapped`

A theme is a JSON file passed as `--theme <file>`. It is laid over the default look, so a theme states only what it changes. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py --print-theme` prints the default in full; [theme-example.json](theme-example.json) is a flat, quiet one. The script stops, and writes nothing, on an unknown key, a colour that is not `#RRGGBB`, or a font file that does not exist.

| Key | What it sets | Notes |
| --- | --- | --- |
| `palettes` | A list of palettes, used one per slide in order, repeating | One palette makes every slide the same; two alternate. Each has `ground` (slide background), `accent` (the one highlight: the big number, the leading bar, the key word), `ink` (text; default white), `on_accent` (text on the accent, used by the ribbon) and `shapes` (zero to three colours for the moving blurred shapes) |
| `card_palette` | Which palette the share card uses | An index into `palettes` |
| `backdrop` | The page behind the 9:16 stage | Seen on a wide screen, not in the video |
| `fonts.display`, `fonts.body` | Font family names | Must be installed on the machine that opens the page or renders the video. Empty keeps the system font |
| `fonts.display_file`, `fonts.body_file` | A `.woff2`, `.woff`, `.ttf` or `.otf` file to embed | Path relative to the theme file. Embedded in the page and the card, so they still open anywhere. Check the font's licence allows embedding |
| `fonts.display_weight` | Weight of titles and big numbers | 100 to 900 |
| `effects.shapes` | The moving blurred colour shapes | Off gives a flat ground |
| `effects.rings` | The thin rotating rings | |
| `effects.grain` | The film-grain layer | |
| `effects.sparkles` | The twinkling stars | Off puts a short accent rule on the card instead |
| `effects.glass` | Frosted panels | Off gives flat panels filled with `panel`, or a light tint of the text colour when `panel` is empty |
| `effects.glow` | The glow behind big numbers and leading bars | |
| `effects.confetti` | Confetti on the closing label and the card | Colours come from `confetti` |
| `effects.ribbon` | The tilted scrolling ribbon on the cover | |
| `panel` | Fill of flat panels | Only used when glass is off |
| `radius` | Panel corner | 0 to 8, in hundredths of the slide height; 3 is the default, 1 is close to 8 px on a phone |
| `uppercase_labels` | Slide labels in capitals with wide spacing | Off for a system that forbids all capitals |
| `transitions` | How slides change, in rotation | Any of `up`, `wipe`, `circle`, `fade`, `none` |
| `confetti` | Confetti colours | |

## From a design system to a theme

- Ground and text: the system's page and foreground colours. A light system works: set `ink` to its dark text colour.
- Accent: the one colour the system reserves for what matters. Never two.
- A system with two surfaces (a light page and a dark band, say) becomes two palettes that alternate.
- A system that forbids gradients, glow, decoration or motion: turn off `shapes`, `glow`, `sparkles`, `rings`, `grain`, `confetti`, `ribbon`, and use `fade` or `none`.
- Contrast is not checked by the script. Check text on ground and accent on ground for every palette.
