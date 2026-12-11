# 2026-12-10 2055 - Contour and spiral fills (Step 5, round 1)

**Asked:** Lauren: "build the next 5 steps" (and "use chrome" for app checks). This is the
contour/offset/spiral fill round, the first of Step 5 in ROADMAP.md.

## Training (done first)

A training helper read Wilcom and Hatch help pages on contour, spiral and "offset" fills,
Ink/Stitch's contour fill docs (ideas only: GPL, none of its code), the Pulse patent
US5668730, and the spiral path papers by Held/Abrahamsen and Zhao. The notes are in
research_notes/ (on Lauren's PC only). The rules, so other sessions have them:

- Rings are true offsets a fixed distance apart, never a fixed number of rows. A fixed
  count bunches up where the shape narrows.
- A solid fill puts rings 0.45 mm apart, with 2.5 mm stitches that get shorter on tight
  curves (never under 1 mm).
- Needle points move 0.4 of a stitch along from ring to ring, so they don't line up into
  spokes.
- The first ring sits half a row inside the edge, pushed out a little against pull.
- Solid contour fills get an edge run plus one light layer of straight underlay rows.
- Spiral: each ring blends into the next, so the thread never steps. Not for shapes with
  holes.
- Leave letters in straight rows, and narrow parts (under about 4 mm) too: the rings
  bunch up in the middle.
- The app never picks this on its own. Straight rows stay the default; it's a choice on
  the card.

## Built (app/pipeline/contour.py, new)

- **Rings and spiral:**
  - A shape with a hole is sewn from the outside in, then back out to the hole, all in one
    thread.
  - A needle point lands right on every sharp corner. In Chrome, the first version left
    thin bare lines along the star's points, because a stitch cut across the corner on
    every ring.
  - Travel between pieces goes inside the shape, under rows still to come. The first
    version added 2 trims on a star; now it adds 0.
- **Tried and dropped:**
  - Rounding the inner rings off at sharp points: it left dozens of bare slivers and long
    hops.
  - Small runs to fill those slivers: they made about 50 tiny pieces.
  - With sharp rings, a star's points get about 1.6 layers of thread, which is fine.
- **On the card:** "Fill rows" buttons in Show more: Straight / Follow the shape / Spiral
  (a `pattern` edit). An option that won't sew well is greyed out, and hovering says why:
  "Letters sew best in straight rows.", "Too narrow…", or a spiral on a shape with holes.
  The stitch-direction row hides for ring fills, since rings have no direction.

## Tests

- tests/test_contour_fill.py: 15 tests, all passing. They cover:
  - even coverage (0.9-1.12 layers) on circle, ring and leaf;
  - stitches between 0.5 and 3.2 mm;
  - one thread for a spiral and for a ring;
  - needle points that don't line up;
  - shorter stitches on tight curves;
  - which parts can't use it;
  - the card edit on the badge design;
  - the note when an option is refused;
  - no pile-up at star points;
  - no bare bands (ring, bar, star, leaf);
  - a needle point on every corner.
- test_show_more and test_desktop pass too. The full suite is running now; results go in
  the next entry.

## Checked in Chrome

- Used a star and dot picture.
- **Follow the shape on the star:** 4,370 → 3,869 stitches, still 0 trims.
- **Saved project:** reopening it after a server restart kept the choice.
- **Clean-up:** test project deleted, Lauren's other projects untouched, tab closed,
  server stopped.
- **Pictures** (sew-out test/, not in git):
  - "Contour and spiral fills - before and now.png" (circle, ring, leaf, star);
  - "Step 5 - star with Follow the shape in the app.png".

## State

Nothing committed yet; everything from tonight's rounds is uncommitted. Next: the full
suite, the bench, then Step 4 (expert workspace) once its training notes arrive.

## Later: full tests and bench

- **Full pytest:** 450 passed (19:32).
- **Bench --no-ai:** mean checks 8.93, the same as the last run (20261210-181417). Every
  design's trims and stitch counts are unchanged, which is expected because straight rows
  stay the default.
