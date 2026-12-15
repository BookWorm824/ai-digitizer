# 2026-12-14 2330 - Pull allowance by fabric (Embroidery Legacy round 5)

**Asked:** Lauren: "Go to round 5". Later, going to bed: "keep moving through all the
rounds" (rounds 6-10 overnight, local commits, no push).

**Training used** (rule sheet 46; transcripts reread):
- 6kfxsdMTurQ 6:16: in EL's own file a 4 mm satin measures "pretty much exactly 4.4 mm
  with the pull compensation ... a 4 mm stitch with 2 [0.2] mm of pull comp on either side".
- bhju-sCb8sg 1:47-1:54: software sets pull comp from the fabric recipe, "2 to 4" (0.2-0.4
  mm) exaggeration in the stitch direction.
- 3xpLqGkHHQM 10:36 and qoZg1c6UwEI 12:59: "the wider the stitch, the more it pulls in";
  pull comp is adjusted by stitch width as well as fabric.
- qRsttM1sOtY 45:03: tiny stars get 0.1 or none.

**What changed** (`stitch.stitch_satin`): per-side pull allowance was
`min(0.5, fabric + 0.05 x width)` (our own research guess), so a 4 mm cotton satin sewed
4.8 mm and a 3 mm T-shirt satin 4.0. Now `min(0.5, fabric + 0.05 x (width - 5 mm, if
wider))`: everyday columns get exactly the fabric's amount (Wilcom's table, already in
the presets), wide ones a little more. The scale-down under 2.5 mm, the per-edge hold
over earlier stitching, the user's own value and lettering's comp_scale are unchanged.
New constants `WIDE_PULL_FROM_MM` 5.0, `WIDE_PULL_PER_MM` 0.05.

**Tests:** 4 new in `tests/test_pull_per_side.py` (4 mm cotton sews 4.4; 2.5-5 mm columns
on five fabrics get exactly the fabric's amount; wide columns more but at most 0.5 a side;
narrow less). `test_quality.py::test_satin_top_zigzags_edge_to_edge_with_pull_compensation`
had the old formula written in; updated. Full pytest: 629 passed + that one, which passes
after the update (test_quality 68 passed).

**Bench** (`--no-ai`): mean 9.12, unchanged; stitch counts barely move.
- varsity_outline@3.5 red -> yellow (9.9): its pile-up dropped under 9 layers.
- gradient_sunset@3.5 green -> red (8.48): a pile-up of about 9.9 layers where the black
  outline turns over the two orange fills. Probed with the old and new formula: the
  spot is 9.94 layers deep in both. In the old run its patch of cells over 7 layers was
  3 cells, one under the check's 4-cell minimum, so it went unreported; now it is 4.
  Not new thread, a spot now counted. Added to TODO next to the other pile-up item.

**App check (Chrome):** sample, left chest, T-shirt, no AI: 6,745 stitches, 9 trims,
yellow only for "big solid areas". Test project deleted (her 9 remain), tab closed,
server stopped.

**Picture:** `sew-out test/Satin pull allowance - before and now.png` (not in git):
2/3/4/6 mm satins on cotton and T-shirt with their sewn widths.

**Committed** locally. **Not pushed.**

**Next:** round 6, line-art satins at least 1.3 mm, main outlines heavier.
