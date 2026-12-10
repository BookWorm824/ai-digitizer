"""Fast changes (roadmap Step 1): the app keeps the picture work for a design and reuses it
when the user changes something on the preview, and saves the machine files after the
preview. Both must give exactly the same stitches as starting over."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

import make_images
from app import pipeline
from app.pipeline import run_pipeline

IMAGES = Path(__file__).parent / "images"


@pytest.fixture(scope="module")
def badge() -> bytes:
    if not (IMAGES / "logo_badge.png").exists():
        make_images.main()
    return (IMAGES / "logo_badge.png").read_bytes()


@pytest.fixture(autouse=True)
def _fresh():
    pipeline.forget_prepared()
    yield
    pipeline.forget_prepared()


def _run(data, out, **kw):
    kw.setdefault("fit_w_mm", 88.9)
    kw.setdefault("fit_h_mm", 88.9)
    return run_pipeline(data, out, "badge", debug=False, **kw)


def _same_stitches(a, b):
    assert a["stats"]["stitches"] == b["stats"]["stitches"]
    assert a["blocks"] == b["blocks"]
    assert a["areas"] == b["areas"]


def test_reusing_the_picture_work_gives_the_same_design(badge, tmp_path):
    fresh = _run(badge, tmp_path / "a")
    first = _run(badge, tmp_path / "b", reuse=True)
    again = _run(badge, tmp_path / "c", reuse=True)
    _same_stitches(fresh, first)
    _same_stitches(fresh, again)


def test_an_edit_on_a_reused_design_matches_the_edit_from_scratch(badge, tmp_path):
    base = _run(badge, tmp_path / "a", reuse=True)
    biggest = max(base["areas"], key=lambda a: a["area"])
    xs, ys = biggest["ring"][0::2], biggest["ring"][1::2]
    # a point inside the biggest area, as a fraction of the design size from its middle
    edit = {"type": "color", "at": [0.0, 0.0], "hex": "#11aa33"}
    if not (min(xs) < 0 < max(xs) and min(ys) < 0 < max(ys)):
        edit["at"] = [(min(xs) + max(xs)) / 2 / base["ref"], (min(ys) + max(ys)) / 2 / base["ref"]]
    reused = _run(badge, tmp_path / "b", reuse=True, edits=[edit])
    scratch = _run(badge, tmp_path / "c", edits=[edit])
    assert reused["edits_applied"] == scratch["edits_applied"] == 1
    _same_stitches(reused, scratch)
    # and the kept design was not changed by the edit: no edits gives the original again
    _same_stitches(_run(badge, tmp_path / "d", reuse=True), base)


def test_a_change_that_affects_the_picture_work_is_not_reused(badge, tmp_path):
    small = _run(badge, tmp_path / "a", reuse=True)
    big = _run(badge, tmp_path / "b", reuse=True, fit_w_mm=150.0, fit_h_mm=150.0)
    assert big["stats"]["width_mm"] > small["stats"]["width_mm"] * 1.5
    other = _run(badge, tmp_path / "c", reuse=True, max_colors=2)
    assert other["stats"]["colors"] <= 2


def test_reused_changes_are_quicker(badge, tmp_path):
    t = time.time()
    _run(badge, tmp_path / "a", reuse=True)
    first = time.time() - t
    t = time.time()
    _run(badge, tmp_path / "b", reuse=True, edits=[{"type": "recolor", "from": "#000000",
                                                     "hex": "#222222"}])
    second = time.time() - t
    assert second < first


def test_files_later_saves_the_same_files_and_preview_afterwards(badge, tmp_path):
    now = _run(badge, tmp_path / "now")
    later = _run(badge, tmp_path / "later", files_later=True)
    assert later["files_pending"] is True and later["files"] == {}
    assert not list((tmp_path / "later").glob("*.dst"))
    written = later.pop("_write_files")()
    assert Path(later["preview"]).exists()
    assert set(written["files"]) == set(now["files"])
    for fmt, info in written["files"].items():
        assert info["ok"] and Path(info["path"]).exists()
        assert info["stitches"] == now["files"][fmt]["stitches"]
    assert written["messages"] == []


def test_sewing_time_counts_trims_and_colour_changes():
    from app.pipeline import sew_minutes
    rules = {"machine_spm": 650}
    plain = {"stitch_count": 6500, "trims": 0, "color_changes": 0}
    assert sew_minutes(plain, rules) == 10
    assert sew_minutes(dict(plain, trims=30), rules) == 12          # 30 trims at 4 s
    assert sew_minutes(dict(plain, color_changes=4), rules) == 12    # 4 changes at 30 s
    assert sew_minutes({"stitch_count": 10, "trims": 0, "color_changes": 0}, rules) == 1
