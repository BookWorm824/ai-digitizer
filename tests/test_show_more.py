"""Show more (roadmap Step 3): a part's own density, underlay, pull compensation and split
satin; start and end points; sew first / last and the color order; fixing an edge, the
knife, and drawing a part with the pen (safe settings chosen by its width)."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from shapely.geometry import LineString, Polygon, box

from app.config import RULES
from app.pipeline import edits, run_pipeline

IMAGES = Path(__file__).parent / "images"


@pytest.fixture(scope="module")
def badge(tmp_path_factory):
    data = (IMAGES / "logo_badge.png").read_bytes()
    return data, run_pipeline(data, tmp_path_factory.mktemp("plain"), "badge", debug=False)


def _redo(badge, tmp_path, *changes):
    data, _ = badge
    return run_pipeline(data, tmp_path, "badge", debug=False, edits=list(changes))


def _poly(a):
    r = a["ring"]
    return Polygon(list(zip(r[0::2], r[1::2]))).buffer(0)


def _at(area, ref, areas):
    shape = _poly(area)
    for o in areas:
        if o is not area and o["area"] < area["area"]:
            shape = shape.difference(_poly(o).buffer(0.3))
    p = shape.representative_point()
    return [p.x / ref, p.y / ref]


def _biggest(r, kind="fill"):
    return max((a for a in r["areas"] if a["kind"] == kind), key=lambda a: a["area"])


# ---------------------------------------------------------------- own settings

def test_every_part_shows_the_settings_it_is_sewn_with(badge):
    _, r = badge
    big = _biggest(r)
    assert big["own"]["spacing"] == pytest.approx(RULES["fill_spacing_mm"], abs=0.15)
    assert big["own"]["custom"] is False and big["own"]["underlay"] == "auto"


def test_a_more_open_fill_has_fewer_stitches(badge, tmp_path):
    _, r = badge
    big = _biggest(r)
    at = _at(big, r["ref"], r["areas"])
    after = _redo(badge, tmp_path, {"type": "settings", "at": at, "spacing": 0.6})
    mine = next(a for a in after["areas"] if a["i"] == big["i"])
    assert mine["own"]["custom"] and mine["own"]["spacing"] == 0.6
    assert after["stats"]["stitches"] < r["stats"]["stitches"] * 0.95


def test_settings_stay_inside_the_safe_limits():
    c = edits._settings({"spacing": 0.05, "pull": 4, "split": 30, "underlay": "bogus"})
    assert c == {"spacing": edits.SPACING_MM[0], "pull": edits.PULL_MM[1], "split": edits.SPLIT_MM[1]}


def test_no_underlay_sews_fewer_stitches(badge, tmp_path):
    _, r = badge
    big = _biggest(r)
    after = _redo(badge, tmp_path, {"type": "settings", "at": _at(big, r["ref"], r["areas"]),
                                    "underlay": "none"})
    assert after["stats"]["stitches"] < r["stats"]["stitches"]


# ---------------------------------------------------------------- start and end

def test_a_part_starts_where_its_start_point_is(badge, tmp_path):
    _, r = badge
    big = _biggest(r)
    ref = r["ref"]
    ring = list(zip(big["ring"][0::2], big["ring"][1::2]))
    want = ring[len(ring) // 3]
    after = _redo(badge, tmp_path, {"type": "ends", "at": _at(big, ref, r["areas"]),
                                    "start": [want[0] / ref, want[1] / ref]})
    mine = next(a for a in after["areas"] if a["i"] == big["i"])
    assert mine["pinned"] and math.dist(mine["start"], want) < 2.5


def test_a_line_runs_from_its_end_nearer_the_start():
    from app.pipeline import stitch
    o = {"kind": "run", "line": LineString([(0, 0), (10, 0)]), "entry": (9.5, 0.3)}
    assert stitch._toward_ends(o)["line"].coords[0] == (10.0, 0.0)


# ---------------------------------------------------------------- order

def test_colors_can_be_put_in_my_order(badge, tmp_path):
    _, r = badge
    hexes = [c["hex"] for c in r["colors"] if not c.get("label")]
    assert len(hexes) >= 2
    want = hexes[::-1]
    after = _redo(badge, tmp_path, {"type": "colororder", "hex": want})
    got = []
    for c in after["colors"]:
        if not c.get("label") and c["hex"] not in got:
            got.append(c["hex"])
    assert got[0] == want[0]


def test_sew_first_is_marked(badge, tmp_path):
    _, r = badge
    small = min((a for a in r["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    after = _redo(badge, tmp_path, {"type": "sew", "at": _at(small, r["ref"], r["areas"]),
                                    "when": "first"})
    assert any(a.get("sew") == "first" for a in after["areas"])


# ---------------------------------------------------------------- edges, knife, pen

def _classified():
    return {"objects": [{"kind": "fill", "color": 0, "poly": box(0, 0, 20, 10), "area_mm2": 200.0}],
            "order": [0], "rows": []}


def test_fix_an_edge_gives_the_part_a_new_outline():
    ring = [0, 0, 0.6, 0, 0.6, 0.6, 0, 0.6]                 # fractions of ref 20 = 12 mm square
    out, _, n = edits.apply(_classified(), [(10, 20, 30)],
                            [{"type": "reshape", "at": [0.25, 0.25], "ring": ring}], 20.0, RULES)
    assert n == 1 and out["objects"][0]["poly"].area == pytest.approx(144, rel=0.02)


def test_the_knife_cuts_off_the_side_away_from_keep():
    e = {"type": "cut", "at": [0.5, 0.25], "line": [0.75, -0.5, 0.75, 1.0], "keep": [0.25, 0.25]}
    out, _, n = edits.apply(_classified(), [(10, 20, 30)], [e], 20.0, RULES)
    poly = out["objects"][0]["poly"]
    assert n == 1 and poly.bounds[2] == pytest.approx(15.0, abs=0.05)


def test_a_knife_that_misses_says_so():
    e = {"type": "cut", "at": [0.5, 0.25], "line": [0.0, -1.0, 1.0, -1.0], "keep": [0.25, 0.25]}
    out, _, n = edits.apply(_classified(), [(10, 20, 30)], [e], 20.0, RULES)
    assert n == 0 and out["edit_notes"]


@pytest.mark.parametrize("width,kind", [(0.8, "run"), (3.0, "satin"), (14.0, "fill")])
def test_the_pen_picks_the_stitch_by_width(width, kind):
    e = {"type": "draw", "points": [1.2, 0.2, 2.0, 0.2, 2.0, 0.9], "closed": False,
         "width": width, "hex": "#ff0000"}
    out, palette, n = edits.apply(_classified(), [(10, 20, 30)], [e], 20.0, RULES)
    new = [o for o in out["objects"] if o.get("drawn")]
    assert n == 1 and new and all(o["kind"] == kind for o in new)
    assert (255, 0, 0) in palette


def test_the_pen_turns_a_corner_into_two_satin_columns():
    e = {"type": "draw", "points": [1.2, 0.2, 2.2, 0.2, 2.2, 1.2], "closed": False,
         "width": 3.0, "hex": "#ff0000"}
    out, _, _ = edits.apply(_classified(), [(10, 20, 30)], [e], 20.0, RULES)
    assert len([o for o in out["objects"] if o.get("drawn")]) == 2


def test_a_closed_drawing_becomes_a_part_and_can_replace_one():
    e = {"type": "draw", "points": [0.1, 0.1, 0.9, 0.1, 0.9, 0.4, 0.1, 0.4], "closed": True,
         "hex": "#00ff00", "replace": [0.5, 0.25]}
    out, _, n = edits.apply(_classified(), [(10, 20, 30)], [e], 20.0, RULES)
    assert n == 1 and len(out["objects"]) == 1 and out["objects"][0]["kind"] == "fill"


def test_drawn_parts_sew(badge, tmp_path):
    _, r = badge
    e = {"type": "draw", "points": [-0.4, -0.45, 0.4, -0.45], "closed": False, "width": 2.5,
         "hex": "#ff0000"}
    after = _redo(badge, tmp_path, e)
    assert after["edits_applied"] == 1 and after["stats"]["stitches"] > r["stats"]["stitches"]


def test_a_color_order_that_hides_a_color_says_so():
    from app.pipeline import buried_colors
    objs = [{"kind": "fill", "color": 0, "poly": box(0, 0, 30, 30)},
            {"kind": "fill", "color": 1, "poly": box(10, 10, 20, 20)}]     # sewn on top of 0
    palette = [(30, 70, 160), (200, 30, 40)]
    fine = buried_colors({"objects": objs, "order": [0, 1]}, palette, RULES)
    hidden = buried_colors({"objects": objs, "order": [1, 0], "auto_order": [0, 1]}, palette, RULES)
    assert fine == [] and "the red is sewn before the blue" in hidden[0]
