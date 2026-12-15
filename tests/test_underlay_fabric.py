"""Underlay by fabric (Embroidery Legacy round 4, training 12-14):
fill underlay rows at least 3 mm apart (closer is "a waste of stitches", nf-5dk6JKTY 6:20);
on knits the fill underlay is turned a little off square so it doesn't sink into the knit's
lines (nLnYwLh9e44 13:40); on knits and soft caps satins get a zigzag underlay instead of
runs round their edges, which show outside the column there (2P68985-Zak 45:05)."""

import math

import numpy as np
import pytest
from shapely.geometry import LineString, box

from app import config
from app.pipeline import stitch

KNITS = ("tshirt", "polo", "hoodie", "fleece", "beanie")


def _column(w, length=20.0):
    c = np.stack([np.linspace(0, length, 41), np.zeros(41)], 1)
    return {"kind": "satin", "center": c, "half": np.full(41, w / 2), "width_mm": w,
            "outline": LineString(c).buffer(w / 2, cap_style=2)}


def _underlay(obj, rules):
    pts = stitch.stitch_satin(obj, rules)[0]
    bare = stitch.stitch_satin(dict(obj, underlay="none"), rules)[0]
    assert pts[len(pts) - len(bare):] == bare or len(pts) > len(bare)
    return np.array(pts[: len(pts) - len(bare)])


def _same_side_share(u):
    side = np.sign(np.round(u[:, 1], 3))
    return float(np.mean(side[1:] == side[:-1]))


@pytest.mark.parametrize("fabric", [p for p in config.fabrics()])
def test_fill_underlay_rows_are_at_least_3mm_apart(fabric):
    r = config.rules_for(fabric)
    assert r["underlay_spacing_mm"] == 0 or r["underlay_spacing_mm"] >= 3.0


@pytest.mark.parametrize("fabric", KNITS)
def test_knits_get_zigzag_satin_underlay(fabric):
    r = config.rules_for(fabric)
    for w in (3.0, 5.0):                            # medium and wide columns
        u = _underlay(_column(w), r)
        assert len(u) > 10 and _same_side_share(u) < 0.1   # side to side, not along an edge


@pytest.mark.parametrize("fabric", ("denim", "hat", "cotton"))
def test_stable_fabrics_and_stiff_caps_keep_edge_runs(fabric):
    u = _underlay(_column(3.0), config.rules_for(fabric))
    assert _same_side_share(u) > 0.9


def test_soft_caps_get_zigzag_too():
    assert _same_side_share(_underlay(_column(3.0), config.rules_for("softhat"))) < 0.1


def test_a_wide_column_gets_a_second_pass_crossing_the_first():
    r = config.rules_for("tshirt")
    u = [tuple(p) for p in _underlay(_column(5.0), r)]
    half = len(u) // 2
    there, back = set(u[:half]), set(u[half:])
    assert len(there & back) <= 2                   # not the same stitches sewn back over
    assert math.dist(u[0], (0, 0)) < 3 and math.dist(u[-1], (0, 0)) < 3  # ends where it began


def test_a_narrow_column_on_a_knit_still_gets_a_centre_run():
    u = _underlay(_column(2.0), config.rules_for("tshirt"))
    assert np.allclose(u[:, 1], 0.0)


def test_the_users_own_choice_wins():
    o = dict(_column(3.0), underlay="edge")
    assert _same_side_share(_underlay(o, config.rules_for("tshirt"))) > 0.9
    o = dict(_column(3.0), custom={"underlay": "zigzag"})
    o2, r2 = stitch.own_settings(o, config.rules_for("denim"))
    assert _same_side_share(_underlay(o2, r2)) < 0.1


def _row_angles(seg):
    """Directions (0-180 degrees) of the longer straight stitches."""
    out = []
    for a, b in zip(seg[:-1], seg[1:]):
        if math.dist(a, b) > 1.0:
            out.append(round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180.0))
    return out


@pytest.mark.parametrize("fill_angle", [0.0, 30.0, 90.0])
def test_knit_fill_underlay_is_turned_off_square(fill_angle):
    poly = box(0, 0, 30, 30)
    obj = {"kind": "fill", "poly": poly, "angle": fill_angle}
    knit = dict(config.rules_for("tshirt"), underlay_edge_run=False, turning_fill=False)
    flat = dict(knit, underlay_turn_deg=0.0)
    want = stitch.underlay_angle(fill_angle, 15.0) % 180.0
    square = (fill_angle + 90.0) % 180.0

    def under_angles(rules):
        seg = stitch.stitch_fill(obj, rules, fill_angle)[0]
        top = stitch.stitch_fill(obj, dict(rules, underlay=False), fill_angle)[0]
        return _row_angles(seg[: len(seg) - len(top)])

    def near(angles, a):
        return sum(1 for x in angles if min(abs(x - a), 180 - abs(x - a)) <= 2) / len(angles)

    assert near(under_angles(knit), want) > 0.6
    assert near(under_angles(flat), square) > 0.6
    # turned away from the knit's up-and-down lines, never toward them
    off_upright = lambda a: abs(a % 180.0 - 90.0)
    other = (2 * square - want) % 180.0                 # the turn the other way
    assert off_upright(want) >= off_upright(other)
    if fill_angle == 0.0:
        assert abs(want - square) == 15.0


def test_wovens_keep_square_underlay():
    assert config.rules_for("denim")["underlay_turn_deg"] == 0.0
    assert stitch.underlay_angle(0.0, 0.0) == 90.0
