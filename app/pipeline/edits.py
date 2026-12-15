"""The user's own changes to a design, made by clicking on the preview:

  {"type": "delete",  "at": [u, v]}                 remove the area under the click
  {"type": "outline", "at": [u, v]}                 sew just its outline, not the inside
  {"type": "color",   "at": [u, v], "hex": "#..."}  sew that one area in another color
  {"type": "recolor", "from": "#...", "hex": "#..."}  change a thread color everywhere
                                                     (choosing a color already in the design
                                                     merges the two)
  {"type": "retype",  "at": [u, v], "text": "...", "style": "block"}
                                                    sew the clicked words in the embroidery
                                                    font instead (empty text removes them)
  {"type": "text",    "at": [u, v], "text": "...", "size": h, "style": "block",
                      "hex": "#..."}                add words, centred on the click, with a
                                                    cap height of h (a fraction of the size)
                      + "arc": "over" | "under", "across": d   set them round a circle d
                                                    across (a fraction of the size); with
                                                    "pivot": "centre" the click is the
                                                    circle's centre, else the words' middle
                      + "mono": "classic" | "close"  a monogram: the middle letter at height
                                                    h, the side letters 55 % or 75 % of it
  {"type": "look",    "at": [u, v], "look": "satin" | "fill" | "outline" | "omit"}
                                                    sew the area another way: "smooth and
                                                    shiny" satin, "flat and woven" fill,
                                                    outline only, or not at all
  {"type": "look",    "at": [u, v], "look": "applique"}   fabric instead of stitches: an
                                                    outline, a stop to lay the fabric, a
                                                    tack-down and a satin border (applique.py)
  {"type": "applique", "at": [u, v], "how": "precut" | "trim" | "raw",
   "edge": "satin" | "zigzag" | "blanket", "width": mm}
                                                    an appliqué part's own choices (a new
                                                    edge starts at its usual width)
  {"type": "angle",   "at": [u, v], "deg": a}       turn a fill's stitches to `a` degrees
                                                    (the engine's own measure: rows run at
                                                    `a` from the x axis, y pointing down)
  {"type": "tiny",    "mm": s}                      remove tiny pieces: areas smaller than
                                                    s x s mm and lines shorter than 2s mm
                                                    (never lettering: the dot of an i stays)

"Show more" (roadmap Step 3):
  {"type": "settings", "at": [u, v], "spacing": mm, "underlay": "auto|none|center|edge|
                       edge_zigzag|zigzag|fill", "pull": mm, "split": mm}
                                                    a part's own density (row spacing),
                                                    underlay, pull compensation (per side)
                                                    and split-satin length; a value left
                                                    out (or null) stays automatic
  {"type": "ends",    "at": [u, v], "start": [u, v], "end": [u, v]}
                                                    where the part starts and ends
  {"type": "pattern", "at": [u, v], "pattern": "rows" | "contour" | "spiral"}
  {"type": "stop",    "at": [u, v], "on": bool, "why": "..."}   the machine stops before it
  {"type": "threadends", "tie": mm, "passes": n, "trim": mm}   ties and trims, whole design
  {"type": "mirror",  "axis": "x" | "y"}              flip the whole design
  {"type": "repeat",  "count": n, "gap": mm, "dir": "across" | "down"}   copies in a row
  {"type": "directions", "at": [u, v], "lines": [u0, v0, u1, v1, ...]}  stitch-direction
                     lines across a fill; the stitches turn smoothly from one to the next
                                                    a fill's rows: straight, following the
                                                    shape (rings), or one spiral
  {"type": "sew",     "at": [u, v], "when": "first" | "last" | "auto"}
                                                    sew it first or last of its color
  {"type": "colororder", "hex": ["#...", ...]}      the order the colors are sewn in
  {"type": "reshape", "at": [u, v], "ring": [u, v, ...]}   a new outline for the part
                      (a line: "line": [u, v, ...]) (holes it had stay)
  {"type": "cut",     "at": [u, v], "line": [u0, v0, u1, v1], "keep": [u, v]}
                                                    a knife across the part: the piece
                                                    with `keep` in it stays
  {"type": "draw",    "points": [u, v, ...], "closed": bool, "width": mm, "hex": "#...",
                      "look": "auto|fill|satin|line", "replace": [u, v]}
                                                    a new part drawn with the pen (a closed
                                                    shape, or a line `width` wide), with
                                                    safe settings chosen by its width;
                                                    `replace` removes the part there first

`at` is the click position measured from the middle of the design, as a fraction of the
design's size, so a change still lands on the same area after the design is resized.

Edits are applied in order to the classified objects, before any stitches are made.
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import split as split_geom, unary_union

from . import applique, classify, handwork, lettering, turning
from .common import hex_of, polygons_of

TEXT_GROUP = 10000          # sewing-order groups for added words, after retyped rows

# Satin chosen by hand may be wider than the engine would choose on its own: from
# satin_max_mm the long stitches are split like brickwork (stitch.split_long), as Hatch and
# Embrilliance split a satin that is made too wide. Past about 10 mm it snags even split
# (training 12-10: split satin 7-10 mm, fill above).
SATIN_HAND_MAX_MM = 10.0
FILL_MIN_WIDTH_MM = 1.5     # narrower than this a fill can't lay rows; it sews as a line

# Limits for a part's own settings (training 12-10 "Step 3 show more": 0.40 mm is normal for
# 40-weight thread, 0.30 for patches, about 0.60 on light fabric; pull compensation 0-1 mm,
# more than 0.6 means the stabilizer is wrong; split satin from 7 mm, 5-10 allowed)
SPACING_MM = (0.30, 0.80)
PULL_MM = (0.0, 1.0)
SPLIT_MM = (5.0, 10.0)
UNDERLAYS = ("auto", "none", "center", "edge", "edge_zigzag", "zigzag", "fill")
SLIVER_MM = 1.0             # knife pieces thinner than this are dropped
DRAW_LINE_MAX_MM = 1.5      # a drawn line narrower than this is sewn as a running line
DRAW_SATIN_BAND_MM = 4.0    # a drawn closed shape this narrow or less is sewn as satin


def shape_of(obj: dict):
    """The ground an object covers, for deciding what a click landed on."""
    if obj["kind"] == "fill":
        return obj["poly"]
    if obj["kind"] == "satin":
        return obj["outline"]
    return obj["line"].buffer(0.8)


def _rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(hex_color)
    return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))


def width_of(obj: dict) -> float:
    """How wide an area is, the measure satin and fill limits are judged by."""
    if obj["kind"] in ("satin", "run") and obj.get("width_mm") is not None:
        return float(obj["width_mm"])
    return float(classify.typical_width(shape_of(obj)))


def look_of(obj: dict) -> str:
    if obj.get("applique"):
        return "applique"
    if obj["kind"] == "satin":
        return "satin"
    if obj["kind"] == "run":
        return "outline" if obj.get("outlined") else "line"
    return "fill"


def looks(obj: dict, rules: dict) -> dict:
    """Which ways of sewing this area are offered, each None (fine) or a one-line reason it
    would sew badly, for the click card to grey it out."""
    w = width_of(obj)
    smin = rules.get("satin_min_mm", 1.6)
    satin = None
    if obj["kind"] != "satin":
        if obj.get("text_row") is not None:
            satin = "Words are sewn by the Words setting."
        elif w > SATIN_HAND_MAX_MM:
            satin = f"Too wide for satin ({w:.0f} mm): long stitches snag. Over {SATIN_HAND_MAX_MM:.0f} mm, fill sews it well."
        elif w < 0.6 * smin:
            satin = "Too thin for satin. It sews best as a line."
    fill = None
    if obj["kind"] != "fill":
        if w < FILL_MIN_WIDTH_MM:
            fill = "Too thin to fill. It sews best as a line or satin."
        elif obj.get("text_row") is not None:
            fill = "Words are sewn by the Words setting."
    outline = None
    if obj["kind"] == "run":
        outline = "It's already a line."
    # fabric instead of stitches (appliqué): filled parts big enough to cut and border
    if obj.get("text_row") is not None or obj.get("seq") is not None:
        fabric = "Words are sewn in thread."
    elif obj["kind"] != "fill":
        fabric = "Only filled parts can be fabric. Choose Flat and woven first."
    elif obj.get("texture"):
        fabric = "This part is a texture, sewn in thread."
    else:
        fabric = applique.why_not(obj["poly"])
    return {"satin": satin, "fill": fill, "outline": outline, "applique": fabric}


def _as_satin(obj: dict, rules: dict) -> list | None:
    """Satin columns (with any small fill patches) for an area, or None if it won't make
    columns (too wide, too round, an uneven blob)."""
    poly = shape_of(obj)
    hand = dict(rules, satin_max_mm=max(rules.get("satin_max_mm", 7.0), SATIN_HAND_MAX_MM))
    out = []
    for p in polygons_of(poly):
        cols = classify.try_satin(p, hand)
        if not cols:
            return None
        out += classify.satin_objects(cols, obj["color"])
    return out or None


def _as_fill(obj: dict) -> list:
    return [{"kind": "fill", "color": obj["color"], "poly": p, "area_mm2": float(p.area)}
            for p in polygons_of(shape_of(obj)) if p.area > 0.5]


def is_tiny(obj: dict, s: float) -> bool:
    """A piece "Remove tiny pieces" takes at size `s` mm. The screens show the same choice
    before it is made, from each area's `size`."""
    if obj.get("text_row") is not None or obj.get("seq") is not None:
        return False
    return size_of(obj) < (2.0 * s if obj["kind"] == "run" else s * s)


def size_of(obj: dict) -> float:
    """A line's length, or an area's square millimetres."""
    if obj["kind"] == "run":
        return float(obj["line"].length)
    return float(shape_of(obj).area)


def find(objects: list, x: float, y: float):
    """Index of the object under a point: the smallest one there, so details win over the
    big area they sit on. None if the click hit nothing."""
    pt = Point(x, y)
    inside, near = None, None
    for i, o in enumerate(objects):
        shape = shape_of(o)
        if shape.contains(pt):
            if inside is None or shape.area < inside[0]:
                inside = (shape.area, i)
        elif inside is None and shape.distance(pt) < 0.3:
            # just outside: only used when the click is inside nothing (the screens pick
            # what the click is inside, so a thin line beside a part mustn't win here)
            if near is None or shape.area < near[0]:
                near = (shape.area, i)
    best = inside or near
    return None if best is None else best[1]


def _clamp(v, lo_hi):
    return min(lo_hi[1], max(lo_hi[0], float(v)))


def _pts(flat, ref: float) -> list:
    """[u, v, u, v, ...] fractions of the design size to [(x, y)] in mm."""
    vals = [float(v) * ref for v in flat]
    return list(zip(vals[0::2], vals[1::2]))


def _keep_state(new: list, old: dict) -> list:
    """Carry what a part had (its place in the sewing order, its own settings) to the parts
    that replace it."""
    for o in new:
        for k in ("seq", "group", "sew_last", "sew_first", "custom"):
            if k in old:
                o[k] = old[k]
    return new


def _no_slivers(geom) -> list:
    return [p for p in polygons_of(geom)
            if p.area > 0.5 and not p.buffer(-SLIVER_MM / 2).is_empty]


def _as_parts(poly, color: int, rules: dict, prefer: str) -> list:
    """Objects for a reshaped, cut or drawn area, sewn the way it was (`prefer`) when that
    still sews well; otherwise as its width allows."""
    out = []
    for p in polygons_of(poly):
        tmp = {"kind": "fill", "color": color, "poly": p, "area_mm2": float(p.area)}
        if prefer == "satin" and not looks(tmp, rules)["satin"]:
            sat = _as_satin(tmp, rules)
            if sat:
                out += sat
                continue
        if classify.typical_width(p) < FILL_MIN_WIDTH_MM:
            for ring in [p.exterior, *p.interiors]:
                if ring.length >= 3.0:
                    out.append({"kind": "run", "color": color, "line": LineString(ring.coords),
                                "bean": False, "width_mm": 0.4})
            continue
        out.append(tmp)
    return out


def satin_along(line: LineString, width: float, color: int) -> list:
    """Satin columns of a set width along a drawn line, split at sharp corners (a column
    turning a corner fans and bunches)."""
    n = max(4, int(math.ceil(line.length / classify.SATIN_STEP_MM)))
    center = np.array([line.interpolate(line.length * k / n).coords[0] for k in range(n + 1)])
    half = np.full(len(center), width / 2.0)
    out = []
    for a, b in classify._split_at_corners(center, width / 2.0):
        c, h = center[a:b], half[a:b]
        if len(c) < 4:
            continue
        left, right = classify.column_rails(c, h)
        outline = classify.column_outline(c, h, left, right)
        out.append({"kind": "satin", "color": color, "center": c, "half": h, "left": left,
                    "right": right, "outline": outline, "width_mm": float(width),
                    "area_mm2": float(outline.area)})
    return out


def drawn(e: dict, ref: float, color: int, rules: dict) -> tuple[list, str | None]:
    """The objects for a part drawn with the pen, and a note if it couldn't be drawn. Loops
    and "fish tails" from a shaky hand are cleaned away (Design Doodler does the same); the
    width decides the stitch: a thin line runs, a band is satin, anything wider is filled."""
    pts = _pts(e["points"], ref)
    look = e.get("look") or "auto"
    if e.get("closed") and len(pts) < 3:
        return [], "Draw at least three points to make a shape."
    # curve points: the outline bends smoothly through them (handwork.curved)
    pts = handwork.curved(pts, e.get("curves"), bool(e.get("closed")))
    if e.get("closed"):
        poly = Polygon(pts).buffer(0).buffer(0.3).buffer(-0.3)
        if poly.is_empty or poly.area < 2.0:
            return [], "That shape is too small to sew."
        if look == "line":
            return [{"kind": "run", "color": color, "line": LineString(p.exterior.coords),
                     "bean": True, "width_mm": 0.8} for p in polygons_of(poly)], None
        # a drawn shape is filled; a narrow band (a stroke drawn round) is satin
        prefer = "satin" if look == "satin" or (
            look == "auto" and classify.typical_width(poly) <= DRAW_SATIN_BAND_MM) else "fill"
        return _as_parts(poly, color, rules, prefer), None
    if len(pts) < 2:
        return [], "Draw a line of at least two points."
    line = LineString(pts).simplify(0.1)
    if line.length < 2.0:
        return [], "That line is too short to sew."
    width = _clamp(e.get("width", 0.8), (0.3, 30.0))
    if look == "line" or (look == "auto" and width < DRAW_LINE_MAX_MM):
        return [{"kind": "run", "color": color, "line": line, "bean": width >= 0.8,
                 "width_mm": min(width, 1.0)}], None
    if look == "fill" or width > SATIN_HAND_MAX_MM:
        band = line.buffer(width / 2.0, cap_style=2, join_style=1)
        return _as_parts(band, color, rules, "fill"), None
    return satin_along(line, max(width, rules.get("satin_min_mm", 1.6)), color), None


def _settings(e: dict) -> dict:
    """A part's own settings from a "settings" edit, within the safe limits."""
    c = {}
    if e.get("spacing") is not None:
        c["spacing"] = _clamp(e["spacing"], SPACING_MM)
    if e.get("pull") is not None:
        c["pull"] = _clamp(e["pull"], PULL_MM)
    if e.get("split") is not None:
        c["split"] = _clamp(e["split"], SPLIT_MM)
    if e.get("underlay") in UNDERLAYS and e.get("underlay") != "auto":
        c["underlay"] = e["underlay"]
    return c


def _cut(shape, line: LineString, keep: Point):
    """The piece of a shape on `keep`'s side of a knife line (drawn across it, extended so it
    crosses the whole shape)."""
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    d = math.hypot(x1 - x0, y1 - y0)
    if d < 1e-6:
        return None
    big = 4 * max(shape.bounds[2] - shape.bounds[0], shape.bounds[3] - shape.bounds[1], d)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    knife = LineString([(x0 - ux * big, y0 - uy * big), (x1 + ux * big, y1 + uy * big)])
    pieces = [g for g in split_geom(shape, knife).geoms if g.area > 0]
    if len(pieces) < 2:
        return None
    side = lambda g: (ux * (g.representative_point().y - y0) - uy * (g.representative_point().x - x0)) > 0  # noqa: E731
    mine = (ux * (keep.y - y0) - uy * (keep.x - x0)) > 0
    kept = [g for g in pieces if side(g) == mine]
    return unary_union(kept) if kept else None


def _color_index(palette: list, order: list, rgb: tuple, after: int) -> int:
    """Index of rgb in the palette, adding it (sewn right after color `after`) if new."""
    for i, c in enumerate(palette):
        if tuple(c) == tuple(rgb):
            return i
    palette.append(tuple(rgb))
    new = len(palette) - 1
    order.insert(order.index(after) + 1 if after in order else len(order), new)
    return new


def _style(e: dict) -> str:
    style = str(e.get("style") or "block")
    return style if style in lettering.STYLES else "block"


def _clean_text(value) -> str:
    return " ".join(str(value or "").split())[:80]


def apply(classified: dict, palette: list, edits: list, ref: float,
          rules: dict | None = None) -> tuple[dict, list, int]:
    """Returns (classified with the edits applied, the palette, how many edits took effect).
    `ref` is the design's size in mm, which `at` positions are fractions of. `rules` are
    needed to sew retyped or added words."""
    objects = list(classified["objects"])
    palette = [tuple(c) for c in palette]
    order = list(classified["order"])
    rows = {r["row"]: dict(r) for r in classified.get("rows", [])}
    rules = rules or {}
    applied = 0
    fixed_order = bool(classified.get("order_fixed"))
    auto_order = classified.get("auto_order")
    notes = []                  # edits that couldn't be done, and why, for the screens
    advice = []                 # warnings about edits that were done as asked
    over = dict(classified.get("rules_over") or {})   # design-wide numbers the user set
    for n_edit, e in enumerate(edits or []):
        try:
            kind = e["type"]
            if kind == "threadends":
                # ties and trims for the whole design (training 12-10 Step 4: ties 0.5-1.5
                # mm, never over 2; up to 3 passes; hops this long or longer are trimmed)
                for key, field, lo, hi in (("tie_mm", "tie", 0.5, 1.5), ("tie_passes", "passes", 1, 3),
                                           ("trim_jump_mm", "trim", 1.0, 10.0)):
                    if e.get(field) is None:
                        over.pop(key, None)
                    else:
                        v = _clamp(e[field], (lo, hi))
                        over[key] = int(round(v)) if key == "tie_passes" else v
                applied += 1
                continue
            if kind == "stitch":
                continue                        # done on the finished stitches (handwork)
            if kind == "align":
                done = _align(objects, rows, e, ref)
                if done is None:
                    notes.append({"index": n_edit, "text": "Pick at least two parts to line up, or three to space evenly."})
                    continue
                objects, rows = done
                applied += 1
                continue
            if kind in ("mirror", "repeat"):
                done = _whole(objects, rows, e)
                if done is None:
                    continue
                objects, rows = done
                applied += 1
                continue
            if kind == "text":
                text = _clean_text(e.get("text"))
                size = float(e["size"]) * ref
                if not lettering.letters_of(text) or not (1.0 <= size <= 200.0):
                    continue
                style = _style(e)
                ax, ay = float(e["at"][0]) * ref, float(e["at"][1]) * ref
                arc = e.get("arc") if e.get("arc") in ("over", "under") else None
                if e.get("mono") in lettering.MONO_SIDE:
                    pls = lettering.monogram(text, size, ax, ay, style, e["mono"])
                elif arc:
                    pls = lettering.layout(text, size, 0.0, 0.0, style, anchor="baseline",
                                           min_track=rules.get("letter_gap_min_mm", 0.6))
                else:
                    pls = lettering.layout(text, size, ax, ay, style,
                                           min_track=rules.get("letter_gap_min_mm", 0.6))
                new = lettering.objects(pls, 0, rules, style, lettering.text_style(size),
                                        group=TEXT_GROUP + n_edit)
                if arc:
                    # `across` is the circle the lettering stands on; `at` is its centre
                    # (pivot "centre", for words round a badge) or the middle of the words
                    radius = float(e.get("across") or 0.0) * ref / 2.0
                    cy = ay
                    if e.get("pivot") != "centre":
                        cy = ay - (radius + size / 2) if arc == "under" else ay + radius + size / 2
                    new = _on_circle(new, pls, style, size, (ax, cy), radius, arc == "under")
                    if new is None:
                        least = 2 * lettering.ARC_MIN_RADIUS * size / 25.4
                        notes.append({"index": n_edit, "text":
                                      "Those words don't fit round a circle that size. Use a bigger circle "
                                      f"(at least {least:.1f} in across for letters this tall), shorter words, "
                                      "or smaller letters."})
                        continue
                    if radius < lettering.ARC_EASY_RADIUS * size - 0.05:
                        advice.append(f'The circle is tight for "{text}", so the letters fan out. '
                                      f"A circle at least {2 * lettering.ARC_EASY_RADIUS * size / 25.4:.1f} in "
                                      "across, or smaller letters, reads better.")
                small = lettering.size_advice(text, min(pl.H for pl in pls), style, rules)
                if small:
                    advice.append(small)
                color = _color_index(palette, order, _rgb(e["hex"]), order[-1] if order else -1)
                if color not in order:
                    order.append(color)
                objects.extend(dict(o, color=color) for o in new)
                applied += 1
                continue
            if kind == "tiny":
                s = float(e["mm"])
                if not 0.2 <= s <= 10.0:
                    continue
                kept = [o for o in objects if not is_tiny(o, s)]
                if len(kept) == len(objects) or not kept:
                    continue
                objects = kept
                applied += 1
                continue
            if kind == "recolor":
                src, dst = _rgb(e["from"]), _rgb(e["hex"])
                idx = [i for i, c in enumerate(palette) if tuple(c) == src]
                if not idx:
                    continue
                i = idx[0]
                same = [j for j, c in enumerate(palette) if tuple(c) == dst and j != i]
                if same:                        # merge into the color that is already there
                    for o in objects:
                        if o["color"] == i:
                            o["color"] = same[0]
                else:
                    palette[i] = dst
                applied += 1
                continue
            if kind == "colororder":
                want = [_rgb(h) for h in e.get("hex") or []]
                rank = {}
                for i, rgb in enumerate(want):
                    for j, c in enumerate(palette):
                        if tuple(c) == tuple(rgb) and j not in rank:
                            rank[j] = i
                if not rank:
                    continue
                if auto_order is None:
                    auto_order = list(order)
                order = sorted(order, key=lambda c: (rank.get(c, len(want)), order.index(c)))
                fixed_order = True
                applied += 1
                continue
            if kind == "draw":
                if e.get("replace") is not None:
                    r = find(objects, e["replace"][0] * ref, e["replace"][1] * ref)
                    old = objects[r] if r is not None else None
                else:
                    old = None
                hexc = e.get("hex")
                color = (_color_index(palette, order, _rgb(hexc), order[-1] if order else -1)
                         if hexc else (old["color"] if old else (order[-1] if order else 0)))
                if color not in order:
                    order.append(color)
                new, note = drawn(e, ref, color, rules)
                if not new:
                    notes.append({"index": n_edit, "text": note or "That couldn't be sewn."})
                    continue
                if old is not None:
                    objects.remove(old)
                    _keep_state(new, {k: v for k, v in old.items() if k in ("custom",)})
                for o in new:
                    o["drawn"] = True
                objects.extend(new)
                applied += 1
                continue
            n = find(objects, e["at"][0] * ref, e["at"][1] * ref)
            if n is None:
                continue
            obj = objects[n]
            if kind in ("move", "center"):
                mates = _mates(objects, n)
                if kind == "move":
                    dx = _clamp(float(e["by"][0]) * ref, (-2 * ref, 2 * ref))
                    dy = _clamp(float(e["by"][1]) * ref, (-2 * ref, 2 * ref))
                else:
                    # centre it on the rest of the design (a name under a logo)
                    rest = [shape_of(o) for i, o in enumerate(objects) if i not in mates]
                    rest = [g for g in rest if g is not None and not g.is_empty]
                    if not rest:
                        notes.append({"index": n_edit, "text": "There is nothing else in the design to centre it on."})
                        continue
                    ax0, ay0, ax1, ay1 = _box(objects, mates)
                    bx0, by0, bx1, by1 = unary_union(rest).bounds
                    dx = (bx0 + bx1 - ax0 - ax1) / 2 if e.get("axis") in ("x", "both") else 0.0
                    dy = (by0 + by1 - ay0 - ay1) / 2 if e.get("axis") in ("y", "both") else 0.0
                if abs(dx) < 0.01 and abs(dy) < 0.01:
                    continue
                objects, rows = _shift_parts(objects, rows, mates, dx, dy)
                applied += 1
                continue
            if kind == "settings":
                c = _settings(e)
                o2 = dict(obj)
                if c:
                    o2["custom"] = c
                else:
                    o2.pop("custom", None)
                objects[n] = o2
                applied += 1
                continue
            if kind == "stop":
                # the machine stops before this part (to add appliqué fabric, a patch, a
                # change of hoop, or just to check); training 12-10: a stop's reason goes
                # on the worksheet
                o2 = dict(obj)
                if e.get("on", True):
                    o2["stop"] = str(e.get("why") or "").strip()[:60] or True
                else:
                    o2.pop("stop", None)
                objects[n] = o2
                applied += 1
                continue
            if kind == "directions":
                # several stitch-direction lines in one fill (Step 4); none: back to one
                if obj["kind"] != "fill" or obj.get("texture"):
                    notes.append({"index": n_edit, "text": "Direction lines are for filled areas."})
                    continue
                flat = _pts(e.get("lines") or [], ref)
                pairs = [(flat[i], flat[i + 1]) for i in range(0, len(flat) - 1, 2)]
                o2 = dict(obj)
                o2.pop("dirs", None)
                if not pairs:
                    objects[n] = o2
                    applied += 1
                    continue
                if turning.lines_cross(pairs):
                    notes.append({"index": n_edit, "text": "Two direction lines cross. Draw them so they don't touch."})
                    continue
                first = pairs[0]
                deg = math.degrees(math.atan2(first[1][1] - first[0][1], first[1][0] - first[0][0])) % 180.0
                o2["angle"] = deg
                o2.pop("pattern", None)
                if len(pairs) > 1:
                    if turning.frame_across(shape_of(obj), pairs) is None:
                        notes.append({"index": n_edit, "text": "The stitches can't turn that sharply here, so they all go the way of the first line."})
                    else:
                        o2["dirs"] = pairs
                objects[n] = o2
                applied += 1
                continue
            if kind == "pattern":
                from .contour import why_not
                want = e.get("pattern")
                if obj["kind"] != "fill" or want not in ("rows", "contour", "spiral"):
                    continue
                reason = why_not(obj, want)
                if reason:
                    notes.append({"index": n_edit, "text": reason})
                    continue
                o2 = dict(obj)
                if want == "rows":
                    o2.pop("pattern", None)
                else:
                    o2["pattern"] = want
                objects[n] = o2
                applied += 1
                continue
            if kind == "ends":
                o2 = dict(obj)
                for key, name in (("start", "entry"), ("end", "exit")):
                    if e.get(key) is not None:
                        o2[name] = (float(e[key][0]) * ref, float(e[key][1]) * ref)
                    else:
                        o2.pop(name, None)
                objects[n] = o2
                applied += 1
                continue
            if kind == "sew":
                o2 = dict(obj)
                o2.pop("sew_first", None)
                if e.get("when") == "first":
                    o2["sew_first"] = True
                    o2.pop("sew_last", None)
                elif e.get("when") == "last":
                    o2["sew_last"] = True
                elif e.get("when") == "auto":
                    o2.pop("sew_last", None)
                objects[n] = o2
                applied += 1
                continue
            if kind == "reshape":
                if obj["kind"] == "run":
                    pts = _pts(e.get("line") or [], ref)
                    if len(pts) < 2:
                        continue
                    objects[n] = dict(obj, line=LineString(handwork.curved(pts, e.get("curves"), False)))
                    applied += 1
                    continue
                pts = _pts(e.get("ring") or [], ref)
                if len(pts) < 3:
                    continue
                pts = handwork.curved(pts, e.get("curves"), True)
                old = shape_of(obj)
                holes = unary_union([Polygon(r) for p in polygons_of(old) for r in p.interiors]) \
                    if any(p.interiors for p in polygons_of(old)) else None
                poly = Polygon(pts).buffer(0)
                if holes is not None:
                    poly = poly.difference(holes)
                if poly.is_empty or poly.area < 1.0:
                    notes.append({"index": n_edit, "text": "That outline is too small to sew."})
                    continue
                objects[n:n + 1] = _keep_state(_as_parts(poly, obj["color"], rules, look_of(obj)), obj)
                applied += 1
                continue
            if kind == "cut":
                (x0, y0), (x1, y1) = _pts(e["line"], ref)[:2]
                keep = Point(float(e["keep"][0]) * ref, float(e["keep"][1]) * ref)
                knife = LineString([(x0, y0), (x1, y1)])
                if obj["kind"] == "run":
                    line = obj["line"]
                    hit = line.intersection(knife)
                    if hit.is_empty:
                        notes.append({"index": n_edit, "text": "The knife has to cross the part."})
                        continue
                    pieces = [g for g in split_geom(line, knife).geoms if g.length >= 1.0]
                    if len(pieces) < 2:
                        continue
                    best = min(pieces, key=lambda g: g.distance(keep))
                    objects[n] = dict(obj, line=best)
                    applied += 1
                    continue
                kept = _cut(shape_of(obj), knife, keep)
                if kept is None:
                    notes.append({"index": n_edit, "text": "The knife has to cross the part from one side to the other."})
                    continue
                kept = unary_union(_no_slivers(kept))
                if kept.is_empty:
                    notes.append({"index": n_edit, "text": "Nothing big enough to sew would be left."})
                    continue
                objects[n:n + 1] = _keep_state(_as_parts(kept, obj["color"], rules, look_of(obj)), obj)
                applied += 1
                continue
            if kind == "retype":
                row = obj.get("text_row")
                if row is None or row not in rows:
                    continue
                info = rows[row]
                text = _clean_text(e.get("text"))
                style = _style(e)
                color = obj["color"]
                objects = [o for o in objects if o.get("text_row") != row]
                if text:
                    pls = lettering.fit_box(text, info["glyphs"], style,
                                            rules.get("satin_max_mm", 7.0))
                    if pls:
                        objects.extend(lettering.objects(pls, color, rules, style,
                                                         lettering.text_style(pls[0].H),
                                                         group=row, row=row))
                info["text"] = text or None
                applied += 1
                continue
            if kind == "look":
                look = e.get("look")
                if look == "omit":
                    del objects[n]
                elif look == "outline":
                    kind = "outline"            # handled below, the same as "Outline only"
                elif look == "applique":
                    if obj.get("applique"):
                        continue
                    reason = looks(obj, rules)["applique"]
                    if reason:
                        notes.append({"index": n_edit, "text": reason})
                        continue
                    o2 = {k: v for k, v in obj.items()
                          if k not in ("pattern", "dirs", "angle", "custom", "entry", "exit")}
                    o2["applique"] = {"how": "precut", "width": applique.COVER_MM}
                    objects[n] = o2
                elif look in ("satin", "fill") and look_of(obj) != look:
                    reason = looks(obj, rules)[look]
                    new = None if reason else (_as_satin(obj, rules) if look == "satin"
                                               else _as_fill(obj))
                    if not new:
                        notes.append({"index": n_edit, "text": reason or
                                      "This part's shape won't make neat satin columns, so it stays as it was."})
                        continue
                    for o in new:               # keep what the area already had (its place in
                        for k in ("seq", "group", "sew_last"):     # the order, last-sewn)
                            if k in obj:
                                o[k] = obj[k]
                    objects[n:n + 1] = new
                else:
                    continue
                if kind != "outline":
                    applied += 1
                    continue
            if kind == "applique":
                # an appliqué part's own choices: how the fabric is cut, the border's width
                if not obj.get("applique"):
                    continue
                cur = dict(obj["applique"])
                if e.get("how") in applique.HOWS:
                    cur["how"] = e["how"]
                if e.get("edge") in applique.EDGES and e["edge"] != cur.get("edge", "satin"):
                    cur["edge"] = e["edge"]
                    cur["width"] = applique.EDGE_WIDTH_MM[e["edge"]]   # its usual width
                if e.get("width") is not None:
                    cur["width"] = _clamp(e["width"], applique.EDGE_RANGE_MM[cur.get("edge", "satin")])
                if cur == obj["applique"]:
                    continue
                objects[n] = dict(obj, applique=cur)
                applied += 1
                continue
            if kind == "angle":
                if obj["kind"] != "fill" or obj.get("applique"):
                    notes.append({"index": n_edit, "text": "Only filled areas can be turned. Satin follows its own shape."})
                    continue
                o2 = dict(obj, angle=float(e["deg"]) % 180.0)
                o2.pop("dirs", None)          # one direction again
                objects[n] = o2
                applied += 1
                continue
            if kind == "delete":
                del objects[n]
            elif kind == "color":
                objects[n] = dict(obj, color=_color_index(palette, order, _rgb(e["hex"]),
                                                          obj["color"]))
            elif kind == "outline":
                if obj["kind"] == "run":
                    continue
                rings = []
                for p in polygons_of(shape_of(obj)):
                    rings += [p.exterior, *p.interiors]
                lines = [{"kind": "run", "color": obj["color"], "line": LineString(r.coords),
                          "bean": True, "width_mm": 0.8, "outlined": True}
                         for r in rings if r.length >= 3.0]
                objects[n:n + 1] = lines
            else:
                continue
            applied += 1
        except (KeyError, ValueError, TypeError, IndexError):
            continue                            # a malformed edit is skipped, never fatal
    if any(o.get("placed") or o.get("drawn") for o in objects):
        objects = handwork.trim_under(objects, order, rules)
    advice.extend(applique.advice(objects))
    used = {o["color"] for o in objects}
    return (dict(classified, objects=objects, order=[c for c in order if c in used],
                 rows=list(rows.values()), edit_notes=notes, edit_advice=advice,
                 order_fixed=fixed_order,
                 auto_order=auto_order, rules_over=over),
            palette, applied)


REPEAT_MAX = 12            # copies in one repeat
MIRROR_KEYS = ("entry", "exit")


def _moved(o: dict, fn) -> dict:
    """A part with every position in it passed through fn (an (N, 2) array -> (N, 2) array):
    its shapes, rails, routes, start and end points and direction lines."""
    from shapely import transform as shp_transform

    def geom(g):
        return shp_transform(g, lambda xy: fn(np.asarray(xy, float)))

    def pts(seq):
        return [tuple(p) for p in fn(np.asarray(seq, float).reshape(-1, 2))]

    out = {}
    for k, v in o.items():
        if hasattr(v, "geom_type"):
            out[k] = geom(v)
        elif isinstance(v, np.ndarray) and v.ndim == 2 and v.shape[1] == 2:
            out[k] = fn(v.astype(float))
        elif k in MIRROR_KEYS and v is not None:
            out[k] = pts([v])[0]
        elif k == "dirs" and v:
            out[k] = [tuple(pts([a, b])) for a, b in v]
        elif k == "route" and v:
            out[k] = [pts(seg) for seg in v]
        elif k == "glyphs" and v:
            out[k] = [geom(g) for g in v]
        else:
            out[k] = v
    return out


def _on_circle(objs: list, pls: list, style: str, H: float, centre: tuple, radius: float,
               under: bool):
    """Bend a straight line of lettering (baseline y = 0) round a circle: see
    lettering.arc_plan. Satin letters are moved and turned whole; thin running-stitch
    letters, which are joined word by word, follow the curve point by point. None if the
    words don't fit."""
    plan = lettering.arc_plan(pls, style, H, radius, under)
    if plan is None:
        return None
    cx, cy = centre
    base, mid, k = plan["base"], plan["mid"], plan["k"]

    def rigid(c, t):
        a = -t if under else t
        ca, sa = math.cos(a), math.sin(a)
        bx = cx + base * math.sin(t)
        by = cy + base * math.cos(t) if under else cy - base * math.cos(t)

        def fn(pts):
            v = np.asarray(pts, float) - [c, 0.0]
            return np.column_stack([bx + ca * v[:, 0] - sa * v[:, 1], by + sa * v[:, 0] + ca * v[:, 1]])
        return fn

    def bend(pts):
        p = np.asarray(pts, float)
        t = (p[:, 0] - mid) * k / base
        h = -p[:, 1]                                   # height above the baseline
        r = base - h if under else base + h
        return np.column_stack([cx + r * np.sin(t), cy + r * np.cos(t) if under else cy - r * np.cos(t)])

    out = []
    for o in objs:
        li = o["seq"][1]
        if o["kind"] == "run" or not 0 <= li < len(plan["letters"]):
            out.append(_moved(o, bend))
        else:
            out.append(_moved(o, rigid(*plan["letters"][li])))
    return out


def _mates(objects: list, n: int) -> set:
    """The parts that move together with part n: the whole of a line of words."""
    o = objects[n]
    if o.get("text_row") is not None:
        return {i for i, q in enumerate(objects) if q.get("text_row") == o["text_row"]}
    if o.get("seq") is not None:
        return {i for i, q in enumerate(objects) if q.get("seq") is not None and q["seq"][0] == o["seq"][0]}
    return {n}


def _box(objects: list, idx) -> tuple:
    """The outer box of some parts, by their outlines (not their stitches: training 12-11)."""
    shapes = [shape_of(objects[i]) for i in idx]
    return unary_union([g for g in shapes if g is not None]).bounds


def _shift_parts(objects: list, rows: dict, idx, dx: float, dy: float):
    def shift(a):
        return np.asarray(a, float) + [dx, dy]
    objects = list(objects)
    rows = dict(rows)
    for i in idx:
        objects[i] = dict(_moved(objects[i], shift), placed=True)
        r = objects[i].get("text_row")
        if r is not None and r in rows and not rows[r].get("_moved_now"):
            rows[r] = dict(_moved(rows[r], shift), _moved_now=True)
    for r in list(rows):
        if rows[r].get("_moved_now"):
            rows[r] = {k: v for k, v in rows[r].items() if k != "_moved_now"}
    return objects, rows


ALIGN = ("left", "center", "right", "top", "middle", "bottom", "across", "down")


def _align(objects: list, rows: dict, e: dict, ref: float):
    """Line parts up, or space them evenly (training 12-11: the usual six plus "space evenly
    across / down"; lining up needs two parts, spacing needs three; a line of words counts
    as one; parts line up with the LAST one picked, as in Wilcom and BERNINA)."""
    how = e.get("how")
    if how not in ALIGN:
        return None
    groups = []
    for at in e.get("ats") or []:
        n = find(objects, float(at[0]) * ref, float(at[1]) * ref)
        if n is None:
            continue
        m = _mates(objects, n)
        if m not in groups:
            groups.append(m)
    if len(groups) < (3 if how in ("across", "down") else 2):
        return None
    boxes = [_box(objects, g) for g in groups]
    moves = []
    if how in ("across", "down"):
        k = 0 if how == "across" else 1
        ordered = sorted(range(len(groups)), key=lambda i: boxes[i][k] + boxes[i][k + 2])
        sizes = [boxes[i][k + 2] - boxes[i][k] for i in ordered]
        span = boxes[ordered[-1]][k + 2] - boxes[ordered[0]][k]
        gap = (span - sum(sizes)) / (len(ordered) - 1)
        pos = boxes[ordered[0]][k]
        for i, size in zip(ordered, sizes):
            d = pos - boxes[i][k]
            moves.append((i, (d, 0.0) if k == 0 else (0.0, d)))
            pos += size + gap
    else:
        ax0, ay0, ax1, ay1 = boxes[-1]              # the last part picked stays put
        for i, (x0, y0, x1, y1) in enumerate(boxes[:-1]):
            d = {"left": (ax0 - x0, 0.0), "right": (ax1 - x1, 0.0),
                 "center": ((ax0 + ax1 - x0 - x1) / 2, 0.0),
                 "top": (0.0, ay0 - y0), "bottom": (0.0, ay1 - y1),
                 "middle": (0.0, (ay0 + ay1 - y0 - y1) / 2)}[how]
            moves.append((i, d))
    done = False
    for i, (dx, dy) in moves:
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            continue
        objects, rows = _shift_parts(objects, rows, groups[i], dx, dy)
        done = True
    return (objects, rows) if done else None


def _whole(objects: list, rows: dict, e: dict):
    """Mirror the whole design, or repeat it in a row (training 12-10 Step 4: copies keep the
    color order, so no extra color changes). Returns (objects, rows) or None."""
    shapes = [shape_of(o) for o in objects]
    shapes = [g for g in shapes if g is not None and not g.is_empty]
    if not shapes:
        return None
    minx, miny, maxx, maxy = unary_union(shapes).bounds
    if e["type"] == "mirror":
        axis = e.get("axis", "x")
        if axis not in ("x", "y"):
            return None
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2

        def flip(a):
            a = np.array(a, float)
            if axis == "x":
                a[:, 0] = 2 * cx - a[:, 0]
            else:
                a[:, 1] = 2 * cy - a[:, 1]
            return a
        return ([_moved(o, flip) for o in objects],
                {k: _moved(r, flip) for k, r in rows.items()})
    count = int(e.get("count", 2))
    gap = _clamp(e.get("gap", 5.0), (0.0, 100.0))
    if not 2 <= count <= REPEAT_MAX:
        return None
    down = e.get("dir") == "down"
    step = (maxy - miny if down else maxx - minx) + gap
    out, new_rows = list(objects), dict(rows)
    next_row = max([k for k in rows if isinstance(k, int)] + [o.get("text_row") or 0 for o in objects] + [0]) + 1
    for i in range(1, count):
        dx, dy = (0.0, step * i) if down else (step * i, 0.0)

        def shift(a, dx=dx, dy=dy):
            return np.asarray(a, float) + [dx, dy]
        renum = {}
        for o in objects:
            c = _moved(o, shift)
            for key in ("entry", "exit"):
                c.pop(key, None)                # the copy chooses its own start and end
            r = o.get("text_row")
            if r is not None:
                if r not in renum:
                    renum[r] = next_row
                    next_row += 1
                    if r in rows:
                        new_rows[renum[r]] = dict(_moved(rows[r], shift), row=renum[r])
                c["text_row"] = renum[r]
            out.append(c)
    return out, new_rows


def own_values(o: dict, rules: dict) -> dict:
    """The settings a part is sewn with now (its own, or the automatic ones), for "Show more"."""
    from .stitch import satin_spacing
    c = o.get("custom") or {}
    v = {"custom": bool(c), "underlay": c.get("underlay", "auto")}
    w = width_of(o)
    if o["kind"] == "satin":
        v["spacing"] = c.get("spacing", round(satin_spacing(o.get("spacing_width") or w, rules)
                                               * o.get("spacing_scale", 1.0), 2))
        base = min(0.5, rules.get("pull_comp_mm", 0.35) + 0.05 * w) * min(1.0, w / 2.5)
        v["pull"] = c.get("pull", round(base * o.get("comp_scale", 1.0), 2))
        v["split"] = c.get("split", rules.get("satin_max_mm", 7.0))
    elif o["kind"] == "fill" and not o.get("texture"):
        auto = rules.get("contour_spacing_mm", 0.45) if o.get("pattern") else \
            rules.get("fill_spacing_mm", 0.4) * o.get("spacing_scale", 1.0)
        v["spacing"] = c.get("spacing", round(auto, 2))
        v["pull"] = c.get("pull", rules.get("pull_comp_mm", 0.35))
    else:
        return {}
    return v


def areas(objects: list, palette: list, rows: list | None = None, rules: dict | None = None,
          ends: dict | None = None, order: list | None = None) -> list:
    """What the preview needs to know which area a click lands on: one outline per object.
    Lettering says so, with its words when they are known, so it can be retyped. Each area
    also says how it is sewn now, which other ways are offered (or why not), and the
    direction of a fill's stitches."""
    from .stitch import FILL_ANGLES, best_fill_angle, satins_on_fills
    rules = rules or {}
    on_fills = satins_on_fills(objects, order) if order else {}
    words = {r["row"]: r.get("text") for r in rows or []}
    out = []
    for i, o in enumerate(objects):
        polys = polygons_of(shape_of(o))
        if not polys:
            continue
        p = max(polys, key=lambda q: q.area).simplify(0.2)
        ring = [round(v, 2) for xy in p.exterior.coords for v in xy]
        a = {"kind": o["kind"], "hex": hex_of(palette[o["color"]]),
             "area": round(float(p.area), 1), "ring": ring,
             "look": look_of(o), "width": round(width_of(o), 1), "looks": looks(o, rules),
             "size": round(size_of(o), 2)}
        a["i"] = i
        if o.get("seq") is not None and o.get("text_row") is None:
            a["letters"] = True             # added words: never a "tiny piece"
        own = None if o.get("applique") else own_values(o, rules)
        if own:
            a["own"] = own
        if ends and i in ends:
            a["start"], a["end"] = ends[i]
            a["pinned"] = bool(o.get("entry") or o.get("exit"))
        if o.get("stop"):
            a["stop"] = o["stop"] if isinstance(o["stop"], str) else ""
        if o.get("applique"):
            a["applique"] = applique.settings(o)
        if o.get("sew_first"):
            a["sew"] = "first"
        elif o.get("sew_last"):
            a["sew"] = "last"
        if o["kind"] == "run":
            a["line"] = [round(v, 2) for xy in o["line"].coords for v in xy]
        if o["kind"] == "fill" and not o.get("texture") and not o.get("applique"):
            from .contour import why_not
            a["pattern"] = o.get("pattern") or "rows"
            a["patterns"] = {k: why_not(o, k) for k in ("rows", "contour", "spiral")}
            if o.get("dirs"):
                a["dirs"] = [round(v, 2) for ab in o["dirs"] for xy in ab for v in xy]
            if o.get("angle") is not None:
                a["angle"] = round(float(o["angle"]) % 180.0, 1)
            else:
                # (what the stitch stage will choose; long bending shapes turn with the shape)
                a["angle"] = round(best_fill_angle(o["poly"], FILL_ANGLES[o["color"] % 2],
                                                   rules.get("fill_spacing_mm", 0.4),
                                                   on_fills.get(i)), 1)
                a["auto"] = True
        if o.get("text_row") is not None:
            a["mate"] = f"r{o['text_row']}"
        elif o.get("seq") is not None:
            a["mate"] = f"g{o['seq'][0]}"
        if o.get("text_row") is not None:
            a["text"] = True
            a["words"] = words.get(o["text_row"]) or ""
        out.append(a)
    return out
