# Rows round a bend: training and trials, no change made (Step 5.8)

Session: Claude (Opus 5.5), Lauren's PC, overnight 12-11. Lauren asleep ("keep going down the
list and adding features").

## Training first

A helper read Wilcom help (other tatami settings and its backstitch diagram, contour fills,
stitch shortening, fractional spacing, segment overlaps, underlay margins and its diagrams,
smooth joins, branching), BERNINA, Embrilliance (satin column joining, branching), mySewnet
(overlaps and underlay bars), the Stitch Era "Underlay 101" PDF, Impressions, Coldesi, Hatch
blogs, two patents (Pulse US6390005, Wilcom US6587745) and others. No YouTube transcript
text was found. Notes: `research_notes/Return rows/notes.md` (not in git). The rules:

Return rows in turning fills
1. In tatami every second row is the return ("backstitch"). Wilcom offers Standard (return a
   little shorter, short slanted link; for high density), Borderline (square-wave edge; low
   density) and Diagonal (one diagonal line back; recommended for turning shapes, plain
   fills only).
2. On a turn the inside edge is shorter: spacing measured at the outside bunches the inside
   ("more short stitching"); measured further in, the outside gaps (Pulse patent).
3. A fixed inset is uneven because the bend varies; the patent sets a per-stitch inset
   (at 0.4 mm spacing: 26.8 % at 30 degrees, 58.6 % at 45, 100 % at 60).
4. Wilcom fractional spacing: 0 = outside edge, 1 = inside. 0.33 = fewer stitches, less
   bunching; 0.66 = no bunching but thin cover; combine with shortening.
5. Wilcom shortening: below a spacing threshold up to 5 inside stitches are shortened;
   Pulse "half stitch" stops alternate stitches short of the inner edge.
6. About 10 % density variation along a curved fill is acceptable (Wilcom patent).
7. Radial fills: about 20 % more spacing and a hole in the middle.
8. Tight curves: satin with auto split turns better than tatami.

Where satin columns join
9. Underlay margin = distance from the edge to the underlay; three margins on a column
   (sides, start, finish), 0.2 mm in the dialog.
10. At a joining end use a negative margin: the underlay runs on under the next column.
11. Side inset at least 0.2 to 0.4 mm, about half a needle width.
12. Overlap the later column on the earlier one by a few stitch points; acute column first;
    T joint stem first; an underlay bar under the meeting line where fabric shows.
No source gives: how far a negative margin should reach, default shortening, row spacing
with diagonal returns, overlap in mm.

## What was tried (in a copy, never in the app)

Only our "Several directions" fill fans its rows round a bend (the automatic turning fill
lays rows along offset curves, which never bunch). On an arch 20 to 45 mm with three
direction lines, thread per sq mm from inside to outside is 6.8 6.8 5.6 4.5 4.0 3.9 (a
plain fill on the same arch: 5.0). Measured as density and as bare fabric with every stitch
drawn 0.38 mm wide.

- Pairs of rows (a row and the row it turns into on the inside) stop short where rows crowd,
  at staggered places, and the spacing is set so the outside opens at most 15 %: density
  becomes nearly flat (4.8 to 5.2) but **2 % of the fabric shows** in the middle bands.
  (Single rows can't be thinned: the walk from a full row to a shortened one puts the
  thread straight back.)
- Pairs stop only where the gap they leave is no wider than a thread: no fabric shows, but
  with the tighter spacing for the outside it is 21 % more stitches and heavier inside.
- The same without tightening: almost no change (the inside of an ordinary bend is not
  crowded enough to drop two rows safely; only the tightest arch improved, 9.2 to 7.8).

So nothing was changed in the app. The measuring scripts are in the session scratch folder
only. Ideas for next time: diagonal returns proper (forward rows only, the return as one
long diagonal underneath, Wilcom's own choice for turns), or thinning needle points inside
a row instead of whole rows; satin with auto split for tight bends (rule 8); and the
negative underlay margin at satin joins, which was not started.

## State

No code changed; nothing to commit for this round except this entry. Not pushed.
