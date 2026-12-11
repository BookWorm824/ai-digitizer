"""A fill inside a satin border reaches under it (training 12-11 "Borders and lettering
power"): about half the border's width, more on knits, fleece and towels, at least 0.5 mm,
at most 2 mm, and never to within 0.3 mm of the border's outer edge. The border itself
stays where the artwork has it."""

from __future__ import annotations

from shapely.geometry import Point, Polygon, box

from app import config
from app.pipeline.classify import underlap


def _disc_in_ring(border_mm):
    disc = Point(0, 0).buffer(15, quad_segs=32)
    ring = Point(0, 0).buffer(15 + border_mm, quad_segs=32).difference(disc)
    return [{"color": 0, "polys": [disc]}, {"color": 1, "polys": [ring]}], disc, ring


def _reach(layers, disc, share):
    grown = underlap(layers, [0, 1], 0.4, share)[0][0]
    return grown.buffer(0).exterior.distance(Point(0, 0)) - 15.0, grown


def test_fill_reaches_half_way_under_a_two_mm_border():
    layers, disc, ring = _disc_in_ring(2.0)
    reach, grown = _reach(layers, disc, 0.5)
    assert 0.9 <= reach <= 1.1
    assert underlap(layers, [0, 1], 0.4, 0.5)[1][0].equals(ring)      # the border doesn't move


def test_more_on_stretchy_fabric_but_never_to_the_outer_edge():
    layers, disc, ring = _disc_in_ring(2.0)
    knit, _ = _reach(layers, disc, 0.65)
    towel, grown = _reach(layers, disc, 0.85)
    assert 1.2 <= knit <= 1.4
    assert 1.55 <= towel <= 1.72                 # 85 % of 2 mm is 1.7: the outer 0.3 mm stays clear
    assert grown.exterior.distance(ring.exterior) >= 0.28


def test_wide_borders_are_capped_and_hairlines_keep_the_usual_reach():
    layers, disc, _ = _disc_in_ring(5.0)
    reach, _ = _reach(layers, disc, 0.5)
    assert 1.9 <= reach <= 2.05                  # half of 5 mm would be 2.5: capped at 2 mm
    layers, disc, _ = _disc_in_ring(1.0)
    reach, _ = _reach(layers, disc, 0.5)
    assert reach <= 0.45                         # too narrow to hide more


def test_two_big_fills_side_by_side_keep_the_usual_reach():
    a, b = box(0, 0, 30, 30), box(30, 0, 60, 30)
    grown = underlap([{"color": 0, "polys": [a]}, {"color": 1, "polys": [b]}], [0, 1], 0.4, 0.85)[0][0]
    assert abs(grown.bounds[2] - 30.4) < 0.05


def test_fabrics_set_their_share():
    assert config.RULES["under_border_share"] == 0.5
    assert config.rules_for("polo")["under_border_share"] == 0.65
    assert config.rules_for("towel")["under_border_share"] == 0.85
    assert config.rules_for("denim")["under_border_share"] == 0.5


def test_a_satin_width_shape_beside_a_border_keeps_the_usual_reach():
    # rainbow bands: each is a column, not a fill, so none digs half-way under the next
    a, b = box(0, 0, 40, 4), box(0, 4, 40, 8)
    grown = underlap([{"color": 0, "polys": [a]}, {"color": 1, "polys": [b]}], [0, 1], 0.4, 0.85)[0][0]
    assert abs(grown.bounds[3] - 4.4) < 0.05


def test_two_fills_sharing_a_border_never_stack_under_it():
    left, right = box(0, 0, 20, 30), box(23, 0, 43, 30)
    border = box(20, 0, 23, 30)                     # a 3 mm border between two fills
    layers = [{"color": 0, "polys": [left]}, {"color": 1, "polys": [right]},
              {"color": 2, "polys": [border]}]
    out = underlap(layers, [0, 1, 2], 0.4, 0.85)
    a, b = out[0][0], out[1][0]
    assert a.intersection(b).area < 0.05            # they don't overlap under the border
    # each takes about half at most (the border's width is measured from its area, so a
    # short border reads a touch narrow)
    assert 21.2 <= a.bounds[2] <= 21.52
    assert 21.48 <= b.bounds[0] <= 21.8
    # with fabric on the far side the fill takes its full share
    alone = underlap([layers[0], layers[2]], [0, 2], 0.4, 0.85)[0][0]
    assert 21.9 <= alone.bounds[2] <= 22.05        # 85 % of 3 mm, capped at 2 mm
