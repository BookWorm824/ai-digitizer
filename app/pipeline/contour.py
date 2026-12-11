"""Contour and spiral fills (roadmap Step 5, round 1; training 12-10 "Contour and spiral
fills"): rows that follow the shape's outline, ring inside ring, instead of straight rows.

Rules from the training (Wilcom/Hatch help, Ink/Stitch ideas, the Pulse patent US5668730,
Held/Abrahamsen and Zhao's spiral papers):
- Rings are true offsets a fixed distance apart, never a fixed number of rows (a fixed number
  bunches where the shape narrows).
- 0.45 mm apart for a solid fill. Stitches 2.5 mm, shorter on tight curves so they follow the
  curve, never under 1 mm.
- Needle points move along by 0.4 of a stitch from ring to ring, so they don't line up.
- The first ring sits half a row inside the edge, pushed out a little against pull.
- Solid fills get an edge run and one layer of straight underlay rows; open fills get none.
- Spiral: each ring blends into the next, so the thread never steps (Held/Abrahamsen).
  Where the shape splits in two, or has holes, the rest is sewn as rings.
- Rings shorter than three stitches are dropped, so the middle doesn't pile up. Sharp points
  stay sharp (see _children for why), and a needle point lands right on every sharp corner.
- A shape with holes goes from the outside in, then back out to the holes: one thread.
- Travel between pieces stays inside the shape, under rows still to come (no extra trims).
- Never chosen by the app on its own: straight rows stay the default.
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon

from .common import polygons_of

STITCH_MM = 2.5
MIN_STITCH_MM = 1.0
SAG_MM = 0.1                # how far a stitch may cut inside a curve
STAGGER_SHARE = 0.4         # needle points move this share of a stitch from ring to ring
SOLID_MAX_SPACING_MM = 0.8  # rows further apart than this are an open, decorative fill
UNDERLAY_SPACING_MM = 2.5
MIN_RING_STITCHES = 3


def _radius(line: LineString, s: float, L: float) -> float:
    """Radius of the curve at arc length s of a closed ring (from points 0.8 mm either side)."""
    h = 0.8
    a = np.array(line.interpolate((s - h) % L).coords[0])
    b = np.array(line.interpolate(s % L).coords[0])
    c = np.array(line.interpolate((s + h) % L).coords[0])
    ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
    cross = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    if cross < 1e-9:
        return 1e9
    return ab * bc * ca / (2.0 * cross)


CORNER_DEG = 25.0           # a turn sharper than this gets a needle point right on it


def _corners(ring) -> list:
    """Arc-length positions of the sharp corners of a closed ring."""
    xy = np.asarray(ring, float)
    if len(xy) > 1 and np.allclose(xy[0], xy[-1]):
        xy = xy[:-1]
    n = len(xy)
    if n < 3:
        return []
    seg = np.roll(xy, -1, axis=0) - xy
    lens = np.linalg.norm(seg, axis=1)
    cum = np.r_[0.0, np.cumsum(lens)[:-1]]
    out = []
    for i in range(n):
        a, b = seg[i - 1], seg[i]
        na, nb = lens[i - 1], lens[i]
        if na < 1e-9 or nb < 1e-9:
            continue
        cos = float(np.dot(a, b) / (na * nb))
        if math.degrees(math.acos(max(-1.0, min(1.0, cos)))) > CORNER_DEG:
            out.append(float(cum[i]))
    return out


def _walk(ring, length: float, start=None, shift: float = 0.0) -> list:
    """Needle points round a closed ring, `length` apart (shorter on tight curves), starting
    at the point nearest `start`, moved along by `shift` mm. Ends back at its first point."""
    line = LineString(ring)
    L = line.length
    if L < MIN_RING_STITCHES * MIN_STITCH_MM:
        return []
    s0 = line.project(Point(start)) if start is not None else 0.0
    s0 = (s0 + shift) % L
    corners = sorted(((c - s0) % L) for c in _corners(ring))
    pts, s, k = [], 0.0, 0
    while s < L - 0.5 * MIN_STITCH_MM:
        pts.append(tuple(line.interpolate((s0 + s) % L).coords[0]))
        r = _radius(line, s0 + s, L)
        step = min(length, max(MIN_STITCH_MM, 2.0 * math.sqrt(2.0 * r * SAG_MM)))
        while k < len(corners) and corners[k] <= s + 0.3:
            k += 1
        if k < len(corners) and corners[k] < s + step:
            # a needle point lands right on every sharp corner: a stitch cutting across it
            # misses the corner on every ring, and the misses line up into a bare line
            # (seen in Chrome 12-10 on a star)
            nxt = corners[k]
            step = nxt - s if nxt - s >= 0.5 else step
        s += step
    if len(pts) < MIN_RING_STITCHES:
        return []
    pts.append(pts[0])
    return pts


def _blend(pts: list, nxt: Polygon) -> list:
    """Turn one ring into a turn of a spiral: each point moves toward the next ring in step
    with how far round it is, so the thread arrives on the next ring as it comes round."""
    if len(pts) < 2:
        return pts
    edge = nxt.exterior
    d = np.r_[0.0, np.cumsum([math.dist(p, q) for p, q in zip(pts, pts[1:])])]
    total = d[-1] or 1.0
    out = []
    for p, s in zip(pts, d):
        t = s / total
        q = edge.interpolate(edge.project(Point(p))).coords[0]
        out.append(((1 - t) * p[0] + t * q[0], (1 - t) * p[1] + t * q[1]))
    return out


def _children(poly: Polygon, spacing: float) -> list:
    """The next ring in: the shape taken in by one row. (Sharp points are left sharp:
    rounding the inner rings off there was tried 12-10 and left dozens of bare slivers and
    long hops; with sharp rings a star's points carry about 1.6 layers of thread, far below
    the 7 the density check warns at.)"""
    inner = poly.buffer(-spacing, join_style=1, quad_segs=6)
    return [q for q in polygons_of(inner) if q.area > spacing * spacing]


def _tidy(path: list, least: float = 0.5) -> list:
    """Drop needle points closer than `least` mm to the one before (a tiny stitch knots)."""
    out = [path[0]]
    for p in path[1:-1]:
        if math.dist(out[-1], p) >= least:
            out.append(p)
    if math.dist(out[-1], path[-1]) < least and len(out) > 1:
        out.pop()
    out.append(path[-1])
    return out


def rings(poly: Polygon, spacing: float, spiral: bool, length: float, start=None) -> list:
    """Thread segments covering `poly` with rings `spacing` apart. Each run of single rings
    is one unbroken thread; a new thread starts where the shape splits. A shape with holes
    is sewn from the outside in, then from the middle back out to the holes, so the needle
    never crosses between the outer edge and a hole on every row."""
    segments = []
    todo = [(poly, start)]
    shift = STAGGER_SHARE * length

    def add(path, pts):
        if path and math.dist(path[-1], pts[0]) > 2.5 * spacing + length:
            segments.append(path)                     # too far to step: a new thread
            path = []
        path.extend(pts)
        return path

    while todo:
        node, pos = todo.pop(0)
        path, holes = [], []
        while node is not None:
            kids = _children(node, spacing)
            chain = spiral and not node.interiors and len(kids) == 1 and not kids[0].interiors
            pts = _walk(node.exterior.coords, length, path[-1] if path else pos,
                        shift if path else 0.0)
            if pts:
                if chain:
                    pts = _blend(pts, kids[0])[:-1]   # the spiral carries on inward
                path = add(path, pts)
            holes.append(list(node.interiors))
            if len(kids) == 1:
                node = kids[0]
            else:
                end = path[-1] if path else pos
                kids.sort(key=lambda q: q.exterior.distance(Point(end)) if end else 0.0)
                todo[0:0] = [(q, None) for q in kids]
                node = None
        # back out from the middle to the holes, ring by ring
        for level in reversed(holes):
            left = list(level)
            while left:
                here = path[-1] if path else pos
                left.sort(key=lambda r: r.distance(Point(here)) if here else 0.0)
                ring = left.pop(0)
                pts = _walk(ring.coords, length, here, shift if path else 0.0)
                if pts:
                    path = add(path, pts)
        if len(path) > 1:
            segments.append(path)
        if todo and todo[0][1] is None:
            todo[0] = (todo[0][0], segments[-1][-1] if segments else start)
    return [_tidy(sg) for sg in segments if len(sg) > 1]


def stitch_contour(obj: dict, rules: dict, angle: float = 45.0) -> list:
    """A fill sewn as rings (pattern "contour") or a spiral (pattern "spiral")."""
    from shapely.prepared import prep
    from .stitch import INSIDE_TOL_MM, _append, _Router, edge_run, fill_segments
    poly = obj["poly"]
    spacing = float(obj.get("contour_spacing_mm") or rules.get("contour_spacing_mm", 0.45))
    if (obj.get("custom") or {}).get("spacing") is not None:
        spacing = float(obj["custom"]["spacing"])
    length = float(rules.get("contour_stitch_mm", STITCH_MM))
    solid = spacing <= SOLID_MAX_SPACING_MM
    cover = prep(poly.buffer(INSIDE_TOL_MM))
    router = _Router(poly, cover)          # travel stays inside, under rows still to come
    segments = []
    if solid and rules.get("underlay", True):
        _append(segments, edge_run(poly, rules.get("underlay_inset_mm", 0.5), rules), cover, router)
        inset = poly.buffer(-rules.get("underlay_inset_mm", 0.5))
        for part in polygons_of(inset):
            if part.buffer(-0.75).is_empty:
                continue
            _append(segments, fill_segments(part, angle, UNDERLAY_SPACING_MM, 3.0,
                                            segments[-1][-1] if segments else None, light=True),
                    cover, router)
    push = min(0.25, rules.get("pull_comp_mm", 0.35)) if solid else 0.0
    first = poly.buffer(-spacing / 2.0 + push, join_style=1, quad_segs=6)
    start = segments[-1][-1] if segments else obj.get("entry")
    for part in sorted(polygons_of(first), key=lambda q: -q.area):
        _append(segments, rings(part, spacing, obj.get("pattern") == "spiral", length, start),
                cover, router)
        start = segments[-1][-1] if segments else start
    return [s for s in segments if len(s) > 1]


def why_not(obj: dict, pattern: str) -> str | None:
    """None if this fill can be sewn with `pattern`, or a one-line reason it would sew badly."""
    from .classify import typical_width
    if pattern == "rows":
        return None
    if obj.get("text_row") is not None or obj.get("seq") is not None:
        return "Letters sew best in straight rows."
    if obj.get("texture"):
        return "This part has its own texture."
    if typical_width(obj["poly"]) < 4.0:
        return "Too narrow: the rings would bunch up in the middle."
    if pattern == "spiral" and obj["poly"].interiors:
        return "It has holes, so a spiral can't go round. Follows the shape works."
    return None
