"""Round 10 of the Embroidery Legacy list (training 12-14): too many trims is flagged in
the file check (rule 63, 128: a trim costs about 120 stitches of time; "too many trims"
is a red flag), and an appliqué's cover border sews after the details inside the fabric
(rule 92: placement, tack-down, trim, details, cover)."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw
from shapely.geometry import Point

from app import config
from app.pipeline import applique, run_pipeline, validate

SHIELD = [(450, 80), (800, 200), (760, 560), (450, 820), (140, 560), (100, 200)]


def _plan(n_stitches, trims):
    seg = [(float(k % 50), float(k // 50) * 0.4) for k in range(n_stitches)]
    return {"blocks": [{"color": 0, "segments": [seg]}], "stitch_count": n_stitches,
            "trims": trims, "bounds": (0.0, 0.0, 49.0, n_stitches / 50 * 0.4)}


def _check(plan):
    out = validate.run(plan, {"objects": []}, {}, {}, config.hoops(), dict(config.RULES))
    return [m for m in out["messages"] if "trims" in m["text"]]


def test_many_trims_are_flagged():
    msgs = _check(_plan(3000, 45))                 # 15 per 1,000
    assert len(msgs) == 1 and msgs[0]["level"] == "yellow"
    assert "45" in msgs[0]["text"] and "15" in msgs[0]["text"]


def test_a_normal_number_of_trims_is_not():
    assert _check(_plan(3000, 15)) == []           # 5 per 1,000, like production files
    assert _check(_plan(1000, 15)) == []           # 15 per 1,000 but only 15 trims


def _shield(trim=False) -> bytes:
    art = Image.new("RGB", (900, 900), "white")
    d = ImageDraw.Draw(art)
    d.polygon(SHIELD, fill=(30, 110, 60))
    d.ellipse([370, 330, 530, 490], fill=(250, 210, 60))
    buf = io.BytesIO()
    art.save(buf, "PNG")
    return buf.getvalue()


def _fabric(how=None):
    data = _shield()
    r = run_pipeline(data, Path(tempfile.mkdtemp()), "s", debug=False)
    big = max((a for a in r["areas"] if a["kind"] == "fill"), key=lambda a: a["area"])
    xs, ys = big["ring"][0::2], big["ring"][1::2]
    at = [(min(xs) + 8) / r["ref"], ((min(ys) + max(ys)) / 2 - 5) / r["ref"]]
    ed = [{"type": "look", "at": at, "look": "applique"}]
    if how:
        ed.append({"type": "applique", "at": at, "how": how})
    return run_pipeline(data, Path(tempfile.mkdtemp()), "s", debug=False, edits=ed)


def test_the_cover_sews_after_the_detail_inside():
    r = _fabric()
    hexes = [c["hex"] for c in r["colors"]]
    labels = [(c["label"], c["stop"]) for c in r["colors"]]
    assert labels[0] == (applique.STEP_NAMES["place"], False)
    assert labels[1] == (applique.STEP_NAMES["lay_precut"], True)
    assert hexes[2] == "#fad23c"                   # the yellow dot inside
    assert hexes[3] == "#1e6e3c"                   # then the green cover border, last
    assert sum(1 for _l, stop in labels if stop) == 1
    # the border block runs round the edge of the shield
    piece = r["applique"]["pieces"][0]
    ring = piece["rings"][0]
    from shapely.geometry import Polygon
    edge = Polygon(list(zip(ring[0::2], ring[1::2]))).exterior
    pts = [(s[k], s[k + 1]) for s in r["blocks"][3]["segments"] for k in range(0, len(s), 2)]
    assert max(edge.distance(Point(p)) for p in pts) < 6.0


def test_trim_in_place_stops_to_trim_before_the_detail():
    r = _fabric("trim")
    cols = [(c["hex"], c["label"], c["stop"]) for c in r["colors"]]
    assert cols[0][1] == applique.STEP_NAMES["place"]
    assert cols[1][1] == applique.STEP_NAMES["lay_over"] and cols[1][2]
    assert cols[2] == ("#fad23c", applique.STEP_NAMES["trim"], True)   # stop, trim, then the dot
    assert cols[3][0] == "#1e6e3c" and not cols[3][2]                  # the cover, last
