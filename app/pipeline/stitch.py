"""Stage 7 — Stitch.

Turn each classified object into needle points (millimetres).

  * run    evenly spaced stitches along a line (shorter on tight curves), optionally tripled
  * satin  stitches zig-zagging across a narrow column, over an underlay chosen by its width
           (under 2 mm none, 2-4 mm a centre run, wider an edge run plus a loose zig-zag)
  * fill   back-and-forth rows at an angle (a "tatami" fill) with needle points staggered row
           to row, over an edge run and a loose fill sewn across it. Rows are lengthened a
           little at both ends because stitches pull a shape narrower as they tighten.

Underlay always goes down first: it fastens the fabric to the stabilizer so the top stitches
sit flat. Thread that has to move inside a shape is routed where later stitches will cover it.

This is our own code. Nothing here is copied from Ink/Stitch.

Every object comes back as a list of "segments". A segment is one unbroken run of thread;
between segments the machine has to jump.
"""

from __future__ import annotations

import heapq
import math
from pathlib import Path

import cv2
import numpy as np
from shapely import affinity
from skimage.graph import MCP_Geometric
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import substring, unary_union, voronoi_diagram
from shapely.prepared import prep

from . import turning
from .classify import column_rails
from .linenet import route_points
from .common import canvas_for, dist, polygons_of, save_debug

STAGGER = (0.0, 0.5, 0.25, 0.75)   # where needle points fall along a row, row after row
MIN_ROW_MM = 0.3                   # fill rows shorter than this are skipped
INSIDE_TOL_MM = 0.15               # how far outside a shape a hidden travel stitch may stray
UNDERLAY_STITCH_MM = 2.0           # stitch length of underlay runs


# ----------------------------------------------------------------------------- running stitch

PLAN_TRIES = 16                 # other first sections tried when the order leaves cuts
PLAN_SECTIONS = 14              # fills with up to this many sections get their order searched
SEEN_COST = 200.0               # walking a grid cell of finished rows costs this many of open ground
NEAR_FILLED_MM = 0.8            # travel keeps this far off finished rows, or counts as on them
SHOW_TRAVEL_MM = 2.0            # travel across finished fill rows longer than this is cut
TIGHT_CURVE_STITCH_MM = 1.0     # shortest run stitch, used only round small circles
SMALL_PART_MM2 = 12.0           # a fill smaller than this is a small solid part (sequence)
TINY_RING_MM = 9.0              # ... and round very small ones (under about 3 mm across)
TINY_CURVE_STITCH_MM = 0.7      # a shorter stitch still
                                # (the floor professionals give for small rings)
SMALL_SHAPE_MM = 25.0           # ... on lines no longer than this (a 8 mm circle)
MAX_TURN_RAD = math.radians(30)  # a curve may turn this much from one stitch to the next


def run_points(line: LineString, rules: dict) -> list[tuple[float, float]]:
    """Needle points along a line: corners are kept, tight curves get shorter stitches."""
    coords = [(float(x), float(y)) for x, y in line.coords]
    if len(coords) < 2:
        return coords
    # split at sharp corners so a stitch always lands on the corner
    pieces, cur = [], [coords[0]]
    for i in range(1, len(coords) - 1):
        cur.append(coords[i])
        a, b, c = coords[i - 1], coords[i], coords[i + 1]
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        n1, n2 = math.hypot(*v1), math.hypot(*v2)
        if n1 > 1e-9 and n2 > 1e-9:
            cosang = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
            if math.degrees(math.acos(cosang)) > 35.0:
                pieces.append(cur)
                cur = [coords[i]]
    cur.append(coords[-1])
    pieces.append(cur)

    out = [coords[0]]
    for piece in pieces:
        sub = LineString(piece)
        if sub.length < 1e-6:
            continue
        # Embroidery Legacy: 2.5 mm is the sweet spot, shorter on curves, never under about
        # 1.25 mm (shorter stitches pile on top of each other and sink). Tiny letters ask for
        # shorter stitches themselves (tip 48: shorten the run to smooth small objects).
        base = rules["run_stitch_mm"]
        steps = [base, min(base, rules["run_stitch_curve_mm"]), min(base, 1.25)]
        if sub.length <= SMALL_SHAPE_MM:          # only small shapes: a long line with one
            steps.append(min(base, TIGHT_CURVE_STITCH_MM))   # tight bend keeps normal stitches
        if sub.length <= TINY_RING_MM:            # a 2 mm clock face: 1 mm stitches make a
            steps.append(min(base, TINY_CURVE_STITCH_MM))    # hexagon of it
        for step in steps:
            # equal stitches no shorter than `step` (rounding the count down, not up)
            n = max(1, math.floor(sub.length / step + 1e-9))
            pts = [sub.interpolate(sub.length * k / n) for k in range(n + 1)]
            # does any straight stitch stray from the curve it replaces?
            worst = 0.0
            for k in range(n):
                mid_on_path = sub.interpolate(sub.length * (k + 0.5) / n)
                mx = (pts[k].x + pts[k + 1].x) / 2
                my = (pts[k].y + pts[k + 1].y) / 2
                worst = max(worst, math.hypot(mid_on_path.x - mx, mid_on_path.y - my))
            # ... and does the line turn so much from one stitch to the next that a small
            # circle shows its corners (a clock face sewn as a hexagon)?
            turn = 0.0
            for k in range(1, n):
                a1 = math.atan2(pts[k].y - pts[k - 1].y, pts[k].x - pts[k - 1].x)
                a2 = math.atan2(pts[k + 1].y - pts[k].y, pts[k + 1].x - pts[k].x)
                turn = max(turn, abs((a2 - a1 + math.pi) % (2 * math.pi) - math.pi))
            if worst <= 0.12 and turn <= MAX_TURN_RAD:
                break
        out.extend((p.x, p.y) for p in pts[1:])
    return out


SOLID_STUB = 1.2           # a solid part of a line drawing (an arched window) is sewn from
                           # this many widths long: a little block, as drawn


def _outline_satin(route: list, widths: list, rules: dict, solid: bool = False):
    """The satin for the return pass of each edge of an outline web (see
    linenet.route_points). Each column runs from junction to junction along the cleaned-up
    centre line, at the width the line was drawn. Ends are carried past the junction so
    corners close and joins lap: half a width at a corner, half a millimetre where a line
    butts into others, nothing at a loose end."""
    from . import lettering                       # noqa: PLC0415 - avoid a circular import
    least = rules.get("satin_net_min_mm", 1.3)
    most = rules.get("satin_max_mm", 7.0)
    seen, degree = set(), {}
    for poly in route:
        a, b = tuple(np.round(poly[0], 3)), tuple(np.round(poly[-1], 3))
        if (a, b) in seen or (b, a) in seen:
            continue
        seen.add((a, b))
        for e in (a, b):
            degree[e] = degree.get(e, 0) + 1

    def past(end, w):
        d = degree.get(tuple(np.round(end, 3)), 1)
        return 0.0 if d <= 1 else (w / 2.0 if d == 2 else min(w / 2.0, 0.5))

    # At a joint of three or more lines, the two that run most nearly straight through it
    # carry on (sewn over the others); every other line stops just under the edge of that
    # through line instead of crossing the joint too. Each line lapping half a millimetre
    # past the centre stacked a layer per line: a knot where six fronds meet (training
    # session "Line art at left chest": one stroke continuous on top, the rest ending
    # under it, never more than two layers of satin at a point).
    def ekey(poly):
        a, b = tuple(np.round(poly[0], 3)), tuple(np.round(poly[-1], 3))
        return (a, b) if a <= b else (b, a)

    arms: dict = {}
    for k, poly in enumerate(route):
        if len(poly) < 2:
            continue
        ls = LineString(poly)
        reach = min(1.0, ls.length / 3.0)
        for node, far in ((poly[0], ls.interpolate(reach)), (poly[-1], ls.interpolate(ls.length - reach))):
            n = tuple(np.round(node, 3))
            v = np.array([far.x - node[0], far.y - node[1]], float)
            nv = np.linalg.norm(v)
            if nv > 1e-9:
                w_k = widths[k] if k < len(widths) else 0.0
                arms.setdefault(n, {})[ekey(poly)] = (v / nv, w_k)
    through: dict = {}
    for n, es in arms.items():
        if len(es) < 3:
            continue
        keys = list(es)
        best = min(((float(np.dot(es[a][0], es[b][0])), a, b)
                    for i, a in enumerate(keys) for b in keys[i + 1:]), key=lambda t: t[0])
        through[n] = ({best[1], best[2]}, max(es[best[1]][1], es[best[2]][1]))

    def back(end, poly):
        n = tuple(np.round(end, 3))
        if n not in through or ekey(poly) in through[n][0]:
            return 0.0
        return max(0.0, through[n][1] / 2.0 - JOINT_TUCK_MM)

    def satin(k, poly):
        w = widths[k] if k < len(widths) else 0.0
        if w <= 0 or len(poly) < 2:
            return None
        w = min(w, most)
        b0, b1 = back(poly[0], poly), back(poly[-1], poly)
        if (b0 or b1) and LineString(poly).length - b0 - b1 < 2.5 * w:
            b0 = b1 = 0.0               # a short piece between joints keeps its full length:
                                        # cut back, it would be too short for satin
        if b0 or b1:
            ls = LineString(poly)
            short = list(substring(ls, b0, ls.length - b1).coords)
            start_ext = 0.0 if b0 else past(poly[0], w)
            end_ext = 0.0 if b1 else past(poly[-1], w)
            poly = short
        else:
            start_ext, end_ext = past(poly[0], w), past(poly[-1], w)
        loose = min(degree.get(tuple(np.round(poly[0], 3)), 1),
                    degree.get(tuple(np.round(poly[-1], 3)), 1)) <= 1
        if loose and LineString(poly).length < (SOLID_STUB * w if solid else 2.5 * w):
            return None                 # a stub: as satin it would be a blob, not a line
                                        # (a solid part of the drawing may be a block)
        # A line that turns a corner is one column per leg, each carried half a width past
        # the corner so the legs lap: a square corner, as drawn. One column bent round the
        # corner fans out into a rounded hump (Wilcom: lapped corners for 45-110 degrees).
        legs = _legs(np.asarray(poly, float))
        pts: list = []
        for j, leg in enumerate(legs):
            c0 = ("ext", w / 2.0) if j > 0 else ("ext", start_ext)
            c1 = ("ext", w / 2.0) if j < len(legs) - 1 else ("ext", end_ext)
            col = lettering.column(leg, w, c0, c1)
            if not col:
                continue
            # (a loose line end is a free end, sewn a little short for push)
            col["push"] = (j == 0 and start_ext == 0.0 and not b0
                           and degree.get(tuple(np.round(poly[0], 3)), 1) <= 1,
                           j == len(legs) - 1 and end_ext == 0.0 and not b1
                           and degree.get(tuple(np.round(poly[-1], 3)), 1) <= 1)
            # (half the usual pull compensation: full compensation on every line of a web
            # makes the whole drawing heavier than it was drawn)
            segs = stitch_satin(dict(col, underlay="none", comp_scale=0.5), rules)
            if segs and len(segs[0]) > 3:
                pts += segs[0]
        return pts if len(pts) > 3 else None
    return satin


JOINT_TUCK_MM = 0.3        # a line ending at a joint reaches this far under the through line
CORNER_TURN_DEG = 50.0     # a turn this sharp in a line is a corner, not a bend


def _legs(poly: np.ndarray) -> list:
    """Split a polyline at its corners (turns sharper than CORNER_TURN_DEG)."""
    if len(poly) < 3:
        return [poly]
    cut = [0]
    for i in range(1, len(poly) - 1):
        a, b = poly[i] - poly[i - 1], poly[i + 1] - poly[i]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-9 or nb < 1e-9:
            continue
        turn = math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (na * nb)))))
        if turn > CORNER_TURN_DEG:
            cut.append(i)
    cut.append(len(poly) - 1)
    return [poly[a:b + 1] for a, b in zip(cut, cut[1:]) if b > a]


def bean(points: list) -> list:
    """Triple run: forward, back, forward over every stitch, for a bolder line."""
    if len(points) < 2:
        return list(points)
    out = [points[0]]
    for i in range(1, len(points)):
        out += [points[i], points[i - 1], points[i]]
    return out


# ------------------------------------------------------------------------------------ satin

def _along(arr: np.ndarray, cum: np.ndarray, s) -> np.ndarray:
    """Points at distances `s` along a polyline given with its cumulative lengths."""
    return np.column_stack([np.interp(s, cum, arr[:, 0]), np.interp(s, cum, arr[:, 1])])


def _tuples(a: np.ndarray) -> list:
    return [(float(x), float(y)) for x, y in a]


def satin_spacing(width: float, rules: dict) -> float:
    """Row spacing for a satin column of this width (research rule 12): narrow columns are sewn
    more openly, wide ones denser, as Wilcom's auto spacing does. 1.2-2 mm: 0.45; 2-4 mm: 0.40;
    4-7 mm: 0.37. The fabric preset nudges the whole table (a T-shirt's 0.45 fill makes satin
    about 7 % more open than a twill's 0.42)."""
    if width < 2.0:
        table = 0.45
    elif width < 4.0:
        table = 0.40
    else:
        table = 0.37
    nudge = min(1.15, max(0.9, rules["fill_spacing_mm"] / 0.42))
    return table * nudge


HELD_DEPTH_MM = 0.5     # earlier stitching must reach this far past an edge to hold it
HELD_RAMP_MM = 2.0      # compensation changes along an edge over this length, never a step


def _support_factor(rail: np.ndarray, cum: np.ndarray, hold):
    """How much pull compensation each point of a satin edge gets: 1 on bare fabric, 0 where
    the edge lands on stitching sewn earlier (training 12-10, "Pull compensation per side":
    Wilcom's twin-sided example is 0 mm over an earlier fill, 0.45 on fabric; full push
    there makes a ridge), blended along the edge over about 2 mm."""
    if hold is None:
        return 1.0
    on = np.array([0.0 if hold.contains(Point(float(x), float(y))) else 1.0 for x, y in rail])
    if on.min() == 1.0:
        return 1.0
    step = max(1e-6, float(cum[-1]) / max(1, len(cum) - 1))
    k = max(1, int(round(HELD_RAMP_MM / step / 2)))
    pad = np.concatenate([np.full(k, on[0]), on, np.full(k, on[-1])])
    return np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")


PUSH_FULL_WIDTH_MM = 2.0   # columns this wide or wider get the full push compensation


def _push_short(obj: dict, rules: dict) -> dict:
    """Sew a satin column's free ends a little short (push compensation). The stitches push
    the fabric outward at an open end, so a column sewn to its drawn length comes out
    longer, and letters sitting on one line drift up and down: Embroidery Legacy's
    "dancing baseline" (sd7F4OJrXyg 4:06, pHEsUIwDuyU 7:29-8:26). An end flagged free in
    obj["push"] moves in by `push_comp_mm`, scaled down on columns under 2 mm wide (a
    narrow column pushes less, and a tapered tip not at all)."""
    push = obj.get("push")
    amount = float(rules.get("push_comp_mm", 0.0))
    if not push or amount <= 0 or not any(push) or obj.get("grow_mm") is not None:
        return obj
    center = np.asarray(obj["center"], float)
    if len(center) < 3:
        return obj
    half = np.asarray(obj["half"], float)
    has_rails = obj.get("left") is not None and obj.get("right") is not None
    if has_rails:
        left, right = np.asarray(obj["left"], float), np.asarray(obj["right"], float)
        wide = np.linalg.norm(left - right, axis=1)
    else:
        wide = 2.0 * half
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))])
    total = float(cum[-1])
    cut = [amount * min(1.0, float(wide[i]) / PUSH_FULL_WIDTH_MM) if push[e] else 0.0
           for e, i in ((0, 0), (1, -1))]
    if sum(cut) <= 0.0 or total - sum(cut) < 0.7 * total:
        return obj
    s0, s1 = cut[0], total - cut[1]
    s = np.concatenate([[s0], cum[(cum > s0) & (cum < s1)], [s1]])
    out = dict(obj)
    out["center"] = _along(center, cum, s)
    out["half"] = np.interp(s, cum, half)
    if has_rails:
        out["left"], out["right"] = _along(left, cum, s), _along(right, cum, s)
    out["push"] = None
    return out


TIP_STITCH_MM = 1.2      # stitch length of the run out to a satin's tip
WIDE_PULL_FROM_MM = 5.0    # satins wider than this get more pull allowance than the fabric's
WIDE_PULL_PER_MM = 0.05    # ... this much per side for each mm wider
ZIGZAG_UNDERLAY_MM = 2.0   # how far apart the points of a satin's zigzag underlay are
JOIN_PATCH_MIN_W_MM = 2.0  # columns at least this wide get stitches holding their joins
JOIN_PATCH_POINTS = 6      # needle points back and forth across the seam
JOIN_PATCH_REACH_MM = 0.8  # how far each side of the seam they reach (less on narrow strokes)


def _join_patch(center, half, end: int, depth: float) -> list:
    """A short zigzag across the seam where this column's end (0 or -1) lies `depth` mm past
    the near edge of the stroke it tucks under: points alternately inside this column and
    under the other stroke, stepping across the column."""
    c = np.asarray(center, float)
    e = c[end]
    d = e - c[min(3, len(c) - 1)] if end == 0 else e - c[max(-4, -len(c))]
    nrm = float(np.linalg.norm(d))
    if nrm < 1e-9:
        return []
    d /= nrm
    n = np.array([-d[1], d[0]])
    h = float(np.asarray(half, float)[end])
    seam = e - d * depth
    reach = min(JOIN_PATCH_REACH_MM, 0.5 * h + 0.3)
    across = np.linspace(-0.6 * h, 0.6 * h, JOIN_PATCH_POINTS)
    out = [seam + n * t + d * (reach if k % 2 else -reach) for k, t in enumerate(across)]
    return _tuples(np.array(out))


def _out_and_back(p, tip) -> list:
    """Running stitches from p out to `tip` and back to p (p itself not repeated first)."""
    p, tip = np.asarray(p, float), np.asarray(tip, float)
    n = max(1, round(float(np.linalg.norm(tip - p)) / TIP_STITCH_MM))
    out = [p + (tip - p) * k / n for k in range(1, n + 1)]
    out += [p + (tip - p) * k / n for k in range(n - 1, -1, -1)]
    return _tuples(np.array(out))


def reverse_satin(obj: dict) -> dict:
    """The same satin column sewn from its other end: its sides, their settings and the
    marks on its two ends all swap."""
    o = dict(obj, center=np.asarray(obj["center"])[::-1], half=np.asarray(obj["half"])[::-1])
    if obj.get("left") is not None and obj.get("right") is not None:
        o["left"], o["right"] = np.asarray(obj["right"])[::-1], np.asarray(obj["left"])[::-1]
    for a, b in (("comp_left", "comp_right"),):
        va, vb = obj.get(a), obj.get(b)
        o.pop(a, None), o.pop(b, None)
        if vb is not None:
            o[a] = vb[::-1] if isinstance(vb, (list, np.ndarray)) else vb
        if va is not None:
            o[b] = va[::-1] if isinstance(va, (list, np.ndarray)) else va
    for k in ("push", "tips", "joins"):
        if obj.get(k) is not None:
            o[k] = tuple(obj[k])[::-1]
    return o


def stitch_satin(obj: dict, rules: dict) -> list:
    """One satin column: underlay to suit its width, then the zig-zag top, as one segment."""
    obj = _push_short(obj, rules)
    center, half = np.asarray(obj["center"], float), np.asarray(obj["half"], float)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))])
    total = float(cum[-1])
    if total < 0.5:
        return []
    width = 2 * float(np.median(half))
    if obj.get("left") is not None and obj.get("right") is not None:
        edge_l, edge_r = np.asarray(obj["left"], float), np.asarray(obj["right"], float)
    else:
        edge_l, edge_r = column_rails(center, half)
    across = edge_l - edge_r
    unit = across / np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-9)
    # Stitches pull a column narrower, so each side is pushed out by the fabric's amount
    # (Wilcom's table: 0.2 mm cotton, 0.35 T-shirt, 0.4 fleece). Embroidery Legacy's own
    # file shows exactly that: a 4 mm satin sewn 4.4 mm, 0.2 per side (6kfxsdMTurQ 6:16).
    # "The wider the stitch, the more it pulls in" (3xpLqGkHHQM 10:36), so columns wider
    # than usual get a little more, at most 0.5 mm per side. A column under 2.5 mm gets
    # less, so fine outlines and small letters stay fine. (Until 12-14 every column got
    # an extra 5 % of its width, our own guess, which made a 4 mm cotton satin 4.8 mm.)
    extra = WIDE_PULL_PER_MM * max(0.0, width - WIDE_PULL_FROM_MM)
    grow = min(0.5, rules["pull_comp_mm"] + extra) * min(1.0, width / 2.5)
    grow *= obj.get("comp_scale", 1.0)
    if obj.get("grow_mm") is not None:          # the user's own pull compensation, per side
        grow = float(obj["grow_mm"])
    # (no push on an edge that lies under a later color: it is hidden there, and pushed out
    # it peeks past the outline drawn over it)
    fl = obj.get("comp_left", 1.0) * _support_factor(edge_l, cum, obj.get("_held"))
    fr = obj.get("comp_right", 1.0) * _support_factor(edge_r, cum, obj.get("_held"))
    left = edge_l + unit * grow * np.asarray(fl, float).reshape(-1, 1)
    right = edge_r - unit * grow * np.asarray(fr, float).reshape(-1, 1)
    inset = np.minimum(rules.get("underlay_inset_mm", 0.5), half * 0.3)[:, None]
    in_left, in_right = edge_l - unit * inset, edge_r + unit * inset

    def run_along(arr, forward=True):
        n = max(1, math.ceil(total / UNDERLAY_STITCH_MM))
        s = np.linspace(0.0, total, n + 1)
        return _tuples(_along(arr, cum, s if forward else s[::-1]))

    min_len = rules.get("satin_stitch_min_mm", 1.0)

    def zigzag(a, b, spacing, forward=True, short=False):
        """Stitches crossing from rail a to rail b and back. They are spaced by whichever
        rail is moving faster, so on a curve the outside edge stays solid instead of fanning
        open. With `short`, every other stitch stops short on the crowded inside of a tight
        curve, so thread doesn't pile up there."""
        da = np.linalg.norm(np.diff(a, axis=0), axis=1)
        db = np.linalg.norm(np.diff(b, axis=0), axis=1)
        step = np.maximum(np.maximum(da, db), 1e-9)
        cu = np.concatenate([[0.0], np.cumsum(step)])
        span = float(cu[-1])
        n = max(1, math.ceil(span / spacing))
        u = np.linspace(0.0, span, n + 1)
        if not forward:
            u = u[::-1]
        # Where the column is so narrow that a stitch straight across it would be shorter
        # than the shortest satin stitch (1 mm: shorter ones sink into the fabric and can
        # break thread), the stitch is tilted along the column until it is that long
        # (Embroidery Legacy training 12-12: "tilt the stitches so each one is at least
        # 1 mm"; tapering ends, tiny windows, thin strokes)
        across = np.linalg.norm(_along(a, cu, u) - _along(b, cu, u), axis=1)
        lean = np.sqrt(np.maximum(min_len * min_len - across * across, 0.0))
        lean = np.maximum(lean, span / n / 2)
        tilted = lean > span / n / 2 + 1e-9
        lean = np.minimum(lean, span)
        if forward:            # (at the far end the last tilted stitches step back from it)
            u = np.where(tilted, np.minimum(u, span - lean), u)
            mid = np.minimum(u + lean, span)
        else:
            u = np.where(tilted, np.maximum(u, lean), u)
            mid = np.maximum(u - lean, 0.0)
        pa, pb = _along(a, cu, u), _along(b, cu, mid)
        if short and len(da) > 2:
            where = (cu[:-1] + cu[1:]) / 2
            crowd_a = np.interp(u, where, da / step)       # near 0 = a is the inside of a curve
            crowd_b = np.interp(mid, where, db / step)
            idx = np.arange(len(u))
            pull_a = (crowd_a < 0.5) & (idx % 2 == 1)
            pull_b = (crowd_b < 0.5) & (idx % 2 == 0)
            pa[pull_a] += 0.35 * (pb[pull_a] - pa[pull_a])
            pb[pull_b] += 0.35 * (pa[pull_b] - pb[pull_b])
        out = np.empty((2 * len(u), 2))
        out[0::2], out[1::2] = pa, pb
        return _tuples(out)

    # Underlay by width (Wilcom, Hatch, Melco): none on very narrow columns, a centre run on
    # medium ones, edge runs plus a loose zig-zag on wide ones. Lettering can ask for less.
    # Research rule 16: under 1.5 mm none; 1.5-2.5 mm a centre run; 2.5-4 mm edge runs;
    # over 4 mm edge runs plus a loose zig-zag. Lettering may ask for less (never edge runs
    # under small letters).
    kind = obj.get("underlay")
    if kind is None:
        if not rules.get("underlay") or width < rules["satin_center_run_mm"]:
            kind = "none"
        elif width < rules["satin_edge_run_mm"]:
            kind = "center"
        elif width < rules["satin_zigzag_mm"]:
            kind = "edge"
        else:
            kind = "edge_zigzag"
        if kind in ("edge", "edge_zigzag") and not rules.get("satin_edge_underlay", True):
            kind = "zigzag"
    elif kind == "center" and width < rules["satin_center_run_mm"]:
        kind = "none"
    pts: list = []
    top_forward = True
    mid = (edge_l + edge_r) / 2
    if kind in ("edge", "edge_zigzag"):
        pts += run_along(in_left, True) + run_along(in_right, False)
        if kind == "edge_zigzag":
            pts += zigzag(in_left, in_right, ZIGZAG_UNDERLAY_MM, True)
        else:
            top_forward = True                       # edge runs end back where they began
        top_forward = kind != "edge_zigzag"
    elif kind == "center":
        pts += run_along(mid, True)
        top_forward = False
    elif kind == "zigzag":
        # a loose zigzag across the column, inside its edges ("parallel" underlay); wide
        # columns get a second pass back, crossing the first
        pts += zigzag(in_left, in_right, ZIGZAG_UNDERLAY_MM, True)
        top_forward = False
        if width >= rules["satin_zigzag_mm"]:
            pts += zigzag(in_right, in_left, ZIGZAG_UNDERLAY_MM, False)
            top_forward = True
    # Lettering plans where each stroke must end ("finish": at its "far" end, or back at
    # its "start") so the thread can go straight on to the next stroke. One more underlay
    # pass along the centre puts the needle at the right end for the top stitching.
    finish = obj.get("finish")
    if finish == "start" and top_forward:
        pts += run_along(mid, True)
        top_forward = False
    elif finish == "far" and not top_forward:
        pts += run_along(mid, False)
        top_forward = True
    # (lettering: one spacing for the whole word, from its main stroke width, so arms,
    # serifs and curves aren't sewn denser or more open than the stems: training session
    # "Serif satin lettering", no letter or part of one gets its own density)
    spacing = satin_spacing(obj.get("spacing_width") or width, rules) * obj.get("spacing_scale", 1.0)
    if obj.get("spacing_mm") is not None:       # the user's own density
        spacing = float(obj["spacing_mm"])
    # (short stitches on the inside of tight curves only on columns wide enough to need
    # them: on small lettering they leave the inside edge ragged; pros turn them off)
    under_end = len(pts)                       # (what is sewn before the top stitching)
    pts += zigzag(left, right, spacing, top_forward, short=width >= SHORT_STITCH_MIN_W_MM)
    # Where an end tucks under another stroke, a few stitches back and forth across the seam
    # hold the two together, sewn before this column's top stitching and the other stroke
    # (Embroidery Legacy's "paranoid underlay", training 12-14: satins whose stitches run
    # different ways pull apart at a join and show the fabric; seen on screen at
    # isEEKVaLr_Q 5:30, a 6-point zigzag under a G's crossbar)
    joins = obj.get("joins") or (None, None)
    if width >= JOIN_PATCH_MIN_W_MM:
        if joins[1] is not None:
            reach = float(half[-1]) + 0.4
            i = next((k for k in range(under_end) if dist(pts[k], center[-1]) <= reach), None)
            if i is not None:                    # (only where the needle gets there first)
                pts = pts[:i + 1] + _join_patch(center, half, -1, joins[1]) + pts[i + 1:]
        if joins[0] is not None:
            pts = _join_patch(center, half, 0, joins[0]) + pts
    # A point thinner than a satin can be (past a tapering end) is a run out to the tip and
    # back, sewn where the needle first reaches that end (under the top stitching if it can)
    tips = obj.get("tips") or (None, None)
    if tips[1] is not None and pts:
        reach = float(half[-1]) + 0.4
        i = next((k for k, q in enumerate(pts) if dist(q, center[-1]) <= reach), None)
        if i is not None:            # (from the middle of the end, along the column)
            e = (float(center[-1][0]), float(center[-1][1]))
            pts = pts[:i + 1] + [e] + _out_and_back(e, tips[1]) + pts[i + 1:]
    if tips[0] is not None and pts:
        e = (float(center[0][0]), float(center[0][1]))
        pts = [e] + _out_and_back(e, tips[0]) + pts
    satin_max = rules.get("satin_max_mm", 7.0)
    if width + 2 * grow > satin_max:
        # every crossing of the column (underlay, the step to the top, the top) is split
        pts = split_long(pts, satin_max)
    return [pts]


def split_long(pts: list, max_len: float) -> list:
    """Auto-split a wide satin (Embroidery Legacy tip 99, Wilcom auto split): a stitch longer
    than `max_len` is broken by needle points across the column, staggered from row to row
    like brickwork, so it keeps the satin look without long loose stitches that snag and
    without a visible line down the middle."""
    out = [pts[0]]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = dist(a, b)
        if d > max_len:
            n = math.ceil(d / (max_len * 0.75))
            shift = -0.22 if (i // 2) % 2 == 0 else 0.22
            for k in range(1, n):
                f = (k + shift) / n
                out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        out.append(b)
    return out


# ------------------------------------------------------------------------------------- fill

def _rows(rot: Polygon, spacing: float, extend: float = 0.0, held=None) -> list:
    """Cut a polygon into horizontal rows. Returns [(row_index, y, [(x_start, x_end), ...])].
    Row positions sit on a fixed grid so the texture is the same in every shape. `extend`
    lengthens every row by that much at both ends (pull compensation), except an end for
    which `held(x, y)` is true: it lands on stitching sewn earlier, which holds the fabric,
    so it isn't pulled in and isn't lengthened."""
    edges = []
    for ring in [rot.exterior, *rot.interiors]:
        c = np.asarray(ring.coords)[:, :2]
        edges.append(np.hstack([c[:-1], c[1:]]))
    e = np.vstack(edges)
    x0, y0, x1, y1 = e[:, 0], e[:, 1], e[:, 2], e[:, 3]
    miny, maxy = rot.bounds[1], rot.bounds[3]
    rows = []
    i = math.ceil(miny / spacing - 0.5)
    while (i + 0.5) * spacing < maxy:
        y = (i + 0.5) * spacing
        m = ((y0 <= y) & (y1 > y)) | ((y1 <= y) & (y0 > y))
        pairs = []
        if m.any():
            xs = np.sort(x0[m] + (y - y0[m]) * (x1[m] - x0[m]) / (y1[m] - y0[m]))
            for j in range(0, len(xs) - 1, 2):
                a, b = float(xs[j]), float(xs[j + 1])
                if b - a < MIN_ROW_MM:
                    continue
                if extend and held is not None:
                    a, b = a - (0.0 if held(a, y) else extend), b + (0.0 if held(b, y) else extend)
                else:
                    a, b = a - extend, b + extend
                if pairs and a <= pairs[-1][1]:          # lengthened rows met: make them one
                    pairs[-1] = (pairs[-1][0], b)
                else:
                    pairs.append((a, b))
        rows.append((i, y, pairs))
        i += 1
    return rows


def _sections(rows: list) -> list:
    """Group row pieces into sections that can each be sewn back and forth without lifting
    the needle: a section ends wherever the shape splits or merges (around a hole, say)."""
    sections, open_ = [], []
    for i, y, pairs in rows:
        new_open = []
        for a, b in pairs:
            over = [k for k, (_, pa, pb) in enumerate(open_) if pa < b and pb > a]
            cont = None
            if len(over) == 1:
                s, pa, pb = open_[over[0]]
                if sum(1 for c, d in pairs if pa < d and pb > c) == 1:
                    cont = s
            if cont is None:
                sections.append([])
                cont = len(sections) - 1
            sections[cont].append((i, y, a, b))
            new_open.append((cont, a, b))
        open_ = new_open
    return sections


def _row_xs(a: float, b: float, i: int, length: float, rng=None, jitter: float = 0.0) -> list:
    """Needle positions along one row from a to b, staggered by row number. With `rng`, the
    stagger and every stitch length vary at random by up to `jitter` (a textured fill)."""
    off = (rng.random() if rng is not None else STAGGER[i % len(STAGGER)]) * length
    gap = max(0.8, 0.25 * length)        # keep clear of the ends so no stitch is tiny
    xs = [a]
    x = off + math.ceil((a + gap - off) / length) * length
    while x < b - gap:
        xs.append(x)
        x += length * (1.0 + (rng.uniform(-jitter, jitter) if rng is not None else 0.0))
    if len(xs) == 1 and b - a > length:      # no grid point landed in a longish row: halve it
        xs.append((a + b) / 2)
    xs.append(b)
    return xs


def _section_points(sec: list, top_first: bool, left_first: bool, length: float,
                    rng=None, jitter: float = 0.0, inside=None, xs_fn=None) -> list:
    """Needle points for a section, back and forth along its rows. The step from one row to
    the next is normally one stitch. Where the next row begins far along from where this
    one ended (the shape steps in or out, or widely spaced underlay rows straddle a notch)
    a straight stitch could lie across open fabric: the thread then runs back along the row
    just sewn, crosses where both rows exist, and runs out along the new row."""
    rows = sec if top_first else sec[::-1]
    pts, left = [], left_first
    prev = None                                    # (y, a, b) of the row before
    for i, y, a, b in rows:
        xs = xs_fn(a, b, i, y) if xs_fn is not None else _row_xs(a, b, i, length, rng, jitter)
        if not left:
            xs = xs[::-1]
        if prev is not None and pts:
            (ex, ey), sx = pts[-1], xs[0]
            dy = abs(y - ey)
            if abs(sx - ex) > max(1.5, 2.0 * dy):
                if inside is not None and inside.contains(LineString([(ex, ey), (sx, y)])):
                    # a straight step stays on the shape: just keep its stitches short
                    n = math.ceil(math.hypot(sx - ex, y - ey) / length)
                    pts.extend((ex + (sx - ex) * k / n, ey + (y - ey) * k / n)
                               for k in range(1, n))
                else:
                    _py, pa, pb = prev
                    xw = min(max(sx, pa), pb)      # on the row just sewn, nearest the new start
                    xw = min(max(xw, a), b)        # and on the new row
                    for x0, x1, yy in ((ex, xw, ey), (xw, sx, y)):
                        if abs(x1 - x0) > 0.3:
                            n = math.ceil(abs(x1 - x0) / length)
                            pts.extend((x0 + (x1 - x0) * k / n, yy) for k in range(1, n + 1))
                    if pts[-1] == (xs[0], y):
                        xs = xs[1:]
        pts.extend((x, y) for x in xs)
        prev = (y, a, b)
        left = not left
    return pts


def _entry(sec: list, top_first: bool, left_first: bool) -> tuple:
    i, y, a, b = sec[0] if top_first else sec[-1]
    return (a if left_first else b, y)



class _Router:
    """Finds a path between two points that stays inside a shape, for when a straight line
    would cross a hole or leave the shape. Works on a coarse grid of the shape, and prefers
    ground that hasn't been filled yet, so the thread it lays is covered by later stitches.
    With `light` (an open, half-density fill such as foliage) no row covers the thread fully,
    so travel keeps to the shape's edge from the start ("travel on edge": Embroidery Legacy
    tip 52, travel through the middle shows in light-density fills)."""

    def __init__(self, shape: Polygon, inside, light: bool = False):
        self.shape, self.inside, self.mask = shape, inside, None
        self.light = light
        self.rings = None
        self.loose = None
        self.exact = None
        minx, miny, maxx, maxy = shape.bounds
        self.cell = max(0.5, max(maxx - minx, maxy - miny) / 220.0)
        self.minx, self.miny = minx, miny
        self.any_filled = False
        self.near = None

    def _cell(self, pt):
        return (int(round((pt[0] - self.minx) / self.cell)) + 1,
                int(round((pt[1] - self.miny) / self.cell)) + 1)

    def _build(self):
        maxx, maxy = self.shape.bounds[2], self.shape.bounds[3]
        w = int((maxx - self.minx) / self.cell) + 3
        h = int((maxy - self.miny) / self.cell) + 3

        def px(coords):
            a = np.asarray(coords)[:, :2]
            return np.round(np.column_stack([(a[:, 0] - self.minx) / self.cell + 1,
                                             (a[:, 1] - self.miny) / self.cell + 1])).astype(np.int32)

        self.mask = np.zeros((h, w), np.uint8)
        cv2.fillPoly(self.mask, [px(self.shape.exterior.coords)], 1)
        for ring in self.shape.interiors:
            cv2.fillPoly(self.mask, [px(ring.coords)], 0)
        self.filled = np.zeros((h, w), np.uint8)
        # cells within about two cells of the shape's edge: thread laid there is the least
        # noticeable place to cross ground that is already filled
        # (the outer edge only: nothing covers the edge of a hole cut out of a fill, such as
        # a star in a flag, so thread laid round it shows as a dark line)
        outer = np.zeros_like(self.mask)
        cv2.fillPoly(outer, [px(self.shape.exterior.coords)], 1)
        inner = cv2.erode(outer, np.ones((3, 3), np.uint8), iterations=2)
        self.edge = (self.mask == 1) & (inner == 0)

    def along_edge(self, p, q, tol: float = 1.2):
        """The way from p to q along the shape's own outline (the shorter way round), when
        both lie on the same outline. Thread that must cross finished stitching is least
        seen there: right on the edge, under the outline or border when there is one
        ("travel on edge"), and it is a clean line instead of a path across the rows."""
        if self.rings is None:
            self.rings = [LineString(r.coords) for r in (self.shape.exterior, *self.shape.interiors)
                          if r.length > 1.0]
            outer = self.rings and self.rings[0].length == self.shape.exterior.length
            self.holes = {id(r) for r in self.rings[1:]} if outer else set()
        P, Q = Point(p), Point(q)
        ring = min(self.rings, key=lambda r: r.distance(P), default=None)
        if ring is None or ring.distance(P) > tol or ring.distance(Q) > tol:
            return None
        if id(ring) in self.holes and not self.light:
            # (not round a hole: nothing covers the edge of a star cut out of a fill, and the
            # thread shows there as a dark line; the outer edge usually gets an outline or a
            # neighbour sewn over it)
            return None
        a, b, total = ring.project(P), ring.project(Q), ring.length
        fwd = (b - a) % total
        if min(fwd, total - fwd) > 3.0 * dist(p, q) + 25.0:
            return None                              # too far round: not worth it

        def walk(s0, s1):                            # forward along the ring, with wrap
            if s1 >= s0:
                return list(substring(ring, s0, s1).coords)
            return list(substring(ring, s0, total).coords) + list(substring(ring, 0.0, s1).coords)
        pts = walk(a, b) if fwd <= total - fwd else walk(b, a)[::-1]
        return [p] + [(float(x), float(y)) for x, y in pts] + [q]

    def pulled_in(self, path) -> list:
        """The same route with any point that strayed just outside the shape (grid cells are
        coarse) moved onto its edge: travel stitches never show past the outline."""
        if self.exact is None:
            self.exact = prep(self.shape)
        out = [path[0]]
        for pt in path[1:-1]:
            if not self.exact.contains(Point(pt)):
                on = self.shape.exterior.interpolate(self.shape.exterior.project(Point(pt)))
                for ring in self.shape.interiors:
                    c = ring.interpolate(ring.project(Point(pt)))
                    if c.distance(Point(pt)) < on.distance(Point(pt)):
                        on = c
                pt = (on.x, on.y)
            out.append(pt)
        out.append(path[-1])
        return out

    def stays_in(self, path) -> bool:
        """Does every hop of a route stay on the shape (give or take a grid cell)? The grid
        is coarse, so a route can cut across a narrow notch between two parts of a shape,
        which would leave thread lying on open fabric."""
        if self.loose is None:
            self.loose = prep(self.shape.buffer(0.6 * self.cell))
        return all(self.loose.contains(LineString([a, b]))
                   for a, b in zip(path, path[1:]) if dist(a, b) > 1e-6)

    def over_filled(self, path) -> float:
        """How far (mm) a route runs across finished rows away from the edge: thread laid
        there shows on top as a line."""
        if self.mask is None or not self.any_filled:
            return 0.0
        h, w = self.mask.shape
        near = self._near()
        total = 0.0
        for a, b in zip(path, path[1:]):
            n = max(1, int(dist(a, b) / (0.5 * self.cell)) + 1)
            step = dist(a, b) / n
            for k in range(n):
                x = a[0] + (b[0] - a[0]) * (k + 0.5) / n
                y = a[1] + (b[1] - a[1]) * (k + 0.5) / n
                cx, cy = self._cell((x, y))
                if 0 <= cx < w and 0 <= cy < h and near[cy, cx] and not self.edge[cy, cx]:
                    total += step
        return total

    def reach(self, p):
        """Cost of walking from p to every grid cell: open ground costs its length, the
        outer edge a little more, finished rows (and their border) very much more, so the
        cheapest next section is one the thread can reach unseen."""
        if self.mask is None:
            self._build()
        inside = self.mask == 1
        cost = np.where(inside, 1.0, np.inf)
        if self.any_filled:
            over = (self._near() == 1) & inside
            cost[over & self.edge] = 3.0
            cost[over & ~self.edge] = SEEN_COST
        h, w = cost.shape
        cx, cy = self._cell(p)
        cx, cy = min(w - 1, max(0, cx)), min(h - 1, max(0, cy))
        cost[cy, cx] = max(1.0, min(cost[cy, cx], SEEN_COST))
        cum, _ = MCP_Geometric(cost).find_costs([(cy, cx)])
        return cum

    def cost_at(self, cum, pt) -> float:
        h, w = cum.shape
        cx, cy = self._cell(pt)
        win = cum[max(0, cy - 1):min(h, cy + 2), max(0, cx - 1):min(w, cx + 2)]
        return float(win.min()) if win.size else float("inf")

    def mark_filled(self, section: list) -> None:
        """Remember that these rows (in this router's own frame) are now covered in thread."""
        if self.mask is None:
            self._build()
        h, w = self.mask.shape
        for _i, y, a, b in section:
            cy = int(round((y - self.miny) / self.cell)) + 1
            ca = int(round((a - self.minx) / self.cell)) + 1
            cb = int(round((b - self.minx) / self.cell)) + 1
            if 0 <= cy < h:
                self.filled[cy, max(0, ca):min(w, cb + 1)] = 1
        self.any_filled = True
        self.near = None

    def _near(self):
        """Finished rows grown by about a millimetre: thread laid right along the border of
        finished stitching lies on its row ends and shows as a line, so it counts too."""
        if self.near is None:
            grow = max(1, int(round(NEAR_FILLED_MM / self.cell)))
            self.near = cv2.dilate(self.filled, np.ones((3, 3), np.uint8), iterations=grow)
        return self.near

    def __call__(self, p, q):
        if self.mask is None:
            self._build()
        mask, edge = self.mask, self.edge
        filled = self._near() if self.any_filled else self.filled
        h, w = mask.shape
        s, t = self._cell(p), self._cell(q)
        if not (0 <= s[0] < w and 0 <= s[1] < h and 0 <= t[0] < w and 0 <= t[1] < h):
            return None
        # cost of each grid cell (shortest weighted path, as a grid of cells: open ground
        # still to be filled is cheap, the edge cheaper than finished rows)
        inside = mask == 1
        if self.light:
            cost = np.where(edge, 1.0, 6.0)
        else:
            cost = np.where(filled == 1, np.where(edge, 3.0, 9.0), 1.0)
        cost = np.where(inside, cost, np.inf)
        cost[s[1], s[0]] = max(1.0, min(cost[s[1], s[0]], 9.0))
        cost[t[1], t[0]] = max(1.0, min(cost[t[1], t[0]], 9.0))
        mcp = MCP_Geometric(cost)
        cum, _ = mcp.find_costs([(s[1], s[0])], [(t[1], t[0])])
        if not np.isfinite(cum[t[1], t[0]]):
            return None
        cells = [(c, r) for r, c in mcp.traceback((t[1], t[0]))]
        pts = [p] + [((cx - 1) * self.cell + self.minx, (cy - 1) * self.cell + self.miny)
                     for cx, cy in cells[1:-1]] + [q]
        if self.any_filled or self.light:
            # keep to the route that dodges filled ground; just smooth the grid steps
            return [(float(x), float(y)) for x, y in
                    LineString(pts).simplify(self.cell * 0.6).coords] if len(pts) > 2 else pts
        # nothing filled yet: pull the path taut wherever a straight hop stays inside
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1 and not self.inside.contains(LineString([pts[i], pts[j]])):
                j -= 1
            out.append(pts[j])
            i = j
        return out


def _travel(p, q, inside, router: _Router, step: float):
    """Needle points to walk from p to q hidden inside the shape (not including p or q).
    Returns None when there is no hidden route, meaning the thread must jump."""
    d = dist(p, q)
    if d < 0.6:
        return []
    short = 1.5 if router.light else 3.0
    if ((not router.any_filled and not router.light) or d < short)             and inside.contains(LineString([p, q])):
        path = [p, q]
    else:
        path = router.along_edge(p, q) if (router.any_filled or router.light) else None
        if path is None:
            path = router(p, q)
            if path is not None and not router.stays_in(path):
                # the grid route cut across a notch of open fabric: go round by the edge
                path = router.along_edge(p, q)
            if path is not None and not router.light and router.over_filled(path) > SHOW_TRAVEL_MM:
                return None             # it would lie across finished rows: cut and jump
        if path is None:
            return None
        path = router.pulled_in(path)
    out = []
    for a, b in zip(path, path[1:]):
        n = max(1, math.ceil(dist(a, b) / step))
        out.extend((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                   for k in range(1, n + 1))
    return out[:-1]


# "Fill spacing" (0.40-0.45 mm) is the digitizing-software number: the distance from one
# forward row to the next, with a return row lying between them. The thread lines of a
# solid fill are therefore half that apart, about 0.2 mm, the same thread per millimetre as
# a satin at 0.4. (Measured on finished production files with tools/study.py: rows 0.19 to
# 0.22 mm apart. Sewing rows a full "spacing" apart gives a half-density fill the fabric
# shows through.)
ROW_SHARE = 0.5

SHORT_STITCH_MIN_W_MM = 2.0     # satin narrower than this gets no short stitches
ALT_TILT_DEG = 5.0             # level rows, tried too when the usual angle leaves cuts in a
                               # fill, tilt this much for every other color
ALT_MAX_CUTS = 12               # ... a few cuts, that is
FILL_ANGLES = (18.0, 162.0)   # deep-dive rule 38: 15-20 deg off level (or its mirror), never
                              # 45 deg (the fabric stretches on the bias), never upright


FILL_INLINE_DEG = 15.0      # satin stitches this close to a fill's rows run in line with it
FILL_INLINE_SHARE = 0.3     # ... and this share of them on the fill makes the fill turn
FILL_ON_SHARE = 0.5         # a satin this much on a fill's silhouette lies on it
FILL_POINT_DEG = 60.0       # fill points sharper than this are rounded off
FILL_POINT_ROUND_MM = 0.3   # ... with this radius


def satins_on_fills(objects: list, order: list | None) -> dict:
    """For each fill (by index), the stitch directions of the satins sewn after it that lie
    on it (in it or on top of it, knocked-out or not): [(angle_deg, weight)], the angle of
    the satin's stitches (across its column) weighted by length."""
    rank = {c: i for i, c in enumerate(order or [])}
    sats = []
    for o in objects:
        if o.get("kind") != "satin" or o.get("outline") is None or o.get("center") is None:
            continue
        c = np.asarray(o["center"], float)
        if len(c) < 2:
            continue
        d = np.diff(c, axis=0)
        w = np.hypot(d[:, 0], d[:, 1])
        ang = (np.degrees(np.arctan2(d[:, 1], d[:, 0])) + 90.0) % 180.0
        sats.append((o, o["outline"], [(float(a), float(x)) for a, x in zip(ang, w) if x > 0]))
    out = {}
    if not sats:
        return out
    for i, f in enumerate(objects):
        if f.get("kind") != "fill" or f.get("poly") is None or f["poly"].is_empty:
            continue
        r = rank.get(f["color"])
        if r is None:
            continue
        whole = unary_union([Polygon(p.exterior) for p in polygons_of(f["poly"])])
        if whole.is_empty:
            continue
        g = prep(whole)
        dirs = []
        for o, outline, sd in sats:
            if rank.get(o["color"], -1) <= r or not g.intersects(outline):
                continue
            try:
                share = outline.intersection(whole).area / max(outline.area, 1e-9)
            except Exception:   # noqa: BLE001 - odd geometry: skip
                continue
            if share >= FILL_ON_SHARE:
                dirs += sd
        if dirs:
            out[i] = dirs
    return out


def _inline_share(angle: float, dirs: list) -> float:
    total = sum(w for _, w in dirs)
    if total <= 0:
        return 0.0
    near = sum(w for a, w in dirs
               if min(abs(a - angle) % 180.0, 180.0 - abs(a - angle) % 180.0) < FILL_INLINE_DEG)
    return near / total


def round_fill_points(poly):
    """Round off a fill's sharp points (Embroidery Legacy GrBqFr0Rh7s 33:18, 35:02: "I try
    to avoid sharp points in fills", they risk poking past the line; a sharp tip is all
    short rows). Only points sharper than FILL_POINT_DEG lose anything: their tip is
    rounded with radius FILL_POINT_ROUND_MM (a 30 deg point gets about 0.9 mm shorter);
    square corners, curves and thin parts are left as they are."""
    if poly is None or poly.is_empty:
        return poly
    r = FILL_POINT_ROUND_MM
    discs = []
    for p in polygons_of(poly):
        for ring in [p.exterior, *p.interiors]:
            pts = np.asarray(ring.coords)[:-1]
            n = len(pts)
            if n < 3:
                continue
            for k in range(n):
                a, v, b = pts[k - 1], pts[k], pts[(k + 1) % n]
                u1, u2 = a - v, b - v
                l1, l2 = math.hypot(*u1), math.hypot(*u2)
                if l1 < 1e-9 or l2 < 1e-9:
                    continue
                cos = float(np.dot(u1, u2) / (l1 * l2))
                if cos <= math.cos(math.radians(FILL_POINT_DEG)):
                    continue        # not a sharp turn
                disc = Point(v).buffer(4 * r, 16)
                # (a sharp point of the shape, not a sharp notch into it)
                if disc.intersection(p).area < 0.25 * disc.area:
                    discs.append(disc)
    if not discs:
        return poly
    try:
        opened = poly.buffer(-r, 16).buffer(r, 16)
        near = unary_union(discs)
        # (round inside the circles round the sharp points, the drawn shape elsewhere)
        out = poly.difference(near).union(opened.intersection(near).intersection(poly))
        # (closing hairline cracks, then dropping the tiny steps that leaves: row ends and
        # the travel along the edge would make very short stitches on them)
        out = out.buffer(1e-4, 4).buffer(-1e-4, 4).simplify(0.05)
    except Exception:   # noqa: BLE001 - odd geometry: leave it
        return poly
    if out.is_empty or out.area < 0.9 * poly.area:
        return poly
    if len(polygons_of(out)) != len(polygons_of(poly)):
        return poly                 # it cut through a thin neck: a part would split in two
    return out


def best_fill_angle(poly: Polygon, base: float, spacing: float, avoid: list | None = None) -> float:
    """The fill angle that cuts this shape into the fewest separate sections, so it needs the
    fewest jumps and travel runs (the Soft Sight patent), choosing only from angles that
    stay close to level (Erich Campbell: 15-20 deg off horizontal). `base` is preferred on
    ties, so neighbouring colors get different angles. `avoid`: stitch directions of
    satins lying on the fill (satins_on_fills); on a tie, where many of them run in line
    with the base angle, the fill turns the other way (Embroidery Legacy pHEsUIwDuyU 2:48-
    3:34: not a fill in line with the satins of the lettering on it; guidelines at 15 deg)."""
    if poly.area < 80.0:
        # Small blocks (windows): rows along the longer side give clean, square edges;
        # slanted rows leave a staircase along the sides of a small rectangle.
        rect = poly.minimum_rotated_rectangle
        if rect.area > 0 and poly.area / rect.area > 0.85:
            c = list(rect.exterior.coords)
            e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
            e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
            e = e1 if math.hypot(*e1) >= math.hypot(*e2) else e2
            return math.degrees(math.atan2(e[1], e[0])) % 180.0
        return base
    counts = []
    for angle in (base,) + tuple(a for a in FILL_ANGLES if a != base):
        rot = affinity.rotate(poly, -angle, origin=(0, 0))
        counts.append((len(_sections(_rows(rot, max(spacing * 4, 1.2)))), angle))
    fewest = min(n for n, _ in counts)
    ties = [a for n, a in counts if n == fewest]
    if avoid and len(ties) > 1:
        here = _inline_share(ties[0], avoid)
        if here > FILL_INLINE_SHARE:
            other = min(ties[1:], key=lambda a: _inline_share(a, avoid))
            if _inline_share(other, avoid) < here - 0.1:
                return other
    return ties[0]


def fill_segments(poly: Polygon, angle_deg: float, spacing: float, length: float,
                  start=None, travel_step: float = 2.5,
                  extend: float = 0.0, rng=None, jitter: float = 0.0,
                  ragged: float = 0.0, light: bool = False,
                  search: bool = True, frame=None, hold=None) -> list[list[tuple[float, float]]]:
    """Fill a polygon with rows at the given angle. Returns one or more thread segments.
    With `rng`: random needle placement (`jitter`) and row ends cut back at random by up to
    `ragged` mm, so the fill has a soft, uneven edge (foliage, fur, grass).
    With `frame` (a turning.Frame): the rows bend with the shape. The work is done in the
    frame (along and across its guide curve), `angle_deg` measured there, and every point is
    mapped back at the end."""
    if frame is not None:
        if start is not None:
            start = tuple(frame.fwd([start])[0])
        poly = frame.to_poly(poly)
    rot = affinity.rotate(poly, -angle_deg, origin=(0, 0))
    xs_fn = None
    if frame is not None and abs(angle_deg) < 1e-6 and rng is None:
        # rows along the guide: needle points a stitch apart as sewn, not along the guide
        def xs_fn(a, b, i, y):
            return frame.row_xs(a, b, i, y, length, STAGGER)
    held = None
    if hold is not None and extend:
        # `hold`: a prepared shape (in the design's own frame) where earlier stitching holds
        # the fabric; a row end is tested there after turning it back
        ca0, sa0 = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))

        def held(x, y):
            u, v = x * ca0 - y * sa0, x * sa0 + y * ca0          # undo the rotation
            if frame is not None:
                u, v = frame.back(np.array([[u, v]]))[0]
            return hold.contains(Point(float(u), float(v)))
    rows = _rows(rot, spacing, extend, held)
    if rng is not None and ragged > 0:
        rows = [(i, y, [(a + rng.uniform(0, ragged), b - rng.uniform(0, ragged))
                        for a, b in pairs if b - a > 2 * ragged + MIN_ROW_MM])
                for i, y, pairs in rows]
    sections = _sections(rows)
    if not sections:
        return []
    inside = prep(rot.buffer(INSIDE_TOL_MM + extend))
    ca, sa = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    cur = None
    if start is not None:   # rotate the start point into the working frame
        cur = (start[0] * ca + start[1] * sa, -start[0] * sa + start[1] * ca)

    def plan(first=None, limit=None):
        """Sew the sections nearest-first (from `first`, a (section, top, left) choice, when
        given). Returns (segments, cuts, travel) or None once cuts pass `limit`."""
        router = _Router(rot, inside, light)
        segments, seg, here, cuts, travel = [], [], cur, 0, 0.0
        todo = list(range(len(sections)))
        while todo:
            if first is not None and len(todo) == len(sections):
                _, s, top, left = (0.0, *first)
            else:
                # the next section is the one the thread reaches most cheaply: nearest by
                # way of open ground, never by a walk across finished rows if any other
                # can be reached unseen
                cum = (router.reach(here) if here is not None and router.any_filled
                       and not light else None)
                options = []
                for s in todo:
                    for top in (True, False):
                        for left in (True, False):
                            e = _entry(sections[s], top, left)
                            d = 0.0 if here is None else dist(here, e)
                            if cum is not None:
                                d = min(router.cost_at(cum, e) * router.cell, 1e9) + 0.01 * d
                            options.append((d, s, top, left))
                    if here is None:
                        break
                _, s, top, left = min(options)
            todo.remove(s)
            pts = _section_points(sections[s], top, left, length, rng, jitter, inside, xs_fn)
            if seg:
                walk = _travel(seg[-1], pts[0], inside, router, travel_step)
                if walk is None:
                    segments.append(seg)
                    seg = []
                    cuts += 1
                    if limit is not None and cuts >= limit:
                        return None
                else:
                    travel += sum(dist(a, b) for a, b in zip([seg[-1]] + walk, walk + [pts[0]]))
                    seg.extend(walk)
            seg.extend(pts)
            here = seg[-1]
            if todo:
                router.mark_filled(sections[s])
        segments.append(seg)
        return segments, cuts, travel

    found = plan()
    if search and found[1] and 1 < len(sections) <= PLAN_SECTIONS and rng is None:
        # The nearest-first order left cuts (a walk would have shown across finished rows):
        # try starting from other sections and corners (the farthest from where the
        # needle comes in first: sewing the far side of a hole first usually lets every
        # walk run over ground still to be filled, where the rows hide it), and keep the
        # order with the fewest cuts.
        firsts = [(s, top, left) for s in range(len(sections))
                  for top in (True, False) for left in (True, False)]
        if cur is not None:
            firsts.sort(key=lambda f: -dist(cur, _entry(sections[f[0]], f[1], f[2])))
        for first in firsts[:PLAN_TRIES]:
            alt = plan(first, limit=found[1])
            if alt is not None and (alt[1], alt[2]) < (found[1], found[2]):
                found = alt
            if not found[1]:
                break
    segments = found[0]
    # rotate back
    out = [[(x * ca - y * sa, x * sa + y * ca) for x, y in sg] for sg in segments if len(sg) > 1]
    if frame is not None:
        out = [frame.back_path(sg, length) for sg in out]
    return out


class Cut(list):
    """A piece of a top layer cut off from the piece before on purpose: the walk to it would
    lie across that layer's own finished rows. Sequencing may join it only where stitching
    of some other part, sewn later, hides the thread."""


def _append(segments: list, new: list, cover, router: _Router, step: float = 2.5,
            top: bool = False) -> None:
    """Add new segments after existing ones. Thread is carried across inside the shape (where
    it will be covered) whenever there is a way; otherwise a jump is left. With `top` (the
    top layer, nothing sewn over it) only the first piece is joined on: the layer itself
    split where a walk would lie across its own finished rows, so those stay cut."""
    for k, sg in enumerate(new):
        if len(sg) < 2:
            continue
        if segments and not (top and k):
            walk = _travel(segments[-1][-1], sg[0], cover, router, step)
            if walk is not None:
                segments[-1].extend(walk)
                segments[-1].extend(sg)
                continue
        segments.append(Cut(sg) if top and k else list(sg))


def edge_run(poly: Polygon, inset: float, rules: dict) -> list:
    """A run just inside the edge of a shape (around holes too). It anchors the edge so the
    fill's row ends make a clean outline."""
    out = []
    for part in polygons_of(poly.buffer(-inset)):
        for ring in [part.exterior, *part.interiors]:
            line = LineString(ring.coords)
            if line.length < 3.0:
                continue
            n = max(3, math.ceil(line.length / UNDERLAY_STITCH_MM))
            pts = [line.interpolate(line.length * k / n) for k in range(n + 1)]
            out.append([(p.x, p.y) for p in pts])
    return out


def _per_part(fn, obj: dict, *args) -> list | None:
    """A shape cut into pieces (an overlap trimmed out of it can leave a sliver beside it):
    sew each real piece and skip slivers. Returns None for a single polygon."""
    if obj["poly"].geom_type == "Polygon":
        return None
    out: list = []
    for part in polygons_of(obj["poly"]):
        if part.area >= 0.5:
            out += fn(dict(obj, poly=part), *args)
    return out


def underlay_angle(angle_deg: float, turn: float = 0.0) -> float:
    """Row angle of a fill's underlay: across the top rows, turned `turn` degrees off square
    (knits) toward whichever side lies further from the garment's up-and-down knit lines."""
    base = angle_deg + 90.0
    if not turn:
        return base
    off_upright = lambda a: abs(a % 180.0 - 90.0)      # 0 = rows run straight up and down
    return max((base + turn, base - turn), key=off_upright)


def stitch_fill(obj: dict, rules: dict, angle_deg: float) -> list:
    parts = _per_part(stitch_fill, obj, rules, angle_deg)
    if parts is not None:
        return parts
    poly = obj["poly"]
    extend = rules["pull_comp_mm"] * 0.5          # fill pulls in about half as much as satin
    cover = prep(poly.buffer(INSIDE_TOL_MM + extend))
    router = _Router(poly, cover)
    segments: list = []
    # A long, bending shape gets rows that bend with it (training session "Turning fills");
    # a shape given its own angle (a row of lettering, a texture) keeps it.
    frame = None
    across = False
    if obj.get("dirs"):
        # the user's own stitch-direction lines (Step 4): rows along the frame's normals
        frame = turning.frame_across(poly, obj["dirs"])
        across = frame is not None
    elif (rules.get("turning_fill", True) and obj.get("angle") is None
            and obj.get("text_row") is None and obj.get("seq") is None):
        frame = turning.frame_for(poly)
    entry = obj.get("entry")
    if rules.get("underlay"):
        inset = poly.buffer(-rules["underlay_inset_mm"])
        wide_enough = [p for p in polygons_of(inset)
                       if not p.buffer(-rules["underlay_min_width_mm"] / 2).is_empty]
        if wide_enough and rules.get("underlay_edge_run", True):
            runs = edge_run(poly, rules["underlay_inset_mm"], rules)
            if entry and runs:                  # begin the edge run nearest the start point
                runs.sort(key=lambda r: min(math.dist(p, entry) for p in r))
                r0 = runs[0][:-1]
                i = min(range(len(r0)), key=lambda k: math.dist(r0[k], entry))
                runs[0] = r0[i:] + r0[:i] + [r0[i]]
            _append(segments, runs, cover, router)
        if rules.get("underlay_spacing_mm"):
            turn = float(rules.get("underlay_turn_deg", 0.0))
            for part in wide_enough:
                start = segments[-1][-1] if segments else entry
                under = None
                if frame is not None:
                    # across the bent rows, as the straight underlay lies across straight ones
                    try:
                        under = fill_segments(part, (0.0 if across else 90.0) + turn,
                                              rules["underlay_spacing_mm"],
                                              rules["fill_stitch_mm"], start, frame=frame)
                    except Exception:   # noqa: BLE001 - fall back to straight underlay
                        under = None
                if under is None:
                    under = fill_segments(part, underlay_angle(angle_deg, turn),
                                          rules["underlay_spacing_mm"],
                                          rules["fill_stitch_mm"], start)
                _append(segments, under, cover, router)
    start = segments[-1][-1] if segments else entry
    hold = obj.get("_held")             # stitching sewn earlier, under this fill's edges
    if obj.get("exit") is not None:
        # the top rows finish near the end point: they start on the far side of the shape
        cx, cy = poly.centroid.x, poly.centroid.y
        ex, ey = obj["exit"]
        start = (2 * cx - ex, 2 * cy - ey)

    def rows_at(angle, search):
        return fill_segments(poly, angle, rules["fill_spacing_mm"] * ROW_SHARE,
                             rules["fill_stitch_mm"], start, extend=extend, search=search,
                             hold=hold)

    top = []
    if across:
        for search in (False, True):
            try:
                got = fill_segments(poly, 90.0, rules["fill_spacing_mm"] * ROW_SHARE,
                                    rules["fill_stitch_mm"], start, extend=extend,
                                    search=search, frame=frame, hold=hold)
            except Exception:   # noqa: BLE001 - keep one direction
                got = []
            if got and (not top or len(got) < len(top)):
                top = got
            if len(top) == 1:
                break
        if top:
            _append(segments, top, cover, router, top=True)
            if obj.get("edge") and segments:
                _outline(segments, poly, rules)
            return segments
        frame = None
    best_angle, top = angle_deg, rows_at(angle_deg, False)
    if 1 < len(top) <= ALT_MAX_CUTS + 1 and obj.get("angle") is None:
        # Cuts are left where the walk to the next section would show. Another row angle
        # can make fewer, simpler sections (rows level with a band of knocked-out text run
        # past the letters instead of breaking at every one): keep the angle with the
        # fewest cuts. (Not for a web of thin bars with dozens of cuts: no angle helps it.)
        # (neighbouring colors keep slightly different angles: level for one, a few
        # degrees off for the next, or the seam between two fills frays: training session
        # "Crisp fill edges")
        # (tried first, so a tie keeps it; plain level rows only when they cut less)
        tries = (0.0,) if obj.get("color", 0) % 2 == 0 else (180.0 - ALT_TILT_DEG, 0.0)
        for alt in tries + (180.0 - angle_deg,):
            if abs(alt - angle_deg) < 1.0:
                continue
            other = rows_at(alt, False)
            if other and len(other) < len(top):
                best_angle, top = alt, other
            if len(top) == 1:
                break
    if len(top) > 1:
        # still cuts: search other sewing orders at the best angle
        searched = rows_at(best_angle, True)
        if searched and len(searched) < len(top):
            top = searched
    if frame is not None:
        # rows along the guide: parallel offsets of it, evenly spaced on both sides of the bend
        def turned_rows(search):
            try:
                return fill_segments(poly, 0.0, rules["fill_spacing_mm"] * ROW_SHARE,
                                     rules["fill_stitch_mm"], start, extend=extend,
                                     search=search, frame=frame, hold=hold)
            except Exception:   # noqa: BLE001 - keep the straight rows
                return []
        turned = turned_rows(False)
        if len(turned) > 1:
            searched = turned_rows(True)
            if searched and len(searched) < len(turned):
                turned = searched
        if turned and len(turned) <= len(top):
            top = turned
    _append(segments, top, cover, router, top=True)
    if obj.get("edge") and segments:
        _outline(segments, poly, rules)
    return segments


EDGE_STITCH_MM = 1.8


def _outline(segments: list, poly: Polygon, rules: dict) -> None:
    """A bean run around a filled shape, sewn straight after its fill. The outer outline
    starts at the point nearest the fill's last stitch (the fill ends on the edge, so no
    travel shows); each hole's outline is its own thread."""
    first = True
    for part in polygons_of(poly.buffer(-0.15)):
        for ring in [part.exterior, *part.interiors]:
            line = LineString(ring.coords)
            if line.length < 2.0:
                continue
            coords = list(line.coords)[:-1]
            if first:                                   # begin where the fill left off
                last = segments[-1][-1]
                at = line.project(Point(last))
                head = list(substring(line, at, line.length).coords)
                tail = list(substring(line, 0.0, at).coords)
                coords = head[:-1] + tail
            loop = LineString(coords + [coords[0]])
            pts = bean(run_points(loop, dict(rules, run_stitch_mm=EDGE_STITCH_MM)))
            if first and dist(segments[-1][-1], pts[0]) <= 1.0:
                segments[-1].extend(pts)
            else:
                segments.append(pts)
            first = False


TEXTURE = {"jitter": 0.25, "ragged": 0.6, "length": 4.0, "second_turn": 40.0}


def stitch_texture(obj: dict, rules: dict) -> list:
    """Foliage and other soft masses (deep-dive rule 17, Erich Campbell's tree recipe): two
    half-density layers at different angles, the top one with random needle placement
    (25 %), 4 mm stitches, and a jagged edge (row ends cut back at random by up to 0.6 mm)
    instead of a hard, single-angle silhouette. A light hidden underlay holds it flat."""
    parts = _per_part(stitch_texture, obj, rules)
    if parts is not None:
        return parts
    poly = obj["poly"]
    seed = int(abs(poly.centroid.x * 1000 + poly.centroid.y * 37)) % (2 ** 31)
    rng = np.random.default_rng(seed)
    angle = obj.get("angle", 70.0)
    # As dark as the drawing was, but never more than about half density: foliage that
    # covers the fabric completely sews as a hard, heavy blob (Campbell builds trees from
    # half-density layers so the fabric shows through). A light drawing gets an even more
    # open layer. "solid" textures (fur, a texture the user asked for) may use both layers.
    ink = float(min(obj.get("max_ink", 0.55), max(0.2, obj.get("ink", 1.0))))
    solid = rules["fill_spacing_mm"] * ROW_SHARE          # row gap of a solid fill
    spacing = solid * 2.5 if ink >= 0.6 else min(2.5, solid / ink)
    turns = (0.0, TEXTURE["second_turn"]) if ink >= 0.6 else (0.0,)
    cover = prep(poly.buffer(INSIDE_TOL_MM))
    light = ink < 0.6
    router = _Router(poly, cover, light)
    segments: list = []
    if rules.get("underlay") and ink >= 0.6:
        inner = poly.buffer(-0.8)
        for part in polygons_of(inner):
            if part.area > 4.0:
                start = segments[-1][-1] if segments else None
                _append(segments, fill_segments(part, angle + 90.0, 3.5, 4.0, start), cover, router)
    # Foliage is built from clumps, each facing a slightly different way (Jesse Elliott's
    # "random tatami clumps, mostly vertical"), not one even hatch across the whole tree.
    for clump in _clumps(poly, rng):
        tilt = rng.uniform(-22.0, 22.0)
        for k, turn in enumerate(turns):
            start = segments[-1][-1] if segments else None
            layer = fill_segments(clump, angle + tilt + turn, spacing, TEXTURE["length"], start,
                                  rng=rng, jitter=TEXTURE["jitter"] if (k or len(turns) == 1) else 0.1,
                                  ragged=TEXTURE["ragged"], light=light)
            _append(segments, layer, cover, router)
    return segments


def _clumps(poly: Polygon, rng, size: float = 10.0) -> list:
    """Split a mass into clumps about `size` mm across (Voronoi cells around scattered
    points), overlapping a little so no gaps show between them."""
    minx, miny, maxx, maxy = poly.bounds
    n = int(max(1, min(40, poly.area / (size * size))))
    if n <= 1:
        return [poly]
    pts = []
    tries = 0
    while len(pts) < n and tries < 50 * n:
        tries += 1
        x, y = rng.uniform(minx, maxx), rng.uniform(miny, maxy)
        if poly.contains(Point(x, y)):
            pts.append(Point(x, y))
    if len(pts) <= 1:
        return [poly]
    cells = voronoi_diagram(MultiPoint(pts), envelope=poly.envelope.buffer(1.0))
    out = []
    for cell in cells.geoms:
        piece = cell.buffer(0.3).intersection(poly)
        out.extend(q for q in polygons_of(piece) if q.area > 1.0)
    # sew the clumps bottom to top, left to right, so the thread works across the tree
    out.sort(key=lambda q: (-round(q.centroid.y / size), q.centroid.x))
    return out or [poly]


def _ground_of(objects: list):
    geoms = []
    for o in objects:
        if o["kind"] == "fill":
            geoms.append(o["poly"])
        elif o["kind"] == "satin":
            geoms.append(o["outline"])
        else:
            geoms.append(o["line"].buffer(0.8))
    return unary_union(geoms) if geoms else None


KNOCKDOWN_CLOSE_MM = 1.0    # gaps this much wider than the offset are bridged: letters merge
RAISE_MIN_MM = 6.0          # letters at least this tall can be left raised in the pile


def knockdown_area(objects: list, rules: dict):
    """The ground the flattening layer covers: the design grown by the offset (gaps between
    letters bridged, so it is one calm shape), or a box or oval round it."""
    ground = _ground_of(objects)
    if ground is None or ground.is_empty:
        return None
    off = float(rules.get("knockdown_offset_mm", 3.0))
    shape = rules.get("knockdown_shape", "outline")
    if shape in ("box", "oval"):
        x0, y0, x1, y1 = ground.bounds
        if shape == "box":
            area = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(off, join_style=2)
        else:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            # an oval through the box's corners, then the offset
            area = affinity.scale(Point(cx, cy).buffer(1.0, 64), (x1 - x0) / 2 * 1.42,
                                  (y1 - y0) / 2 * 1.42).buffer(off)
    else:
        area = ground.buffer(off + KNOCKDOWN_CLOSE_MM).buffer(-KNOCKDOWN_CLOSE_MM)
    if rules.get("knockdown_raise_letters"):
        # Letters left raised: the pile is pressed flat round them, so they stand up in it
        # (the "embossed" towel look). Only letters big enough to read in pile.
        letters = [o for o in objects if o.get("seq") is not None or o.get("text_row") is not None]
        lg = _ground_of(letters)
        if lg is not None and not lg.is_empty:
            tall = [p for p in polygons_of(lg.buffer(0.3).buffer(-0.3))
                    if (p.bounds[3] - p.bounds[1]) >= RAISE_MIN_MM]
            if tall:
                area = area.difference(unary_union(tall).buffer(0.5))
    return area.simplify(0.4)


def knockdown(objects: list, rules: dict) -> dict | None:
    """For towels and other deep pile: a very open layer of stitches under the whole design,
    sewn first in thread that matches the fabric, to flatten the loops so the design doesn't
    sink into them. One layer at 45 degrees; deep pile gets a second, crossing layer."""
    area = knockdown_area(objects, rules)
    if area is None or area.is_empty:
        return None
    segments: list = []
    deep = int(rules.get("knockdown_layers", 1)) >= 2
    spacing = rules.get("knockdown_deep_spacing_mm", 1.2) if deep else rules.get("knockdown_spacing_mm", 1.8)
    length = rules.get("knockdown_stitch_mm", 4.0)
    angles = (45.0, 135.0) if deep else (45.0,)
    for part in polygons_of(area):
        if part.area < 4.0:
            continue
        cover = prep(part.buffer(INSIDE_TOL_MM))
        router = _Router(part, cover)
        for angle in angles:
            start = segments[-1][-1] if segments else None
            _append(segments, fill_segments(part, angle, spacing, length, start), cover, router)
        _append(segments, edge_run(part, 0.3, rules), cover, router)
    if not segments:
        return None
    return {"kind": "knockdown", "color": -1, "segments": segments, "reversible": False,
            "area_mm2": float(area.area)}


def basting(objects: list, rules: dict, inside=None) -> dict | None:
    """A basting line: one long running stitch round the design (or a box), sewn first and
    pulled out afterwards. It stays outside the flattening layer. No lock stitches."""
    mode = rules.get("baste", "off")
    if mode not in ("outline", "box") or rules.get("no_baste"):
        return None
    ground = _ground_of(objects)
    if ground is None or ground.is_empty:
        return None
    if inside is not None and not inside.is_empty:
        ground = ground.union(inside)
    gap = float(rules.get("baste_gap_mm", 2.5))
    if mode == "box":
        x0, y0, x1, y1 = ground.bounds
        ring = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(gap, join_style=2)
    else:
        # round the whole design as one smooth loop (gaps closed, no holes)
        ring = ground.buffer(gap + 4.0).buffer(-4.0)
        ring = max(polygons_of(ring), key=lambda p: p.area) if not ring.is_empty else ring
        ring = Polygon(ring.exterior).simplify(0.5)
    if ring.is_empty:
        return None
    line = LineString(ring.exterior.coords)
    step = float(rules.get("baste_stitch_mm", 5.0))
    n = max(4, math.ceil(line.length / step))
    pts = [line.interpolate(line.length * k / n) for k in range(n + 1)]
    return {"kind": "baste", "color": -2, "segments": [[(p.x, p.y) for p in pts]],
            "reversible": False, "area_mm2": 0.0}


def own_settings(obj: dict, rules: dict) -> tuple[dict, dict]:
    """A part's own density, underlay, pull compensation and split length ("Show more"),
    as the object and rules to sew it with. Parts without them are sewn as decided."""
    c = obj.get("custom")
    if not c:
        return obj, rules
    r, o = dict(rules), dict(obj)
    if obj["kind"] == "satin":
        if c.get("spacing") is not None:
            o["spacing_mm"] = c["spacing"]
        if c.get("pull") is not None:
            o["grow_mm"] = c["pull"]
        if c.get("underlay") in ("none", "center", "edge", "edge_zigzag", "zigzag"):
            o["underlay"] = c["underlay"]
        if c.get("split") is not None:
            r["satin_max_mm"] = c["split"]
    elif obj["kind"] == "fill":
        if c.get("spacing") is not None:
            r["fill_spacing_mm"] = c["spacing"]
            o["spacing_scale"] = 1.0
        if c.get("pull") is not None:
            r["pull_comp_mm"] = c["pull"]
        u = c.get("underlay")
        if u == "none":
            r["underlay"] = False
        elif u == "edge":
            r["underlay_spacing_mm"] = 0
        elif u in ("fill", "center"):
            r["underlay_edge_run"] = False
    return o, r


def _toward_ends(obj: dict) -> dict:
    """A part with a start (or end) point of its own begins there: a line runs from its end
    nearer the start (a closed line from the point nearest it), a satin column from its
    nearer end, a fill's first stitches near it."""
    entry, exit_ = obj.get("entry"), obj.get("exit")
    if not entry and not exit_:
        return obj
    o = dict(obj)
    if obj["kind"] == "run" and not obj.get("route"):
        line = obj["line"]
        coords = list(line.coords)
        if coords[0] == coords[-1] and entry:          # a closed line: start nearest it
            ring = coords[:-1]
            i = min(range(len(ring)), key=lambda k: math.dist(ring[k], entry))
            ring = ring[i:] + ring[:i]
            o["line"] = LineString(ring + [ring[0]])
        else:
            a, b = coords[0], coords[-1]
            flip = (math.dist(b, entry) < math.dist(a, entry)) if entry else \
                (math.dist(a, exit_) < math.dist(b, exit_))
            if flip:
                o["line"] = LineString(coords[::-1])
    elif obj["kind"] == "satin":
        c = np.asarray(obj["center"])
        flip = (math.dist(c[-1], entry) < math.dist(c[0], entry)) if entry else \
            (math.dist(c[0], exit_) < math.dist(c[-1], exit_))
        if flip:
            o = reverse_satin(o)
    return o


ONE_CRUST_SHARE = 0.8      # a part this much on top of earlier solid stitching: no underlay


def _held_by_earlier(objects: list, order: list, shapes: dict | None = None):
    """For each color, a prepared shape of the solid stitching sewn before it (fills and
    satins of earlier colors), taken in by HELD_DEPTH_MM: where that lies under an edge, the
    edge is held and needs no pull compensation. `shapes`, if given, gets the same shapes
    unprepared (to measure how much of a part lies on them)."""
    rank = {c: i for i, c in enumerate(order or [])}
    out = {}
    for c in {o["color"] for o in objects}:
        if c not in rank:
            continue
        earlier = [o["poly"] if o["kind"] == "fill" else o["outline"] for o in objects
                   if o["kind"] in ("fill", "satin") and rank.get(o["color"], 1e9) < rank[c]
                   and not o.get("texture")]
        if earlier:
            g = unary_union(earlier).buffer(-HELD_DEPTH_MM)
            out[c] = prep(g) if not g.is_empty else None
            if shapes is not None and not g.is_empty:
                shapes[c] = g
    return out


def _on_top_share(obj: dict, ground) -> float:
    """How much of a satin or fill lies on solid stitching sewn before it (0-1)."""
    if ground is None:
        return 0.0
    area = obj["poly"] if obj["kind"] == "fill" else obj.get("outline")
    if area is None or area.is_empty or area.area <= 0:
        return 0.0
    try:
        return float(area.intersection(ground).area / area.area)
    except Exception:   # noqa: BLE001 - odd geometry: treat as on fabric
        return 0.0


def run(classified: dict, rules: dict, debug_dir: Path | None = None) -> dict:
    stitched = []
    on_fills = satins_on_fills(classified["objects"], classified.get("order"))
    ground: dict = {}
    held = _held_by_earlier(classified["objects"], classified.get("order"), ground) \
        if rules.get("comp_per_side", True) else {}
    for src, obj in enumerate(classified["objects"]):
        if obj.get("applique"):
            continue                # fabric, not stitches: its steps are added by applique.py
        if held.get(obj["color"]) is not None and obj["kind"] in ("fill", "satin"):
            obj = dict(obj, _held=held[obj["color"]])
        # "One crust" (Embroidery Legacy aGCOgiOB8Io 6:00-6:31: a second layer gets no
        # underlay, the layer under it is its support; GrBqFr0Rh7s 10:24): a satin or fill
        # lying almost wholly on solid stitching sewn before it is sewn without underlay.
        # (A satin wider than the zigzag-underlay width keeps a centre run to hold its long
        # stitches in place: our own caution.) The user's own underlay choice still wins.
        on_top = (obj["kind"] in ("fill", "satin") and not obj.get("applique")
                  and _on_top_share(obj, ground.get(obj["color"])) >= ONE_CRUST_SHARE)
        if on_top and obj["kind"] == "satin" and obj.get("underlay") is None:
            wide = 2 * float(np.median(obj["half"])) >= rules["satin_zigzag_mm"]
            obj = dict(obj, underlay="center" if wide else "none")
        obj, orules = own_settings(obj, rules)
        if on_top and obj["kind"] == "fill" and (obj.get("custom") or {}).get("underlay") in (None, "auto"):
            orules = dict(orules, underlay=False)
        obj = _toward_ends(obj)
        alt = None
        if obj["kind"] == "run" and obj.get("route"):
            # line art: one thread out along every branch and back over the same holes
            widths = obj.get("satin_w")
            pts = route_points(obj["route"], run_points,
                               dict(rules, run_stitch_mm=obj.get("stitch_mm") or rules.get("line_stitch_mm", 2.0)),
                               bean if obj.get("bold") else None,
                               _outline_satin(obj["route"], widths, rules, bool(obj.get("solid_parts")))
                               if widths else None)
            segments = [pts] if len(pts) > 1 else []
            if widths:
                # the ground each line really covers: its own satin, or a thread's width for
                # a line left as running stitch (travel may only hide under real coverage)
                shape = unary_union([LineString(seg).buffer(max(0.2, w / 2.0))
                                     for seg, w in zip(obj["route"], widths) if len(seg) >= 2])
            else:
                shape = obj["line"].buffer(0.4)
        elif obj["kind"] == "run":
            step = obj.get("stitch_mm") or (rules["bean_stitch_mm"] if obj["bean"] else None)
            pts = run_points(obj["line"], dict(orules, run_stitch_mm=step) if step else orules)
            if obj["bean"]:
                pts = bean(pts)
            segments = [pts] if len(pts) > 1 else []
            shape = obj["line"].buffer(0.4)          # the ground the thread itself covers
        elif obj["kind"] == "satin":
            segments = stitch_satin(obj, orules)
            shape = obj["outline"]
            if obj.get("seq") is None and not obj.get("block") and segments and not obj.get("entry"):
                # the same column sewn from its other end, so the sewing order can enter
                # it from whichever end is nearer (letters of a traced word joined, not cut)
                alt = stitch_satin(reverse_satin(obj), orules)
            if obj.get("block") and segments:
                # a small block starts and ends at the middle of its two ends (the extra half
                # stitch lies along the end stitch, unseen): the hop to the next window in a
                # column is then a short straight drop through the wall, not a diagonal
                c = np.asarray(obj["center"], float)
                segments = [[tuple(c[0])] + list(segments[0]) + [tuple(c[-1])]] + segments[1:]
        elif obj.get("texture"):
            segments = stitch_texture(obj, orules)
            shape = obj["poly"]
        elif obj.get("pattern") in ("contour", "spiral"):
            from .contour import stitch_contour
            segments = stitch_contour(obj, orules, FILL_ANGLES[obj["color"] % 2])
            shape = obj["poly"]
        else:
            # neighbouring colors get crossing angles so they don't all pull the same way;
            # a row of lettering shares one angle so the letters look alike
            angle = obj.get("angle")
            if angle is None:
                angle = best_fill_angle(obj["poly"], FILL_ANGLES[obj["color"] % 2],
                                        orules["fill_spacing_mm"], on_fills.get(src))
            shape = obj["poly"]
            frules = dict(orules, fill_spacing_mm=orules["fill_spacing_mm"]
                          * obj.get("spacing_scale", 1.0))
            rounded = round_fill_points(obj["poly"]) \
                if obj.get("seq") is None and obj.get("text_row") is None else obj["poly"]
            segments = stitch_fill(dict(obj, poly=rounded), frules, angle)
            if rounded is not obj["poly"]:
                # (a rounded point must not cost a trim: where the thread travelled
                # through the point to reach another part, keep the point)
                plain = stitch_fill(obj, frules, angle)
                if len(plain) < len(segments):
                    segments = plain
        if segments:
            stitched.append({"kind": obj["kind"], "color": obj["color"], "segments": segments,
                             "reversible": (obj["kind"] == "run" or bool(obj.get("block")))
                                           and obj.get("seq") is None
                                           and not (obj.get("entry") or obj.get("exit")),
                             "src": src, "sew_first": bool(obj.get("sew_first")),
                             "stop": obj.get("stop"),
                             "shape": shape, "area_mm2": obj.get("area_mm2", 0.0),
                             "seq": obj.get("seq"), "punct": obj.get("punct", False),
                             "text_h": obj.get("text_h"), "open_mm": obj.get("open_mm"),
                             "sew_last": bool(obj.get("sew_last")),
                             # small solid parts (windows, panels): the gaps between them
                             # are part of the design, so no thread may bridge them
                             "text_row": obj.get("text_row"),
                             "web": obj.get("web"),
                             "alt": alt,
                             "block": bool(obj.get("block")) or (
                                 obj["kind"] == "fill" and not obj.get("texture")
                                 and obj.get("text_row") is None and obj.get("seq") is None
                                 and obj.get("area_mm2", 99.0) < SMALL_PART_MM2),
                             # a line a thread or two wide hides nothing sewn under it
                             "thin": obj["kind"] == "run" and not obj.get("satin_w")})
    if rules.get("knockdown") and stitched:
        base = knockdown(classified["objects"], rules)
        if base:
            stitched.insert(0, base)
    if stitched and rules.get("baste", "off") != "off":
        flat = knockdown_area(classified["objects"], rules) if rules.get("knockdown") else None
        held = basting(classified["objects"], rules, flat)
        if held:
            stitched.insert(0, held)

    if debug_dir is not None and stitched:
        allpts = np.array([p for o in stitched for sg in o["segments"] for p in sg])
        bounds = (allpts[:, 0].min(), allpts[:, 1].min(), allpts[:, 0].max(), allpts[:, 1].max())
        img, to_px = canvas_for(bounds, 12.0, color=(255, 255, 255))
        colors = {"fill": (200, 90, 30), "satin": (160, 60, 160), "run": (30, 30, 200),
                  "knockdown": (170, 170, 170), "baste": (90, 160, 90)}
        for o in stitched:
            for sg in o["segments"]:
                px = to_px(sg).astype(np.int32)
                cv2.polylines(img, [px], False, colors[o["kind"]], 1, cv2.LINE_AA)
                for x, y in px:
                    cv2.circle(img, (int(x), int(y)), 1, (0, 0, 0), -1)
        save_debug(debug_dir, "07_stitch.png", img)

    return {"objects": stitched}
