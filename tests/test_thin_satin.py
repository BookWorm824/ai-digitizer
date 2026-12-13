"""Satin at least 1 mm (Embroidery Legacy training 12-12): a satin stitch shorter than 1 mm
sinks into the fabric and can break thread, so where a column is narrower its stitches are
tilted along it until each crossing is 1 mm long, and small letters are never a satin
narrower than 1 mm."""

import numpy as np
from shapely.geometry import Polygon

from app import config
from app.pipeline import classify, lettering, stitch

R = config.rules_for("cotton")


def _crossings(width, length=6.0):
    c = np.column_stack([np.linspace(0, length, 25), np.zeros(25)])
    o = {"kind": "satin", "center": c, "half": np.full(25, width / 2), "underlay": "none"}
    pts = np.array(stitch.stitch_satin(o, R)[0])
    return pts, np.hypot(*np.diff(pts, axis=0).T)


def test_a_thin_column_is_tilted_so_each_stitch_across_is_1_mm():
    pts, d = _crossings(0.6)
    forward = d[0::2]                                # rail to rail, the way the column leans
    assert forward.min() >= 0.99
    assert d.min() > 0.6                             # the return is never shorter than across
    assert pts[:, 0].min() >= -1e-6 and pts[:, 0].max() <= 6.0 + 1e-6   # stays in the column


def test_a_column_wide_enough_is_sewn_straight_across():
    pts, d = _crossings(2.0)
    along = np.abs(np.diff(pts[:, 0]))
    assert along.max() < 0.35                        # half a stitch spacing, not tilted


def test_a_tapering_end_keeps_its_stitches_1_mm_long():
    # a long thin wedge, wide at one end, pointed at the other
    wedge = Polygon([(0, 0), (20, 1.5), (20, 3.5), (0, 2.0)]).union(
        Polygon([(20, 1.5), (30, 2.5), (20, 3.5)]))
    cols = classify.columns(wedge)
    assert cols
    for col in cols:
        obj = {"kind": "satin", "center": col["center"], "half": col["half"],
               "left": col.get("left"), "right": col.get("right"), "underlay": "none"}
        pts = np.array(stitch.stitch_satin(obj, R)[0])
        d = np.hypot(*np.diff(pts, axis=0).T)
        assert d[0::2].min() >= 0.99 or d[1::2].min() >= 0.99


def test_small_letters_are_never_a_satin_under_1_mm():
    for h in (4.0, 4.5, 5.0):
        pls = lettering.layout("HIT", h, 0.0, 0.0, "block")
        narrow = [lettering._as_narrow(pl) for pl in pls]
        assert min(pl.w for pl in narrow) >= 1.0 - 1e-9


def _blade_column():
    blade = Polygon([(0, 1.6), (9, 0.2), (9, 3.0)])   # tapers to a point at x = 0
    (col,) = classify.columns(blade)
    return {"kind": "satin", "center": col["center"], "half": col["half"], "left": col["left"],
            "right": col["right"], "push": col["push"], "tips": col["tips"]}


def test_a_point_past_the_satin_is_sewn_as_a_run_to_the_tip():
    """Satin starts where the shape is wide enough; the thinner point is a run out to the
    tip and back (Embroidery Legacy: run out to the tip, never a needle-sharp satin)."""
    obj = _blade_column()
    assert obj["tips"][0] is None and obj["tips"][1] is not None   # only the pointed end
    for o in (obj, stitch.reverse_satin(obj)):
        pts = np.array(stitch.stitch_satin(o, R)[0])
        assert pts[:, 0].min() < 0.4                   # reaches the point
        assert pts[0][0] > 1.5 and pts[-1][0] > 1.5    # the thread starts and ends in the satin


def test_a_flat_end_gets_no_tip():
    cols = classify.columns(Polygon([(0, 0), (20, 0), (20, 3), (0, 3)]))
    assert all(c["tips"] == (None, None) for c in cols)


def test_a_column_sewn_from_its_other_end_swaps_everything_with_it():
    obj = dict(_blade_column(), comp_left=0.0)
    r = stitch.reverse_satin(obj)
    assert r["tips"] == obj["tips"][::-1] and r["push"] == obj["push"][::-1]
    assert r["comp_right"] == 0.0 and "comp_left" not in r
    assert np.allclose(r["left"], obj["right"][::-1])
