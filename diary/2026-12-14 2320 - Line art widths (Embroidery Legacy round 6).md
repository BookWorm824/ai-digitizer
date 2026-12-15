# 2026-12-14 2320 - Line art widths (Embroidery Legacy round 6)

**Asked:** Lauren, going to bed: "keep moving through all the rounds". Round 6 of the
Embroidery Legacy list.

**Training used** (rule sheet 7, 77; transcripts reread):
- xKr_22sUiPY 19:16-19:37: after branching an outline, "that 1 mm stitch is a little bit
  too thin", made 1.4 mm, "a thicker border around the outside".
- 8uG7nanQapU 36:47-37:04: 1 mm satin round a fill on a hat came out, but "in production I
  ... would increase the width to probably about 1.5", so registration is always right.
- GrBqFr0Rh7s 1:02:33 and RhBw5NaR6AI 1:18: 2 mm steil for cartoon ink outlines; "it's going
  to look pretty thick on the screen but it's not going to be that bad".
- Production files (tools/study.py summary, 66 files): narrowest satin (p10) median 1.32 mm,
  typical satin 2.19. Ours (last study): narrowest 1.44, typical 1.66.

**What changed**
- `config.RULES["satin_net_min_mm"]` 1.1 -> 1.3: an outline web drawn bold is sewn as satin
  at least 1.3 mm wide (the code's fallbacks updated to 1.3 too).
- `classify._outer_heavier()`, called in both paths of `_web_weights` before `_uncrowd`:
  in a drawing that encloses something (its filled silhouette at least 1.5x the line
  area), satin lines lying along the silhouette's outer edge (6 of 7 points along their
  middle within half their width + 0.35 mm) are sewn at least `OUTER_LINE_MM` 1.5 mm.
  Lone lines, open scribbles and lines loose inside a shape keep their width; crowded
  lines still go to running stitch.
- First version thickened lone lines (caught by test_deep_dive's 1.2 mm bar) and lines
  floating inside a ring (own test); both fixed by measuring on the filled silhouette.

**Tests:** new `tests/test_line_art_width.py` (6): floor 1.3; a box outline with a middle
line gets 1.5 outside, 1.3 inside; a drawing already 2 mm keeps 2; the redrawn path too;
a line loose inside a ring isn't outer; a lone line keeps its width. Full pytest: 636
passed (24.5 min).

**Bench** (`--no-ai`): mean 9.13 (9.12). tennessee_bold@2.25 8.17 -> 8.41. Stitch counts up
a little where outlines thickened (tennessee_original@10 +784). varsity_outline@3.5 stays
yellow (9.9) but gains a yellow 8-layer pile-up from the heavier outside lines; its other
note ("3 tiny details left out") was already there. Checked by switching each change
off in turn. Added to TODO beside the other sharp-turn pile-ups.

**App check (Chrome):** sample at hat front size, T-shirt, no AI: green "Ready to sew",
3,848 stitches, 4 trims. Test project deleted (her 9 remain), tab closed, server stopped.

**Picture:** `sew-out test/Line art outlines - before and now.png` (not in git): bench
previews of the Tennessee logo at hat size and the mug line drawing at left chest.

**Committed** locally. **Not pushed.**

**Next:** round 7, ties a stitch or two inside the shape, never at a tip.
