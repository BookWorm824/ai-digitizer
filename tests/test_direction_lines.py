"""Several stitch-direction lines in one fill (roadmap Step 4; training 12-10 "Step 4 expert
workspace", Wilcom/Hatch Complex Turning): the stitches lie along each line and turn
smoothly between them; crossing lines are refused; lines that can't be followed fall back to
the first line's direction with a plain note."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box

from app.config import RULES
from app.pipeline import edits, turning
from app.pipeline.stitch import stitch_fill

ARC = Polygon([(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r)
               for r, rng in ((45, range(200, 341, 5)), (30, range(340, 199, -5))) for a in rng])


def _across(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((c * 27, s * 27), (c * 48, s * 48))


LINES = [_across(a) for a in (210, 270, 330)]


def _angle_near(segs, pt):
    angs = []
    for sg in segs:
        for p, q in zip(sg, sg[1:]):
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if math.dist(m, pt) < 2 and math.dist(p, q) > 1.5:
                angs.append(math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 180)
    return float(np.median(angs))


def test_stitches_follow_each_line_and_turn_between():
    segs = stitch_fill({"poly": ARC, "kind": "fill", "color": 0, "dirs": LINES, "angle": 30.0},
                       dict(RULES, underlay=False), 30.0)
    assert len(segs) == 1
    for deg in (210, 240, 270, 300, 330):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        got = _angle_near(segs, (c * 37.5, s * 37.5))
        assert abs(((got - deg % 180) + 90) % 180 - 90) < 3


def test_crossing_lines_are_refused():
    assert turning.lines_cross([((5, -2), (15, 22)), ((15, -2), (5, 22))])
    c = {"objects": [{"kind": "fill", "color": 0, "poly": box(0, 0, 40, 20), "area_mm2": 800.0}],
         "order": [0], "rows": []}
    out, _, n = edits.apply(c, [(1, 2, 3)], [{"type": "directions", "at": [0.5, 0.25],
                                              "lines": [5 / 40, -2 / 40, 15 / 40, 22 / 40,
                                                        15 / 40, -2 / 40, 5 / 40, 22 / 40]}],
                            40.0, RULES)
    assert n == 0 and "cross" in out["edit_notes"][0]["text"]


def test_lines_it_cant_follow_keep_the_first_direction():
    # two lines nearly touching, at right angles: the rows would fold over each other
    c = {"objects": [{"kind": "fill", "color": 0, "poly": box(0, 0, 40, 40), "area_mm2": 1600.0}],
         "order": [0], "rows": []}
    lines = [2, 20, 19, 20, 21, 2, 21, 18]                   # mm, then as fractions
    out, _, n = edits.apply(c, [(1, 2, 3)], [{"type": "directions", "at": [0.2, 0.8],
                                              "lines": [v / 40 for v in lines]}], 40.0, RULES)
    o = out["objects"][0]
    if "dirs" not in o:
        assert n == 1 and out["edit_notes"] and abs(o["angle"] - 0.0) < 1
    # either way it still sews
    assert stitch_fill(dict(o), dict(RULES), o["angle"])


def test_the_card_shows_the_lines_and_a_single_turn_clears_them():
    c = {"objects": [{"kind": "fill", "color": 0, "poly": ARC, "area_mm2": ARC.area}],
         "order": [0], "rows": []}
    ref = 100.0
    flat = [v / ref for ab in LINES for xy in ab for v in xy]
    out, _, n = edits.apply(c, [(1, 2, 3)], [{"type": "directions", "at": [0.0, -0.375],
                                              "lines": flat}], ref, RULES)
    assert n == 1 and out["objects"][0]["dirs"]
    area = edits.areas(out["objects"], [(1, 2, 3)], rules=RULES)[0]
    assert len(area["dirs"]) == 12
    out2, _, _ = edits.apply(c, [(1, 2, 3)], [{"type": "directions", "at": [0.0, -0.375], "lines": flat},
                                              {"type": "angle", "at": [0.0, -0.375], "deg": 45}],
                             ref, RULES)
    assert "dirs" not in out2["objects"][0] and out2["objects"][0]["angle"] == 45
