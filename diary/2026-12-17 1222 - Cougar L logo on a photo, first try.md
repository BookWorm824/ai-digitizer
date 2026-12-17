# Cougar "L" logo on a photo: first try

- Who: Claude Opus 5.5, the Embroidery Legacy rounds session
- Asked: Lauren sent a new logo (green lightning "L" with a yellow cougar head, set on a
  faded photo of a football field with banners and a scoreboard; 341x236 px) and said
  "try this". (Her satin-vs-plain-stitch answer on the building is still open.)

## Did
- Ran it through the app in Chrome as she would: Left chest 3.5 in, T-shirt, AI clean-up
  on (ChatGPT plan). Picture not in git (customer logo); result picture in
  `sew-out test/Cougar L - first try.png`. The app saved it in My projects as "cougar".

## Found
- All three AI versions copied the photo behind the logo: "LECA" banners, the "GUEST 25"
  scoreboard, goal posts, trees. Cause: `ai.analyze`/`read_text` lists every word in the
  picture, including the faded background, and `optimize._text_rule` then orders the redraw
  to keep "LECA / GUEST / 25 / LECA" exactly. "Keep the subject ... layout" doesn't say to
  leave out a photo behind the logo.
- No-AI version kept the washed-out photo as grey/white colours.
- Typing "drop the background. only the cougar head and the L, nothing else" in the change
  box gave clean art, but the app flagged it "AI changed your text" (false), and the stitch
  page said "This text is too small" though there is no text.
- Stitches at 3.48 in: 13,386 stitches, 3 colours, 40 trims (28 in black), about 24 min,
  yellow status: thread 9 layers deep in one spot. Reads as the logo; weak spots: the
  mouth and teeth turn into a black jumble, black outlines wobble, the L's thin yellow
  stripe breaks in places.

## Next (proposed to Lauren)
- A round on logos on a photo: tell the AI to keep only the main logo and ignore a faded
  photo behind it (and not to keep words that are only in the background), drop the
  photo in the no-AI clean-up, no false text warnings. Then the mouth/teeth at 3.5 in.
  Training session first, per the rules.

## State
- No code changed. Rounds 11-13 committed locally (57f116f), not pushed.
