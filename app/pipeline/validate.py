"""Stage 9 — Validate.

Check the finished plan against the digitizing rules and the hoop, and boil it down to a
traffic light: green (ready), yellow (will sew, but read the notes), red (won't sew well).

Messages are for the person at the machine: plain words. Wherever the app can fix the
problem itself the message carries one-click fixes, each a label plus the setting to change:
    {"label": "Make it fit", "set": {"size_in": 7.25}}
    {"label": "Sew it lighter", "set": {"density": -1}}
A message about one place in the design also carries `spots`, boxes [x0, y0, x1, y1] in mm,
so the screens can zoom to it ("Show me").
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .common import dist

MM_PER_INCH = 25.4

# Thread piling up, measured on a 1 mm grid as thread length x thread width over the cell's
# area (a density map, as Embrilliance and Wilcom show). Embrilliance turns red at 6 layers,
# but Lauren's production files, which sewed well, reach about 4 layers routinely (99th
# percentile, median file) and 6-7 in a few small places where satins cross and ends tie
# off. So the limits sit above them: of 54 production files, 2 have a spot of 7 layers and
# none of 9 (12-10).
THREAD_MM = 0.3
DENSE_LAYERS = 7.0          # "thread piles up here": stiff, and may break needles
DENSE_RED_LAYERS = 9.0
DENSE_MIN_CELLS = 4         # a spot this many square millimetres big, not one stray cell
CELL_MM = 1.0


def layers_map(plan: dict):
    """Layers of thread on each 1 mm square: (grid, x0, y0)."""
    pts = []
    for b in plan["blocks"]:
        if b["color"] < 0:                      # a towel's flattening layer isn't the design
            continue
        for sg in b["segments"]:
            if len(sg) > 1:
                pts.append(np.asarray(sg, float))
    if not pts:
        return None, 0.0, 0.0
    allp = np.vstack(pts)
    x0, y0 = allp.min(axis=0) - 1.0
    x1, y1 = allp.max(axis=0) + 1.0
    nx, ny = int((x1 - x0) / CELL_MM) + 1, int((y1 - y0) / CELL_MM) + 1
    grid = np.zeros((ny, nx))
    step = 0.25
    for a in pts:
        d = np.diff(a, axis=0)
        n = np.maximum(1, np.ceil(np.hypot(d[:, 0], d[:, 1]) / step)).astype(int)
        seglen = np.hypot(d[:, 0], d[:, 1]) / n
        idx = np.repeat(np.arange(len(d)), n)
        k = np.concatenate([(np.arange(m) + 0.5) / m for m in n])
        p = a[idx] + d[idx] * k[:, None]
        w = np.repeat(seglen, n)
        ix = ((p[:, 0] - x0) / CELL_MM).astype(int)
        iy = ((p[:, 1] - y0) / CELL_MM).astype(int)
        np.add.at(grid, (iy, ix), w)
    return grid * THREAD_MM / (CELL_MM * CELL_MM), float(x0), float(y0)


def dense_spots(plan: dict, limit: float = DENSE_LAYERS) -> list:
    """Places where thread piles up past `limit` layers: [(box, most layers)], worst first."""
    grid, x0, y0 = layers_map(plan)
    if grid is None:
        return []
    import cv2
    mask = (grid >= limit).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, cells = stats[i]
        if cells < DENSE_MIN_CELLS:
            continue
        most = float(grid[lab == i].max())
        out.append(([round(float(x0 + x * CELL_MM), 1), round(float(y0 + y * CELL_MM), 1),
                     round(float(x0 + (x + w) * CELL_MM), 1),
                     round(float(y0 + (y + h) * CELL_MM), 1)], most))
    return sorted(out, key=lambda s: -s[1])


def _boxes(points: list, pad: float = 2.0, most: int = 6) -> list:
    """A few boxes round problem stitches (each a short stitch or long one's midpoint)."""
    out = []
    for x, y in points:
        if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in out):
            continue
        out.append([round(float(v), 1) for v in (x - pad, y - pad, x + pad, y + pad)])
        if len(out) >= most:
            break
    return out


def pick_hoop(w_mm: float, h_mm: float, hoops: list, margin: float):
    """Smallest hoop the design fits in with the safety margin (either way round)."""
    for hoop in sorted(hoops, key=lambda h: h["w_mm"] * h["h_mm"]):
        hw, hh = hoop["w_mm"] - 2 * margin, hoop["h_mm"] - 2 * margin
        if (w_mm <= hw and h_mm <= hh) or (w_mm <= hh and h_mm <= hw):
            return hoop
    return None


def _quarter_down(inches: float) -> float:
    return math.floor(inches * 4 + 1e-6) / 4


def largest_size_in(w: float, h: float, hoops: list, margin: float) -> float:
    """The biggest "widest side" (inches, to a quarter inch) that still fits some hoop."""
    best = 0.0
    for hoop in hoops:
        hw, hh = hoop["w_mm"] - 2 * margin, hoop["h_mm"] - 2 * margin
        best = max(best, min(hw / w, hh / h), min(hh / w, hw / h))
    return _quarter_down(max(w, h) * best * 0.995 / MM_PER_INCH)


TRIMS_PER_1000_WARN = 10.0  # Lauren's production files: median 3, upper quarter 5.4 per 1,000
TRIMS_WARN_MIN = 20         # ... and only once there are this many


def run(plan: dict, stitched: dict, classified: dict, fabric: dict, hoops: list, rules: dict,
        hints: dict | None = None, debug_dir: Path | None = None) -> dict:
    hints = hints or {}
    msgs = []

    def add(level, text, fixes=None, spots=None):
        m = {"level": level, "text": text, "fixes": fixes or []}
        if spots:
            m["spots"] = spots
        msgs.append(m)

    def size_fix(label, inches):
        return {"label": f"{label} ({inches:g} in)", "set": {"size_in": inches}}

    minx, miny, maxx, maxy = plan["bounds"]
    w, h = maxx - minx, maxy - miny
    widest_in = max(w, h) / MM_PER_INCH
    max_in = largest_size_in(w, h, hoops, rules["hoop_margin_mm"]) if w > 0 and h > 0 else 0.0
    density = int(hints.get("density", 0))

    if plan["stitch_count"] == 0:
        add("red", "There is nothing to stitch. Try a bigger size or a simpler picture.")

    # ---- stitch lengths
    too_long, too_short = [], []
    for b in plan["blocks"]:
        for sg in b["segments"]:
            for a, c in zip(sg, sg[1:]):
                d = dist(a, c)
                if d > rules["max_stitch_mm"] + 0.01:
                    too_long.append(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2))
                elif d < rules["min_stitch_mm"] - 0.01:
                    too_short.append(a)
    if too_long:
        add("red", f"{len(too_long)} stitches are too long and could snag.",
            [size_fix("Make it smaller", _quarter_down(widest_in * 0.8))], _boxes(too_long))
    if too_short:
        bigger = min(max_in, _quarter_down(widest_in * 1.25))
        add("yellow", f"{len(too_short)} stitches are very short, and thread could break there.",
            [size_fix("Make it bigger", bigger)] if bigger > widest_in + 0.1 else [],
            _boxes(too_short))

    # ---- thread piling up (a density map, as Embrilliance and Wilcom show)
    piles = dense_spots(plan)
    if piles:
        worst = piles[0][1]
        fixes = [{"label": "Sew it lighter", "set": {"density": density - 1}}] if density > -2 else []
        where = "one place" if len(piles) == 1 else f"{len(piles)} places"
        add("red" if worst >= DENSE_RED_LAYERS else "yellow",
            f"Thread piles up in {where} (about {worst:.0f} layers deep). It can sew stiff "
            "and break needles there.", fixes, [b for b, _ in piles[:6]])

    # ---- hoop
    hoop = pick_hoop(w, h, hoops, rules["hoop_margin_mm"])
    if hoop is None and plan["stitch_count"]:
        biggest = max(hoops, key=lambda x: x["w_mm"] * x["h_mm"])
        add("red", f"This design is too big for the largest hoop ({biggest['name']}).",
            [size_fix("Make it fit", max_in)] if max_in > 0 else [])

    # ---- fabric-specific
    limit = fabric.get("max_height_mm")
    if limit and h > limit + 0.5:
        fit = _quarter_down(max(w, h) * (limit / h) * 0.995 / MM_PER_INCH)
        add("yellow", f"Hat designs sew best under {limit / MM_PER_INCH:.2f} in tall. "
                      f"This one is {h / MM_PER_INCH:.2f} in tall.",
            [size_fix("Make it fit the hat", fit)])
    if fabric.get("warn_large_fills"):
        big = [o for o in stitched["objects"]
               if o["kind"] == "fill" and o.get("area_mm2", 0) > rules["large_fill_mm2"]]
        if big:
            fixes = [size_fix("Make it smaller", _quarter_down(widest_in * 0.75))]
            if density > -2:
                fixes.append({"label": "Sew it lighter", "set": {"density": density - 1}})
            spots = [[round(float(v), 1) for v in o["shape"].bounds] for o in big
                     if o.get("shape") is not None][:6]
            add("yellow", "This design has big solid areas, which can pucker on T-shirts.", fixes,
                spots)

    # ---- detail and text
    if classified.get("dropped_details"):
        n = classified["dropped_details"]
        bigger = min(max_in, _quarter_down(widest_in * 1.25))
        add("yellow", f"{n} tiny detail{'s were' if n != 1 else ' was'} too small to sew and "
                      "left out.",
            [size_fix("Make it bigger", bigger)] if bigger > widest_in + 0.1 else [])
    # Text size, measured on the lettering the classifier found (research rule 5): under
    # text_run_mm it can only be sewn as thin run-stitch letters; under min_text_mm it sews
    # but reads poorly. Offer to enlarge, or for the tiniest text, to leave it out.
    left_out = classified.get("text_left_out") or []
    if left_out:
        auto = rules.get("drop_text_mm", 0.0) <= rules.get("auto_drop_text_mm", 2.0) + 1e-6
        add("yellow",
            f"Some text is only about {max(left_out):.1f} mm tall, too small for any thread to make "
            "readable, so it was left out." if auto else "The tiny text is left out, as you chose.",
            [{"label": "Keep it anyway", "set": {"drop_text_mm": -1}},
             size_fix("Make it bigger", round(min(12.0, (w if w > h else h) / 25.4 * 2.6 / max(left_out)), 1))])
    measured = classified.get("text_heights") or []
    if measured:
        text_mm = measured[0]
        need = min(max_in, math.ceil(widest_in * rules["min_text_mm"] / text_mm * 4) / 4)
        fixes = [size_fix("Make it bigger", need)] if need > widest_in + 0.1 else []
        if text_mm < rules["text_run_mm"]:
            fixes.append({"label": "Leave that text out",
                          "set": {"drop_text_mm": round(text_mm + 0.05, 2)}})
            add("yellow", f"The smallest text is only about {text_mm:.1f} mm tall. Under "
                          f"{rules['text_run_mm']:g} mm it can only be sewn as thin outline "
                          "letters, and may not be readable.", fixes)
        elif text_mm < rules["min_text_mm"] - 0.2:
            add("yellow", f"Some text is small (about {text_mm:.0f} mm tall). It will sew, but "
                          f"{rules['min_text_mm']:g} mm or more reads best.", fixes)
    pct = hints.get("smallest_text_pct")
    if not measured and hints.get("text") and pct:
        text_mm = h * pct / 100.0
        if text_mm < rules["min_text_mm"] - 0.2:
            need = min(max_in, math.ceil(widest_in * rules["min_text_mm"] / text_mm * 4) / 4)
            add("yellow", "This text is too small to sew cleanly "
                          f"(about {text_mm:.0f} mm tall; {rules['min_text_mm']:g} mm is the "
                          "smallest that stays readable).",
                [size_fix("Make it bigger", need)] if need > widest_in + 0.1 else [])

    # ---- size of the job
    design_colors = {b["color"] for b in plan["blocks"] if b["color"] >= 0}
    if len(design_colors) > rules["max_colors"]:
        add("yellow", "This design uses a lot of thread colors. Fewer colors sew faster.")
    if plan["stitch_count"] > 60000:
        add("yellow", f"This is a big job: {plan['stitch_count']:,} stitches.",
            [size_fix("Make it smaller", _quarter_down(widest_in * 0.75))])
    # Trims (Embroidery Legacy qoZg1c6UwEI 16:59: a trim costs about as long as 120
    # stitches; L-etiWJ61tM 1:20: too many trims is a red flag in a bought file)
    trims = int(plan.get("trims") or 0)
    if plan["stitch_count"] and trims >= TRIMS_WARN_MIN \
            and 1000.0 * trims / plan["stitch_count"] > TRIMS_PER_1000_WARN:
        per = 1000.0 * trims / plan["stitch_count"]
        bigger = min(max_in, _quarter_down(widest_in * 1.25))
        add("yellow", f"This design has a lot of trims ({trims}, about {per:.0f} for every "
                      "1,000 stitches). Each one adds sewing time and a thread end to clip. "
                      "Small separate pieces cause them.",
            [size_fix("Make it bigger", bigger)] if bigger > widest_in + 0.1 else [])

    status = "red" if any(m["level"] == "red" for m in msgs) else \
             "yellow" if msgs else "green"
    return {"status": status, "messages": msgs, "hoop": hoop,
            "width_mm": w, "height_mm": h}
