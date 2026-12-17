# Roadmap: the ultimate digitizer

Set by Lauren on 2026-12-10. Lauren OKed it the same day; **Step 1 is under way.**
- "Build this out to the ultimate digitizer program."
- "I still want AI to digitize, but I want the option to adjust manually."
- "We need to make it dummy proof."
- "Beginner friendly, but the most powerful digitizing software."
- "Computer software rather than web based."

Training behind this plan (12-10): Wilcom, Hatch, Embrilliance and Embroidery Legacy (their
sites and help pages), 29 tutorial transcripts on fixing auto-digitized designs, and about
65 sources on guardrails and beginner-friendly design. Notes are in `research_notes/Manual
editing/` on Lauren's PC; the main points are below.

## The big idea

1. **The AI does everything first.** Pressing Next on every screen still gives a good file.
2. **Everything can be adjusted by hand afterwards, in one program.** It has three levels:
   - **Simple** (the default): click a part to get a small card with plain choices.
   - **Show more:** the same card opens up to show the exact settings.
   - **Expert:** the full professional toolset, including drawing new pieces point by point.

   All three levels work on the same design. Simple only hides tools; it never takes power
   away.
3. **Dummy proof.** There are three kinds of limit:
   - **Machine limits** (for example, no stitch longer than 12 mm): always fixed, in every
     level.
   - **Quality limits** (satin width, density, tiny letters, thin lines on towels, stacked
     layers):
     - Beginners: fixed automatically, with a short note saying what changed.
     - Experts: a warning with a one-click fix, which they can override. Every override is
       printed on the worksheet and checked again if the size or fabric changes.
   - **Style choices:** free in every level.
4. **Nothing gets lost.**
   - Undo and redo for everything.
   - "Back to automatic" for one part or the whole design.
   - Autosave and earlier versions.
   - The AI never undoes a hand edit.
   - Stitches are always rebuilt from the shapes, so resizing never spoils a design.
5. **Every round still starts with a training session.** Then tests, a bench run, and
   before/after pictures.

What teachers fix most often after auto-digitizing (out of 10 cleanup tutorials):
1. sewing order and grouping by colour
2. deleting what shouldn't sew
3. stitch type per part
4. stitch direction
5. density
6. reshaping edges
7. merging colours
8. fabric settings
9. start/end points and trims
10. overlaps

The plan puts these first.

## What embroiderers complain about and wish for (12-10 research)

Read-only research on about 865 real comments and reviews:
- 47 Facebook threads (about 600 comments) in beginner, Hatch-user and small-business
  embroidery groups.
- Hacker News threads, and Ink/Stitch's GitHub requests ranked by votes.
- YouTube comments on 12 software review videos.
- Trustpilot, the Pulse forum, t-shirtforums and PatternReview excerpts.
- Make: magazine's software comparison.

Reddit blocks automated reading, so it isn't included. Instagram added nothing: the posts
were almost all ads with no real user comments. The notes are in
`research_notes/Complaints and wishes/` on Lauren's PC.

**Biggest complaints, most often first:**
1. Price: paid upgrades, subscriptions, and add-ons sold separately.
2. Auto-digitizing that needs nearly everything fixed by hand (dense, wrong paths, bad
   lettering).
3. A steep learning curve: months to learn, or a paid course first.
4. Files that won't open in other programs, even ones from the same company.
5. Licences, USB dongles, online check-ins, and programs that stop working on new
   Windows.
6. Crashes that lose work, and lag on big designs.
7. Small lettering that comes out wonky, and no way to use the customer's own font.
8. Puckering after resizing: the stitch count stays the same.
9. Screens that look like Windows 95.
10. Outsourced files that come back with 26–35 trims, or late, and cost $13 to £50+ for a
    simple logo.
11. On Facebook: Hatch crashing "5-6 times" a day, so people save after every small change.
    Teaching videos are "too fast and technical", and beginners turn density up to fix
    puckers, which makes it worse.

**Most wanted:**
1. Auto-digitizing that sews well, with easy fixes by hand on top. People say "combine
   both", which is this roadmap's big idea.
2. One price, no subscription.
3. Any picture to stitches in one step.
4. A preview that matches the real sew-out.
5. Small lettering that reads, and any font turned into good satin.
6. Resizing that recalculates density and underlay.
7. Open and save every format, and turn bought DST files back into editable shapes.
8. Splitting designs for small hoops.
9. Correct thread charts and brand conversion.
10. Plain teaching inside the app.
11. Autosave.
12. A stitch count and run time for quoting.
13. On Facebook:
    - A free trial, even one file, before paying.
    - A check before sewing any file (bought, outsourced or AI-made): dense spots, trims,
      gaps, and a simulated sew-out.
    - Fabric presets with pucker warnings.
    - Small tools: copy around a circle, a remove-overlaps that works on satins, knockdown.

**Professionals vs hobbyists:**
- **Professionals** judge by the sew-out: right the first time, few trims, small text that
  reads, the client's exact font, DST files that load on Tajima machines, and numbers for
  quoting. They are the hardest on auto-digitizing.
- **Hobbyists** want a low one-time price, "JPG to embroidery", and simple explanations.

**What this changes in the plan:**
- **Already our strengths; keep them:**
  - Works offline with no account, no dongle and no subscription (ChatGPT stays optional).
  - Stitches are rebuilt from shapes, so resizing recalculates.
  - Every file is read back and checked before it's offered.
- **Moved up:** autosave and crash recovery (Step 1/2), the live cost line with run time
  for quoting (Step 2), and plain "why" explanations on every automatic choice (Step 2).
- **Added to Step 5:**
  - Open any embroidery file and turn a bought DST back into editable shapes.
  - Use any font installed on the computer as satin lettering.
  - "Check any file": open a bought or outsourced design and get the same problems list
    and sew-out preview.
  - Copy a shape evenly around a circle.
- **Teaching:** written steps beside the screens, at the user's own pace, not only videos.
  A "why is it puckering?" helper that never suggests simply making it denser.
- **Bench targets for pros:** fewer trims (the user's production files are the standard)
  and DST files that load cleanly on Tajima.

## Step 1: a real program, and fast changes

**Done 12-10 (pushed as 652d034):**
- The program window: its own window, title bar and taskbar icon, opened by `start.bat`
  and a desktop / Start Menu shortcut. Windows' own Save box is used for files.
- Menus with shortcuts: File, Edit, View, Design and Help.
- The workspace: the sewing order on the left, where clicking a colour shows only that
  colour's stitches. The design is in the middle, with scroll to zoom, drag to pan, and
  Fit. Settings are on the right, and a status bar runs along the bottom.
- Fast changes: a change on a 10-inch design now takes 5.5 s instead of 18–22 s, and
  under a second on a small one. The machine files are saved just after the preview.

**Done 12-10 evening (the rest of Step 1, pushed as 34100e9):**
- Undo and redo for every change on the Stitches screen, 50 steps:
  - Ctrl+Z to undo; Ctrl+Y or Ctrl+Shift+Z to redo, as in Hatch, Wilcom and Inkscape.
  - The Edit menu names the step, e.g. "Undo: Bigger".
  - The steps are kept with the saved project, so they still work after reopening it.
  - When a change fails to stitch, an Undo button sits next to Go back.
- Autosave and crash recovery:
  - Every change is saved to My projects as soon as it is stitched. That is better than the
    pro programs' every-few-minutes autosave.
  - The status bar says "Saved".
  - At start-up the first screen offers "Pick up where you left off".
  - If the program didn't close properly last time, the first screen says so and that the
    design was saved.
- Status bar: trims and sewing time. The sewing time now counts about 4 s a trim and 30 s
  a colour change, from Wilcom's run-time figures.
- Drag and drop from File Explorer anywhere on the window:
  - On the first screen, the file becomes the picture. On any other screen it starts a new
    design, and the old one stays in My projects.
  - BMP, GIF and SVG pictures are turned into PNG for you.
  - A machine file (PES, DST…) gets a plain "not ready yet" message.
- Making Actual size exact (View > Make Actual size exact…):
  - Hold a bank card against the screen and slide until the box matches, or measure the box
    with a ruler.
  - Kept separately for each screen. Inch rulers show along the design at Actual size.
  - Hatch and Embrilliance use a ruler for this; the bank card is our own idea.

**Later, from this training:**
- A clickable undo history list (Inkscape has one).
- Sewing time per machine: speed, trim and colour-change times set for the machine
  chosen on the Download screen, as Wilcom does.
- Drop a picture onto an open design as a backdrop to trace over (the pro programs' way).

- **Its own program window** with a desktop and Start Menu icon. It opens by itself and
  works offline; no browser tab.
- **A menu bar:** File (New, Open, Save, Export, Print worksheet), Edit (Undo, Redo),
  View (Zoom, Realistic view, Watch it sew), Help.
- **A workspace laid out like Wilcom and Hatch:**
  - The design in the middle, with zoom and pan.
  - The sewing order on the left.
  - Settings for the selected part on the right.
  - A status bar: stitches, colours, trims, sewing time, and the green/yellow/red light.
- **New design keeps today's guided steps** (Picture, Clean up, Stitches, Download), and then
  lands in the workspace.
- **Fast changes:** the program remembers its earlier work and rebuilds only the stitches
  after a change. A change should show in about a second, not 10.
- How: the tested drawing and stitch engine stays as it is. The screens move into a
  program window (the way Cricut Design Space is built), so no stitch work is thrown away.

## Step 2: simple adjusting (the click card)

**Done 12-10** (pushed as e24aef0). Built as planned, plus: problems carry "Show me" (zooms to
the spot and rings it), a thread-piling-up check (warning at 7 layers, red at 9, set from
Lauren's production files, where 2 of 54 reach 7 and none 9), and hand satin capped at
10 mm (split satin 7-10 mm, fill above). "Tidy sewing order" explains the order and its
counts: the order is rebuilt tidily after every change, so it only becomes a reset button
once Step 3 lets her reorder by hand. Left for later: a whole-design "use one thread for
both" outside the click card.

Click any part to get a small card:
- **Stitch look:** "Smooth and shiny" (satin), "Flat and woven" (fill), "Outline only",
  "Don't sew". A choice that would sew badly is greyed out with a one-line reason; for
  example, satin too wide is split automatically.
- **Turn the stitches:** a handle you drag across the part. It shows degrees, snaps to
  15-degree steps, and has "Back to automatic".
- **Colour,** with "use one thread for both" (merge colours) and a "threads I own" chart.
- **Back to automatic** for this part.

For the whole design:
- "What are you sewing on?" (we have this).
- Softer/denser (we have this; it gets limits and a warning colour near the ends).
- **Tidy sewing order.**
- **Remove tiny pieces:** shows what will go before it goes.
- **Problems list:** each problem jumps to its spot and has a "Fix it" button (too dense,
  tiny stitches, small text, long jumps).
- **Watch it sew** (we have this), and realistic view on/off.
- A **live cost** line: stitches, colour changes, trims and minutes, updated with every
  change.
- First-use tips, with "don't show again".

## Step 3: "Show more" (the same card, opened up)

**Built 12-10 night (pushed 2af26f2).** Training notes: diary entry 12-10 2330. All six are in:
own numbers (row spacing, underlay, pull allowance, split length, within safe limits),
green/red start and end dots, the colour list you drag (with a warning when the new order
hides a colour), sew first / sew last, fix an edge, knife, and the pen (Draw, key D).
Smart join was already there: hops under 2.5 mm, or hidden under later stitching, are never
trimmed.

- Exact density, underlay and pull compensation, split satin.
- Start and end points (a green and a red marker you drag).
- **Sewing order list:** drag to reorder, "sew first", "sew last", with colour-change and
  trim counts.
- **Fix an edge:** move or add points, and a knife to cut off spill.
- **Draw it:** a pen to add or redraw a part the AI got wrong. Lines snap and join, and safe
  settings are applied automatically (the idea comes from Design Doodler).
- Smart join: pieces that touch never trim between them.

## Step 4: expert workspace

**Built 12-10 night (pushed 2af26f2).** Training notes: diary entry 12-10 2300. In:
several direction lines in one fill ("Several directions" on the card: the stitches turn
smoothly from line to line), lock stitches sized by part (0.8 mm, 0.5 mm on thin parts and
small letters), "Thread ends and trims…" numbers for the whole design, "Stop before it" on
any part, saved styles (starters plus your own), mirror, repeat in a row, and a grid with
snap to the millimetre (G).

**The rest built 12-11 overnight (committed, not pushed).** Training notes: diary entry
12-11 0025. In: curve points in the pen and in "Fix an edge" (right-click = a curve point),
"Move it", "Centre side to side / up and down", "Line up with others" (Shift-click parts:
line up six ways or space evenly), guides from the View menu that points and parts snap to,
fills trimmed automatically under a part you drew or moved (1 mm kept underneath), and
Design > "Change single stitches…". Still to do from this step: dragging a guide out of a
ruler, box-selecting stitches, "make the same size", panning while a tool is open.

- Draw new pieces point by point: fill, satin column, running line. This includes curves and
  several stitch-direction lines in one piece.
- Every setting as numbers; saved styles ("my polo satin").
- Trim and connector control, tie-ins and tie-offs, stops.
- Remove overlaps and hidden stitches; edit single stitches.
- Snap, grids, guides, align and distribute, mirror and repeat.

## Step 5: new stitch power and features (ranked; each gets its own training round)

1. Contour, offset and spiral fills with even density (Wilcom, EmbroideryTrace).
   **Built 12-10 night (pushed 2af26f2):** "Fill rows" in Show more: Straight, Follow the
   shape, Spiral. Rings stay a fixed 0.45 mm apart; letters and parts under 4 mm wide keep
   straight rows.
2. Knockdown (a flat base under the design) for towels, fleece and plush; basting.
   **Built 12-10 night (pushed 2af26f2).**
3. Less pull compensation on a side that sits on an earlier colour (Wilcom 2026).
   **Built 12-10 night (pushed 2af26f2):** worked out point by point along every edge.
   **Also 12-11 overnight (committed, not pushed):** a fill now reaches about half-way
   under a satin border (65 % on knits, 85 % on fleece and towels; at most 2 mm, never to
   the border's outer edge; two fills sharing a border never stack under it).
4. Lettering power: text on arcs and shapes, monogram templates, centre-out caps (we have
   that last one), a minimum size for every font.
   **Built 12-11 overnight (committed, not pushed):** "Add words" has a Layout choice:
   straight, arched over, arched under, round a circle (top and bottom words), and two
   monogram layouts. A ring shows where round words will sit before you click. Words
   smaller than their style sews cleanly on the fabric get a plain warning (and still
   sew); letters keep a clear gap of at least 0.6 mm (0.8 mm on caps, fleece, towels).
   Still to do: words along any drawn line, more monogram frames, several lines at once.
5. Appliqué: placement line, tack-down and cover stitch, plus cut files for Cricut and
   ScanNCut.
   **Built 12-11 overnight (pushed 12-11):** click a filled part > "Fabric piece".
   The machine sews an outline, stops for the fabric, tacks it down and sews a satin border
   with mitred corners. Three ways: cut it first (with a cut file 1 mm bigger than the
   outline for Cricut and ScanNCut, and shapes to print), trim it in the hoop, or raw
   edge. Details inside sew on top of the fabric; no border where a later part covers the
   edge. **12-12:** an Edge choice: satin border, open zigzag (tackle twill: the zigzag
   tacks and finishes in one, 75 % on the fabric) or blanket stitch (a run on the edge
   with prongs into the fabric, one on every corner); the satin border no longer leaves
   a bent-back side bare. Fabric pieces that touch: back to front, the one underneath
   runs 2 mm under the later one and has no border along the join. Still to do: a
   Silhouette (DXF) cut file, the satin border shifted further onto the fabric.
6. Splitting big designs over several hoopings.
   **Built 12-11 overnight (committed, not pushed):** a design too big for the largest hoop
   (up to 20 in now) is split automatically into the fewest hoopings of that hoop. Parts that
   fit stay whole; the rest are cut inside the overlap, never through a letter, with a small
   stitch overlap at the cut. Each file ends (and the next begins) with two pink crosses for
   lining up. The Download step has a file per hooping, the steps, and a sheet to print. If
   an extra hooping only sews a thin strip, it offers a slightly smaller size. Still to do:
   show the hoop areas on the Stitches screen, choose a smaller hoop, multi-position hoops.
7. Picture clean-up: an area closed in by a black outline becomes one colour.
   **Built 12-11 overnight (committed, not pushed):** cartoon-style pictures with a dark
   outline get one colour per closed-in area: soft and hard-edged shading, blends and specks
   join the area's main colour; a sharp second colour (cheeks) stays. A tick box on the
   Stitches step turns it off. Still to do: coloured or white outlines.
8. Diagonal return rows in turning fills; negative underlay inset where columns join.
9. Photo stitch, fancy textured fills, smooth colour blends.
10. Design library, merging designs, and a transparent PNG for product listings.
11. Open any embroidery file (PES, DST, JEF, EXP, VP3, HUS…) and turn a bought DST back into
    editable shapes (wished for in the 12-10 research).
12. Any font installed on the computer, sewn as clean satin lettering (wished for in the
    12-10 research).

## Lessons from the Embroidery Legacy channel (12-12)

168 digitizing tutorials from that channel were read in full, with settings checked on
screen. The rule sheet (129 rules) is in the diary entry "2026-12-12 1530 - Embroidery
Legacy rule sheet". Compared with the app: 49 rules already done, 29 done differently, 19
missing. The changes, in order, one round each:

1. Free ends of satins sewn short for push (the fabric spreads them back).
   **Built 12-12 (committed, not pushed).**
2. Satins at least 1 mm wide, thin satins tilted, points run out to their tips.
   **Built 12-12 (committed, not pushed):** stitches across a column narrower than 1 mm
   are tilted until each is 1 mm long; a shape that thins to a point past the satin gets
   a run out to the tip and back; small letters' narrow satin is at least 1 mm.
3. Extra underlay under satin joins (T bars, where two strokes meet).
   **Built 12-14 for lettering (committed, not pushed):** where a letter stroke 2 mm or
   wider tucks under another (H, A crossbars, E's middle arm, R's bowl and leg), a 6-point
   zigzag across the seam is sewn first, under both strokes. Still to do: traced shapes
   (their tucked columns must first be sewn before the column over them).
4. Fill underlay rows at least 3 mm apart, and a little off square on knits; no edge-run
   underlay on knits and soft hats.
   **Built 12-14 (committed, not pushed):** fill underlay rows 3 / 3.5 / 4 mm apart
   (heavy / medium-heavy / medium, were 2.5 / 3 / 3.5); on knits (T-shirt, polo, hoodie,
   fleece, beanie) the fill underlay is turned 15 degrees off square, away from the knit's
   up-and-down lines; on knits and soft hats satins get a zigzag underlay (two crossing
   passes on wide columns) instead of edge runs. Fill edge runs stay (the same channel
   uses them on sweatshirts to hold the area). New "Zigzag only" choice in a part's settings.
5. Pull compensation without the extra width term.
   **Built 12-14 (committed, not pushed):** satins get the fabric's own pull allowance per
   side (a 4 mm cotton satin sews 4.4 mm, as in Embroidery Legacy's file; was 4.8). Only
   satins wider than 5 mm get more, 0.05 mm per side for each mm wider, at most 0.5.
6. Line-art satins at least 1.3 mm, main outlines 1.5-2 mm.
   **Built 12-14 (committed, not pushed):** outline-web satins at least 1.3 mm (was 1.1);
   in a drawing that encloses something, the lines round its outside at least 1.5 mm.
   Crowded lines still drop to running stitch. A lone line keeps its width.
7. Ties a stitch or two inside a shape, never at a tip.
   **Built 12-14 (committed, not pushed):** the thread goes back over the last stitch or
   two (at most 2 mm) to where more of the part is round it, and ties off there.
8. Lighter underlay for satins sewn on top of an earlier fill.
   **Built 12-15 (committed, not pushed):** a satin or fill lying at least 80% on solid
   stitching sewn before it gets no underlay (wide satins keep a centre run); the user's
   own underlay choice wins. Rare on the bench, because shapes are cut out from under
   each other; it matters for parts layered by hand.
9. Fill direction at least 15 degrees off the satins on top; round sharp fill points.
   **Built 12-15 (committed, not pushed):** where many satin stitches lying on a fill run
   within 15 deg of its rows, the fill takes its other angle (only between angles that
   need the same number of sections). Fill points sharper than 60 deg are rounded
   (0.3 mm), never splitting a part or adding a trim; lettering is left as it is.
10. Later: centred start on flat designs, appliqué cover stitch after inner details, wider
    letter spacing when lettering is outlined, trims per 1,000 stitches in the check.
    **Built 12-15 (committed, not pushed):** the check warns at 20+ trims and more than 10
    per 1,000 stitches (production files: median 3, upper quarter 5.4); an appliqué's
    border sews after the details inside it, the trim stop moving before the details.
    Not done: the centred start (it changes the order of every design; needs its own
    round) and outlined-letter spacing (added words have no outline option yet).

## The look at small sizes (12-15, Lauren: "Yes, the look next")

Rounds 1-10 changed sewing details a customer can't see on screen. From here each round
must change what the finished design looks like, shown in a before/after picture.

11. Serif wordmarks at hat size keep their look. **Built 12-15 (committed, not pushed):**
    traced serif words are recognised by the little feet on their stems (the old check was
    fooled by E's and S's, so a serif TENNESSEE was retyped as plain block letters); from
    5 to 8 mm cap height serif letters get flared stem ends, an E's serifs on the left and
    beaks on arm ends, all inside each stroke's own satin (training "Small size
    declutter" rules 7-9); retyped serif letters may be up to 1.4x wide so they fill the
    traced letters instead of standing apart; satin lines of a drawing keep 0.8 mm clear
    (1.0 mm on caps) or the shorter becomes a running line. Tried and dropped: leaving
    out lines whose centres are under 1.5 mm apart (it took the tower's own uprights out
    of the faithful drawing and didn't clear the bold one).
12. A serif wordmark at hat size is sewn in the logo's OWN letters (Lauren on round 11:
    "still not right" - "all of it"). **Built 12-15 (committed, not pushed):** each
    retyped letter is moved and widened onto its traced letter, then every satin stroke
    takes the traced stroke's middle and edges (thick stems, thin arms and hairlines, the
    S's swell, square serif feet), less what the pull allowance adds back; letters keep
    1 mm of fabric between them and no thread is sewn across it. Training "Whole logo at
    hat size" rules 1-6 (weight, stress, serifs and letter widths make a font look like
    itself). Serif wordmarks only: fitted small block text only gained trims.
13. A line-art building at hat size keeps its drawing's look (Lauren: "Yes, the
    building"). **Built 12-15 (committed, not pushed):** training "Building at hat size"
    (rules N1-N9). Walls with a small step stay upright with a square step
    (`geometry.stairs`; the tower tops had turned into points); a level or upright line
    runs straight past a junction something hangs off (`linenet._through_lines`: the V
    down to the clock, the sag under the arched windows); parts drawn solid in a running
    web stay solid (`classify._solid_parts`: arched windows as satin blocks with a gap,
    the ground band as a satin band); door bars packed too close are thinned to what
    thread can keep apart (`_thin_bars`: one central bar); the preview draws a stitch sewn
    2-4 times over as wide as it sews (a bean shows 0.6-0.8 mm, N1), so lines no longer
    look half their weight on screen.
14. A logo set on a photo (Lauren's cougar "L" on a faded picture of the field, 12-17:
    "Yes, fix that next"). **Built 12-17 (committed, not pushed):** training "Logo on a
    photo" (N1-N26). `intake.photo_backdrop`: the backdrop's colours are learnt from the
    picture's edge; what joins up with the edge in those colours is backdrop, what stands
    out and stays clear of the edge is the logo (white inside it kept; a grainy gap showing
    the photo left out). Only a confident answer counts (logo 3-85% of the picture, the
    rest really backdrop, the logo standing out all round); then the picture is treated as
    a cut-out logo, so the AI never sees the banners, the no-AI version has no photo, and
    no background words are read. The analysis keeps background words apart from the
    design's; the redraw rules say to leave a photo or scene out and add no other text; a
    change that asks to leave something out may drop words without a false warning; the
    clean-up step says "We left out the photo behind your design."
15. A mascot's bold outlines sewn as they were drawn (Lauren 12-17: "improve the
    program"; the cougar at 3.5 in). **Built 12-17 (committed, not pushed):** training
    "Mascot outlines" (O1-O9; articles and help pages, the YouTube transcript tool was
    broken). A colour drawn as bold lines of varying width round other colours' areas
    ("drawn ink": line at least 1.3 mm, thick parts 1.6x the thin parts) is no longer
    sewn as even centre lines or as satin pieces that all reach the middle of a joint:
    solid black is filled, every line is a satin of its drawn width, a stroke stops
    0.5 mm under the stroke it meets, and the whole outline is one web walked branch by
    branch to a trunk with the travel hidden under lines not sewn yet
    (`classify.sew_ink`, `_ends_under`, `sequence.web_order`). ChatGPT's plan no longer
    overrides it. The colour limit on the Stitches step is no longer lowered to the
    number of colours a design happened to use.
16. Next candidates: mascots at hat size and at 10 in (still the old way: the lines are
    under 1.3 mm at hat size; a pile 11 layers deep at 10 in), white specks from thin
    white slivers in an AI redraw, white teeth and eyes left as bare fabric on a light
    shirt, the detailed original drawing at hat size (still a jumble: needs
    simplifying into a line drawing first), MICROBIOLOGY enlarged to 4-4.5 mm (layout
    change: Lauren's call), round clock (the small ring sews as an octagon: shorter
    stitches on tight curves), tree edges (lobes round off in the fill: an edge run, N8),
    the left wall behind the tree, the bold sticker border.

## Order of work

Step 1 comes first, because every adjusting tool needs the program layout and fast changes.
Steps 2-4 build on it. Step 5 rounds can slot in between. Each round: training first, then
tests, the bench, pictures, and a diary entry.
