"""Line-art satin widths (Embroidery Legacy round 6, training 12-14): satin lines of an
outline drawing are at least 1.3 mm wide (production files' narrowest satin, 1.32 mm), and
the lines round the outside of the drawing, its main outline, at least 1.5 mm."""

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from app import config
from app.pipeline import classify


def _drawing(drawn=1.2):
    """A 20 x 12 mm box outline with one line across the middle, all drawn `drawn` wide;
    its route split at the two junctions."""
    box_ring = [(0, 0), (20, 0), (20, 12), (0, 12), (0, 0)]
    bar = [(10, 0), (10, 12)]
    piece = unary_union([LineString(box_ring).buffer(drawn / 2, join_style=2),
                         LineString(bar).buffer(drawn / 2, cap_style=2)])
    route = [[(10, 0), (20, 0), (20, 12), (10, 12)],     # right half of the box
             [(10, 12), (0, 12), (0, 0), (10, 0)],       # left half
             [(10, 0), (10, 12)]]                        # the inner line
    return route, piece


def test_the_floor_is_1_3mm():
    assert config.RULES["satin_net_min_mm"] == 1.3


def test_outside_lines_are_heavier_than_inside_ones():
    route, piece = _drawing(1.2)
    w = classify._web_weights(route, piece, config.RULES["satin_net_min_mm"], 0.8)
    assert w[0] == w[1] == classify.OUTER_LINE_MM            # the box: main outline
    assert w[2] == 1.3                                       # inside line: the floor


def test_a_drawing_already_bold_keeps_its_own_width():
    route, piece = _drawing(2.0)
    w = classify._web_weights(route, piece, 1.3, 0.8)
    assert w == [2.0, 2.0, 2.0]


def test_a_redrawn_drawing_gets_the_heavier_outside_too():
    route, piece = _drawing(1.2)
    w = classify._web_weights(route, piece, 1.3, 0.8, None, 1.2, detail_runs=False)
    assert w[0] == w[1] == classify.OUTER_LINE_MM and w[2] == 1.3


def test_lines_inside_a_shape_are_not_outer():
    # a ring with a line inside it that doesn't reach the ring: only the ring is outer
    ring = LineString([(0, 0), (20, 0), (20, 20), (0, 20), (0, 0)])
    inner = LineString([(6, 10), (14, 10)])
    piece = unary_union([ring.buffer(0.6, join_style=2), inner.buffer(0.6, cap_style=2)])
    route = [list(ring.coords), list(inner.coords)]
    out = classify._outer_heavier(route, piece, [1.3, 1.3], [1.2, 1.2])
    assert out == [classify.OUTER_LINE_MM, 1.3]
    assert isinstance(piece, Polygon) or piece.geom_type == "MultiPolygon"


def test_a_lone_line_keeps_its_width():
    line = LineString([(0, 0), (20, 0)])
    piece = line.buffer(0.6, cap_style=2)
    assert classify._outer_heavier([list(line.coords)], piece, [1.3], [1.2]) == [1.3]
