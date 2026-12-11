# Outlined pictures: one colour per closed-in area (Step 5.7)

Session: Claude (Fable 5.2), Lauren's PC, overnight 12-10 to 12-11. Lauren was asleep
("keep going down the list and adding features - use chrome if you need internet").

## Training first (before any code)

A helper read the sources in Lauren's Chrome and by plain fetching: Wilcom / Hatch / BERNINA
help on "outlined image preparation" and auto-digitizing, Zhang 2009 and Fourey 2018 on
colouring line art, the Krita and GIMP smart-fill tools, Embroidery Legacy, Stitchist, OML
and Hatch tutorials. Its notes are in `research_notes/Outlined art/notes.md` (that folder is
not in git), so the rule sheet is repeated here:

1. One colour per outlined block is the trade's default (Wilcom's outlined image preparation
   "blends each outlined block into a single colour").
2. Shading is the main cause of bad auto-digitizing: each shade becomes a thread.
3. An area's colour is the median of the area, per channel (Fourey 2018).
4. Don't find the lines with an edge detector. Lines over about 10 px wide are areas
   (Zhang 2009).
5. Close small gaps in the line first, or two areas run into each other.
6. Line width = twice the usual distance from the middle of a stroke to its edge.
7. The soft halo beside a line is not a colour: it belongs to the area it lies in.
8. Fills run under the outline to its middle (already done in the 12-11 "fill under a satin
   border" round).
9. The outline sews last (already so).
10. Satin from about 1 mm sewn width, running stitch below (already so).
11. Smallest area about 1 sq mm; openings 0.8 to 1.0 mm.
12. Commercial programs give a before/after and one or two simple controls, never gap
    closing itself.
13. Not for photos, textures, open sketches, crosshatching or coloured line art.

The numbers below (how dark, how far apart, how soft an edge) are our own starting values,
tested on made-up cartoons and the bench. No source gives them.

## What was built

New `app/pipeline/outlined.py`, called from `clean.run` after the colours are grouped and
before blank areas inside are handled (step "5b").

- `find()` decides whether the picture is outlined art. All of these must hold: there is a
  dark, greyish colour (L up to 35, the darkest one and anything within 12 of it); its thin
  part covers 2 to 35 % of the design and is no wider than 3 mm sewn; it closes in at least
  3 areas of 2 sq mm or more that hold half of what the picture shows; those areas show at
  least two different colours (so a black and white line drawing is left alone); and 70 % of
  the strong colour borders lie on the line (a logo's colours meet with no line between).
  Gaps in the line up to 1.5 line widths (at most 1 mm) are closed for this test.
- `flatten()` then looks at each closed-in area. Its biggest colour is the area's colour.
  Another colour in the area joins it when it is: nearly the same (under 20 apart); a speck
  under 1 sq mm (unless it contrasts by 40 or more, like an eye's highlight); a blend (just either side of where the two
  meet, they differ by less than 55 % of their full difference, so it is a gradient); or a
  lighter or darker shade of the same hue (under 35 apart, hue within 25 degrees). It
  repeats until nothing more joins, nearest colour first, because a gradient is a chain of
  shades. A sharp-edged second colour with its own hue stays (cheeks, a two-colour shield).
- Colours found to be shades of each other in one area become one thread everywhere (an
  ear lying wholly in the picture's shadow now matches the other ear).
- The outline itself is not touched, and neither is its soft edge: a colour lying 80 % beside
  the line is left for the clean-up that already runs after this step, which shares it out
  and keeps the line's width. (A first version handed the whole halo to the area; that
  thinned the lines on the bench's mascot bear at cap size and cost it short stitches, 9.72
  to 9.50. Only colours away from the line count as evidence that two colours are shades.)
- Switch: on the Stitches step a tick box "One color for each outlined area (leave out the
  shading)" appears when this changed something; unticking it keeps the shades (form field
  `shading=keep`, rule `flatten_outlined`). Undo covers it and projects remember it.
  Result carries `outlined: {found, on, changed}`.

### A bug this turned up (fixed, general)

`classify._fit_fills_to_lines` moves a fill's edge under the outline stitches by rebuilding
the fill from the faces the outline runs enclose. An opening in the fill that no run draws
(an eye ringed by a satin, a solid nose) was lost, so the fill sewed straight over it: on
the test bear, skin thread over the white of one eye. Now the fill's own openings are cut
back out when what is in them sews before the fill or not at all (the white of an eye, bare
fabric). An opening for a detail that sews later (a black nose, small lettering) may still
close, so the fill runs on under it as before; thin openings also stay closed. The first
version reopened every opening, which moved the mascot bear at left-chest size from 9.86 to
9.78 (more short stitches round its nose); with the sewing-order rule it is back. Test: `test_openings_in_a_fill_stay_open_when_it_is_fitted_to_its_outline`.

## Results

- Tests: `tests/test_outlined.py` 14 passed (soft shading, hard-edged shadow, cheeks and
  eye whites kept, flat art unchanged, a gap in the outline, five logo / line-drawing cases
  left alone, a black and white drawing, two sharp colours, the switch, openings kept open).
  Full `pytest`: **554 passed** (21 min; this run also held the splitting engine's own
  tests).
- Bench `--no-ai` (run 20261211-075158) against 20261211-021727: only one design moved
  because of this round, tennessee_original at 3.5 in, 7.09 to 7.26 (one colour fewer, 82
  trims instead of 86). The mascot bear is the same at all sizes after the two fixes above.
  That run also had the splitting wired in, which turns the red "too big for the hoop" on
  five designs at 10 in into yellow, so its mean reads 9.10; with the stitches alone
  unchanged, this round's mean is **8.94** (was 8.93).
- Picture: `sew-out test/Outlined pictures - before and now.png` (not in git). Soft shading:
  6 colours, 27 parts, 11,592 stitches, 13 trims before; now 5 colours, 15 parts, 10,644
  stitches, 9 trims. Hard-edged shadow: 6 colours, 24 parts, 10,877 stitches, 15 trims
  before; now 4 colours, 13 parts, 10,329 stitches, 8 trims.
- Checked in Lauren's Chrome (AI skipped, test project deleted after): the tick box shows
  ticked on a shaded cartoon (4 colours); unticked, the darker shade comes back as its own
  thread once there is a colour to spare; ticked again, back to 4. Undo names it "Shading".
- Committed locally on its own (not pushed).

## Left as is

- Only dark, greyish outlines count. Coloured outlines (a navy line round everything) and
  white outlines on a dark shirt are not handled.
- A sharp-edged shadow in a different hue (a purple shadow on yellow) stays as its own
  colour. That is deliberate: it can't be told from a design choice.
- The tick box only shows when something changed, so there is no way to force it on a
  picture the test doesn't accept.
