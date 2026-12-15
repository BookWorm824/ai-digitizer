"""Hand tools from roadmap Step 4 (training 12-11 "Step 4 drawing and arranging"): curve
points in the pen, moving and lining up parts, trimming what lies under a placed part, and
changing single stitches."""

from __future__ import annotations

import math
import tempfile
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon

from app.pipeline import handwork, run_pipeline

DATA = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()


@pytest.fixture(scope="module")
def base():
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False)


def _run(edits):
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False, edits=edits)


def _ring(a):
    r = a["ring"]
    return Polygon(list(zip(r[0::2], r[1::2])))


def _points(r):
    return [(sg[i], sg[i + 1]) for b in r["blocks"] for sg in b["segments"] for i in range(0, len(sg), 2)]


# ───────────── curves ─────────────

def test_corner_points_stay_straight():
    pts = [(0, 0), (10, 0), (10, 10)]
    assert handwork.curved(pts, [0, 0, 0], False) == pts
    assert handwork.curved(pts, None, True) == pts


def test_corner_curve_corner_is_an_arc_through_the_points():
    out = handwork.curved([(0, 0), (10, 10), (20, 0)], [0, 1, 0], False)
    line = LineString(out)
    assert line.distance(Point(10, 10)) < 0.05          # the curve passes through its point
    assert out[0] == (0, 0) and math.dist(out[-1], (20, 0)) < 1e-6
    # every point lies on one circle (centre 10,0 radius 10)
    assert max(abs(math.hypot(x - 10, y) - 10) for x, y in out) < 0.01
    steps = [math.dist(a, b) for a, b in zip(out, out[1:])]
    assert max(steps) <= 0.35


def test_curve_passes_through_every_curve_point_without_kinks():
    pts = [(0, 0), (8, 6), (16, -4), (26, 5), (34, 0)]
    out = handwork.curved(pts, [0, 1, 1, 1, 0], False)
    line = LineString(out)
    for p in pts:
        assert line.distance(Point(p)) < 0.05
    a = np.asarray(out)
    d = np.diff(a, axis=0)
    ang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    assert np.max(np.abs(np.diff(ang))) < math.radians(12)      # no sharp turn anywhere


def test_a_corner_between_curves_stays_sharp():
    pts = [(0, 0), (5, 5), (10, 0), (15, 5), (20, 0)]
    out = handwork.curved(pts, [0, 1, 0, 1, 0], False)
    assert (10.0, 0.0) in [(round(x, 6), round(y, 6)) for x, y in out]
    a = np.asarray(out)
    k = int(np.argmin(np.hypot(a[:, 0] - 10, a[:, 1])))
    turn = np.arctan2(*(a[k + 1] - a[k])[::-1]) - np.arctan2(*(a[k] - a[k - 1])[::-1])
    assert abs(math.degrees(turn)) > 60


def test_all_curve_points_closed_make_a_smooth_loop():
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    out = handwork.curved(sq, [1, 1, 1, 1], True)
    poly = Polygon(out)
    assert poly.is_valid and poly.area > 400            # rounder than the square it runs through
    for p in sq:
        assert poly.exterior.distance(Point(p)) < 0.05
    assert out[0] != out[-1]


# ───────────── pen with curve points, in the app ─────────────

def test_drawn_arc_sews_as_a_curved_line(base):
    ref = base["ref"]
    x0, y0, x1, y1 = base["bounds"]
    y = y1 + 8
    pts = [(x0 + 5, y), ((x0 + x1) / 2, y + 6), (x1 - 5, y)]
    flat = [v / ref for p in pts for v in p]
    r = _run([{"type": "draw", "points": flat, "curves": [0, 1, 0], "closed": False,
               "width": 0.8, "look": "line", "hex": "#000000"}])
    assert r["edits_applied"] == 1 and not r["edit_notes"]
    line = [a for a in r["areas"] if a["kind"] == "run" and a["hex"] == "#000000" and len(a["line"]) >= 10]
    assert line, "the arc should be a line of several points"
    mid = Point(pts[1])
    assert min(LineString(list(zip(a["line"][0::2], a["line"][1::2]))).distance(mid) for a in line) < 0.3


# ───────────── move, centre, line up ─────────────

def _biggest(r, n=3):
    return sorted([a for a in r["areas"] if a["kind"] == "fill"], key=lambda a: -a["area"])[:n]


def _inside(a, ref, areas=()):
    """A click that lands on this part (not on a smaller part lying inside its outline)."""
    shape = _ring(a).buffer(0)
    for q in areas:
        if q is not a and q["area"] < a["area"]:
            shape = shape.difference(_ring(q).buffer(0.3))
    p = shape.representative_point()
    return [p.x / ref, p.y / ref]


def test_move_shifts_one_part(base):
    ref = base["ref"]
    a = _biggest(base, 1)[0]
    at = _inside(a, ref, base["areas"])
    r = _run([{"type": "move", "at": at, "by": [6 / ref, -4 / ref]}])
    assert r["edits_applied"] == 1
    c0 = _ring(a).centroid
    moved = min(r["areas"], key=lambda q: abs(q["area"] - a["area"]) + 5 * _ring(q).centroid.distance(Point(c0.x + 6, c0.y - 4)))
    c1 = _ring(moved).centroid
    assert abs(c1.x - c0.x - 6) < 0.6 and abs(c1.y - c0.y + 4) < 0.6


def test_added_words_move_as_one_and_centre_on_the_design(base):
    ref = base["ref"]
    x0, y0, x1, y1 = base["bounds"]
    text = {"type": "text", "text": "ABC", "size": 8 / ref, "at": [(x0 + 3) / ref, (y1 + 14) / ref],
            "hex": "#000000", "style": "block"}
    before = _run([text])
    words = [a for a in before["areas"] if (a.get("mate") or "").startswith("g")]
    assert len(words) >= 3 and len({a["mate"] for a in words}) == 1
    at = _inside(words[0], ref)
    r = _run([text, {"type": "center", "at": at, "axis": "x"}])
    assert r["edits_applied"] == 2
    after = [a for a in r["areas"] if (a.get("mate") or "").startswith("g")]
    assert len(after) == len(words)
    xs = [v for a in after for v in a["ring"][0::2]]
    rest = [v for a in r["areas"] if not (a.get("mate") or "").startswith("g") for v in a["ring"][0::2]]
    assert abs((min(xs) + max(xs)) / 2 - (min(rest) + max(rest)) / 2) < 0.5
    # the letters kept their spacing
    w0 = max(v for a in words for v in a["ring"][0::2]) - min(v for a in words for v in a["ring"][0::2])
    assert abs((max(xs) - min(xs)) - w0) < 0.1


def test_line_up_left_uses_the_last_part_picked(base):
    ref = base["ref"]
    a, b = _biggest(base, 2)
    r = _run([{"type": "align", "how": "left", "ats": [_inside(a, ref, base["areas"]), _inside(b, ref, base["areas"])]}])
    assert r["edits_applied"] == 1
    want = min(b["ring"][0::2])
    lefts = sorted(min(q["ring"][0::2]) for q in r["areas"])
    assert sum(1 for v in lefts if abs(v - want) < 0.3) >= 2


def test_line_up_needs_two_parts_and_spacing_three(base):
    ref = base["ref"]
    a, b = _biggest(base, 2)
    one = _run([{"type": "align", "how": "left", "ats": [_inside(a, ref, base["areas"])]}])
    assert one["edits_applied"] == 0 and one["edit_notes"]
    two = _run([{"type": "align", "how": "across", "ats": [_inside(a, ref, base["areas"]), _inside(b, ref, base["areas"])]}])
    assert two["edits_applied"] == 0 and two["edit_notes"]


# ───────────── what lies under a part placed on top ─────────────

def _fill(poly, color, **more):
    return dict({"kind": "fill", "color": color, "poly": poly, "area_mm2": float(poly.area)}, **more)


RULES = {"pull_comp_mm": 0.35}


def test_fill_under_a_drawn_fill_keeps_one_millimetre():
    under = _fill(Polygon([(0, 0), (40, 0), (40, 40), (0, 40)]), 0)
    top = _fill(Polygon([(10, 10), (30, 10), (30, 30), (10, 30)]), 1, drawn=True)
    out = handwork.trim_under([under, top], [0, 1], RULES)
    cut = next(o for o in out if o["color"] == 0)
    overlap = cut["poly"].intersection(top["poly"])
    assert abs(overlap.area - (20 * 20 - 18 * 18)) < 1.0        # a 1 mm strip all round
    assert next(o for o in out if o["color"] == 1)["poly"].equals(top["poly"])


def test_part_sewn_after_stops_at_the_edge():
    later = _fill(Polygon([(0, 0), (40, 0), (40, 40), (0, 40)]), 1)
    top = _fill(Polygon([(10, 10), (30, 10), (30, 30), (10, 30)]), 0, drawn=True)
    out = handwork.trim_under([later, top], [0, 1], RULES)
    cut = next(o for o in out if o["color"] == 1)
    assert cut["poly"].intersection(top["poly"]).area < 0.01


def test_narrow_parts_and_lettering_cut_nothing():
    under = _fill(Polygon([(0, 0), (40, 0), (40, 40), (0, 40)]), 0)
    thin = _fill(Polygon([(5, 5), (35, 5), (35, 6), (5, 6)]), 1, drawn=True)
    letter = _fill(Polygon([(10, 10), (30, 10), (30, 30), (10, 30)]), 1, placed=True, seq=(1, 0, 0))
    out = handwork.trim_under([under, thin, letter], [0, 1], RULES)
    assert out[0]["poly"].equals(under["poly"])


def test_stretchy_fabric_keeps_more_and_tiny_leftovers_go():
    under = _fill(Polygon([(0, 0), (40, 0), (40, 40), (0, 40)]), 0)
    top = _fill(Polygon([(10, 10), (30, 10), (30, 30), (10, 30)]), 1, drawn=True)
    out = handwork.trim_under([under, top], [0, 1], {"pull_comp_mm": 0.6})
    strip = next(o for o in out if o["color"] == 0)["poly"].intersection(top["poly"])
    assert abs(strip.area - (20 * 20 - 17 * 17)) < 1.0          # 1.5 mm, the most
    # a part wholly under a bigger placed part leaves nothing worth sewing
    small = _fill(Polygon([(12, 12), (16, 12), (16, 16), (12, 16)]), 0)
    out = handwork.trim_under([small, top], [0, 1], RULES)
    assert [o["color"] for o in out] == [1]


def test_drawn_fill_in_the_app_thins_what_is_under_it(base):
    ref = base["ref"]
    a = _biggest(base, 1)[0]
    c = _ring(a).representative_point()
    sq = [(c.x - 4, c.y - 4), (c.x + 4, c.y - 4), (c.x + 4, c.y + 4), (c.x - 4, c.y + 4)]
    r = _run([{"type": "draw", "points": [v / ref for p in sq for v in p], "closed": True,
               "look": "fill", "hex": "#00aa00"}])
    assert r["edits_applied"] == 1
    # the fill that was under the square is cut away: none of its stitches are left inside
    # (keeping clear of the strip along the square's edge that it keeps under the new fill)
    inner = Polygon(sq).buffer(-2.0)

    def under(res):
        return sum(1 for b in res["blocks"] if b.get("hex") != "#00aa00" for sg in b["segments"]
                   for i in range(0, len(sg), 2) if inner.contains(Point(sg[i], sg[i + 1])))
    assert under(base) > 5 and under(r) == 0
    # and the design doesn't grow by much more than the square itself (about 120 stitches).
    # (Not a tight limit: on a small shape, rows ending at the hole's edge cost about as many
    # stitches as the hole saves, and that swings by 100 with the underlay settings.)
    assert r["stats"]["stitches"] - base["stats"]["stitches"] < 250


# ───────────── single stitches ─────────────

def _plan():
    return {"blocks": [{"segments": [[(0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (6.0, 0.0)]]}],
            "stitch_count": 4, "bounds": (0, 0, 6, 0)}


def test_move_delete_and_add_a_stitch():
    plan = _plan()
    n, notes = handwork.stitch_edits(plan, [
        {"type": "stitch", "from": [0.2, 0.0], "to": [0.2, 0.1]},
        {"type": "stitch", "from": [0.4, 0.0], "del": True},
        {"type": "stitch", "from": [0.0, 0.0], "add": [0.1, 0.05]},
    ], 10.0)
    assert n == 3 and not notes
    assert plan["blocks"][0]["segments"][0] == [(0.0, 0.0), (1.0, 0.5), (2.0, 1.0), (6.0, 0.0)]
    assert plan["stitch_count"] == 4 and plan["bounds"] == (0.0, 0.0, 6.0, 1.0)


def test_stitches_too_long_or_too_short_are_refused():
    plan = _plan()
    n, notes = handwork.stitch_edits(plan, [
        {"type": "stitch", "from": [0.2, 0.0], "to": [0.2, 1.4]},        # 14 mm away
        {"type": "stitch", "from": [0.2, 0.0], "to": [0.01, 0.0]},       # 0.1 mm from its neighbour
    ], 10.0)
    assert n == 0 and [x["index"] for x in notes] == [0, 1]
    assert "too long" in notes[0]["text"] and "too short" in notes[1]["text"]
    assert plan["blocks"][0]["segments"][0][1] == (2.0, 0.0)


def test_a_changed_stitch_whose_part_changed_is_reported_lost():
    n, notes = handwork.stitch_edits(_plan(), [{"type": "stitch", "from": [0.9, 0.9], "to": [1.0, 1.0]}], 10.0)
    assert n == 0 and notes[0]["index"] == 0 and "gone" in notes[0]["text"]


def test_single_stitch_change_in_the_app(base):
    ref = base["ref"]
    sg = max((s for b in base["blocks"] for s in b["segments"]), key=len)
    k = len(sg) // 4 * 2
    x, y = sg[k], sg[k + 1]
    r = _run([{"type": "stitch", "from": [x / ref, y / ref], "to": [(x + 0.4) / ref, (y + 0.4) / ref]}])
    assert r["edits_applied"] == 1 and not r["edit_notes"]
    assert r["stats"]["stitches"] == base["stats"]["stitches"]
    assert (round(x + 0.4, 2), round(y + 0.4, 2)) in set(_points(r))
    # the same change again can't find its stitch (it has moved): reported, not guessed
    edit = {"type": "stitch", "from": [x / ref, y / ref], "to": [(x + 0.4) / ref, (y + 0.4) / ref]}
    gone = _run([edit, dict(edit)])
    assert gone["edits_applied"] == 1
    assert gone["edit_notes"] and gone["edit_notes"][-1]["index"] == 1
