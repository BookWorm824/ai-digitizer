# 2026-12-15 0110 - Fill angle and sharp fill points (Embroidery Legacy round 9)

**Asked:** overnight, "keep moving through all the rounds". Round 9 of the Embroidery
Legacy list (rules 29 and 31).

**Training used** (transcripts reread):
- pHEsUIwDuyU 2:48-3:34: "I always try to not use a vertical stitch", nor horizontal,
  because the lettering's satins run that way; fill guidelines at 15 deg.
- GrBqFr0Rh7s 33:18, 35:02: "I'm not going to try to do any sharp angles with fills
  because I might risk overlapping the line"; "I try to avoid sharp points in fills".

**What changed**
- `stitch.satins_on_fills(objects, order)`: for each fill, the stitch directions (across
  the column, weighted by length) of satins of later colours lying at least half on the
  fill's silhouette (knocked-out or on top).
- `best_fill_angle(..., avoid)`: among the angles that need the fewest sections, if more
  than 30% of those satin stitches run within 15 deg of the preferred angle, the other
  angle is taken (when it is at least 10 points better). The angle the app shows for a
  fill (`edits.areas`, now given the sewing order) uses the same rule.
- `stitch.round_fill_points(poly)`: fill points sharper than 60 deg are rounded with a
  0.3 mm radius (a 30 deg point gets ~0.9 mm shorter); square corners, curves, notches and
  thin parts are untouched. It never splits a part, and if the rounded fill needs more
  sections than the drawn one, the drawn one is sewn. Lettering isn't rounded. Coverage
  (what hides travel) stays the drawn shape.
- First bench showed the rounding cost a trim on fish_bands@3.5 and 6 short stitches on
  gradient_sunset@10; the guards fixed the split case. The remaining fish_bands trim
  is a knock-on: a 12 mm² fill ends at a different spot, changing the route.

**Tests:** new `tests/test_fill_angle_and_points.py` (7). Full pytest: 655 passed; the 3
failures are round 10's tests, written ahead (file `tests/test_trims_and_cover.py`, not in
this commit).

**Bench** (`--no-ai`): mean 9.14 (9.14). Trims net -1; fish_bands@3.5 9.51 -> 9.36 (+1 trim,
above); gradient_sunset@10 short stitches 5 -> 9; mascot_bear@10 8.12 -> 8.16;
rainbow_swoosh and sample_badge @10 to 10.0.

**App check (Chrome):** sample, left chest, no AI: 6,763 stitches, 9 trims, same yellow
"big solid areas"; its fills keep 18 deg (nothing on them). Test project deleted (9
remain), tab closed, server stopped.

**Picture:** `sew-out test/Fill angle and sharp points - before and now.png` (not in git).

**Committed** locally. **Not pushed.**

**Next:** round 10: the trims warning in the check, and the appliqué cover sewn after the
details inside (both built and tested in a scratch copy).
