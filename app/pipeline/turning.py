"""Turning fills: rows that bend with a long, curving shape (training session "Turning
fills", 2026-12-09).

A band that bends (an arch, a banner, a swoosh, a fish's colour band) looks stiff filled with
straight rows at one angle; digitizers bend the rows to follow it (Wilcom's complex turning
and curved fills, StitchArtist curve fills, guided fills). Rows are kept as even offsets of
one smooth guide curve through the middle of the shape, so the spacing stays the same on
both sides of a bend (rows fanned or copied along a curve bunch up on the inside, which can
cut the fabric). The bend is only used where the shape allows it: the guide's tightest
curve must be gentle compared with the shape's width, as in Wilcom ("there are limitations
on how radical you can make the curve"); otherwise the shape keeps straight rows.

The work is done in a bent frame: u is the distance along the guide and v the distance
across it. In that frame the guide is a straight line, so the ordinary straight-row fill
(rows along u) does all the sewing, and every needle point is then mapped back."""

from __future__ import annotations

import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

TURN_MIN_AREA_MM2 = 30.0   # smaller shapes keep straight rows
TURN_ELONGATION = 3.0      # the shape's middle line must be this many times its width
TURN_MIN_DEG = 20.0        # ... and must turn at least this much along its length
TURN_SIDE_REACH = 1.0     # side branches reach at most this many widths from the middle line
TURN_MAX_HOLES = 0.10      # a shape with more than this share cut out is a background field
TURN_BEND_LIMIT = 0.5      # the farthest row may be at most this share of the guide's radius away
                           # (stitches there stay within half and one and a half of their length)
FIT_TOL_MM = 0.05          # every edge point must map out and back this closely
GUIDE_STEP_MM = 0.25       # spacing of the guide's sample points
EDGE_STEP_MM = 0.2         # outline points mapped into the bent frame this far apart
STITCH_STRETCH = 1.2       # a stitch stretched longer than this share of its length is split
BENT_SIMPLIFY_MM = 0.02    # the shape's outline in the bent frame keeps this much detail


def _resample(pts: np.ndarray, step: float) -> np.ndarray:
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] <= step:
        return pts
    t = np.linspace(0.0, s[-1], max(2, int(math.ceil(s[-1] / step)) + 1))
    return np.column_stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])])


def _smooth(pts: np.ndarray, window_mm: float, step: float) -> np.ndarray:
    """A moving average along the line, twice (ends held where they are)."""
    k = max(1, int(round(window_mm / step / 2)))
    out = pts
    for _ in range(2):
        pad = np.concatenate([np.repeat(out[:1], k, 0), out, np.repeat(out[-1:], k, 0)])
        kern = np.ones(2 * k + 1) / (2 * k + 1)
        out = np.column_stack([np.convolve(pad[:, i], kern, mode="valid") for i in (0, 1)])
    return out


def _turning(pts: np.ndarray, step_mm: float = 1.0) -> float:
    """How far a line turns along its length, in degrees (left and right turns both count)."""
    p = _resample(pts, step_mm)
    if len(p) < 3:
        return 0.0
    d = np.diff(p, axis=0)
    h = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    return float(np.degrees(np.abs(np.diff(h)).sum()))


class Frame:
    """The bent frame of one guide curve: to (u, v) and back."""

    def __init__(self, guide: np.ndarray):
        self.g = guide
        seg = np.hypot(*np.diff(guide, axis=0).T)
        self.s = np.concatenate([[0.0], np.cumsum(seg)])
        t = np.gradient(guide, self.s, axis=0)
        t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
        self.t = t
        h = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
        self.k = np.gradient(h, self.s)                    # curvature, 1/mm
        self.line = LineString(guide)

    def _at(self, u):
        u = np.asarray(u, float)
        x = np.interp(u, self.s, self.g[:, 0])
        y = np.interp(u, self.s, self.g[:, 1])
        tx = np.interp(u, self.s, self.t[:, 0])
        ty = np.interp(u, self.s, self.t[:, 1])
        n = np.maximum(np.hypot(tx, ty), 1e-9)
        return x, y, tx / n, ty / n

    def fwd(self, pts) -> np.ndarray:
        p = np.asarray(pts, float).reshape(-1, 2)
        u = shapely.line_locate_point(self.line, shapely.points(p))
        x, y, tx, ty = self._at(u)
        v = -(p[:, 0] - x) * ty + (p[:, 1] - y) * tx       # along the normal (-ty, tx)
        return np.column_stack([u, v])

    def back(self, uv) -> np.ndarray:
        a = np.asarray(uv, float).reshape(-1, 2)
        x, y, tx, ty = self._at(a[:, 0])
        return np.column_stack([x - a[:, 1] * ty, y + a[:, 1] * tx])

    def to_poly(self, poly: Polygon) -> Polygon:
        rings = []
        for ring in [poly.exterior, *poly.interiors]:
            line = LineString(ring.coords)
            n = max(8, int(math.ceil(line.length / EDGE_STEP_MM)))
            pts = np.array([line.interpolate(line.length * i / n).coords[0] for i in range(n)])
            rings.append(self.fwd(pts))
        # A band's edges are nearly straight lines in this frame: drop the in-between points
        # (a walk along the edge would otherwise put a needle point at every one of them).
        return Polygon(rings[0], rings[1:]).simplify(BENT_SIMPLIFY_MM, preserve_topology=True)

    def row_xs(self, a: float, b: float, i: int, v: float, length: float, stagger) -> list:
        """Needle points along the row v from u=a to u=b, a stitch length apart as sewn (a
        row on the outside of a bend is longer than the guide, one on the inside shorter),
        staggered row by row like a straight fill. Returns u positions."""
        ds = np.diff(self.s)
        km = (self.k[:-1] + self.k[1:]) / 2
        w = np.concatenate([[0.0], np.cumsum(np.clip(1.0 - v * km, 0.2, None) * ds)])
        wa, wb = float(np.interp(a, self.s, w)), float(np.interp(b, self.s, w))
        if b < self.s[0] or a > self.s[-1]:            # off the guide: as straight
            wa, wb = a, b
        off = stagger[i % len(stagger)] * length
        gap = max(0.8, 0.25 * length)
        ws = [wa]
        x = off + math.ceil((wa + gap - off) / length) * length
        while x < wb - gap:
            ws.append(x)
            x += length
        if len(ws) == 1 and wb - wa > length:
            ws.append((wa + wb) / 2)
        ws.append(wb)
        us = np.interp(ws, w, self.s)
        us[0], us[-1] = a, b
        return [float(u) for u in us]

    def back_path(self, uv_pts: list, length: float) -> list:
        """Map a sewn path back, splitting stitches the bend stretched too long."""
        if not uv_pts:
            return []
        a = np.asarray(uv_pts, float)
        xy = self.back(a)
        out = [tuple(xy[0])]
        for i in range(1, len(a)):
            d = math.hypot(*(xy[i] - xy[i - 1]))
            m = int(math.ceil(d / (length * STITCH_STRETCH))) if length > 0 else 1
            if m > 1:
                mid = a[i - 1] + (a[i] - a[i - 1]) * (np.arange(1, m)[:, None] / m)
                out.extend(tuple(p) for p in self.back(mid))
            out.append(tuple(xy[i]))
        return out


def _guide_line(poly: Polygon):
    """The shape's middle line (in mm), its length and its typical width, or None if the
    shape is not one band. (The middle line stops about half a width short of each end.)"""
    from .classify import SKEL_PPM, _skeleton    # noqa: PLC0415 (circular)
    # the guide follows the outline: holes (spots on a band) are sewn round, not followed
    sk = _skeleton(Polygon(poly.exterior))
    if sk is None:
        return None
    paths, _ends, dt, to_mm = sk
    found = _longest_route([p for p in paths if len(p) > 1])
    if found is None or len(found[0]) < 3:
        return None
    route, reach_px = found
    line = np.array([to_mm(y, x) for y, x in route])
    length = float(np.hypot(*np.diff(line, axis=0).T).sum())
    width = 2.0 * float(np.median([dt[y, x] for y, x in route])) / SKEL_PPM
    # one band: side branches only run out to the band's own corners and notches (about a
    # width at most); a fork into a real second arm reaches much farther
    if reach_px / SKEL_PPM > TURN_SIDE_REACH * width:
        return None
    return line, length, width


def _longest_route(paths):
    """The longest route (pixels) through skeleton branches that meet end to end (the middle
    line of a band even where a notch split its skeleton into pieces), and how far, in
    pixels along the skeleton, the farthest side branch reaches from it."""
    from scipy.sparse import coo_matrix                       # noqa: PLC0415
    from scipy.sparse.csgraph import dijkstra                  # noqa: PLC0415
    if not paths:
        return None
    pix = {}
    for p in paths:
        for q in p:
            pix.setdefault((int(q[0]), int(q[1])), len(pix))
    rows, cols, w = [], [], []
    for (y, x), i in pix.items():
        for dy, dx in ((0, 1), (1, -1), (1, 0), (1, 1)):
            j = pix.get((y + dy, x + dx))
            if j is not None:
                rows.append(i)
                cols.append(j)
                w.append(1.4142 if dy and dx else 1.0)
    if not rows:
        return None
    n = len(pix)
    g = coo_matrix((w, (rows, cols)), shape=(n, n)).tocsr()
    keys = list(pix)
    # two sweeps of farthest-point search give the longest route in a tree-like skeleton
    d0 = dijkstra(g, directed=False, indices=0)
    a = int(np.argmax(np.where(np.isfinite(d0), d0, -1)))
    da, pred = dijkstra(g, directed=False, indices=a, return_predecessors=True)
    b = int(np.argmax(np.where(np.isfinite(da), da, -1)))
    route = [b]
    while route[-1] != a and pred[route[-1]] >= 0:
        route.append(int(pred[route[-1]]))
    # how far any other skeleton pixel lies from that route (inf: a separate piece)
    side = dijkstra(g, directed=False, indices=route, min_only=True)
    return [keys[i] for i in route], float(np.max(side))


def frame_for(poly) -> Frame | None:
    """A bent frame for a long, bending shape, or None for shapes that should keep straight
    rows (compact, straight, branching, or bending more sharply than its width allows)."""
    if poly is None or poly.geom_type != "Polygon" or poly.area < TURN_MIN_AREA_MM2:
        return None
    # a background behind other parts (windows, letters cut out of it) keeps one direction so
    # it reads as one even field; small spots on a band are fine
    outline = Polygon(poly.exterior).area
    if outline <= 0 or 1.0 - poly.area / outline > TURN_MAX_HOLES:
        return None
    try:
        found = _guide_line(poly)
    except Exception:   # noqa: BLE001 - an odd shape keeps straight rows
        return None
    if found is None:
        return None
    mid, length, width = found
    if width <= 0 or length + width < TURN_ELONGATION * width:
        return None
    guide = _smooth(_resample(mid, GUIDE_STEP_MM), max(2.0, width), GUIDE_STEP_MM)
    if len(guide) < 4 or _turning(guide) < TURN_MIN_DEG:
        return None
    # carry the guide on straight past both ends, so the ends of the shape map too
    ext = width + 3.0
    t0 = guide[0] - guide[min(4, len(guide) - 1)]
    t1 = guide[-1] - guide[max(-5, -len(guide))]
    t0, t1 = t0 / max(np.hypot(*t0), 1e-9), t1 / max(np.hypot(*t1), 1e-9)
    n = int(math.ceil(ext / GUIDE_STEP_MM))
    head = guide[0] + t0 * (np.arange(n, 0, -1)[:, None] * GUIDE_STEP_MM)
    tail = guide[-1] + t1 * (np.arange(1, n + 1)[:, None] * GUIDE_STEP_MM)
    frame = Frame(np.vstack([head, guide, tail]))
    # the farthest edge point against the guide's tightest curve
    edge = np.vstack([np.asarray(r.coords)[:, :2] for r in [poly.exterior, *poly.interiors]])
    uv = frame.fwd(edge)
    k = np.abs(np.interp(uv[:, 0], frame.s, frame.k))
    if float(np.max(np.abs(uv[:, 1]) * k)) > TURN_BEND_LIMIT:
        return None
    try:
        bent = frame.to_poly(poly)
    except Exception:   # noqa: BLE001
        return None
    if not bent.is_valid or bent.is_empty:
        return None
    # every edge point must come back where it was (no fold where the frame overlaps itself)
    ring = np.asarray(bent.exterior.coords)[:-1]
    back = frame.back(ring[:: max(1, len(ring) // 400)])
    if float(np.max(shapely.distance(poly.exterior, shapely.points(back)))) > FIT_TOL_MM:
        return None
    return frame


# --- Several stitch-direction lines in one fill (roadmap Step 4; training 12-10 "Step 4
# expert workspace": Wilcom/Hatch "Complex Turning" angle lines). Each line is two points
# across the shape, lines may not cross, and the stitches turn smoothly from one line to the
# next. A spine curve runs through the lines' middles, crossing each line at a right angle;
# the stitch rows are its normals (straight lines that fan round the bend), so at every line
# the stitches lie exactly along it. When the lines can't be followed (the rows would fold
# over each other) the fill keeps one direction, and the caller says so.

ACROSS_BEND_LIMIT = 0.6     # a row may reach at most this share of the spine's radius


def _line_mid(poly: Polygon, a, b):
    """Middle of the longest piece of the line a-b inside the shape, or None."""
    from shapely.geometry import LineString as _LS    # noqa: PLC0415
    cut = _LS([a, b]).intersection(poly)
    parts = [g for g in getattr(cut, "geoms", [cut]) if g.geom_type == "LineString" and g.length > 0]
    if not parts:
        return None
    best = max(parts, key=lambda g: g.length)
    return np.asarray(best.interpolate(0.5, normalized=True).coords[0], float)


def lines_cross(lines) -> bool:
    from shapely.geometry import LineString as _LS    # noqa: PLC0415
    ls = [_LS([a, b]) for a, b in lines]
    return any(ls[i].intersects(ls[j]) for i in range(len(ls)) for j in range(i + 1, len(ls)))


def frame_across(poly, lines) -> Frame | None:
    """A frame whose normals are the stitch directions given by `lines` ([(a, b), ...] in mm),
    or None when they can't be followed. Sew its rows at 90 degrees (along the normals)."""
    if poly is None or poly.is_empty or len(lines) < 2 or lines_cross(lines):
        return None
    shape = max(getattr(poly, "geoms", [poly]), key=lambda g: g.area)
    items = []
    for a, b in lines:
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        n = float(np.hypot(*d))
        mid = _line_mid(shape, a, b)
        if n < 1.0 or mid is None:
            return None
        items.append((mid, d / n))
    # order along the spine: across the lines' average direction
    dbl = sum(np.array([d[0] * d[0] - d[1] * d[1], 2 * d[0] * d[1]]) for _, d in items)
    th = 0.5 * math.atan2(dbl[1], dbl[0])
    across = np.array([-math.sin(th), math.cos(th)])
    items.sort(key=lambda it: float(it[0] @ across))
    mids = [m for m, _ in items]
    tans = []
    for i, (m, d) in enumerate(items):
        t = np.array([-d[1], d[0]])
        chord = (mids[min(i + 1, len(mids) - 1)] - mids[max(i - 1, 0)])
        if t @ chord < 0:
            t = -t
        tans.append(t)
    pts = []
    for i in range(len(mids) - 1):
        p0, p1 = mids[i], mids[i + 1]
        c = float(np.hypot(*(p1 - p0)))
        if c < 0.5:
            return None
        m0, m1 = tans[i] * c, tans[i + 1] * c
        k = max(4, int(math.ceil(c / GUIDE_STEP_MM)))
        for s in np.linspace(0.0, 1.0, k, endpoint=False):
            h00, h10 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s
            h01, h11 = -2 * s**3 + 3 * s**2, s**3 - s**2
            pts.append(h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1)
    pts.append(mids[-1])
    guide = _resample(np.asarray(pts), GUIDE_STEP_MM)
    if len(guide) < 4:
        return None
    minx, miny, maxx, maxy = shape.bounds
    ext = math.hypot(maxx - minx, maxy - miny) + 3.0
    n = int(math.ceil(ext / GUIDE_STEP_MM))
    t0, t1 = -tans[0], tans[-1]
    head = guide[0] + t0 * (np.arange(n, 0, -1)[:, None] * GUIDE_STEP_MM)
    tail = guide[-1] + t1 * (np.arange(1, n + 1)[:, None] * GUIDE_STEP_MM)
    frame = Frame(np.vstack([head, guide, tail]))
    edge = np.vstack([np.asarray(r.coords)[:, :2] for r in [shape.exterior, *shape.interiors]])
    uv = frame.fwd(edge)
    k = np.abs(np.interp(uv[:, 0], frame.s, frame.k))
    if float(np.max(np.abs(uv[:, 1]) * k)) > ACROSS_BEND_LIMIT:
        return None
    try:
        bent = frame.to_poly(shape)
    except Exception:   # noqa: BLE001
        return None
    if not bent.is_valid or bent.is_empty:
        return None
    ring = np.asarray(bent.exterior.coords)[:-1]
    back = frame.back(ring[:: max(1, len(ring) // 400)])
    if float(np.max(shapely.distance(shape.exterior, shapely.points(back)))) > FIT_TOL_MM:
        return None
    return frame
