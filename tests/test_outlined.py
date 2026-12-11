"""Outlined art (app/pipeline/outlined.py): in a cartoon drawn with dark outlines, each
closed-in area becomes one colour. Shading goes; real second colours stay; logos, line
drawings and anything else that isn't outlined art are left alone."""

from __future__ import annotations

import io

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

from app import config
from app.pipeline import clean, intake, run_pipeline

SKIN, EAR, HAT, CHEEK = (230, 170, 105), (205, 140, 80), (210, 40, 50), (240, 120, 140)
SIZE = 900


def _bear(shading: str = "soft", cheeks: bool = False, gap: bool = False, jpeg: bool = True):
    """A cartoon bear's head with a black outline: two ears, a head, a red hat, white eyes.
    `shading`: "none", "soft" (a shadow that fades in across the picture, plus a soft
    highlight) or "hard" (a hard-edged shadow, cartoon style). Returns (file bytes, array)."""
    S = 3
    im = Image.new("RGB", (SIZE * S, SIZE * S), "white")
    d = ImageDraw.Draw(im)
    lw = 9 * S

    def E(box, **kw):
        d.ellipse([v * S for v in box], **kw)
    E([120, 110, 330, 320], fill=EAR, outline="black", width=lw)
    E([570, 110, 780, 320], fill=EAR, outline="black", width=lw)
    E([170, 180, 730, 760], fill=SKIN, outline="black", width=lw)
    d.polygon([(300 * S, 215 * S), (450 * S, 60 * S), (600 * S, 215 * S)], fill=HAT)
    d.line([(300 * S, 215 * S), (450 * S, 60 * S), (600 * S, 215 * S), (300 * S, 215 * S)],
           fill="black", width=lw, joint="curve")
    if cheeks:                                     # a real second colour with no outline round it
        E([250, 500, 340, 570], fill=CHEEK)
        E([560, 500, 650, 570], fill=CHEEK)
    E([320, 360, 410, 470], fill="white", outline="black", width=lw)
    E([490, 360, 580, 470], fill="white", outline="black", width=lw)
    E([350, 400, 395, 455], fill="black")
    E([520, 400, 565, 455], fill="black")
    E([395, 520, 505, 600], fill="black")
    d.arc([v * S for v in [360, 560, 540, 690]], 20, 160, fill="black", width=lw)
    if gap:                                        # a small break in the head's outline
        d.line([(169 * S, 470 * S), (171 * S, 478 * S)], fill=SKIN, width=14 * S)
    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    if shading != "none":
        yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
        coloured = (a.max(axis=2) - a.min(axis=2)) > 25
        if shading == "hard":
            f = np.where((xx - 0.5) * 0.8 + (yy - 0.5) * 0.6 > 0.13, 0.72, 1.0)
        else:
            f = (1.0 - 0.5 * np.clip((xx - 0.45) * 2.2, 0, 1) - 0.12 * np.clip((yy - 0.5) * 2, 0, 1)
                 + 0.16 * np.exp(-(((xx - 0.36) / 0.12) ** 2 + ((yy - 0.33) / 0.1) ** 2)))
        a = np.clip(a * np.where(coloured, f, 1.0)[..., None], 0, 255)
    im = Image.fromarray(a.astype(np.uint8))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=62) if jpeg else im.save(buf, "PNG")
    return buf.getvalue(), np.asarray(im)


def _clean(data: bytes, on: bool = True, **more) -> dict:
    rules = dict(config.RULES, flatten_outlined=on, **more)
    return clean.run(intake.run(data), 88.9, 88.9, rules)


def _at(cleaned: dict, arr: np.ndarray, x: float, y: float):
    """The colour number the clean-up gave the spot (x, y) of the drawing (in its 900 grid)."""
    ys, xs = np.nonzero(arr.min(axis=2) < 235)                # what the picture shows
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    h, w = cleaned["labels"].shape
    return int(cleaned["labels"][int((y - y0) / (y1 - y0) * (h - 1)), int((x - x0) / (x1 - x0) * (w - 1))])


def _patches(cleaned: dict) -> int:
    """How many separate patches of colour the picture was cut into."""
    n = 0
    for i in range(len(cleaned["palette"])):
        n += cv2.connectedComponents((cleaned["labels"] == i).astype(np.uint8))[0] - 1
    return n


HEAD = [(230, 430), (670, 430), (450, 720), (300, 300), (640, 620)]      # all over the head
EARS = [(200, 190), (700, 190)]


def test_soft_shading_becomes_one_colour_per_area():
    data, arr = _bear("soft")
    before, after = _clean(data, on=False), _clean(data)
    assert after["outlined"]["found"] and after["outlined"]["changed"] > 0
    # the head is one colour from side to side; it wasn't before
    assert len({_at(after, arr, x, y) for x, y in HEAD}) == 1
    assert len({_at(before, arr, x, y) for x, y in HEAD}) > 1
    # both ears match (the right one lay wholly in the shadow) and the hat is one red
    assert _at(after, arr, *EARS[0]) == _at(after, arr, *EARS[1])
    assert _at(after, arr, 400, 180) == _at(after, arr, 520, 190)
    assert len(after["palette"]) < len(before["palette"])
    assert _patches(after) < _patches(before)


def test_a_hard_edged_shadow_of_the_same_colour_goes_too():
    data, arr = _bear("hard")
    before, after = _clean(data, on=False), _clean(data)
    assert len({_at(before, arr, x, y) for x, y in HEAD}) > 1
    assert len({_at(after, arr, x, y) for x, y in HEAD}) == 1
    assert _patches(after) < _patches(before)


def test_a_real_second_colour_inside_an_area_stays():
    data, arr = _bear("soft", cheeks=True)
    after = _clean(data)
    assert after["outlined"]["found"]
    head = _at(after, arr, 450, 720)
    for x, y in ((295, 535), (605, 535)):                     # the pink cheeks, drawn without a line
        cheek = _at(after, arr, x, y)
        assert cheek != head
        r, g, b = after["palette"][cheek]
        assert r > g + 40 and b > g                           # still pink
    eye = after["palette"][_at(after, arr, 365, 385)]
    assert min(eye) > 235                                     # the whites of the eyes stay white


def test_flat_outlined_art_keeps_its_colours():
    data, arr = _bear("none", cheeks=True, jpeg=False)
    before, after = _clean(data, on=False), _clean(data)
    assert len(after["palette"]) == len(before["palette"])
    assert _patches(after) == _patches(before)
    assert _at(after, arr, 295, 535) != _at(after, arr, 450, 720)


def test_a_small_gap_in_the_outline_does_not_stop_it():
    data, arr = _bear("soft", gap=True)
    after = _clean(data)
    assert after["outlined"]["found"]
    assert len({_at(after, arr, x, y) for x, y in HEAD}) == 1


@pytest.mark.parametrize("name", ["logo_badge.png", "logo_blocks.png", "logo_blocks.jpg",
                                  "logo_lines.png", "logo_badge_transparent.png"])
def test_logos_and_line_drawings_are_left_alone(name):
    from conftest import IMAGES
    data = (IMAGES / name).read_bytes()
    before, after = _clean(data, on=False), _clean(data)
    assert not after["outlined"]["changed"]
    assert after["palette"] == before["palette"]
    assert np.array_equal(after["labels"], before["labels"])


def test_a_black_and_white_drawing_is_not_outlined_art():
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)
    for box in ([60, 60, 300, 300], [320, 80, 540, 280], [100, 330, 500, 540], [200, 380, 300, 480]):
        d.ellipse(box, outline="black", width=8)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    after = _clean(buf.getvalue())
    assert not after["outlined"]["found"]


def test_two_sharp_colours_in_one_outlined_area_both_stay():
    """A shield with a black outline, half red and half blue with no line between: a
    design choice, not shading."""
    im = Image.new("RGB", (800, 800), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([100, 100, 400, 700], fill=(200, 30, 40))
    d.rectangle([400, 100, 700, 700], fill=(30, 60, 170))
    d.rectangle([100, 100, 700, 700], outline="black", width=10)
    for k, box in enumerate(([180, 180, 320, 320], [480, 180, 620, 320], [330, 450, 470, 590])):
        d.ellipse(box, fill=(250, 200, 40), outline="black", width=10)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    before, after = _clean(buf.getvalue(), on=False), _clean(buf.getvalue())
    assert after["palette"] == before["palette"]
    assert np.array_equal(after["labels"], before["labels"])


def test_the_switch_keeps_the_shades(tmp_path):
    data, _ = _bear("soft")
    kw = dict(fit_w_mm=88.9, fit_h_mm=88.9, debug=False)
    flat = run_pipeline(data, tmp_path / "a", **kw)
    kept = run_pipeline(data, tmp_path / "b", shading="keep", **kw)
    assert flat["outlined"] == {"found": True, "on": True, "changed": True}
    assert kept["outlined"]["found"] and not kept["outlined"]["on"]
    assert flat["stats"]["colors"] < kept["stats"]["colors"]
    assert len(flat["areas"]) < len(kept["areas"])
    assert flat["check"]["status"] != "red"


def test_openings_in_a_fill_stay_open_when_it_is_fitted_to_its_outline(tmp_path):
    """The head is fitted to the outline sewn round it; the eyes are openings in it that no
    line draws (a satin ring), and the whites are sewn first. Skin thread must not sew over
    either eye."""
    data, _ = _bear("hard")
    r = run_pipeline(data, tmp_path / "a", fit_w_mm=88.9, fit_h_mm=88.9, debug=False)
    skin = max(r["blocks"], key=lambda b: sum(len(s) for s in b["segments"]))
    pts = np.concatenate([np.array(s, float).reshape(-1, 2) for s in skin["segments"]])
    x0, y0, x1, y1 = r["bounds"]
    w, h = x1 - x0, y1 - y0
    for ex in (365, 535):                                   # the eyes' middles in the 900 grid
        cx = x0 + (ex - 116) / 668 * w
        cy = y0 + (400 - 56) / 708 * h
        assert not (np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) < 2.5).any()
