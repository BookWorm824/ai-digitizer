"""Tie-offs inside the part (Embroidery Legacy round 7, training 12-14): the thread ties
off a stitch or two back inside the part, over what was just sewn, not at the very tip or
corner where the little back-and-forth shows (6kfxsdMTurQ 4:26-5:45; b01 V8 19:25)."""

import math

from shapely.geometry import Point, Polygon, box

from app.pipeline import sequence as S


def _around(p, shape):
    return shape.intersection(Point(p).buffer(1.0, 8)).area


def test_a_line_ending_at_a_sharp_tip_ties_off_a_stitch_back():
    tri = Polygon([(0, 0), (10, 0), (5, 12)])
    run = [(2, 1), (3, 3.5), (4, 6), (4.5, 8.5), (5, 11.5)]
    out = S._tie(run, 0.8, 1, shape=tri)
    assert out[: len(run) + 2][2:] == run            # the line itself is unchanged
    end = out[-1]
    assert end == (4.5, 8.5)                         # tied a stitch back, not at the tip
    assert _around(end, tri) > _around(run[-1], tri)
    # the way back runs over the last stitch, so nothing new shows
    assert out[len(run) + 2] == (4.5, 8.5)


def test_a_fill_row_ties_off_inside_not_on_the_edge():
    fill = box(0, 0, 10, 10)
    rows = [(0.0, 5.0), (3.0, 5.0), (6.0, 5.0), (10.0, 5.0)]
    end = S._tie(rows, 0.8, 1, shape=fill)[-1]
    assert fill.exterior.distance(Point(end)) > 1.0


def test_a_satin_column_ties_off_below_its_corner():
    col = box(-1.5, 0, 1.5, 20)
    pts, y = [], 0.0
    while y < 19.6:
        pts += [(-1.5, y), (1.5, y + 0.2)]
        y += 0.4
    end = S._tie(pts, 0.8, 1, shape=col)[-1]
    assert end != pts[-1] and end[1] < pts[-1][1]
    assert math.dist(end, pts[-1]) < 4.0             # at most a stitch or two back


def test_the_lock_stitches_are_tiny_and_on_the_thread_path():
    tri = Polygon([(0, 0), (10, 0), (5, 12)])
    run = [(2, 1), (3, 3.5), (4, 6), (4.5, 8.5), (5, 11.5)]
    out = S._tie(run, 0.8, 1, shape=tri)
    lock = out[-2]
    assert math.dist(lock, out[-1]) <= 0.8 + 1e-9
    # on the stitch from (4.5, 8.5) to the tip
    ax, ay, bx, by = 4.5, 8.5, 5.0, 11.5
    cross = (bx - ax) * (lock[1] - ay) - (by - ay) * (lock[0] - ax)
    assert abs(cross) < 1e-6


def test_without_a_shape_nothing_changes():
    run = [(0, 0), (3, 0), (6, 0), (9, 0)]
    out = S._tie(run, 0.8, 1)
    assert out[-1] == (9, 0) and len(out) == len(run) + 4


def test_a_wide_open_end_stays_put():
    # a run ending in the middle of a big fill: already inside, no need to go back
    big = box(-20, -20, 20, 20)
    run = [(-9, 0), (-6, 0), (-3, 0), (0, 0)]
    assert S._tie(run, 0.8, 1, shape=big)[-1] == (0, 0)
