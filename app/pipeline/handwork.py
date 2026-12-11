"""Hand tools from roadmap Step 4: curved pen points, trimming what lies under a part the
user placed, and changing single stitches.

Training 12-11 "Step 4 drawing and arranging" (16 tutorial transcripts: Hatch, Embrilliance,
OML, Embroidery Legacy, BERNINA, and the Wilcom, Hatch and BERNINA help pages). The rules:

Drawing with points
- A point is a corner or a curve point (Wilcom and Hatch: left click and right click). The
  curve passes THROUGH its curve points; corners are hard breaks. Corner, curve, corner is
  an arc.
- Fewest points: one where the outline changes its turning direction, one more at the
  widest part of a turn.

What lies under a part placed on top
- Leave about 1.0 mm of the lower part under the top one (BERNINA's default is 0.039 in;
  John Deer: half of a 2 mm border; none gaps, all of it pokes out). More on stretchy
  fabric, never more than half the top part's width.
- Narrow parts on top cut nothing. Lettering is never cut and cuts nothing. Leftovers too
  small to sew are dropped.

Single stitches
- Move, delete or add one needle point. A stitch shorter than 0.3 mm or longer than 12.1 mm
  is refused (0.5 mm and 7 mm are the comfortable limits; 12.1 mm is where a machine jumps
  instead of sewing).
- The change belongs to the stitches, not the part: if the part is made again differently,
  the change is lost, and the user is told so (Wilcom and BERNINA say the same).
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .common import polygons_of

CURVE_STEP_MM = 0.3         # spacing of the points along a drawn curve
UNDER_MM = 1.0              # how much of the lower part stays under a part placed on top
UNDER_MAX_MM = 1.5          # ...on stretchy fabric (2.5 x its pull allowance), at the most
CUTTER_MIN_MM = 1.5         # a top part narrower than this cuts nothing
CUTTER_SATIN_MM = 4.0       # satin on a fill is normal: only wide satin has the fill cut away
LEFTOVER_MM2 = 2.0          # leftovers smaller than this are dropped
STITCH_MIN_MM = 0.3         # no stitch shorter than this (a hard floor; 0.5 is comfortable)
STITCH_MAX_MM = 12.1        # no stitch longer than this: the machine would jump
STITCH_FIND_MM = 0.05       # a changed stitch is found again this close to where it was


# ───────────────────────────── curves through the pen's points ─────────────────────────────

def _arc(a, b, c, step: float) -> list:
    """The circle's arc from a through b to c (corner, curve, corner)."""
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    chord = math.hypot(cx - ax, cy - ay)
    if abs(d) < 1e-6 * max(1.0, chord * chord):
        return [tuple(a), tuple(b), tuple(c)]          # in a straight line
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay)
          + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx)
          + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    if r > 50.0 * max(chord, 1e-6):
        return [tuple(a), tuple(b), tuple(c)]          # nearly straight
    t0 = math.atan2(ay - uy, ax - ux)
    t1 = math.atan2(by - uy, bx - ux)
    t2 = math.atan2(cy - uy, cx - ux)
    ccw = ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 0

    def sweep(frm, to):
        s = (to - frm) % (2 * math.pi)
        return s if ccw else s - 2 * math.pi
    total = sweep(t0, t1) + sweep(t1, t2)
    n = max(2, int(math.ceil(abs(total) * r / step)))
    mid = [(ux + r * math.cos(t0 + total * k / n), uy + r * math.sin(t0 + total * k / n))
           for k in range(1, n)]
    return [(float(ax), float(ay)), *mid, (float(cx), float(cy))]     # (the ends, exactly)


def _span(p0, p1, p2, p3, step: float) -> list:
    """One span (p1 to p2) of a centripetal Catmull-Rom curve, without its last point."""
    def knot(t, a, b):
        return t + max(1e-6, math.sqrt(math.hypot(b[0] - a[0], b[1] - a[1])))
    t0 = 0.0
    t1 = knot(t0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)
    n = max(1, int(math.ceil(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * 1.2 / step)))
    P = [np.asarray(p, float) for p in (p0, p1, p2, p3)]
    out = []
    for k in range(n):
        t = t1 + (t2 - t1) * k / n
        a1 = (t1 - t) / (t1 - t0) * P[0] + (t - t0) / (t1 - t0) * P[1]
        a2 = (t2 - t) / (t2 - t1) * P[1] + (t - t1) / (t2 - t1) * P[2]
        a3 = (t3 - t) / (t3 - t2) * P[2] + (t - t2) / (t3 - t2) * P[3]
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        c = (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2
        out.append((float(c[0]), float(c[1])))
    return out


def _through(q: list, step: float) -> list:
    """A smooth open curve through the points q (its ends are corners)."""
    if len(q) < 3:
        return [tuple(p) for p in q]
    if len(q) == 3:
        return _arc(q[0], q[1], q[2], step)
    first = (2 * q[0][0] - q[1][0], 2 * q[0][1] - q[1][1])
    last = (2 * q[-1][0] - q[-2][0], 2 * q[-1][1] - q[-2][1])
    ext = [first, *q, last]
    out = []
    for i in range(1, len(ext) - 2):
        out += _span(ext[i - 1], ext[i], ext[i + 1], ext[i + 2], step)
    out.append(tuple(q[-1]))
    return out


def curved(pts: list, curves: list | None, closed: bool, step: float = CURVE_STEP_MM) -> list:
    """The pen's points as a path: straight between corners, a smooth curve through the
    curve points. `curves` says which points are curve points. A closed path is returned
    without its first point repeated."""
    n = len(pts)
    flags = [bool(c) for c in (curves or [])][:n]
    flags += [False] * (n - len(flags))
    if n < 3 or not any(flags):
        return [tuple(p) for p in pts]
    pts = [tuple(map(float, p)) for p in pts]
    if closed:
        corners = [i for i in range(n) if not flags[i]]
        if not corners:                                  # a smooth loop
            out = []
            for i in range(n):
                out += _span(pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n], step)
            return out
        idx = [(corners[0] + k) % n for k in range(n + 1)]
    else:
        idx = list(range(n))
    out, run = [], [idx[0]]
    for pos, j in enumerate(idx[1:], start=1):
        run.append(j)
        if not flags[j] or pos == len(idx) - 1:
            piece = _through([pts[k] for k in run], step)
            out += piece if not out else piece[1:]
            run = [j]
    if closed:
        out = out[:-1]
    return out


# ───────────────────────────── what lies under a placed part ─────────────────────────────

def _shape(o: dict):
    if o["kind"] == "fill":
        return o["poly"]
    if o["kind"] == "satin":
        return o["outline"]
    return None


def _is_letter(o: dict) -> bool:
    return o.get("seq") is not None or o.get("text_row") is not None


def trim_under(objects: list, order: list, rules: dict) -> list:
    """Cut filled parts away where a part the user drew or moved now lies on them, so two
    layers of stitching don't pile up. See the rules at the top of this file."""
    rank = {c: i for i, c in enumerate(order)}
    keep_mm = min(UNDER_MAX_MM, max(UNDER_MM, 2.5 * rules.get("pull_comp_mm", 0.35)))
    out = list(objects)
    for top in [o for o in objects if o.get("placed") or o.get("drawn")]:
        if top["kind"] == "run" or _is_letter(top):
            continue
        ts = _shape(top)
        if ts is None or ts.is_empty:
            continue
        width = float(top.get("width_mm") or 0.0) if top["kind"] == "satin" \
            else 2.0 * ts.area / ts.length
        if width < (CUTTER_SATIN_MM if top["kind"] == "satin" else CUTTER_MIN_MM):
            continue
        new = []
        for o in out:
            if (o is top or o["kind"] != "fill" or o.get("texture") or _is_letter(o)
                    or not o["poly"].intersects(ts)):
                new.append(o)
                continue
            if o.get("placed") or o.get("drawn"):
                # two placed parts: the one placed later lies on top
                if objects.index(o) > objects.index(top):
                    new.append(o)
                    continue
            below = rank.get(o["color"], 0) <= rank.get(top["color"], 0)
            # sewn before the top part: keep a strip of it underneath. Sewn after it: it
            # stops at the top part's edge, like any two neighbours.
            hole = ts.buffer(-min(keep_mm, width / 2.0)) if below else ts
            if hole.is_empty or o["poly"].intersection(hole).area < LEFTOVER_MM2:
                new.append(o)
                continue
            left = [p for p in polygons_of(o["poly"].difference(hole).buffer(0))
                    if p.area >= LEFTOVER_MM2 and not p.buffer(-0.5).is_empty]
            for p in left:
                piece = dict(o, poly=p, area_mm2=float(p.area))
                for key in ("entry", "exit"):
                    if piece.get(key) is not None and p.distance(Point(piece[key])) > 0.5:
                        piece.pop(key)
                new.append(piece)
        out = new
    return out


# ───────────────────────────── single stitches ─────────────────────────────

def _len(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


LOST = ("A stitch you changed by hand is gone, because its part was changed afterwards. "
        "Single stitches are best done last.")


def stitch_edits(plan: dict, edits: list, ref: float) -> tuple[int, list]:
    """Apply the user's single-stitch changes to the finished stitches. Returns how many
    took effect, and a note for each one that couldn't be done. Each change says where the
    needle point was ("from", as fractions of the design size) and what to do with it:
    move it ("to"), take it out ("del"), or add a new point after it ("add")."""
    todo = [(i, e) for i, e in enumerate(edits or []) if isinstance(e, dict) and e.get("type") == "stitch"]
    if not todo:
        return 0, []
    for blk in plan["blocks"]:               # (lists of points we can change in place)
        blk["segments"] = [[(float(q[0]), float(q[1])) for q in sg] for sg in blk["segments"]]
    segs = [sg for blk in plan["blocks"] for sg in blk["segments"]]
    arrays = [np.asarray(sg, float).reshape(-1, 2) for sg in segs]
    applied, notes = 0, []
    for index, e in todo:
        try:
            src = np.array([float(e["from"][0]) * ref, float(e["from"][1]) * ref])
            best = None
            for si, a in enumerate(arrays):
                if not len(a):
                    continue
                d = np.hypot(a[:, 0] - src[0], a[:, 1] - src[1])
                k = int(np.argmin(d))
                if d[k] <= STITCH_FIND_MM and (best is None or d[k] < best[0]):
                    best = (float(d[k]), si, k)
            if best is None:
                notes.append({"index": index, "text": LOST})
                continue
            _, si, k = best
            sg = segs[si]
            prev = sg[k - 1] if k > 0 else None
            nxt = sg[k + 1] if k + 1 < len(sg) else None
            if e.get("del"):
                if len(sg) <= 2:
                    notes.append({"index": index, "text": "That is one of the last two stitches of its thread, so it stays."})
                    continue
                if prev is not None and nxt is not None and _len(prev, nxt) > STITCH_MAX_MM:
                    notes.append({"index": index, "text": "Taking that stitch out would leave one too long for the machine to sew."})
                    continue
                del sg[k]
            else:
                add = e.get("add") is not None
                new = e["add"] if add else e["to"]
                p = (float(new[0]) * ref, float(new[1]) * ref)
                near = [sg[k], nxt] if add else [prev, nxt]
                lengths = [_len(p, q) for q in near if q is not None]
                if any(v > STITCH_MAX_MM for v in lengths):
                    notes.append({"index": index, "text": "That would make a stitch too long for the machine to sew (over 12 mm)."})
                    continue
                if any(v < STITCH_MIN_MM for v in lengths):
                    notes.append({"index": index, "text": "That would make a stitch too short (under 0.3 mm): the thread could break there."})
                    continue
                if add:
                    sg.insert(k + 1, p)
                else:
                    sg[k] = p
            arrays[si] = np.asarray(sg, float).reshape(-1, 2)
            applied += 1
        except (KeyError, ValueError, TypeError, IndexError):
            continue
    if applied:
        pts = [p for sg in segs for p in sg]
        plan["stitch_count"] = len(pts)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        plan["bounds"] = (min(xs), min(ys), max(xs), max(ys))
    return applied, notes
