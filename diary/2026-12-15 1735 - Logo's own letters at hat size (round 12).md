# Logo's own letters at hat size (round 12)

- When: 2026-12-15 1315-1735
- Who: Claude Opus 5.5, the Embroidery Legacy rounds session
- Asked: Lauren, on round 11: "this is still not right", then "all of it".

## Training first
- Helper read the earlier notes (Building rebuild for caps, Serif satin lettering, Custom
  lettering to satin, Small size declutter, Cap size tutorials), saved Campbell transcripts
  (Ep. 53, 57, 249, 266, DecoNetwork small-lettering webinar), ASI / Impressions, the Johns
  Hopkins embroidery style sheet, a font-hinting guide. Notes:
  `research_notes/Whole logo at hat size/notes.md` (Lauren's PC only).
- Main finding: nothing said how heavy a customer's letters must stay, so the app sewed a
  heavy Clarendon-style TENNESSEE with 1.0-1.2 mm strokes: a different font. Rules: a font
  reads as itself by weight, thick/thin, serif reach and letter widths (rule 1); stems at
  the art's width, ~1.4-1.7 mm at 6.5 mm (2); feet reaching ~1 mm past the stem in the
  stem's own satin (4); tips 1 mm apart, shorten tips rather than respace (5); each letter
  keeps its art width (6). Building rules 11-15 and small text / divider 17-18 for later.
  Several numbers are the helper's inference (marked in the notes).

## Done (code)
- `lettering.register`: each retyped serif letter is moved (up to 0.3 H) and widened
  (0.85-1.27x) to cover its traced letter best. The word set evenly across a line put the
  T 1.4 mm off the logo's T.
- `lettering.fit_to_glyph`: every satin stroke looks across itself for the nearest traced
  ink; its middle follows the ink's middle (median-smoothed), its rails the ink's edges
  less the pull allowance (so it sews at the logo's width); reach grows near free ends
  (serif feet); ink running into another stroke counts as unknown and is filled in from
  neighbours; free ends past the traced stroke are cut back.
- Each letter fits only its own traced letter, kept `LETTER_GAP_MM` 1.0 from the next one.
  Satin from fitted letters carries `open_mm` 0.5: the sequencer cuts any thread that
  would cross more open fabric than that (round 11's S-S-E threads came back otherwise).
- Placements keep their traced letters (`glyph`, `glyphs`) through `fit_box`,
  `_as_narrow` and `classify._whole_lines` (`_keep_ink`).
- Serif wordmarks only (`fits_glyphs`): fitting small block text added 12 trims, no gain.
- Tried and dropped: shrinking the traced outline by the pull allowance before fitting
  (hairlines vanished, the original's N slid onto its diagonal); bigger divider dot (it is
  already a 1.5 mm round satin dot; the preview just draws the pull allowance).
- Tests: `tests/test_logo_letters.py` (7).

## Results
- pytest: 672 passed (30 min).
- Bench 20261215-170149 (no AI): mean 9.12 -> 9.13. tennessee_bold@2.25 8.09 -> 8.19,
  bold@3.5 8.73 -> 8.67 (trims +2), original@2.25 +1 trim, original@10 +4 trims.
  Left chest Tennessee results otherwise identical (the word isn't retyped there).
- Pictures (not in git): `sew-out test/Logo's own letters at hat size - before and now.png`,
  `sew-out test/Whole logo at hat size - artwork, round 11, now.png`.
- No Chrome app check: the sample logo has no serif lettering, so nothing there changes.

## Still not right (honest)
- Building at hat size: tower tops and clock simplified away from the art; lines lighter
  than the art's; the detailed original's walls still break up. Next round.
- MICROBIOLOGY is 2.9 mm and already bold runs; looking like the art needs it enlarged to
  4-4.5 mm (layout change: Lauren's call). EST. 1794 line is left out at hat size.

## State
- Committed locally, not pushed.
