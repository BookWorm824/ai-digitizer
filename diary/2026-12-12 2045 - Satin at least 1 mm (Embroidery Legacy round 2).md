# 2026-12-12 2045 - Satin at least 1 mm (Embroidery Legacy round 2)

**Asked:** Lauren: "Yes, keep going" (on to round 2 after push compensation).

**Training used** (rule sheet topic B, rules 8-13; batch01 notes; transcript XuM0-09FtJU
11:06-11:41, where a 0.7 mm column is angled "and now it can be 1 mm"): satin at least 1 mm
wide and each stitch at least 1 mm (about 9 videos / 8 batches); 0.5 mm sinks, 0.4 mm can
break thread; thinner than that, tilt the stitches or sew a double run; run out to the tip
and start the satin where it reaches 1 mm, never a needle-sharp satin point; judge small
text by column width, at least 1 mm. Production files' narrowest satin is 1.0-1.8 mm.

**What changed**
- Tilt (`stitch.py`, `zigzag` in `stitch_satin`): where a stitch straight across the
  column would be shorter than `satin_stitch_min_mm` (new rule, 1.0), the far end of each
  stitch moves along the column until the stitch is that long. The return stitch is a
  little shorter, as in the video's angled satin. At the far end the last tilted stitches
  step back so they keep full length. Columns wide enough are unchanged.
- Points (`classify.py`): `_tip()` finds where a shape goes on thinning to a point past a
  free satin end (end narrower than 1.3 mm, point at least 0.4 mm further). Columns carry
  `tips` (start, end). `stitch_satin` sews a run from the middle of that end out to the tip
  (stopping 0.15 mm short) and back. It is sewn where the needle first reaches that end,
  so under the top stitching when there is underlay. Tucked ends get no tip.
- Small letters (`lettering.py`): narrow satin floor 0.8 -> 1.0 mm (4-6 mm letters).
- Bug fix from round 1: a satin sewn from its other end (two places in `stitch.py`) did
  not swap its push marks, nor its side settings (`comp_left` / `comp_right`). New
  `reverse_satin()` swaps everything (sides, side settings, push, tips); both places use it.

**Tests:** new `tests/test_thin_satin.py` (7 tests: thin column tilted to 1 mm and kept
inside the column, wide column straight, tapering wedge, small letters >= 1 mm, run to the
tip sewn from either end with the thread starting and ending in the satin, flat end gets no
tip, reversing swaps everything). Full pytest: 583 passed, 1 failed: an older lettering
test expected 4.5 mm letters at most 0.95 mm wide (the old floor). Changed it to 1.0-1.05 mm;
its real point, both counters of a B still open, still holds. `test_lettering.py` then
24 passed.

**Bench** (`--no-ai`): mean 9.12 (round 1: 9.09; this morning 9.10). No design got worse.
fish_bands@2.25 red -> yellow (8.5 -> 10.0). But that red was "The VP3 file didn't pass
its safety check". VP3 stitch positions drift up to 0.2 mm from the design (DST, PES and
the others are exact), and this design's height came back 0.3 mm short, right at the
check's limit. Today's small stitch changes only moved it under the limit. Checked by
running the round-1 code in a temporary git worktree (removed). Added to TODO: fix the
VP3 rounding or the check, or Lauren may see a scary red "don't sew it" on some designs.

**App check (Chrome):** sample logo at hat front, no AI: green "Ready to sew", 2.47 x 2.2
in, 3,522 stitches, 7 trims. Test project deleted (her 9 remain), tab closed, server
stopped.

**Picture:** `sew-out test/Thin satins tilted - before and now.png` (not in git). Before,
the blade's and leaf's points were not sewn at all. Now they get a run out to the point
and back. The letters are 1 mm.

**Committed** locally with TODO and ROADMAP. **Not pushed.**

**Next:** round 3, extra underlay under satin joins (T bars, where two strokes meet: EL
"paranoid" 5-6 point zigzag, seen on screen at isEEKVaLr_Q 5:30). Then the VP3 fix (small),
then the underlay spacing round.
