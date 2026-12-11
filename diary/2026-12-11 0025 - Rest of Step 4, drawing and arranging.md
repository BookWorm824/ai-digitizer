# Rest of Step 4: drawing and arranging

**Asked:** Lauren, going to bed: "keep going down the list and adding features - use chrome
if you need internet". First on the list was the rest of ROADMAP Step 4.

## Training (done first)

A helper read 16 real YouTube tutorial transcripts through Chrome (Hatch x5, OML x2,
Embrilliance x3, Embroidery Legacy / John Deer, Lindee Goodall, BERNINA x2, Floriani,
PE-Design, one Wilcom user) plus the Wilcom, Hatch and BERNINA help pages. Full notes:
research_notes/Step 4 drawing and arranging/notes.md (Lauren's PC only). The rules:

- **Drawing with points:**
  - Left click is a corner, right click is a curve point (Wilcom and Hatch). Embrilliance
    is the other way round (click = curve, Ctrl = line).
  - The curve passes through its curve points. Corner, curve, corner is an arc.
  - Enter finishes, Backspace takes the last point back, Esc clears the points and Esc
    again leaves. Ctrl locks to 15-degree steps; Alt switches snapping off.
  - Reshape: squares are corners, circles are curves; Spacebar switches a point.
  - Teachers: fewest points, one where the outline changes its turning direction and one
    at the widest part of a turn. Zoom in first.
- **Guides:** dragged into place, an exact distance by double-click, dragged off to remove,
  points snap to them. No source gives a snap distance (we use 8 px).
- **Line up and space evenly:** left, centre, right, top, middle, bottom; space evenly
  across and down. Lining up needs 2 parts, spacing 3. A group counts as one. BERNINA and
  Wilcom line up with the LAST part picked (Embird the first). Line up by outlines, not
  stitches. Trim overlaps again after any move.
- **Single stitches:** move, delete, add a needle point. Shortest 0.5 mm (0.3 mm is the
  floor), longest 7 mm on clothes, 12.1 mm is where a machine jumps. If the part is made
  again the stitch edits are lost (Wilcom and BERNINA say so in their help).
- **Remove overlaps:** 1.0 mm stays under the top part (BERNINA default 0.039 in; John
  Deer: half of a 2 mm border). Floriani and Wilcom's Flatten use 0.5 mm; unstable fabric
  may need more. Narrow parts on top cut nothing; lettering isn't cut; tiny leftovers go.

## Built

- **Curve points** in the pen and in "Fix an edge": right-click (or Shift-click) places a
  curve point, shown as a circle; corners are squares. Ctrl keeps a line on a 15-degree
  step. Esc clears the pen's points, Esc again leaves. In "Fix an edge", right-click or
  Space switches a point between sharp and bending. The outline is made in
  `app/pipeline/handwork.py` (`curved`): arcs for corner-curve-corner, a smooth curve
  through longer runs; the screen draws the same curve.
- **Where it sits** (new row under Show more): "Move it" (drag, or arrow keys by 0.5 mm),
  "Centre side to side", "Centre up and down" (on the rest of the design), "Line up with
  others". A line of words moves as one.
- **Line up:** Shift-click parts (or "Line up with others", then plain clicks). A bar offers
  Left, Centre, Right, Top, Middle, Bottom and Space evenly Across / Down. They line up
  with the last part picked, shown with a solid outline.
- **Guides:** View > "Add a guide up and down" / "side to side" / "Remove all guides".
  Drag to move, double-click to type a distance, drag off the picture to remove. Pen
  points and moved parts snap to them. Saved with the design.
- **Overlaps:** a fill under a part the user drew or moved is trimmed automatically, with
  1.0 mm left underneath (up to 1.5 mm on stretchy fabric, never more than half the top
  part's width). If the lower part sews after the top one, it stops at the edge instead.
  Lines, narrow parts and lettering cut nothing.
- **Change single stitches…** (Design menu): needle points show near the pointer; drag
  one, Delete takes one out, right-click adds one. Stitches under 0.3 mm or over 12.1 mm
  are refused. If the part is changed later, the app says the stitch change is gone.
- New edits: `move`, `center`, `align`, `stitch`; `draw` and `reshape` take `curves`.

## Tests and checks

- tests/test_handwork.py: 19 pass (curves, pen arc, move, centre, line up, trimming,
  single stitches).
- Chrome, on the sample badge: a 4-point curved shape sewed as a round fill; moved onto
  the badge, the blue under it was trimmed (7,622 to 7,353 stitches); centre and line up
  left were exact; a guide dragged to 56.5 mm and the pen snapped onto it; one needle
  point moved and was in the new stitches; "Fix an edge" with curve points rounded the
  banner. No console errors. Test project deleted; Lauren's nine projects untouched.
- Picture (not in git): "sew-out test/Step 4 rest - curved shape moved, lined up, guide.jpg".
- Full test suite and bench: run at the end of the night (see the last entry).

## State

Committed locally as e561c11. NOT pushed (Lauren is asleep; push only when she says).

## Left from Step 4

Dragging a guide out of a ruler (they come from the View menu), box-select of stitches,
"same size", and panning while a tool is open.
