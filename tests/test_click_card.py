"""The click card (roadmap Step 2): click a part, then choose how it is sewn (satin, fill,
outline only, not at all) or turn its stitches. Choices that would sew badly are offered
with a plain reason instead, and a choice that can't be done is reported, never fatal."""

from __future__ import annotations

from pathlib import Path

import pytest
from shapely.geometry import Polygon

from app.pipeline import edits, run_pipeline

IMAGES = Path(__file__).parent / "images"


@pytest.fixture(scope="module")
def badge(tmp_path_factory):
    data = (IMAGES / "logo_badge.png").read_bytes()
    return data, run_pipeline(data, tmp_path_factory.mktemp("plain"), "badge", debug=False)


def _poly(area):
    r = area["ring"]
    return Polygon(list(zip(r[0::2], r[1::2]))).buffer(0)


def _at(area, ref, areas=()):
    """A point inside an area and outside the smaller ones lying on it (a click picks the
    smallest thing under it), as the screens send it: a fraction of the design size."""
    shape = _poly(area)
    for o in areas:
        if o is not area and o["area"] < area["area"]:
            shape = shape.difference(_poly(o).buffer(0.3))
    p = shape.representative_point()
    return [p.x / ref, p.y / ref]


def _pick(result, kind, lo, hi):
    found = [a for a in result["areas"] if a["kind"] == kind and lo <= a["width"] <= hi
             and not a["looks"].get("fill" if kind == "satin" else "satin")]
    assert found, f"no {kind} between {lo} and {hi} mm"
    return max(found, key=lambda a: a["area"])


def _again(badge, tmp_path, edit):
    data, _ = badge
    return run_pipeline(data, tmp_path, "badge", debug=False, edits=[edit])


def test_every_area_says_how_it_is_sewn_and_what_else_it_offers(badge):
    _, r = badge
    for a in r["areas"]:
        assert a["look"] in ("fill", "satin", "line", "outline")
        assert set(a["looks"]) == {"satin", "fill", "outline", "applique"} and a["width"] >= 0
        for why in a["looks"].values():
            assert why is None or (isinstance(why, str) and len(why) < 110)
        if a["kind"] == "fill" and "angle" in a:
            assert 0 <= a["angle"] < 180


def test_a_satin_part_can_be_filled_instead(badge, tmp_path):
    _, plain = badge
    col = _pick(plain, "satin", 3.0, 8.0)
    r = _again(badge, tmp_path, {"type": "look", "at": _at(col, plain["ref"], plain["areas"]), "look": "fill"})
    assert r["edits_applied"] == 1 and not r["edit_notes"]
    assert sum(a["kind"] == "satin" for a in r["areas"]) < sum(a["kind"] == "satin" for a in plain["areas"])


def test_a_narrow_filled_part_can_be_satin(badge, tmp_path):
    _, plain = badge
    part = _pick(plain, "fill", 3.0, 7.0)
    r = _again(badge, tmp_path, {"type": "look", "at": _at(part, plain["ref"], plain["areas"]), "look": "satin"})
    # either it became satin, or it says plainly why it couldn't
    if r["edits_applied"]:
        assert sum(a["kind"] == "satin" for a in r["areas"]) > sum(a["kind"] == "satin" for a in plain["areas"])
    else:
        assert r["edit_notes"] and "satin" in r["edit_notes"][0]["text"]


def test_too_wide_for_satin_is_refused_with_a_reason(badge, tmp_path):
    _, plain = badge
    wide = max(plain["areas"], key=lambda a: a["width"] if a["kind"] == "fill" else 0)
    assert wide["width"] > edits.SATIN_HAND_MAX_MM and "Too wide" in wide["looks"]["satin"]
    r = _again(badge, tmp_path, {"type": "look", "at": _at(wide, plain["ref"], plain["areas"]), "look": "satin"})
    assert r["edits_applied"] == 0 and "Too wide" in r["edit_notes"][0]["text"]
    assert r["stats"]["stitches"] == plain["stats"]["stitches"]


def test_dont_sew_leaves_a_part_out(badge, tmp_path):
    _, plain = badge
    part = _pick(plain, "fill", 3.0, 30.0)
    r = _again(badge, tmp_path, {"type": "look", "at": _at(part, plain["ref"], plain["areas"]), "look": "omit"})
    assert r["edits_applied"] == 1 and len(r["areas"]) == len(plain["areas"]) - 1


def test_turning_the_stitches_changes_a_fill_and_is_reported(badge, tmp_path):
    _, plain = badge
    part = _pick(plain, "fill", 5.0, 30.0)
    turned = (part["angle"] + 90) % 180
    r = _again(badge, tmp_path, {"type": "angle", "at": _at(part, plain["ref"], plain["areas"]), "deg": turned})
    assert r["edits_applied"] == 1
    same = [a for a in r["areas"] if a["kind"] == "fill" and abs(a["area"] - part["area"]) < 1]
    assert same and same[0]["angle"] == pytest.approx(turned) and not same[0].get("auto")
    assert r["blocks"] != plain["blocks"]


def test_satin_cant_be_turned_and_says_why(badge, tmp_path):
    _, plain = badge
    col = _pick(plain, "satin", 3.0, 8.0)
    r = _again(badge, tmp_path, {"type": "angle", "at": _at(col, plain["ref"], plain["areas"]), "deg": 45})
    assert r["edits_applied"] == 0 and "Satin follows its own shape" in r["edit_notes"][0]["text"]


def test_hand_satin_stops_at_ten_mm():
    # training 12-10: satin up to 7 mm, split satin to about 10, fill above
    assert edits.SATIN_HAND_MAX_MM == 10.0
