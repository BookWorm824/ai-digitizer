# Logo on a photo (round 14)

- Who: Claude Opus 5.5, the Embroidery Legacy rounds session
- Asked: Lauren, "Yes, fix that next" (after the cougar "L" first try: the AI copied the
  banners and scoreboard from the faded photo behind the logo).

## Training first
- Helper read Wilcom/Hatch/Bernina docs, Erich Campbell, Embroidery Legacy, four new
  YouTube transcripts (Wilcom tip, Crystal DTF, FireSprint, VectoSolve) plus saved ones,
  OpenAI image-prompting guides, rembg/BiRefNet/BRIA licences and CPU numbers.
  Notes: `research_notes/Logo on a photo/notes.md` (Lauren's PC only), N1-N26.
- Used: N1-N3 shops crop to the artwork and drop the background first; N8 background =
  edge colours joined to the edge, never "every pixel of that colour"; N10-N13 the logo
  is flat, saturated, sharp; a faded photo is grainy, soft, pale; N19-N21 tell the
  image model to leave the scene out, list the only words allowed, best of all send it a
  cut-out; N23-N26 keep background words apart from design words, tell the user in plain
  words what was left out. Not used: rembg/isnet (179 MB, 2.8 GB RAM, poor on logos),
  BRIA (non-commercial).

## Done (code)
- `intake.photo_backdrop` (+ constants BACKDROP_*): k-means of the edge ring's colours;
  backdrop = pixels within 22 dE of them that join up with the edge; logo = the rest,
  cleaned, pieces clear of the edge (>= 5% of the main one), holes filled; a gap inside
  showing the photo (backdrop-coloured and at least half as grainy as the edge) is left
  out. Applied only when sure: logo 3-85% of the picture, at most 4% of the rest stands
  out like the logo, the logo's surroundings are backdrop-coloured. Then the picture is a
  cut-out (alpha), flattened on white and cropped: AI, analysis, no-AI clean-up and
  stitching all see only the logo. Flat-border pictures (all 13 bench designs) don't
  reach it.
- `ai.py`: analysis returns `background_text` and `on_photo`; `text` and the spelling-check
  read are only the design's own words.
- `optimize.py`: redraw rules "Draw only the design itself ... leave all of that out" and
  "These are the only words in the design: add no other text"; `check_text(may_drop)` and
  `LEAVE_OUT`: a change asking to drop/remove/leave out may lose words, not change or add.
- `cleanup.py`: tip "We left out the photo behind your design."
- Tests: `tests/test_logo_on_a_photo.py` (7, synthetic pictures: faded photo removed,
  photo gap removed, busy photo / whole scene left alone, white unchanged, no-AI palette
  has no photo greys, prompts, spelling check).

## Results
- Cougar in the app (Chrome, 3.5 in, T-shirt, AI on): all three AI versions are just the
  cougar and L (no LECA, GUEST 25, goal posts); no-AI version has no photo (3 colours);
  no text read, no text warnings; tip shown. Stitches (Simplified): 11,244 stitches, 36
  trims, 3 colours, yellow: 9 layers deep in one spot. Before: 13,386 / 40 trims and a
  "text too small" warning (no text).
- Bench 20261217-124124 (no AI): mean 9.13 -> 9.13, no design changed.
- pytest: 686 passed in 1004.67s (0:16:44).
- Picture (not in git): `sew-out test/Logo on a photo - before and now.png`.

## Still not right (honest)
- A logo on a busy full-colour photo is left alone (only the AI is told to drop the
  scene). A backdrop blob touching the logo stays attached.
- Cougar stitches: the black outlines are heavy and wobbly, the mouth/nose detail turns
  into black, one 9-layer pile. Next round candidate.
- My projects has two "cougar" projects from these tries.

## State
- Committed locally, not pushed (with rounds 11-13).
