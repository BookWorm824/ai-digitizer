# Work so far (catch-up summary)

- When: written 2026-12-04, covering 2026-11-19 to 2026-11-26
- Who: Claude Opus 5.5, the original build session
- Asked: build the AI Embroidery Digitizer from BRIEF.md, then keep training and improving it
  until its files are good enough to sew for customers.

## Done (see `git log` for detail)
- 11-19: phases 1-5 of the brief: stitch engine, local web app, ChatGPT clean-up (uses the
  ChatGPT plan, no API key), stitch quality and thread preview, in-the-hoop projects.
- 11-20: rebuilt stitch decisions on professional practice; lettering tool (retype words in
  an embroidery font); training bench (`tools/bench.py`); learned from the user's real
  production DST files (`tools/study.py`): fill rows ~0.2 mm apart, ~60% satin, ~3 trims
  per 1,000 stitches.
- 11-21: cap-size work: fine pen drawings simplified for their size, words sewn whole from
  the centre out, solid roofs, small lettering retyped whole.
- 11-26 (commit 94f8458, pushed): rings and round borders as their own objects
  (`app/pipeline/rings.py`), monogram retyping, travel kept off finished fills (fewer
  visible jumps, badge trims back to 4-5), script counters reopened, thin-letter spacing,
  outer outlines as satin, detail runs at left chest, word recognition ~5x faster. 13 bench
  designs now (`tools/make_bench_designs.py`), not just the Tennessee logo.

## Results
- Tests: 360 pass. Bench AI run 20261126-150823 is the pushed state (vision mean ~6.5/10).

## State now
- Pushed to origin/main up to 94f8458.

## Still weak
- The monogram's R at cap size (merges with the M, chopped arm satins).
- Traced serif lettering (TENNESSEE) is still sewn as fill, not satin.
- Frosting concave corners on the bakery design; the bakery 'mi' mark.
