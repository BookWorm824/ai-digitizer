# Appliqué edges: open zigzag and blanket stitch

Session: Claude (Opus 5.5), Lauren's PC, 12-12. Lauren: "continue", then "use chrome".

## Asked

Keep going down the list. Next item: what was left from the appliqué round, starting with
zigzag (tackle twill) and blanket-stitch edges.

## Training first (in Lauren's Chrome)

A helper read 10 YouTube tutorial transcripts in full through "Show transcript" in a tab of
its own (closed after), plus the Stahls "How to Sew Poly-TWILL" PDF and BERNINA, Hatch,
Wilcom, Floriani and Melco material. Notes: `research_notes/Applique edges/notes.md` (not
in git). The rules used:

Open zigzag (tackle twill)
1. The zigzag is tack-down and finish in one: outline, stop, zigzag. No underlay.
2. 75 % on the fabric, 25 % off (some use 70/30).
3. Width by letter height: 2 mm up to 3 in, 3 mm to 9 in, 4 mm above (Stahls, 15 stitches
   per inch); Melco's tackle stitch defaults to 2 mm, Masterclass 3 mm.
4. The cut piece is the outline at exact size; at the end the zigzag runs on over its start.
5. Two-layer letters: base layer bigger, locator 1, stop, zigzag 1, then layer 2.
6. Suits pieces of about 1 in and up; heat-seal twill, thread matched to the twill.

Blanket stitch
7. A run on the edge with prongs into the fabric at right angles; BERNINA 3.0 mm apart and
   2.6 mm deep, Hatch 2.5 apart and 4.0 deep; blogs 3 to 3.5 deep (under 2.5 grips poorly,
   over 4 looks clunky).
8. Never a zigzag tack-down (it shows between the prongs). Pre-cut: a run 0.5 mm inside
   (Floriani); trim in the hoop: the double run.
9. A prong on each corner; prongs stay square to the edge, so they fan round curves; at a
   sharp point a shorter prong.
10. Less forgiving: fabric left beside the edge shows. Best on fused pre-cut cotton.

Satin position and overlaps
11. Centred on the edge is the usual default (Hatch, BERNINA, Floriani); Melco and the
    Masterclass push it 75/25 onto the fabric.
12. Overlapping pieces: work back to front, finish the back piece fully before the front
    piece's outline; the lower piece keeps its outline and tack-down, only its cover goes
    where the top piece hides it; the lower piece runs about 2 mm under the upper one.

No source gives: blanket defaults in plain text, whether its run is single or triple,
twill zigzag spacing in mm from a digitizing manual, how much bigger a twill base layer is.

## Built

- `app/pipeline/applique.py`: each fabric piece has an `edge`: satin (as before), zigzag or
  blanket, with its own usual width (4 / 3 / 3 mm) and range (2.5-6 / 1.5-4 / 2-4).
  - Zigzag: 75 % on, 25 % off, a needle point every 1 mm, runs on 6 points over its start;
    no separate tack-down; cut piece = outline.
  - Blanket: a run on the edge, a prong every 2.5 mm, one on every corner along its middle,
    shortened (never below 1 mm) so it never leaves the fabric; pre-cut gets a run tack-down
    0.5 mm inside, never a zigzag; cut piece = outline.
  - Both are left off where a later part hides the edge, like the satin border (shared
    `_shown`).
  - Advice: an open zigzag on a piece under 1 in; blanket stitch with trim-in-the-hoop.
  - The at-the-machine steps say when pieces are cut exactly to the outline, and the twill
    tip.
- **Fixed:** the satin border's corner cuts applied along the whole side, so a side that
  bends right round (a U shape between two corners) lost its border far from the corners
  (on a test shape 43 of 200 edge points were bare). Now each cut only works near its own
  corner: 400 of 400 covered at 2.5, 4 and 6 mm.
- `edits.py`: the `applique` edit takes `edge`; a new edge starts at its usual width.
- Card: an Edge choice (Satin border / Open zigzag (twill) / Blanket stitch); the width
  choice changes name and sizes with it (Border width / Zigzag width by letter size /
  Stitch depth), with a short hint.

## Results

- `tests/test_applique.py`: 29 passed (9 new: zigzag 75/25 with no other tack-down,
  blanket run on the edge with prongs and a run tack-down, a prong on every corner and a
  short one at a sharp point, cut pieces at the outline, usual widths and ranges, advice,
  the card, and the satin border on a U shape).
- Full `pytest`: 568 passed. Bench `--no-ai` (20261212-110541): mean 9.10, every design
  the same as before (no bench design uses fabric pieces).
- Checked in Lauren's Chrome (AI skipped; test project deleted, her 9 projects untouched):
  shield > Fabric piece > Edge: blanket 1,101 stitches, zigzag 907, satin 3,018; card,
  hint, steps and cut-size text right; no page errors. The edge names were cut off in the
  card, so they were shortened.
- Picture: `sew-out test/Applique edges - satin, zigzag, blanket.png` (not in git).
- Committed locally, not pushed.

## Next

Overlapping fabric pieces (rules 12 above), a Silhouette DXF cut file, the satin border
pushed onto the fabric as an option.
