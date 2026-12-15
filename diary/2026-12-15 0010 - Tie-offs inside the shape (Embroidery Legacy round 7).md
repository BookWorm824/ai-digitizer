# 2026-12-15 0010 - Tie-offs inside the shape (Embroidery Legacy round 7)

**Asked:** overnight, "keep moving through all the rounds". Round 7 of the Embroidery
Legacy list.

**Training used** (transcripts reread):
- 6kfxsdMTurQ 3:16-5:45: basic tie on by default; the tie-out "at the very top of the
  letter I" is a visual distraction; move the stop point "down a stitch" into the object
  so the knot sinks in.
- b01 V8 19:25: don't end at a sharp tip; the lock blunts it.

**What changed** (`app/pipeline/sequence.py`)
- New `_tie_off_point(pts, shape)`: the tie-off may go back over what was just sewn, one
  stitch always allowed (a run's or fill row's last stitch), further only to needle points
  within 2 mm of the end (`TIE_BACK_MM`, at most 8 points, for a satin's zigzag). It picks
  the nearest point with nearly the most of the part within 1 mm round it, and only moves
  when that is 15% more than at the end.
- `_tie(..., shape=)` sews back to that point over the existing holes, then the usual lock
  stitches there. Without a shape (old callers) nothing changes. The final-segment tie in
  `run()` now passes each piece's own shape (`order_raw`).
- First version allowed only two needle points back, which on a satin column is just across
  the column (no change); fixed with the 2 mm reach.

**Tests:** new `tests/test_tie_off.py` (6): line ending at a sharp tip ties a stitch back;
fill row ties inside, not on the edge; satin column ties below its corner, within 4 mm;
lock stitches tiny and on the thread path; no shape, no change; an end already well inside
stays. Full pytest: 642 passed (24.7 min).

**Bench** (`--no-ai`): mean 9.14 (9.13). No status changes; stitches +2 to +8 per tie-off
(the way back); trims the same. monogram@2.25 9.07 -> 9.13, script_bakery@3.5 8.14 -> 8.22.

**App check (Chrome):** sample, left chest, T-shirt, no AI: 6,763 stitches (6,745), 9 trims,
same yellow "big solid areas". Test project deleted (9 remain), tab closed, server stopped.

**Picture:** `sew-out test/Tie-offs inside the shape - before and now.png` (not in git).

**Committed** locally. **Not pushed.**

**Next:** round 8, no underlay under parts sewn on top of an earlier fill ("one crust").
