"""Stitches holding satin joins (Embroidery Legacy's "paranoid underlay", training 12-14):
where a letter stroke tucks under another, a short zigzag across the seam is sewn first,
reaching into both strokes, so the two don't pull apart and show the fabric."""

import numpy as np
from shapely.geometry import Point
from shapely.ops import unary_union

from app import config
from app.pipeline import lettering as L, stitch

R = config.rules_for("tshirt")


def _satins(text, h):
    pls = L.layout(text, h, 0, 0, "block")
    return [o for o in L.objects(pls, 0, R, "block", L.text_style(h), group=0, row=0)
            if o["kind"] == "satin"]


def test_an_h_crossbar_is_held_at_both_stems():
    objs = _satins("H", 18.0)
    bar = next(o for o in objs if o.get("joins") and None not in o["joins"])
    stems = [o for o in objs if o is not bar]
    stem_area = unary_union([o["outline"] for o in stems])
    pts = stitch.stitch_satin(bar, R)[0]
    for end, depth in ((0, bar["joins"][0]), (-1, bar["joins"][1])):
        patch = stitch._join_patch(bar["center"], bar["half"], end, depth)
        assert len(patch) == stitch.JOIN_PATCH_POINTS
        assert all(p in pts for p in patch)
        under = [stem_area.buffer(-0.05).contains(Point(p)) for p in patch]
        assert any(under) and not all(under)         # it crosses the seam, half under the stem
    # the crossbar is sewn before the stems it tucks under, so the stitches are covered
    pos = {id(o): k for k, o in enumerate(objs)}
    assert pos[id(bar)] < min(pos[id(s)] for s in stems)


def test_the_stitches_are_sewn_before_the_top_stitching():
    bar = next(o for o in _satins("H", 18.0) if o.get("joins") and None not in o["joins"])
    for o in (bar, stitch.reverse_satin(bar)):
        pts = stitch.stitch_satin(o, R)[0]
        bare = stitch.stitch_satin(dict(o, joins=None), R)[0]
        top = len(bare) // 2                        # the top stitching is the latter part
        for end in (0, -1):
            for p in stitch._join_patch(o["center"], o["half"], end, o["joins"][end]):
                assert pts.index(p) < len(pts) - top


def test_narrow_letters_get_none():
    for o in _satins("HEAR", 10.0):                  # strokes about 1.4 mm wide
        assert stitch.stitch_satin(o, R) == stitch.stitch_satin(dict(o, joins=None), R)


def test_only_tucked_ends_are_marked():
    marks = [o.get("joins") for o in _satins("ILT", 18.0)]
    assert all(m is None or m == (None, None) for m in marks)   # no stroke tucks in I, L, T
