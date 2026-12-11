"""Appliqué: a filled area made of fabric instead of stitches.

The user picks "Fabric (appliqué)" for a filled part. The part then sews as the steps every
appliqué file uses, each machine stop written as a colour change (the one thing every
machine stops at), with plain-words instructions:

    outline  ->  STOP, lay the fabric  ->  tack-down  ->  (STOP, trim)  ->  satin border

Rules from the training session of 12-11 ("Applique": 19 tutorial transcripts, Wilcom,
Hatch and BERNINA help):

* The outline (placement line) is a single run exactly on the shape's edge, 2.5 mm stitches.
* Pre-cut fabric is the default (Wilcom, Hatch, BERNINA, Embrilliance). Its tack-down is a
  zigzag that reaches onto the piece, mostly on the fabric, and is never wider than the
  border that covers it. No stop between tack-down and border.
* Trim-in-place: the tack-down is a run sewn twice, 0.8 mm inside the edge (never a zigzag,
  which is hard to trim close to); the machine stops again so the fabric can be trimmed
  1 to 2 mm from the stitching with the hoop off the machine.
* Raw edge: one bean stitch 1.25 mm inside the edge is both tack-down and finish.
* The border is satin, 4 mm wide (2.5 to 6; under 3 the fabric can poke out), rows 0.4 mm
  apart, on an edge run plus zigzag underlay, centred on the fabric's edge. It is left off
  where a part sewn later hides the edge (the fabric still runs under that part).
* A shape with holes is one piece of fabric; each hole wide enough to cut (8 mm, two
  border widths) gets its own outline, tack-down and border. Smaller holes are sewn over.
* Pieces narrower than 6 mm aren't offered; under 12 mm the app warns.
* Several pieces of one thread: all outlines first, then all tack-downs, then all borders
  (one stop for the lot).
* The cut shape is 1 mm bigger than the outline all round (mySewnet 1.0, Embrilliance 1.5),
  so the tack-down always catches it. Cut files are SVG: Cricut reads 72 units to the inch,
  ScanNCut's CanvasWorkspace 96. Never resize the stitches without cutting new pieces.
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import nearest_points, substring, unary_union

from . import sequence, stitch
from .common import hex_of, polygons_of

COVER_MM = 4.0               # the satin border's width
COVER_RANGE_MM = (2.5, 6.0)
COVER_NARROW_MM = 3.0        # under this the fabric's edge can poke out: warn
COVER_SPACING_MM = 0.4
PLACE_STITCH_MM = 2.5
TACK_ZIGZAG_MM = (2.4, 0.6)  # a pre-cut piece's zigzag: this far onto the fabric, this far off it
TACK_ZIGZAG_STEP_MM = 1.5    # ... a point every 1.5 mm along the edge (3 mm from zig to zig)
TACK_HIDE_MM = 0.4           # ... kept this far inside the border that covers it
TACK_RUN_INSET_MM = 0.8      # trim-in-place: the run tack-down sits this far inside the edge
RAW_INSET_MM = 1.25          # raw edge: the bean line sits this far inside the edge
CUT_GROW_MM = 1.0            # the cut piece is this much bigger than the outline
MIN_PIECE_MM = 6.0           # narrower parts aren't offered as fabric
SMALL_PIECE_MM = 12.0        # under this the app warns (three border widths)
HOLE_MIN_MM = 8.0            # a hole narrower than this is sewn over, not cut
HIDDEN_MIN_MM = 3.0          # a stretch of edge this long under a later part loses its border
COVER_STEP_MM = 0.25         # sample points along the border's centre line
CORNER_CHORD_MM = 1.5        # a corner is a turn measured over this far each side ...
CORNER_TURN_DEG = 50.0       # ... of at least this much
MITRE_MAX = 2.0              # a mitre reaches at most this many half-widths past the corner
MITRE_TIP_MM = 1.5           # ... where its stitches are never shorter than this
SHORT_COVER_MM = 15.0        # a border stretch shorter than this gets a centre-run underlay only
HOWS = ("precut", "trim", "raw")
STEP_NAMES = {
    "place": "Fabric outline: shows where the fabric goes",
    "lay_precut": "Machine stops here: lay the cut fabric piece inside the stitched outline",
    "lay_over": "Machine stops here: lay fabric over the whole stitched outline",
    "trim": "Machine stops here: take the hoop off (leave the fabric hooped), trim the "
            "fabric 1 to 2 mm from the stitching, put the hoop back",
}


def settings(obj: dict) -> dict:
    """An appliqué part's own choices, within the safe limits."""
    a = obj.get("applique") or {}
    how = a.get("how") if a.get("how") in HOWS else "precut"
    width = float(a.get("width") or COVER_MM)
    return {"how": how, "width": min(max(width, COVER_RANGE_MM[0]), COVER_RANGE_MM[1])}


def why_not(poly) -> str | None:
    """None if this shape can be a piece of fabric, or the reason it can't, in plain words."""
    polys = polygons_of(poly)
    if not polys:
        return "There is nothing here to cut from fabric."
    big = max(polys, key=lambda p: p.area)
    if big.buffer(-MIN_PIECE_MM / 2.0).is_empty:
        return (f"Too small for fabric: it is under {MIN_PIECE_MM:.0f} mm wide, and the border "
                "would cover it all. Satin or fill sews it better.")
    return None


def fabric_shape(poly, on_top=None, over=None, cover: float = COVER_MM):
    """The fabric piece for a filled area.

    * A hole stays a hole only if it is wide enough to cut out and border, and nothing is
      sewn in it: a detail inside the area (`on_top`: the ground of the other stitched
      parts) is sewn onto the fabric instead.
    * Under a solid part sewn over its edge (`over`) the fabric runs on by half the border's
      width, so that part holds the edge down (Wilcom: the under piece runs 2 mm under)."""
    out = []
    for p in polygons_of(poly):
        if p.buffer(-MIN_PIECE_MM / 2.0).is_empty:
            continue
        holes = []
        for h in p.interiors:
            hole = Polygon(h)
            if hole.buffer(-HOLE_MIN_MM / 2.0).is_empty:
                continue
            if on_top is not None and hole.intersection(on_top).area >= 0.5 * hole.area:
                continue
            holes.append(h)
        out.append(Polygon(p.exterior, holes).buffer(0))
    shape = unary_union(out) if out else Polygon()
    if not shape.is_empty and over is not None and not over.is_empty:
        shape = shape.union(shape.buffer(cover / 2.0, join_style=1).intersection(over)).buffer(0)
    return shape


def _solid(objects: list, cover: float):
    """The ground of solid stitched parts (fills and satin) at least a border's width
    across: what can hide a fabric edge and hold it down."""
    shapes = [_shape(q) for q in objects if q["kind"] in ("fill", "satin")]
    if not shapes:
        return Polygon()
    u = unary_union(shapes)
    return u.buffer(-cover / 2.0, quad_segs=4).buffer(cover / 2.0, quad_segs=4)


def _rings(shape, start=None) -> list[LineString]:
    """Every edge of a shape as a closed line, outsides first."""
    outer, inner = [], []
    for p in polygons_of(shape):
        if p.exterior.length >= 3.0:
            outer.append(LineString(p.exterior.coords))
        inner += [LineString(h.coords) for h in p.interiors if h.length >= 3.0]
    return outer + inner


def _run(line: LineString, rules: dict, step: float = PLACE_STITCH_MM) -> list:
    return stitch.run_points(line, dict(rules, run_stitch_mm=step))


def _zigzag(fabric, ring: LineString, cover: float) -> list:
    """A pre-cut piece's tack-down along one edge: a zigzag from just off the fabric to well
    onto it, hidden under the border."""
    reach = max(0.5, cover / 2.0 - TACK_HIDE_MM)
    on, off = min(TACK_ZIGZAG_MM[0], reach), min(TACK_ZIGZAG_MM[1], reach)
    inner = fabric.buffer(-on, quad_segs=4)
    outer = fabric.buffer(off, quad_segs=4)
    if inner.is_empty:
        return []
    inner_b, outer_b = inner.boundary, outer.boundary
    n = max(8, int(math.ceil(ring.length / TACK_ZIGZAG_STEP_MM)))
    n += n % 2                                     # an even count closes the zigzag
    pts = []
    for k in range(n + 1):
        p = ring.interpolate(ring.length * k / n)
        q = nearest_points(p, inner_b if k % 2 else outer_b)[1]
        pts.append((q.x, q.y))
    return pts


def _unit(v):
    n = float(np.hypot(v[0], v[1]))
    return np.array([v[0] / n, v[1] / n]) if n > 1e-9 else np.array([1.0, 0.0])


def _corner_points(pts: np.ndarray, closed: bool) -> list:
    """Where a densely sampled line turns a corner: [(index, direction in, direction out)]."""
    n = len(pts) - (1 if closed else 0)
    k = max(2, int(round(CORNER_CHORD_MM / COVER_STEP_MM)))
    if n < 4 * k:
        return []

    def at(i):
        return pts[i % n] if closed else pts[min(max(i, 0), n - 1)]

    turn = np.zeros(n)
    for i in range(n) if closed else range(k, n - k):
        a, b = _unit(at(i) - at(i - k)), _unit(at(i + k) - at(i))
        turn[i] = math.degrees(math.acos(float(np.clip(a @ b, -1.0, 1.0))))
    found = []
    for i in np.argsort(-turn):
        if turn[i] < CORNER_TURN_DEG:
            break
        if all(min(abs(i - f), n - abs(i - f) if closed else n) > 2 * k for f in found):
            found.append(int(i))
    return [(i, _unit(at(i) - at(i - k)), _unit(at(i + k) - at(i))) for i in sorted(found)]


def _mitred(center: np.ndarray, half: float, start=None, end=None):
    """The two edges of one side of a border, its ends cut on the corner's diagonal (a mitre):
    the stitches stay square to the side and shorten to the diagonal, so the two sides meet
    in a clean seam instead of piling up or leaving a gap. `start`/`end` are the corners
    (point, direction in, direction out) or None for a plain end."""
    k = max(2, int(round(CORNER_CHORD_MM / COVER_STEP_MM)))
    pts = [np.asarray(p, float) for p in center]
    lead = trail = 0
    if start is not None:
        _b, d1, d2 = start
        ang = math.acos(float(np.clip(d1 @ d2, -1.0, 1.0)))
        ext = min(half * math.tan(ang / 2.0), MITRE_MAX * half) + COVER_STEP_MM
        lead = int(math.ceil(ext / COVER_STEP_MM))
        pts = [pts[0] - d2 * COVER_STEP_MM * m for m in range(lead, 0, -1)] + pts
    if end is not None:
        _b, d1, d2 = end
        ang = math.acos(float(np.clip(d1 @ d2, -1.0, 1.0)))
        ext = min(half * math.tan(ang / 2.0), MITRE_MAX * half) + COVER_STEP_MM
        trail = int(math.ceil(ext / COVER_STEP_MM))
        pts = pts + [pts[-1] + d1 * COVER_STEP_MM * m for m in range(1, trail + 1)]
    P = np.array(pts)
    n = len(P)
    left, right = [], []
    for i in range(n):
        t = _unit(P[min(i + 3, n - 1)] - P[max(i - 3, 0)])
        if start is not None and i < lead + k:
            t = start[2]                    # the corner itself is a little rounded: sew it square
        if end is not None and i >= n - trail - k:
            t = end[1]
        nrm = np.array([-t[1], t[0]])
        a, b = P[i] + nrm * half, P[i] - nrm * half          # left, right
        lo, hi = 0.0, 1.0                                    # the part of a -> b that is kept
        for corner, sign in ((start, 1.0), (end, -1.0)):
            if corner is None:
                continue
            B, d1, d2 = corner
            q = d1 + d2
            q = _unit(q) if float(np.hypot(*q)) > 0.2 else (d2 if sign > 0 else d1)
            fa, fb = sign * float((a - B) @ q), sign * float((b - B) @ q)
            if fa < 0 and fb < 0:
                lo, hi = 1.0, 0.0
            elif fa < 0:
                lo = max(lo, fa / (fa - fb))
            elif fb < 0:
                hi = min(hi, fa / (fa - fb))
        if hi - lo <= 0:
            continue
        short = MITRE_TIP_MM / (2 * half)       # at the tip the stitches stay this long,
        if hi - lo < short:                     # reaching a little across the seam
            if lo > 0:
                lo = max(0.0, hi - short)
            else:
                hi = min(1.0, lo + short)
        left.append(a + (b - a) * lo)
        right.append(a + (b - a) * hi)
    return np.array(left), np.array(right)


def _cover_run(line: LineString, width: float, color: int, rules: dict) -> list:
    """The satin border along one line (a closed edge, or the visible stretch of one) as a
    single run of needle points: one column per side, mitred at the corners, sewn one after
    the other with no trim between."""
    half = width / 2.0
    closed = Point(line.coords[0]).distance(Point(line.coords[-1])) < 1e-6
    n = max(8, int(math.ceil(line.length / COVER_STEP_MM)))
    pts = np.array([line.interpolate(line.length * m / n).coords[0] for m in range(n + 1)])
    corners = _corner_points(pts, closed)
    sides = []                                      # (centre points, start corner, end corner)
    if not corners:
        sides.append((pts, None, None))
    elif closed:
        body = pts[:-1]
        for c, (i, d1, d2) in enumerate(corners):
            j, e1, e2 = corners[(c + 1) % len(corners)]
            idx = list(range(i, j + 1)) if j > i else list(range(i, len(body))) + list(range(0, j + 1))
            sides.append((body[idx], (body[i], d1, d2), (body[j], e1, e2)))
    else:
        cuts = [(0, None)] + [(i, (pts[i], d1, d2)) for i, d1, d2 in corners] + [(len(pts) - 1, None)]
        for (i, ca), (j, cb) in zip(cuts[:-1], cuts[1:]):
            sides.append((pts[i:j + 1], ca, cb))
    # (a short stretch between two parts that cover the edge: a lighter underlay, or the
    # thread piles up where everything meets)
    under = "edge_zigzag" if line.length >= SHORT_COVER_MM else "center"
    run = []
    for centre, ca, cb in sides:
        if len(centre) < 4:
            continue
        left, right = _mitred(centre, half, ca, cb)
        if len(left) < 4:
            continue
        mid, hw = (left + right) / 2.0, np.linalg.norm(left - right, axis=1) / 2.0
        col = {"kind": "satin", "color": color, "center": mid, "half": np.maximum(hw, 0.3),
               "left": left, "right": right, "width_mm": float(width), "finish": "far",
               "custom": {"spacing": COVER_SPACING_MM, "underlay": under}}
        o2, orules = stitch.own_settings(col, rules)
        for part in stitch.stitch_satin(o2, orules):
            run.extend(part)
    return run


def _cover(fabric, ring: LineString, width: float, color: int, rules: dict, hidden) -> list:
    """The satin border along one edge of the fabric, as needle-point runs. Left off where
    a part sewn later hides the edge."""
    lines = [ring]
    if hidden is not None and not hidden.is_empty:
        under = ring.intersection(hidden)
        if under.length >= HIDDEN_MIN_MM:
            shown = ring.difference(hidden)
            parts = [g for g in getattr(shown, "geoms", [shown]) if g.geom_type == "LineString"]
            # the ring's start point may split one visible stretch in two: join them again
            if len(parts) >= 2 and Point(parts[0].coords[0]).distance(Point(parts[-1].coords[-1])) < 1e-6:
                parts = [LineString(list(parts[-1].coords) + list(parts[0].coords)[1:])] + parts[1:-1]
            lines = [g for g in parts if g.length >= max(5.0, 1.5 * width)]
    runs = [_cover_run(line, width, color, rules) for line in lines]
    return [r for r in runs if len(r) >= 2]


def _segments(runs: list, rules: dict) -> list:
    out = []
    for run in runs:
        seg = sequence._clean_segment(list(run), rules["min_stitch_mm"], rules["max_stitch_mm"])
        if len(seg) >= 2:
            out.append(sequence._tie(seg, rules["tie_mm"]))
    return out


def pieces_of(objects: list) -> list[tuple[int, dict]]:
    return [(i, o) for i, o in enumerate(objects) if o["kind"] == "fill" and o.get("applique")]


def add(plan: dict, objects: list, palette: list, order: list, rules: dict) -> tuple[dict, list]:
    """Put the appliqué steps into the sewing plan, each thread's pieces where that thread
    would have sewn them. Returns (the plan, the pieces for the screens and cut files)."""
    found = pieces_of(objects)
    if not found:
        return plan, []
    rank = {c: k for k, c in enumerate(order)}
    blocks = list(plan["blocks"])
    info = []
    groups: dict = {}
    for i, o in found:
        s = settings(o)
        groups.setdefault((o["color"], s["how"]), []).append((i, o, s))
    stitched = [q for q in objects if not q.get("applique")]
    for (color, how), members in sorted(groups.items(), key=lambda kv: rank.get(kv[0][0], 0)):
        # Where these steps go: where this thread would have sewn, or sooner if a detail
        # that lies inside the fabric would otherwise be sewn first (it belongs on top).
        inside = set()
        for _i, o, _s in members:
            for p in polygons_of(o["poly"]):
                holes = unary_union([Polygon(h) for h in p.interiors] or [Polygon()])
                if holes.is_empty:
                    continue
                for q in stitched:
                    g = _shape(q)
                    if g.area > 0 and g.intersection(holes).area >= 0.5 * g.area:
                        inside.add(q["color"])
        at = len(blocks)
        for k, b in enumerate(blocks):
            c = b.get("color", -1)
            if c is None or c < 0 or b.get("applique"):
                continue
            if c == color or c in inside or rank.get(c, -1) > rank.get(color, -1):
                at = k
                break
        after = {b.get("color") for b in blocks[at:] if not b.get("applique")}
        width = max(s["width"] for _i, _o, s in members)
        on_top = unary_union([_shape(q) for q in stitched if q["color"] in after] or [Polygon()])
        over = _solid([q for q in stitched if q["color"] in after], width)
        # (a fabric edge that touches such a part is under it: the fabric runs on beneath)
        hidden = over.buffer(0.6, quad_segs=4)
        place, tack, cover = [], [], []
        first = len(info)
        for i, o, s in members:
            fabric = fabric_shape(o["poly"], on_top, over, s["width"])
            if fabric.is_empty:
                continue
            for ring in _rings(fabric):
                place.append(_run(ring, rules))
            if how == "precut":
                for ring in _rings(fabric):
                    tack.append(_zigzag(fabric, ring, s["width"]))
            elif how == "trim":
                for ring in _rings(fabric.buffer(-TACK_RUN_INSET_MM)):
                    once = _run(ring, rules)
                    tack.append(once + once[1:])                 # sewn twice
            else:
                for ring in _rings(fabric.buffer(-RAW_INSET_MM)):
                    tack.append(stitch.bean(_run(ring, rules)))
            if how != "raw":
                # the border follows the part's own edge (the fabric's tucked-under edge
                # has steps where the covering parts begin and end)
                for ring in _rings(fabric_shape(o["poly"], on_top, None, s["width"])):
                    cover.extend(_cover(fabric, ring, s["width"], color, rules, hidden))
            cut = fabric.buffer(CUT_GROW_MM, join_style=1) if how == "precut" else fabric
            x0, y0, x1, y1 = cut.bounds
            info.append({"i": i, "hex": hex_of(palette[color]), "how": how, "width": s["width"],
                         "rings": [_flat(r) for r in _rings(fabric)],
                         "cut": [_flat(r) for r in _rings(cut)],
                         "size_mm": [round(x1 - x0, 1), round(y1 - y0, 1)]})
        rgb = tuple(palette[color])
        new = []
        seg = _segments(place, rules)
        if seg:
            new.append({"color": color, "rgb": rgb, "segments": seg, "label": STEP_NAMES["place"],
                        "applique": "place"})
        lay = STEP_NAMES["lay_precut" if how == "precut" else "lay_over"]
        laid = list(range(first, len(info)))        # the pieces laid at this stop
        if how == "precut":
            seg = _segments(tack + cover, rules)
            if seg:
                new.append({"color": color, "rgb": rgb, "segments": seg, "stop": True, "label": lay,
                            "applique": "tack", "fabric": laid})
        else:
            seg = _segments(tack, rules)
            if seg:
                new.append({"color": color, "rgb": rgb, "segments": seg, "stop": True, "label": lay,
                            "applique": "tack", "fabric": laid})
            seg = _segments(cover, rules)
            if seg:
                new.append({"color": color, "rgb": rgb, "segments": seg, "stop": True,
                            "label": STEP_NAMES["trim"], "applique": "cover"})
        blocks[at:at] = new
    out = dict(plan, blocks=blocks)
    xs = [p[0] for b in blocks for sg in b["segments"] for p in sg]
    ys = [p[1] for b in blocks for sg in b["segments"] for p in sg]
    out["stitch_count"] = sum(len(sg) for b in blocks for sg in b["segments"])
    out["trims"] = sum(len(b["segments"]) - 1 for b in blocks)
    out["color_changes"] = max(0, len(blocks) - 1)
    if xs:
        out["bounds"] = (min(xs), min(ys), max(xs), max(ys))
    return out, info


def _shape(o: dict):
    if o["kind"] == "fill":
        return o["poly"]
    if o["kind"] == "satin":
        return o["outline"]
    return o["line"].buffer(0.4)


def _flat(ring: LineString) -> list:
    return [round(float(v), 2) for xy in ring.simplify(0.05).coords for v in xy]


def advice(objects: list) -> list[str]:
    """Warnings about appliqué parts that were made as asked."""
    out = []
    for _i, o in pieces_of(objects):
        s = settings(o)
        big = max(polygons_of(o["poly"]), key=lambda p: p.area, default=None)
        if big is not None and big.buffer(-SMALL_PIECE_MM / 2.0).is_empty:
            out.append(f"A fabric piece is under {SMALL_PIECE_MM:.0f} mm wide. It can be fiddly to "
                       "place and trim; satin or fill may sew it more neatly.")
        if s["how"] != "raw" and big is not None:
            # a cut-out the border mostly covers (a small star with thin points)
            for h in big.interiors:
                hole = Polygon(h)
                if hole.buffer(-HOLE_MIN_MM / 2.0).is_empty:
                    continue
                left = hole.buffer(-s["width"] / 2.0)
                if left.area < 0.5 * hole.area:
                    out.append("A cut-out in a fabric piece is small, so the border covers most "
                               "of it. A narrower border shows more of it.")
        if s["how"] != "raw" and s["width"] < COVER_NARROW_MM:
            out.append(f"A fabric piece has a border under {COVER_NARROW_MM:.0f} mm wide. The "
                       "fabric's cut edge can poke out; 4 mm hides it well.")
    return list(dict.fromkeys(out))


def size_in(pieces: list) -> list:
    """How big the cut pieces are together, in inches, to check after opening the cut file."""
    xs = [v for p in pieces for r in p["cut"] for v in r[0::2]]
    ys = [v for p in pieces for r in p["cut"] for v in r[1::2]]
    if not xs:
        return [0.0, 0.0]
    return [round((max(xs) - min(xs)) / 25.4, 2), round((max(ys) - min(ys)) / 25.4, 2)]


def steps(pieces: list) -> list[str]:
    """What to do at the machine, in order, for the worksheet and the Download step."""
    if not pieces:
        return []
    hows = {p["how"] for p in pieces}
    out = ["Iron fusible web (such as HeatnBond Lite) on the back of the appliqué fabric first, "
           "unless the edge is left raw."]
    if "precut" in hows:
        out.append("Cut the fabric pieces with the cut file (or the printed shapes). "
                   "They are 1 mm bigger than the stitched outline all round.")
    out.append("The machine sews an outline, then stops. Lay the fabric on the outline and press start.")
    if "trim" in hows:
        out.append("After the tack-down it stops again: take the hoop off without unhooping, "
                   "trim the fabric 1 to 2 mm from the stitching, and put the hoop back.")
    out.append("On a multi-needle machine, set it to stop at each of these colour changes.")
    out.append("If you change the design's size, cut new fabric pieces: the old ones won't fit.")
    return out


def cut_svg(pieces: list, per_inch: float = 72.0, mirror: bool = False) -> str:
    """The fabric pieces as an SVG cut file at true size. Cricut Design Space reads 72 units
    to the inch whatever the file says; ScanNCut's CanvasWorkspace reads 96. One closed path
    per edge, pieces where they sit in the design."""
    rings = [(p, r) for p in pieces for r in p["cut"]]
    if not rings:
        return ""
    xs = [v for _p, r in rings for v in r[0::2]]
    ys = [v for _p, r in rings for v in r[1::2]]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    k = per_inch / 25.4
    w, h = (x1 - x0) * k, (y1 - y0) * k

    def px(x, y):
        u = (x1 - x) if mirror else (x - x0)
        return f"{u * k:.2f},{(y - y0) * k:.2f}"

    paths = []
    for p in pieces:
        d = " ".join("M " + " L ".join(px(x, y) for x, y in zip(r[0::2], r[1::2])) + " Z"
                     for r in p["cut"])
        paths.append(f'  <path d="{d}" fill="{p["hex"]}" fill-rule="evenodd" stroke="#000000" '
                     f'stroke-width="{0.25 * k:.2f}"/>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w / per_inch:.4f}in" '
            f'height="{h / per_inch:.4f}in" viewBox="0 0 {w:.2f} {h:.2f}">\n'
            f'  <title>Fabric pieces, {(x1 - x0) / 25.4:.2f} x {(y1 - y0) / 25.4:.2f} in '
            f'({x1 - x0:.1f} x {y1 - y0:.1f} mm)</title>\n'
            + "\n".join(paths) + "\n</svg>\n")
