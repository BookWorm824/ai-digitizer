# 2026-12-10 1006 - Studied Wilcom's site

**Asked:** Lauren sent https://wilcom.com/ (no other words), the same as the reels before.
I treated it as "learn from this".

**Did:**
- A helper read 9 site pages, about 35 pages of Wilcom's online help (docs.wilcom.com,
  EmbroideryStudio 2026) and the Web API guide.
- Full notes are in `research_notes/Competitors/Wilcom.md` (Lauren's PC only). The useful
  part for other sessions is below.

**What we already match:**
- Underlay chosen by width: none, centre run, edge run, or edge run plus zigzag.
- Fill underlay runs across the rows.
- Satin max 7 mm, and short stitches on the inside of tight satin curves.
- Lapped and mitred corners.
- Trims only on jumps over 2.5 mm (Wilcom: over 3 mm).
- Pull compensation per fabric is the same as Wilcom's: drill 0.2, T-shirt 0.35, fleece 0.4.
- Running-stitch letters for tiny text, and centre-out cap lettering.
- Turning fills (12-09).

**Gaps, ranked by what would most help customer files:**
1. **Contour, offset and spiral fills with even density** for round shapes and shapes that
   get wider and narrower. Wilcom warns that plain contour bunches where a shape narrows,
   and "Even Density" fixes it. Offset fill is rows stepped in from the outline. This is
   already on our to-do from EmbroideryTrace, so now two competitors use it.
2. **Pull compensation per side:** less on a side lying over an earlier fill than on a side
   sewn straight onto fabric (new in Wilcom 2026). It cuts bulk and ridges where colours
   overlap.
3. **Picture clean-up rule:** any area closed in by a black outline is forced to one colour,
   so it becomes one clean object. Check whether our simplify step already does this.
4. **Diagonal return rows** in turning fills (Wilcom's "diagonal backstitch" for turning
   shapes). A small follow-up to 12-09.
5. **Negative underlay inset where two columns join**, so the joint blends with no dip.
6. Smaller ones: lettering underlay by letter height (under 5 mm none, 6-10 mm centre run,
   over 10 mm edge run; ours goes by column width, which is close); a tatami random factor
   for big plain fills; satin spacing adjusted for 30wt / 60wt thread.

**Wilcom's Web API:** it can auto-digitize a picture. Limits: up to about 150 x 150 mm, no
public price, companies apply through a distributor, a limited free trial, .NET samples.
Wilcom itself says the output is for previews and quotes. We could use it only as an outside
comparison on our own bench designs (never customer logos), and only if Lauren chooses to
apply. It is not needed.

**Git:** nothing changed in the code. This entry and `diary/TODO.md` are uncommitted.

**Next:** Lauren picks a gap. My suggestion is #1 (even contour and offset fills), with a
training session first.
