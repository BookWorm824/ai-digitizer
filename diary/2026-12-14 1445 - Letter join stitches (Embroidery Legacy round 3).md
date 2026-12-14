# 2026-12-14 1445 - Letter join stitches (Embroidery Legacy round 3)

**Asked:** Lauren: "Go to round 3".

**Training used** (rule 40; transcripts reread in full around the moments):
- isEEKVaLr_Q 3:37-6:33, gaps between letters: where horizontal stitches meet vertical
  ones, the "teeth" pull apart and the fabric shows. Fix: "digitize before" a run under the
  shape, a few zigzags back and forth across the join, "like sewing two pieces of fabric
  together". 6 points counted at 8:24, 5 at 11:25. Her sew-out shows the gap gone.
- sd7F4OJrXyg 2:43, 10:27, 16:40: "paranoid underlay", zigzags dropped between two
  objects that meet so white thread, not fabric, shows if they separate.
- IxcriHA3bGU 8:29-10:10: "probably the most important stitches in the entire design".

**What changed**
- `lettering.py`: each stroke carries `joins` (start, end): for a tucked end, how far its
  tip lies past the near edge of the stroke it ends under (half a stroke plus the tuck
  extension); otherwise None. Passed on to the satin objects.
- `stitch.py`: `_join_patch()` makes a 6-point zigzag across the seam. Points alternate
  0.8 mm into this stroke and 0.8 mm under the other (less on narrow strokes), stepping
  across 60% of the stroke's width each side. `stitch_satin` sews it before the top
  stitching: at the start, or where the needle first reaches the far end during the
  underlay (skipped if the needle only gets there in the top stitching). Only strokes 2 mm
  wide or more (block letters about 15 mm tall and up). `reverse_satin` swaps `joins` too.
- A letter's tucked stroke is always sewn before the stroke it tucks under (checked on H,
  A, E, R), so the patch ends up covered by both.
- Not for traced shapes yet: their tucked columns may be sewn after the column over them,
  and the patch would then show. Added to TODO.

**Tests:** new `tests/test_join_patch.py` (4: H crossbar held at both stems, half the points
under the stem, crossbar sewn before both stems; patch before the top stitching in both
directions; letters with 1.4 mm strokes unchanged; I, L, T have no tucked ends). Checked
separately that all 14 joins of HEAR at 16, 18 and 30 mm get their patch in both directions.
Full pytest: 589 passed (19.5 min, slower while the app check ran).

**Bench** (`--no-ai`): mean 9.12, identical to the last run. None of the 15 designs has app
lettering with strokes 2 mm or wider, so the bench doesn't exercise this. The tests and the
picture are the evidence.

**App check (Chrome):** sample logo at full front, no AI, then Add words "HEAR" 1 in
block placed on it: +1,065 stitches, no new warning (yellow: big solid areas, and two
hoopings because the words made it taller). Test project deleted (her 9 remain), tab closed,
server stopped.

**Picture:** `sew-out test/Letter joins held - before and now.png` (not in git), HEAR at
18 mm with the new join stitches in red.

**Committed** locally with TODO and ROADMAP. **Not pushed.**

**Next:** round 4, fill underlay rows at least 3 mm apart (heavy 2.5 -> 3.0, medium-heavy
3.0 -> 3.5) and a little off square on knits; no edge-run underlay on knits and soft hats.
