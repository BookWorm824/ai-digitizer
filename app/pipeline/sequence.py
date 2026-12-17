"""Stage 8 — Sequence.

Put the stitched objects into sewing order and turn them into the final thread plan:

  * one block per color, big background areas first, small details and thin outlines last
  * inside a color: fills, then satin columns, then lines, always going to the nearest
    object next (lines may be sewn from either end)
  * hats ("cap mode"): work from the centre of the design outward, starting at the bottom,
    because that pushes the cap fabric evenly to the sides
  * towels: the flattening (knockdown) layer is its own block, sewn before everything
  * short hops are sewn straight through, but only where the connecting thread will be
    hidden: over this color's own stitches or under a color sewn later. A hop across open
    ground (a cut-out letter, say) gets a trim instead, as does any hop longer than
    `trim_jump_mm`
  * enforce the shortest and longest allowed stitch, and lock the thread with tiny tie
    stitches wherever it starts or ends so it can't unravel
"""

from __future__ import annotations

import heapq
import math
from pathlib import Path

import cv2
import numpy as np
from skimage.graph import route_through_array

from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

from .common import dist
from .stitch import Cut

ALWAYS_JOIN_MM = 1.0       # a hop this short is no more visible than an ordinary stitch
BLOCK_OPEN_MM = 0.4        # ... but beside small blocks only this much: the gap is the design
OTHER_COLOR_MARGIN_MM = 0.3  # thread under another color stays this far inside its edges
THIN_COVER_TRIM_MM = 0.25  # a thin line's shape (line + 0.4 mm) less this is what it hides
COVER_PAD_MM = 0.15        # stitching hides thread this far past its own edge (thread spread)
ROUTE_MAX_MM = 30.0        # hidden travel is looked for on hops up to this long
ROUTE_PAD_MM = 6.0         # ...within this much room around the straight line
LETTER_OPEN_SHARE = 0.18   # a letter connector's open part is at most this share of its height
ROUTE_CELL_MM = 0.3        # grid used to find it
ROUTE_OPEN_MM = 1.5        # at most this much of it may lie on open ground: the connector
                           # between two satin letters at their closest points (digitizing
                           # software trims above 2 mm). Only lettering gets this much.
KIND_ORDER = ("fill", "satin", "run")
CAP_BAND_MM = 20.0


class _NewLetter(list):
    """The first stretch of thread of a letter. The hop to it is sewn through only where it
    is hidden: even a short visible hop joins two letters (a period becomes a comma)."""


def _clean_segment(pts: list, min_len: float, max_len: float) -> list:
    """Drop stitches shorter than min_len, split stitches longer than max_len."""
    if len(pts) < 2:
        return []
    kept = [pts[0]]
    for p in pts[1:-1]:
        if dist(p, kept[-1]) >= min_len:
            kept.append(p)
    last = pts[-1]
    if dist(last, kept[-1]) >= min_len or len(kept) == 1:
        kept.append(last)
    else:
        kept[-1] = last            # keep the true end point rather than a too-short stitch
        while len(kept) > 2 and dist(kept[-1], kept[-2]) < min_len:
            del kept[-2]           # ...and don't let that move create a short one before it
    if len(kept) < 2 or dist(kept[0], kept[-1]) < 1e-9 and len(kept) == 2:
        return []
    out = [kept[0]]
    for p in kept[1:]:
        a = out[-1]
        d = dist(a, p)
        if d > max_len:
            n = math.ceil(d / max_len)
            out.extend((a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n)
                       for k in range(1, n))
        out.append(p)
    return out


SMALL_TIE_WIDTH_MM = 1.5    # parts narrower than this get the small tie (training 12-10)
SMALL_TIE_TEXT_MM = 5.0     # ... and letters shorter than this


TIE_BACK_POINTS = 8         # a tie-off may go back over at most this many needle points
TIE_BACK_MM = 2.0           # ... beyond the first, only to points this close to the end
TIE_LOOK_MM = 1.0           # it goes where most of the part lies within this reach


def _tie_off_point(pts: list, shape) -> int:
    """Where the thread ties off: the last needle point, or a little way back along the
    path where more of the part surrounds it (Embroidery Legacy 6kfxsdMTurQ 4:26-5:45: a
    tie-out "at the very top of the letter I" is a visual distraction; move the stop point
    "down a stitch" into the object so the knot sinks in; b01 V8 19:25: never at a sharp
    tip, the tie blunts it). One stitch back is always allowed (a run's or a fill's last
    stitch); further only to points within TIE_BACK_MM of the end (down a satin column,
    whose needle points zigzag side to side). The nearest point with nearly the most of
    the part around it wins. Returns its index."""
    n = len(pts)
    if shape is None or n < 4:
        return n - 1

    def around(p):
        return shape.intersection(Point(p).buffer(TIE_LOOK_MM, 8)).area

    here = around(pts[-1])
    cands = []
    for k in range(n - 2, max(0, n - 2 - TIE_BACK_POINTS), -1):
        if k == n - 2 or dist(pts[k], pts[-1]) <= TIE_BACK_MM:
            cands.append((k, around(pts[k])))
    if not cands:
        return n - 1
    best = max(a for _, a in cands)
    if best <= here * 1.15 + 1e-9:
        return n - 1
    return next(k for k, a in cands if a >= 0.9 * best)


def _tie(pts: list, tie: float, passes: int = 1, tie_end: float | None = None,
         shape=None) -> list:
    """Add lock stitches at both ends: tiny steps forward and back along the first and last
    stitch, `passes` times. `tie_end` sizes the end's tie when it differs (the thread may
    start on a big fill and end on a thin letter). With the part's `shape`, the tie-off
    goes back a stitch or two over what was just sewn, to a point inside the part rather
    than at its tip or corner (_tie_off_point)."""
    passes = max(1, min(3, int(passes)))
    stop = _tie_off_point(pts, shape)
    back = [pts[k] for k in range(len(pts) - 2, stop - 1, -1)]   # sewn over, backwards

    def step(a, b, size):
        d = dist(a, b)
        if d < 1e-9:
            return (a[0] + size, a[1])
        t = min(size, d) / d
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    s0 = step(pts[0], pts[1], tie)
    end = pts[stop]
    s1 = step(end, pts[stop + 1] if stop < len(pts) - 1 else pts[-2],
              tie if tie_end is None else tie_end)
    head = [pts[0], s0] * passes
    tail = [s1, end] * passes
    return head + pts + back + tail


def _extent(o: dict) -> tuple:
    xs = [p[0] for sg in o["segments"] for p in sg]
    ys = [p[1] for sg in o["segments"] for p in sg]
    return min(xs), min(ys), max(xs), max(ys)


def _late_outlines(objects: list, colors: list, any_order: bool = False) -> dict:
    """Outlines (line work) that surround solid stitching of a color sewn after their own:
    {id: object}. A ring of gold around navy numbers, when gold is sewn first because of
    other gold letters, would end up under the navy."""
    from shapely.geometry import Polygon          # noqa: PLC0415
    turn = {c: i for i, c in enumerate(colors)}
    solids = [o for o in objects if o["kind"] in ("fill", "satin") and o.get("shape") is not None]
    out = {}
    for o in objects:
        if o["kind"] != "run" or o.get("shape") is None or o.get("seq") is not None:
            continue
        geoms = getattr(o["shape"], "geoms", [o["shape"]])
        rings = [Polygon(g.exterior) for g in geoms if g.geom_type == "Polygon"]
        if not rings:
            continue
        # (the solid lies inside the ring, most of it: a long outline of another color that
        # merely passes over a short line is not surrounded by it)
        inside = [q for q in solids if q["color"] != o["color"]
                  and (any_order or turn.get(q["color"], 0) > turn.get(o["color"], 0))
                  and any(r.contains(q["shape"].representative_point())
                          and r.intersection(q["shape"]).area >= 0.5 * q["shape"].area
                          for r in rings)]
        if inside and sum(q["shape"].area for q in inside) >= 0.2 * sum(r.area for r in rings):
            out[id(o)] = o
    return out


def _centre_out(lettered: list, cx: float) -> list:
    """Letters of each word in cap order (Erich Campbell, Jeff Fuller): from the letter
    nearest the centre seam outward to the left, then from the centre outward to the right.
    Each letter keeps its own stroke order."""
    out = []
    by_word: dict = {}
    for o in lettered:
        by_word.setdefault(o["seq"][0], []).append(o)
    for word in by_word.values():
        letters: dict = {}
        for o in word:
            letters.setdefault(o["seq"][1], []).append(o)
        mid = {li: (lambda e: (e[0] + e[2]) / 2)(_extent_all(objs)) for li, objs in letters.items()}
        idx = sorted(letters)
        centre = min(idx, key=lambda li: abs(mid[li] - cx))
        order = [li for li in reversed(idx) if li <= centre] + [li for li in idx if li > centre]
        for li in order:
            out.extend(letters[li])
    return out


def _extent_all(objs: list) -> tuple:
    boxes = [_extent(o) for o in objs]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def _nearest_first(group: list, pos, ends: dict | None = None):
    """Objects of one kind, each time going to whichever starts nearest. Returns
    ([(thread segment, the object's shape)] in order, where the needle ends up). `ends`
    collects where each part starts and ends, by its index in the design."""
    group = list(group)
    out = []
    while group:
        best = None
        for o in group:
            start, end = o["segments"][0][0], o["segments"][-1][-1]
            d = 0.0 if pos is None else dist(pos, start)
            if best is None or d < best[0]:
                best = (d, o, False)
            if o["reversible"] and pos is not None and dist(pos, end) < best[0]:
                best = (dist(pos, end), o, True)
            if o.get("alt") and pos is not None and dist(pos, o["alt"][0][0]) < best[0]:
                best = (dist(pos, o["alt"][0][0]), o, "alt")   # a column from its other end
        _, o, rev = best
        group.remove(o)
        segs = o["segments"]
        if rev == "alt":
            segs = o["alt"]
        elif rev:
            segs = [sg[::-1] for sg in segs[::-1]]
        out.extend((sg, o.get("shape")) for sg in segs)
        if ends is not None and o.get("src") is not None:
            ends[o["src"]] = (segs[0][0], segs[-1][-1])
        pos = segs[-1][-1]
    return out, pos


WEB_TOUCH_MM = 0.3        # parts of a web closer than this are joined
WEB_ROUTE_MAX_MM = 150.0  # hidden travel inside one web is looked for this far ...
WEB_DETOUR = 4.0          # ... and may go this many times round
WEB_PAD_MM = 25.0         # ... within this much room around the straight line
WEB_END_MM = 1.0          # a line's end this close to another line runs into it
WEB_TRUNKS = 40           # the biggest lines tried as the trunk
WEB_TOP_MM = 2.0          # travel may cross this much of the web's own sewn lines (leaving
                          # the line just finished, at a joint: black thread on black satin)


def web_order(objs: list, pos, ends: dict | None = None):
    """The parts of one web of drawn outlines (classify: drawn ink) in an order that needs
    hardly a trim. One line is the trunk, sewn last. Every other line hangs off a line one
    of its ends runs into, and is sewn before it, ending against it: that line then covers
    the end, and the thread goes on to the next part along lines not yet sewn, which cover
    it too (a digitizer's travel run under the satin). The trunk is the line the most of
    the web can hang off this way. Solid parts and patches are sewn just before the first
    line that runs onto them. Returns the same as _nearest_first."""
    cols = [o for o in objs if o["kind"] == "satin"]
    solids = [o for o in objs if o["kind"] != "satin"]
    if not cols:
        return _nearest_first(objs, pos, ends)
    n = len(cols)
    grown = [o["shape"].buffer(WEB_TOUCH_MM) for o in cols]
    tree = STRtree(grown)
    adj: dict = {i: set() for i in range(n)}
    for i in range(n):
        for j in tree.query(cols[i]["shape"]):
            j = int(j)
            if j != i and grown[j].intersects(cols[i]["shape"]):
                adj[i].add(j)
                adj[j].add(i)
    size = [o["shape"].area for o in cols]
    # where a line can stop: the end of its stitches, sewn one way or the other
    stops = [[Point(o["segments"][-1][-1])] + ([Point(o["alt"][-1][-1])] if o.get("alt") else [])
             for o in cols]
    # j can hang off i: one of j's ends runs into i (a stem into a bar; not the bar's
    # middle against the stem's end, which would leave the thread out in the open)
    into: dict = {i: [j for j in adj[i]
                      if any(cols[i]["shape"].distance(e) <= WEB_END_MM for e in stops[j])]
                  for i in range(n)}

    def hung(root, taken):
        got, todo = {root}, [root]
        while todo:
            for j in into[todo.pop()]:
                if j not in got and j not in taken:
                    got.add(j)
                    todo.append(j)
        return got

    parent: dict = {}
    kids: dict = {i: [] for i in range(n)}
    roots = []
    while len(parent) < n:
        free = sorted((i for i in range(n) if i not in parent), key=lambda i: -size[i])
        root = max(free[:WEB_TRUNKS], key=lambda i: (len(hung(i, parent)), size[i]))
        parent[root] = None
        roots.append(root)
        heap = [(-size[root], root)]
        while heap:
            _, i = heapq.heappop(heap)
            for j in sorted(into[i], key=lambda j: -size[j]):
                if j not in parent:
                    parent[j] = i
                    kids[i].append(j)
                    heapq.heappush(heap, (-size[j], j))
    on: dict = {i: [] for i in range(n)}             # column -> solids it runs onto
    loose = []
    for s in solids:
        near = [int(j) for j in tree.query(s["shape"]) if grown[int(j)].intersects(s["shape"])]
        for j in near:
            on[j].append(s)
        if not near:
            loose.append(s)
    out = []
    laid: set = set()

    def lay(o, segs):
        nonlocal pos
        out.extend((sg, o.get("shape")) for sg in segs)
        if ends is not None and o.get("src") is not None:
            ends[o["src"]] = (segs[0][0], segs[-1][-1])
        pos = segs[-1][-1]

    def away(i):
        return 0.0 if pos is None else cols[i]["shape"].distance(Point(pos))

    part, pos = _nearest_first(loose, pos, ends)
    out.extend(part)
    for root in reversed(roots):                     # the main trunk's tree last
        stack = [root]
        while stack:
            i = stack[-1]
            todo = [j for j in kids[i] if j not in laid]
            if todo:
                stack.append(min(todo, key=away))    # the nearest branch next
                continue
            stack.pop()
            under = [s for s in on[i] if id(s) not in laid]
            laid.update(id(s) for s in under)
            part, pos = _nearest_first(under, pos, ends)
            out.extend(part)
            o = cols[i]
            segs, alt = o["segments"], o.get("alt")
            if alt:
                if parent[i] is not None:
                    to = cols[parent[i]]["shape"]
                    d0, d1 = to.distance(Point(segs[-1][-1])), to.distance(Point(alt[-1][-1]))
                    if d1 < d0 - 0.5 or (abs(d1 - d0) <= 0.5 and pos is not None
                                         and dist(pos, alt[0][0]) < dist(pos, segs[0][0])):
                        segs = alt
                elif pos is not None and dist(pos, alt[0][0]) < dist(pos, segs[0][0]):
                    segs = alt
            lay(o, segs)
            laid.add(i)
    return out, pos


def run(stitched: dict, palette: list, rules: dict, order: list | None = None,
        debug_dir: Path | None = None, fixed: bool = False) -> dict:
    base = [o for o in stitched["objects"] if o["kind"] in ("knockdown", "baste")]
    objects = [o for o in stitched["objects"] if o["kind"] not in ("knockdown", "baste")]
    min_len, max_len = rules["min_stitch_mm"], rules["max_stitch_mm"]

    # ---- color order: as decided when the shapes were classified (biggest area first);
    #      colors that are only thin lines go last so outlines land on top
    info = {}
    for o in objects:
        d = info.setdefault(o["color"], {"area": 0.0, "solid": 0})
        d["area"] += o.get("area_mm2", 0.0)
        d["solid"] += o["kind"] != "run"
    rank = {c: i for i, c in enumerate(order or [])}
    if fixed:                       # the user's own color order, exactly
        colors = sorted(info, key=lambda c: (rank.get(c, len(rank)), -info[c]["area"]))
    else:
        colors = sorted(info, key=lambda c: (info[c]["solid"] == 0, rank.get(c, 0), -info[c]["area"]))
    ends: dict = {}
    # An outline sews after what it surrounds (letter first, outline second). When a design
    # has both gold letters outlined in navy and navy numbers outlined in gold, one turn per
    # color can't do both: such an outline gets a second turn of its color at the end.
    # (on caps parts are sewn band by band from the centre, so an outline spanning a word
    # can be sewn before letters of a color that comes earlier: there any surrounding
    # outline goes last)
    late = _late_outlines(objects, colors, any_order=bool(rules.get("cap_mode")))
    if late:
        objects = [o for o in objects if id(o) not in late]

    # ---- groups: normally everything at once; for hats, bands from the centre outward
    if rules.get("cap_mode") and objects:
        allx = [v for o in objects for v in (_extent(o)[0], _extent(o)[2])]
        ally = [v for o in objects for v in (_extent(o)[1], _extent(o)[3])]
        cx = (min(allx) + max(allx)) / 2

        # A word is one piece: banded letter by letter, the needle crossed the word back and
        # forth and cut at nearly every letter. It is banded by its whole extent and sewn
        # from its centre letter outward (below).
        words: dict = {}
        for o in objects:
            if o.get("seq") is not None:
                x0, _, x1, _ = _extent(o)
                w = words.setdefault(o["seq"][0], [x0, x1])
                w[0], w[1] = min(w[0], x0), max(w[1], x1)

        def band(o):
            if o.get("seq") is not None:
                x0, x1 = words[o["seq"][0]]
            else:
                x0, _, x1, _ = _extent(o)
            if x0 <= cx <= x1:                       # straddles the centre line
                return 0
            return int(min(abs(x0 - cx), abs(x1 - cx)) // CAP_BAND_MM) + 1

        keys = sorted({band(o) for o in objects})
        groups = [[o for o in objects if band(o) == k] for k in keys]
        pos = (cx, max(ally))                        # start at the bottom, in the middle
    else:
        groups = [objects]
        pos = None
        cx = None

    # (Tried: on caps under 3 inches wide, each color sewn once, centre-out. Fewer color
    # changes, but heavy black outlines sewn after every orange part covered the thin roofs
    # and the orange travel peeked out beside them. Bands from the centre keep each part's
    # own layering, and color changes are cheap on a multi-needle machine.)
    passes = [(g, c) for g in groups for c in colors]
    raw_blocks: list = []                            # [color, [segments]]
    for group, color in passes:
        segs: list = []
        # parts the user asked to sew first of their color
        part, pos = _nearest_first([o for o in group if o["color"] == color and o.get("sew_first")
                                    and not o.get("sew_last")], pos, ends)
        segs.extend(part)
        for kind in KIND_ORDER:
            mine = [o for o in group if o["color"] == color and o["kind"] == kind
                    and not o.get("sew_last") and not o.get("sew_first")
                    and o.get("web") is None]
            # lettering is sewn in its own order: letter by letter, left to right, each
            # letter's strokes as the font planned them (research rule 36)
            lettered = sorted((o for o in mine if o.get("seq") is not None),
                              key=lambda o: o["seq"])
            if cx is not None and lettered:
                lettered = _centre_out(lettered, cx)
            last, last_punct = None, False
            for o in lettered:
                first, *rest = o["segments"]
                letter = o["seq"][:2]
                # a short hop to the next letter may be sewn through, except next to
                # punctuation (a period joined to its letter reads as a comma)
                # ... and thin running-stitch letters are never joined to each other: a
                # connecting stitch is as heavy as their own lines and changes how
                # they read (E_S_T). Satin letters are joined at their closest points.
                fresh = letter != last and (o.get("punct") or last_punct or o.get("thin"))
                segs.append((_NewLetter(first) if fresh else first, o.get("shape")))
                segs.extend((sg, o.get("shape")) for sg in rest)
                if letter != last:
                    last_punct = bool(o.get("punct"))
                last = letter
                pos = o["segments"][-1][-1]
            part, pos = _nearest_first([o for o in mine if o.get("seq") is None], pos, ends)
            segs.extend(part)
            if kind == "fill":
                # webs of drawn outlines: each as one connected piece, after this color's
                # areas and before its other columns and lines
                webs: dict = {}
                for o in group:
                    if (o["color"] == color and o.get("web") is not None
                            and not o.get("sew_last") and not o.get("sew_first")):
                        webs.setdefault(o["web"], []).append(o)
                for web in sorted(webs.values(), key=lambda w: -sum(o["shape"].area for o in w)):
                    part, pos = web_order(web, pos, ends)
                    segs.extend(part)
        # rings and round borders: after everything of their color that crosses them, in
        # the same turn of the color (no extra color change)
        part, pos = _nearest_first([o for o in group if o["color"] == color
                                    and o.get("sew_last")], pos, ends)
        segs.extend(part)
        if not segs:
            continue
        if raw_blocks and raw_blocks[-1][0] == color:
            raw_blocks[-1][1].extend(segs)
        else:
            raw_blocks.append([color, segs])
    if late:
        for color in colors:
            mine = [o for o in late.values() if o["color"] == color]
            if not mine:
                continue
            part, pos = _nearest_first(mine, pos, ends)
            if raw_blocks and raw_blocks[-1][0] == color:
                raw_blocks[-1][1].extend(part)
            else:
                raw_blocks.append([color, part])

    blocks = []
    for o in reversed(base):        # basting first, then the flattening layer
        raw_blocks.insert(0, [o["color"], [(sg, None) for sg in o["segments"]]])

    # A connecting thread is hidden only where stitching sewn AFTER it covers it. Thread laid
    # across stitching that is already sewn shows on top (a line across a finished satin).
    # Thread may also hide under a later color only if that color is not lighter: dark
    # thread under a light fill shows through.
    thin_shapes = {id(o["shape"]) for o in objects if o.get("thin") and o.get("shape") is not None}
    # (lettering kept as drawn counts too: its letters are joined like a font's, never cut
    # inside the word; tutorials: only gaps over 3 mm between letters are trimmed)
    letter_shapes = {id(o["shape"]) for o in objects
                     if o.get("shape") is not None and (
                         o.get("seq") is not None
                         or (o.get("text_row") is not None and o["kind"] in ("satin", "fill")))}
    block_shapes = {id(o["shape"]) for o in objects if o.get("block") and o.get("shape") is not None}
    web_of = {id(o["shape"]): o["web"] for o in objects
              if o.get("web") is not None and o.get("shape") is not None}
    text_h = {id(o["shape"]): o["text_h"] for o in objects
              if o.get("text_h") and o.get("shape") is not None}
    # (letters fitted to a logo's own letters keep a clear gap between them: a thread across
    # it shows as a line joining two letters, so only a hop this short is sewn across)
    open_max = {id(o["shape"]): o["open_mm"] for o in objects
                if o.get("open_mm") is not None and o.get("shape") is not None}
    # (small ties on narrow parts and small letters: a 0.8 mm tie would show beside them)
    small_shapes = {id(o["shape"]) for o in objects if o.get("shape") is not None and (
        (o.get("text_h") and o["text_h"] < SMALL_TIE_TEXT_MM)
        or o["shape"].buffer(-SMALL_TIE_WIDTH_MM / 2).is_empty)}
    order_small = []
    # a stop the user asked for before a part: the machine stops before its first stitch
    # (written as a color change to the same thread, which every machine stops at)
    stop_shapes = {id(o["shape"]): o["stop"] for o in objects
                   if o.get("stop") and o.get("shape") is not None}
    order_stop, stopped = [], set()
    order_shapes, order_colors, order_thin, order_letter, order_of = [], [], [], [], {}
    order_block, order_inner, order_ids, order_h = [], [], [], []
    order_raw = []                                  # each piece's own shape, as given
    order_open = []
    order_web = []
    order_solid = []
    solid_shapes = {id(o["shape"]) for o in objects if o["kind"] == "fill" and o.get("shape") is not None}
    for n, (color_n, raw_segments) in enumerate(raw_blocks):
        for j, (_sg, shape) in enumerate(raw_segments):
            order_of[(n, j)] = len(order_shapes)
            # (a running-stitch line hides only what lies right along it: its shape is
            # the line grown 0.4 mm, so it is taken back to about a thread's width; a
            # walk beside a thin letter is on open fabric)
            pad = -THIN_COVER_TRIM_MM if id(shape) in thin_shapes else COVER_PAD_MM
            order_shapes.append(shape.buffer(pad) if shape is not None else None)
            # (another color hides thread only well inside its edges: travel along the edge
            # of a black outline peeks out beside it)
            order_inner.append(shape.buffer(-OTHER_COLOR_MARGIN_MM) if shape is not None else None)
            order_colors.append(color_n)
            order_thin.append(id(shape) in thin_shapes)
            order_letter.append(id(shape) in letter_shapes)
            order_h.append(text_h.get(id(shape)))
            order_open.append(open_max.get(id(shape)))
            order_web.append(web_of.get(id(shape)))
            order_solid.append(id(shape) in solid_shapes)
            order_small.append(id(shape) in small_shapes)
            order_raw.append(shape)
            first_piece = id(shape) in stop_shapes and id(shape) not in stopped
            order_stop.append(stop_shapes[id(shape)] if first_piece else None)
            if first_piece:
                stopped.add(id(shape))
            order_block.append(id(shape) in block_shapes)
            order_ids.append(id(shape) if shape is not None else None)
    indexed = [(k, g) for k, g in enumerate(order_shapes) if g is not None]
    tree = STRtree([g for _, g in indexed]) if indexed else None

    def lum(c):
        if c < 0 or c >= len(palette):
            return 128.0
        r, g, b = palette[c]
        return 0.299 * r + 0.587 * g + 0.114 * b

    def covers(k, color, line, skip=None):
        if tree is None:
            return []
        near = [indexed[i] for i in tree.query(line)]
        # same color: any later stitching hides it (even a line sewn along the same path);
        # another color: only solid stitching that is not lighter, well inside its edges.
        # (`skip`: a part already partly sewn, whose outline says nothing of where its
        # remaining pieces lie)
        out = []
        for kk, g in near:
            if kk < k or (skip is not None and order_ids[kk] == skip):
                continue
            if order_colors[kk] == color:
                out.append(g)
            elif not order_thin[kk] and lum(order_colors[kk]) <= lum(color) + 20:
                inner = order_inner[kk]
                if inner is not None and not inner.is_empty:
                    out.append(inner)
        return out

    def hidden_by_later(line, k, color, skip=None):
        later = covers(k, color, line, skip)
        return bool(later) and unary_union(later).contains(line)

    push = float(rules.get("push_comp_mm", 0.0))

    def hidden_route(p, q, k, color, skip=None, far=False):
        """A travel path from p to q that stays under stitching sewn later (Ink/Stitch's
        "underpath" idea, our own code): the cheapest route on a fine grid where covered
        ground is cheap and open ground very dear. Accepted only if at most 1 mm of it is
        uncovered and it isn't a long detour."""
        straight = dist(p, q)
        # (inside one web of outlines the thread may walk a long way along lines not yet
        # sewn: they cover it, and a trim there is a loose end in the middle of a face)
        if straight > (WEB_ROUTE_MAX_MM if far else ROUTE_MAX_MM):
            return None
        # (... and round a bend of them, so it is given more room to look in)
        pad = min(WEB_PAD_MM, max(ROUTE_PAD_MM, straight)) if far else ROUTE_PAD_MM
        box = LineString([p, q]).buffer(pad, cap_style=3).envelope
        later = covers(k, color, box, skip)
        if not later:
            return None
        cover = unary_union(later).intersection(box)
        if cover.is_empty:
            return None
        minx, miny, maxx, maxy = box.bounds
        cell = ROUTE_CELL_MM
        w, h = int(math.ceil((maxx - minx) / cell)) + 1, int(math.ceil((maxy - miny) / cell)) + 1
        mask = np.zeros((h, w), np.uint8)
        for poly in getattr(cover, "geoms", [cover]):
            if poly.geom_type != "Polygon":
                continue
            ext = np.round((np.asarray(poly.exterior.coords)[:, :2] - [minx, miny]) / cell).astype(np.int32)
            cv2.fillPoly(mask, [ext], 1)
            for ring in poly.interiors:
                hole = np.round((np.asarray(ring.coords)[:, :2] - [minx, miny]) / cell).astype(np.int32)
                cv2.fillPoly(mask, [hole], 0)
        cost = np.where(mask > 0, 1.0, 60.0)
        top = None
        if far:
            # (a long walk keeps to the middle of the lines that will cover it: along their
            # very edge it can peek out beside them)
            core = cv2.erode(mask, np.ones((3, 3), np.uint8), iterations=1)
            cost = np.where((mask > 0) & (core == 0), 4.0, cost)
            # The web's own stitching, already sewn, in the same thread: a solid part takes
            # a travel stitch without a trace (it sinks into the fill); across a finished
            # line only a step or two at a joint.
            sunk, top = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
            for kk in tree.query(box):
                kk = indexed[int(kk)][0]
                g = order_raw[kk]
                if kk >= k or order_web[kk] != order_web[k] or g is None or not g.intersects(box):
                    continue
                for poly in getattr(g, "geoms", [g]):
                    if poly.geom_type == "Polygon":
                        ext = np.round((np.asarray(poly.exterior.coords)[:, :2] - [minx, miny]) / cell).astype(np.int32)
                        cv2.fillPoly(sunk if order_solid[kk] else top, [ext], 1)
            sunk[mask > 0] = 0
            top[(mask > 0) | (sunk > 0)] = 0
            cost = np.where(sunk > 0, 2.0, np.where(top > 0, 15.0, cost))
            mask = np.where(sunk > 0, 1, mask).astype(np.uint8)
        a = (min(h - 1, max(0, int(round((p[1] - miny) / cell)))), min(w - 1, max(0, int(round((p[0] - minx) / cell)))))
        b = (min(h - 1, max(0, int(round((q[1] - miny) / cell)))), min(w - 1, max(0, int(round((q[0] - minx) / cell)))))
        try:
            path, _total = route_through_array(cost, a, b, fully_connected=True, geometric=True)
        except Exception:  # noqa: BLE001 - no route: trim instead
            return None
        path = np.asarray(path)
        open_cells = int(sum(1 for r, c in path if mask[r, c] == 0))
        if top is not None:
            on_top = int(sum(1 for r, c in path if top[r, c]))
            if on_top * cell > WEB_TOP_MM:
                return None
            open_cells -= on_top
        # Only satin lettering may be reached by a connector longer than an ordinary short
        # hop: letters in a word are joined at their closest points, not trimmed. (Between
        # thin running-stitch letters a connector is as heavy as the letters' own lines
        # and reads as part of them.)
        allowed = ROUTE_OPEN_MM if (order_letter[k] and not order_thin[k]) else ALWAYS_JOIN_MM
        if order_letter[k] and order_h[k]:
            # (on small lettering the same connector is a bigger share of the letter: a
            # line along the baseline under 5 mm letters, a stroke across the top of an S)
            allowed = min(allowed, max(ALWAYS_JOIN_MM, LETTER_OPEN_SHARE * order_h[k]))
        if order_block[k] or (k > 0 and order_block[k - 1]):
            allowed = BLOCK_OPEN_MM
        if order_block[k] or (k > 0 and order_block[k - 1]) or (order_letter[k] and not order_thin[k]):
            # (satin ends are sewn short for push and spread back once sewn: the gap that
            # shows is the drawn one, so the shortened ends don't count as open ground)
            allowed += 2.0 * push
        if order_open[k] is not None and (k == 0 or order_open[k - 1] is not None):
            allowed = min(allowed, order_open[k])
        if open_cells * cell > allowed:
            return None
        pts = [(minx + c * cell, miny + r * cell) for r, c in path]
        line = LineString([p] + pts + [q]).simplify(cell)
        if line.length > (WEB_DETOUR * straight + 10.0 if far else 2.5 * straight + 4.0):
            return None
        coords = list(line.coords)
        out = []
        for u, v in zip(coords, coords[1:]):            # travel stitches of about 2 mm
            n = max(1, math.ceil(dist(u, v) / 2.0))
            out.extend((u[0] + (v[0] - u[0]) * t / n, u[1] + (v[1] - u[1]) * t / n)
                       for t in range(1, n + 1))
        return out[:-1]

    stops_at_change = []
    for n, (color, raw_segments) in enumerate(raw_blocks):
        # join short hops where the thread is hidden, cut the rest
        joined, ends_k = [], []
        for j, (sg, _shape) in enumerate(raw_segments):
            hop = dist(joined[-1][-1], sg[0]) if joined else None
            k = order_of[(n, j)]
            if order_stop[k] and joined:
                joined.append(list(sg))          # never joined across a stop
                ends_k.append([k, k])
                continue
            # a hop to or from a small block (a window) crosses the wall between windows: a
            # stitch there reads as a stem joining them, so it is cut unless hidden
            blocky = order_block[k] or (j > 0 and order_block[order_of[(n, j - 1)]])
            limit = BLOCK_OPEN_MM if blocky else ALWAYS_JOIN_MM
            if blocky or (order_letter[k] and not order_thin[k]):
                limit += 2.0 * push              # (ends sewn short for push, as above)
            if order_open[k] is not None and j > 0 and order_open[order_of[(n, j - 1)]] is not None:
                limit = min(limit, order_open[k])
            short_ok = hop is not None and hop <= limit and not isinstance(sg, _NewLetter)
            # (a piece of a fill cut off from the rows before it: those rows are sewn, so
            # its own outline hides nothing)
            skip = order_ids[k] if isinstance(sg, Cut) else None
            ok = hop is not None and hop <= rules["trim_jump_mm"] and (
                short_ok or hidden_by_later(LineString([joined[-1][-1], sg[0]]), k, color, skip))
            if ok:
                joined[-1] = joined[-1] + list(sg)
                ends_k[-1][1] = k
                continue
            # (a thin running-stitch letter is never reached by travel: see _NewLetter)
            same_web = (j > 0 and order_web[k] is not None
                        and order_web[order_of[(n, j - 1)]] == order_web[k])
            route = (hidden_route(joined[-1][-1], sg[0], k, color, skip, far=same_web)
                     if hop is not None and not (isinstance(sg, _NewLetter) and order_thin[k])
                     else None)
            if route is not None:
                joined[-1] = joined[-1] + route + list(sg)
                ends_k[-1][1] = k
            else:
                joined.append(list(sg))
                ends_k.append([k, k])
        final = []
        tie, small = rules["tie_mm"], rules.get("tie_small_mm", 0.5)
        for sg, (k0, k1) in zip(joined, ends_k):
            sg = _clean_segment(sg, min_len, max_len)
            if len(sg) >= 2:
                # (basting is pulled out afterwards: no lock stitches)
                final.append(sg if color == -2 else _tie(
                    sg, min(tie, small) if order_small[k0] else tie, rules.get("tie_passes", 1),
                    min(tie, small) if order_small[k1] else tie, shape=order_raw[k1]))
        if not final:
            continue
        if color >= 0 and ends_k and order_stop[ends_k[0][0]]:
            # the machine already stops for this color's thread (or starts with it)
            stops_at_change.append(color)
        if color >= 0 and any(order_stop[k0] for k0, _ in ends_k):
            # split the color where the user wants the machine to stop
            kept = [(sg, k0) for sg, (k0, _) in zip(joined, ends_k)
                    if len(_clean_segment(sg, min_len, max_len)) >= 2]
            groups, label = [[]], [None]
            for fsg, (_, k0) in zip(final, kept):
                if order_stop[k0] and groups[-1]:
                    groups.append([])
                    label.append(order_stop[k0])
                groups[-1].append(fsg)
            for g, why in zip(groups, label):
                blk = {"color": color, "rgb": tuple(palette[color]), "segments": g}
                if why:
                    blk["stop"] = True
                    blk["label"] = "Machine stops here" + (f": {why}" if isinstance(why, str) else "")
                blocks.append(blk)
            continue
        if color == -1:
            # (in the fabric's own colour when we know it: the layer is meant to vanish)
            rgb = rules.get("garment_rgb") or rules.get("knockdown_rgb", (205, 205, 205))
            blocks.append({"color": -1, "rgb": tuple(rgb), "segments": final,
                           "label": "Flattening layer: thread that matches the fabric"})
        elif color == -2:
            blocks.append({"color": -2, "rgb": (90, 160, 90), "segments": final,
                           "label": "Basting: sew first, pull out when done"})
        else:
            blocks.append({"color": color, "rgb": tuple(palette[color]), "segments": final})

    stitches = sum(len(sg) for b in blocks for sg in b["segments"])
    trims = sum(len(b["segments"]) - 1 for b in blocks)
    xs = [p[0] for b in blocks for sg in b["segments"] for p in sg]
    ys = [p[1] for b in blocks for sg in b["segments"] for p in sg]
    bounds = (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)
    return {"blocks": blocks, "stitch_count": stitches, "trims": trims,
            "color_changes": max(0, len(blocks) - 1), "bounds": bounds,
            "stops_at_change": stops_at_change,
            "ends": {k: [[round(float(a[0]), 2), round(float(a[1]), 2)],
                         [round(float(b[0]), 2), round(float(b[1]), 2)]] for k, (a, b) in ends.items()}}
