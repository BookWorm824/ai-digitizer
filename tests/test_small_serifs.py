"""Round 11 (the look at small sizes): serif lettering of 5-8 mm keeps its serifs as flares
inside each stroke's own satin, and traced serif words are recognised as serif even when
most of their letters are E's and S's. Training "Small size declutter" rules 7-9: a
wordmark keeps its character instead of becoming plain block letters."""

from shapely.geometry import LineString, box
from shapely.ops import unary_union

from app import config
from app.pipeline import classify
from app.pipeline import lettering as L


def _width_at(poly, y):
    cut = poly.intersection(LineString([(poly.bounds[0] - 5, y), (poly.bounds[2] + 5, y)]))
    return cut.length


def _serif_letter(ch):
    """A rough traced serif capital: stems with feet sticking out on both sides."""
    stem = 1.3
    foot = lambda x, y: box(x - 1.2, y, x + stem + 1.2, y + 0.6)  # noqa: E731
    if ch == "I":
        return unary_union([box(0, 0, stem, 10), foot(0, 0), foot(0, 9.4)])
    if ch == "N":
        diag = LineString([(0.6, 9.7), (5.6, 0.3)]).buffer(0.7)
        return unary_union([box(0, 0, stem, 10), box(5, 0, 5 + stem, 10), diag,
                            foot(0, 0), foot(5, 9.4)])
    if ch == "E":
        return unary_union([box(0, 0, stem, 10), box(0, 0, 6, 1.2), box(0, 8.8, 6, 10),
                            box(0, 4.4, 4.5, 5.6), box(-1.0, 0, 0, 0.6), box(-1.0, 9.4, 0, 10)])
    if ch == "S":
        return LineString([(5, 9), (1, 8), (1, 6), (5, 4), (5, 1.5), (0.5, 1)]).buffer(0.8)
    raise ValueError(ch)


def _sans_letter(ch):
    stem = 1.3
    if ch == "I":
        return box(0, 0, stem, 10)
    if ch == "N":
        diag = LineString([(0.6, 9.7), (5.6, 0.3)]).buffer(0.7)
        return unary_union([box(0, 0, stem, 10), box(5, 0, 5 + stem, 10), diag])
    if ch == "E":
        return unary_union([box(0, 0, stem, 10), box(0, 0, 6, 1.2), box(0, 8.8, 6, 10),
                            box(0, 4.4, 4.5, 5.6)])
    if ch == "S":
        return _serif_letter("S")
    raise ValueError(ch)


def test_a_serif_word_full_of_e_and_s_is_seen_as_serif():
    # (the old test looked at the middle of each letter: the E's middle arm and the S
    # made TENNESSEE read as plain lettering, so it was retyped in the block font)
    word = "NENNESSEE"
    assert L.has_serifs([_serif_letter(c if c in "NES" else "I") for c in word])
    assert not L.has_serifs([_sans_letter(c if c in "NES" else "I") for c in word])


def test_full_width_arms_and_slanted_legs_are_not_serifs():
    # a plain E's bottom arm and the feet of a plain A are not little feet on both sides
    plain_a = unary_union([LineString([(0, 0), (3, 10)]).buffer(0.65),
                           LineString([(6, 0), (3, 10)]).buffer(0.65), box(1, 3, 5, 4)])
    assert not L.has_serifs([_sans_letter("E"), plain_a, _sans_letter("E")])


def test_small_serif_letters_flare_at_their_stem_ends():
    H, w = 6.5, L.width_for(6.5, "varsity")
    serif = L.outline_of(L.Placement("I", 0.0, 0.0, H, w), "varsity")
    plain = L.outline_of(L.Placement("I", 0.0, 0.0, H, w), "block")
    y0, y1 = serif.bounds[1], serif.bounds[3]
    mid = (y0 + y1) / 2
    foot = _width_at(serif, y1 - 0.05)
    assert _width_at(serif, mid) == _width_at(plain, mid)        # the stem keeps its weight
    assert foot >= w + 1.5 * L.FLARE_EXTRA_H * H                 # ... and widens at its foot
    assert foot <= w + 2.0 * L.FLARE_EXTRA_H * H + 0.05
    assert _width_at(plain, y1 - 0.05) <= w + 0.05
    # still one satin column per stroke: the serif is part of the stem, not a stroke of its own
    assert len(L.letter_strokes(L.Placement("I", 0.0, 0.0, H, w), "varsity")) == 1


def test_a_small_serif_e_has_serifs_left_of_its_stem_and_beaks_on_its_arms():
    H, w = 6.5, L.width_for(6.5, "varsity")
    serif = L.outline_of(L.Placement("E", 0.0, 0.0, H, w), "varsity")
    plain = L.outline_of(L.Placement("E", 0.0, 0.0, H, w), "block")
    assert serif.bounds[0] < plain.bounds[0] - 0.3                # sticks out to the left
    # the top arm's tip grows down into the letter (y grows downward)
    tip_x = L.Placement("E", 0.0, 0.0, H, w).xy(0.50, 1.0)[0]
    def depth(p):
        cut = p.intersection(LineString([(tip_x, p.bounds[1] - 1), (tip_x, p.bounds[1] + H / 2)]))
        parts = getattr(cut, "geoms", [cut])
        top = min(parts, key=lambda g: g.bounds[1])
        return top.length
    assert depth(serif) > depth(plain) + 0.3


def test_serifs_change_only_from_5_mm_and_slabs_take_over_at_8():
    for H in (4.5, 8.0, 12.0):
        w = L.width_for(H, "varsity")
        strokes = L.letter_strokes(L.Placement("I", 0.0, 0.0, H, w), "varsity")
        assert all(not st.get("flares") for st in strokes)
    w = L.width_for(6.0, "varsity")
    assert L.letter_strokes(L.Placement("I", 0.0, 0.0, 6.0, w), "varsity")[0]["flares"]


def test_flared_letters_still_sew_as_satin():
    pls = L.layout("TENNESSEE", 6.5, 0, 0, "varsity")
    objs = L.objects(pls, 0, config.RULES, "varsity", L.text_style(6.5), group=0, row=0)
    assert objs and all(o["kind"] == "satin" for o in objs)
    widest = max(float(o["half"].max()) * 2 for o in objs)
    assert widest < 0.5 * 6.5                                     # serifs, not slabs


def test_satin_lines_of_a_drawing_keep_more_clear_fabric_on_caps():
    # two parallel 1.3 mm satin lines 2.0 mm apart (0.7 mm clear): too close on a cap
    route = [[(0.0, 0.0), (20.0, 0.0)], [(0.0, 2.0), (12.0, 2.0)]]
    flat = classify._uncrowd(route, [1.3, 1.3], 0.5)
    cap = classify._uncrowd(route, [1.3, 1.3], 1.0)
    assert flat == [1.3, 1.3]
    assert cap == [1.3, 0.0]                                      # the shorter becomes a line
    hat = config.rules_for("hat")
    assert hat["line_gap_mm"] == 1.0 and config.RULES["line_gap_mm"] == 0.8
