"""Fill angle against satins on it, and rounded fill points (Embroidery Legacy round 9,
training 12-14). Rule 29: a fill whose rows run in line with the satin stitches lying on
it turns the other way (pHEsUIwDuyU 2:48-3:34). Rule 31: no sharp points in fills, they
risk poking past the line (GrBqFr0Rh7s 33:18, 35:02)."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon, box

from app.config import RULES
from app.pipeline import stitch


def _satin_along(p0, p1, width=3.0, color=1):
    xs = np.linspace(0, 1, 41)
    center = np.array(p0) + np.outer(xs, np.subtract(p1, p0))
    d = np.subtract(p1, p0) / math.dist(p0, p1)
    n = np.array([-d[1], d[0]]) * width / 2
    left, right = center + n, center - n
    return {"kind": "satin", "color": color, "center": center, "half": np.full(41, width / 2),
            "left": left, "right": right, "outline": Polygon(np.vstack([left, right[::-1]]))}


def _along(angle_deg, length=12.0, at=(20.0, 10.0)):
    a = math.radians(angle_deg)
    d = (math.cos(a) * length / 2, math.sin(a) * length / 2)
    return (at[0] - d[0], at[1] - d[1]), (at[0] + d[0], at[1] + d[1])


FILL = {"kind": "fill", "color": 0, "poly": box(0, 0, 40, 20), "area_mm2": 800.0}


def test_satin_stitch_directions_on_a_fill_are_found():
    sat = _satin_along(*_along(108.0))           # its stitches run at 18 deg
    dirs = stitch.satins_on_fills([FILL, sat], [0, 1])
    assert list(dirs) == [0]
    a = sum(x * w for x, w in dirs[0]) / sum(w for _, w in dirs[0])
    assert abs(a - 18.0) < 0.5


def test_a_fill_turns_away_from_satins_in_line_with_it():
    sat = _satin_along(*_along(108.0))
    dirs = stitch.satins_on_fills([FILL, sat], [0, 1])[0]
    assert stitch.best_fill_angle(FILL["poly"], 18.0, 0.4) == 18.0
    assert stitch.best_fill_angle(FILL["poly"], 18.0, 0.4, dirs) == 162.0
    # satins across the rows: no change
    across = stitch.satins_on_fills([FILL, _satin_along(*_along(18.0))], [0, 1])[0]
    assert stitch.best_fill_angle(FILL["poly"], 18.0, 0.4, across) == 18.0


def test_a_satin_sewn_before_the_fill_does_not_count():
    sat = _satin_along(*_along(108.0), color=1)
    assert stitch.satins_on_fills([dict(FILL, color=2), sat], [1, 2]) == {}


def test_a_satin_beside_the_fill_does_not_count():
    sat = _satin_along((50.0, 0.0), (50.0, 20.0))
    assert stitch.satins_on_fills([FILL, sat], [0, 1]) == {}


def test_a_sharp_fill_point_is_rounded_off():
    tip = (5.0, 5.0 + 5.0 / math.tan(math.radians(15)))     # a 30 deg point
    tri = Polygon([(0, 0), (10, 0), tip])
    out = stitch.round_fill_points(tri)
    top = max(y for _, y in out.exterior.coords)
    assert 0.4 < tip[1] - top < 1.5                           # shorter by about 0.9 mm
    assert out.area > 0.99 * tri.area
    # the base corners (75 deg) are left alone
    assert out.buffer(1e-6).contains(Point(0.05, 0.01)) and out.buffer(1e-6).contains(Point(9.95, 0.01))


def test_square_corners_curves_notches_and_thin_parts_stay():
    sq = box(0, 0, 10, 10)
    assert stitch.round_fill_points(sq).equals(sq)
    disc = Point(0, 0).buffer(5, 32)
    assert stitch.round_fill_points(disc).equals(disc)
    notch = Polygon([(0, 0), (10, 0), (10, 10), (5.3, 10), (5, 2), (4.7, 10), (0, 10)])
    assert abs(stitch.round_fill_points(notch).area - notch.area) < 1e-6
    thin = box(0, 0, 20, 0.5)
    assert stitch.round_fill_points(thin).equals(thin)


def test_no_needle_lands_at_a_sharp_fill_tip():
    tip = (5.0, 5.0 + 5.0 / math.tan(math.radians(15)))
    tri = Polygon([(0, 0), (10, 0), tip])
    out = stitch.run({"objects": [{"kind": "fill", "color": 0, "poly": tri, "area_mm2": tri.area}],
                      "order": [0]}, dict(RULES, underlay=False))["objects"][0]
    pts = [p for s in out["segments"] for p in s]
    assert min(math.dist(p, tip) for p in pts) > 0.5
    assert out["shape"].equals(tri)                           # coverage is the drawn shape
