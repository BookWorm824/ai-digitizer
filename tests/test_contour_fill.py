"""Contour and spiral fills (roadmap Step 5, round 1; training 12-10): rings a fixed
distance apart that follow the outline, so the thread lies evenly with no pile-up in the
middle; a spiral is one unbroken thread; shapes with holes go out and back; tiny or
lettered parts keep straight rows."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Point, box

from app.config import RULES
from app.pipeline import edits, run_pipeline
from app.pipeline.contour import stitch_contour, why_not

R = dict(RULES, underlay=False)
CIRCLE = Point(0, 0).buffer(20, quad_segs=32)
RING = CIRCLE.difference(Point(0, 0).buffer(12, quad_segs=32))
LEAF = affinity.scale(Point(0, 0).buffer(10, quad_segs=32), 3, 1).intersection(
    Point(0, -14).buffer(22)).intersection(Point(0, 14).buffer(22))


def _sew(poly, pattern):
    return stitch_contour({"poly": poly, "pattern": pattern, "color": 0}, R)


def _layers(segs, poly, spacing=0.45):
    thread = sum(math.dist(p, q) for s in segs for p, q in zip(s, s[1:]))
    return thread * spacing / poly.area


@pytest.mark.parametrize("poly", [CIRCLE, RING, LEAF], ids=["circle", "ring", "leaf"])
@pytest.mark.parametrize("pattern", ["contour", "spiral"])
def test_even_coverage_no_pile_up(poly, pattern):
    segs = _sew(poly, pattern)
    assert 0.9 < _layers(segs, poly) < 1.12            # one layer of thread, like straight rows
    lens = [math.dist(p, q) for s in segs for p, q in zip(s, s[1:])]
    assert min(lens) >= 0.5 and max(lens) <= 3.2       # no tiny knots, no long loops


def test_a_spiral_and_a_ring_are_one_thread():
    assert len(_sew(CIRCLE, "spiral")) == 1
    assert len(_sew(RING, "contour")) == 1              # out, then back to the hole


def test_needle_points_dont_line_up_ring_to_ring():
    segs = _sew(CIRCLE, "contour")
    pts = segs[0]
    angles = [round(math.degrees(math.atan2(y, x))) for x, y in pts[:400]]
    assert len(set(angles)) > 0.55 * len(angles)        # spread round (spokes would give ~0.2)


def test_stitches_shorten_on_tight_curves():
    small = Point(0, 0).buffer(3.0, quad_segs=32)
    segs = _sew(small, "contour")
    lens = [math.dist(p, q) for s in segs for p, q in zip(s, s[1:])]
    assert sum(lens) / len(lens) < 1.6


def test_letters_and_narrow_parts_keep_straight_rows():
    assert why_not({"poly": box(0, 0, 10, 10), "seq": (0, 0, 0)}, "contour")
    assert why_not({"poly": box(0, 0, 40, 3)}, "contour")
    assert why_not({"poly": RING}, "spiral") and not why_not({"poly": RING}, "contour")
    assert why_not({"poly": CIRCLE}, "spiral") is None


def test_the_card_offers_it_and_it_sews(tmp_path):
    data = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()
    r = run_pipeline(data, tmp_path / "a", "b", debug=False)
    big = max((a for a in r["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    assert big["pattern"] == "rows" and big["patterns"]["contour"] is None
    from shapely.geometry import Polygon
    ring = big["ring"]
    shape = Polygon(list(zip(ring[0::2], ring[1::2]))).buffer(0)
    for o in r["areas"]:
        if o["area"] < big["area"]:
            shape = shape.difference(Polygon(list(zip(o["ring"][0::2], o["ring"][1::2]))).buffer(0.3))
    p = shape.representative_point()
    after = run_pipeline(data, tmp_path / "b", "b", debug=False,
                         edits=[{"type": "pattern", "at": [p.x / r["ref"], p.y / r["ref"]],
                                 "pattern": "contour"}])
    mine = next(a for a in after["areas"] if a["i"] == big["i"])
    assert after["edits_applied"] == 1 and mine["pattern"] == "contour"
    assert 0.7 < after["stats"]["stitches"] / r["stats"]["stitches"] < 1.4


def test_a_refused_pattern_says_why():
    c = {"objects": [{"kind": "fill", "color": 0, "poly": box(0, 0, 40, 3), "area_mm2": 120.0}],
         "order": [0], "rows": []}
    out, _, n = edits.apply(c, [(1, 2, 3)], [{"type": "pattern", "at": [0.5, 0.05], "pattern": "spiral"}],
                            40.0, RULES)
    assert n == 0 and "narrow" in out["edit_notes"][0]["text"]


def test_rings_dont_pile_up_in_sharp_points():
    from shapely.geometry import LineString, Polygon
    star = Polygon([(math.cos(math.radians(a)) * (14 if i % 2 == 0 else 6),
                     math.sin(math.radians(a)) * (14 if i % 2 == 0 else 6))
                    for i, a in enumerate(range(90, 450, 36))])
    zone = Point(0, 14).buffer(3).intersection(star)
    for pattern, most in (("contour", 1.8), ("spiral", 1.2)):
        segs = _sew(star, pattern)
        tip = sum(LineString(s).intersection(zone).length for s in segs) * 0.45 / zone.area
        assert 0.7 < tip < most


def test_no_bare_band_where_the_rings_meet():
    from shapely.geometry import Polygon
    star = Polygon([(math.cos(math.radians(a)) * (14 if i % 2 == 0 else 6),
                     math.sin(math.radians(a)) * (14 if i % 2 == 0 else 6))
                    for i, a in enumerate(range(90, 450, 36))])
    for poly, pattern in ((RING, "contour"), (box(0, 0, 60, 8), "contour"), (star, "contour"),
                          (star, "spiral"), (LEAF, "contour"), (LEAF, "spiral")):
        segs = _sew(poly, pattern)
        from shapely.ops import unary_union
        from shapely.geometry import LineString
        cover = unary_union([LineString(s).buffer(0.45) for s in segs])
        bare = poly.buffer(-0.5).difference(cover)
        assert bare.area < 0.02 * poly.area, (pattern, bare.area / poly.area)


def test_needle_lands_on_every_sharp_corner():
    from app.pipeline.contour import _walk
    sq = box(0, 0, 20, 20)
    pts = _walk(sq.exterior.coords, 2.5, (0.7, 0))
    for c in [(0, 0), (20, 0), (20, 20), (0, 20)]:
        assert min(math.dist(c, p) for p in pts) < 1e-6
