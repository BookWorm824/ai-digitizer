# Fabric pieces that touch or overlap

Session: Claude (Opus 5.5), Lauren's PC, 12-12. Lauren: "Keep going first" (not pushing the
edges round yet; carry on down the list).

## Training

Done this morning (diary 12-12 1110, rule 12; notes `research_notes/Applique edges/notes.md`
section D): work back to front, each piece finished before the next one's outline (Wilcom
demo, Marilyn); the lower piece keeps its whole outline and tack-down and loses only its
cover where the upper piece hides it (Hatch and Wilcom partial appliqué); Wilcom's cutting
overlap of half the cover width, so the lower piece runs about 2 mm under the upper one;
Floriani "remove overlaps" (satin cut out, blanket redrawn).

## Before

Two fabric pieces side by side (a green square with a blue circle over its right side):
both got a full satin border along the join, two borders piled on each other, and the
fabrics only butted together (16 sq mm of overlap from the tracing).

## Built (`app/pipeline/applique.py`)

- Pieces already sewed group by group in thread order, each finished before the next.
  Now fabric pieces sewn later count as lying on top of the earlier ones, like a solid
  stitched part: the earlier piece runs under them by half its border width and has no
  border where they cover its edge. The later piece's border covers the join.
- Where the grown part meets the piece, tiny pinholes and corner slivers were left (each
  would have had its own outline and border): now slivers that only touch at a point are
  dropped and holes too small to cut (under 8 mm, the existing rule) are filled.
- `web/app.js`: the status bar counted "0 colors" for a design that is all fabric pieces;
  it now shows the same thread count as the side panel.

## Results

- Test pair: green runs 107 sq mm under the blue (about 2 mm along a 53 mm join); green
  stitches along the join 233 -> 38 (only its outline and tack-down); 3,801 -> 3,103
  stitches.
- `tests/test_applique.py`: 32 passed (3 new: back to front each finished; the lower piece
  runs about 2 mm under with no border there while the upper keeps a full border; the
  lower piece's outline stays whole with no slivers).
- Full `pytest`: 571 passed. Bench `--no-ai` (20261212-124110): mean 9.10, every design
  the same (no bench design uses fabric pieces).
- Checked in Lauren's Chrome (AI skipped; test project deleted, her 9 projects untouched):
  both parts made fabric pieces; sewing order green outline, stop, blue outline, stop;
  3,103 stitches; status bar "2 colors" after the fix.
- Picture: `sew-out test/Overlapping fabric pieces - before and now.png` (not in git).
- Committed locally, not pushed.

## Next

A Silhouette (DXF) cut file; the satin border pushed onto the fabric as an option.
