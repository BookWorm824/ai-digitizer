"""Thread ends and stops (roadmap Step 4; training 12-10 "Step 4 expert workspace"):
ties 0.8 mm (0.5-1.5, never over 2), a smaller 0.5 mm tie on parts under 1.5 mm wide and on
letters under 5 mm, up to 3 passes; a stop the user asks for splits the color so the machine
stops before that part, labelled with its reason."""

from __future__ import annotations

import math
from pathlib import Path

from shapely.geometry import LineString, box

from app.config import RULES
from app.pipeline import run_pipeline, sequence


def test_tie_sizes_and_passes():
    pts = [(0.0, 0.0), (3.0, 0.0), (6.0, 0.0)]
    t = sequence._tie(pts, 0.8)
    assert t[:3] == [(0.0, 0.0), (0.8, 0.0), (0.0, 0.0)] and t[-2:] == [(5.2, 0.0), (6.0, 0.0)]
    t3 = sequence._tie(pts, 0.8, passes=3, tie_end=0.5)
    assert t3[:6] == [(0.0, 0.0), (0.8, 0.0)] * 3
    assert t3[-6:] == [(5.5, 0.0), (6.0, 0.0)] * 3
    assert RULES["tie_mm"] <= 1.5 and RULES["tie_small_mm"] <= RULES["tie_mm"]


def _plan(objects, rules=None):
    from app.pipeline.stitch import run as stitch_run
    rules = dict(RULES, **(rules or {}))
    stitched = stitch_run({"objects": objects, "order": list(range(len(objects)))}, rules)
    if not isinstance(stitched, dict):
        stitched = {"objects": stitched}
    return sequence.run(stitched, [(200, 30, 40), (30, 70, 160)], rules)


def test_a_thin_part_gets_the_small_tie(tmp_path):
    thin = {"kind": "run", "color": 0, "bean": False, "line": LineString([(0, 0), (30, 0)]),
            "poly": LineString([(0, 0), (30, 0)]).buffer(0.4)}
    big = {"kind": "fill", "color": 1, "poly": box(0, 10, 30, 30), "area_mm2": 600.0}
    plan = _plan([thin, big])
    ties = {b["color"]: round(math.dist(b["segments"][0][0], b["segments"][0][1]), 2)
            for b in plan["blocks"]}
    assert ties[0] <= 0.51 and ties[1] == RULES["tie_mm"]


def test_a_stop_splits_the_color_and_is_kept_in_the_file(tmp_path):
    data = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()
    r = run_pipeline(data, tmp_path / "a", "b", debug=False)
    fills = [a for a in r["areas"] if a["kind"] in ("fill", "satin")]
    # a part whose color has more than one part, so the stop lands inside the color
    from collections import Counter
    many = Counter(a["hex"] for a in fills)
    target = next(a for a in sorted(fills, key=lambda a: -a["area"]) if many[a["hex"]] > 1)
    from shapely.geometry import Polygon
    ring = target["ring"]
    p = Polygon(list(zip(ring[0::2], ring[1::2]))).buffer(0).representative_point()
    at = [p.x / r["ref"], p.y / r["ref"]]
    after = run_pipeline(data, tmp_path / "b", "b", debug=False,
                         edits=[{"type": "stop", "at": at, "why": "add the patch"}])
    assert after["edits_applied"] == 1
    stops = [c for c in after["colors"] if c.get("stop")]
    assert len(stops) == 1 and "add the patch" in stops[0]["label"] and stops[0]["threads"]
    assert after["stats"]["stitches"] >= r["stats"]["stitches"] - 10
    mine = next(a for a in after["areas"] if a["i"] == target["i"])
    assert mine["stop"] == "add the patch"
    # turning it off again
    off = run_pipeline(data, tmp_path / "c", "b", debug=False,
                       edits=[{"type": "stop", "at": at}, {"type": "stop", "at": at, "on": False}])
    assert not any(c.get("stop") for c in off["colors"])
