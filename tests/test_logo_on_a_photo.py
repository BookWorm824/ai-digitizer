"""A logo set on a photo: the photo is left out before anything is redrawn or sewn
(round 14, "Logo on a photo" notes)."""

import io

import cv2
import numpy as np
from PIL import Image

from app import config
from app.pipeline import clean, intake, optimize

H, W = 600, 900
SHAPE = np.array([[300, 120], [620, 120], [520, 300], [700, 300], [620, 480], [220, 480]])


def _png(rgb: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgb.astype(np.uint8)).save(buf, "PNG")
    return buf.getvalue()


def _scene(fade: float, seed: int = 1) -> np.ndarray:
    """A photo-like backdrop: soft blotches (trees, sky, banners), grain and a scoreboard's
    words, faded towards white by `fade`."""
    rng = np.random.default_rng(seed)
    img = np.zeros((H, W, 3), np.float32)
    for _ in range(60):
        c = rng.uniform(0, 255, 3).tolist()
        cv2.ellipse(img, (int(rng.integers(0, W)), int(rng.integers(0, H))),
                    (int(rng.integers(20, 160)), int(rng.integers(20, 120))), 0, 0, 360, c, -1)
    img = cv2.GaussianBlur(img, (0, 0), 3) + rng.normal(0, 12, (H, W, 3))
    cv2.putText(img, "GUEST 25", (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (40, 40, 40), 4)
    return np.clip(img * (1 - fade) + 255 * fade, 0, 255)


def _logo(img: np.ndarray, hole_from: np.ndarray | None = None) -> np.ndarray:
    """A flat outlined logo: a black-edged green block, a yellow disc with a white shine.
    With hole_from, a ring-shaped gap in the block shows that picture (the photo behind)."""
    img = img.copy()
    cv2.fillPoly(img, [SHAPE], (0, 0, 0))
    cv2.fillPoly(img, [((SHAPE - [460, 300]) * .9 + [460, 300]).astype(int)], (0, 100, 40))
    cv2.circle(img, (460, 300), 90, (0, 0, 0), -1)
    cv2.circle(img, (460, 300), 80, (250, 205, 0), -1)
    cv2.circle(img, (440, 280), 18, (255, 255, 255), -1)
    if hole_from is not None:
        gap = np.zeros((H, W), np.uint8)
        cv2.rectangle(gap, (300, 400), (380, 450), 1, -1)
        img[gap == 1] = hole_from[gap == 1]
    return img


def test_faded_photo_behind_a_logo_is_left_out():
    img = intake.run(_png(_logo(_scene(0.65))))
    assert img["backdrop_removed"]
    assert img["alpha"] is not None
    rgb = img["rgb"]
    h, w = rgb.shape[:2]
    # cropped to the logo (with a small margin), the scoreboard's words are gone
    assert w < 0.75 * W and h < 0.8 * H
    seen = img["alpha"] >= 128
    assert 0.5 < seen.mean() < 0.95
    # the logo's own white shine, shut inside it, is kept
    white = (rgb.min(axis=2) > 240) & seen
    assert white.sum() > 500


def test_the_photo_seen_through_a_gap_in_the_logo_is_left_out():
    scene = _scene(0.65)
    img = intake.run(_png(_logo(scene, hole_from=scene)))
    whole = intake.run(_png(_logo(scene)))
    assert img["backdrop_removed"] and whole["backdrop_removed"]
    rgb, seen = img["rgb"], img["alpha"] >= 128
    # the gap (81 x 51 px) shows the grainy photo: it becomes see-through...
    assert (~seen).sum() - (whole["alpha"] < 128).sum() > 3000
    # ... while the logo's own flat white shine stays
    assert ((rgb.min(axis=2) > 240) & seen).sum() > 500


def test_a_busy_photo_or_a_whole_scene_is_not_guessed_at():
    for pic in (_logo(_scene(0.0)), _scene(0.0)):
        img = intake.run(_png(pic))
        assert not img["backdrop_removed"]
        assert img["alpha"] is None


def test_a_logo_on_white_is_unchanged():
    pic = np.full((H, W, 3), 255, np.float32)
    img = intake.run(_png(_logo(pic)))
    assert not img["backdrop_removed"]
    assert img["bg_rgb"] == (255, 255, 255)


def test_no_ai_clean_up_sews_only_the_logo_colours():
    rules = config.rules_for("tshirt")
    cleaned = clean.run(intake.run(_png(_logo(_scene(0.65)))), 88.9, 88.9, rules)
    lab = [cv2.cvtColor(np.uint8([[c]]), cv2.COLOR_RGB2Lab)[0, 0].astype(float)
           for c in cleaned["palette"]]
    # black, green, yellow and the white shine: no greys or beiges from the photo
    for L, a, b in lab:
        greyish = 20 < L * 100 / 255 < 92 and np.hypot(a - 128, b - 128) < 12
        assert not greyish, cleaned["palette"]
    assert len(cleaned["palette"]) <= 4


def test_redraw_prompts_leave_the_scene_out():
    ctx = {"size_in": 3.5, "fabric": "a t-shirt", "max_colors": 6, "min_text_mm": 5.0,
           "text": ["LEGACY"]}
    for v in optimize.VARIANTS:
        p = optimize.build_prompt(v, ctx)
        assert "leave all of that out" in p
        assert "add no other text" in p
    assert "leave all of that out" in optimize.tweak_prompt("thicker outline", ctx)


def test_a_change_that_leaves_something_out_may_drop_words(monkeypatch):
    found = {"words": []}
    monkeypatch.setattr(optimize.ai, "read_text", lambda png: found["words"])
    want = ["LECA", "GUEST 25"]
    assert optimize.check_text(b"", want) is not None               # words lost: flagged
    assert optimize.check_text(b"", want, may_drop=True) is None     # asked to leave out
    found["words"] = ["LECA", "GUEST 26"]
    assert optimize.check_text(b"", want, may_drop=True) is not None  # changed: flagged
    found["words"] = ["LECA", "GUEST 25", "TIGERS"]
    assert optimize.check_text(b"", want, may_drop=True) is not None  # added: flagged
    assert optimize.LEAVE_OUT.search("drop the background. only the cougar")
    assert not optimize.LEAVE_OUT.search("make the outline thicker")
