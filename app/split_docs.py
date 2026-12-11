"""The printed sheet for a design sewn in several hoopings: a map of the whole design with
each hooping's area and the lining-up crosses, the steps at the machine, and a page per
hooping showing what that file sews."""

from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from .ith_docs import _wrap

FRAME = [colors.HexColor(h) for h in ("#1f6fd6", "#d6471f", "#1a9a4b", "#8a3fd1", "#c98a00",
                                      "#0d8f96", "#c2317f", "#5b6b00", "#444444")]
MARK = colors.HexColor("#e13c96")


def _map(c, result: dict, x: float, y: float, w: float, h: float, only: int | None = None) -> None:
    """Draw the design's stitches into the box (x, y, w, h; y is the box's top), with the
    hoopings' areas over it. With `only`, that hooping's own stitches and area alone."""
    info = result["hoopings"]
    items = info["items"]
    fx0 = min(i["field"][0] for i in items)
    fy0 = min(i["field"][1] for i in items)
    fx1 = max(i["field"][2] for i in items)
    fy1 = max(i["field"][3] for i in items)
    k = min(w / (fx1 - fx0), h / (fy1 - fy0))
    ox = x + (w - (fx1 - fx0) * k) / 2.0
    oy = y - (h - (fy1 - fy0) * k) / 2.0

    def at(px, py):
        return ox + (px - fx0) * k, oy - (py - fy0) * k

    blocks = result["blocks"] if only is None else items[only]["blocks"]
    c.setLineWidth(0.35)
    for blk in blocks:
        if blk.get("marks"):
            continue
        c.setStrokeColor(colors.HexColor(blk["hex"]))
        if blk["hex"].lower() in ("#ffffff", "#fefefe"):
            c.setStrokeColor(colors.HexColor("#c8c8c8"))        # white thread on white paper
        for seg in blk["segments"]:
            if len(seg) < 4:
                continue
            path = c.beginPath()
            path.moveTo(*at(seg[0], seg[1]))
            for i in range(2, len(seg) - 1, 2):
                path.lineTo(*at(seg[i], seg[i + 1]))
            c.drawPath(path)
    for n, item in enumerate(items):
        if only is not None and n != only:
            continue
        col = FRAME[n % len(FRAME)]
        a, b = at(item["field"][0], item["field"][1]), at(item["field"][2], item["field"][3])
        c.setStrokeColor(col)
        c.setLineWidth(1.4)
        c.setDash(6, 3)
        c.rect(a[0], b[1], b[0] - a[0], a[1] - b[1])
        c.setDash()
        mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
        c.setLineWidth(0.8)
        c.line(mx - 6, my, mx + 6, my)                          # the hoop's middle
        c.line(mx, my - 6, mx, my + 6)
    shown = set()
    for n, item in enumerate(items):
        if only is not None and n != only:
            continue
        for px, py in item["marks_first"] + item["marks_last"]:
            if (px, py) in shown:
                continue
            shown.add((px, py))
            cx, cy = at(px, py)
            arm = max(4.0, 5.0 * k)
            c.setStrokeColor(MARK)
            c.setLineWidth(1.6)
            c.line(cx - arm, cy, cx + arm, cy)
            c.line(cx, cy - arm, cx, cy + arm)
    # each box's number goes in its own corner that is furthest from the other boxes (the
    # corners inside the overlap hold the crosses), on white so stitches don't hide it
    mids = [((f[0] + f[2]) / 2.0, (f[1] + f[3]) / 2.0) for f in (i["field"] for i in items)]
    for n, item in enumerate(items):
        if only is not None and n != only:
            continue
        f = item["field"]
        others = [mm for j, mm in enumerate(mids) if j != n] if only is None else []
        corners = [(f[0], f[1], 1, -1), (f[2], f[1], -1, -1), (f[0], f[3], 1, 1), (f[2], f[3], -1, 1)]
        cx, cy, sx, sy = max(corners, key=lambda q: (min((abs(q[0] - o[0]) + abs(q[1] - o[1])
                                                           for o in others), default=0.0),
                                                      -q[1], -q[0]))
        px, py = at(cx, cy)
        bx = px + 4 if sx > 0 else px - 16
        by = py - 20 if sy < 0 else py + 4
        c.setFillColor(colors.white)
        c.rect(bx - 1, by - 2, 14, 18, stroke=0, fill=1)
        c.setFillColor(FRAME[n % len(FRAME)])
        c.setFont("Helvetica-Bold", 16)
        c.drawString(bx, by, str(item["n"]))
    c.setFillColor(colors.black)
    c.setStrokeColor(colors.black)


def hoopings_pdf(result: dict) -> bytes:
    info = result.get("hoopings") or {}
    items = info.get("items") or []
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.setTitle(f"{result.get('name', 'Design')}: how to line up the hoopings")
    W, H = letter
    m = 0.6 * inch
    n = len(items)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(m, H - m, f"{result['name']}: sewn in {n} hoopings")
    c.setFont("Helvetica", 10.5)
    c.setFillColor(colors.grey)
    c.drawString(m, H - m - 17, f"{info['hoop']['name']} hoop for every part"
                 + (", turned sideways" if info.get("turned") else "")
                 + f"   ·   the hoop areas overlap by {info['overlap_mm'] / 25.4:.1f} in"
                 + f"   ·   whole design {result['stats']['width_in']} × {result['stats']['height_in']} in")
    c.setFillColor(colors.black)
    map_h = 4.3 * inch
    _map(c, result, m, H - m - 34, W - 2 * m, map_h)
    y = H - m - 34 - map_h - 16
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.grey)
    c.drawString(m, y, "Dashed boxes: what each hooping can reach. + in a box: the middle of the "
                       "hoop. Pink crosses: the lining-up marks.")
    c.setFillColor(colors.black)
    y -= 20
    c.setFont("Helvetica-Bold", 12)
    c.drawString(m, y, "At the machine")
    y -= 16
    for k, text in enumerate(info.get("steps") or [], 1):
        if y < m + 30:
            c.showPage()
            y = H - m
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(m, y, f"{k}.")
        y = _wrap(c, text, m + 18, y, W - 2 * m - 18) - 3
    c.showPage()
    for k, item in enumerate(items):
        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(FRAME[k % len(FRAME)])
        c.drawString(m, H - m, f"File {item['n']} of {n}")
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 10.5)
        c.drawString(m, H - m - 17, f"{item['name']}   ·   {item['stitches']:,} stitches   ·   "
                     f"{item['colors']} thread color{'s' if item['colors'] != 1 else ''}   ·   "
                     f"{item['size_in'][0]} × {item['size_in'][1]} in")
        _map(c, result, m, H - m - 34, W - 2 * m, 5.6 * inch, only=k)
        y = H - m - 34 - 5.6 * inch - 18
        notes = []
        if item["marks_first"]:
            notes.append("First colour: the two crosses, sewn on the bare stabiliser. Pin the "
                         "fabric's crosses onto them before sewing the rest.")
        else:
            notes.append("This file sews first: stick the fabric on the hooped stabiliser and sew.")
        if item["marks_last"]:
            notes.append("Last colour: crosses for the next file. Leave them in until the whole "
                         "design is sewn.")
        for text in notes:
            y = _wrap(c, text, m, y, W - 2 * m) - 4
        c.showPage()
    c.save()
    return buf.getvalue()
