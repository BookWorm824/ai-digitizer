# 2026-12-15 0020 - One crust: no underlay on top layers (Embroidery Legacy round 8)

**Asked:** overnight, "keep moving through all the rounds". Round 8 of the Embroidery
Legacy list (comparison item 39 / rule 39).

**Training used** (transcripts reread):
- aGCOgiOB8Io 5:36-6:31 (the pizza talk): "we're only going to put one crust on"; when
  a second layer goes on, remove its underlay, the layer under it is its support.
- GrBqFr0Rh7s 10:24, 27:11: no underlay on a small fill that gets details on top, and on
  the details themselves.

**What changed** (`app/pipeline/stitch.py`)
- `_held_by_earlier` can also hand back the plain shapes of earlier solid stitching.
- `_on_top_share(obj, ground)`: how much of a satin or fill lies on it.
- In `run()`: at least `ONE_CRUST_SHARE` 0.8 on top means no underlay. A satin with auto
  underlay gets "none", or a centre run if it is 4 mm or wider (our own caution, to hold long
  stitches). A fill with auto underlay gets none. Parts the user set an underlay on keep it.
  Borders half on fabric are unaffected.
- On the bench it hardly triggers (4 of 39 items lose 5-72 stitches), because the app
  already cuts lower layers out from under upper ones. It is for layered work: hand-drawn
  parts, details on top.

**Tests:** new `tests/test_one_crust.py` (5): satin on a fill sews exactly as with no
underlay; wide satin keeps a centre run; border half on fabric unchanged; fill on a fill
as with no underlay; the user's own choice wins. Full pytest: 647 passed (24.3 min).

**Bench** (`--no-ai`): mean 9.14 (9.14), no status or score changes.

**App check (Chrome):** sample, full front, T-shirt, no AI: 48,654 stitches, 11 trims,
yellow (two hoopings, big solid areas), same as before. Test project deleted (9 remain),
tab closed, server stopped.

**Picture:** `sew-out test/One crust - no underlay on top layers - before and now.png`
(not in git): a fill and a satin on a grey fill, 247 -> 198 stitches.

**Committed** locally. **Not pushed.**

**Next:** round 9, fill rows turned away from satins lying on them; sharp fill points
rounded (already built and tested in a scratch copy, 7 tests).
