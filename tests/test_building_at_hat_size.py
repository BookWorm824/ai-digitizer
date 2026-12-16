"""Round 13 (the building at hat size): a line-art building sewn small keeps the look of its
drawing. Walls with a small step stay upright (a square tower top, not a pointed one); a
straight line stays straight where something hangs off it; parts drawn solid (arched
windows, the ground band) stay solid; bars packed too close are thinned out instead of
sewing as one patch; and the preview draws a line sewn three or four times over as wide
as it sews. Training "Building at hat size" rules N1, N3, N6, N7."""

import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from app.pipeline import classify, export, geometry, linenet


def test_an_upright_wall_with_a_small_step_stays_upright():
    # a tower's side: upright, set in 0.3 mm halfway up (as traced, a little noisy)
    rng = np.random.default_rng(1)
    ys = np.arange(0.0, 4.0, 0.1)
    xs = np.where(ys < 2.0, 0.0, 0.3) + rng.normal(0, 0.02, len(ys))
    st = geometry.stairs(np.column_stack([xs, ys]))
    assert st is not None
    legs = [st[i:i + 2] for i in range(len(st) - 1)]
    uprights = [l for l in legs if abs(l[1][0] - l[0][0]) < 1e-6]
    assert sum(abs(l[1][1] - l[0][1]) for l in uprights) > 3.5   # nearly all of it upright


def test_a_real_slanting_line_is_not_made_into_steps():
    ys = np.arange(0.0, 4.0, 0.1)
    xs = 0.15 * ys                                  # 8.5 degrees off upright, evenly
    assert geometry.stairs(np.column_stack([xs, ys])) is None


def test_a_wall_stays_straight_where_a_clock_hangs_off_it():
    # the tower's top line runs from (0, 0) to (6, 0); the skeleton dragged its middle
    # junction 0.6 mm down onto the clock ring hanging under it
    paths = [np.array([[0.0, 0.0], [3.0, 0.6]]), np.array([[3.0, 0.6], [6.0, 0.0]]),
             np.array([[3.0, 0.6], [2.0, 1.6], [3.0, 2.6], [4.0, 1.6], [3.0, 0.6]]),
             np.array([[0.0, 0.0], [0.0, 5.0]]), np.array([[6.0, 0.0], [6.0, 5.0]])]
    nodes, edges = linenet.build(paths)
    nodes = linenet.straighten(nodes, edges, [0.0, 90.0])
    top = [e for e in edges if max(abs(p[1]) for p in e["pts"]) < 1e-6 and LineString(e["pts"]).length > 2.0]
    assert sum(LineString(e["pts"]).length for e in top) > 5.9    # straight across, level
    # and the clock is still joined to it
    assert any(LineString(e["pts"]).length < 0.7 and abs(e["pts"][0][0] - 3.0) < 0.1 for e in edges)


def test_solid_arched_windows_in_a_line_drawing_stay_solid():
    # a box drawn with 0.7 mm lines; two 1.2 mm solid windows hang down from its top
    outer, inner = box(0, 0, 12, 10), box(0.7, 0.7, 11.3, 9.3)
    frame = outer.difference(inner)
    win1, win2 = box(3.4, 0.7, 4.6, 3.5), box(7.4, 0.7, 8.6, 3.5)
    piece = unary_union([frame, win1, win2])
    route = [np.array([[0.35, 0.35], [4.0, 0.35]]), np.array([[4.0, 0.35], [8.0, 0.35]]),
             np.array([[8.0, 0.35], [11.65, 0.35]]), np.array([[11.65, 0.35], [11.65, 9.65]]),
             np.array([[11.65, 9.65], [0.35, 9.65]]), np.array([[0.35, 9.65], [0.35, 0.35]]),
             np.array([[4.0, 0.35], [4.0, 3.4]]), np.array([[8.0, 0.35], [8.0, 3.4]])]
    w = classify._solid_parts(route, piece)
    assert w is not None
    assert w[6] >= 1.0 and w[7] >= 1.0                   # the windows: satin blocks
    assert all(v == 0.0 for v in w[:6])                  # the walls: still running lines


def test_bars_packed_too_close_are_thinned_out():
    def bar(x):
        pts = [(x, 0.0), (x, 2.2)]
        return {"kind": "satin", "block": True, "color": 0,
                "outline": LineString(pts).buffer(0.45, cap_style=2)}
    objects = [bar(-1.2), bar(0.0), bar(1.2)]             # 0.9 mm bars 0.3 mm apart
    assert classify._thin_bars(objects) == 2
    assert len(objects) == 1 and abs(objects[0]["outline"].centroid.x) < 1e-6


def test_window_blocks_with_room_between_are_kept():
    def block(x):
        return {"kind": "satin", "block": True, "color": 0,
                "outline": box(x - 0.7, 0.0, x + 0.7, 1.4)}
    objects = [block(0.0), block(2.0), block(4.0)]        # windows on a 2 mm grid
    assert classify._thin_bars(objects) == 0
    assert len(objects) == 3


def _ink_width(img, row):
    dark = np.where(img[row, :, :].mean(axis=1) < 128)[0]
    return len(dark)


def test_a_line_sewn_four_times_over_looks_heavier_than_one_pass():
    pts = [(0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (6.0, 0.0)]
    one = {"bounds": (0.0, -1.0, 6.0, 1.0),
           "blocks": [{"rgb": (0, 0, 0), "segments": [pts]}]}
    four = {"bounds": (0.0, -1.0, 6.0, 1.0),
            "blocks": [{"rgb": (0, 0, 0), "segments": [pts + pts[::-1][1:] + pts[1:] + pts[::-1][1:]]}]}
    a = export.render_preview(one, px_per_mm=20.0, fabric_rgb=(255, 255, 255))
    b = export.render_preview(four, px_per_mm=20.0, fabric_rgb=(255, 255, 255))
    col = a.shape[1] // 2
    wa = (a[:, col].mean(axis=1) < 128).sum()
    wb = (b[:, col].mean(axis=1) < 128).sum()
    assert wb >= 1.8 * wa                                  # about 0.75 mm against 0.32
