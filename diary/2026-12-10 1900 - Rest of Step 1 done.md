# 2026-12-10 19:00 - Rest of Step 1 done

**Asked:** Lauren: "Keep going with the rest of Step 1". The five items left were redo,
autosave and crash recovery, trims and sewing time in the status bar, drag and drop from
File Explorer, and a one-time step to make Actual size exact.

## Training first
A helper read Wilcom, Hatch, Embrilliance, Embird, Chroma and Inkscape help pages, Wilcom
blog posts and forums. Notes with links are in `research_notes/Desktop program/step1_rest.md`
(gitignored, on Lauren's PC only). Main points:

- **Sewing time.** Wilcom's run-time settings are per machine: speed, a slow-down for long
  stitches, trim time, colour-change time and stop time. Wilcom's blog figures are 750 stitches
  a minute, about 4 s a trim and 6-9 s a colour change on multi-needle machines. A one-needle
  home machine takes 1-2 minutes a colour, because you rethread by hand. Hatch and
  Embrilliance show no sewing time at all.
- **Redo.** Hatch and Wilcom use Ctrl+Y; Inkscape takes Ctrl+Y and Ctrl+Shift+Z and has a
  clickable history list.
- **Autosave.** Wilcom and Hatch save a recovery file every few minutes and offer it after a
  crash. Users complain that autosave was never switched on, and that a damaged recovery file
  can crash the program again.
- **Drag and drop.** It is barely documented. In mySewnet and PE-Design a dropped design is
  added to the open one, and the usual idea is that a dropped picture becomes a backdrop.
- **Real size.** Hatch, Wilcom and Embird have you measure a box on screen with a ruler and
  type in the size. In Embrilliance you move a slider against a ruler. None uses a card.

## What I did (web/app.js, web/index.html, web/style.css, app/desktop.py, app/pipeline/__init__.py)
- **Undo and redo:**
  - `change(label, fn)` saves the choices before each change; `undo()` and `redo()` go back
    and forward through them, up to 50 steps.
  - Every Stitches-screen change goes through it: size, density, colours, blank areas,
    words, ChatGPT planning, the one-click fixes, and the click edits.
  - Shortcuts are Ctrl+Z, and Ctrl+Y or Ctrl+Shift+Z. The Edit menu says "Undo: Bigger".
  - There are ↶ Undo and ↷ Redo buttons, and an Undo button on the error box.
  - The steps are saved with the project (`past` and `future` in its settings), so they still
    work after reopening.
- **Saving and crash recovery:**
  - The project was already saved after every stitch. Now the status bar says "Saved".
  - The last project id is remembered, and screen 1 offers "Pick up where you left off".
  - `desktop._mark_open()` / `_mark_closed()` write and remove `open.flag` in the data folder.
    If it is still there at start-up, `Bridge.closed_badly()` is true and the offer says the
    program closed unexpectedly and the design was saved.
- **Status bar:**
  - The bar now shows trims and "about N min to sew". The side panel lists trims.
  - New `sew_minutes()`: stitches ÷ 650 a minute, plus 4 s a trim, plus 30 s a colour change.
    The 30 s is a middle figure between multi-needle and home machines. It used to leave
    trims out.
- **Drag and drop:**
  - A drop anywhere in the window works, with a full-window "Drop your picture" cover.
  - On screen 1 the file becomes the picture. Elsewhere it starts a new design, with a toast
    saying the last one is in My projects.
  - BMP, GIF, SVG and AVIF are turned into PNG in the page. Machine files get a plain "not
    ready yet" message.
  - pywebview's Edge window doesn't block dropped files (checked in its source).
- **Actual size made exact:**
  - View > "Make Actual size exact…": hold a bank card (85.6 × 54 mm) to the screen and
    slide, or measure the box with a ruler and type the inches.
  - Kept per screen size and Windows scale (`screenScale` in the page's local storage).
  - A toast offers it the first time Actual size is used on a screen that hasn't been checked.
  - Inch rulers show along the top and left at Actual size.

## Checks
- In the browser pane:
  - The resume box appeared, and opening the design worked.
  - Bigger, then Fewer colors, then Undo ×2, Redo ×2 (Ctrl+Y and Ctrl+Shift+Z) gave the
    right size and colours each time.
  - The undo steps came back after reopening the project.
  - A dropped SVG on the Stitches screen started a new design with drawing.png.
  - A dropped .pes gave the message.
  - In the card dialog, typing "3 in" grew the box correctly.
  - The rulers drew at Actual size, and there were no console errors.
- Not tested: a real drag from File Explorer into the program window. Lauren's own window
  was open (pythonw, pid 44808), so I didn't open a second copy or touch hers.
- Tests: 7 desktop tests (new: crash note, every `$('#id')` in app.js exists on the page,
  undo steps saved with a project) and a sewing-time test.
  **Full pytest: 387 passed in 8:29.**

## State
Nothing committed or pushed: only when Lauren says. `ROADMAP.md` Step 1 is updated, with
"Later, from this training" ideas: an undo history list, sewing time per machine, and a
dropped picture as a backdrop. Step 1 is complete once pushed.
