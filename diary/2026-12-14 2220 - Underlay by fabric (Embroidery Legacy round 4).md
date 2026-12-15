# 2026-12-14 2220 - Underlay by fabric (Embroidery Legacy round 4)

**Asked:** Lauren: "Go to round 4".

**Training used** (rule sheet 38, 41, 42, 44; transcripts reread at these moments):
- nf-5dk6JKTY 6:20-7:07 (sweatshirt): perpendicular fill underlay about 2-2.5 mm apart is
  "a waste of stitches", it adds count without holding better; 12:08 he redid it at 5 mm.
  Same video 7:14 and 12:16: keep an edge run to secure the area. Rule 38 overall: 3-5 mm
  (3 mm in four videos, 4 in two, 5 in one). Earlier research: production files 3-4 mm.
- nLnYwLh9e44 13:40-14:04: EL's fill underlay "offsets itself a little bit" instead of
  lying exactly across the fill, because on milled (knit) fabric square underlay sinks
  into the lines of the knit. No number given; 15 degrees is our figure.
- 2P68985-Zak 44:15-45:13 (sweater): satin and steil underlay switched from contour (edge
  runs) to parallel (one zigzag pass), because contour stitches can show outside the
  satin; small satins get a centre run.
- Caps (batch 1 notes, b01 V5-V9): edge runs fine on stiff buckram caps; on soft or foam
  caps they bubble or get pushed outside by the curve; zigzag is the safe choice.

**What changed**
- `config.UNDERLAY_LEVELS`: fill underlay rows heavy 3.0, medium-heavy 3.5, medium 4.0 mm
  (were 2.5 / 3.0 / 3.5). Light and none unchanged.
- New rules: `underlay_turn_deg` (0; 15 on T-shirt, polo, hoodie, fleece, beanie) and
  `satin_edge_underlay` (True; False on those knits and on soft hat).
- `stitch.underlay_angle()`: the fill underlay is turned by `underlay_turn_deg`, toward
  whichever side lies further from straight up and down (the knit's lines). Turning
  fills turn their across-rows underlay the same amount.
- `stitch_satin`: new underlay kind `zigzag`, one loose zigzag (points 2 mm apart) inside
  the edges; columns at least `satin_zigzag_mm` wide get a second pass back, crossing the
  first. Chosen automatically in place of `edge` / `edge_zigzag` when the fabric says no
  edge runs. A user's own choice always wins; "Zigzag only" added to the underlay menu,
  and the "Satin for caps" starter style now uses it.
- Fill edge runs are kept on knits (nf-5dk6JKTY keeps them on a sweatshirt).

**Tests:** new `tests/test_underlay_fabric.py` (33 incl. parameters): every fabric's rows
3 mm+ apart; knits and soft hat get zigzag satin underlay, denim / structured hat /
cotton keep edge runs; the wide column's second pass doesn't retrace the first and ends
where it began; 2 mm columns still a centre run; the user's own choice wins both ways;
knit fill underlay at the turned angle (fill at 0, 30, 90 degrees), woven square.
`test_quality.py` spacing values updated.
`test_handwork.py::test_drawn_fill_in_the_app_thins_what_is_under_it` failed (square
added 168 stitches, limit 150). Probing showed the limit was a poor stand-in: the same
test gives +71, +122, +168, +170 with old/new spacing and turn on/off, because on an 8 mm
hole the row ends at its edge cost about what the hole saves. The test now checks what it
means: no stitches of the fill underneath are left inside the square (20 before, 0 after),
plus a looser < 250 limit. Full pytest: 621 passed + that one, which passes after the
rewrite.

**Bench** (`--no-ai`): mean 9.12, unchanged. Stitch counts mostly down (sample_badge@10
49,738 -> 48,624, mascot_bear@10 71,656 -> 70,689, rainbow_swoosh@10 36,535 -> 35,995).
mascot_bear@2.25 9.72 -> 9.42: short stitches 14 -> 29; all are 0.29-0.30 mm on the inside
edge of the brown outline satin, right on the 0.3 mm line, the same kind both runs, so it
is measuring noise from shifted row phase. Note the bench sews 2.25 in on the structured
hat and the rest on T-shirt.

**App check (Chrome):** sample, left chest, T-shirt, no AI: 6,745 stitches (6,829 in
round 1's check), 9 trims, yellow only for "big solid areas" as before; "Zigzag only"
shows in the underlay menu. Test project deleted (her 9 remain), tab closed, server
stopped.

**Picture:** `sew-out test/Underlay on T-shirts - before and now.png` (not in git).

**Committed** locally with TODO and ROADMAP. **Not pushed.**

**Next:** round 5, pull compensation without the extra +0.05 x width term.
