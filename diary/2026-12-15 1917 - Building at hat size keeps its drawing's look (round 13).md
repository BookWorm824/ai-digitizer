# Building at hat size keeps its drawing's look (round 13)

- When: 2026-12-15 1745-1917
- Who: Claude Opus 5.5, the Embroidery Legacy rounds session
- Asked: Lauren, "Yes, the building" (after round 12, the logo's own letters).

## Training first
- Helper read the earlier building / line-art notes, saved transcripts (Campbell, Embroidery
  Legacy), public pages, and measured free icon sets (Maki, Tabler, Lucide) for how small
  castles, clocks, arches and trees keep their look. Notes:
  `research_notes/Building at hat size/notes.md` (Lauren's PC only). No source gave thread
  numbers for battlements or tree edges; those are marked inferred.
- Rules used: N1 sewn lines look as heavy as the art's (a 3-pass bean shows 0.6-0.8 mm;
  never thinner than the art); N3 stepped stays stepped, filled stays filled (smoothing turns
  battlements into points); N6 openings: arches solid if the art is solid, door bars kept =
  (clear width - 1) / (bar + 1); N7 the ground band is a band. Not done: N4 notch sizes,
  N5 clock hands, N8 tree lobes (fill rows round them off), N2 blur test.

## Found (measured at 2.25 in, tennessee_faithful)
- Building lines measured 0.79 mm, just under the 0.8 mm satin cutoff: 4-pass bold runs.
  That's the right stitch (N1), but the preview drew 4 passes as one 0.32 mm thread, so on
  screen the lines looked half their weight. Satin at 1.3 or 1.0 mm made a dark tangle.
- Tower tops: outline cleaning smoothed 0.2-0.3 mm steps into slanting lines (pointed tops).
- The skeleton dragged junctions: top line dipped in a V to the clock; floor sagged under
  the arched windows.
- Arched windows (solid in the art) were single lines; door bars (3 x 0.9 mm, 0.3 mm
  apart) sewed as one black patch; the ground band was one thin line.

## Done (code)
- `export.render_preview`: a stitch sewn again in the same holes is drawn wider (0.45 of a
  thread per extra pass, up to 4): bean about 0.6 mm, bold run about 0.75 mm.
- `geometry.stairs` (used in `geometry.fit` and `linenet.straighten`): a wall leaning 3-25
  degrees that is really 2-3 upright runs (each 1 mm+) with 0.12-0.8 mm steps is drawn as
  upright runs with square steps. First try with 0.5 mm runs staircased a slanted varsity
  letter stroke and piled thread 11 deep (varsity_outline red); 1.0 mm fixed it.
- `linenet._through_lines`: a level/upright line running on through junctions (each with
  its own branch) is drawn straight between its far ends; a junction up to 0.3 mm off
  slides onto it, up to 0.8 mm off gets a short tie to its branch (the clock).
- `classify._solid_parts`: in a running-stitch web, parts drawn 1.35x the web's lines (and
  0.95 mm+) are satin at their own width: dead ends (arched windows, sewn from 1.2 widths
  long: `stitch.SOLID_STUB`, `solid_parts` flag) and bands judged whole (4 mm+ joined).
  Side-by-side solid parts keep 0.6 mm apart. A line measures wide where a solid part stands
  on it: those pieces are not band. (Tried measuring both sides of the centre line: the
  ground band's straightened centre line sits off-centre, lost the band.)
- `classify._thin_bars`: a row of 3+ like blocks closer than 0.5 mm keeps the middle one
  and every bar 1 mm clear of it, symmetrically (door: one central bar).
- Tried and dropped: putting tree lobes back (`_with_lobes`): this logo's trees go through
  the area/arms path, which keeps the lobes already; the fill rows round them.
- Tests: `tests/test_building_at_hat_size.py` (7).

## Results
- pytest: 679 passed (27 min).
- Bench 20261215-190248 (no AI): mean 9.13 -> 9.13. tennessee_bold@2.25 8.19 -> 8.26
  (trims 49 -> 47); tennessee_original@3.5 7.66 -> 7.56 (4 more short stitches);
  faithful@2.25 trims 54 -> 52, stitches 2934 -> 3099; script_bakery@2.25 stitches
  1303 -> 1458; varsity_outline unchanged (after the 1 mm fix).
- App check in Chrome: sample at Hat front, no AI: ready to sew, 4,039 stitches, 6 trims.
  Sample project deleted afterwards.
- Picture (not in git): `sew-out test/Building at hat size - artwork, round 12, now.png`.

## Still not right (honest)
- The detailed original drawing at hat size is still a jumble (needs simplifying to a line
  drawing first). Clock sews as an octagon ring, no hands. Trees smoother than the art's
  lobes. Left wing's wall behind the tree is a slanted line. MICROBIOLOGY unchanged.

## State
- Committed locally, not pushed.

## 1930 Lauren: "why are you doing satin instead of just stitch"
- Answered: every line of the building is plain stitch (4 passes); satin only on parts
  the drawing fills solid (square windows, arched windows, door bar, ground band), which
  are 1-3 mm wide, too narrow for fill. Offered plain stitch everywhere (outlined windows,
  ground as a heavy line). Waiting on her choice.
