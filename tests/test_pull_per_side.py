"""Pull compensation per side (roadmap Step 5, training 12-10): an edge that lands on
stitching sewn earlier is held there, so it isn't pushed out (Wilcom's twin-sided example:
0 mm over the earlier fill, full on bare fabric); the change is blended along the edge."""

from __future__ import annotations

import numpy as np
from shapely.geometry import box
from shapely.prepared import prep

from app.config import RULES
from app.pipeline import stitch

R = dict(RULES, pull_comp_mm=0.4)


def _column(x0=0.0, x1=20.0, width=4.0):
    xs = np.linspace(x0, x1, 81)
    center = np.column_stack([xs, np.zeros_like(xs)])
    half = np.full(len(xs), width / 2)
    return {"kind": "satin", "color": 1, "center": center, "half": half,
            "left": center + [0, width / 2], "right": center - [0, width / 2],
            "underlay": "none"}


def _reach(pts, x_lo, x_hi):
    a = np.asarray(pts)
    m = (a[:, 0] >= x_lo) & (a[:, 0] <= x_hi)
    return float(np.abs(a[m, 1]).max())


def test_satin_edge_over_earlier_stitching_gets_no_push():
    earlier = box(-5, -10, 8, 10)                     # sewn before, under the left part
    plain = stitch.stitch_satin(_column(), R)[0]
    held = stitch.stitch_satin(dict(_column(), _held=prep(earlier.buffer(-0.5))), R)[0]
    assert _reach(plain, 1, 5) > 2.15                 # pushed out past the 2 mm edge
    assert _reach(held, 1, 5) < 2.03                  # held: stays on the edge
    assert abs(_reach(held, 15, 19) - _reach(plain, 15, 19)) < 0.01   # bare fabric: same


def test_the_change_is_blended_not_a_step():
    rail = np.column_stack([np.linspace(0, 20, 81), np.zeros(81)])
    cum = np.linspace(0, 20, 81)
    f = stitch._support_factor(rail, cum, prep(box(-1, -1, 10, 1)))
    assert f[0] == 0.0 and abs(f[-1] - 1.0) < 1e-9
    assert np.all(np.diff(f) >= -1e-9) and np.max(np.diff(f)) < 0.2


def test_fill_rows_are_not_lengthened_onto_earlier_stitching():
    poly = box(0, 0, 10, 10)
    hold = prep(box(-5, -5, 1.0, 15).buffer(-0.5))    # earlier fill reaching under the left edge
    segs = stitch.fill_segments(poly, 0.0, 0.4, 3.0, extend=0.3, hold=hold)
    pts = np.array([p for s in segs for p in s])
    assert pts[:, 0].min() > -0.05                    # left ends stay on the edge
    assert pts[:, 0].max() > 10.2                     # right ends are lengthened as usual
