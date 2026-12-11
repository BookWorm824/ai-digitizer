# Big designs are split into hoopings (Step 5.6)

Session: Claude, Lauren's PC, overnight 12-10 to 12-11 (Fable 5.2, then Opus 5.5 after a
model switch). Lauren was asleep ("keep going down the list and adding features - use
chrome if you need internet").

## Training first (before any code)

A helper read the help pages of Wilcom, BERNINA V9, Hatch, mySewnet, Brother PE-DESIGN 11,
Embrilliance and Embird, blog posts from Hatch, Urban Threads, Kimberbell, Machine
Embroidery Geek and Carol Burns, and 16 video transcripts. Its notes are in
`research_notes/Splitting/notes.md` (not in git), so the rule sheet is here:

1. Use the biggest hoop, the fewest hoopings and one hoop size for the whole job. Try
   turning the design 90 degrees and shifting it before adding a hooping.
2. Keep objects whole where they fit, in sewing order, background before foreground (this
   can mean coming back to a hoop position).
3. Cut an object only when it fits no hooping. Cut inside the overlap, through gaps where
   possible, else the shortest way; in a fill along the stitch direction; beside a satin
   border, not along it.
4. Never cut straight through lettering.
5. Cut pieces keep their stitch type, angle and colour; underlay is worked out again for
   each piece.
6. The hoop areas overlap by at least 10 mm (Wilcom 10, mySewnet 15 to 20, some up to half).
7. Stitches overlap a little at each cut, more for dense designs, long cuts and knits. No
   source gives a number (ours: 1.5 mm).
8. One file per hooping, each with its own colour list and its order number in the name.
9. Sew from the middle out. With 2 or 3 hoopings, the heaviest first. Detail sewn on top of a
   cut object goes in the later hooping, to hide the join.
10. Lining-up marks: two small crosses per join, inside the overlap. They are the last
    colour of hooping N and the first colour of hooping N+1, in their own colour stop, in
    long loose stitches.
11. The home method: hoop sticky tear-away only, sew the next file's crosses on the bare
    stabiliser, pin through both sets of crosses, smooth the fabric down.
12. Stabiliser stuck to the fabric; heavier for knits.
13. Print at true size: an overview, tiled templates with hoop middles, a sheet per hooping.
14. A hoop's sewing area is smaller than its name says.
15. Multi-position hoops exist (not used here).
16. Multi-needle machines: thin evidence, nothing special done.
17. When not to split: if the design is only just over, shrinking it a little is better.
Beginners tripped on unexpected basting boxes, turning file 2 the wrong way, getting more
files than they had hoops, and not knowing which pegs to use.

## What was built

- New `app/pipeline/split.py`. `layout()` picks the biggest hoop (sewing area minus the
  5 mm hoop margin), tries both ways round, and spreads the fewest hoop areas evenly so
  they overlap by at least 10 mm (20 mm when there is room). `cut_lines()` puts one straight
  cut line in each overlap where it crosses the least: lettering counts 20 times, other
  whole parts once. `divide()` keeps every part that fits one hoop area whole and cuts the
  rest at the lines (fills, satins and runs, with 1.5 mm of stitches overlapping at the cut);
  detail sitting on a cut part goes to the later hooping. Sewing order: with up to 3
  hoopings the heaviest first, otherwise from the middle out, each next to one already sewn.
  `_marks()` places two crosses per join in the overlap, near the design and clear of its
  stitches, as far apart as it can. `make()` builds each hooping's stitches (same stitch
  rules as the whole design) and `steps()` writes the plain-words steps.
- `run_pipeline`: when a design fits no hoop (and it is not an in-the-hoop project or an
  appliqué design) it is split automatically. The red "too big for the largest hoop"
  message becomes a yellow one, "Too big for one hoop, so it is split into N hoopings of the
  8x12 hoop...", keeping the "Make it fit" button for anyone who would rather shrink it.
  Each hooping is written as `<name> hooping 1 of 2.dst` (and every other format), each
  checked like the main file. The whole-design file is still written, for a machine with a
  bigger hoop. Result: `hoopings: {hoop, turned, overlap_mm, cut, steps, items[...]}`.
- New `app/split_docs.py`: a printable sheet. Page 1: the whole design with each hoop area
  as a dashed box, its number and middle, the pink crosses and the steps. Then a page per
  file: its stitches, colours, size and what to do with the crosses.
- Server: `/api/jobs/{id}/hooping/{n}/{fmt}`, `/api/jobs/{id}/hoopings.pdf`, and both in
  "Everything in one zip".
- Download step: a box "Too big for one hoop: sewn in N hoopings" with a button per file
  (with its stitch count), the steps and the sheet. The note under the main Download button
  says the single file is for a bigger hoop.
- Biggest size you can choose is now 20 in (was 12): over the hoop it is split.

## Results

- Tests: `tests/test_split.py` 25 passed (layout, whole parts never cut, letters shared
  out, cuts through the narrowest place in the overlap with a seam overlap, satin and run
  cutting, detail on a cut part in the later hooping, order, crosses, crosses never sewn
  over by a later file, the pipeline result, the sheet, a design that fits has none, and
  the files through the server and the zip).
- Full `pytest`: 557 passed, 2 failed: the two old tests that expected a too-big design to
  be red. Updated: one now turns splitting off (rule `split_big`) and still expects red, a
  new one expects the split; the "Make it fit" test now expects yellow with the fix still
  offered. Those 3 pass (the rest of the suite was not run again: only test files changed).
- Bench `--no-ai` (20261211-082043): mean **9.10**, previous 8.94 with the stitches the same.
  The whole rise is five designs at 10 in going from red ("too big for the largest hoop")
  to yellow (split into 2 hoopings), which the bench scores higher; no design's stitches
  changed.
- Checked in Lauren's Chrome (AI skipped; test project deleted after, her 9 projects
  untouched): the badge at 14 in became 4 hoopings of the 8x12 hoop, every file passed its
  check; two of them only sewed thin strips, and the new message offered "Make it 12.5 in
  (2 hoopings)", which gave 2 even files (40,347 and 36,463 stitches). Download step: a
  button per file, the steps, the sheet; the files, the sheet and the zip all download.
- Found and fixed on the way: (1) where the design fills the overlap, a cross could land
  under stitches that a later file sews, so it could not be pulled out; crosses now keep
  clear of everything sewn after them. (2) The sheet's first box number was hidden under a
  cross, and the PDF had no title.
- Picture: `sew-out test/Big design split into hoopings.png` (not in git).
- Committed locally (not pushed).

## Left as is

- The hoop areas are not drawn on the Stitches screen yet (only on the printed sheet).
- No choice of hoop: it always uses the biggest. A "use my 5x7 hoop" setting would help
  people without a big hoop.
- No multi-position hoops, and in-the-hoop projects and appliqué designs are not split.
- Cuts are straight lines; a cut that bends round a part would cut fewer parts.
