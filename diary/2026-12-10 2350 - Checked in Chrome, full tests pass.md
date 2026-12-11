# 2026-12-10 2350 - Checked in Chrome, full tests pass

**Asked:** Lauren: "use chrome" (for checking the app, instead of the built-in browser pane).
Saved as a standing preference (memory `use-chrome-for-checks`).

**Done:**
- Started the app server and opened it in Lauren's Chrome, then checked with a simple test
  picture (AI skipped):
  - the click card with "Show more" opened, and the card fits the picture;
  - the pen drew a closed triangle, which became a fill in the matched red (+235 stitches,
    +1 trim).
- Console: no errors from the app. The only error came from a Chrome extension.
- Deleted the test project "chrome check" from My projects, closed the tab and stopped the
  server.
- Full pytest: **435 passed** in 18:00 (with all of tonight's uncommitted work).

**Next:**
- Bench `--no-ai` is running.
- Step 4 and contour/spiral fills when their training notes arrive.
- Then commit. Push only when Lauren says.

**Bench `--no-ai` (run 20261210-181417 vs 20261210-132013):**
- Mean checks 8.93, the same as before. Trims are the same on every design.
- Only 6 of 15 designs changed, all at 10 in, by 1-8 stitches each. That's the pull
  compensation per side: row ends are no longer lengthened onto earlier stitching.
- The other new features are off unless asked for (flattening is automatic only on
  towel/pile fabrics; the bench uses the default fabric), so automatic results don't change.
