"""Words round a circle, monograms and size warnings (training 12-11 "Borders and lettering
power"): letters stay rigid and stand square to the circle, words are centred on the arc,
a monogram's middle letter is the big one and sews last, and words too small for their
style on the fabric get a warning but are still sewn."""

from __future__ import annotations

import math
import tempfile
from pathlib import Path

import pytest

from app import config
from app.pipeline import lettering, run_pipeline

DATA = (Path(__file__).parent / "images" / "logo_badge.png").read_bytes()


@pytest.fixture(scope="module")
def base():
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False)


def _run(edits, fabric=None):
    kw = {"fabric_id": fabric} if fabric else {}
    return run_pipeline(DATA, Path(tempfile.mkdtemp()), "b", debug=False, edits=edits, **kw)


def _words(r):
    return [a for a in r["areas"] if (a.get("mate") or "").startswith("g")]


def _box(areas):
    xs = [v for a in areas for v in a["ring"][0::2]]
    ys = [v for a in areas for v in a["ring"][1::2]]
    return min(xs), min(ys), max(xs), max(ys)


def _text(base, **kw):
    ref = base["ref"]
    x0, y0, x1, y1 = base["bounds"]
    e = {"type": "text", "text": "HELLO", "size": 8 / ref, "hex": "#000000", "style": "block",
         "at": [(x0 + x1) / 2 / ref, (y1 + 30) / ref]}
    e.update(kw)
    return e


# ───────────── round a circle ─────────────

def test_arc_plan_centres_the_words_and_closes_up_spacing_on_top():
    pls = lettering.layout("HELLO", 8, 0, 0, "block", anchor="baseline")
    over = lettering.arc_plan(pls, "block", 8, 30, False)
    under = lettering.arc_plan(pls, "block", 8, 30, True)
    angles = [t for _, t in over["letters"]]
    assert angles == sorted(angles) and angles[0] < 0 < angles[-1]
    assert over["k"] < 1 < under["k"]                       # tops spread on top, crowd below
    assert abs(over["k"] - 30 / 34) < 1e-9 and abs(under["k"] - 38 / 34) < 1e-9
    assert over["base"] == 30 and under["base"] == 38       # both stand in the ring 30-38 mm


def test_a_circle_tighter_than_one_and_a_half_heights_is_refused():
    pls = lettering.layout("HI", 8, 0, 0, "block", anchor="baseline")
    assert lettering.arc_plan(pls, "block", 8, 11.9, False) is None
    assert lettering.arc_plan(pls, "block", 8, 12.1, False) is not None
    long = lettering.layout("A VERY LONG LINE OF WORDS HERE", 8, 0, 0, "block", anchor="baseline")
    assert lettering.arc_plan(long, "block", 8, 13, False) is None     # would wrap past itself


def test_words_over_a_circle_in_the_app(base):
    ref = base["ref"]
    flat = _run([_text(base)])
    r = _run([_text(base, arc="over", across=80 / ref)])
    assert r["edits_applied"] == 1 and not r["edit_notes"]
    a, b = _words(flat), _words(r)
    assert len(a) == len(b) >= 5
    fx0, fy0, fx1, fy1 = _box(a)
    x0, y0, x1, y1 = _box(b)
    assert (y1 - y0) > (fy1 - fy0) + 1.5                    # it arches
    assert abs((x0 + x1) / 2 - (fx0 + fx1) / 2) < 0.6       # still centred on the click
    # the middle of the words is at the click; the ends hang lower (over the top of a circle)
    by_x = sorted(b, key=lambda q: min(q["ring"][0::2]))
    top = lambda q: min(q["ring"][1::2])
    highest = min(b, key=top)
    assert abs(sum(highest["ring"][0::2]) / len(highest["ring"][0::2]) - (x0 + x1) / 2) < (x1 - x0) / 4
    assert top(by_x[0]) > y0 + 1 and top(by_x[-1]) > y0 + 1
    # letters are turned, not sheared: each keeps its area
    assert abs(sum(q["area"] for q in a) - sum(q["area"] for q in b)) < 0.03 * sum(q["area"] for q in a)


def test_words_under_a_circle_hang_the_other_way(base):
    ref = base["ref"]
    r = _run([_text(base, arc="under", across=80 / ref)])
    b = sorted(_words(r), key=lambda q: min(q["ring"][0::2]))
    bottom = lambda q: max(q["ring"][1::2])
    x0, y0, x1, y1 = _box(b)
    lowest = max(b, key=bottom)
    assert abs(sum(lowest["ring"][0::2]) / len(lowest["ring"][0::2]) - (x0 + x1) / 2) < (x1 - x0) / 4
    assert bottom(b[0]) < y1 - 1 and bottom(b[-1]) < y1 - 1


def test_top_and_bottom_words_share_one_ring(base):
    ref = base["ref"]
    cx, cy = 0.5 * (base["bounds"][0] + base["bounds"][2]), base["bounds"][3] + 60
    at = [cx / ref, cy / ref]
    r = _run([_text(base, text="TOP WORDS", at=at, arc="over", across=70 / ref, pivot="centre"),
              _text(base, text="BOTTOM", at=at, arc="under", across=70 / ref, pivot="centre")])
    assert r["edits_applied"] == 2
    for a in _words(r):
        for x, y in zip(a["ring"][0::2], a["ring"][1::2]):
            d = math.hypot(x - cx, y - cy)
            assert 34.0 <= d <= 44.6                         # the ring from 35 to 43 mm (+ a stitch)
    groups = {}
    for a in _words(r):
        groups.setdefault(a["mate"], []).append(a)
    tops, bottoms = sorted(groups.values(), key=lambda g: _box(g)[1])
    assert _box(tops)[3] < cy < _box(bottoms)[1]


def test_too_tight_a_circle_is_refused_with_a_plain_note(base):
    ref = base["ref"]
    r = _run([_text(base, arc="over", across=20 / ref)])
    assert r["edits_applied"] == 0
    assert "bigger circle" in r["edit_notes"][0]["text"]
    r = _run([_text(base, arc="over", across=40 / ref)])      # sewn, with a warning
    assert r["edits_applied"] == 1
    assert any("fan out" in m["text"] for m in r["check"]["messages"])


# ───────────── monograms ─────────────

def test_monogram_middle_letter_is_big_and_sews_last():
    pls = lettering.monogram("ABC", 20, 50, 40, "block", "classic")
    assert [p.ch for p in pls] == ["A", "C", "B"]             # the big one last
    a, c, b = pls
    assert b.H == 20 and abs(a.H - 11) < 1e-6 and abs(c.H - 11) < 1e-6
    assert a.bx < b.bx < c.bx                                 # still reads A B C
    for p in pls:
        assert abs((p.by - p.H / 2) - 40) < 1e-6              # all centred on one line
    close = lettering.monogram("ABC", 20, 50, 40, "block", "close")
    assert abs(close[0].H - 15) < 1e-6
    lo = min(p.bx + lettering.extent(p, "block")[0] for p in pls)
    hi = max(p.bx + lettering.extent(p, "block")[1] for p in pls)
    assert abs((lo + hi) / 2 - 50) < 0.01


def test_two_letters_are_the_same_size():
    pls = lettering.monogram("AB", 20, 0, 0)
    assert [p.H for p in pls] == [20, 20]


def test_monogram_in_the_app(base):
    ref = base["ref"]
    r = _run([_text(base, text="LMB", size=25 / ref, mono="classic")])
    assert r["edits_applied"] == 1
    w = _words(r)
    x0, y0, x1, y1 = _box(w)
    assert 24 <= y1 - y0 <= 27                                # the big letter sets the height
    left = [a for a in w if max(a["ring"][0::2]) < x0 + 0.3 * (x1 - x0)]
    assert left and max(max(a["ring"][1::2]) for a in left) - min(min(a["ring"][1::2]) for a in left) < 16


# ───────────── sizes and spacing ─────────────

def test_small_words_get_a_warning_that_depends_on_style_and_fabric():
    cotton, fleece, hat = (config.rules_for(f) for f in ("cotton", "fleece", "hat"))
    assert lettering.size_advice("TEAM", 6.35, "block", cotton) is None
    assert lettering.size_advice("TEAM", 6.35, "bold", cotton) is None
    assert "Varsity" in lettering.size_advice("TEAM", 6.35, "varsity", cotton)
    assert lettering.size_advice("TEAM", 3.5, "block", cotton)
    assert lettering.size_advice("TEAM", 5.5, "block", cotton) is None
    assert lettering.size_advice("TEAM", 5.5, "block", fleece)            # 4 + 2 mm on fleece
    assert lettering.size_advice("TEAM", 6.0, "block", hat)               # caps: 6.4 mm
    assert lettering.size_advice("TEAM", 6.35, "block", hat) is None      # a quarter inch is fine


def test_the_warning_reaches_the_screen_and_the_words_still_sew(base):
    ref = base["ref"]
    r = _run([_text(base, style="varsity", size=6 / ref)])
    assert r["edits_applied"] == 1 and len(_words(r)) >= 1
    assert any("Varsity letters sew cleanly from" in m["text"] for m in r["check"]["messages"])
    ok = _run([_text(base, style="block", size=8 / ref)])
    assert not any("sew cleanly from" in m["text"] for m in ok["check"]["messages"])


def test_small_letters_keep_a_clear_gap():
    tight = lettering.layout("HHH", 3.0, 0, 0, "block", anchor="baseline")
    eased = lettering.layout("HHH", 3.0, 0, 0, "block", anchor="baseline", min_track=0.6)
    gap = lambda pls: (pls[1].bx + lettering.extent(pls[1])[0]) - (pls[0].bx + lettering.extent(pls[0])[1])
    assert gap(tight) < 0.45
    assert abs(gap(eased) - 0.6) < 1e-6
    big = lettering.layout("HHH", 10.0, 0, 0, "block", anchor="baseline", min_track=0.6)
    assert abs(gap(big) - 1.3) < 1e-6                         # big letters keep their own spacing
    assert config.rules_for("hat")["letter_gap_min_mm"] == 0.8
    assert config.rules_for("cotton")["letter_gap_min_mm"] == 0.6
