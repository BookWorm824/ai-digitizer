"""The image -> stitch file pipeline. One module per stage (see BRIEF.md, "Under the hood").

run_pipeline() runs the local stages: intake, clean, vectorize, classify, stitch, sequence,
validate, export. The two AI stages (analyze, optimize) run before it, from app/cleanup.py,
and hand it the picture the user chose.
"""

from __future__ import annotations

import hashlib
import math
import json
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Callable

from .. import ai, config, threads
from shapely.ops import unary_union

from . import (aiplan, analyze, applique, classify, clean, edits as edits_stage, export, handwork, intake, ith,
               simplify,
               lettering, optimize, sequence, split, stitch, validate, vectorize)
from .common import PipelineError, hex_of

__all__ = ["run_pipeline", "PipelineError"]

# The picture work (intake through classify, plus any ChatGPT plan and review) for the last
# few designs. A change made on the preview (an edit, a new colour for one part) reuses it and
# only lays the stitches again, so it shows in a second or two instead of starting over.
PREP_KEEP = 4
_PREP: "OrderedDict[str, dict]" = OrderedDict()
_PREP_LOCK = threading.Lock()


def _prep_key(data: bytes, **settings) -> str:
    h = hashlib.sha1(data)
    h.update(json.dumps(settings, sort_keys=True, default=str).encode())
    return h.hexdigest()


def _copy_classified(c: dict) -> dict:
    """A copy whose lists and object dicts can be changed without touching the kept one
    (the shapes themselves never change)."""
    return dict(c, objects=[dict(o) for o in c["objects"]], order=list(c["order"]),
                rows=[dict(r) for r in c.get("rows", [])])


def forget_prepared() -> None:
    with _PREP_LOCK:
        _PREP.clear()


# What the user sees while each stage runs.
LABELS = {
    "intake": "Opening your picture…",
    "clean": "Cleaning up your art…",
    "vectorize": "Tracing the shapes…",
    "classify": "Choosing stitch types…",
    "plan": "ChatGPT is planning the stitches…",
    "review": "ChatGPT is checking the stitches…",
    "stitch": "Laying stitches…",
    "sequence": "Planning the sewing order…",
    "validate": "Checking the design…",
    "split": "Splitting it into hoopings…",
    "export": "Saving your files…",
}


def sew_minutes(plan: dict, rules: dict) -> int:
    """About how long the design takes to sew. Training 12-10 (Wilcom's run-time figures):
    stitches at the machine's speed, about 4 s for each trim, and a colour change at 30 s, a
    middle figure between a multi-needle machine (6-9 s) and rethreading a one-needle home
    machine by hand (1-2 min)."""
    m = (plan["stitch_count"] / rules["machine_spm"] + plan.get("trims", 0) * 4 / 60
         + plan["color_changes"] * 0.5)
    return max(1, round(m))


def _owned_threads() -> dict:
    """The user's "Threads I own" lists (empty when she hasn't made any, or in tests)."""
    try:
        from .. import settings                     # noqa: PLC0415
        owned = settings.load().get("owned_threads") or {}
        return owned if isinstance(owned, dict) else {}
    except Exception:  # noqa: BLE001 - a broken settings file mustn't stop a design
        return {}


COLOR_WORDS = [((0, 0, 0), "black"), ((255, 255, 255), "white"), ((128, 128, 128), "grey"),
               ((200, 30, 40), "red"), ((230, 120, 30), "orange"), ((240, 200, 40), "yellow"),
               ((40, 150, 60), "green"), ((30, 70, 160), "blue"), ((110, 50, 150), "purple"),
               ((230, 120, 170), "pink"), ((120, 75, 40), "brown"), ((200, 170, 120), "tan"),
               ((120, 20, 40), "maroon"), ((20, 30, 70), "navy"), ((0, 140, 140), "teal")]


def color_word(rgb) -> str:
    import numpy as np
    """A plain name for a thread color ("the red"), for messages."""
    from .. import threads
    lab = threads._lab(np.array([rgb], float))[0]
    best = min(COLOR_WORDS, key=lambda cw: float(np.linalg.norm(threads._lab(np.array([cw[0]], float))[0] - lab)))
    return best[1]


BURIED_MM2 = 4.0        # a color hidden under later ones by more than this is pointed out


def buried_colors(classified: dict, palette: list, rules: dict) -> list[str]:
    """With the user's own color order: which colors are now sewn under a color that covers
    them (beyond the usual small overlap), so part of them won't show."""
    shapes = {}
    for o in classified["objects"]:
        if o["kind"] in ("fill", "satin") and not o.get("texture"):
            shapes.setdefault(o["color"], []).append(edits_stage.shape_of(o))
    order = [c for c in classified["order"] if c in shapes]
    auto = classified.get("auto_order") or order
    was = {c: k for k, c in enumerate(auto)}
    out = []
    for i, c in enumerate(order):
        mine = unary_union(shapes[c])
        for d in order[i + 1:]:
            if was.get(d, 1e9) > was.get(c, -1):
                continue                # in its usual order: sewing over it is meant
            over = mine.intersection(unary_union(shapes[d]).buffer(-rules.get("overlap_mm", 0.5) - 0.3))
            if over.area > BURIED_MM2:
                a, b = color_word(palette[c]), color_word(palette[d])
                out.append(f"With this color order, the {a} is sewn before the {b} on top of it, "
                           f"so about {over.area:.0f} mm² of the {a} will be hidden.")
                break
    return out


def run_pipeline(data: bytes, out_dir: Path, name: str = "design", *,
                 fit_w_mm: float = 88.9, fit_h_mm: float = 88.9, fabric_id: str = "tshirt",
                 max_colors: int | None = None, overrides: dict | None = None,
                 density: int = 0, hints: dict | None = None, inside: str = "auto",
                 shading: str = "auto",
                 edits: list | None = None, project: dict | None = None,
                 letters: str = "auto", ai_assist: bool = False, ai_review: bool = True,
                 garment: str | None = None, prep: dict | None = None,
                 progress: Callable[[str], None] | None = None, debug: bool = True,
                 reuse: bool = False, files_later: bool = False) -> dict:
    """Run every stage and return a JSON-able summary. Files land in out_dir.
    With `reuse`, the picture work for the same picture and settings is kept and reused
    (the app turns this on, so changes made on the preview show quickly). With
    `files_later`, nothing is saved yet (the app draws the stitches itself); the summary's
    "_write_files" saves the preview picture and the machine files when called, and returns what to fill in ("files", the project's "dieline" and
    "extras", and any red "messages")."""
    out_dir = Path(out_dir)
    debug_dir = out_dir / "debug" if debug else None
    project = ith.normalize(project)
    if project:                 # an in-the-hoop project sets its own material and art size
        fabric_id = ith.PROJECTS[project["type"]]["fabric"]
        fit_w_mm, fit_h_mm = ith.decoration_fit(project)
    fabric = config.fabrics().get(fabric_id) or config.fabrics()["tshirt"]
    density = max(-2, min(2, int(density)))
    rules = config.rules_for(fabric["id"], overrides, density)
    if max_colors:
        rules["max_colors"] = int(max_colors)
    # Text too small for any stitch to make readable is left out by default (a professional
    # drops or moves it, deep-dive rule 25 / 60); a negative value means "keep everything".
    rules["drop_text_mm"] = rules.get("auto_drop_text_mm", 2.0)
    if (overrides or {}).get("drop_text_mm"):
        v = float(overrides["drop_text_mm"])
        rules["drop_text_mm"] = 0.0 if v < 0 else v
    if inside in ("sew", "open"):       # the user's own choice for blank areas inside the design
        rules["sew_enclosed_background"] = inside == "sew"
    if shading == "keep":               # outlined art: keep the shades as their own colours
        rules["flatten_outlined"] = False
    if garment:                         # "#rrggbb": decides whether blank areas need thread
        try:
            v = int(garment.lstrip("#")[:6], 16)
            rules["garment_rgb"] = (v >> 16 & 255, v >> 8 & 255, v & 255)
        except ValueError:
            pass

    # Holding the fabric down: flattening (knockdown) changes how lines are planned, so it is
    # part of the picture work; basting and raised letters only change the stitches.
    prep = prep or {}
    flat = prep.get("flatten", "auto")
    if flat in ("off", "light", "deep"):
        rules["knockdown"] = flat != "off"
        if flat == "deep":
            rules["knockdown_layers"] = 2

    def say(stage):
        if progress:
            progress(LABELS[stage])

    key = _prep_key(data, fit=(round(fit_w_mm, 3), round(fit_h_mm, 3)), fabric=fabric["id"],
                    rules=rules, hints=hints or {}, letters=letters, ai=bool(ai_assist),
                    review=bool(ai_review))
    with _PREP_LOCK:
        kept = _PREP.get(key) if reuse else None
        if kept is not None:
            _PREP.move_to_end(key)
    if kept is not None:
        rules = dict(kept["rules"])
        classified, palette0, ref = _copy_classified(kept["classified"]), kept["palette"], kept["ref"]
        cleaned_inside, ai_info = kept["inside"], dict(kept["ai_info"])
        cleaned_outlined = kept.get("outlined")
        ai_plan = vec = None
    else:
        say("intake")
        img = intake.run(data, debug_dir)
        if rules.get("auto_simplify", True):
            # fine pen drawings (window panes, stonework, leafy trees) are redrawn for their
            # stitched size first; art that is already bold enough passes through unchanged
            simple = simplify.run(img, fit_w_mm, fit_h_mm, debug_dir)
            if simple is not None:
                img = simple
                rules["drawn_line_mm"] = simple.get("line_mm", simplify.LINE_W_MM)  # its lines
        say("clean")
        cleaned = clean.run(img, fit_w_mm, fit_h_mm, rules, debug_dir)
        say("vectorize")
        vec = vectorize.run(cleaned, fit_w_mm, fit_h_mm, rules, debug_dir)
        vec["inside_color"] = cleaned.get("inside_color")
        say("classify")
        if letters not in ("auto", "retype", "trace"):
            letters = "auto"
        classified = classify.run(vec, rules, debug_dir, text=(hints or {}).get("text"),
                                  letters=letters)
        inside_c = cleaned.get("inside_color")
        if (cleaned.get("squeezed") and inside_c is not None
                and not any(o["color"] == inside_c for o in classified["objects"])):
            # The slot kept for blank areas went unused (they were all the insides of letters,
            # left as open fabric), but it cost the design a color: clean up again without it.
            rules = dict(rules, max_colors=rules["max_colors"] + 1)
            cleaned = clean.run(img, fit_w_mm, fit_h_mm, rules, debug_dir)
            vec = vectorize.run(cleaned, fit_w_mm, fit_h_mm, rules, debug_dir)
            vec["inside_color"] = cleaned.get("inside_color")
            classified = classify.run(vec, rules, debug_dir, text=(hints or {}).get("text"),
                                      letters=letters)
            rules["max_colors"] -= 1

        # ChatGPT as the digitizer's judgment (aiplan.py): what each part is and how to sew it.
        ai_info = {"used": False, "reviewed": False, "notes": [], "problem": None}
        size_text = f"{max(fit_w_mm, fit_h_mm) / config.MM_PER_INCH:.1f} inches across"
        fabric_text = f"a {fabric['name'].lower()}"
        ai_plan = None
        if ai_assist:
            say("plan")
            try:
                ai_plan = aiplan.make_plan(vec, size_text, fabric_text)
            except ai.AIUnavailable as e:
                ai_info["problem"] = e.reason
            if ai_plan:
                if debug_dir is not None:
                    debug_dir.mkdir(parents=True, exist_ok=True)
                    (debug_dir / "06a_ai_plan_map.png").write_bytes(ai_plan["png"])
                ai_info["used"] = True
                ai_info["notes"] = list(ai_plan["notes"])
                say("classify")
                classified = classify.run(vec, rules, debug_dir, text=(hints or {}).get("text"),
                                          letters=letters, plan=ai_plan)

        palette0 = list(cleaned["palette"])
        bx0, by0, bx1, by1 = vec["bounds"]
        ref = max(bx1 - bx0, by1 - by0)         # what click positions are fractions of
        cleaned_inside = cleaned["inside"]
        cleaned_outlined = cleaned.get("outlined")

    late = {"baste": prep.get("baste") if prep.get("baste") in ("outline", "box") else "off",
            "knockdown_raise_letters": bool(prep.get("raise_letters")),
            "knockdown_shape": prep.get("flatten_shape")
            if prep.get("flatten_shape") in ("outline", "box", "oval") else "outline"}
    rules.update(late)

    def build(classified):
        palette, applied = list(palette0), 0
        if edits:                           # the user's own changes, made on the preview
            classified, palette, applied = edits_stage.apply(classified, palette, edits, ref, rules)
            if not classified["objects"]:
                raise PipelineError("There is nothing left to stitch. Undo your last change.")
        say("stitch")
        r = dict(rules, **(classified.get("rules_over") or {}))   # the user's own ties and trims
        stitched = stitch.run(classified, r, debug_dir)
        fabric_parts = applique.pieces_of(classified["objects"])
        if not stitched["objects"] and not fabric_parts:
            raise PipelineError(
                "Everything in this picture is too small to stitch at this size. Try a bigger size.")
        say("sequence")
        if stitched["objects"]:
            plan = sequence.run(stitched, palette, r, classified["order"], debug_dir,
                                fixed=bool(classified.get("order_fixed")))
        else:                               # every part is fabric: only the appliqué steps
            plan = {"blocks": [], "stitch_count": 0, "trims": 0, "color_changes": 0,
                    "bounds": (0.0, 0.0, 0.0, 0.0), "stops_at_change": [], "ends": {}}
        if fabric_parts:                    # appliqué: outline, stop, tack-down, border
            plan, pieces = applique.add(plan, classified["objects"], palette, classified["order"], r)
            plan["applique"] = pieces
        return classified, palette, applied, stitched, plan

    base = classified                       # the design before the user's own changes
    classified, palette, applied, stitched, plan = build(_copy_classified(base))
    if ai_plan and ai_review:
        # one round of review: ChatGPT looks at the stitches and names what would sew badly
        say("review")
        try:
            verdict = aiplan.review(ai_plan, vec, plan, size_text, fabric_text)
        except ai.AIUnavailable as e:
            verdict = None
            ai_info["problem"] = ai_info["problem"] or e.reason
        if verdict:
            if debug_dir is not None:
                (debug_dir / "08a_ai_review_map.png").write_bytes(verdict["png"])
            ai_info["reviewed"] = True
            ai_info["notes"] = (verdict["notes"] or ai_info["notes"])[:3]
            if verdict["changed"]:
                say("classify")
                again = classify.run(vec, rules, debug_dir, text=(hints or {}).get("text"),
                                     letters=letters, plan=ai_plan)
                base = again
                classified, palette, applied, stitched, plan = build(_copy_classified(base))
    if reuse and kept is None:
        with _PREP_LOCK:
            _PREP[key] = {"rules": dict(rules), "classified": _copy_classified(base),
                          "palette": list(palette0), "ref": ref, "inside": cleaned_inside,
                          "outlined": cleaned_outlined,
                          "ai_info": dict(ai_info)}
            while len(_PREP) > PREP_KEEP:
                _PREP.popitem(last=False)
    made = None
    if project:                 # wrap the construction steps around the decoration
        decoration = unary_union([o["shape"] for o in stitched["objects"] if o.get("shape") is not None])
        plan, made = ith.build(plan, decoration, project, rules)
    if edits:                   # single stitches the user changed by hand, done last
        n_ok, lost = handwork.stitch_edits(plan, edits, ref)
        applied += n_ok
        if lost:
            classified = dict(classified, edit_notes=list(classified.get("edit_notes", [])) + lost)
    say("validate")
    if prep.get("baste") in ("outline", "box") and rules.get("no_baste"):
        prep_note = (f"No basting line on {fabric['name'].lower()}: the needle holes would stay "
                     "in it. Hold it with tape or spray adhesive instead.")
    else:
        prep_note = None
    check = validate.run(plan, stitched, classified, fabric, config.hoops(), rules,
                         dict(hints or {}, density=density), debug_dir)
    hooped = None
    if (check["hoop"] is None and plan["stitch_count"] and not made and not plan.get("applique")
            and rules.get("split_big", True)):
        # Too big for the largest hoop: sewn in several hoopings (split.py), one file each
        say("split")
        r_split = dict(rules, **(classified.get("rules_over") or {}))

        def build_part(objs):
            st = stitch.run(dict(classified, objects=[dict(o) for o in objs]), r_split, None)
            if not st["objects"]:
                return {"blocks": [], "stitch_count": 0, "trims": 0, "color_changes": 0,
                        "bounds": (0.0, 0.0, 0.0, 0.0)}
            return sequence.run(st, palette, r_split, classified["order"], None,
                                fixed=bool(classified.get("order_fixed")))
        hooped = split.make(classified, config.hoops(), r_split, build_part)
    if hooped:
        too_big = [m for m in check["messages"] if m["text"].startswith("This design is too big for")]
        check["messages"] = [m for m in check["messages"] if m not in too_big]
        n_h = len(hooped["hoopings"])
        check["messages"].insert(0, {"level": "yellow", "fixes": too_big[0]["fixes"] if too_big else [],
                                     "text": f"Too big for one hoop, so it is split into {n_h} hoopings "
                                             f"of the {hooped['hoop']['name']} hoop"
                                             + (" turned sideways" if hooped["turned"] else "")
                                             + ". The Download step has a file for each one and a "
                                               "sheet showing how to line them up."})
        for text in hooped["problems"]:
            check["messages"].append({"level": "yellow", "text": text, "fixes": []})
        # Only just over? (Training 12-11: shrinking a little beats an extra hooping that
        # sews a thin strip.) Offer the biggest size that needs fewer hoopings, if it is
        # no more than 15 % smaller.
        light = [h["n"] for h in hooped["hoopings"]
                 if h["plan"]["stitch_count"] < 0.05 * plan["stitch_count"]]
        bx0, by0, bx1, by1 = plan["bounds"]
        side = max(bx1 - bx0, by1 - by0)
        now_in = side / config.MM_PER_INCH
        if light and side > 0:
            size = math.floor(now_in * 4) / 4 - 0.25
            while size >= 0.85 * now_in:
                k = size / now_in
                lay = split.layout((0.0, 0.0, (bx1 - bx0) * k, (by1 - by0) * k), config.hoops(),
                                   r_split["hoop_margin_mm"])
                if lay is not None and lay["nx"] * lay["ny"] < n_h:
                    fewer = lay["nx"] * lay["ny"]
                    which = " and ".join(str(n) for n in light)
                    check["messages"].append({
                        "level": "yellow",
                        "text": f"Hooping{'s' if len(light) > 1 else ''} {which} only sew{'' if len(light) > 1 else 's'} "
                                f"a thin strip at the edge. At {size:g} in it needs {fewer} hoopings.",
                        "fixes": [{"label": f"Make it {size:g} in ({fewer} hoopings)",
                                   "set": {"size_in": size}}]})
                    break
                if lay is None:
                    break
                size -= 0.25
        check["status"] = "red" if any(m["level"] == "red" for m in check["messages"]) else "yellow"
    say("export")
    preview_path = str(out_dir / f"{name}_preview.png")
    notes = [prep_note] if prep_note else []
    if classified.get("order_fixed"):
        notes += buried_colors(classified, palette, rules)
    notes += list(dict.fromkeys(classified.get("edit_advice") or []))
    for text in notes:
        check["messages"].append({"level": "yellow", "text": text, "fixes": []})
        if check["status"] == "green":
            check["status"] = "yellow"
    for c in dict.fromkeys(plan.get("stops_at_change") or []):
        # (a note, not a warning: the design is no worse for it)
        check["messages"].append({"level": "note", "fixes": [], "text":
                                  f"The machine stops for the {color_word(palette[c])} thread there "
                                  "anyway, so that stop needs nothing extra."})
    if made:
        for text in made["problems"]:
            check["messages"].append({"level": "red", "text": text, "fixes": []})
            check["status"] = "red"

    def write_all() -> dict:
        """Write the machine files (and a project's extra files). Returns the parts of the
        summary that depend on them, plus any file that failed its safety check."""
        export.preview(plan, out_dir, name, debug_dir)
        files = export.write_files(plan, out_dir, name)
        dieline, extras = {}, {}
        if made:                # the placement line alone, as its own file, for cutting to shape
            dieline = export.write_files(made["dieline_plan"], out_dir, f"{name} dieline")
            for k, extra in made["extras"].items():   # parts sewn as their own file (plush ears)
                extras[k] = {"title": extra["title"],
                             "files": export.write_files(extra["plan"], out_dir, f"{name} {k}")}
        bad = [{"level": "red",
                "text": f"The {fmt.upper()} file didn't pass its safety check, so don't sew it. "
                        "Please try again.", "fixes": []}
               for fmt, info in files.items() if not info["ok"]]
        hooping_files = {}
        for h in (hooped or {}).get("hoopings", []):
            got = export.write_files(h["plan"], out_dir, f"{name} hooping {h['n']} of {h['of']}")
            hooping_files[str(h["n"])] = got
            bad += [{"level": "red", "fixes": [],
                     "text": f"The {fmt.upper()} file for hooping {h['n']} didn't pass its safety "
                             "check, so don't sew it. Please try again."}
                    for fmt, info in got.items() if not info["ok"]]
        return {
            "files": {fmt: {"ok": info["ok"], "path": info["path"], "stitches": info["stitches"]}
                      for fmt, info in files.items()},
            "dieline": {fmt: {"ok": info["ok"], "path": info["path"]}
                        for fmt, info in dieline.items()},
            "extras": {k: {"title": e["title"],
                           "files": {fmt: {"ok": info["ok"], "path": info["path"]}
                                     for fmt, info in e["files"].items()}}
                       for k, e in extras.items()},
            "hoopings": {k: {fmt: {"ok": info["ok"], "path": info["path"]}
                             for fmt, info in got.items()}
                         for k, got in hooping_files.items()},
            "messages": bad,
        }

    if files_later:
        written = {"files": {}, "dieline": {}, "extras": {}, "hoopings": {}, "messages": []}
    else:
        written = write_all()
        for m in written["messages"]:
            check["messages"].append(m)
            check["status"] = "red"

    w, h = check["width_mm"], check["height_mm"]
    owned = _owned_threads()
    result = {
        "name": name,
        "stats": {
            "width_mm": round(w, 1), "height_mm": round(h, 1),
            "width_in": round(w / config.MM_PER_INCH, 2),
            "height_in": round(h / config.MM_PER_INCH, 2),
            "stitches": plan["stitch_count"],
            "colors": len({b["color"] for b in plan["blocks"] if b["color"] >= 0}),
            "size_in": round(max(w, h) / config.MM_PER_INCH, 2),
            "satin_columns": sum(1 for o in stitched["objects"] if o["kind"] == "satin"),
            "trims": plan["trims"],
            "sew_minutes": sew_minutes(plan, rules),
        },
        "check": {"status": check["status"], "messages": check["messages"],
                  "hoop": check["hoop"]["name"] if check["hoop"] else None},
        "density": density,
        "inside": cleaned_inside,
        # outlined art (a cartoon): was shading taken out, and can the user ask for it back
        "outlined": {"found": bool((cleaned_outlined or {}).get("found")),
                     "on": bool((cleaned_outlined or {}).get("on", True)),
                     "changed": bool((cleaned_outlined or {}).get("changed"))},
        "prep": {"flatten": bool(rules.get("knockdown")),
                 "deep": int(rules.get("knockdown_layers", 1)) >= 2,
                 "fabric_flattens": bool(fabric.get("rules", {}).get("knockdown")),
                 "raise_letters": bool(rules.get("knockdown_raise_letters")),
                 "shape": rules.get("knockdown_shape", "outline"),
                 "baste": rules.get("baste", "off"),
                 "can_baste": not rules.get("no_baste", False)},
        "drop_text_mm": rules.get("drop_text_mm", 0.0),
        "project": None if not made else {
            "type": made["type"], "name": made["name"], "shape": made["shape"],
            "size_in": made["size_in"], "body_mm": made["body_mm"],
            "materials": made["materials"], "notes": made["notes"],
            "steps": ith.steps_of(plan),
            "pieces": [{"name": p["name"],
                        "ring": [round(v, 2) for xy in p["shape"].exterior.coords for v in xy]}
                       for p in made["pieces"]],
            "dieline": written["dieline"],
            "extras": written["extras"],
        },
        "fabric": {"id": fabric["id"], "name": fabric["name"],
                   "stabilizer": (made or {}).get("stabilizer") or fabric["stabilizer"],
                   "notes": fabric.get("notes", [])},
        "threadends": {"tie": rules["tie_mm"], "passes": rules.get("tie_passes", 1),
                       "trim": rules["trim_jump_mm"],
                       **{k: v for k, v in (("tie", (classified.get("rules_over") or {}).get("tie_mm")),
                                            ("passes", (classified.get("rules_over") or {}).get("tie_passes")),
                                            ("trim", (classified.get("rules_over") or {}).get("trim_jump_mm")))
                          if v is not None},
                       "custom": bool(classified.get("rules_over"))},
        "colors": [{"hex": hex_of(b["rgb"]), "label": b.get("label"),
                    "threads": None if b.get("label") and not b.get("stop")
                    else threads.match_all(b["rgb"], owned), "stop": bool(b.get("stop")),
                    "stitches": sum(len(s) for s in b["segments"])} for b in plan["blocks"]],
        "areas": edits_stage.areas(classified["objects"], palette, classified.get("rows"), rules,
                                   plan.get("ends"), classified.get("order")),
        "edit_notes": classified.get("edit_notes", []),
        "applique": None if not plan.get("applique") else {
            "pieces": plan["applique"], "steps": applique.steps(plan["applique"]),
            "size_in": applique.size_in(plan["applique"]),
            "cut_first": any(p["how"] == "precut" for p in plan["applique"])},
        "ai_digitize": ai_info,
        "lettering": {"rows": len(classified.get("rows", [])),
                      "retyped": sum(1 for r in classified.get("rows", []) if r.get("text")),
                      "mode": letters,
                      "styles": [{"id": k, "name": v["name"]} for k, v in lettering.STYLES.items()]},
        "ref": round(ref, 3),
        "edits_applied": applied,
        "blocks": [{"hex": hex_of(b["rgb"]),
                    "segments": [[round(v, 2) for p in sg for v in p] for sg in b["segments"]],
                    **({"applique": b["applique"]} if b.get("applique") else {}),
                    **({"fabric": b["fabric"]} if b.get("fabric") else {})}
                   for b in plan["blocks"]],
        "bounds": [round(v, 2) for v in plan["bounds"]],
        "hoopings": None if not hooped else {
            "hoop": hooped["hoop"], "turned": hooped["turned"], "overlap_mm": hooped["overlap_mm"],
            "cut": hooped["cut"], "steps": split.steps(hooped),
            "items": [{"n": h["n"], "of": h["of"], "name": f"{name} hooping {h['n']} of {h['of']}",
                       "field": [round(v, 2) for v in h["field"]],
                       "marks_first": [[round(x, 2), round(y, 2)] for x, y in h["marks_first"]],
                       "marks_last": [[round(x, 2), round(y, 2)] for x, y in h["marks_last"]],
                       "stitches": h["plan"]["stitch_count"],
                       "colors": len({b["color"] for b in h["plan"]["blocks"] if b["color"] >= 0}),
                       "size_in": [round((h["plan"]["bounds"][2] - h["plan"]["bounds"][0]) / config.MM_PER_INCH, 2),
                                   round((h["plan"]["bounds"][3] - h["plan"]["bounds"][1]) / config.MM_PER_INCH, 2)],
                       "blocks": [{"hex": hex_of(b["rgb"]), **({"marks": True} if b.get("marks") else {}),
                                   "segments": [[round(v, 2) for pt in sg for v in pt] for sg in b["segments"]]}
                                  for b in h["plan"]["blocks"]],
                       "files": {fmt: {"ok": i["ok"]} for fmt, i in written["hoopings"].get(str(h["n"]), {}).items()}}
                      for h in hooped["hoopings"]]},
        "files": written["files"],
        "files_pending": files_later,
        "preview": preview_path,
    }
    if files_later:
        result["_write_files"] = write_all      # the caller runs this next (not JSON-able)
    return result
