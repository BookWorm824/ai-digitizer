# Traced letters to satin tried, bean runs kept

- When: 2026-11-27 (written up 2026-12-04)
- Who: Claude Opus 5.5, the original build session
- Asked: "continue improving"

## Done
- Training session first: 12 YouTube transcripts on hand-digitizing custom lettering.
  Lessons: one column plan per letter shape; split the outline only at sharp inside
  corners; overlap joins 0.3-0.5 mm; slab serifs as their own short columns.
- Tried rebuilding traced serif letters as satin columns (draft `retrace.py`, using the
  built-in block font's stroke plan snapped to the customer's outline). Covered 96-99% of
  each TENNESSEE letter, but stitched it looked busier than fill (spikes where the T's bar
  meets the stem, seams between columns). AI score 5.4 vs 6.4 for fill. **Removed from the
  repo.** The draft lives only in that session's temp scratchpad (may be gone); notes are in
  `research_notes/Custom lettering to satin/attempt-2026-11-27.md` on Lauren's PC
  (research_notes is gitignored, so other computers don't have it).
- Kept: lines drawn from 0.6 mm wide now sew as bean (triple) runs instead of two plain
  passes (`BEAN_FROM_MM = 0.6` in `app/pipeline/classify.py`, `add_network`). Satin still
  starts at 0.8 mm.

## Results
- Tests: 360 pass. Bench run 20261127-113206: bear's muzzle and mouth no longer vanish at
  cap size; most designs changed under 3% in stitches, no extra trims; faithful Tennessee
  at cap +14% stitches (checked by eye, fine).

## State now
- The bean-run change in `app/pipeline/classify.py` is **not committed**. The user was asked
  "push it or keep improving?" and has not answered yet.
- `sew-out test/` holds before/after pictures showing the customer's logo: never commit it.

## Next
- If resumed: smoother satin rails, clip cross lines at joins, serifs as their own columns,
  one stitch direction per column; compare with fill on several wordmarks, per word
  all-or-nothing.
