"""Mirror, repeat and thread ends (roadmap Step 4; training 12-10 "Step 4 expert workspace"): mirror,
repeat in a row (copies keep the color order, so no extra thread changes), and the user's
own tie and trim numbers, kept within safe limits."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from app.pipeline import run_pipeline

DATA = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()


@pytest.fixture(scope="module")
def base():
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False)


def _run(edits):
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False, edits=edits)


def test_mirror_keeps_size_and_colors(base):
    r = _run([{"type": "mirror", "axis": "x"}])
    assert r["edits_applied"] == 1
    assert abs(r["stats"]["width_mm"] - base["stats"]["width_mm"]) < 0.5
    assert len(r["colors"]) == len(base["colors"])
    assert abs(r["stats"]["stitches"] - base["stats"]["stitches"]) < 0.03 * base["stats"]["stitches"]
    # mirrored twice is the design again
    back = _run([{"type": "mirror", "axis": "y"}, {"type": "mirror", "axis": "y"}])
    assert abs(back["stats"]["stitches"] - base["stats"]["stitches"]) < 0.01 * base["stats"]["stitches"]


def test_repeat_adds_no_thread_changes(base):
    r = _run([{"type": "repeat", "count": 3, "gap": 5}])
    assert r["edits_applied"] == 1
    assert len(r["colors"]) == len(base["colors"])
    assert abs(r["stats"]["width_mm"] - (3 * base["stats"]["width_mm"] + 10)) < 1.0
    assert 2.7 < r["stats"]["stitches"] / base["stats"]["stitches"] < 3.3
    down = _run([{"type": "repeat", "count": 2, "gap": 0, "dir": "down"}])
    assert abs(down["stats"]["height_mm"] - 2 * base["stats"]["height_mm"]) < 2.0   # (pull allowance)


def test_repeat_refuses_silly_counts(base):
    assert _run([{"type": "repeat", "count": 40}])["edits_applied"] == 0


def test_thread_ends_are_kept_in_limits(base):
    assert base["threadends"]["custom"] is False
    r = _run([{"type": "threadends", "tie": 9, "passes": 7, "trim": 0.1}])
    t = r["threadends"]
    assert t["custom"] and t["tie"] == 1.5 and t["passes"] == 3 and t["trim"] == 1.0
    assert r["stats"]["stitches"] > base["stats"]["stitches"]           # more lock stitches
