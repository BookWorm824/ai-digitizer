"""Whole-design tools (roadmap Step 2): remove tiny pieces (shown before they go), problems
that point at their spot, thread piling up, and matching colors from the threads I own."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import threads
from app.pipeline import edits, run_pipeline, validate

IMAGES = Path(__file__).parent / "images"


@pytest.fixture(scope="module")
def blocks(tmp_path_factory):
    data = (IMAGES / "logo_blocks.png").read_bytes()
    return data, run_pipeline(data, tmp_path_factory.mktemp("plain"), "blocks", debug=False)


# ---------------------------------------------------------------- tiny pieces

def _tiny(areas, mm):
    # the same choice the screens show before "Remove them" is pressed
    return [a for a in areas if not a.get("text") and not a.get("letters")
            and (a["size"] < 2 * mm if a["kind"] == "run" else a["size"] < mm * mm)]


def test_every_area_says_its_size(blocks):
    _, r = blocks
    assert r["areas"] and all(a["size"] > 0 for a in r["areas"])


def test_remove_tiny_pieces_takes_what_was_shown_and_nothing_else(blocks, tmp_path):
    data, r = blocks
    mm = max(3.0, min(10.0, (sorted(a["size"] for a in r["areas"] if a["kind"] != "run")[0]
                             ** 0.5) + 0.5))        # big enough to catch the smallest area
    shown = _tiny(r["areas"], mm)
    assert shown, "test design has nothing small enough"
    after = run_pipeline(data, tmp_path, "blocks", debug=False, edits=[{"type": "tiny", "mm": mm}])
    assert after["edits_applied"] == 1
    assert len(after["areas"]) == len(r["areas"]) - len(shown)
    assert _tiny(after["areas"], mm) == []
    assert after["stats"]["stitches"] < r["stats"]["stitches"]


def test_tiny_pieces_never_include_lettering():
    word = {"kind": "fill", "poly": None, "seq": (0, 0, 0)}
    assert edits.is_tiny(word, 10.0) is False


def test_a_click_inside_a_part_picks_it_over_a_thin_line_beside_it():
    from shapely.geometry import LineString, box
    part = {"kind": "fill", "poly": box(0, 0, 10, 10)}
    line = {"kind": "run", "line": LineString([(10.2, 0), (10.2, 10)]), "width_mm": 0.4}
    # (a line can be clicked within 0.8 mm of it; a part only counts as "near" when the
    # click is inside nothing at all)
    assert edits.find([part, line], 9.0, 5.0) == 0         # inside the part, near the line
    assert edits.find([part, line], 10.3, 5.0) == 1        # on the line itself
    assert edits.find([part], 10.2, 5.0) == 0              # just outside a part: still it


# ---------------------------------------------------------------- problems

def _plan(segments):
    return {"blocks": [{"color": 0, "segments": segments}]}


def test_a_normal_fill_is_about_one_layer_of_thread():
    rows = [[(0.0, y), (20.0, y)] for y in np.arange(0, 20, 0.4)]
    grid, _, _ = validate.layers_map(_plan(rows))
    inside = grid[3:-3, 3:-3]
    assert 0.6 < inside.mean() < 1.2
    assert validate.dense_spots(_plan(rows)) == []


def test_thread_piled_up_is_found_and_pointed_at():
    rows = [[(0.0, y), (20.0, y)] for y in np.arange(0, 20, 0.4)]
    pile = [[(8.0, 8.0 + k * 0.05), (12.0, 8.0 + k * 0.05)] for k in range(80)] * 3
    spots = validate.dense_spots(_plan(rows + pile))
    assert len(spots) == 1
    (x0, y0, x1, y1), most = spots[0]
    assert most >= validate.DENSE_LAYERS
    assert x0 <= 9 and x1 >= 11 and y0 <= 9 and y1 >= 11


def test_problem_messages_carry_their_spots(blocks):
    _, r = blocks                                      # (a T-shirt: big areas are warned of)
    big = [m for m in r["check"]["messages"] if "big solid areas" in m["text"]]
    assert big and big[0]["spots"] and all(len(b) == 4 for b in big[0]["spots"])


# ---------------------------------------------------------------- threads I own

def test_numbers_are_read_however_they_are_typed():
    known, unknown = threads.read_numbers("isacord", "15, 1902;3353\n 99999  0015")
    assert known[0] == "0015" and "1902" in known and "3353" in known
    assert len(known) == 3 and unknown == ["99999"]


def test_colors_come_from_my_threads_unless_none_is_close():
    navy = (30, 40, 90)
    free = threads.match(navy, "isacord")
    mine = threads.match(navy, "isacord", owned=["3353", "0015"])
    assert mine["owned"] is True and mine["number"] in ("3353", "0015")
    assert mine["difference"] >= free["difference"]
    far = threads.match((200, 30, 30), "isacord", owned=["0015"])   # only white owned
    assert far["owned"] is False and far["number"] != "0015"


def test_threads_i_own_are_saved_and_used(blocks):
    from app.api.server import app
    c = TestClient(app)
    r = c.post("/api/threads/isacord/owned", json={"text": "0015, 3353, nope"}).json()
    assert r["owned"] == ["0015", "3353"] and r["unknown"] == ["nope"]
    assert c.get("/api/threads/isacord").json()["owned"] == ["0015", "3353"]
    assert c.post("/api/threads/isacord/owned", json={"text": ""}).json()["owned"] == []
    assert c.get("/api/threads/nobrand").status_code == 404
