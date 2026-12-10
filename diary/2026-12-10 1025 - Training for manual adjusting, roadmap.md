# 2026-12-10 1025 - Training for manual adjusting, roadmap

**Asked (Lauren, several messages):**
- "Build this out to the ultimate digitizer program - I still want AI to digitize, but I
  want the option to adjust manually - but we need to make it dummy proof."
- Sent hatchembroidery.com, embrilliance.com/welcome-to-embrilliance-ag, and the
  embroiderylegacy.com digitizing and Design Doodler pages ("more features to add").
- "Beginner friendly - but we want this to be the most powerful digitizing software."
- "Build this more as computer software rather than web based."

**Did:**
- Looked at today's Stitch screen. Clicking a part offers change colour, outline only or
  delete; there is undo. Edits are a replayable list in `app/pipeline/edits.py`.
- Every edit re-runs the whole pipeline (about 10 s on the sample). Fast edits need caching.
- Training session (two helpers):
  - 29 tutorial transcripts on fixing auto-digitized designs: Hatch/Wilcom, Embrilliance,
    PE-Design, Chroma, Ink/Stitch, Embroidery Legacy.
  - About 30 help and product pages, including all four sites Lauren sent.
  - About 65 sources on embroidery guardrails and beginner-friendly design.
  - Notes are in `research_notes/Manual editing/` (editing_tools.md, guardrails.md,
    transcripts/), on Lauren's PC only.
- Wrote `ROADMAP.md` (draft for Lauren's OK), with steps:
  1. A real program window with menus, a Wilcom/Hatch-style workspace and fast edits.
  2. The simple click card: stitch look, turn stitches, colour, back to automatic, tidy
     order, remove tiny pieces, problems list with Fix it, live cost.
  3. "Show more": exact settings, sequence list, start/end, reshape, knife, a draw-it pen.
  4. Expert workspace: point-by-point digitizing and every setting.
  5. New stitch features, ranked (contour/offset fills, Knockdown, per-side pull,
     lettering on arcs, appliqué, multi-hooping...).

**Key findings for other sessions:**
- Teachers' most common fixes after auto-digitizing, in order: sewing order, deleting,
  stitch type, angle, density, reshaping, merging colours, fabric settings, start/end and
  trims, overlaps.
- Guardrails come in three kinds: machine limits always enforced; quality limits
  auto-fixed for beginners and overridable by experts (overrides printed on the
  worksheet); style is free.
- Embrilliance's "AG" page is only a welcome page for the Applique Getaway event.
  Embrilliance has no auto-digitizer.
- Design Doodler ($399.95) lets you draw or trace with a pen and applies safe stitch
  settings.

**Git:** nothing committed. Uncommitted: ROADMAP.md, diary/TODO.md, this entry and the
earlier 12-10 entry.

**Next:** Lauren OKs the roadmap. Then Step 1, starting with a short training session on
desktop editor layout and on speed.
