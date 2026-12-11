# Fill under satin borders, and lettering power

**Asked:** Lauren, going to bed 12-10: "keep going down the list and adding features". These
are rounds 2 and 3 of the night (round 1 is the 12-11 0025 entry).

## Training (done first, one session for both rounds)

A helper read 18 real tutorial transcripts through Chrome (John Deer / Embroidery Legacy,
Hatch Academy, OML, Embrilliance, BERNINA, Lindee Goodall, Erich Campbell articles) plus
the Wilcom, Hatch and BERNINA help pages. Full notes: research_notes/Borders and lettering
power/notes.md (Lauren's PC only). The rules:

**A fill inside a satin border**
- The fill reaches about half the border's width under it (John Deer's sew-out: none of
  the width leaves a gap, half covers, all of it pokes out at the tips). More on fabric
  that moves: 60-70 % on pique and knits, 75-100 % on fleece and towels.
- Floor 0.5 mm, usually about 1 mm, and never closer than 0.3 mm to the border's outer edge.
- Where fill rows run alongside the border they need less (about a third); where they end
  at the border they need the full amount. (We use one value for both.)
- Move the fill, not the border. The border's outer edge gets normal pull compensation,
  its inner edge none.
- The border should be 1.5-2 mm wide or more to hide anything. Sew the fill, then its
  border straight after.

**Words on a curve**
- Layouts every program has: straight, arch over, arch under, circle with top and bottom
  words, any path. Words are centred on the arc.
- Letters stay rigid: each is set at its own centre and turned square to the curve.
- On top of a circle the letters' tops spread, so close the spacing by R / (R + H/2);
  under a circle the tops crowd, so open it by R / (R - H/2). Never under 0.5 mm clear.
- Warn when the circle's radius is under 3 letter heights; refuse under 1.5.

**Monograms**
- Classic: first, LAST (big, in the middle), middle. Same size: first, middle, last.
  Married: first, married last, maiden. Couple: surname big in the middle.
- Side letters are 50-80 % of the centre letter ("Classic" 55 %, "Close" 75 %).
- Usual sizes: bath towel 4 in, hand towel 3 in, washcloth 1.5 in, napkin 1-2 in,
  pillowcase 2.5-3 in, cuff or pocket 1/4-3/8 in. Sew the centre letter last.

**Smallest sizes (capital height) and spacing**
- Thin block 4 mm, bold satin 6 mm, letters with serifs 8 mm (their little feet are left
  off under that), script 10 mm. Add 1 mm on pique and knits, 2 mm on fleece and towels;
  caps 6.4 mm. Outside the range every program warns and still does what was asked.
- Stroke at least 1 mm; holes in letters at least 0.9 mm. Under 6 mm: 60 wt thread and a
  65/9 needle.
- Letters need 0.5-1.0 mm clear between them: floor 0.6 mm (0.8 mm on caps, fleece and
  towels). Lines of capitals 1.25 x the letter height apart, 1.5 x with lower case.

## Built

**Fill under a satin border** (`classify.underlap`, rule `under_border_share`)
- A fill (not a satin column) reaches 50 % of a later-sewn satin border's width under it:
  65 % on T-shirt, polo, hoodie and beanie, 85 % on fleece, towel and plush. At least
  0.5 mm, at most 2 mm, never within 0.3 mm of the border's outer edge. Borders under
  1.5 mm keep the old 0.4 mm.
- Where another shape lies on the border's far side, each side takes at most 45 %, so two
  fills never stack under one border. (The first version let both sides pass the middle:
  the bench caught it as "thread piles up" on five designs, mean 8.93 -> 8.80. Fixed.)

**Lettering power** ("Add words" > Layout)
- Straight line, Arched over, Arched under, Round a circle (top words and bottom words in
  one go), Monogram with a big middle letter, Monogram with letters close in size.
- "Circle size" in inches. While placing, a ring under the pointer shows where the letters
  will sit. Too tight a circle is refused in plain words; a tight one sews with a warning.
- Letters are turned whole (satin stays satin); thin running-stitch letters, which are
  joined word by word, follow the curve point by point.
- Monogram: 1-3 letters in the order typed; the middle letter is the size chosen and sews
  last. Letter heights of 3 and 4 inches added.
- Size warnings: words smaller than their style sews cleanly on the chosen fabric get a
  yellow message with the smallest clean size ("Make them taller or pick Block"). They
  still sew.
- Added words keep a clear gap of 0.6 mm between letters (0.8 mm on hats, fleece, towel,
  plush), which matters after a design is made smaller.
- New edit fields on `text`: `arc` (over | under), `across`, `pivot` (centre), `mono`
  (classic | close). New rules: `letter_gap_min_mm`, `letter_min_add_mm`, `letter_min_mm`.
- Also: the hint under the picture goes back to its usual words after placing.

## Tests and checks

- Full test suite: 499 passed (28 min 50 s). New: tests/test_under_borders.py (7) and
  tests/test_lettering_power.py (12).
- Bench --no-ai: mean checks 8.93, the same as before the round (run 20261211-004851
  against 20261210-231449). 36 of 45 scores identical; the rest moved by 0.1 or less
  either way (sample_badge@10 8.38 -> 8.48, varsity_outline@10 7.88 -> 7.80,
  mascot_bear@10 8.26 -> 8.20). No design turned red.
- Chrome, on the sample badge with no AI: "STAR CLUB" over and "EST 2026" under a 3.5 in
  circle in one go (the ring showed first; 2 edits, +1,600 stitches, no notes); a classic
  monogram "LMB" (small L, big M, small B on one centre line); "Since 1999" arched over
  in 1/4 in Varsity gave both warnings in the checklist and still sewed. No console
  errors. Test project deleted; Lauren's nine projects untouched.
- Pictures (not in git), in `sew-out test/`: "Fill under a satin border - before and
  now.png", "Lettering - words round a circle in the app.jpg", "Lettering - monogram and
  round words.png", "Lettering - arched words with size warning.jpg".

## State

Committed locally (see `git log`). NOT pushed: Lauren is asleep, push only when she says.

## Left over

- Words along any drawn line; monogram frames; several lines of words at once (line
  spacing 1.25 x / 1.5 x is in the rules above but not built).
- Rows that run alongside a border could reach less (a third) than rows that end at it.
- The short joining stitch between close letters shows a little more on round words under
  a circle, where the letters' feet spread. A trim there instead is worth a look.

## Next

Appliqué (roadmap Step 5.5). Its training session is running now.
