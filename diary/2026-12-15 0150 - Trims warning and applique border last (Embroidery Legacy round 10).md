# 2026-12-15 0150 - Trims warning and appliqué border last (Embroidery Legacy round 10)

**Asked:** overnight, "keep moving through all the rounds". Round 10, the last of the
Embroidery Legacy list ("later" items: rules 61/70, 63/128, 89, 92).

**Training used** (rule sheet and transcripts):
- Rule 63 (qoZg1c6UwEI 16:59): a trim costs about 120 stitches of time; rule 128
  (L-etiWJ61tM 1:20): "too many trims and colour changes" is a red flag in a file.
- Rule 92 (cmRZpWUrJ7U 2:18 and others): placement, tack-down, trim, details, cover last.
- Production study (66 of Lauren's files): trims per 1,000 median 3.0, upper quarter 5.4.

**What changed**
- `validate.py`: yellow "This design has a lot of trims (N, about X for every 1,000
  stitches)..." at 20+ trims and more than 10 per 1,000 (offers "Make it bigger" when it
  fits). On the bench it shows on 5 small designs (Tennessee x3 at hat size, small_text@3.5,
  script_bakery@2.25), all already yellow.
- `applique.py`: when a piece has details inside that sew after it, its border (cover)
  moves after them, but only past blocks that keep off the border (a part across the
  edge still sews on top). Pre-cut pieces get the tack-down and border as two blocks for
  this. With trim-in-place the trim stop moves onto the first detail, so the fabric is
  still trimmed before anything sews on it. An open-zigzag pre-cut edge is the tack-down
  itself, so it stays right after laying the fabric.
- `tests/test_applique.py`: three tests read the border by position; they now take the
  fabric thread's blocks wherever the border sews (`_green`).
- Not done: a centred start on flat designs (it reorders every design and needs its own
  bench round), wider spacing for outlined letters (added words can't be outlined yet).

**Tests:** new `tests/test_trims_and_cover.py` (4). Full pytest: 658 passed (30.1 min).

**Bench** (`--no-ai`): mean 9.14 (9.14), no score changes.

**App check (Chrome):** sample at hat front, no AI: green, 3,864 stitches, 4 trims (no
trims warning, as expected). Test project deleted (9 remain), tab closed, server stopped.

**Picture:** `sew-out test/Applique cover after details - before and now.png` (not in git).

**Committed** locally. **Not pushed.** Rounds 1-10 and the VP3 fix all wait for "Push it".

**Overnight summary (rounds 6-10):** bench mean 9.12 -> 9.14, tests 629 -> 658, every round
committed separately (94bf6c2, 2054ac1, a0f3a4d, 29283bf, and this one).

**Next ideas:** pile-ups at sharp outline turns (varsity_outline, mascot_bear@10,
gradient_sunset@3.5), the centred start, join patches for traced shapes.
