# 2026-12-10 2330 - Show more, flattening and basting, pull per side

**Asked:** Lauren: "build the next 5 steps". Read as five rounds: Step 3 (Show more),
Step 4 (expert workspace), and Step 5's top three (contour/spiral fills, knockdown and
basting, less pull compensation on a side over an earlier colour).

**Done so far (uncommitted):** three of the five rounds are built, tested and checked in the
app: Step 3, knockdown and basting (5.2), and pull compensation per side (5.3). The Step 4
and contour-fill trainings are still running.

## Training (research_notes/ is local only, so the rules are kept here)

Four helpers read transcripts, classes and articles before any code. YouTube blocks fetching
new transcripts, so they used the saved ones (John Deer / Embroidery Legacy, Stitchist,
Erich Campbell, Lee Caroselli-Barnes) plus Wilcom, Hatch, Embrilliance, Ink/Stitch
(ideas only) and Design Doodler help pages.

**Knockdown and basting:**
- On by default for towels and pile fabrics.
- How far it reaches past the design: towel 3 mm, minky 3-4 mm, sherpa 5 mm.
- One light layer at 45°, 1.8 mm apart, 4 mm stitches, no underlay, an edge run. Deep pile
  adds a second layer.
- Sewn in the fabric's colour as its own first colour.
- Big bold letters can stay raised (left out of the layer, 0.5 mm extra).
- Basting:
  - 5 mm running stitches, no lock stitches, first of all.
  - Outline or box, outside the knockdown.
  - Gap: 3-5 mm on pile, 1 mm on knits, 2-3 mm on wovens.
  - Never on leather, vinyl or silk: say to use tape or spray instead.

**Pull compensation per side:**
- Wilcom's figures, per side: woven 0.20 mm, T-shirt 0.35, fleece 0.40.
- Wilcom 2026 "twin-sided" compensation is typed in by hand. Their example: 0 mm on the side
  over an earlier fill, 0.45 mm on bare fabric. Full push over earlier stitching makes a
  ridge or bulge.
- Rule used: an edge point gets no push where earlier stitching reaches at least 0.5 mm
  past it. The change is blended over about 2 mm along the edge. Fill rows aren't
  lengthened onto earlier stitching.
- Fill under a satin border: about 50% of the border width; more on stretchy fabric
  (noted, not built yet).

**Step 3:**
- Row spacing: 0.40 mm is normal; limits 0.30-0.80. Warn under 0.35 and over 0.55.
- Pull allowance: 0-1.0 mm. Over 0.6 mm means the backing is wrong.
- Split satin: 5-10 mm (default 7).
- Underlay by width, as the engine already does.
- Start and end markers: green and red (Embrilliance and Wilcom).
- The knife keeps the piece's settings (Hatch).
- Pen:
  - Snaps to line ends within about 10 screen pixels.
  - Cleans up loops.
  - Applies safe settings from the width: thin → run, band → satin, wide → fill.
- Branching / smart join: travel hidden under later stitching, no trims between touching
  parts.

## What was built

**Knockdown and basting:**
- New settings in `app/config.py`, and per-fabric values in `app/presets/fabrics/*.json`.
- `stitch.knockdown_area`, `knockdown` and `basting`. Their order and colours are set in
  `sequence.py`.
- In the settings panel: "Flattening layer" (automatic, off, light, deep), its shape
  (outline, box, oval), "Leave big letters raised", and "Basting line" (off, outline, box).
- Leather, vinyl and delicate fabrics give a yellow message instead of basting.
- Saved with the project and undoable.

**Pull compensation per side:**
- `stitch._held_by_earlier` builds a shape of the solid stitching sewn before each colour.
- `_support_factor` sets the push for each point of a satin edge.
- `_rows(held=...)` stops fill rows being lengthened onto earlier stitching.
- Rule switch: `comp_per_side`, on by default.

**Step 3:**
- Engine edits in `app/pipeline/edits.py`: `settings`, `ends`, `sew`, `colororder`,
  `reshape`, `cut`, `draw`.
- `stitch.own_settings` and `_toward_ends` apply a part's own numbers and start/end points.
- `sequence.run(fixed=...)` keeps the user's colour order exactly and handles "sew first".
  It also reports where each part starts and ends.
- `buried_colors` warns when a colour the user moved is now hidden under a later one.
- Screen: a new `web/edit-tools.js`.
  - "Show more" inside the click card.
  - A tool bar and overlay for Start and end, Fix an edge, Knife, and the pen ("Draw"
    button, key D, Design menu).
  - Drag colours in the sewing order list, with "Automatic order" to undo it.

## Tests

- New test files:
  - `tests/test_fabric_prep.py`: 8 tests.
  - `tests/test_pull_per_side.py`: 3 tests.
  - `tests/test_show_more.py`: 18 tests.
- `test_desktop.py` now also checks the ids used in edit-tools.js.
- In the app (browser pane, simple test picture), all of these worked:
  - own settings (−38 stitches);
  - start dot moved, so the satin starts at the other end;
  - knife (−412 stitches);
  - pen, which made a 3 mm satin in the matched red;
  - fix an edge (+74);
  - colour drag, with the hidden-colour warning;
  - no console errors.
- Fixed while checking:
  - the card ran off the window (it now scrolls);
  - the tool bar covered the design (moved to the bottom);
  - tips covered the part (now in the bar text);
  - the edge tool reduced closed outlines to one point.
- The test project "shapes" was deleted from Lauren's My projects afterwards.
- Full pytest and bench: running next.

Picture: `sew-out test/Step 3 - Show more and drawing tools.png` (not in git).

## Next

- Step 4 and contour/spiral fills when their training arrives.
- Then the full pytest, the bench, and a commit. Push only when Lauren says.
