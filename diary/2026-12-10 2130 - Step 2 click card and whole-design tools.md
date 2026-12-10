# 2026-12-10 2130 - Step 2: click card and whole-design tools

**Asked (Lauren):** "Start Step 2" (ROADMAP.md Step 2: the click card and whole-design tools).

## Training first
- Earlier notes in `research_notes/Manual editing/` (Hatch, Embrilliance, Wilcom editing).
- A helper filled the gaps in `research_notes/Manual editing/step2_gaps.md` (on Lauren's PC
  only). YouTube now blocks automated transcript reading ("Sign in to confirm you're not a
  bot"), so the video side came from the 29 transcripts already saved, plus official help
  pages (Wilcom, Bernina/Hatch, mySewnet, Melco, Embird, Embrilliance, Ink/Stitch ideas only).
- Numbers used: satin 1-7 mm, split satin 7-10 mm, fill above (hand satin now capped at
  10 mm); fills at 0/90 degrees on big areas sink into the weave (warning while turning);
  Ink/Stitch-style "test run" = show what will go before removing tiny pieces; density map
  idea from Embrilliance (red at 6 layers); trims over about 3 mm.

## Built
- **Click card** (click any part): "Sewn now" line, Stitch look (Smooth and shiny / Flat
  and woven / Outline only / Don't sew; bad choices greyed out with a plain reason), Turn
  the stitches (drag handle over the part, snaps to 15 degrees, Shift for 1, Back to
  automatic), thread colour chips (pick another design thread = use one thread for both),
  Back to automatic for the part. Engine: new edit types `look` and `angle`
  (app/pipeline/edits.py), failed choices come back as notes and are taken off the undo list.
- `edits.find` now prefers the part a click is inside over a thin line just beside it.
- **Problems list**: messages carry `spots` (mm boxes); "Show me" zooms there and rings it.
- **Thread piling up** check (validate.layers_map / dense_spots, 1 mm grid). Limits come
  from Lauren's production DST files (summary numbers only): median file reaches about
  4 layers (99th percentile), a few small spots 6-7. So warning at 7, red at 9; 2 of 54
  production files have a 7-layer spot, none a 9. Our 4 test logos: none.
- **Remove tiny pieces** (right panel and Design menu): 1.5 / 2 / 3 mm, the pieces that will
  go are ringed in red first; lettering is never taken. Edit type `tiny`.
- **Live cost**: after each change (and undo/redo) the status bar says what it cost or
  saved, e.g. "Remove tiny pieces: -16 stitches - -2 trims".
- **Realistic view on/off** (button, View menu, key R): off = each stitch as a thin line,
  hops dashed.
- **First-use tips** with "Don't show tips" (stitch screen, card, turning).
- **Softer/denser** warning text at either end of the slider.
- **Tidy sewing order** (Design menu): explains the order and counts. The order is already
  rebuilt tidily after every change; it becomes a real reset once Step 3 adds hand reordering.
- **Threads I own** (Settings): type or paste thread numbers per brand; colours are matched
  from her threads, or marked "(to buy)" when none of hers is close (Lab difference > 20).
  New endpoints `GET /api/threads/{brand}` and `POST /api/threads/{brand}/owned`.

## Checked
- In the app (browser pane): card, greyed satin with reason, turning to 90 degrees (stitch
  directions confirmed: 3,317 of about 4,200 long stitches now at 90), Show me ring, tiny
  pieces preview and removal with the cost line, realistic view off, R key, tidy order,
  Threads I own save/match/clear (cleared again afterwards; her settings are as before),
  undo of my test edits on the sample project. No console errors.
- Tests: new `tests/test_whole_design.py` (10), 8 click card tests, a balanced-HTML test.

## Results
- Full pytest: **406 passed** (11 min 26 s).
- Bench `--no-ai`: stitches and trims identical for every design and size (Step 2 doesn't
  change automatic stitching). Mean checks 8.93 vs 8.96: only because the new thread-piling
  check flags two 10 in designs: varsity_outline (2 spots, about 11 layers) and mascot_bear
  (1 spot, about 9). These look real (none of Lauren's 54 production files reaches 9);
  added to TODO to fix.

## State
Committed locally, **not pushed** (push only when Lauren says). Picture for Lauren:
`sew-out test/Step 2 - click card and whole-design tools.png` (not in git).

## Next
- Step 3 ("Show more"), when Lauren says.
- From training, not done yet: touching areas' fill angles at least 45 degrees apart;
  whole-design "use one thread for both" outside the card.
