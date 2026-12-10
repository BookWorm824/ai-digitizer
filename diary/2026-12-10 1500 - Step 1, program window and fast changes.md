# 2026-12-10 15:00 - Step 1: program window, workspace, fast changes

## Asked
Lauren: "Yes, start Step 1" of ROADMAP.md (its own program window, menus, a Wilcom/Hatch
style workspace, and fast changes). Also: "send out agents to reddit, fb, ig etc to see what
embroidery people and digitizers biggest complaints are that use these programs and wish
items are".

## Training first
Desktop layout notes are in `research_notes/Desktop program/notes.md` (gitignored). Main
points:
- Hatch, Wilcom, Embrilliance, PE-Design and Embroidery Legacy all put tools left or top, the
  design in the middle, and sequence/properties on the right, with a status bar below.
- The usual keys are 0 = fit, 1 = actual size, Z / Shift+Z = zoom.
- A hidden panel is the most common beginner panic.

pywebview 6.2 notes:
- Native menus can't show shortcuts or grey out items, so the menus are drawn in the page.
- The default private mode wipes saved settings every run.
- pythonw has no console, so printed output goes to a log.

## What I did
**Fast changes** (`app/pipeline/__init__.py`):
- `run_pipeline(reuse=True)` keeps the picture work (intake through classify, plus the AI
  plan and review) for the last 4 picture+settings combinations.
- An edit is then applied to a copy, so only edits, stitching and export run again.
- `files_later=True` returns the result without writing anything. `result["_write_files"]`
  saves the preview PNG and every machine file afterwards.
- Only the server uses these two options; the bench and the tests stay fresh.

**Server** (`app/api/server.py`):
- The job is "done" as soon as the stitches are ready, then the files are saved.
  `_finish_files` swaps in the finished result; `_files_job` makes download, zip, worksheet,
  mock-up, preview, dieline, extras and save-project wait for the files (up to 180 s).
- Screen files are now sent with `Cache-Control: no-cache`. Without it the window kept
  yesterday's app.js after an update.

**Clean-up** (`app/cleanup.py`): the polished picture is reused instead of calling the API
again on every change.

**Screens** (`web/`):
- Download shows "Saving your file…" until the files are ready.
- Menu bar: File / Edit / View / Design / Help, with shortcuts and greyed-out items.
- Keyboard shortcuts: Ctrl+N/O/S/E/P/Z, Z, Shift+Z, 0, 1, Space, [ ], Esc, F1, F11.
- Stitches screen as a workspace: a sewing-order list on the left (click a colour to fade
  the rest and trace its stitch path), scroll-wheel zoom around the mouse, drag to pan, a
  Fit/zoom box, the settings on the right, and a dark status bar along the bottom (hint,
  size, stitches, colours, zoom).
- Messages ("toasts") that come and go.

**Program window** (`app/desktop.py`, `app/__main__.py`):
- `python -m app` now opens its own window: a WebView2 window with our icon and taskbar ID.
- Only one copy can be open at a time (named mutex).
- Remembers the window size and position, dropping a position that's no longer on any
  screen.
- The server stops when the window closes.
- Falls back to the browser if WebView2 is missing.
- Files are saved with Windows' own Save box (`Bridge.save_as`), followed by "Open it" /
  "Show the folder".
- `--browser` gives the old behaviour; `--no-browser` only runs the server (used by
  launch.json).

**Other files:**
- `start.bat` now opens the window with pythonw (the black window closes by itself).
- On first run it makes a desktop and Start Menu shortcut with `web\digitizer.ico`, once
  only (marker `.venv\shortcuts.made`).
- `pywebview>=6.2,<7` added to requirements.txt.

**Bug found and fixed:** the window helper had a public `window` attribute. pywebview walks
every public attribute of the js_api object, went into the .NET WebView2 objects and froze
the whole program, server included. Everything that isn't an action is now private, and a
test guards it.

**Complaint research:**
- Reddit refused all automated reading, so that helper used Hacker News, Ink/Stitch GitHub
  and review sites instead.
- The forums/reviews helper read about 205 comments (YouTube comments, Trustpilot, Pulse
  forum, excerpts).
- Both are summarised in ROADMAP.md ("What embroiderers complain about and wish for").
- Facebook: 47 threads, about 600 comments, read only. Its top items are the same as the
  others (price, learning curve, auto quality, crashes). New wishes: a free one-file trial,
  a check before sewing any file, fabric presets with pucker warnings, and copy around a
  circle. Instagram was all ads. Folded into ROADMAP.md.

## Results
- Edit speed:

  | Design | Before | First run now | A change now | Files saved afterwards |
  |---|---|---|---|---|
  | mascot_bear @10 | 22.5 s | 16.0 s | 5.5 s | 2.0 s |
  | tennessee_faithful @10 | 18.5 s | 17.5 s | 5.5 s | 1.2 s |
  | Sample badge in the app | | | 0.87 s | |

- New tests:
  - `tests/test_fast_changes.py` (5): a reused run and a reused edit give exactly the same
    stitches, blocks and areas as fresh runs, and `files_later` writes the same files.
  - `tests/test_desktop.py` (4).
- The `_wait` helpers in 4 server tests now also wait for `files_pending` to clear.
- Checked in the app (browser pane at 1400×860):
  - menus, zoom to 332% with clicks still landing on the right part, sewing-order highlight;
  - Download going from "Saving your file…" to "Download PES file".
- Real window opened on Lauren's PC: its own title bar, menus, all screens. Closing stopped
  the server and saved `window.json`.
- Full pytest: 383 passed (11 min).

## State
Nothing committed or pushed. Changed:
- `app/pipeline/__init__.py`, `app/pipeline/export.py`, `app/api/server.py`,
  `app/cleanup.py`, `app/__main__.py`
- new `app/desktop.py`
- `web/app.js`, `web/index.html`, `web/style.css`
- `start.bat`, `requirements.txt`
- tests (2 new files, plus the 4 `_wait` helpers)
- ROADMAP.md, diary/TODO.md

## Next
- Lauren tries the window.
- Rest of Step 1: redo, autosave and crash recovery, trims and sewing time in the status
  bar, drag and drop from Explorer, screen ruler.
