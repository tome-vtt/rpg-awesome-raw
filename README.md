# RPG Awesome · Tome artwork

The local review contains 495 updated silhouettes and 155 additions. The editable SVGs live in `Font`. The sibling [font package](https://github.com/tome-vtt/Rpg-Awesome) has the CSS, font files and interactive review.

## Review or edit an icon

Use the public name in `icons.json` to find the SVG. The registry retains the original filenames for mountains and perspective-dice-two. Each SVG has one filled compound path in a 1024-unit square. Expand strokes before export. Use opposite winding for holes, flatten transforms and keep the drawing inside the viewBox.

The cleanup starts from the outlines in the released font. It normalizes the margins, simplifies crowded edges and removes tiny fragments. Redrawn entries have a fresh silhouette. Seven polyhedral dice use the Tabletop Gaming Icons artwork. See [credits](NOTICES.md).

## Interface icons

The 12 interface icons occupy U+EB8F through U+EB9A. Use the `ra-` prefix with each name.

- Account, sound and history — `camera`, `volume`, `volume-off`, `history`
- Equipment and drawing — `horse`, `pencil`
- Character and combat — `attributes`, `critical-hit`
- Pathfinder actions — `pf2-action`, `pf2-action-outline`, `pf2-reaction`, `pf2-reaction-outline`

Repeat the action mark for two or three actions. Use its outline for free or spent actions. Use the reaction outline for a spent reaction. Give each control a label that identifies its state.

## Compatibility

Keep existing names and codes fixed. The original glyphs occupy U+E900 through U+EAEE. The first additions start at U+EB00. Assign the next unused private code to each new glyph. An alias points to the same character. The old `ra-sword` alias still selects `ra-broadsword`.

## Rebuild

Keep the two checkouts next to each other. Run these commands in this checkout with Python 3.13 and Node.js installed. The temporary tools stay outside both repositories.

```powershell
$tools = Join-Path $env:TEMP 'tome-rpg-build'
python -m venv "$tools/venv"
$python = Join-Path $tools 'venv/Scripts/python.exe'
& $python -m pip install -r requirements.txt
npm install --prefix "$tools/sass" --no-save sass@1.108.2
$env:NODE_PATH = Join-Path $tools 'sass/node_modules'
& $python build_font.py
node ../Rpg-Awesome/build-css.cjs
& $python verify.py
```

The builder reads only the registered SVGs. It regenerates TTF, WOFF, WOFF2, EOT, SVG, the Sass definitions and the demo registry. The verifier checks the original 496 selectors, glyph bounds, font formats and stylesheet mappings. Open `../Rpg-Awesome/demo/index.html` to inspect the rendered results.

[Original source](https://github.com/nagoshiashumari/rpg-awesome-raw/tree/f1b1cee) · [Licence](LICENSE)
