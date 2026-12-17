# 2026-12-17 1850 - Mascot outlines sewn as drawn (round 15)

Session: Claude Fable 5.2 (Lauren switched the model), same PC.

## Asked
Lauren: "improve the program". Taken as a go on the next round named at the end of round
14 (the cougar's heavy, wobbly black outlines and the lost mouth), not as a push.

## Training (thinner than usual: say so)
- The helper that was to read YouTube transcripts never delivered: **the transcript script's
  library on this PC is partly wiped** (its source files are gone). A second helper, told
  to use public transcript pages, also returned nothing in 35 minutes. Next round: fix the
  transcript tool first, or read transcripts in Lauren's Chrome as on 12-12.
- So this round's lessons come from articles and help pages (notes in
  `research_notes/Mascot outlines/notes.md`, not in git). The rules, O1-O9:
  - O1 colours first, black outline last; the fill is traced to the middle of the border.
  - O2 outline satin best 1.5 mm+, least 1.0 mm; thinner is a run / triple run.
  - O3 satin no wider than 6-7 mm (Melco) to 10-12 mm; wider black is a fill.
  - O4 satin pieces that meet overlap a little (0.2-0.4 mm; 0.5-0.8 at corners).
  - O5 corners: thin borders turn corner to corner, wider ones mitred or capped; sharp
    corners bunch stitches (hard spots, thread breaks).
  - O6 one travel path under the satin instead of many pieces ("subway pathing",
    Wilcom Branching); one article names "fewer than 6 trims" for a logo.
  - O7 pull comp on borders 0.25-0.35 mm. O8 no stitch under 0.3-0.5 mm.
  - O9 nothing found on eyes, teeth or mouth interiors.

## What was wrong (found before any change)
The black outline web of the cougar straddles two routes in `classify.sew_narrow`:
- typical width under 2.0 mm (AI "Faithful", 1.75): sewn as even lines down the middle
  (`add_network`). The tapering cheek stripes, the dark of the mouth and the tooth shapes
  are lost; loose black line ends and a black blob in the mouth.
- 2.0 mm and over ("Simplified" 2.26, "Bold" 2.13): `try_satin` on the whole web. Every
  stroke end reaches the middle of its joint: star-shaped overlaps, wedges fanned round
  the mouth, 40-53 trims, thread 8-10 layers deep (red).
- A web that runs into solid black wider than 7 mm was sewn as one fill with holes
  (outlines in tatami).
- With "Let ChatGPT plan the stitches" on, the plan's one answer for the whole web
  ("satin" or "fill") sent it down the old way.
- Separate bug: the Stitches step lowered the thread-colour limit to the number of
  colours the design happened to use (white teeth left as bare fabric: 3). The next
  change, or reopening the saved project, squeezed green into black (her green "L").

## Built
- `classify.py`, "drawn ink": a colour whose shape has 3+ holes, borders other colours'
  areas, has lines at least 1.3 mm wide (median) that vary 1.6x (thick tenth / thin
  tenth) is ink (`ink_colors`, `ink_width`, `INK_VARY`). Solid parts wider than a satin
  can be don't stop it, as long as the lines are at least half the colour's area
  (`INK_LINES_SHARE`; a banner with letters cut out is still an area with holes).
  `sew_ink`: solid parts (2.3 line widths across, 3.5 mm and 8 mm² at least:
  `ink_masses`) are filled and reach 0.4 mm under their lines; every line is a satin of
  its drawn width (`try_satin(ink=True)`: tapered strokes accepted, strokes run on round
  a bend up to 80°); where strokes meet, the longest runs through and each other stroke
  stops 0.5 mm under its edge (`_ends_under`); scraps between a solid and its lines join
  the solid. All parts carry one `web` id. Even-width outlines, line art that outlines no
  colours, hairlines, dots and blocks are sewn as before. ChatGPT's plan for such a web
  is not followed (`follow_plan`).
- `stitch.py`: passes `web` on.
- `sequence.py`, `web_order`: the web is walked like a tree. Each line hangs off a line
  one of its ends runs into (a stem into a bar, never the bar's middle against a stem's
  end); the trunk is the line the most of the web can hang off, sewn last; the nearest
  branch next; solid parts just before the first line onto them. `hidden_route(far=)`:
  inside one web the thread may travel up to 150 mm under lines not sewn yet (25 mm of
  room round the straight line, kept to the middle of the lines), sinks into the web's
  own sewn fill, and may cross 2 mm of its own sewn satin at a joint.
  `_late_outlines`: a short line is no longer re-sewn at the end of the design because a
  long outline of another colour passes over it (it added a 13-stitch thread change).
- `web/app.js`: `state.colors` stays the user's limit; `state.colorsUsed` is what the
  design uses. "Fewer" counts down from what is shown, "more" up from the limit; "+" is
  off when the picture has no more colours to give.
- Tests: `tests/test_mascot_outlines.py` (12: a hand-drawn bear's head keeps its line
  widths, stripes and filled mouth; even outline and plain line art unchanged; stroke
  ends tucked; the walk's order; one path, at most one trim in 14 parts; no pile; travel
  stays under the black; the colour limit).

## Results
- Cougar, no AI plan, 3.5 in (before -> now): Simplified 53 trims, red (10 layers) ->
  11 trims, yellow (8 layers in one spot); Bold 40 trims, yellow -> 13, green; Faithful
  12 trims, thin even lines -> 14 trims, green, lines as drawn. Stitch counts within 1%.
- Cougar in the app (Chrome, saved project, ChatGPT planning on): 38 trims, black cut 28
  times -> 12-14 trims, black cut 2-5 times, "Ready to sew", 21 -> 18-19 min. Colour
  limit: "+" took the limit 3 -> 4, the count stayed 3, "+" switched off, the L stayed
  green. (That saved project's limit is now 4.)
- Hat size (2.25 in): unchanged (lines under 1.3 mm stay even lines). 10 in: trims
  86 -> 38, still red (11 layers), same look.
- Bench 20261217-182700 (no AI): mean 9.13 -> 9.14. Only varsity_outline changed: at
  10 in trims 58 -> 25, short stitches 36 -> 11, score 7.78 -> 8.28; at 3.5 in the gold
  outline round the "23" is even now (was lumpy and off to one side), trims 6 -> 7.
- pytest: 698 passed in 1229s (20:29).
- Picture (not in git): `sew-out test/Mascot outlines - before and now.png`.

## Still not right (honest)
- Training was articles only this round (see above).
- Simplified at 3.5 in still has one 8-layer spot (top-left corner of the L, three
  outlines meeting); 10 in has an 11-layer pile (not new).
- Mascots at hat size are untouched by this round.
- Thin white slivers in the AI "Faithful" art leave fabric specks near the chin; white
  teeth and eyes are bare fabric on a light shirt (by design, "inside: auto").
- The sewing-order step is slower on these designs (cougar 6-8 s -> 7-11 s).
- A line that meets another in its middle (not at an end) still costs a trim.

## State
- Committed locally, not pushed (rounds 11-15 are all local). Waiting on Lauren: does the
  cougar look right; push?; satin on the building's solid parts or plain stitch.
