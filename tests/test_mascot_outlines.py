"""Round 15, mascot outlines (training 12-17): the bold black outlines of a mascot or
cartoon are drawn by hand, with a line that swells, thins to a point and runs into solid
black. They are sewn the way they were drawn: every line a satin of its drawn width, solid
black filled, strokes stopping just under the stroke they meet, and the whole outline as
one connected path with its travel hidden under lines not sewn yet. An outline drawn at one
even width is still sewn as even lines down the middle."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from app import config
from app.pipeline import classify, sequence, stitch, validate

RULES = dict(config.RULES)
PALETTE = [(0, 0, 0), (250, 200, 30), (20, 110, 60)]


def _oval(cx, cy, rx, ry):
    return scale(Point(cx, cy).buffer(1.0, quad_segs=24), rx, ry)


def _mascot(even: bool = False, mouth: bool = True):
    """A bear's head about 45 x 55 mm: a yellow face and two green ears inside black
    outlines. Drawn by hand (`even` False) the outline is 1.4 mm at the top and 3.4 mm under
    the chin, four cheek stripes taper from 3.2 mm to a point, and the dark of the mouth
    runs into the chin's outline. Returns (the traced layers, the stripes, the mouth)."""
    head_o = _oval(30, 30, 22, 24)
    head_i = _oval(30, 30, 20.2, 22.2) if even else _oval(30, 29, 20, 21.6)
    ears_o = [_oval(x, 8, 9, 9) for x in (12, 48)]
    ears_i = [_oval(x, 8, 7.2, 7.2) if even else _oval(x, 7.5, 7.3, 7.3) for x in (12, 48)]
    green = unary_union(ears_i).difference(head_o)
    black = unary_union([head_o] + ears_o).difference(unary_union([head_i, green]))
    stripes, dark = [], None
    if not even:
        for y in (22, 29):
            stripes.append(Polygon([(9.5, y), (9.5, y + 3.2), (22, y + 1.6)]))
            stripes.append(Polygon([(50.5, y), (50.5, y + 3.2), (38, y + 1.6)]))
        if mouth:
            dark = _oval(30, 48, 5.5, 3.3)
    black = unary_union([black] + stripes + ([dark] if dark is not None else [])).buffer(0)
    yellow = head_i.difference(black).buffer(0)

    def polys(g):
        return [q for q in getattr(g, "geoms", [g]) if q.area > 0.1]
    layers = [{"color": 0, "rgb": PALETTE[0], "polys": polys(black)},
              {"color": 1, "rgb": PALETTE[1], "polys": polys(yellow)},
              {"color": 2, "rgb": PALETTE[2], "polys": polys(green)}]
    return {"layers": layers, "bounds": unary_union([black, yellow, green]).bounds}, stripes, dark


def _black(classified):
    return [o for o in classified["objects"] if o["color"] == 0]


def _shape(o):
    return o["poly"] if o["kind"] == "fill" else o["outline"]


def test_a_hand_drawn_outline_is_sewn_as_it_was_drawn():
    vec, stripes, dark = _mascot()
    black = _black(classify.run(vec, RULES))
    assert {o["kind"] for o in black} == {"fill", "satin"}        # no even centre lines
    assert all(o.get("web") for o in black)
    assert len({o["web"] for o in black}) == 1                    # one piece of sewing
    # the line keeps its drawn width: thin on top of the head, heavy under the chin
    widths = np.concatenate([2 * o["half"] for o in black if o["kind"] == "satin"])
    assert np.percentile(widths, 90) > 1.6 * np.percentile(widths, 10)
    assert widths.max() < RULES["satin_max_mm"]
    # every cheek stripe is there, base to tip
    sewn = unary_union([_shape(o) for o in black])
    for stripe in stripes:
        assert sewn.intersection(stripe).area > 0.8 * stripe.area
        tip = Point(stripe.exterior.coords[2])
        assert sewn.distance(tip) < 2.0
    # the dark of the mouth is solid black: a fill, not satin columns fanned round it
    fills = unary_union([o["poly"] for o in black if o["kind"] == "fill"])
    assert fills.intersection(dark).area > 0.9 * dark.area


def test_an_outline_of_one_even_width_is_sewn_as_before():
    vec, _stripes, _dark = _mascot(even=True)
    black = _black(classify.run(vec, RULES))
    assert not any(o.get("web") for o in black)
    assert all(o["kind"] == "run" for o in black)                 # even lines down the middle


def test_line_art_that_outlines_no_colors_is_left_alone():
    # a drawing of lines only (a building): nothing inside them is another color
    vec, _stripes, _dark = _mascot(mouth=False)
    vec = {"layers": vec["layers"][:1], "bounds": vec["bounds"]}
    assert not any(o.get("web") for o in _black(classify.run(vec, RULES)))


def test_the_width_test():
    even = LineString([(0, 0), (30, 0)]).buffer(1.0, cap_style=2)
    med, lo, hi = classify.ink_width(even)
    assert abs(med - 2.0) < 0.3 and hi < classify.INK_VARY * lo
    wedge = Polygon([(0, -2), (0, 2), (30, 0.3), (30, -0.3)])     # 4 mm down to 0.6 mm
    med, lo, hi = classify.ink_width(wedge)
    assert hi > classify.INK_VARY * lo


def _column(center, half):
    c = np.asarray(center, float)
    h = np.full(len(c), half)
    d = np.gradient(c, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], axis=1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    left, right = c + nrm * h[:, None], c - nrm * h[:, None]
    return {"center": c, "half": h, "left": left, "right": right, "push": (True, True),
            "outline": classify.column_outline(c, h, left, right)}


def test_a_stroke_stops_just_under_the_stroke_it_meets():
    bar = _column([(x, 0.0) for x in np.arange(0, 30.01, 0.25)], 1.5)
    stem = _column([(15.0, y) for y in np.arange(0, 12.01, 0.25)], 1.0)   # reaches the bar's middle
    out = classify._ends_under([stem, bar])
    stem2, bar2 = out
    assert len(bar2["center"]) == len(bar["center"])              # the long stroke runs through
    end = stem2["center"][0]
    # the stem's end is under the bar's edge (1.5 mm from its middle), not at its middle
    assert 1.5 - classify.INK_TUCK_MM - 0.3 <= end[1] <= 1.5 - classify.INK_TUCK_MM + 0.3
    assert stem2["push"] == (False, True)                         # a tucked end is not shortened
    assert tuple(stem2["center"][-1]) == (15.0, 12.0)             # the free end is untouched


def _sewn(center, half=1.0, kind="satin"):
    """A stand-in for a sewn column: a centre run out and the satin back, so it starts and
    ends at the same end, either end (`alt`)."""
    line = LineString(center)
    out, back = list(center), list(center)[::-1]
    return {"kind": kind, "color": 0, "shape": line.buffer(half, cap_style=2),
            "segments": [out + back], "alt": [back + out], "src": None}


def test_the_web_is_walked_branch_by_branch_to_the_trunk():
    bar = _sewn([(0, 0), (40, 0)], 1.5)                 # the trunk
    stem = _sewn([(10, 1.2), (10, 15)])                 # runs into the bar
    twig = _sewn([(10.8, 9), (20, 9)], 0.6)             # runs into the stem
    other = _sewn([(30, 1.2), (30, 12)])                # a second stem on the bar
    out, pos = sequence.web_order([bar, twig, other, stem], (30.0, 12.0))
    shapes = [s for _sg, s in out]
    assert shapes[-1] is bar["shape"]                             # the trunk last
    assert shapes.index(twig["shape"]) < shapes.index(stem["shape"])
    assert shapes[0] is other["shape"]                            # the nearest branch first
    # every branch ends against the line it hangs off, which is sewn after it
    by_shape = {id(s): sg for sg, s in out}
    for part, onto in ((twig, stem), (stem, bar), (other, bar)):
        assert onto["shape"].distance(Point(by_shape[id(part["shape"])][-1])) < 0.5


def test_a_line_hangs_off_the_line_its_end_runs_into():
    # a short bar with a long stem on it: the stem's end runs into the bar's middle, so the
    # stem is sewn first even though it is the bigger of the two
    bar = _sewn([(0, 0), (8, 0)], 1.0)
    stem = _sewn([(4, 0.8), (4, 30)], 1.0)
    out, _pos = sequence.web_order([stem, bar], None)
    assert [s for _sg, s in out] == [stem["shape"], bar["shape"]]
    assert bar["shape"].distance(Point(out[0][0][-1])) < 0.5


def test_a_solid_part_is_sewn_before_the_first_line_onto_it():
    bar = _sewn([(0, 0), (40, 0)], 1.5)
    stem = _sewn([(10, 1.2), (10, 15)])
    blob = {"kind": "fill", "color": 0, "shape": box(7, 14, 13, 20), "src": None, "reversible": False,
            "segments": [[(7.0, 14.0), (13.0, 20.0)]]}
    out, _pos = sequence.web_order([bar, blob, stem], None)
    assert [s for _sg, s in out] == [blob["shape"], stem["shape"], bar["shape"]]


def _plan(vec):
    classified = classify.run(vec, RULES)
    sewn = stitch.run(classified, RULES)
    return sequence.run(sewn, PALETTE, RULES, classified["order"])


def test_the_outline_sews_as_one_path():
    plan = _plan(_mascot()[0])
    black = next(b for b in plan["blocks"] if b["color"] == 0)
    assert len(black["segments"]) <= 2            # 14 parts, at most one trim between them
    assert plan["trims"] <= 3


def test_no_thread_piles_up_where_the_strokes_meet():
    plan = _plan(_mascot()[0])
    assert validate.dense_spots(plan, validate.DENSE_LAYERS) == []


def test_travel_inside_the_outline_stays_under_it():
    # every stitch of the black lies on the drawn black (a little over its edge for pull)
    vec, _stripes, _dark = _mascot()
    drawn = unary_union(vec["layers"][0]["polys"]).buffer(1.0)
    black = next(b for b in _plan(vec)["blocks"] if b["color"] == 0)
    for sg in black["segments"]:
        assert LineString(sg).difference(drawn).length < 1.0


def test_the_color_limit_is_not_lowered_to_the_colors_used():
    # (web/app.js) a design that comes back with fewer colors than allowed, white teeth left
    # as bare fabric say, used to lower the limit to that number: the next change then
    # squeezed two real colors into one (a green letter turned black)
    js = (Path(__file__).parent.parent / "web" / "app.js").read_text(encoding="utf-8")
    assert "state.colors = s.colors" not in js
    assert "state.colorsUsed = s.colors" in js
