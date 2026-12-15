"""One crust (Embroidery Legacy round 8, training 12-14): a part sewn on top of solid
stitching sewn before it gets no underlay of its own: the layer under it is its support
(aGCOgiOB8Io 6:00-6:31, "we're only going to put one crust on"; GrBqFr0Rh7s 10:24).
Parts on fabric, and borders half on fabric, keep theirs; the user's own choice wins."""

from __future__ import annotations

import numpy as np
from shapely.geometry import box

from app.config import RULES
from app.pipeline import stitch


def _column(x0, x1, y, width, color=1, **extra):
    xs = np.linspace(x0, x1, 81)
    center = np.column_stack([xs, np.full_like(xs, y)])
    half = np.full(len(xs), width / 2)
    left, right = center + [0, width / 2], center - [0, width / 2]
    from shapely.geometry import Polygon
    outline = Polygon(np.vstack([left, right[::-1]]))
    return dict({"kind": "satin", "color": color, "center": center, "half": half,
                 "left": left, "right": right, "outline": outline}, **extra)


def _count(objects, rules=None):
    out = stitch.run({"objects": objects, "order": sorted({o["color"] for o in objects})},
                     dict(RULES, **(rules or {})))["objects"]
    return {o["src"]: sum(len(s) for s in o["segments"]) for o in out}


GROUND = {"kind": "fill", "color": 0, "poly": box(0, 0, 40, 20), "area_mm2": 800.0}


def test_a_satin_on_an_earlier_fill_has_no_underlay():
    # (color 5 sews after the satin: the satin is on bare fabric)
    alone = _count([dict(GROUND, color=5), _column(5, 35, 10, 3.0)])
    bare = _count([dict(GROUND, color=5), _column(5, 35, 10, 3.0, underlay="none")])
    on_top = _count([GROUND, _column(5, 35, 10, 3.0)])
    assert on_top[1] == bare[1] < alone[1]    # sewn as with no underlay at all


def test_a_wide_satin_on_top_keeps_a_centre_run():
    obj = _column(5, 35, 10, 6.0)
    on_top = stitch.run({"objects": [GROUND, obj], "order": [0, 1]}, dict(RULES))["objects"]
    sat = next(o for o in on_top if o["src"] == 1)
    alone = stitch.run({"objects": [obj], "order": [1]}, dict(RULES))["objects"][0]
    n_top = sum(len(s) for s in sat["segments"])
    n_alone = sum(len(s) for s in alone["segments"])
    assert n_top < n_alone
    # a centre run is still there: some needle points lie on the centre line inside
    pts = np.vstack([np.asarray(s) for s in sat["segments"]])
    assert (np.abs(pts[:, 1] - 10) < 0.3).sum() > 10


def test_a_border_half_on_fabric_keeps_its_underlay():
    # a satin along the fill's top edge: half on the fill, half on fabric
    edge = _column(2, 38, 20, 3.0)
    alone = _count([dict(GROUND, color=5), edge])
    over = _count([GROUND, edge])
    assert abs(over[1] - alone[1]) < 40


def test_a_fill_on_an_earlier_fill_has_no_underlay():
    patch = {"kind": "fill", "color": 1, "poly": box(10, 5, 30, 15), "area_mm2": 200.0}
    alone = _count([dict(GROUND, color=5), patch])
    bare = _count([dict(GROUND, color=5), patch], {"underlay": False})
    on_top = _count([GROUND, patch])
    assert on_top[1] < alone[1]
    assert abs(on_top[1] - bare[1]) <= 10     # as with no underlay (edges held: no push)


def test_the_users_own_underlay_choice_still_wins():
    mine = _column(5, 35, 10, 3.0, custom={"underlay": "edge"})
    alone = _count([dict(GROUND, color=5), mine])
    on_top = _count([GROUND, mine])
    assert abs(on_top[1] - alone[1]) < 20
