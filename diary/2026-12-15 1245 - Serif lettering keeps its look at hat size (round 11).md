# Serif lettering keeps its look at hat size (round 11)

- When: 2026-12-15 0840-1245
- Who: Claude Opus 5.5, the Embroidery Legacy rounds session
- Asked: Lauren, "Yes, the look next" (after "there really is no difference in the
  before and after"). This round had to change what a customer SEES.

## What was wrong (seen on the bench at 2.25 in)
- Every Tennessee version's serif TENNESSEE was retyped in the plain block font, narrow
  and spaced out (T E N N E S S E E), with loose threads between S, S and E. Cause: the
  serif check (`lettering.has_serifs`) compared each letter's ends with its middle, so
  E's middle arm and the S's said "no serifs"; and serifs were only allowed from 8 mm.
- The building's line drawing crowds at hat size (bold version a dark tangle; the detailed
  original's walls break into pieces). Not fixed this round, see below.

## Training first
- Helper read 15 saved transcripts in context (mostly Erich Campbell Takeup episodes),
  grepped all 347 saved ones, 9 web searches / 9 pages (Ignition small lettering, Shrader
  Impressions 2021, ASI "Thread Isn't Ink", Fourthwall, Printful hats, Hatch sizes).
  Notes: `research_notes/Small size declutter/notes.md` (Lauren's PC only).
- Rules used: gap between strokes 0.8 mm flat / 1.0 mm caps; at 5-8 mm keep serifs as
  flares inside the stem's own satin ("an in column serif font ... at a small size",
  Campbell webinar); never swap a wordmark's font, adapt its details; drop order for line
  art (rings, outlines of outlines, shading, texture, then inner structure).
- No source gives numbers for when to drop vs merge lines; that part is inference.

## Done (code)
- `lettering.has_serifs` rewritten: looks at stem ends (narrow ink a quarter in from top
  and bottom) and asks whether the run at 6 % sticks out on BOTH sides and stays local
  (under 3.2 stem widths). Arms of E and bowls of O/S don't vote. Half the stem ends must
  have serifs.
- Serif lettering from 5 mm (`FLARE_MIN_MM`) is retyped as Varsity: 5-8 mm letters get
  flares (`_flares`, `_flare`, `column(..., flares)`): free stem ends on baseline/cap
  line widen 0.07 x H each side, bracketed (square law) over 0.16 x H; stem ends at a
  corner (E, N) stick out on their open side 1.3x as far; free arm ends on the cap line or
  baseline grow a 0.09 x H beak into the letter. One satin per stroke, same direction.
  At 8 mm and up the old slab serifs stay.
- `place_on_glyphs`: serif letters may stretch to 1.4x (block stays 1.15x), less the
  flare, so retyped letters fill the traced ones. This is what made the big visible
  difference (and the S-S-E connectors went away).
- Satin lines of a drawing keep `line_gap_mm` clear: 0.8 mm (was 0.5), 1.0 mm on hat and
  soft hat; closer, the shorter becomes a running line (`_uncrowd(..., clear)`).
- Tried and removed: leaving out drawing lines whose centres are under 1.5 mm apart (a
  declutter in linenet). It took the faithful tower's own uprights out and barely touched
  the bold tangle.
- Tests: `tests/test_small_serifs.py` (7).

## Results
- pytest: 665 passed (26 min).
- Bench 20261215-122115 (no AI): mean 9.14 -> 9.12. tennessee_bold@2.25 8.45 -> 8.09
  (trims 46 -> 49), faithful/original@2.25 trims +2/+1, others unchanged (varsity_outline
  @2.25 +1 trim, looks the same).
- App check in Chrome: sample at hat front, 3,864 stitches, 4 trims, green (no serif text
  in the sample, so unchanged as expected). Test project deleted.
- Pictures (not in git): `sew-out test/Serif lettering at hat size - before and now.png`,
  `sew-out test/Tennessee at hat size - whole design before and now.png`.

## Known issues
- Bold version at hat size: TENNESSEE now fills its real width and meets the black sticker
  border (the art puts it 0.5 mm from the border; the border sews heavier). Border should
  keep a 1 mm gap from lettering.
- The detailed original drawing at hat size: walls break into pieces (simplify stage).
- Divider dot sews as a lumpy satin; MICROBIOLOGY (under 5 mm) is plain bean letters.

## State
- Committed locally, not pushed.
- Next: Lauren's choice. Candidates in ROADMAP "The look at small sizes".
