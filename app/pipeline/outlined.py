"""Outlined art: an area closed in by a dark outline becomes one colour.

Cartoons, clip art, mascots and colouring-book pictures are drawn as dark lines with colour
between them. Shading, gradients, JPG noise and the soft halo beside each line make one
drawn area come out as several colours, and every one of them would be its own thread and
its own little patch of stitches.

Rules from the training session of 12-11 ("Outlined art": Wilcom / Hatch / BERNINA help,
Zhang 2009 and Fourey 2018 on colouring line art, Krita and GIMP fill tools, Embroidery
Legacy, Stitchist, OML and Hatch tutorials):

* One colour per outlined block is what Wilcom's "outlined image preparation" does, and
  shading is the main cause of bad auto-digitizing: each shade becomes a thread.
* Only for pictures that really are outlined art: a thin dark line that takes a modest share
  of the picture and closes in at least three areas holding half of it, areas of at least
  two different colours, with most strong colour borders lying on the line. Logos, photos,
  black and white line drawings and open sketches are left alone.
* Small gaps in the line are closed first (one missed gap fuses two areas).
* The soft pixels beside a line are not a colour of their own. Here they are left to the
  clean-up after this step, which already shares them out and keeps the line's width
  (handing them all to the area thinned the lines and cost the bench short stitches).
* Inside an area a second colour stays only if it is a real one: a sharp-edged shape with
  a clear change of colour (not a lighter or darker shade of the same one), or a small
  detail with strong contrast (an eye's highlight). Soft-edged or same-hue differences are
  shading and join the area's main colour.
* The outline itself is kept as it is: it sews last, on top, as the stitch stage decides.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

LINE_L_MAX = 35.0          # a cluster this dark ...
LINE_CHROMA_MAX = 32.0     # ... and this grey can be the outline's colour
LINE_SAME_DE = 12.0        # ... with any other dark colour this close to it
LINE_SHARE = (0.02, 0.35)  # the thin line covers this share of the design
LINE_MAX_MM = 3.0          # an outline wider than this (sewn) is a shape, not a line
MIN_AREAS = 3              # at least this many closed-in areas ...
AREA_MIN_MM2 = 2.0         # ... of this size or more ...
AREAS_SHARE = 0.5          # ... holding this share of what the picture shows
ON_LINE_SHARE = 0.7        # this share of the strong colour borders lie on the line
STRONG_DE = 35.0           # a "strong" border: colours this far apart
GAP_MAX_MM = 1.0           # gaps in the line up to this long are closed (or 1.5 line widths)
SAME_COLOR_DE = 20.0       # closer than this to the area's colour: the same colour
SHADE_DE = 35.0            # a lighter or darker shade of the same hue, up to this far
BLEND_DE = 55.0            # two colours seen blending into each other are one, up to this far
HUE_TURN_DEG = 25.0        # a real change of colour turns the hue by this much ...
CHROMA_STEP = 18.0         # ... or goes between grey and colourful by this much
SOFT_EDGE = 0.55           # an edge showing under this share of the full difference is a blend
EDGE_SKIP_MM = 0.2         # ... measured past the blurred edge itself ...
EDGE_BAND_MM = 0.3         # ... over a band this wide each side
RIM_SHARE = 0.8            # a colour lying this much beside the line is the line's soft edge
SPECK_MM2 = 1.0            # a second colour smaller than this in an area is noise ...
SPECK_KEEP_DE = 40.0       # ... unless it contrasts this strongly (a highlight)
TRACE = None               # a list to record each decision in (for checking by hand)


def _chroma(c) -> float:
    return math.hypot(float(c[1]), float(c[2]))


def _hue_differs(a, b) -> bool:
    ca, cb = _chroma(a), _chroma(b)
    if abs(ca - cb) >= CHROMA_STEP and min(ca, cb) < 12.0:
        return True                                   # grey against a colour
    if ca < 8.0 or cb < 8.0:
        return False
    turn = abs(math.degrees(math.atan2(float(a[2]), float(a[1])) - math.atan2(float(b[2]), float(b[1]))))
    turn = min(turn, 360.0 - turn)
    return turn >= HUE_TURN_DEG


def _line_width(mask: np.ndarray) -> float:
    """Typical width (pixels) of the strokes in a line mask: twice the usual distance from
    a stroke's middle to its edge (Fourey 2018)."""
    dt = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    ridge = (dt > 0) & (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)) - 1e-6)
    if not ridge.any():
        return 0.0
    return 2.0 * float(np.median(dt[ridge]))


def _disc(r: float) -> np.ndarray:
    r = max(1, int(round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def find(cmap: np.ndarray, centers: np.ndarray, alive: list, bg_id, fg: np.ndarray,
         ppm: float) -> dict | None:
    """Is this outlined art? Returns what was measured (the line's clusters, its width, the
    closed-in areas) or None when the picture should be left alone."""
    H, W = cmap.shape
    dark_ids = [c for c in alive if c != bg_id and centers[c][0] <= LINE_L_MAX
                and _chroma(centers[c]) <= LINE_CHROMA_MAX]
    if not dark_ids:
        return None
    # the outline is the darkest colour (and any colour all but the same): a dark brown
    # area in a picture drawn with black lines is an area, not line
    ink = min(dark_ids, key=lambda c: centers[c][0])
    dark_ids = [c for c in dark_ids if float(np.linalg.norm(centers[c] - centers[ink])) <= LINE_SAME_DE]
    dark = np.isin(cmap, dark_ids)
    # what the picture shows: everything but the background round it
    if bg_id is not None:
        m = ((cmap == bg_id) | ~fg).astype(np.uint8)
    else:
        m = (~fg).astype(np.uint8)
    _, cc = cv2.connectedComponents(m, connectivity=4)
    edge_ids = np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]]))
    outside = (m == 1) & np.isin(cc, edge_ids[edge_ids != 0])
    design = ~outside
    n_design = int(design.sum())
    if n_design < 400 or int(dark.sum()) < 50:
        return None
    w = _line_width(dark)
    if w <= 0:
        return None
    # the thin part of the dark colour is line; what survives a wide opening is a solid shape
    solid = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, _disc(max(1.5, 0.75 * w + 1))).astype(bool)
    line = dark & ~solid
    w = _line_width(line) or w
    share = float(line.sum()) / n_design
    if not (LINE_SHARE[0] <= share <= LINE_SHARE[1]) or w / ppm > LINE_MAX_MM:
        return None
    # close small gaps so areas don't leak into each other
    gap = min(max(2.0, 1.5 * w), GAP_MAX_MM * ppm)
    closed = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, _disc(gap / 2.0)).astype(bool)
    inside = design & ~closed
    n, labels, stats, _ = cv2.connectedComponentsWithStats(inside.astype(np.uint8), connectivity=4)
    min_px = AREA_MIN_MM2 * ppm * ppm
    big = [k for k in range(1, n) if stats[k, cv2.CC_STAT_AREA] >= min_px]
    held = sum(int(stats[k, cv2.CC_STAT_AREA]) for k in big)
    shown = n_design - int((dark & design).sum())
    if len(big) < MIN_AREAS or held < AREAS_SHARE * max(1, shown):
        return None
    # colour between the lines: the areas show at least two different colours (a black and
    # white line drawing has nothing to flatten)
    K = int(cmap.max()) + 2
    pairs = np.bincount((labels[inside] * K + (cmap[inside] + 1)).ravel(), minlength=n * K).reshape(n, K)
    mains = {int(pairs[k].argmax()) - 1 for k in big}
    mains.discard(-1)
    mains = sorted(mains)
    if not any(float(np.linalg.norm(centers[a] - centers[b])) >= SAME_COLOR_DE
               for i, a in enumerate(mains) for b in mains[i + 1:]):
        return None
    # most strong colour borders lie on the line (a logo's colours meet with no line between)
    # (not counting the soft halo right beside the line, which is neither colour)
    near = cv2.dilate(closed.astype(np.uint8), _disc(max(2.0, 0.75 * w))).astype(bool)
    clear = inside & ~near
    strong = 0
    for a, b in ((cmap[:, :-1], cmap[:, 1:]), (cmap[:-1, :], cmap[1:, :])):
        ins = (clear[:, :-1] & clear[:, 1:]) if a.shape[1] == W - 1 else (clear[:-1, :] & clear[1:, :])
        diff = ins & (a != b) & (a >= 0) & (b >= 0)
        if diff.any():
            d = np.linalg.norm(centers[a[diff]] - centers[b[diff]], axis=1)
            strong += int((d >= STRONG_DE).sum())
    line_len = float(line.sum()) / max(1.0, w)
    if line_len < ON_LINE_SHARE * (line_len + strong):
        return None
    return {"dark_ids": dark_ids, "ink": np.asarray(centers[ink], float), "dark": dark,
            "line": line, "closed": closed, "width_px": w,
            "near": near,
            "labels": labels, "stats": stats, "areas": big, "min_px": min_px}


def flatten(cmap: np.ndarray, lab: np.ndarray, centers: np.ndarray, alive: list, bg_id,
            fg: np.ndarray, ppm: float) -> dict:
    """Give each closed-in area of outlined art one colour (in place, in `cmap`), keeping
    real second colours. Returns {"found", "areas", "changed"} for the summary, and the
    pairs of colours found to be shades of each other."""
    seen = find(cmap, centers, alive, bg_id, fg, ppm)
    if seen is None:
        return {"found": False, "areas": 0, "changed": 0}
    labels, stats, w = seen["labels"], seen["stats"], seen["width_px"]
    ink = seen["ink"]
    near_line = seen["near"]
    skip = max(2.0, EDGE_SKIP_MM * ppm)          # the blurred edge itself isn't measured
    band = max(3.0, EDGE_BAND_MM * ppm)
    pad = int(math.ceil(skip + band)) + 2
    speck_px = SPECK_MM2 * ppm * ppm
    changed = areas = 0
    shades: dict = {}                            # (area's colour, its shade): pixels joined

    def step_across(lab_sub, m_a, m_b):
        """How far apart two colours are just either side of the edge where they meet
        (None if they hardly meet)."""
        to_b = cv2.distanceTransform((~m_b).astype(np.uint8), cv2.DIST_L2, 3)
        to_a = cv2.distanceTransform((~m_a).astype(np.uint8), cv2.DIST_L2, 3)
        ring_a = m_a & (to_b > skip) & (to_b <= skip + band)
        ring_b = m_b & (to_a > skip) & (to_a <= skip + band)
        if ring_a.sum() < 8:                     # a thin shape: all of it near the edge
            ring_a = m_a & (to_b <= skip + band)
        if ring_b.sum() < 8:
            ring_b = m_b & (to_a <= skip + band)
        if ring_a.sum() < 8 or ring_b.sum() < 8:
            return None
        return float(np.linalg.norm(np.median(lab_sub[ring_a], axis=0) - np.median(lab_sub[ring_b], axis=0)))

    for k in seen["areas"]:
        x, y, bw, bh = (int(stats[k, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP,
                                                    cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
        y0, y1 = max(0, y - pad), min(cmap.shape[0], y + bh + pad)
        x0, x1 = max(0, x - pad), min(cmap.shape[1], x + bw + pad)
        region = labels[y0:y1, x0:x1] == k
        sub = cmap[y0:y1, x0:x1]
        ids, counts = np.unique(sub[region], return_counts=True)
        if len(ids) < 2:
            continue
        main = int(ids[counts.argmax()])
        lab_sub = lab[y0:y1, x0:x1]
        rim = near_line[y0:y1, x0:x1]
        before = changed
        # First what is plainly the area's own colour (a touch lighter or darker), the
        # line's halo and noise. Then, against the area as it now stands, the rest, nearest
        # colour first and again until nothing more joins (a gradient is a chain of shades,
        # each blending into the next).
        for final in (False, True, True, True, True):
            m_main = region & (sub == main)
            med_main = np.median(lab_sub[m_main], axis=0)
            ids, counts = np.unique(sub[region], return_counts=True)
            todo = []
            for c, n_c in zip(ids.tolist(), counts.tolist()):
                if c == main or c < 0:
                    continue
                m_c = region & (sub == c)
                med_c = np.median(lab_sub[m_c], axis=0)
                todo.append((float(np.linalg.norm(med_c - med_main)), c, n_c, m_c, med_c))
            joined = False
            for de, c, n_c, m_c, med_c in sorted(todo, key=lambda t: t[0]):
                why = None
                if float(np.linalg.norm(med_c - ink)) < de:
                    pass                                      # nearer the outline's colour: the
                                                              # line's own soft edge, it stays line
                elif de < SAME_COLOR_DE:
                    why = "same"                              # the same colour, a touch off
                elif n_c < speck_px and de < SPECK_KEEP_DE:
                    why = "speck"                             # noise
                elif float((m_c & rim).sum()) >= RIM_SHARE * n_c:
                    pass                                      # the line's soft edge: left to the
                                                              # clean-up after, which keeps the
                                                              # line's width
                elif final:
                    # how the two colours meet: a sharp edge shows nearly the full
                    # difference just either side of it; a blend shows little of it
                    step = step_across(lab_sub, m_c, m_main)
                    if step is not None and step < SOFT_EDGE * de:
                        why = "blend"                         # a gradient: shading
                    elif de < SHADE_DE and not _hue_differs(med_c, med_main):
                        why = "shade"                         # a lighter or darker shade
                if TRACE is not None:
                    TRACE.append((k, c, n_c, np.round(med_c).tolist(), np.round(med_main).tolist(),
                                  round(de, 1), round(float(np.linalg.norm(med_c - ink)), 1), why))
                if why:
                    sub[m_c] = main
                    changed += int(n_c)
                    joined = True
                    # (only what lies away from the line counts as a shade of the area: the
                    # soft edge along a line can match any colour in the picture)
                    away = int((m_c & ~rim).sum())
                    if why in ("same", "blend", "shade") and away:
                        key = (main, c, why == "blend")
                        shades[key] = shades.get(key, 0) + away
                    if final:
                        break                                 # measure the rest against the new area
            if final and not joined:
                break
        areas += 1 if changed > before else 0
    # Colours that turned out to be shades of one another in some area are one thread
    # everywhere: an ear that lies wholly in the picture's shadow matches the other ear.
    pairs = [(a, b, BLEND_DE if blend else SHADE_DE)
             for (a, b, blend), n in sorted(shades.items(), key=lambda t: -t[1])
             if n >= AREA_MIN_MM2 * ppm * ppm]
    return {"found": True, "areas": int(areas), "changed": int(changed),
            "line_mm": round(w / ppm, 2), "pairs": pairs}
