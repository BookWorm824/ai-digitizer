"""Splitting a design that is too big for the hoop into hoopings (app/pipeline/split.py)."""

from __future__ import annotations

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from app import config
from app.pipeline import split

HOOPS = config.hoops()
MARGIN = 5.0


def _fill(x0, y0, x1, y1, color=0, **more):
    p = box(x0, y0, x1, y1)
    return dict({"kind": "fill", "color": color, "poly": p, "area_mm2": p.area}, **more)


def _satin(x0, x1, y, half=2.0, color=0, step=2.0):
    xs = np.arange(x0, x1 + 1e-6, step)
    center = np.column_stack([xs, np.full_like(xs, y)])
    left, right = center + [0, -half], center + [0, half]
    return {"kind": "satin", "color": color, "center": center, "half": np.full(len(xs), half),
            "left": left, "right": right, "outline": box(x0, y - half, x1, y + half),
            "width_mm": 2 * half, "area_mm2": (x1 - x0) * 2 * half}


def _run(pts, color=0, **more):
    return dict({"kind": "run", "color": color, "line": LineString(pts), "width_mm": 0.4}, **more)


def _lay(objects, hoop_id=None):
    b = unary_union([split.geom(o) for o in objects]).bounds
    return split.layout(b, HOOPS, MARGIN, hoop_id)


# ---------------------------------------------------------------- the hoopings

def test_a_design_that_fits_the_hoop_is_not_split():
    assert split.layout((0, 0, 180, 280), HOOPS, MARGIN) is None
    assert split.layout((0, 0, 280, 150), HOOPS, MARGIN) is None       # the hoop turned sideways


def test_the_biggest_hoop_and_the_fewest_hoopings():
    lay = split.layout((0, 0, 254, 254), HOOPS, MARGIN)
    assert lay["hoop"]["id"] == "8x12" and lay["nx"] * lay["ny"] == 2
    # turning the hoop is tried before adding a hooping: 300 x 250 takes 2 upright, 4 sideways
    lay = split.layout((0, 0, 300, 250), HOOPS, MARGIN)
    assert lay["nx"] * lay["ny"] == 2 and not lay["turned"]
    lay = split.layout((0, 0, 250, 300), HOOPS, MARGIN)
    assert lay["nx"] * lay["ny"] == 2 and lay["turned"]


@pytest.mark.parametrize("size", [(254, 254), (400, 500), (700, 260), (205, 600)])
def test_hoopings_cover_the_design_and_overlap(size):
    lay = split.layout((10, 20, 10 + size[0], 20 + size[1]), HOOPS, MARGIN)
    whole = unary_union([box(*f) for f in lay["fields"]])
    assert whole.contains(box(10, 20, 10 + size[0], 20 + size[1]).buffer(-0.01))
    assert all(v is None or v >= split.OVERLAP_MM - 1e-6 for v in lay["overlap_mm"])
    fw, fh = lay["field_mm"]
    for f in lay["fields"]:
        assert f[2] - f[0] == pytest.approx(fw) and f[3] - f[1] == pytest.approx(fh)


def test_a_chosen_hoop_is_used():
    lay = split.layout((0, 0, 254, 254), HOOPS, MARGIN, "5x7")
    assert lay["hoop"]["id"] == "5x7" and lay["nx"] * lay["ny"] > 2


# ---------------------------------------------------------------- whole parts first

def test_parts_that_fit_a_hooping_are_never_cut():
    objects = [_fill(0, 0, 110, 200), _fill(140, 0, 254, 200, color=1), _fill(100, 210, 150, 240, color=2)]
    shared = split.divide(objects, [0, 1, 2], _lay(objects))
    assert shared["cut"] == 0 and len(shared["hoopings"]) == 2
    got = [o for h in shared["hoopings"] for o in h["objects"]]
    assert len(got) == 3 and all(any(o is g for g in got) for o in objects)
    for h in shared["hoopings"]:
        for o in h["objects"]:
            assert split._fits(o["poly"], h["field"])


def test_a_row_of_letters_is_shared_out_letter_by_letter():
    letters = [_fill(x, 80, x + 18, 120, text_row=0) for x in range(0, 250, 22)]
    frame = [_fill(0, 0, 254, 10, color=1), _fill(0, 244, 254, 254, color=1)]   # (254 square)
    shared = split.divide(letters, [0], _lay(letters + frame))
    assert shared["cut"] == 0 and not shared["through_letters"]
    assert sum(len(h["objects"]) for h in shared["hoopings"]) == len(letters)


# ---------------------------------------------------------------- cutting

def test_a_part_too_big_for_any_hooping_is_cut_in_the_overlap_where_it_is_narrowest():
    # two blocks joined by a thin bridge between x = 150 and 170
    shape = unary_union([box(0, 0, 150, 200), box(150, 95, 170, 105), box(170, 0, 254, 200)])
    o = {"kind": "fill", "color": 0, "poly": shape, "area_mm2": shape.area, "angle": 30.0}
    lay = _lay([o])
    shared = split.divide([o], [0], lay)
    (cx,), cy = shared["cuts"]
    assert 150 < cx < 170 and cy == []                         # through the gap
    f1, f2 = lay["fields"]
    assert f2[0] + split.CUT_KEEP_IN_MM <= cx <= f1[2] - split.CUT_KEEP_IN_MM   # inside the overlap
    assert shared["cut"] == 1
    pieces = [p for h in shared["hoopings"] for p in h["objects"]]
    assert len(pieces) == 2 and all(p["angle"] == 30.0 and p["kind"] == "fill" for p in pieces)
    a, b = (p["poly"] for p in pieces)
    assert a.union(b).symmetric_difference(shape).area < 0.01      # nothing lost, nothing added
    assert a.intersection(b).area == pytest.approx(10 * split.SEAM_MM, rel=0.05)   # the seam overlap
    for h in shared["hoopings"]:
        assert all(split._fits(p["poly"], h["field"]) for p in h["objects"])


def test_a_long_satin_column_is_cut_into_columns():
    o = _satin(0, 254, 50)
    filler = _fill(0, 0, 20, 254, color=1)                     # (makes the design 254 square)
    shared = split.divide([o], [0], _lay([o, filler]))
    pieces = [p for h in shared["hoopings"] for p in h["objects"]]
    assert len(pieces) == 2 and all(p["kind"] == "satin" for p in pieces)
    total = 0.0
    for p in pieces:
        n = len(p["center"])
        assert len(p["left"]) == len(p["right"]) == len(p["half"]) == n >= 2
        assert np.allclose(p["left"][:, 0], p["center"][:, 0]) and np.allclose(p["half"], 2.0)
        assert p["outline"].area == pytest.approx(p["area_mm2"])
        total += p["center"][-1, 0] - p["center"][0, 0]
    assert total == pytest.approx(254 + split.SEAM_MM, abs=0.05)


def test_lines_are_cut_too_and_keep_their_widths():
    plain = _run([(0, 30), (254, 30)])
    routed = _run([(0, 60), (254, 60)], route=[np.array([(0.0, 60.0), (120.0, 60.0)]),
                                               np.array([(120.0, 60.0), (254.0, 60.0)])],
                  satin_w=[1.2, 1.6])
    shared = split.divide([plain, routed], [0], _lay([plain, routed, _fill(0, 0, 10, 254, color=1)]))
    assert shared["cut"] == 2
    for h in shared["hoopings"]:
        kinds = [(p["kind"], bool(p.get("route"))) for p in h["objects"]]
        assert sorted(kinds) == [("run", False), ("run", True)]
        for p in h["objects"]:
            assert split._fits(p["line"], h["field"])
            if p.get("route"):
                assert len(p["satin_w"]) == len(p["route"])
                assert set(p["satin_w"]) <= {1.2, 1.6}
    lengths = sum(p["line"].length for h in shared["hoopings"] for p in h["objects"] if not p.get("route"))
    assert lengths == pytest.approx(254 + split.SEAM_MM, abs=0.05)


def test_a_detail_on_a_cut_part_sews_in_the_later_hooping():
    ground = _fill(0, 0, 254, 200)
    lay = _lay([ground])
    dot = _fill(66, 90, 188, 110, color=1)                      # fits a hooping, but any cut runs under it
    shared = split.divide([ground, dot], [0, 1], lay)
    assert dot["poly"].bounds[0] < shared["cuts"][0][0] < dot["poly"].bounds[2]
    first, second = shared["hoopings"]
    assert not any(o is dot for o in first["objects"])
    assert any(o is dot for o in second["objects"])


# ---------------------------------------------------------------- order and marks

def test_two_hoopings_heaviest_first_and_the_second_lines_up_with_it():
    objects = [_fill(0, 0, 60, 60), _fill(150, 0, 254, 200, color=1)]
    shared = split.divide(objects, [0, 1], _lay(objects))
    first, second = shared["hoopings"]
    assert any(o is objects[1] for o in first["objects"])       # the heavy side
    assert first["joins"] is None and second["joins"] == 0
    assert first["marks"] == [] and len(second["marks"]) == 2


def test_many_hoopings_go_from_the_centre_out_each_touching_one_already_sewn():
    ground = _fill(0, 0, 500, 500)
    lay = _lay([ground])
    shared = split.divide([ground], [0], lay)
    hs = shared["hoopings"]
    assert len(hs) == lay["nx"] * lay["ny"] >= 4
    assert hs[0]["joins"] is None
    for n, h in enumerate(hs[1:], 1):
        assert h["joins"] is not None and h["joins"] < n
        assert box(*h["field"]).intersects(box(*hs[h["joins"]]["field"]))
    mid = Point(250, 250)
    d = [box(*h["field"]).centroid.distance(mid) for h in hs]
    assert d[0] == pytest.approx(min(d))


def test_the_crosses_lie_in_the_overlap_clear_of_the_design_and_far_apart():
    objects = [_fill(0, 40, 110, 160), _fill(140, 40, 254, 160, color=1), _fill(0, 0, 254, 3, color=2),
               _fill(0, 250, 254, 254, color=2)]
    lay = _lay(objects)
    shared = split.divide(objects, [0, 1, 2], lay)
    marks = shared["hoopings"][1]["marks"]
    a, b = (box(*h["field"]) for h in shared["hoopings"])
    both = a.intersection(b)
    design = unary_union([split.geom(o) for h in shared["hoopings"] for o in h["objects"]])
    for x, y in marks:
        cross = box(x - split.MARK_ARM_MM, y - split.MARK_ARM_MM, x + split.MARK_ARM_MM, y + split.MARK_ARM_MM)
        assert both.contains(cross)
        assert design.distance(Point(x, y)) > split.MARK_ARM_MM
    assert Point(marks[0]).distance(Point(marks[1])) > 60


def test_a_cross_is_four_long_loose_stitches():
    blk = split.mark_block([(10.0, 20.0)], "x")
    assert blk["color"] < 0 and len(blk["segments"]) == 2
    for seg in blk["segments"]:
        assert len(seg) == 3 and seg[1] == (10.0, 20.0)
        assert LineString(seg).length == pytest.approx(2 * split.MARK_ARM_MM)


# ---------------------------------------------------------------- the whole thing

def _fake_build(objects):
    segs = []
    for o in objects:
        x0, y0, x1, y1 = split.geom(o).bounds
        segs.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    return {"blocks": [{"color": 0, "rgb": (10, 10, 10), "segments": segs}]}


def test_make_adds_the_crosses_first_and_last_and_numbers_the_hoopings():
    objects = [_fill(0, 0, 254, 200), _fill(20, 20, 60, 60, color=1)]
    info = split.make({"objects": objects, "order": [0, 1]}, HOOPS, {"hoop_margin_mm": MARGIN}, _fake_build)
    assert info["hoop"]["id"] == "8x12" and len(info["hoopings"]) == 2 and info["cut"] == 1
    first, second = info["hoopings"]
    assert (first["n"], first["of"], second["n"]) == (1, 2, 2)
    assert first["plan"]["blocks"][-1].get("marks") and not first["plan"]["blocks"][0].get("marks")
    assert second["plan"]["blocks"][0].get("marks") and not second["plan"]["blocks"][-1].get("marks")
    assert first["marks_last"] == second["marks_first"] and len(second["marks_first"]) == 2
    for h in info["hoopings"]:
        x0, y0, x1, y1 = h["plan"]["bounds"]
        assert x1 - x0 <= 190 + 0.2 and y1 - y0 <= 290 + 0.2
        assert h["plan"]["stitch_count"] == sum(len(s) for b in h["plan"]["blocks"] for s in b["segments"])
    assert not info["problems"]
    text = " ".join(split.steps(info))
    assert "file 2" in text and "pin" in text and "8×12" in text


def test_make_leaves_a_design_that_fits_alone():
    assert split.make({"objects": [_fill(0, 0, 150, 200)], "order": [0]}, HOOPS,
                      {"hoop_margin_mm": MARGIN}, _fake_build) is None


def test_the_cut_keeps_clear_of_small_parts_that_stay_whole():
    ground = _fill(0, 0, 254, 200)
    eyes = [_fill(x, 80, x + 12, 120, color=1) for x in range(70, 190, 20)]     # gaps of 8 mm
    shared = split.divide([ground] + eyes, [0, 1], _lay([ground]))
    cx = shared["cuts"][0][0]
    assert all(not (e["poly"].bounds[0] <= cx <= e["poly"].bounds[2]) for e in eyes)
    assert shared["cut"] == 1


# ---------------------------------------------------------------- through the app

import io          # noqa: E402
import time        # noqa: E402
import zipfile     # noqa: E402

from fastapi.testclient import TestClient   # noqa: E402

from app.api.server import app               # noqa: E402
from app.pipeline import run_pipeline        # noqa: E402
from conftest import IMAGES                  # noqa: E402


def _wait(client, url):
    for _ in range(1200):
        job = client.get(url).json()
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.1)
    raise AssertionError("timed out")


@pytest.fixture(scope="module")
def big_badge(tmp_path_factory):
    out = tmp_path_factory.mktemp("big")
    data = (IMAGES / "logo_badge.png").read_bytes()
    return run_pipeline(data, out, "Badge", fit_w_mm=280.0, fit_h_mm=280.0, debug=False), out


def test_a_design_too_big_for_the_hoop_is_split_into_hoopings(big_badge):
    r, out = big_badge
    h = r["hoopings"]
    assert h and h["hoop"]["id"] == "8x12" and len(h["items"]) >= 2
    texts = [m["text"] for m in r["check"]["messages"]]
    assert not any(t.startswith("This design is too big for") for t in texts)
    assert any(t.startswith("Too big for one hoop, so it is split into") for t in texts)
    assert r["check"]["status"] != "red"
    for item in h["items"]:
        assert item["files"]["dst"]["ok"] and item["stitches"] > 0
        assert (out / f"{item['name']}.dst").exists()
        w, hgt = item["size_in"]
        assert max(w, hgt) * 25.4 <= 290 + 0.5 and min(w, hgt) * 25.4 <= 190 + 0.5
    first, second = h["items"][0], h["items"][1]
    assert first["marks_last"] and second["marks_first"]
    assert second["blocks"][0].get("marks") and first["blocks"][-1].get("marks")
    # every hooping together has at least the whole design's stitches (cut pieces overlap)
    assert sum(i["stitches"] for i in h["items"]) >= 0.97 * r["stats"]["stitches"]
    assert len(h["steps"]) >= 5


def test_the_sheet_for_the_hoopings_prints(big_badge):
    from app import split_docs
    pdf = split_docs.hoopings_pdf(big_badge[0])
    assert pdf[:5] == b"%PDF-" and len(pdf) > 5000


def test_a_design_that_fits_has_no_hoopings(tmp_path):
    r = run_pipeline((IMAGES / "logo_badge.png").read_bytes(), tmp_path, "Badge",
                     fit_w_mm=88.9, fit_h_mm=88.9, debug=False)
    assert r["hoopings"] is None


def test_hooping_files_through_the_api():
    c = TestClient(app)
    cid = c.post("/api/cleanup", files={"file": ("Badge.png", (IMAGES / "logo_badge.png").read_bytes(),
                                                  "image/png")}).json()["id"]
    _wait(c, f"/api/cleanup/{cid}")
    jid = c.post("/api/jobs", data={"cleanup_id": cid, "version": "local", "size_in": 11}).json()["id"]
    job = _wait(c, f"/api/jobs/{jid}")
    assert job["status"] == "done"
    c.get(f"/api/jobs/{jid}/worksheet.pdf")                      # waits for the files
    r = c.get(f"/api/jobs/{jid}").json()["result"]
    items = r["hoopings"]["items"]
    assert len(items) >= 2 and all(i["files"]["dst"]["ok"] for i in items)
    got = c.get(f"/api/jobs/{jid}/hooping/1/dst")
    assert got.status_code == 200 and len(got.content) > 1000
    assert c.get(f"/api/jobs/{jid}/hooping/99/dst").status_code == 404
    assert c.get(f"/api/jobs/{jid}/hoopings.pdf").content[:5] == b"%PDF-"
    names = set(zipfile.ZipFile(io.BytesIO(c.get(f"/api/jobs/{jid}/all.zip").content)).namelist())
    assert {f"{i['name']}.dst" for i in items} <= names
    assert "Badge how to line up the hoopings.pdf" in names


def test_lining_up_crosses_are_not_sewn_over_by_a_later_file(big_badge):
    """File N's crosses sit on the fabric until the end, so no later file may sew over them."""
    from shapely.geometry import LineString, Point
    items = big_badge[0]["hoopings"]["items"]
    for k, item in enumerate(items[:-1]):
        for later in items[k + 1:]:
            lines = [LineString(list(zip(sg[0::2], sg[1::2])))
                     for b in later["blocks"] if not b.get("marks")
                     for sg in b["segments"] if len(sg) >= 4]
            for x, y in item["marks_last"]:
                near = min(line.distance(Point(x, y)) for line in lines)
                assert near > split.MARK_ARM_MM, (item["n"], later["n"], (x, y), near)
