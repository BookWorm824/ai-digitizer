# 2026-12-14 0900 - VP3 stitch positions exact

**Asked:** Lauren: "Yes, fix VP3 first" (the VP3 problem found in round 2, before round 3).

**Problem:** VP3 files put stitches up to 0.2 mm away from where the design has them; DST,
PES, JEF, EXP and XXX were exact. The file check compares each file's size with the design
(0.3 mm allowed), so on some designs the VP3 failed by a hair and the app showed a red "The
VP3 file didn't pass its safety check, so don't sew it" (fish_bands at 2.25 in, from the
first bench run until round 2's stitch changes happened to move it under the limit).

**Cause:** pyembroidery's VP3 writer (`Vp3Writer.py`) uses `int()` on every stitch move
and on each colour block's start position. That cuts the decimals off instead of rounding.
Each cut loses up to one tenth of a millimetre, so two together make 0.2 mm. The other
writers round.

**Fix** (`export.build_pattern`, our code; the library is untouched): every position is
rounded to whole tenths of a millimetre (the files' own step) before it goes to the
writers. Nothing is left for the VP3 writer to cut. The other formats were already rounding
the same way, so their files don't change.

**Test:** new `test_every_file_puts_each_stitch_where_the_design_has_it` in
`tests/test_pipeline.py`. Two colours of short random stitches at off-grid positions are
written in all six formats and read back; every stitch must be within 0.05 mm of the design.
Run against the old `export.py` it fails on VP3 (0.20 mm off); with the fix it passes.
Full pytest: 585 passed (12.5 min).

**Bench** (`--no-ai`): mean 9.12, every design exactly as in round 2's run. The three red
designs left (mascot_bear@10, varsity_outline@3.5 and @10) are all "thread piles up",
not file checks. Added the two others to that TODO item.

**Committed** locally with TODO. **Not pushed** (round 1, round 2 and this fix are all
waiting for Lauren's "Push it").

**Next:** Embroidery Legacy round 3, extra underlay under satin joins.
