# Two more reels: auto vs manual trout, second EmbroideryTrace ad

- When: 2026-12-09 09:50 to 10:22
- Who: Claude Opus 5.5, the original build session
- Asked: Lauren sent two Facebook reels with no message:
  https://www.facebook.com/reel/1673718887521618 and
  https://www.facebook.com/reel/1900169584749307

## Done
- Reel 1 (Lily Wilson, 2:50): the same trout digitized automatically and by hand, both
  sewn. No sound transcript, so I stepped through it frame by frame and read the on-screen
  captions and comments.
  - Art prep before auto: fewer colours, tiny details erased, fewer spots and stripes,
    cleaner lines (our simplify step already does this).
  - By hand: fill rows change angle along the fish so they bend with the body; satin
    columns for fin rays and tail stripes; holes cut in the body fill under the spots.
  - The hand version looked clearly better (smooth wavy bands, rows following the body,
    crisp fins). Commenters: "Manual all the way"; "Auto don't do pull compensation".
- Reel 2: another EmbroideryTrace ad (logo -> thread colours -> edit, with a stitch-angle
  dial per layer -> format, hoop, size). Nothing new beyond the angle dial.
- Checked our code: our fills are straight rows at one angle per piece
  (`stitch.fill_segments`, `best_fill_angle`), so **fills that turn with a curved shape**
  are a real gap. The other techniques (satin for narrow strokes, holes under round top
  details, pull compensation, art prep) we already have.
- Notes saved in `research_notes/Competitors/Auto vs manual trout (Lily Wilson).md`
  (Lauren's PC only).

## State now
- No code changed. Diary and TODO.md not pushed.

## Next
- Suggested next round: turning fills (training session first). Waiting on Lauren.
