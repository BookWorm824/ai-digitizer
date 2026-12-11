# To-do list

The one shared to-do list for this project. **Every time Lauren sends a message, update this
page**: add what she asked for, move finished items to Done, and note anything waiting on
her. Edit items in place (this page is shared, unlike diary entries). Newest Done at the top.

Last updated: 2026-12-11 (overnight: Lauren went to bed, "keep going down the list and adding features - use chrome if you need internet")

## Waiting on Lauren
- The five rounds are pushed (12-10 late night): run `start.bat` to update, then try, on the
  Stitches step: click a part > Show more (your own numbers, Fill rows, "Use a style…",
  "Stop before it"), "Several directions" on a filled part, Design > Mirror / Repeat the
  design… / Thread ends and trims…, and View > Grid (G).
- Step 2 is pushed: run `start.bat` to update, then try: click a part (card), Turn the
  stitches, Design > Remove tiny pieces, the "Realistic" button, and Settings > Threads I own
  (type the numbers of the threads on your shelf).
- Try the new program window: close the app, run `start.bat` once (it makes a desktop and
  Start Menu icon), and say what feels wrong or missing.
- Run `start.bat` to update, then try dragging a picture in from File Explorer (the program
  window itself wasn't tested with a real drag) and do View > Make Actual size exact once.

## To do
- [ ] **In progress overnight 12-10 to 12-11** (Lauren: "I'm going to bed for the night - keep
      going down the list and adding features - use chrome if you need internet"). Order:
      1. Rest of Step 4 (pen curves, guides, lining up and spacing, single stitches, overlaps
         under drawn parts).
      2. Fill reaching under a satin border.
      3. Step 5.4 lettering power (words on an arc, monogram layouts, smallest size per font).
      4. Then on down Step 5 as time allows.
      Each round: training first (Chrome for pages that refuse plain fetching), tests,
      bench, pictures, diary. Commit locally; do NOT push until Lauren says.
- [ ] Rest of Step 4: curve drawing with the pen, guides, align and distribute, single-stitch
      editing, remove overlaps for drawn parts.
- [ ] Fill reaching under a satin border: about 50% of the border's width (more on stretchy
      fabric). From the pull-compensation training 12-10; not built yet.
- [ ] **In progress 12-10 - the big goal** (Lauren: "build this out to the ultimate digitizer
      program - I still want AI to digitize, but I want the option to adjust manually - but
      we need to make it dummy proof"). AI digitizes first; then easy manual adjusting on the
      Stitch screen (today: click an area -> change colour / outline only / delete, plus
      undo). Guardrails so nothing she picks can make a file that sews badly. Training
      session first (how beginner editors do it), then a plan for Lauren to OK.
      Training DONE 12-10; the plan is `ROADMAP.md`. Lauren OKed it ("Yes, start Step 1").
      **In progress: Step 1.** Done and pushed 12-10 (Lauren: "Push it"):
      - Own program window (pywebview), opened by start.bat and a desktop/Start Menu icon.
      - Menus with shortcuts.
      - Workspace: sewing order left, zoom/pan canvas, settings right, status bar.
      - Fast changes: 5.5 s instead of 18-22 s at 10 in.
      Still to do in Step 1: redo, autosave and crash recovery, trims and sewing time in
      the status bar, drag and drop from Explorer, screen ruler for exact Actual size.
      Lauren: "Keep going with the rest of Step 1". **Done and pushed 12-10 evening (34100e9, "Push it"):** all
      five (undo/redo, saving and "pick up where you left off" with a crash notice, trims
      and sewing time, drag and drop, the bank-card size check with inch rulers).
      Step 1 is finished. Next is Step 2 in ROADMAP.md, when Lauren says.
      **In progress 12-10 evening: Step 2** (Lauren: "Start Step 2"): the click card
      (stitch look, turn the stitches, colour / merge, back to automatic), tidy sewing
      order, remove tiny pieces with a preview, problems list with Fix it, live cost,
      realistic view on/off, first-use tips.
      **Done and pushed 12-10 late evening (e24aef0, Lauren: "Push it"):** all of
      it, plus "Show me" on problems, a thread-piling-up check measured against her
      production files, the softer/denser warning, and "Threads I own" in Settings.
      Still open in Step 2: a whole-design "use one thread for both" (today it's in the
      click card's colour row).
- [ ] **In progress 12-10** (Lauren: "send out agents to reddit, fb, ig etc to see what
      embroidery people and digitizers biggest complaints are that use these programs and
      wish items are"). Three helpers: Reddit; Facebook/Instagram (read only); forums and
      review sites. Results go into ROADMAP.md.
      Reddit refused automated reading (Hacker News, GitHub and reviews used instead);
      forums/reviews done (about 205 comments). Both are folded into ROADMAP.md.
      Facebook done (47 threads, about 600 comments) and folded in; Instagram had only ads.
      Research DONE 12-10.
      Lauren also sent hatchembroidery.com and embrilliance.com/welcome-to-embrilliance-ag
      to study as part of this training ("more features to add": list their features and
      add the useful ones to our plan).
      Lauren: "we want beginner friendly - but we want this to be the most powerful
      digitizing software". So: simple by default, with full expert power one step away.
      Also to study: embroiderylegacy.com digitizing and Design Doodler pages.
      Lauren: "build this more as computer software rather than web based" - its own
      program window, desktop icon, menus and toolbars like Wilcom/Hatch, not a browser tab.
- [ ] Thread piling up (new check, 12-10): varsity_outline at 10 in has 2 small spots about
      11 layers deep and mascot_bear at 10 in one about 9 (Lauren's production files never
      reach 9). Find what stacks there (satin ends or crossings) and thin it.
- [ ] From Step 2 training: touching filled areas' stitch angles at least 45 degrees apart.
- [ ] Ideas from Wilcom (12-10, ranked; see that day's diary entry):
  - [x] Contour / offset / spiral fills with even density (built 12-10 night, not pushed).
  - [x] Pull compensation per side: less where a side lies over an earlier fill (12-10 night).
  - [ ] Picture clean-up: an area closed in by a black outline becomes one colour.
  - [ ] Diagonal return rows in turning fills.
  - [ ] Negative underlay inset where two satin columns join.
- [ ] Ideas from EmbroideryTrace (12-09, see that day's diary entries):
  - [ ] Click an area -> choose its stitch look in plain words: "Smooth and shiny" (satin),
        "Flat and woven" (fill), "Thin line" (running).
  - [x] Contour and spiral fills for round and organic shapes (12-10 night).
  - [ ] More angle guides on curves so satin turns smoothly.
- [ ] Next improvement round (training session first). Candidates:
  - [ ] Traced serif lettering (TENNESSEE) as satin: smoother rails, clip cross lines at
        joins, serifs as their own columns, one stitch direction per column (see the 11-27
        diary entry).
  - [ ] Monogram's R at cap size (merges with the M, chopped arm satins).
  - [ ] Frosting concave corners on the bakery design; the bakery 'mi' mark.

## Done
- [x] **"Build the next 5 steps"** (12-10 night; pushed 2af26f2 when Lauren said "Push it").
      Step 3 (Show more: own numbers, start/end dots, colour drag, sew first/last, fix an
      edge, knife, pen), flattening layer + basting, less pull on a side over an earlier
      colour, contour/spiral fills ("Fill rows"), and Step 4 (several direction lines,
      sized lock stitches, thread ends and trims, stop before a part, styles, mirror,
      repeat, grid). 461 tests pass; bench unchanged at 8.93.
- [x] 12-10: studied wilcom.com (Lauren sent the link): what we match, ranked gaps.
- [x] 12-09: turning fills: fill rows bend with long curved bands (`turning.py`), with a
      training session first, 14 tests, two new bench designs (rainbow, fish). Pushed 12-09 ("Push it").
- [x] 12-09: studied two more reels Lauren sent (auto vs manual trout; second
      EmbroideryTrace ad).
- [x] 12-09: studied the Facebook reel Lauren sent (EmbroideryTrace ad) and its free course.
- [x] 12-04: pushed the bean-run change, the diary, this page and `CLAUDE.md` ("Push all
      of it").
- [x] 12-04: to-do list page (this file); diary entry after every turn.
- [x] 12-04: diary set up for several Claude subscriptions (`diary/`, `CLAUDE.md`).
- [x] 11-27: bean runs for lines from 0.6 mm (not committed yet); satin lettering rebuild
      tried and dropped.
- [x] 11-26: rings, clean fills and lettering round (pushed, 94f8458).
