"""The user's own changes to a design, made by clicking on the preview:

  {"type": "delete",  "at": [u, v]}                 remove the area under the click
  {"type": "outline", "at": [u, v]}                 sew just its outline, not the inside
  {"type": "color",   "at": [u, v], "hex": "#..."}  sew that one area in another color
  {"type": "recolor", "from": "#...", "hex": "#..."}  change a thread color everywhere
                                                     (choosing a color already in the design
                                                     merges the two)
  {"type": "retype",  "at": [u, v], "text": "...", "style": "block"}
                                                    sew the clicked words in the embroidery
                                                    font instead (empty text removes them)
  {"type": "text",    "at": [u, v], "text": "...", "size": h, "style": "block",
                      "hex": "#..."}                add words, centred on the click, with a
                                                    cap height of h (a fraction of the size)
  {"type": "look",    "at": [u, v], "look": "satin" | "fill" | "outline" | "omit"}
                                                    sew the area another way: "smooth and
                                                    shiny" satin, "flat and woven" fill,
                                                    outline only, or not at all
  {"type": "angle",   "at": [u, v], "deg": a}       turn a fill's stitches to `a` degrees
                                                    (the engine's own measure: rows run at
                                                    `a` from the x axis, y pointing down)
  {"type": "tiny",    "mm": s}                      remove tiny pieces: areas smaller than
                                                    s x s mm and lines shorter than 2s mm
                                                    (never lettering: the dot of an i stays)

`at` is the click position measured from the middle of the design, as a fraction of the
design's size, so a change still lands on the same area after the design is resized.

Edits are applied in order to the classified objects, before any stitches are made.
"""

from __future__ import annotations

from shapely.geometry import LineString, Point

from . import classify, lettering
from .common import hex_of, polygons_of

TEXT_GROUP = 10000          # sewing-order groups for added words, after retyped rows

# Satin chosen by hand may be wider than the engine would choose on its own: from
# satin_max_mm the long stitches are split like brickwork (stitch.split_long), as Hatch and
# Embrilliance split a satin that is made too wide. Past about 10 mm it snags even split
# (training 12-10: split satin 7-10 mm, fill above).
SATIN_HAND_MAX_MM = 10.0
FILL_MIN_WIDTH_MM = 1.5     # narrower than this a fill can't lay rows; it sews as a line


def shape_of(obj: dict):
    """The ground an object covers, for deciding what a click landed on."""
    if obj["kind"] == "fill":
        return obj["poly"]
    if obj["kind"] == "satin":
        return obj["outline"]
    return obj["line"].buffer(0.8)


def _rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(hex_color)
    return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))


def width_of(obj: dict) -> float:
    """How wide an area is, the measure satin and fill limits are judged by."""
    if obj["kind"] in ("satin", "run") and obj.get("width_mm") is not None:
        return float(obj["width_mm"])
    return float(classify.typical_width(shape_of(obj)))


def look_of(obj: dict) -> str:
    if obj["kind"] == "satin":
        return "satin"
    if obj["kind"] == "run":
        return "outline" if obj.get("outlined") else "line"
    return "fill"


def looks(obj: dict, rules: dict) -> dict:
    """Which ways of sewing this area are offered, each None (fine) or a one-line reason it
    would sew badly, for the click card to grey it out."""
    w = width_of(obj)
    smin = rules.get("satin_min_mm", 1.6)
    satin = None
    if obj["kind"] != "satin":
        if obj.get("text_row") is not None:
            satin = "Words are sewn by the Words setting."
        elif w > SATIN_HAND_MAX_MM:
            satin = f"Too wide for satin ({w:.0f} mm): long stitches snag. Over {SATIN_HAND_MAX_MM:.0f} mm, fill sews it well."
        elif w < 0.6 * smin:
            satin = "Too thin for satin. It sews best as a line."
    fill = None
    if obj["kind"] != "fill":
        if w < FILL_MIN_WIDTH_MM:
            fill = "Too thin to fill. It sews best as a line or satin."
        elif obj.get("text_row") is not None:
            fill = "Words are sewn by the Words setting."
    outline = None
    if obj["kind"] == "run":
        outline = "It's already a line."
    return {"satin": satin, "fill": fill, "outline": outline}


def _as_satin(obj: dict, rules: dict) -> list | None:
    """Satin columns (with any small fill patches) for an area, or None if it won't make
    columns (too wide, too round, an uneven blob)."""
    poly = shape_of(obj)
    hand = dict(rules, satin_max_mm=max(rules.get("satin_max_mm", 7.0), SATIN_HAND_MAX_MM))
    out = []
    for p in polygons_of(poly):
        cols = classify.try_satin(p, hand)
        if not cols:
            return None
        out += classify.satin_objects(cols, obj["color"])
    return out or None


def _as_fill(obj: dict) -> list:
    return [{"kind": "fill", "color": obj["color"], "poly": p, "area_mm2": float(p.area)}
            for p in polygons_of(shape_of(obj)) if p.area > 0.5]


def is_tiny(obj: dict, s: float) -> bool:
    """A piece "Remove tiny pieces" takes at size `s` mm. The screens show the same choice
    before it is made, from each area's `size`."""
    if obj.get("text_row") is not None or obj.get("seq") is not None:
        return False
    return size_of(obj) < (2.0 * s if obj["kind"] == "run" else s * s)


def size_of(obj: dict) -> float:
    """A line's length, or an area's square millimetres."""
    if obj["kind"] == "run":
        return float(obj["line"].length)
    return float(shape_of(obj).area)


def find(objects: list, x: float, y: float):
    """Index of the object under a point: the smallest one there, so details win over the
    big area they sit on. None if the click hit nothing."""
    pt = Point(x, y)
    inside, near = None, None
    for i, o in enumerate(objects):
        shape = shape_of(o)
        if shape.contains(pt):
            if inside is None or shape.area < inside[0]:
                inside = (shape.area, i)
        elif inside is None and shape.distance(pt) < 0.3:
            # just outside: only used when the click is inside nothing (the screens pick
            # what the click is inside, so a thin line beside a part mustn't win here)
            if near is None or shape.area < near[0]:
                near = (shape.area, i)
    best = inside or near
    return None if best is None else best[1]


def _color_index(palette: list, order: list, rgb: tuple, after: int) -> int:
    """Index of rgb in the palette, adding it (sewn right after color `after`) if new."""
    for i, c in enumerate(palette):
        if tuple(c) == tuple(rgb):
            return i
    palette.append(tuple(rgb))
    new = len(palette) - 1
    order.insert(order.index(after) + 1 if after in order else len(order), new)
    return new


def _style(e: dict) -> str:
    style = str(e.get("style") or "block")
    return style if style in lettering.STYLES else "block"


def _clean_text(value) -> str:
    return " ".join(str(value or "").split())[:80]


def apply(classified: dict, palette: list, edits: list, ref: float,
          rules: dict | None = None) -> tuple[dict, list, int]:
    """Returns (classified with the edits applied, the palette, how many edits took effect).
    `ref` is the design's size in mm, which `at` positions are fractions of. `rules` are
    needed to sew retyped or added words."""
    objects = list(classified["objects"])
    palette = [tuple(c) for c in palette]
    order = list(classified["order"])
    rows = {r["row"]: dict(r) for r in classified.get("rows", [])}
    rules = rules or {}
    applied = 0
    notes = []                  # edits that couldn't be done, and why, for the screens
    for n_edit, e in enumerate(edits or []):
        try:
            kind = e["type"]
            if kind == "text":
                text = _clean_text(e.get("text"))
                size = float(e["size"]) * ref
                if not lettering.letters_of(text) or not (1.0 <= size <= 200.0):
                    continue
                style = _style(e)
                pls = lettering.layout(text, size, float(e["at"][0]) * ref,
                                       float(e["at"][1]) * ref, style)
                color = _color_index(palette, order, _rgb(e["hex"]), order[-1] if order else -1)
                if color not in order:
                    order.append(color)
                objects.extend(lettering.objects(pls, color, rules, style,
                                                 lettering.text_style(size),
                                                 group=TEXT_GROUP + n_edit))
                applied += 1
                continue
            if kind == "tiny":
                s = float(e["mm"])
                if not 0.2 <= s <= 10.0:
                    continue
                kept = [o for o in objects if not is_tiny(o, s)]
                if len(kept) == len(objects) or not kept:
                    continue
                objects = kept
                applied += 1
                continue
            if kind == "recolor":
                src, dst = _rgb(e["from"]), _rgb(e["hex"])
                idx = [i for i, c in enumerate(palette) if tuple(c) == src]
                if not idx:
                    continue
                i = idx[0]
                same = [j for j, c in enumerate(palette) if tuple(c) == dst and j != i]
                if same:                        # merge into the color that is already there
                    for o in objects:
                        if o["color"] == i:
                            o["color"] = same[0]
                else:
                    palette[i] = dst
                applied += 1
                continue
            n = find(objects, e["at"][0] * ref, e["at"][1] * ref)
            if n is None:
                continue
            obj = objects[n]
            if kind == "retype":
                row = obj.get("text_row")
                if row is None or row not in rows:
                    continue
                info = rows[row]
                text = _clean_text(e.get("text"))
                style = _style(e)
                color = obj["color"]
                objects = [o for o in objects if o.get("text_row") != row]
                if text:
                    pls = lettering.fit_box(text, info["glyphs"], style,
                                            rules.get("satin_max_mm", 7.0))
                    if pls:
                        objects.extend(lettering.objects(pls, color, rules, style,
                                                         lettering.text_style(pls[0].H),
                                                         group=row, row=row))
                info["text"] = text or None
                applied += 1
                continue
            if kind == "look":
                look = e.get("look")
                if look == "omit":
                    del objects[n]
                elif look == "outline":
                    kind = "outline"            # handled below, the same as "Outline only"
                elif look in ("satin", "fill") and look_of(obj) != look:
                    reason = looks(obj, rules)[look]
                    new = None if reason else (_as_satin(obj, rules) if look == "satin"
                                               else _as_fill(obj))
                    if not new:
                        notes.append({"index": n_edit, "text": reason or
                                      "This part's shape won't make neat satin columns, so it stays as it was."})
                        continue
                    for o in new:               # keep what the area already had (its place in
                        for k in ("seq", "group", "sew_last"):     # the order, last-sewn)
                            if k in obj:
                                o[k] = obj[k]
                    objects[n:n + 1] = new
                else:
                    continue
                if kind != "outline":
                    applied += 1
                    continue
            if kind == "angle":
                if obj["kind"] != "fill":
                    notes.append({"index": n_edit, "text": "Only filled areas can be turned. Satin follows its own shape."})
                    continue
                objects[n] = dict(obj, angle=float(e["deg"]) % 180.0)
                applied += 1
                continue
            if kind == "delete":
                del objects[n]
            elif kind == "color":
                objects[n] = dict(obj, color=_color_index(palette, order, _rgb(e["hex"]),
                                                          obj["color"]))
            elif kind == "outline":
                if obj["kind"] == "run":
                    continue
                rings = []
                for p in polygons_of(shape_of(obj)):
                    rings += [p.exterior, *p.interiors]
                lines = [{"kind": "run", "color": obj["color"], "line": LineString(r.coords),
                          "bean": True, "width_mm": 0.8, "outlined": True}
                         for r in rings if r.length >= 3.0]
                objects[n:n + 1] = lines
            else:
                continue
            applied += 1
        except (KeyError, ValueError, TypeError, IndexError):
            continue                            # a malformed edit is skipped, never fatal
    used = {o["color"] for o in objects}
    return (dict(classified, objects=objects, order=[c for c in order if c in used],
                 rows=list(rows.values()), edit_notes=notes),
            palette, applied)


def areas(objects: list, palette: list, rows: list | None = None, rules: dict | None = None) -> list:
    """What the preview needs to know which area a click lands on: one outline per object.
    Lettering says so, with its words when they are known, so it can be retyped. Each area
    also says how it is sewn now, which other ways are offered (or why not), and the
    direction of a fill's stitches."""
    from .stitch import FILL_ANGLES, best_fill_angle
    rules = rules or {}
    words = {r["row"]: r.get("text") for r in rows or []}
    out = []
    for o in objects:
        polys = polygons_of(shape_of(o))
        if not polys:
            continue
        p = max(polys, key=lambda q: q.area).simplify(0.2)
        ring = [round(v, 2) for xy in p.exterior.coords for v in xy]
        a = {"kind": o["kind"], "hex": hex_of(palette[o["color"]]),
             "area": round(float(p.area), 1), "ring": ring,
             "look": look_of(o), "width": round(width_of(o), 1), "looks": looks(o, rules),
             "size": round(size_of(o), 2)}
        if o.get("seq") is not None and o.get("text_row") is None:
            a["letters"] = True             # added words: never a "tiny piece"
        if o["kind"] == "fill" and not o.get("texture"):
            if o.get("angle") is not None:
                a["angle"] = round(float(o["angle"]) % 180.0, 1)
            else:
                # (what the stitch stage will choose; long bending shapes turn with the shape)
                a["angle"] = round(best_fill_angle(o["poly"], FILL_ANGLES[o["color"] % 2],
                                                   rules.get("fill_spacing_mm", 0.4)), 1)
                a["auto"] = True
        if o.get("text_row") is not None:
            a["text"] = True
            a["words"] = words.get(o["text_row"]) or ""
        out.append(a)
    return out
