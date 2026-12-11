# Appliqué: fabric pieces and cut files (Step 5.5)

- When: 2026-12-11 01:21 to about 02:30 (overnight, Lauren asleep)
- Who: Claude Fable 5.2, Lauren's PC (Claude desktop app)
- Asked: "I'm going to bed for the night - keep going down the list and adding features -
  use chrome if you need internet". Next on the list after lettering was appliqué.

## Training first (rules other sessions need)

19 tutorial transcripts (Embroidery Legacy / John Deer, Digitizing Masterclass, Melco,
Holly Pike, OML and others) plus the Wilcom, Hatch and BERNINA help pages. Full notes are in
`research_notes/Applique/notes.md` (Lauren's PC only). The rule sheet:

1. Order: placement line, STOP, lay fabric, tack-down, (STOP to trim: trim-in-place only),
   cover. Every stop is written as a colour change, the one thing all machines stop at.
2. Placement line: one single run exactly on the shape's edge (offset 0), 2.5 mm stitches.
3. Pre-cut is the default in Wilcom, Hatch, BERNINA and Embrilliance. Its tack-down is a
   zigzag about 3 mm wide, mostly on the fabric, never wider than the cover. No stop between
   tack-down and cover.
4. Trim-in-place: tack-down is a run sewn twice, 0.8 mm inside the edge, never a zigzag
   (hard to trim close to). Trim 1 to 2 mm from the stitching with the hoop off the machine
   and the item still hooped.
5. Cover satin: 4.0 mm default; 2.5 to 6 mm allowed; warn under 3 mm (the cut edge pokes
   out); rows 0.4 mm apart; underlay edge run plus zigzag, no centre run; centred on the
   fabric's edge; mitre sharp corners.
6. Raw edge: placement, then one bean (triple) stitch 1.0 to 1.5 mm inside the edge. No
   cover, no fusible. Other finishes seen: zigzag "tackle twill" (3 mm wide, 2 mm apart,
   pre-cut only) and blanket / E-stitch (4 mm wide, 2.5 mm apart). Not built yet.
7. Cut piece = placement line + 1.0 mm all round (mySewnet 1.0, Embrilliance 1.5).
   Never resize the stitches without cutting new pieces.
8. Cut files: SVG. Cricut Design Space reads 72 units to the inch; ScanNCut's
   CanvasWorkspace reads 96. One closed path per piece, a separate path for each hole. Not
   mirrored by default (offer a mirror tick box for tracing on fusible web's paper back).
   Always show the true size to check after import; a mat is 12 × 12 in.
9. Several pieces of one thread: all placements, then all tack-downs, then all covers.
   Overlapping pieces: back to front; the under piece loses its cover where it is hidden
   and its fabric runs on under the upper part by half the cover's width.
10. A shape with holes is one piece; each hole gets its own placement, tack-down and cover.
    A hole under about 8 mm is sewn over, not cut. Don't offer pieces under 6 mm wide; warn
    under 12 mm.
11. Advice to show: fusible web (HeatnBond Lite) on the back before cutting; on a
    multi-needle machine, set it to stop at each appliqué colour change.

## Done

- New `app/pipeline/applique.py`. A filled part keeps its shape in the parts list but gets
  `applique: {how, width}`; `stitch.run` skips it and `applique.add()` puts its steps into
  the sewing plan after `sequence.run` (inside `build()` in `app/pipeline/__init__.py`).
- The click card has a fifth Stitch look: **Fabric piece** (edit
  `{"type":"look","look":"applique"}`). Greyed out with a plain reason for lines, satin,
  words, textures and parts under 6 mm wide. "Flat and woven" turns it back to stitches.
- Under it, two choices (edit `{"type":"applique","how","width"}`): how the fabric is cut
  (cut it first / trim it in the hoop / raw edge) and the border width (2.5 to 6 mm).
- Steps made: outline (block label "Fabric outline: shows where the fabric goes"), then a
  stop block "Machine stops here: lay the cut fabric piece inside the stitched outline"
  holding tack-down and border (pre-cut), or two stops (trim-in-place), or one stop and a
  bean line (raw edge). They go where that thread would have sewn, or sooner when a detail
  that sits inside the fabric would otherwise sew first.
- The border is my own column builder, not `satin_along`: one column per side, **mitred**
  at corners of 50° or more (stitches stay square to the side and shorten to the corner's
  diagonal, never under 1.5 mm), all sides sewn as one run with no trim.
- Details inside the shape (a star, a dot) sew on top of the fabric: their hole isn't cut.
  A real see-through hole 8 mm or wider gets its own outline, tack-down and border.
- Where a solid part sewn later covers the fabric's edge, the border is left off there and
  the fabric runs on under that part by half the border's width (so that part holds it).
- Yellow messages: a piece under 12 mm wide, a border under 3 mm, a cut-out the border
  mostly covers.
- Cut files, made on request by the server (nothing extra on disk):
  `/api/jobs/{id}/fabric/cricut` (72 per inch), `/fabric/scanncut` (96 per inch),
  `/fabric/print` (a PDF at true size with a 1-inch check square), each with `?mirror=true`.
  All three are also in "all files.zip". Result has `applique: {pieces, steps, size_in,
  cut_first}`; blocks carry `applique` ("place" / "tack" / "cover") and `fabric` (which
  pieces are laid at that stop).
- Screens: the Download step shows a box with the fabric's true size, the steps at the
  machine, a mirror tick box and three buttons. The preview (app, picture, worksheet,
  mock-up) draws the cloth when its stop is reached, so it covers its own outline and what
  was sewn before, and the rest sews on top. The worksheet lists the steps.
- New `tests/test_applique.py` (21 tests).

## Results

- `tests/test_applique.py`: 21 passed. **Full pytest: 520 passed in 20:23, 0 failed.**
- **Bench (`--no-ai`, run 20261211-021727): mean checks 8.93, the same as before (8.93,
  run 20261211-004851).** No bench design uses a fabric piece, so this only shows nothing
  else moved.
- Shield test shape at 3.3 in: all stitches 7,106; fabric cut first 3,018 (one stop);
  trimmed in the hoop 3,110 (two stops); raw edge 1,037 (one stop). All "Ready to sew".
- Chrome check on the sample badge (No AI, `ai_digitize.used` false): clicked the blue
  part > Fabric piece: 6,831 → 5,863 stitches, "Ready to sew", sewing order shows the
  outline and the stop; changed to "Trim it in the hoop": three steps, two stops; Download
  step shows the box, size "2.77 × 2.07 in", and all three files download (200). No console
  errors. Test project deleted (count back to 9), tab closed, server stopped.
- Pictures in `sew-out test/` (not in git): "Applique - stitches or a fabric piece.png",
  "Applique - fabric piece on the click card.jpg", "Applique - cut files on the Download
  step.jpg".

## Left as is / state now

- Not built: zigzag (tackle twill) and blanket-stitch finishes, border shifted onto the
  fabric (always centred now), several overlapping fabric pieces tucked under each other
  (each piece only tucks under stitched parts), DXF for Silhouette, a 12 × 12 in mat
  warning beyond the one line on the Download step.
- On the sample badge the star is unsewn garment, so it is a real cut-out: the 4 mm border
  covers most of it and the app says so. A narrower border or sewing the star fixes it.
- The cut file buttons show for trim-in-place too (the shapes are the outline itself then).

- Committed locally, **not pushed** (Lauren has not said to push). The commit also carries
  the unused wiring for the next round's "one colour per outlined area" switch (server,
  page and settings); it does nothing until the clean-up code of that round is committed.

## Next

- Step 5.6 splitting big designs, 5.7 picture clean-up, 5.8 diagonal return rows, each
  with its own training first.
