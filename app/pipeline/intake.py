"""Stage 1 — Intake.

Open the picture, turn it the right way up, deal with transparency, bring very small or very
large pictures to a sensible size, and crop away empty border so the design fills the frame.
"""

from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .common import PipelineError, save_debug

MAX_SIDE = 4096
MIN_SIDE = 800

# A logo set on a photo (a screenshot of a team page, a logo over a faded picture of the
# field): shops crop to the artwork and drop everything behind it before digitizing, since
# whatever is left in the picture gets stitched ("Logo on a photo" notes N1-N3). The
# background is what the picture's edge is made of and what joins up with the edge, never
# "every pixel of that colour", so white inside the logo stays (N8). The logo is what stands
# out from it: flat, stronger colours, a sharp edge (N10-N13).
BACKDROP_RING = 0.03        # the picture's edge, this share of its short side
BACKDROP_COLORS = 8         # the backdrop's colours are learnt from the edge as this many
BACKDROP_DELTA_E = 22.0     # a pixel this close to one of them is backdrop-coloured
BACKDROP_WORK = 600         # worked out at this many pixels on the long side
BACKDROP_SHARE = (0.03, 0.85)   # the logo covers this share of the picture
BACKDROP_PART = 0.05        # a separate piece of the logo is at least this share of the main one
BACKDROP_STRAY = 0.04       # at most this share of the backdrop may stand out like the logo
BACKDROP_GRAIN = 0.5        # a gap inside the logo showing the photo is at least this share
                            # as grainy as the photo round the edge (the logo's blanks are flat)


def _border_background(rgb: np.ndarray):
    """If the picture's border is (almost) one flat color, return that color, else None."""
    h, w = rgb.shape[:2]
    t = max(2, int(round(min(h, w) * 0.01)))
    border = np.concatenate([
        rgb[:t].reshape(-1, 3), rgb[-t:].reshape(-1, 3),
        rgb[:, :t].reshape(-1, 3), rgb[:, -t:].reshape(-1, 3),
    ]).astype(np.int16)
    med = np.median(border, axis=0)
    close = np.abs(border - med).max(axis=1) <= 24
    if close.mean() >= 0.7:
        return tuple(int(v) for v in med)
    return None


def photo_backdrop(rgb: np.ndarray):
    """If the design sits on a photo or a busy scene that it clearly stands out from, return
    a mask of the design (True = design), else None. Only a confident answer counts: a
    full-colour busy photo the logo blends into, or a picture that is all scene, is left as it
    is (the AI is then told to leave the scene out)."""
    h, w = rgb.shape[:2]
    f = min(1.0, BACKDROP_WORK / max(h, w))
    small = cv2.resize(rgb, (max(8, round(w * f)), max(8, round(h * f))),
                       interpolation=cv2.INTER_AREA) if f < 1 else rgb
    sh, sw = small.shape[:2]
    lab = cv2.cvtColor(small.astype(np.float32) / 255.0, cv2.COLOR_RGB2Lab)
    t = max(2, round(min(sh, sw) * BACKDROP_RING))
    ring = np.zeros((sh, sw), bool)
    ring[:t] = ring[-t:] = True
    ring[:, :t] = ring[:, -t:] = True
    cv2.setRNGSeed(0)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, _, centers = cv2.kmeans(np.ascontiguousarray(lab[ring]), BACKDROP_COLORS, None, crit, 3,
                               cv2.KMEANS_PP_CENTERS)
    d = np.min(np.linalg.norm(lab[:, :, None, :] - centers[None, None], axis=3), axis=2)
    near = (d <= BACKDROP_DELTA_E).astype(np.uint8)
    # the backdrop: backdrop-coloured areas that join up with the edge of the picture
    n, cc = cv2.connectedComponents(near, connectivity=4)
    edge = np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]]))
    backdrop = np.isin(cc, edge[edge != 0]) & (near == 1)
    rest = (~backdrop).astype(np.uint8)
    rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    rest = cv2.morphologyEx(rest, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, cc, st, _ = cv2.connectedComponentsWithStats(rest, connectivity=8)
    inner = [i for i in range(1, n)
             if st[i, 0] > 0 and st[i, 1] > 0 and st[i, 0] + st[i, 2] < sw
             and st[i, 1] + st[i, 3] < sh]          # pieces clear of the picture's edge
    if not inner:
        return None
    main = max(st[i, cv2.CC_STAT_AREA] for i in inner)
    keep = np.isin(cc, [i for i in inner if st[i, cv2.CC_STAT_AREA] >= BACKDROP_PART * main])
    share = keep.mean()
    if not BACKDROP_SHARE[0] <= share <= BACKDROP_SHARE[1]:
        return None
    # the rest of the picture must really be backdrop: a busy photo leaves lots of pieces
    # that stand out just as much as the logo
    stray = (rest.astype(bool) & ~keep).sum() / max(1, (~keep).sum())
    if stray > BACKDROP_STRAY:
        return None
    # ... and the logo must stand out from it, all round its edge
    ring_out = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~keep
    if ring_out.any() and np.median(d[ring_out]) > BACKDROP_DELTA_E:
        return None
    mask = keep.astype(np.uint8)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(mask, cnts, -1, 1, -1)          # whatever the logo encloses is logo...
    # ... unless it is the photo seen through a gap (between teeth, say): backdrop-coloured
    # and grainy, where the logo's own blanks are flat
    n, cc = cv2.connectedComponents((mask.astype(bool) & (near == 1)).astype(np.uint8),
                                    connectivity=4)
    L = lab[:, :, 0]
    grain = np.abs(L - cv2.GaussianBlur(L, (0, 0), 1.5))
    photo_grain = float(np.median(grain[ring]))
    for i in range(1, n):
        gap = cc == i
        core = cv2.erode(gap.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        if core.sum() >= 12 and photo_grain > 0.05 \
                and float(np.median(grain[core])) >= BACKDROP_GRAIN * photo_grain:
            mask[gap] = 0
    if f < 1:
        mask = cv2.resize(mask.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) >= 0.5
    return mask.astype(bool)


def run(data: bytes, debug_dir: Path | None = None) -> dict:
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise PipelineError(
            "We couldn't open that picture. Please use a PNG, JPG or WEBP file.")

    img = ImageOps.exif_transpose(img).convert("RGBA")
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    if max(img.size) < MIN_SIDE:
        f = MIN_SIDE / max(img.size)
        img = img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))),
                         Image.LANCZOS)

    rgba = np.asarray(img)
    alpha = rgba[:, :, 3]
    has_alpha = bool((alpha < 250).mean() > 0.002)

    # Flatten onto white so see-through pixels have a defined color.
    a = (alpha.astype(np.float32) / 255.0)[:, :, None]
    rgb = (rgba[:, :, :3].astype(np.float32) * a + 255.0 * (1 - a)).round().astype(np.uint8)

    bg_rgb = None
    backdrop_removed = False
    if has_alpha:
        content = alpha >= 128
    else:
        alpha = None
        bg_rgb = _border_background(rgb)
        if bg_rgb is not None:
            diff = np.abs(rgb.astype(np.int16) - np.array(bg_rgb, np.int16)).max(axis=2)
            content = diff > 28
        else:
            logo = photo_backdrop(rgb)
            if logo is not None:
                # as if the logo had come cut out on a see-through background
                backdrop_removed = True
                alpha = np.where(logo, 255, 0).astype(np.uint8)
                rgb = np.where(logo[:, :, None], rgb, 255).astype(np.uint8)
                content = logo
            else:
                content = np.ones(rgb.shape[:2], bool)

    if content.mean() < 0.0005:
        raise PipelineError(
            "This picture looks blank. Try a picture with a clear design on a plain background.")

    # Crop to the design, leaving a small margin.
    ys, xs = np.nonzero(content)
    h, w = content.shape
    m = int(round(max(h, w) * 0.02)) + 2
    y0, y1 = max(0, ys.min() - m), min(h, ys.max() + 1 + m)
    x0, x1 = max(0, xs.min() - m), min(w, xs.max() + 1 + m)
    rgb = np.ascontiguousarray(rgb[y0:y1, x0:x1])
    if alpha is not None:
        alpha = np.ascontiguousarray(alpha[y0:y1, x0:x1])

    save_debug(debug_dir, "01_intake.png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return {"rgb": rgb, "alpha": alpha, "bg_rgb": bg_rgb, "backdrop_removed": backdrop_removed}
