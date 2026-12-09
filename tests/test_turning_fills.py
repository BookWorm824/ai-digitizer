"""Turning fills (training session "Turning fills", 2026-12-09): a long, bending shape gets
rows that bend with it, evenly spaced (parallel offsets of one smooth guide), with stitches
of the usual length; compact, straight or sharply bent shapes keep straight rows."""

from __future__ import annotations

import math

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon, box

from app import config
from app.pipeline import stitch, turning


def _arch(r1, r2, a0=20.0, a1=160.0):
    ring = Point(0, 0).buffer(r2, 256).difference(Point(0, 0).buffer(r1, 256))
    wedge = Polygon([(0, 0)] + [(80 * math.cos(math.radians(a)), 80 * math.sin(math.radians(a)))
                                for a in np.linspace(a0, a1, 60)])
    return ring.intersection(wedge)


def _swoosh():
    t = np.linspace(0, 1, 200)
    return LineString(np.column_stack([60 * t, 12 * np.sin(t * math.pi * 1.2)])).buffer(4.5, cap_style=2)


RULES = config.rules_for("tshirt")


def _top_rows(poly):
    frame = turning.frame_for(poly)
    assert frame is not None
    return frame, stitch.fill_segments(poly, 0.0, RULES["fill_spacing_mm"] * stitch.ROW_SHARE,
                                       RULES["fill_stitch_mm"], None, frame=frame)


@pytest.mark.parametrize("poly", [_arch(20, 28), _arch(14, 30), _swoosh()])
def test_long_bending_bands_turn(poly):
    assert turning.frame_for(poly) is not None


@pytest.mark.parametrize("poly", [box(0, 0, 50, 9), Point(0, 0).buffer(15, 128),
                                  _arch(2, 12, 0, 180), box(0, 0, 4, 4)])
def test_straight_compact_or_tight_shapes_keep_straight_rows(poly):
    assert turning.frame_for(poly) is None


def test_rows_follow_the_arch_and_stay_evenly_spaced():
    poly = _arch(20, 28)
    _frame, segs = _top_rows(poly)
    pts = np.array([p for sg in segs for p in sg])
    steps = np.diff(pts, axis=0)
    long = np.hypot(steps[:, 0], steps[:, 1]) > 2.0            # the stitches along the rows
    mid = (pts[:-1] + pts[1:])[long] / 2
    d = steps[long] / np.hypot(steps[long, 0], steps[long, 1])[:, None]
    radial = mid / np.hypot(mid[:, 0], mid[:, 1])[:, None]
    # row stitches run round the arch (across the radius), not straight across it (the
    # smoothed guide straightens a little at the very ends)
    off = np.abs((d * radial).sum(1))
    assert np.median(off) < 0.1 and np.percentile(off, 95) < 0.3
    # rows one row spacing apart, as many on the inside of the bend as on the outside (none
    # bunched up): where the rows cross lines out from the centre
    want = RULES["fill_spacing_mm"] * stitch.ROW_SHARE
    path = LineString(pts)
    gaps_in, gaps_out = [], []
    for a in (60.0, 75.0, 90.0, 105.0, 120.0):
        ray = LineString([(0, 0), (40 * math.cos(math.radians(a)), 40 * math.sin(math.radians(a)))])
        hit = path.intersection(ray)
        r = np.sort([math.hypot(p.x, p.y) for p in getattr(hit, "geoms", [hit])])
        g = np.diff(r)
        g = g[g > 0.02]
        half = len(g) // 2
        gaps_in += g[:half].tolist()
        gaps_out += g[half:].tolist()
    assert abs(np.median(gaps_in + gaps_out) - want) < 0.03
    assert abs(np.mean(gaps_in) - np.mean(gaps_out)) < 0.03


def test_turning_rows_keep_the_usual_stitch_length():
    _frame, segs = _top_rows(_arch(14, 30))
    lens = np.array([math.dist(a, b) for sg in segs for a, b in zip(sg, sg[1:])])
    length = RULES["fill_stitch_mm"]
    assert abs(float(np.median(lens)) - length) < 0.2
    assert lens.max() <= length * turning.STITCH_STRETCH + 0.3


def test_turning_rows_cover_the_shape_and_stay_inside():
    poly = _swoosh()
    _frame, segs = _top_rows(poly)
    sewn = LineString([p for sg in segs for p in sg]).buffer(0.25)
    assert sewn.intersection(poly).area / poly.area > 0.95
    assert sewn.difference(poly.buffer(0.6)).area / poly.area < 0.02


def test_stitch_fill_uses_turning_rows_unless_the_shape_has_its_own_angle():
    poly = _arch(20, 28)
    turned = stitch.stitch_fill({"poly": poly, "color": 0, "kind": "fill"}, RULES, 18.0)
    fixed = stitch.stitch_fill({"poly": poly, "color": 0, "kind": "fill", "angle": 18.0},
                               RULES, 18.0)
    off = stitch.stitch_fill({"poly": poly, "color": 0, "kind": "fill"},
                             dict(RULES, turning_fill=False), 18.0)

    def round_share(segs):
        """Share of the longer stitches that run round the arch."""
        pts = np.array([p for sg in segs for p in sg])
        st = np.diff(pts, axis=0)
        mid = (pts[:-1] + pts[1:]) / 2
        keep = np.hypot(st[:, 0], st[:, 1]) > 2.0
        st, mid = st[keep], mid[keep]
        d = st / np.hypot(st[:, 0], st[:, 1])[:, None]
        radial = mid / np.hypot(mid[:, 0], mid[:, 1])[:, None]
        return float((np.abs((d * radial).sum(1)) < 0.2).mean())

    assert round_share(turned) > 0.6           # rows bend all the way round
    assert round_share(fixed) < 0.3            # one straight angle
    assert round_share(off) < 0.3


def test_a_fork_keeps_straight_rows():
    arms = [LineString([(0, 0), (0, -30)]), LineString([(0, 0), (-25, 20)]),
            LineString([(0, 0), (25, 20)])]
    y = arms[0].union(arms[1]).union(arms[2]).buffer(4.0)
    assert turning.frame_for(y) is None


def test_a_curved_band_with_spots_turns_and_leaves_the_spots_open():
    band = _arch(20, 30)
    spots = [Point(25 * math.cos(math.radians(a)), 25 * math.sin(math.radians(a))).buffer(1.5, 32)
             for a in (50, 75, 100, 125)]
    poly = band
    for s in spots:
        poly = poly.difference(s)
    assert len(poly.interiors) == 4
    _frame, segs = _top_rows(poly)
    pts = np.array([p for sg in segs for p in sg])
    for s in spots:          # needle points stay out of each spot (rows sew round it)
        assert not any(s.buffer(-0.3).contains(Point(p)) for p in pts)


def test_a_background_full_of_cut_outs_keeps_straight_rows():
    field = _arch(14, 34)
    for a in range(30, 160, 12):
        c = (24 * math.cos(math.radians(a)), 24 * math.sin(math.radians(a)))
        field = field.difference(box(c[0] - 2.5, c[1] - 2.5, c[0] + 2.5, c[1] + 2.5))
    assert 1.0 - field.area / Polygon(field.exterior).area > 0.1
    assert turning.frame_for(field) is None
