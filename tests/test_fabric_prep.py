"""Holding the fabric down (roadmap Step 5, round "Knockdown and basting"): a light
flattening layer in the fabric's colour for pile, letters left raised in it, and a basting
line round the design, sewn first and without lock stitches."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from shapely.geometry import Point, Polygon, box

from app.pipeline import run_pipeline
from app.pipeline.stitch import basting, knockdown, knockdown_area

IMAGES = Path(__file__).parent / "images"
RULES = {"knockdown_offset_mm": 3.0, "knockdown_spacing_mm": 1.8, "knockdown_stitch_mm": 4.0,
         "knockdown_layers": 1, "knockdown_deep_spacing_mm": 1.2, "underlay_inset_mm": 0.5,
         "baste": "outline", "baste_gap_mm": 3.0, "baste_stitch_mm": 5.0}


def _fill(poly, **kw):
    return dict({"kind": "fill", "color": 0, "poly": poly, "area_mm2": poly.area}, **kw)


@pytest.fixture(scope="module")
def blocks_png():
    return (IMAGES / "logo_blocks.png").read_bytes()


def _run(data, tmp_path, **kw):
    return run_pipeline(data, tmp_path, "x", debug=False, **kw)


def _stitches(block):
    return sum(len(s) for s in block["segments"]) // 2


def test_towels_get_one_light_layer_in_the_fabrics_colour(blocks_png, tmp_path):
    light = _run(blocks_png, tmp_path / "a", fabric_id="towel", garment="#1f2a44")
    deep = _run(blocks_png, tmp_path / "b", fabric_id="towel", garment="#1f2a44",
                prep={"flatten": "deep"})
    assert light["prep"]["flatten"] and light["colors"][0]["label"].startswith("Flattening")
    assert light["blocks"][0]["hex"] == "#1f2a44"          # matches the towel
    assert _stitches(deep["blocks"][0]) > 1.8 * _stitches(light["blocks"][0])


def test_flattening_can_be_turned_off_or_on(blocks_png, tmp_path):
    off = _run(blocks_png, tmp_path / "a", fabric_id="towel", prep={"flatten": "off"})
    on = _run(blocks_png, tmp_path / "b", fabric_id="tshirt", prep={"flatten": "light"})
    assert not off["prep"]["flatten"] and not (off["colors"][0].get("label") or "").startswith("Flat")
    assert on["prep"]["flatten"] and on["colors"][0]["label"].startswith("Flattening")


def test_flattening_reaches_past_the_design_and_bridges_letters():
    a, b = box(0, 0, 10, 10), box(13, 0, 23, 10)        # 3 mm apart
    area = knockdown_area([_fill(a), _fill(b)], RULES)
    assert area.geom_type == "Polygon"                   # one calm shape, gap bridged
    assert area.contains(a.buffer(2.5)) and area.contains(b.buffer(2.5))   # (simplified 0.4)


def test_big_letters_can_stay_raised():
    ground = _fill(box(0, 0, 40, 20))
    letter = _fill(box(10, 5, 14, 15), seq=(0, 0, 0))   # 10 mm tall
    tiny = _fill(box(30, 5, 31, 7), seq=(0, 1, 0))       # 2 mm tall: too small to raise
    area = knockdown_area([ground, letter, tiny], dict(RULES, knockdown_raise_letters=True))
    assert not area.contains(Point(12, 10))
    assert area.contains(Point(30.5, 6))
    kd = knockdown([ground, letter], dict(RULES, knockdown_raise_letters=True))
    assert kd and kd["color"] == -1


def test_box_and_oval_shapes():
    parts = [_fill(box(0, 0, 10, 10)), _fill(box(30, 20, 40, 30))]
    boxy = knockdown_area(parts, dict(RULES, knockdown_shape="box"))
    oval = knockdown_area(parts, dict(RULES, knockdown_shape="oval"))
    assert boxy.contains(box(0, 0, 40, 30))
    assert oval.contains(Point(20, 15)) and oval.area > 0


def test_basting_goes_round_outside_the_flattening_with_long_stitches():
    part = _fill(box(0, 0, 20, 20))
    flat = knockdown_area([part], RULES)
    b = basting([part], RULES, flat)
    pts = b["segments"][0]
    ring = Polygon(pts)
    # (5 mm chords cut a little inside the rounded corners)
    assert ring.contains(flat.buffer(2.3))               # outside the flattening layer
    lengths = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
    assert 4.0 <= min(lengths) and max(lengths) <= 5.5


def test_basting_is_sewn_first_without_lock_stitches(blocks_png, tmp_path):
    r = _run(blocks_png, tmp_path, fabric_id="towel", prep={"baste": "box"})
    assert r["colors"][0]["label"].startswith("Basting")
    assert r["colors"][1]["label"].startswith("Flattening")
    seg = r["blocks"][0]["segments"][0]
    first = math.dist(seg[0:2], seg[2:4])
    assert first > 3.0                                    # no 0.7 mm lock stitch at the start


def test_no_basting_on_leather(blocks_png, tmp_path):
    r = _run(blocks_png, tmp_path, fabric_id="leather", prep={"baste": "outline"})
    assert not any((c.get("label") or "").startswith("Basting") for c in r["colors"])
    assert r["prep"]["can_baste"] is False
    assert any("No basting" in m["text"] for m in r["check"]["messages"])
