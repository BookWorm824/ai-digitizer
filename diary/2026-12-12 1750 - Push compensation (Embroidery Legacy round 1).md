# 2026-12-12 1750 - Push compensation (Embroidery Legacy round 1)

**Asked:** (still Lauren's 12-12 request) watch every Embroidery Legacy tutorial, learn, and
build it into the digitizer. Training is done (see "2026-12-12 1530 - Embroidery Legacy rule
sheet"). This is the first build round from it.

**Rule:** satin stitches push the fabric outward at a column's open ends, so a free end is
sewn about one stitch short (EL, shown on lettering at pHEsUIwDuyU 8:04: letter ends stop
just short of the baseline guide; Campbell measured 0.13-0.20 mm of push; our deep research
rated it "well supported"). Ends that join, tuck or mitre into another stroke keep their
length. Tapered tips push less.

**What changed**
- `config.py`: new rule `push_comp_mm` 0.2.
- `stitch.py`: `_push_short()` runs first in `stitch_satin`: each end flagged free is cut
  short by `push_comp_mm x min(1, end width / 2 mm)` (0.1 mm at 1 mm wide). Skipped for
  grown satins (`grow_mm`), or if it would remove more than 30% of the column.
- Where the "free end" flags come from (`obj["push"] = (start free, end free)`):
  - traced shapes, `classify.columns()`: from the skeleton's free ends; corner splits and
    tucked ends (`_end_under_through`) are not free.
  - letters, `lettering.py`: guide ends free, tuck and miter ends not; dots free both ends.
  - outline webs, `stitch._outline_satin`: only loose ends (degree 1, no extension, no
    bevel).
- `sequence.py`: joins between satin letters (and between small blocks) allow
  2 x push more open ground. Without this, "TENNESSEE" went from 1 trim to 4 because the
  shortened ends pushed letter gaps just past the 1.5 mm join limit. The gap that shows
  once sewn is the drawn one, so this is fair.

**Tests:** new `tests/test_push_comp.py` (6 tests: free end vs joined end, no flag / push off,
narrow column, traced bar and T flags, letter I shorter by 0.15-0.45 mm overall, E arms
joined at the stem). Full pytest: 577 passed (13 min).

**Bench** (`--no-ai`, run 2026-12-12 evening): mean 9.09 (before this round 9.10).
- Fewer trims on lettering: tennessee_bold@2.25 56 -> 47 trims (7.57 -> 8.18),
  tennessee_original@3.5 82 -> 76 (7.26 -> 7.58), small_text@3.5 45 -> 40,
  script_bakery@10 48 -> 45.
- varsity_outline@3.5 9.92 -> 8.42: a red "thread piles up" warning. The same 1 mm square
  had 10 layers before this round (a sharp turn in an outline); push made the spot one
  square bigger, enough to warn. Added to TODO as its own fix.
- rainbow_swoosh@3.5: 1 stitch now just over 7 mm (10.0 -> 9.9).

**App check (Chrome):** sample logo at left chest, no AI: stitches made with no errors
(6,829 stitches, 8 trims, the usual yellow "big solid areas" note). Test project deleted,
tab closed, server stopped.

**Picture:** `sew-out test/Letter ends and push - before and now.png` (not in git): letter
stems before reach the red baseline and cap line; now the free ends stop just short.

**Committed** locally with the 1530 rule-sheet entry, TODO and ROADMAP (new section "Lessons
from the Embroidery Legacy channel" listing the next rounds). **Not pushed.**

**Next:** round 2, satins at least 1 mm (lettering narrow 0.8 -> 1.0, classify BAR_MIN 0.75
-> 1.0, END_MIN 0.6 -> 1.0), tilt thin satins, run letters to their tips. Training for it is
in the rule sheet (topic C). Then junction underlay and the underlay spacing round.
