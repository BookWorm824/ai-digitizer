"""Splitting a design that is too big for the hoop into several hoopings.

Rules from the training session of 12-11 ("Splitting": Wilcom, BERNINA, Hatch, mySewnet,
Brother PE-DESIGN, Embrilliance and Embird multi-hooping help, Urban Threads, Kimberbell,
16 tutorial transcripts):

* The biggest hoop, the fewest hoopings, one hoop size for the whole job. The hoop is tried
  both ways round before a hooping is added.
* Neighbouring hoopings overlap: at least 10 mm, 20 mm here by default.
* Whole parts first: a part that fits inside one hooping is never cut. A part is cut only
  when it fits no hooping, and the cut runs inside the overlap, through gaps if there are
  any, otherwise the shortest way across, and between letters, not through them. The cut
  also keeps clear of the small parts that stay whole (ours: the join is easier to hide in
  open ground than along the edge of an eye).
* Cut pieces keep their stitch type, angle and colour, are stitched again each on its own
  (underlay too), and sew a little past the cut so the join closes (1.5 mm here: no source
  gives a number, so this one is ours and may be tuned).
* A detail that lies on a cut part is sewn in the later hooping, on top of the join.
* Order: with two or three hoopings the heaviest first, with more from the centre out. Each
  hooping after the first touches one already sewn.
* Lining up: two small crosses per join, inside the overlap, in long loose stitches on
  their own colour stop. They sew last in the earlier hooping and first in the next one
  (on the bare sticky stabiliser), and a pin through each pair brings the fabric into
  place. Two crosses fix both position and turn.
* One file per hooping, numbered in sewing order.
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

from .common import polygons_of

OVERLAP_MM = 20.0          # how far neighbouring hoopings overlap, at least
OVERLAP_MIN_MM = 10.0
SEAM_MM = 1.5              # cut pieces overlap each other by this much at the cut (ours)
CUT_KEEP_IN_MM = 4.0       # a cut stays this far inside both hoopings
CUT_STEP_MM = 1.0          # cut positions tried this far apart
LETTER_WEIGHT = 20.0       # cutting a millimetre of a letter counts as this much of a shape
WHOLE_WEIGHT = 1.0         # ... and running a millimetre past a part that stays whole, this much
MARK_ARM_MM = 5.0          # each arm of a cross; also its stitch length (long and loose)
MARK_CLEAR_MM = 2.0        # marks keep this far from the design when there is room
MARK_STEP_MM = 4.0         # places for a mark are tried this far apart
MARK_NEAR_MM = 12.0        # marks stay within this of the design's own outer box
MARK_COLOR = -3            # a helper block, like the flattening layer (-1) and basting (-2)
MARK_RGB = (225, 60, 150)
MAX_HOOPINGS = 9
MIN_PIECE_MM2 = 0.5
MIN_LINE_MM = 1.0
ON_TOP_SHARE = 0.2         # a part this much over another one counts as lying on it


def _key(o: dict) -> str:
    return o["kind"]


def geom(o: dict):
    """The area a part covers (for fitting, cutting and what lies on what)."""
    if o["kind"] == "fill":
        return o["poly"]
    if o["kind"] == "satin":
        g = o.get("outline")
        if g is None or g.is_empty:
            half = float(np.max(o["half"])) if "half" in o else max(0.5, o.get("width_mm", 1.0) / 2)
            g = LineString(np.asarray(o["center"])).buffer(half)
        return g
    line = o.get("line")
    if line is None:
        return o.get("shape") or o.get("poly")
    return line.buffer(max(0.3, float(o.get("width_mm") or 0.0) / 2.0), quad_segs=2)


def _count(length: float, field: float, overlap: float) -> int:
    if length <= field + 1e-6:
        return 1
    return int(math.ceil((length - overlap) / (field - overlap) - 1e-9))


def _starts(lo: float, length: float, field: float, n: int) -> list:
    if n == 1:
        return [lo - (field - length) / 2.0]
    return [lo + i * (length - field) / (n - 1) for i in range(n)]


def layout(bounds, hoops: list, margin: float, hoop_id: str | None = None,
           overlap: float = OVERLAP_MM) -> dict | None:
    """The hoopings a design of these bounds (mm) needs: which hoop, which way round, and
    each hooping's sewing field. None if it fits one hooping, or no hoop can do it."""
    x0, y0, x1, y1 = (float(v) for v in bounds)
    W, H = x1 - x0, y1 - y0
    if W <= 0 or H <= 0 or not hoops:
        return None
    pick = [h for h in hoops if h["id"] == hoop_id] or [max(hoops, key=lambda h: h["w_mm"] * h["h_mm"])]
    best = None
    for hoop in pick:
        for turned in (False, True):
            fw = (hoop["h_mm"] if turned else hoop["w_mm"]) - 2 * margin
            fh = (hoop["w_mm"] if turned else hoop["h_mm"]) - 2 * margin
            if min(fw, fh) <= overlap + 2 * CUT_KEEP_IN_MM + 10:
                continue
            nx, ny = _count(W, fw, overlap), _count(H, fh, overlap)
            xs, ys = _starts(x0, W, fw, nx), _starts(y0, H, fh, ny)
            lap_x = fw - (xs[1] - xs[0]) if nx > 1 else None
            lap_y = fh - (ys[1] - ys[0]) if ny > 1 else None
            laps = [v for v in (lap_x, lap_y) if v is not None]
            score = (nx * ny, turned, -min(laps) if laps else 0.0)
            if best is None or score < best[0]:
                fields = [(xs[i], ys[j], xs[i] + fw, ys[j] + fh) for j in range(ny) for i in range(nx)]
                best = (score, {"hoop": hoop, "turned": turned, "nx": nx, "ny": ny,
                                "field_mm": (fw, fh), "fields": fields, "xs": xs, "ys": ys,
                                "overlap_mm": (lap_x, lap_y)})
    if best is None or best[1]["nx"] * best[1]["ny"] <= 1:
        return None
    return best[1]


def _cross_length(g, x=None, y=None, span=(-1e5, 1e5)) -> float:
    line = LineString([(x, span[0]), (x, span[1])]) if x is not None else LineString([(span[0], y), (span[1], y)])
    return float(line.intersection(g).length)


def cut_lines(lay: dict, big: list, whole: list = ()) -> tuple[list, list]:
    """Where the cuts run: one straight line inside each overlap, placed where it crosses
    the least of the parts that must be cut (through a gap if there is one), and letters
    least of all. It also keeps clear of the parts that stay whole where it can (an eye, a
    star): the join then runs through open ground and not under a detail's edge.
    Returns (x positions, y positions)."""
    weighed = [(g, LETTER_WEIGHT if o.get("text_row") is not None else 1.0) for o, g in big]
    weighed += [(g, WHOLE_WEIGHT * (2.0 if o.get("text_row") is not None else 1.0)) for o, g in whole]
    fw, fh = lay["field_mm"]
    out = []
    for axis, starts, size in ((0, lay["xs"], fw), (1, lay["ys"], fh)):
        cuts = []
        for i in range(len(starts) - 1):
            lo, hi = starts[i + 1] + CUT_KEEP_IN_MM, starts[i] + size - CUT_KEEP_IN_MM
            mid = (lo + hi) / 2.0
            n = max(1, int((hi - lo) / CUT_STEP_MM))
            best = None
            for v in ([mid] + [lo + (hi - lo) * k / n for k in range(n + 1)]):
                cost = 0.0
                for g, weight in weighed:
                    b = g.bounds
                    if not (b[axis] - SEAM_MM <= v <= b[axis + 2] + SEAM_MM):
                        continue
                    length = _cross_length(g, x=v) if axis == 0 else _cross_length(g, y=v)
                    cost += length * weight
                cost += 1e-4 * abs(v - mid)                   # all else equal: the middle
                if best is None or cost < best[0] - 1e-9:
                    best = (cost, v)
            cuts.append(best[1])
        out.append(cuts)
    return out[0], out[1]


def _fits(g, field, slack: float = 0.05) -> bool:
    b = g.bounds
    return (b[0] >= field[0] - slack and b[1] >= field[1] - slack
            and b[2] <= field[2] + slack and b[3] <= field[3] + slack)


def _clip_path(rows: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> list:
    """The stretches of a path (rows of numbers whose first two are x and y) that lie in a
    box, in the path's own order, with the crossing points worked out (every column)."""
    rows = np.asarray(rows, float)
    if len(rows) < 2:
        return []

    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

    def crossings(a, b):
        ts = []
        d = b[:2] - a[:2]
        for axis, lim in ((0, x0), (0, x1), (1, y0), (1, y1)):
            if abs(d[axis]) > 1e-12:
                t = (lim - a[axis]) / d[axis]
                if 1e-9 < t < 1 - 1e-9:
                    p = a + t * (b - a)
                    if x0 - 1e-6 <= p[0] <= x1 + 1e-6 and y0 - 1e-6 <= p[1] <= y1 + 1e-6:
                        ts.append(t)
        return sorted(set(round(t, 9) for t in ts))

    pieces, cur = [], [rows[0]] if inside(rows[0]) else []
    for a, b in zip(rows[:-1], rows[1:]):
        ts = crossings(a, b)
        pts = [a + t * (b - a) for t in ts]
        state = inside(a)
        for p in pts:
            if state:                      # leaving the box
                cur.append(p)
                pieces.append(np.array(cur))
                cur = []
            else:                          # coming in
                cur = [p]
            state = not state
        if inside(b) and (state or not ts):
            if state:
                cur.append(b)
    if len(cur) >= 2:
        pieces.append(np.array(cur))
    return [p for p in pieces if len(p) >= 2]


def _length(pts: np.ndarray) -> float:
    return float(np.sum(np.hypot(*np.diff(pts[:, :2], axis=0).T)))


def cut(o: dict, cell) -> list:
    """The pieces of a part inside one cut cell (already grown by the seam overlap). Each
    piece is the same kind of part with the same settings."""
    x0, y0, x1, y1 = cell
    if o["kind"] == "fill":
        part = o["poly"].intersection(box(x0, y0, x1, y1))
        return [dict(o, poly=q, area_mm2=float(q.area)) for q in polygons_of(part)
                if q.area >= MIN_PIECE_MM2]
    if o["kind"] == "satin":
        if not all(k in o for k in ("center", "half", "left", "right")):
            return []
        from .classify import column_outline  # noqa: PLC0415 - classify imports a lot
        rows = np.hstack([np.asarray(o["center"], float), np.asarray(o["left"], float),
                          np.asarray(o["right"], float), np.asarray(o["half"], float)[:, None]])
        out = []
        for p in _clip_path(rows, x0, y0, x1, y1):
            if _length(p) < MIN_LINE_MM:
                continue
            center, left, right, half = p[:, 0:2], p[:, 2:4], p[:, 4:6], p[:, 6]
            outline = column_outline(center, half, left, right)
            out.append(dict(o, center=center, left=left, right=right, half=half, outline=outline,
                            area_mm2=float(outline.area)))
        return out
    if o["kind"] == "run":
        if o.get("route"):
            widths = o.get("satin_w")
            chains, cur = [], None
            for k, seg in enumerate(o["route"]):
                for p in _clip_path(np.asarray(seg, float), x0, y0, x1, y1):
                    if _length(p) < 0.05:
                        continue
                    w = widths[k] if widths else None
                    if cur and np.hypot(*(cur[0][-1][-1] - p[0])) < 0.3:
                        cur[0].append(p)
                        cur[1].append(w)
                    else:
                        cur = ([p], [w])
                        chains.append(cur)
            out = []
            for segs, ws in chains:
                if sum(_length(s) for s in segs) < MIN_LINE_MM:
                    continue
                piece = dict(o, route=segs, line=LineString(np.vstack(segs)))
                if widths:
                    piece["satin_w"] = ws
                out.append(piece)
            return out
        pts = np.asarray(o["line"].coords, float)
        return [dict(o, line=LineString(p)) for p in _clip_path(pts, x0, y0, x1, y1)
                if _length(p) >= MIN_LINE_MM]
    return []


def _sew_order(lay: dict, weight: list, used: list) -> list:
    """The order the hoopings sew in: (field index, the earlier field it lines up with)."""
    nx = lay["nx"]
    fields = lay["fields"]
    cx = (min(f[0] for f in fields) + max(f[2] for f in fields)) / 2.0
    cy = (min(f[1] for f in fields) + max(f[3] for f in fields)) / 2.0

    def off(k):
        f = fields[k]
        return math.hypot((f[0] + f[2]) / 2 - cx, (f[1] + f[3]) / 2 - cy)

    def beside(a, b):
        return abs(a % nx - b % nx) + abs(a // nx - b // nx) == 1

    todo = [k for k in range(len(fields)) if used[k]]
    order = []
    while todo:
        near = [k for k in todo if any(beside(k, d) for d, _ in order)]
        if not order or not near:
            # the first one (or a group that touches nothing sewn yet)
            start = max(todo, key=lambda k: weight[k]) if len(todo) <= 3 and not order \
                else min(todo, key=lambda k: (round(off(k), 3), -weight[k]))
            order.append((start, None))
        else:
            k = min(near, key=lambda k: (round(off(k), 3), -weight[k]))
            order.append((k, next(d for d, _ in order if beside(k, d))))
        todo.remove(order[-1][0])
    return order


def _marks(a, b, design, later=None, pad: float = MARK_ARM_MM + 3.0) -> list:
    """Two places for the lining-up crosses of a join: inside the overlap of both fields,
    as far apart as they go, clear of the design where there is room. Where the design fills
    the overlap, clear of what is sewn after them (`later`): the earlier file's crosses sit
    on top of its own stitches, but stitches sewn over them would trap them."""
    x0, y0, x1, y1 = max(a[0], b[0]) + pad, max(a[1], b[1]) + pad, min(a[2], b[2]) - pad, min(a[3], b[3]) - pad
    if design is not None and not design.is_empty:
        # ... and near the design, so they land on the garment and not off its edge
        d = design.bounds
        x0, y0 = max(x0, d[0] - MARK_NEAR_MM), max(y0, d[1] - MARK_NEAR_MM)
        x1, y1 = min(x1, d[2] + MARK_NEAR_MM), min(y1, d[3] + MARK_NEAR_MM)
    if x1 < x0:
        x0 = x1 = (x0 + x1) / 2.0
    if y1 < y0:
        y0 = y1 = (y0 + y1) / 2.0
    xs = np.linspace(x0, x1, max(2, int((x1 - x0) / MARK_STEP_MM) + 1)) if x1 > x0 else np.array([x0])
    ys = np.linspace(y0, y1, max(2, int((y1 - y0) / MARK_STEP_MM) + 1)) if y1 > y0 else np.array([y0])
    pts = np.array([(x, y) for x in xs for y in ys])
    for keep_off in (design, later):
        if keep_off is None or keep_off.is_empty:
            continue
        clear = np.array([keep_off.distance(Point(p)) > MARK_ARM_MM + MARK_CLEAR_MM for p in pts])
        if clear.sum() >= 2:
            pts = pts[clear]
            break
    if len(pts) < 2:
        return [tuple(pts[0])] if len(pts) else []
    d = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    i, j = np.unravel_index(int(d.argmax()), d.shape)
    return [(float(pts[i][0]), float(pts[i][1])), (float(pts[j][0]), float(pts[j][1]))]


def mark_block(points: list, label: str) -> dict:
    """The crosses as stitches: two long stitches each way, so they pull out easily."""
    segs = []
    a = MARK_ARM_MM
    for x, y in points:
        segs.append([(x - a, y), (x, y), (x + a, y)])
        segs.append([(x, y - a), (x, y), (x, y + a)])
    return {"color": MARK_COLOR, "rgb": MARK_RGB, "segments": segs, "label": label, "marks": True}


def divide(objects: list, order: list, lay: dict) -> dict:
    """Share the parts out between the hoopings. Returns {"hoopings": [{"field", "objects",
    "joins" (the earlier hooping it lines up with, or None), "marks" (its crosses with that
    one)}] in sewing order, "cut": how many parts were cut, "through_letters": whether a
    cut had to cross lettering, "stuck": parts that fit nowhere and couldn't be cut}."""
    fields = lay["fields"]
    nx, ny = lay["nx"], lay["ny"]
    geoms = [geom(o) for o in objects]
    whole, big = [], []
    for k, (o, g) in enumerate(zip(objects, geoms)):
        (whole if any(_fits(g, f) for f in fields) else big).append(k)
    cx, cy = cut_lines(lay, [(objects[k], geoms[k]) for k in big],
                       [(objects[k], geoms[k]) for k in whole])
    edges_x = [-1e6] + cx + [1e6]
    edges_y = [-1e6] + cy + [1e6]

    def cell_of(x, y):
        i = min(nx - 1, sum(1 for v in cx if x > v))
        j = min(ny - 1, sum(1 for v in cy if y > v))
        return j * nx + i

    placed = [[] for _ in fields]          # (place in the first list, part, its area, its shape)
    for k in whole:
        g = geoms[k]
        c = g.centroid if not g.is_empty else Point(0, 0)
        home = cell_of(c.x, c.y)
        if not _fits(g, fields[home]):
            cands = [f for f in range(len(fields)) if _fits(g, fields[f])]
            b = g.bounds
            home = max(cands, key=lambda f: min(b[0] - fields[f][0], b[1] - fields[f][1],
                                                fields[f][2] - b[2], fields[f][3] - b[3]))
        placed[home].append((k, objects[k], g))
    n_cut, stuck, through_letters = 0, 0, False
    for k in big:
        o, g = objects[k], geoms[k]
        pieces = []
        if not o.get("applique") and not o.get("texture"):
            for j in range(ny):
                for i in range(nx):
                    s = SEAM_MM / 2.0
                    cell = (edges_x[i] - s, edges_y[j] - s, edges_x[i + 1] + s, edges_y[j + 1] + s)
                    pieces += [(j * nx + i, p) for p in cut(o, cell)]
        if not pieces:
            # can't be cut (a fabric piece, a texture, an odd part): it goes where most of it is
            stuck += 1
            home = max(range(len(fields)), key=lambda f: g.intersection(box(*fields[f])).area)
            placed[home].append((k, o, g))
            continue
        n_cut += 1
        if o.get("text_row") is not None:
            through_letters = True
        for f, p in pieces:
            placed[f].append((k, p, geom(p)))

    weight = [sum(g.area for _, _, g in items) for items in placed]
    used = [bool(items) for items in placed]
    sew = _sew_order(lay, weight, used)
    rank = {f: n for n, (f, _) in enumerate(sew)}

    # a part lying on a part of an earlier colour is sewn no sooner than it: move it to
    # that part's hooping when it fits there (this also puts details on top of a join)
    color_rank = {c: n for n, c in enumerate(order)}
    flat = [(f, n) for f, items in enumerate(placed) for n in range(len(items))]
    shapes = [placed[f][n][2] for f, n in flat]
    if shapes:
        tree = STRtree(shapes)
        moves = []
        for idx, (f, n) in enumerate(flat):
            k, o, g = placed[f][n]
            if g.is_empty or g.area <= 0:
                continue
            want = f
            for other in tree.query(g):
                f2, n2 = flat[int(other)]
                k2, o2, g2 = placed[f2][n2]
                if k2 == k or color_rank.get(o2["color"], 0) >= color_rank.get(o["color"], 0):
                    continue
                if rank[f2] > rank[want] and _fits(g, fields[f2]) \
                        and g.intersection(g2).area >= ON_TOP_SHARE * min(g.area, g2.area):
                    want = f2
            if want != f:
                moves.append((f, n, want))
        for f, n, want in sorted(moves, key=lambda m: -m[1]):
            placed[want].append(placed[f].pop(n))

    design = unary_union([g for items in placed for _, _, g in items]) if any(placed) else None
    hoopings = []
    for f, joins in sew:
        items = sorted(placed[f], key=lambda t: t[0])           # the design's own order
        if not items:
            continue
        if joins is not None:
            after = [g for f2, _ in sew[[x for x, _ in sew].index(f):] for _, _, g in placed[f2]]
            marks = _marks(fields[joins], fields[f], design, unary_union(after) if after else None)
        else:
            marks = []
        hoopings.append({"field": tuple(fields[f]), "index": f, "joins": joins,
                         "objects": [o for _, o, _ in items], "marks": marks})
    live = {h["index"]: n for n, h in enumerate(hoopings)}
    for h in hoopings:
        h["joins"] = live.get(h["joins"]) if h["joins"] is not None else None
        if h["joins"] is None:
            h["marks"] = []
    return {"hoopings": hoopings, "cut": n_cut, "stuck": stuck, "through_letters": through_letters,
            "cuts": (cx, cy)}


def _recount(plan: dict) -> dict:
    blocks = plan["blocks"]
    xs = [p[0] for b in blocks for sg in b["segments"] for p in sg]
    ys = [p[1] for b in blocks for sg in b["segments"] for p in sg]
    plan["stitch_count"] = sum(len(sg) for b in blocks for sg in b["segments"])
    plan["trims"] = sum(max(0, len(b["segments"]) - 1) for b in blocks)
    plan["color_changes"] = max(0, len(blocks) - 1)
    plan["bounds"] = (min(xs), min(ys), max(xs), max(ys)) if xs else (0.0, 0.0, 0.0, 0.0)
    return plan


def make(classified: dict, hoops: list, rules: dict, build, hoop_id: str | None = None) -> dict | None:
    """Split a design into hoopings. `build(objects)` stitches a list of parts into a plan
    (the pipeline's own stitch and sequence stages). Returns None when the design fits one
    hooping; otherwise {"hoop", "turned", "overlap_mm", "hoopings": [{"plan", "field",
    "marks_first", "marks_last", ...}], "cut", "problems": [plain sentences]}."""
    objects = classified["objects"]
    if not objects:
        return None
    b = unary_union([geom(o) for o in objects]).bounds
    lay = layout(b, hoops, rules["hoop_margin_mm"], hoop_id)
    if lay is None:
        return None
    shared = divide(objects, classified.get("order") or [], lay)
    hoopings = shared["hoopings"]
    n = len(hoopings)
    out = []
    for k, h in enumerate(hoopings):
        plan = build(h["objects"])
        first, last = h["marks"], []
        for later, h2 in enumerate(hoopings):
            if h2["joins"] == k:
                last.append((later, h2["marks"]))
        if first:
            plan["blocks"].insert(0, mark_block(
                first, "Lining-up crosses: sew these on the bare stabiliser, then pin the "
                       "fabric's crosses onto them"))
        for later, pts in last:
            plan["blocks"].append(mark_block(
                pts, f"Lining-up crosses for hooping {later + 1}: sew these last"))
        _recount(plan)
        out.append({"n": k + 1, "of": n, "field": h["field"], "joins": h["joins"], "plan": plan,
                    "marks_first": first, "marks_last": [p for _, pts in last for p in pts],
                    "parts": len(h["objects"])})
    hoop = lay["hoop"]
    problems = []
    if n > MAX_HOOPINGS:
        problems.append(f"This would take {n} hoopings, which is a lot to line up. "
                        "A smaller size needs fewer.")
    if shared["through_letters"]:
        problems.append("A cut between hoopings has to cross some lettering. A slightly smaller "
                        "size, or moving the words, keeps each letter in one hooping.")
    if shared["stuck"]:
        problems.append("A part is too big for one hooping and can't be divided (a fabric piece "
                        "or a texture). It will not fit the hoop as it is.")
    for k, h in enumerate(out):
        x0, y0, x1, y1 = h["plan"]["bounds"]
        fw, fh = lay["field_mm"]
        room = rules["hoop_margin_mm"] - 1.0
        if x1 - x0 > fw + 2 * room or y1 - y0 > fh + 2 * room:
            problems.append(f"Hooping {k + 1} comes out bigger than the hoop.")
    laps = [v for v in lay["overlap_mm"] if v is not None]
    return {"hoop": {"id": hoop["id"], "name": hoop["name"]}, "turned": bool(lay["turned"]),
            "overlap_mm": round(min(laps), 1) if laps else 0.0, "grid": (lay["nx"], lay["ny"]),
            "hoopings": out, "cut": shared["cut"], "problems": problems, "bounds": b}


def steps(info: dict) -> list:
    """What to do at the machine, in plain words (the sticky stabiliser and pins method
    from the Wilcom, BERNINA and Hatch help)."""
    n = len(info["hoopings"])
    hoop = info["hoop"]["name"]
    out = [f"Use the {hoop} hoop for every part. Hoop sticky stabiliser on its own, with no "
           "fabric in the hoop, and stick the fabric on top.",
           "Sew file 1. Its last colour is two small crosses in loose stitches: leave them in for now."]
    for k in range(2, n + 1):
        out.append(f"For file {k}: hoop fresh sticky stabiliser, again with no fabric. Sew only "
                   "the first colour, on the bare stabiliser. It is the same two crosses.")
        out.append("Push a pin straight down through the middle of each cross on the fabric, "
                   "then into the middle of the matching cross on the stabiliser. Smooth the "
                   "fabric down flat and take the pins out.")
        out.append(f"Sew the rest of file {k}."
                   + (" It ends with crosses for the next file." if k < n else ""))
    out.append("When everything is sewn, snip the crosses and pull them out.")
    return out
