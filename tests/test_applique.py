"""Appliqué: a filled part made of fabric instead of stitches (training 12-11 "Applique").

The steps every appliqué file uses, each machine stop a colour change with plain-words
instructions: an outline on the shape's edge, a stop to lay the fabric, a tack-down, (for
trim-in-place, a stop to trim) and a satin border with mitred corners. Pre-cut pieces come
with a cut file 1 mm bigger than the outline at true size."""

from __future__ import annotations

import io
import json
import math
import re
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon

from app import config, ith_docs
from app.api.server import app
from app.pipeline import applique, edits, run_pipeline

BADGE = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()
SHIELD = [(450, 80), (800, 200), (760, 560), (450, 820), (140, 560), (100, 200)]


def _shield(dot=True, hole=False) -> bytes:
    art = Image.new("RGB", (900, 900), "white")
    d = ImageDraw.Draw(art)
    d.polygon(SHIELD, fill=(30, 110, 60))
    if dot:
        d.ellipse([370, 330, 530, 490], fill=(250, 210, 60) if not hole else "white")
    buf = io.BytesIO()
    art.save(buf, "PNG")
    return buf.getvalue()


def _run(data, edit_list=None, **kw):
    return run_pipeline(data, Path(tempfile.mkdtemp()), "s", debug=False, edits=edit_list or [], **kw)


@pytest.fixture(scope="module")
def base():
    return _run(_shield())


def _at(r):
    """A click on the big green part, away from the dot."""
    big = max((a for a in r["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    xs, ys = big["ring"][0::2], big["ring"][1::2]
    return [(min(xs) + 8) / r["ref"], ((min(ys) + max(ys)) / 2 - 5) / r["ref"]]


def _fabric(base, how=None, width=None, data=None, edge=None):
    at = _at(base)
    ed = [{"type": "look", "at": at, "look": "applique"}]
    if how or width or edge:
        ed.append({"type": "applique", "at": at, **({"how": how} if how else {}),
                   **({"edge": edge} if edge else {}), **({"width": width} if width else {})})
    return _run(data or _shield(), ed)


def _pts(block):
    return [(s[k], s[k + 1]) for s in block["segments"] for k in range(0, len(s), 2)]


def _green(r):
    """The fabric thread's stitching after its outline: tack-down and border, wherever the
    border sews (after the details inside, round 10)."""
    return [b for b in r["blocks"] if b["hex"] == "#1e6e3c"][1:]


def _ring_poly(piece, key="rings"):
    r = piece[key][0]
    return Polygon(list(zip(r[0::2], r[1::2])))


# ------------------------------------------------------------------ the steps, in order

def test_precut_is_outline_then_one_stop_with_tack_and_border(base):
    r = _fabric(base)
    assert r["edits_applied"] == 1 and not r["edit_notes"]
    labels = [(c["label"], c["stop"]) for c in r["colors"]]
    assert labels[0] == (applique.STEP_NAMES["place"], False)
    assert labels[1] == (applique.STEP_NAMES["lay_precut"], True)      # no second stop
    assert sum(1 for _l, stop in labels if stop) == 1
    assert labels[2] == (None, False)                                  # the dot sews on top
    assert r["blocks"][0]["hex"] == r["blocks"][1]["hex"] == "#1e6e3c"
    # far fewer stitches than filling the shape
    assert r["stats"]["stitches"] < 0.55 * base["stats"]["stitches"]
    assert r["check"]["status"] == "green"


def test_trim_in_place_stops_twice_and_raw_edge_has_no_border(base):
    trim = _fabric(base, "trim")
    labels = [c["label"] for c in trim["colors"]]
    assert labels[:3] == [applique.STEP_NAMES["place"], applique.STEP_NAMES["lay_over"],
                          applique.STEP_NAMES["trim"]]
    assert [c["stop"] for c in trim["colors"]][:3] == [False, True, True]
    raw = _fabric(base, "raw")
    assert [c["label"] for c in raw["colors"]][:2] == [applique.STEP_NAMES["place"],
                                                      applique.STEP_NAMES["lay_over"]]
    assert sum(1 for c in raw["colors"] if c["stop"]) == 1
    assert raw["stats"]["stitches"] < 0.5 * trim["stats"]["stitches"]


def test_outline_runs_on_the_edge_in_single_stitches(base):
    r = _fabric(base)
    piece = r["applique"]["pieces"][0]
    edge = _ring_poly(piece).exterior
    pts = _pts(r["blocks"][0])
    assert max(edge.distance(Point(p)) for p in pts) < 0.35           # offset 0
    steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    body = steps[3:-3]                                                # (tie stitches at the ends)
    assert 1.2 <= float(np.median(body)) <= applique.PLACE_STITCH_MM + 0.1


def test_trim_tack_is_a_double_run_inside_the_edge(base):
    r = _fabric(base, "trim")
    piece = _ring_poly(r["applique"]["pieces"][0])
    pts = _pts(r["blocks"][1])
    d = [piece.exterior.distance(Point(p)) for p in pts]
    assert all(piece.buffer(0.05).contains(Point(p)) for p in pts)
    assert abs(float(np.median(d)) - applique.TACK_RUN_INSET_MM) < 0.2
    # sewn twice: about two laps of the edge
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    assert 1.8 * piece.length * 0.9 < length < 2.2 * piece.length


def test_precut_tack_is_a_zigzag_hidden_under_the_border(base):
    r = _fabric(base)
    piece = _ring_poly(r["applique"]["pieces"][0])
    pts = _pts(r["blocks"][1])
    edge = LineString(piece.exterior.coords)
    n_tack = int(math.ceil(edge.length / applique.TACK_ZIGZAG_STEP_MM)) + 1
    tack = pts[2:n_tack]
    inside = [piece.contains(Point(p)) for p in tack]
    assert 0.35 < sum(inside) / len(inside) < 0.65                    # in and out, in turn
    # never wider than the border that covers it
    assert max(edge.distance(Point(p)) for p in tack) <= r["applique"]["pieces"][0]["width"] / 2


def test_border_is_centred_on_the_edge_at_the_chosen_width(base):
    for width in (4.0, 6.0):
        r = _fabric(base, "trim", width if width != 4.0 else None)
        piece = r["applique"]["pieces"][0]
        assert piece["width"] == width
        edge = _ring_poly(piece).exterior
        d = np.array([edge.distance(Point(p)) for p in _pts(_green(r)[-1])])
        # needle points sit on both edges of the border (plus pull allowance), none far off
        assert width / 2 <= float(np.percentile(d, 90)) <= width / 2 + 0.7
        assert d.max() <= 1.6 * width
    assert _fabric(base, "trim", 40)["applique"]["pieces"][0]["width"] == applique.COVER_RANGE_MM[1]


def test_border_corners_are_mitred_and_sewn_as_one_run():
    ring = LineString([(0, 0), (40, 0), (40, 30), (0, 30), (0, 0)])
    run = applique._cover_run(ring, 4.0, 0, dict(config.RULES))
    assert len(run) > 300
    box, outer = Polygon(ring.coords), Polygon(ring.coords).buffer(2.0, join_style=2)
    band = outer.difference(box.buffer(-2.0, join_style=2))
    pts = [Point(p) for p in run]
    assert all(band.buffer(0.75).contains(p) for p in pts)
    # the border reaches each outer corner tip ...
    for cx, cy in ((-2, -2), (42, -2), (42, 32), (-2, 32)):
        assert min(p.distance(Point(cx, cy)) for p in pts) < 1.3
    # ... and no stitch crosses the corner far onto the next side (a mitre, not a lap)
    stitches = [LineString([a, b]) for a, b in zip(run, run[1:]) if math.dist(a, b) > 3.0]
    slant = [abs(math.degrees(math.atan2(s.coords[1][1] - s.coords[0][1], s.coords[1][0] - s.coords[0][0]))) % 90
             for s in stitches]
    assert sum(1 for a in slant if 25 < a < 65) < 0.03 * len(slant)   # stitches stay square to their side


def test_curved_border_has_no_corners():
    ring = LineString(Point(0, 0).buffer(20, quad_segs=32).exterior.coords)
    n = int(ring.length / applique.COVER_STEP_MM)
    pts = np.array([ring.interpolate(ring.length * k / n).coords[0] for k in range(n + 1)])
    assert applique._corner_points(pts, True) == []
    run = applique._cover_run(ring, 4.0, 0, dict(config.RULES))
    r = [math.hypot(*p) for p in run]
    assert 17.3 < min(r) and max(r) < 22.7


# ------------------------------------------------------------ what lies on the fabric

def test_details_inside_sew_on_top_of_the_fabric(base):
    r = _fabric(base)
    piece = r["applique"]["pieces"][0]
    assert len(piece["rings"]) == 1                 # the dot's hole isn't cut out
    order = [c["hex"] for c in r["colors"]]
    assert order.index("#fad23c") > order.index("#1e6e3c")
    assert r["blocks"][1]["fabric"] == [0]          # the fabric is laid at the stop


def _plan_for(poly, how="precut"):
    objects = [{"kind": "fill", "color": 0, "poly": poly, "area_mm2": poly.area,
                "applique": {"how": how, "width": 4.0}}]
    empty = {"blocks": [], "stitch_count": 0, "trims": 0, "color_changes": 0,
             "bounds": (0, 0, 0, 0), "ends": {}}
    return applique.add(empty, objects, [(30, 110, 60)], [0], dict(config.RULES))


def test_an_open_hole_gets_its_own_outline_tack_and_border():
    ring = Point(0, 0).buffer(30, quad_segs=24)
    hole = Point(0, 0).buffer(9, quad_segs=24)
    plan, pieces = _plan_for(ring.difference(hole))
    piece = pieces[0]
    assert len(piece["rings"]) == 2 and len(piece["cut"]) == 2
    assert len(plan["blocks"][0]["segments"]) == 2          # two outlines
    near = [p for sg in plan["blocks"][1]["segments"] for p in sg if 6.5 < math.hypot(*p) < 11.5]
    assert len(near) > 100                                  # the hole's edge is bordered too
    # the cut piece is bigger outside, and its hole is smaller
    cut_hole = Polygon(list(zip(piece["cut"][1][0::2], piece["cut"][1][1::2])))
    assert cut_hole.area < hole.area - 40
    assert plan["stitch_count"] == sum(len(sg) for b in plan["blocks"] for sg in b["segments"])
    assert plan["color_changes"] == 1 and plan["bounds"][0] < -31


def test_a_hole_too_small_to_cut_is_sewn_over():
    ring = Point(0, 0).buffer(30, quad_segs=24)
    _plan, pieces = _plan_for(ring.difference(Point(0, 0).buffer(3)))
    assert len(pieces[0]["rings"]) == 1


def test_edge_under_a_part_sewn_later_gets_no_border():
    base = _run(BADGE)
    ref = base["ref"]
    big = max((a for a in base["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    poly = Polygon(list(zip(big["ring"][0::2], big["ring"][1::2])))
    for a in base["areas"]:
        if a is not big:
            poly = poly.difference(Polygon(list(zip(a["ring"][0::2], a["ring"][1::2]))).buffer(0.5))
    pt = poly.representative_point()
    r = _run(BADGE, [{"type": "look", "at": [pt.x / ref, pt.y / ref], "look": "applique"}])
    assert r["edits_applied"] == 1
    labels = [c["label"] for c in r["colors"]]
    assert labels[0] == applique.STEP_NAMES["place"] and labels[1] == applique.STEP_NAMES["lay_precut"]
    # the white ring and the banner cover the whole edge: only the tack-down is sewn there
    assert r["colors"][1]["stitches"] < 400
    assert not [m for m in r["check"]["messages"] if "piles up" in m["text"]]
    # the fabric runs on under those parts, so they hold its edge
    piece = r["applique"]["pieces"][0]
    assert _ring_poly(piece).area > poly.area


# ----------------------------------------------------------------- limits and advice

def test_small_and_unsuitable_parts_are_refused_in_plain_words(base):
    assert applique.why_not(Polygon([(0, 0), (30, 0), (30, 4), (0, 4)])) is not None
    assert applique.why_not(Point(0, 0).buffer(10)) is None
    badge = _run(BADGE)
    for a in badge["areas"]:
        if a["kind"] != "fill":
            assert a["looks"]["applique"]           # lines, satin and words can't be fabric
    word = next(a for a in badge["areas"] if a["looks"]["applique"] == "Words are sewn in thread.")
    xs, ys = word["ring"][0::2], word["ring"][1::2]
    p = Polygon(list(zip(xs, ys))).representative_point()
    r = _run(BADGE, [{"type": "look", "at": [p.x / badge["ref"], p.y / badge["ref"]], "look": "applique"}])
    assert r["edits_applied"] == 0 and r["edit_notes"] and r["applique"] is None


def test_narrow_border_and_small_piece_warnings(base):
    r = _fabric(base, None, 2.5)
    assert any("border under 3 mm" in m["text"] for m in r["check"]["messages"])
    assert not any("border under" in m["text"] for m in _fabric(base)["check"]["messages"])
    small = [{"kind": "fill", "color": 0, "poly": Point(0, 0).buffer(5), "applique": {"how": "precut"}}]
    assert any("fiddly" in t for t in applique.advice(small))
    # a cut-out the border mostly covers
    holed = lambda r: [{"kind": "fill", "color": 0, "applique": {"how": "precut"},      # noqa: E731
                        "poly": Point(0, 0).buffer(30).difference(Point(0, 0).buffer(r))}]
    assert any("cut-out" in t for t in applique.advice(holed(5)))
    assert not any("cut-out" in t for t in applique.advice(holed(12)))


def test_going_back_to_stitches(base):
    at = _at(base)
    r = _run(_shield(), [{"type": "look", "at": at, "look": "applique"},
                         {"type": "look", "at": at, "look": "fill"}])
    assert r["applique"] is None
    assert abs(r["stats"]["stitches"] - base["stats"]["stitches"]) < 0.02 * base["stats"]["stitches"]
    big = max((a for a in r["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    assert big["look"] == "fill" and "applique" not in big


def test_the_card_shows_the_fabric_choices(base):
    r = _fabric(base, "trim", 5)
    a = next(a for a in r["areas"] if a.get("applique"))
    assert a["look"] == "applique" and a["applique"] == {"how": "trim", "edge": "satin", "width": 5.0}
    assert "own" not in a and "patterns" not in a   # no fill settings on a piece of fabric
    assert all(x["looks"]["applique"] is None or x is not a for x in r["areas"])


def test_a_design_that_is_all_fabric_still_sews():
    data = _shield(dot=False)
    plain = _run(data)
    r = _fabric(plain, data=data)
    assert [c["label"] for c in r["colors"]] == [applique.STEP_NAMES["place"], applique.STEP_NAMES["lay_precut"]]
    assert r["stats"]["stitches"] > 500 and r["files"]


# ------------------------------------------------------------------------- cut files

def test_cut_piece_is_one_mm_bigger_and_trim_piece_is_not(base):
    pre = _fabric(base)["applique"]
    piece = pre["pieces"][0]
    grow = _ring_poly(piece, "cut").buffer(0).area - _ring_poly(piece).area
    assert abs(grow / _ring_poly(piece).length - applique.CUT_GROW_MM) < 0.1
    assert pre["cut_first"] and pre["size_in"][0] == pytest.approx(piece["size_mm"][0] / 25.4, abs=0.01)
    trim = _fabric(base, "trim")["applique"]
    assert trim["pieces"][0]["cut"] == trim["pieces"][0]["rings"] and not trim["cut_first"]
    assert any("fusible" in s for s in pre["steps"]) and any("new fabric pieces" in s for s in pre["steps"])
    assert any("trim the fabric 1 to 2 mm" in s for s in trim["steps"])


def test_cut_file_is_true_size_for_each_cutting_machine(base):
    pieces = _fabric(base)["applique"]["pieces"]
    w_mm, h_mm = pieces[0]["size_mm"]
    for per_inch in (72.0, 96.0):
        svg = applique.cut_svg(pieces, per_inch)
        vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
        assert vb[2] == pytest.approx(w_mm / 25.4 * per_inch, abs=0.6)
        assert vb[3] == pytest.approx(h_mm / 25.4 * per_inch, abs=0.6)
        assert float(re.search(r'width="([\d.]+)in"', svg).group(1)) == pytest.approx(w_mm / 25.4, abs=0.01)
        assert svg.count("<path") == 1 and svg.count(" Z") == 1       # one closed path per piece
    xs = lambda s: [float(m) for m in re.findall(r"[ML] ([\d.]+),", s)]          # noqa: E731
    plain, flipped = applique.cut_svg(pieces, 72.0), applique.cut_svg(pieces, 72.0, mirror=True)
    width = w_mm / 25.4 * 72.0
    assert xs(flipped)[0] == pytest.approx(width - xs(plain)[0], abs=0.6)


def test_printable_shapes_and_preview_show_the_fabric(base):
    r = _fabric(base)
    assert ith_docs.fabric_pdf(r)[:5] == b"%PDF-" and ith_docs.fabric_pdf(r, mirror=True)[:5] == b"%PDF-"
    from app import worksheet
    from app.pipeline import export
    plan = worksheet.plan_of(r)
    img = export.render_preview(plan, px_per_mm=4.0, fabric_rgb=(255, 255, 255))
    bare = export.render_preview(dict(plan, applique=[]), px_per_mm=4.0, fabric_rgb=(255, 255, 255))
    h, w = img.shape[:2]
    spot = (int(h * 0.3), int(w * 0.5))             # inside the shield, above the dot
    b, g, red = (int(v) for v in img[spot])
    assert g > red + 40 and g > b + 30              # cloth green ...
    assert bare[spot].min() > 235                   # ... where there would be bare garment
    assert worksheet.build_mockup(r, "#ffffff")[:4] == b"\x89PNG"


def _wait(client, url):
    for _ in range(600):
        job = client.get(url).json()
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.1)
    raise AssertionError("timed out")


def test_cut_files_through_the_api(base):
    c = TestClient(app)
    cid = c.post("/api/cleanup", files={"file": ("Shield.png", _shield(), "image/png")}).json()["id"]
    _wait(c, f"/api/cleanup/{cid}")
    ed = json.dumps([{"type": "look", "at": _at(base), "look": "applique"}])
    jid = c.post("/api/jobs", data={"cleanup_id": cid, "version": "local", "edits": ed}).json()["id"]
    r = _wait(c, f"/api/jobs/{jid}")["result"]
    assert r["applique"] and r["applique"]["pieces"]
    for kind in ("cricut", "scanncut"):
        got = c.get(f"/api/jobs/{jid}/fabric/{kind}")
        assert got.status_code == 200 and got.text.lstrip().startswith("<?xml") and "<path" in got.text
    assert c.get(f"/api/jobs/{jid}/fabric/print?mirror=true").content[:5] == b"%PDF-"
    assert c.get(f"/api/jobs/{jid}/fabric/nope").status_code == 404
    names = set(zipfile.ZipFile(io.BytesIO(c.get(f"/api/jobs/{jid}/all.zip").content)).namelist())
    assert {"Shield fabric pieces (Cricut).svg", "Shield fabric pieces (ScanNCut).svg",
            "Shield fabric pieces to print.pdf"} <= names
    assert c.get(f"/api/jobs/{jid}/worksheet.pdf").content[:5] == b"%PDF-"


# ------------------------------------------- other edges (training 12-12 "Applique edges")

U_SHAPE = [(0, 0), (40, 0), (40, 25)] + [
    (20 + 20 * math.cos(math.radians(a)), 25 + 20 * math.sin(math.radians(a))) for a in range(0, 181, 10)
] + [(0, 25), (10, 12)]


def test_satin_border_covers_a_side_that_bends_right_round():
    """A long side that bends back on itself (a U) was cut off far from its corners."""
    for w in (2.5, 4.0, 6.0):
        fab = applique.fabric_shape(Polygon(U_SHAPE), None, None, w)
        ring = applique._rings(fab)[0]
        sewn = LineString([p for r in applique._cover(fab, ring, w, 0, dict(config.RULES), None) for p in r])
        bare = [k for k in range(400) if sewn.distance(ring.interpolate(ring.length * k / 400)) > 0.6]
        assert not bare, w


def test_open_zigzag_is_tack_and_finish_in_one_lying_mostly_on_the_fabric(base):
    r = _fabric(base, edge="zigzag")
    piece = r["applique"]["pieces"][0]
    assert piece["edge"] == "zigzag" and piece["width"] == applique.EDGE_WIDTH_MM["zigzag"]
    labels = [(c["label"], c["stop"]) for c in r["colors"]]
    assert labels[:2] == [(applique.STEP_NAMES["place"], False), (applique.STEP_NAMES["lay_precut"], True)]
    poly = _ring_poly(piece)
    pts = _pts(r["blocks"][1])[3:-3]
    on = np.array([poly.exterior.distance(Point(p)) if poly.contains(Point(p)) else 0.0 for p in pts])
    off = np.array([poly.exterior.distance(Point(p)) if not poly.contains(Point(p)) else 0.0 for p in pts])
    w = piece["width"]
    # it swings in and out in turn: 75 % of its width on the fabric, 25 % off (no other
    # tack-down, no underlay: nothing sits in between)
    assert 0.4 < float((on > 0.5 * w).mean()) < 0.6
    assert abs(float(np.median(on[on > 0.5 * w])) - 0.75 * w) < 0.25
    assert abs(float(np.median(off[off > 0.1])) - 0.25 * w) < 0.25
    assert max(on.max(), off.max()) < w
    # a tight zigzag, and far fewer stitches than a satin border
    steps = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    assert float(np.median(steps)) < w + 0.3
    assert r["stats"]["stitches"] < 0.5 * _fabric(base)["stats"]["stitches"]


def test_blanket_stitch_rides_the_edge_with_prongs_into_the_fabric(base):
    r = _fabric(base, edge="blanket")
    piece = r["applique"]["pieces"][0]
    poly = _ring_poly(piece)
    pts = [p for b in _green(r) for p in _pts(b)]
    d_in = np.array([poly.exterior.distance(Point(p)) for p in pts])
    assert all(poly.buffer(0.1).contains(Point(p)) for p in pts)     # nothing off the fabric
    deep = d_in > 2.0
    # prong tips about 3 mm in, every ~2.5 mm along the edge; the rest on the edge or on
    # the run tack-down 0.5 mm inside
    tips = [p for p, k in zip(pts, deep) if k]
    assert abs(float(np.median(d_in[deep])) - piece["width"]) < 0.3
    assert 0.7 * poly.length / applique.BLANKET_STEP_MM < len(tips) < 1.3 * poly.length / applique.BLANKET_STEP_MM
    shallow = d_in[d_in < 1.0]
    assert float((shallow < 0.15).mean()) > 0.4                        # the run on the edge
    assert float(((shallow > 0.35) & (shallow < 0.65)).mean()) > 0.2   # the tack-down run
    # never a zigzag tack-down: no stitch reaches out past the edge
    assert not any(not poly.buffer(0.1).contains(Point(p)) for p in pts)


def test_blanket_stitch_puts_a_prong_on_every_corner_and_keeps_points_on_the_fabric():
    fab = Polygon(U_SHAPE)
    ring = applique._rings(fab)[0]
    run = applique._blanket_edge(fab, ring, 3.0)
    inner = fab.buffer(-0.1)
    tips = [p for p in run if fab.exterior.distance(Point(p)) > 0.8]
    assert all(fab.buffer(0.05).contains(Point(p)) for p in run)
    for corner in [(0, 0), (40, 0), (10, 12)]:
        # a prong starts at the corner itself
        k = min(range(len(run)), key=lambda j: math.dist(run[j], corner))
        assert math.dist(run[k], corner) < 0.3
        assert any(math.dist(run[k], q) < 3.1 and inner.contains(Point(q)) for q in run[k + 1:k + 2])
    # the sharp point at (0, 0) gets a shorter prong than the straight sides
    at_tip = [q for q in tips if math.dist(q, (0, 0)) < 4.0]
    assert all(math.dist(q, (0, 0)) < 3.05 for q in at_tip)


def test_zigzag_and_blanket_pieces_are_cut_to_the_outline(base):
    for edge in ("zigzag", "blanket"):
        r = _fabric(base, edge=edge)["applique"]
        piece = r["pieces"][0]
        assert piece["cut"] == piece["rings"]
        assert any("exactly the size of the stitched outline" in s for s in r["steps"])
    assert any("twill" in s for s in _fabric(base, edge="zigzag")["applique"]["steps"])


def test_a_new_edge_starts_at_its_usual_width_and_stays_in_its_range(base):
    assert _fabric(base, edge="blanket")["applique"]["pieces"][0]["width"] == 3.0
    assert _fabric(base, edge="zigzag", width=9)["applique"]["pieces"][0]["width"] == 4.0
    assert _fabric(base, edge="blanket", width=1)["applique"]["pieces"][0]["width"] == 2.0
    # a raw edge has no edge stitches whatever the edge says
    raw = _fabric(base, "raw", edge="blanket")
    assert sum(1 for c in raw["colors"] if c["stop"]) == 1


def test_edge_advice_in_plain_words(base):
    msgs = [m["text"] for m in _fabric(base, "trim", edge="blanket")["check"]["messages"]]
    assert any("blanket stitch edge shows any fabric" in m for m in msgs)
    small = applique.advice([{"kind": "fill", "color": 0, "applique": {"edge": "zigzag"},
                              "poly": Polygon([(0, 0), (20, 0), (20, 20), (0, 20)])}])
    assert any("1 in across" in m for m in small)


def test_the_card_offers_the_edges(base):
    html = (Path(__file__).parents[1] / "web" / "index.html").read_text(encoding="utf-8")
    assert 'id="fabricEdge"' in html and "Blanket stitch" in html and "Open zigzag" in html
    r = _fabric(base, edge="zigzag")
    card = next(a for a in r["areas"] if a.get("applique"))
    assert card["applique"]["edge"] == "zigzag"


# ------------------------------------- pieces that touch (training 12-12 "Applique edges", D)

def _two_pieces() -> bytes:
    art = Image.new("RGB", (900, 600), "white")
    d = ImageDraw.Draw(art)
    d.rectangle([100, 100, 480, 500], fill=(30, 110, 60))      # green, sewn first
    d.ellipse([400, 120, 800, 480], fill=(40, 70, 170))        # blue, over its right side
    buf = io.BytesIO()
    art.save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture(scope="module")
def two():
    data = _two_pieces()
    base = _run(data)
    ed = []
    for a in base["areas"]:
        xs, ys = a["ring"][0::2], a["ring"][1::2]
        p = Polygon(list(zip(xs, ys))).representative_point()
        ed.append({"type": "look", "at": [p.x / base["ref"], p.y / base["ref"]], "look": "applique"})
    return _run(data, ed)


def _piece_poly(piece):
    return Polygon(list(zip(piece["rings"][0][0::2], piece["rings"][0][1::2])))


def test_touching_pieces_sew_back_to_front_each_one_finished(two):
    labels = [c["label"] for c in two["colors"]]
    assert labels == [applique.STEP_NAMES["place"], applique.STEP_NAMES["lay_precut"]] * 2
    assert [b["hex"] for b in two["blocks"]] == ["#1e6e3c", "#1e6e3c", "#2846aa", "#2846aa"]


def test_the_piece_underneath_runs_under_and_loses_its_border_there(two):
    green, blue = (_piece_poly(p) for p in two["applique"]["pieces"])
    join = green.exterior.intersection(blue.buffer(0.5)).length
    # about half a border width (2 mm) of the green runs on under the blue
    under = green.intersection(blue).area
    assert 1.4 * join < under < 2.6 * join
    # no green border along the join: only its outline and tack-down reach it
    pts = _pts(two["blocks"][1])
    near = [p for p in pts if blue.exterior.distance(Point(p)) < 1.0 and green.buffer(-3).disjoint(Point(p))]
    assert len(near) < 0.05 * len(pts)
    # the blue keeps its whole border, the join included
    sewn = LineString(_pts(two["blocks"][3]))
    edge = LineString(blue.exterior.coords)
    bare = [k for k in range(200) if sewn.distance(edge.interpolate(edge.length * k / 200)) > 0.6]
    assert not bare


def test_the_outline_and_tack_down_of_the_piece_underneath_stay_whole(two):
    piece = two["applique"]["pieces"][0]
    assert len(piece["rings"]) == 1                         # no slivers at the corners
    green = _piece_poly(piece)
    outline = _pts(two["blocks"][0])
    edge = green.exterior
    assert max(edge.distance(Point(p)) for p in outline) < 0.35
    assert LineString(outline).length > 0.9 * edge.length
