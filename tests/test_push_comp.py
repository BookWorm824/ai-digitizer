"""Push compensation: satin stitches push the fabric outward at a column's open ends, so a
free end is sewn a little short (Embroidery Legacy training 12-12: "cut open ends short by
about one stitch"; the dancing baseline). Ends that join another stroke keep their length."""

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

from app import config
from app.pipeline import classify, lettering, stitch

R = config.rules_for("cotton")
OFF = config.rules_for("cotton", {"push_comp_mm": 0.0})


def _column(width, push):
    c = np.column_stack([np.linspace(0, 10, 41), np.zeros(41)])
    return {"kind": "satin", "center": c, "half": np.full(41, width / 2), "push": push,
            "underlay": "none"}


def _x_range(obj, rules=R):
    pts = np.array(stitch.stitch_satin(obj, rules)[0])
    return float(pts[:, 0].min()), float(pts[:, 0].max())


def test_a_free_end_is_sewn_short_and_a_joined_end_is_not():
    lo, hi = _x_range(_column(3.0, (True, False)))
    assert abs(lo - 0.2) < 0.02
    assert abs(hi - 10.0) < 0.02


def test_no_flag_or_no_push_leaves_the_column_as_drawn():
    assert _x_range(_column(3.0, None)) == (0.0, 10.0)
    assert _x_range(_column(3.0, (True, True)), OFF) == (0.0, 10.0)


def test_a_narrow_column_pushes_less():
    lo, hi = _x_range(_column(1.0, (True, True)))
    assert abs(lo - 0.1) < 0.02 and abs(hi - 9.9) < 0.02


def test_traced_columns_flag_only_the_ends_where_the_shape_stops():
    assert [c["push"] for c in classify.columns(box(0, 0, 20, 3))] == [(True, True)]
    T = unary_union([box(0, 12, 20, 15), box(8.5, 0, 11.5, 15)])
    pushes = sorted(c["push"] for c in classify.columns(T))
    assert pushes == [(True, False), (True, True)]   # the stem's top tucks under the bar


def _letter_satins(text, rules):
    pls = lettering.layout(text, 10.0, 0.0, 0.0, "block")
    objs = lettering.objects(pls, 0, rules, "block", lettering.text_style(10.0), group=0, row=0)
    return [o for o in objs if o["kind"] == "satin"]


def test_letter_stems_end_short_of_the_baseline_and_cap_line():
    """An I sewn to its full height comes out taller than the E beside it (whose stem ends
    under its arms): each free end moves in by the push amount."""
    (on,), (off,) = _letter_satins("I", R), _letter_satins("I", OFF)
    a = np.array(stitch.stitch_satin(on, R)[0])
    b = np.array(stitch.stitch_satin(off, OFF)[0])
    span_on, span_off = np.ptp(a[:, 1]), np.ptp(b[:, 1])
    assert 0.15 < span_off - span_on < 0.45


def test_letter_arms_keep_the_end_that_joins_the_stem():
    pushes = [o.get("push") for o in _letter_satins("E", R)]
    assert pushes.count((False, True)) == 3      # three arms: free at the right, joined at left
