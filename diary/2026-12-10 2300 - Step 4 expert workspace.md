# 2026-12-10 2300 - Step 4: expert workspace

**Asked:** Lauren: "build the next 5 steps". This is the last of the five rounds (ROADMAP
Step 4).

(Order note: this session's entries "2330 - Show more…" and "2350 - Checked in Chrome…" were
written earlier this evening, before "2055 - Contour and spiral fills", with times ahead of
the clock. Read them first; this entry is the newest.)

## Training (done first)

A training helper read Wilcom and Bernina help (same engine as Hatch), Ink/Stitch (ideas
only), Melco, Embird, Embrilliance and teachers' blogs, plus the transcripts already saved.
It found no new YouTube transcripts: yt-dlp isn't installed and the transcript sites
refused. Its notes are in research_notes/Step 4 expert workspace/notes.md, on Lauren's PC
only. The rules, so other sessions have them:

- **Direction lines in one fill:**
  - Each line is two points across the shape, and lines may not cross.
  - The stitches turn smoothly between lines; no help page says exactly how, so a
    gradual blend is the safe model.
  - If the lines can't be followed, the fill goes back to one direction with a plain
    message.
- **Ties:**
  - 0.5-1.5 mm, never over 2 mm (Wilcom's manual tie-off default is 2 stitches).
  - Parts under 1.5 mm wide and letters under 5 mm get a tiny tie.
  - Tie off before trims and colour changes, tie in after them, and never double up ties.
- **Trims:** jumps under 2 mm keep sewing, and travel hides under later stitching.
- **Stops:**
  - The user adds them by hand on a part, and each keeps its reason.
  - Wilcom: functions you add by hand you also keep by hand.
- **Styles:** a named set of some of the numbers. Numbers a style leaves out keep their
  value, and the app comes with starter styles.
- **Grid:** 10 mm squares with a 1 mm snap; hold Alt to place freely.
- **Mirror and repeat:** keep the colour order, so no extra thread changes are added.
- **Remove overlaps:** keep about 1 mm under the top part, and skip open fills and
  narrow parts. (Traced designs already never overlap; drawn parts can.)
- **Single-stitch edits:** they are lost when the part is rebuilt (Wilcom and Bernina both
  warn about this). This is expert-only and wasn't built this round.

## Built

- **Several directions** (card, next to "Turn the stitches"):
  - Drag lines across a fill. Double-click a line or press Backspace to take one away;
    lines that cross turn red.
  - Code: `turning.frame_across()` runs a smooth spine through the lines' middles, at a
    right angle to each line. The stitches are its normals, so they lie exactly along each
    line and turn smoothly between lines.
  - Measured on a curved banner: within 1 degree of each line, sewn in one piece.
  - Lines it can't follow fall back to the first line's direction, with a note.
  - "Turn the stitches" (one direction) clears the lines. The fill underlay crosses the
    top rows as usual.
- **Ties:**
  - tie_mm went from 0.7 to 0.8.
  - A 0.5 mm tie goes on parts under 1.5 mm wide and on letters under 5 mm, decided
    separately for the start and the end of each thread piece.
  - tie_passes (1-3) is new.
- **Thread ends and trims…** (Design menu) sets three numbers for the whole design:
  - lock stitch length, 0.5-1.5 mm;
  - back-and-forth passes, 1-3;
  - cut the thread on jumps longer than 1-10 mm.
  - "Automatic" removes them.
- **Stop before it** (Show more):
  - The colour is split there, and the machine stops at the same thread, written as a
    colour change. Every machine stops at one.
  - The colour list shows "Stop, then Isacord 1335", and the thread is kept.
  - If the part is already first in its colour, a note says the machine stops there
    anyway.
- **Styles** (Show more, "Use a style…" and "Save these as a style"):
  - Four starters: lighter fill for T-shirts, thick fill for towels, satin for caps,
    satin for small letters.
  - Lauren's own styles are saved on this PC (localStorage).
- **Design menu:**
  - Mirror left to right and top to bottom.
  - Repeat the design… (2-12 copies, gap, across or down). The copies keep the colour
    order, lettering stays lettering, and each copy picks its own start and end.
- **View menu:** Grid (G). Points placed with the pen, direction lines, the knife and fix
  an edge snap to 1 mm; hold Alt to place freely.

## Tests

New: test_direction_lines (4), test_ties_and_stops (3), test_mirror_repeat (4), all
passing. Full suite: 451 passed (16:31), then the restored test_whole_design plus
test_mirror_repeat: 14 passed, so 461 in all. (I had overwritten Step 2's
test_whole_design.py by mistake; it is restored from git and my tests moved to
test_mirror_repeat.py.)

Bench --no-ai: mean checks 8.93, the same as 20261210-210931. Every design's stitch count,
trims, short and hot numbers are identical.

## Checked in Chrome

- Used a banner and dot picture.
- **Direction lines:** three real mouse-drawn lines made 2,631 → 2,715 stitches, 0 trims.
  The stitches run across the band and fan round it.
- **Stop:** on the dot, the note shows.
- **Style:** "Lighter fill for T-shirts" gave rows 0.5 mm apart and kept the direction
  lines. Saving "My test fill" worked.
- **Grid:** shows.
- **Mirror:** top to bottom worked.
- **Repeat:** 3 copies, 274.6 mm wide, still 2 thread colours, hoop 8×12.
- **Thread ends:** 2 passes added 24 lock stitches.
- No console errors.
- **Clean-up:** the test project is deleted, the test style and grid setting are
  removed, Lauren's projects are untouched, and the server is stopped.
- **Pictures** (sew-out test/, not in git):
  - "Step 4 - banner with three direction lines.png";
  - "Step 4 - repeat, mirror, grid and a stop in the app.jpg".

## Not built from Step 4 yet

Curves in the pen, guides, align and distribute, single-stitch editing, and removing
overlaps for drawn parts. These are on TODO.

## State

All five rounds are committed locally as BookWorm824 (one commit) and are NOT pushed;
waiting for Lauren to say "push it". The sew-out test pictures and research_notes are not
in git.
