"""Settings, digitizing rules and preset loading.

Everything a later "Advanced" drawer will show lives in RULES or in the JSON preset files,
never as a magic number inside a pipeline stage.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

APP_NAME = "AIDigitizer"
APP_DIR = Path(__file__).resolve().parent
PRESET_DIR = APP_DIR / "presets"
WEB_DIR = APP_DIR.parent / "web"

MM_PER_INCH = 25.4

# Starting values from the "Digitizing rules" table in BRIEF.md. All lengths in millimetres.
RULES: dict = {
    # Shapes and stitch types (see reports/Embroidery digitizing rules.md for sources)
    "min_detail_mm": 1.0,         # smaller than this won't sew
    "satin_min_mm": 1.6,          # narrower lines are sewn as running stitch, not a skinny
                                  # satin (A&E: a 4-ply run is the alternative to thin satin;
                                  # Embroidery Legacy: satin not under 1.5-2 mm)
    "line_bold_mm": 0.8,          # lines at least this wide get a heavier 4-pass run
    "satin_max_mm": 7.0,          # widest satin on wearables before it snags (Wilcom ~7)
    "satin": True,                # narrow columns are sewn as satin
    "bean_line_mm": 0.3,          # visible detail lines get a bean (triple) run (Goodall)
    "bean_stitch_mm": 2.0,        # bean stitch length (sources: about 2 mm)
    "text_run_mm": 4.0,           # lettering shorter than this is sewn as running-stitch letters
                                  # (satin letters under 4 mm close up: tried at 3.7 mm)
    # lines of a web sewn as satin are at least this wide: production files' narrowest satin
    # is 1.32 mm (median of 66, tools/study.py); Embroidery Legacy finds 1 mm "a little bit
    # too thin" and makes it 1.4 (xKr_22sUiPY 19:16), 1.5 for production caps (8uG7nanQapU 37:04)
    "satin_net_min_mm": 1.3,
    # clear fabric kept between two satin lines of a drawing (edge to edge); closer, the
    # shorter one becomes a running line (training "Small size declutter" rule 1: at least
    # 0.8 mm on flat goods, 1.0 mm on caps; Campbell Takeup Ep. 249, Fourthwall 1.3 mm)
    "line_gap_mm": 0.8,
    "text_narrow_satin_mm": 4.0,  # from here to 6 mm letters are a narrow (1.0-1.2 mm) satin
    "min_text_mm": 6.0,           # smallest cap height that reads cleanly in satin (Hatch, Melco)
    "auto_drop_text_mm": 2.0,     # text under this can't be read in thread: left out unless kept
    # Density and stitch lengths
    "fill_spacing_mm": 0.4,       # fill density as digitizing software states it: forward row
                                  # to forward row; thread lines are half this apart
    "fill_stitch_mm": 4.0,        # tatami stitch length (Wilcom 4; shorter ripples after washing)
    "run_stitch_mm": 2.5,
    "run_stitch_curve_mm": 1.5,   # on tight curves
    "max_stitch_mm": 7.0,         # longer stitches are split (Wilcom auto-split ~7 on wearables)
    "min_stitch_mm": 0.3,         # shorter stitches are dropped (deep-dive rule 33: drop under
                                  # 0.3 mm; 0.5 dropped the 0.45 mm turns at fill row ends,
                                  # which slanted every row start and made small fills zigzag)
    # Pull compensation, PER SIDE, as in Wilcom's table: cotton/drill 0.20, T-shirt 0.35,
    # fleece 0.40, lettering 0.2-0.3. Fabric presets override. Satin uses the full value
    # (less on very narrow columns); fill rows use 60 % of it, since fill pulls in less.
    "pull_comp_mm": 0.2,
    # Push compensation: satin stitches push the fabric outward at a column's open ends,
    # so a free end is sewn this much short (Embroidery Legacy: "cut open ends short by
    # about one stitch", shown on lettering at pHEsUIwDuyU 8:04; Campbell measured 0.13-0.20
    # mm of push past the end of full-density satin). Less on columns under 2 mm wide, none
    # on ends that join, tuck or mitre into another stroke.
    "push_comp_mm": 0.2,
    # Shortest satin stitch: where a column is narrower, its stitches are tilted along it
    # until each is this long (Embroidery Legacy: satin at least 1 mm, each stitch at least
    # 1 mm; 0.5 mm stitches sink, 0.4 mm can break thread or needle).
    "satin_stitch_min_mm": 1.0,
    "overlap_mm": 0.4,            # how far a color reaches under the colors sewn after it
    "under_border_share": 0.5,    # ...and under a satin border: this share of the border's
                                  # width (fabric presets: 0.65 on knits, 0.85 fleece/towels)
    # Words the user adds: the least clear gap between letters, and how much taller than
    # the style's own smallest size letters must be on this fabric before the app warns
    # (fabric presets: +1 mm on pique and knits, +2 mm on fleece and towels; caps 6.4 mm)
    "letter_gap_min_mm": 0.6,
    "letter_min_add_mm": 0.0,
    "letter_min_mm": 0.0,
    "trim_jump_mm": 2.5,          # jumps longer than this get a trim (Bernina 2, Wilcom 3)
    "max_colors": 6,
    "sew_enclosed_background": "auto",
    "flatten_outlined": True,     # outlined art (cartoons): one colour per closed-in area
    "hoop_margin_mm": 5.0,
    # Underlay
    "underlay": True,             # master switch for underlay
    "underlay_level": "medium",   # none | light | medium | medium-heavy | heavy (see rules_for)
    "underlay_edge_run": True,    # a run just inside the edge of every fill
    "underlay_spacing_mm": 3.0,   # row spacing of the fill underlay (0 = no fill underlay)
    # On knits, fill underlay laid exactly across the top rows sinks into the knit's lines;
    # it is turned this far off square instead (Embroidery Legacy nLnYwLh9e44 13:40, "offsets
    # itself a little bit"; the 15 degrees is our figure). Knit fabric presets set it.
    "underlay_turn_deg": 0.0,
    # Satin underlay may run round the column's edges. Not on knits (the stretch lets those
    # runs show outside the satin, 2P68985-Zak 45:05) or soft caps (the curve pushes them
    # out, b01 V9 49:03): there a zigzag across the column does the job.
    "satin_edge_underlay": True,
    "underlay_inset_mm": 0.5,     # edge-run inset (sources: 0.2-0.6)
    "underlay_min_width_mm": 3.0,  # shapes narrower than this get no fill underlay
    "satin_center_run_mm": 1.5,   # satin at least this wide gets a centre run (narrower: none)
    "satin_edge_run_mm": 2.5,     # ...at least this wide gets edge runs instead
    "satin_zigzag_mm": 4.0,       # ...at least this wide gets edge runs plus a zig-zag
    "tie_mm": 0.8,                # length of the lock stitches at thread starts and ends
    #                               (training 12-10 Step 4: 0.5-1.5 mm, never over 2 mm)
    "tie_passes": 1,              # back-and-forth passes per tie (1 = 2 tiny stitches,
    #                               Wilcom's default tie-off; up to 3)
    "tie_small_mm": 0.5,          # ties on parts under 1.5 mm wide and letters under 5 mm
    "machine_spm": 650,           # stitches per minute, for the sew-time estimate
    "large_fill_mm2": 2000.0,     # "big solid area" warning threshold
    "cap_mode": False,            # hats: sew centre-out, bottom-up
    "knockdown": False,           # towels: flatten the pile under the design first
    # (training 12-10 "Knockdown and basting": one open layer at about 45 degrees, rows
    # 1.8 mm apart, 4 mm stitches, 3 mm past the design on towels; a second layer at 90
    # degrees and 1.2 mm only for deep pile such as sherpa and faux fur)
    "contour_spacing_mm": 0.45, "contour_stitch_mm": 2.5,
    "knockdown_spacing_mm": 1.8,
    "knockdown_stitch_mm": 4.0,
    "knockdown_offset_mm": 3.0,
    "knockdown_layers": 1,
    "knockdown_deep_spacing_mm": 1.2,
    "knockdown_shape": "outline",   # outline | box | oval
    "knockdown_raise_letters": False,  # leave bold letters out so they stand up in the pile
    # Basting: a long running stitch round the design, sewn first and pulled out after, to
    # hold floated fabric and topping (Hatch 4 mm, mySewnet 4, PEP 6; 3-5 mm out on pile,
    # about 1 on knits, 2-3 on wovens)
    "baste": "off",               # off | outline | box
    "baste_gap_mm": 2.5,
    "baste_stitch_mm": 5.0,
    "work_px_per_mm": 10.0,       # working resolution of the cleanup pass
    "work_max_px": 2400,
    "min_gap_mm": 0.25,           # unsewn gaps narrower than this are filled in. (0.5 merged the
                                  # walls of a line drawing into blobs at left-chest size; lines
                                  # are now sewn at a set width, which keeps gaps open)
    "min_enclosed_mm2": 25.0,     # blank areas inside the design smaller than this (letter
                                  # counters) stay open fabric rather than being sewn
}


def data_dir() -> Path:
    """Where the app keeps the user's files (jobs, settings, log). Never inside the code folder,
    so an update can't wipe it."""
    override = os.environ.get("AIDIGITIZER_DATA")
    if override:
        base = Path(override)
    else:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


@lru_cache(maxsize=None)
def _load_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fabrics() -> dict:
    """All fabric presets, keyed by id, in display order."""
    out = {}
    for p in sorted((PRESET_DIR / "fabrics").glob("*.json")):
        d = _load_json(str(p))
        out[d["id"]] = d
    return dict(sorted(out.items(), key=lambda kv: kv[1].get("order", 99)))


def hoops() -> list:
    return _load_json(str(PRESET_DIR / "hoops.json"))


def sizes() -> list:
    return _load_json(str(PRESET_DIR / "sizes.json"))


def machines() -> list:
    return _load_json(str(PRESET_DIR / "machines.json"))


# How much fill underlay each level means: (edge run?, fill-underlay row spacing in mm).
# Rows at least 3 mm apart: Embroidery Legacy's digitizers use 3-5 mm and call 2-2.5 mm "a
# waste of stitches" that adds count without holding any better (nf-5dk6JKTY 6:20-7:07,
# 12:08; rule sheet 38). Campbell: perpendicular, 3-4 mm.
UNDERLAY_LEVELS = {
    "none": (False, 0.0),
    "light": (True, 0.0),            # edge run only: stable fabrics like denim
    "medium": (True, 4.0),
    "medium-heavy": (True, 3.5),
    "heavy": (True, 3.0),            # stretchy knits and deep pile
}

# The "softer <-> denser" slider: how much further apart or closer the stitch rows sit.
DENSITY_STEPS = {-2: 1.25, -1: 1.12, 0: 1.0, 1: 0.92, 2: 0.85}


def rules_for(fabric_id: str, overrides: dict | None = None, density: int = 0) -> dict:
    """RULES with the fabric preset's values (and any explicit overrides) applied."""
    r = dict(RULES)
    fab = fabrics().get(fabric_id) or fabrics()["tshirt"]
    r.update(fab.get("rules", {}))
    if overrides:
        r.update({k: v for k, v in overrides.items() if v is not None})
    edge, spacing = UNDERLAY_LEVELS.get(r["underlay_level"], UNDERLAY_LEVELS["medium"])
    r["underlay"] = bool(r["underlay"]) and r["underlay_level"] != "none"
    r["underlay_edge_run"] = edge
    r["underlay_spacing_mm"] = spacing
    r["fill_spacing_mm"] = round(
        r["fill_spacing_mm"] * DENSITY_STEPS.get(int(density), 1.0), 3)
    return r
