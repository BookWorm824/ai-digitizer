"""Round 12 (the whole logo at hat size): a serif wordmark retyped for small sizes keeps the
logo's OWN letters. Each retyped letter is lined up with its traced letter, and each satin
stroke takes the traced stroke's width, its thick and thin, and the feet of its serifs.
Letters keep about 1 mm of fabric between them, and no thread is sewn across it.
Training "Whole logo at hat size" rules 1-6: weight, stress, serifs and letter widths are
what make a font look like itself."""

from shapely.geometry import LineString, box
from shapely.ops import unary_union

from app import config
from app.pipeline import lettering as L
from app.pipeline import sequence

HAT = config.rules_for("hat")


def _width_at(poly, y):
    cut = poly.intersection(LineString([(poly.bounds[0] - 5, y), (poly.bounds[2] + 5, y)]))
    return cut.length


def _middle_at(poly, y):
    cut = poly.intersection(LineString([(poly.bounds[0] - 5, y), (poly.bounds[2] + 5, y)]))
    return (cut.bounds[0] + cut.bounds[2]) / 2


def test_a_stroke_takes_the_traced_stems_width_and_place():
    # the built-in letter is 1 mm wide and a little to the left; the logo's stem is 1.8 mm
    col = L.column([(0.0, 0.0), (0.0, 10.0)], 1.0)
    fit = L.fit_to_glyph(col, box(0.2, 0.0, 2.0, 10.0), 10.0)
    assert abs(_width_at(fit["outline"], 5.0) - 1.8) < 0.15
    assert abs(_middle_at(fit["outline"], 5.0) - 1.1) < 0.15


def test_a_free_stem_end_takes_the_serif_foot():
    stem = unary_union([box(-0.75, 0.0, 0.75, 10.0), box(-1.75, 9.2, 1.75, 10.0)])
    col = L.column([(0.0, 0.0), (0.0, 10.0)], 1.5)
    fit = L.fit_to_glyph(col, stem, 10.0, free=(False, True))
    assert _width_at(fit["outline"], 9.6) > 3.0          # the foot, about 3.5 mm
    assert abs(_width_at(fit["outline"], 5.0) - 1.5) < 0.15


def test_a_bar_does_not_run_down_the_stem_it_crosses():
    tee = unary_union([box(-3.0, 0.0, 3.0, 1.2), box(-0.7, 0.0, 0.7, 10.0)])
    col = L.column([(-3.0, 0.6), (3.0, 0.6)], 1.2)
    fit = L.fit_to_glyph(col, tee, 10.0, free=(True, True))
    assert fit["outline"].bounds[3] < 1.4


def test_a_retyped_letter_moves_onto_its_traced_letter():
    pl = L.Placement("I", 0.0, 10.0, 7.0, 1.2)
    traced = L.outline_of(pl, "varsity").buffer(0.2)
    from shapely import affinity
    traced = affinity.translate(traced, 1.2, 0.0)
    pl.glyph = traced
    q = L.register(pl, "varsity", HAT)
    assert abs((q.bx - pl.bx) - 1.2) < 0.25


def test_fitted_letters_keep_clear_of_their_neighbours():
    pl = L.Placement("I", 0.0, 10.0, 7.0, 1.2)
    own = L.outline_of(pl, "varsity").buffer(0.3)
    neighbour = box(own.bounds[2] + 0.3, 3.0, own.bounds[2] + 1.8, 10.0)
    pl.glyph, pl.glyphs = unary_union([own, neighbour]), [own, neighbour]
    q = L.register(pl, "varsity", HAT)
    assert q.fit_ink.distance(neighbour) >= L.LETTER_GAP_MM / 2


def test_a_small_serif_word_is_sewn_in_the_logos_own_weight():
    # a heavy traced I (2 mm stem) at hat size: the built-in letter is a 1.2 mm satin, the
    # fitted one is as heavy as the logo's (less what the pull allowance adds back)
    pl = L.Placement("I", 0.0, 10.0, 6.5, 1.2)
    stem = box(-1.0, 3.5, 1.0, 10.0)
    from shapely import affinity
    x = (L.outline_of(pl, "varsity").bounds[0] + L.outline_of(pl, "varsity").bounds[2]) / 2
    pl.glyph = affinity.translate(stem, x, 0.0)
    objs = [o for o in L.objects([pl], 0, HAT, "varsity") if o["kind"] == "satin"]
    assert objs and all(o.get("open_mm") == L.FIT_OPEN_MM for o in objs)
    widest = max(_width_at(o["outline"], 6.75) for o in objs)
    assert widest > 1.5


def _letter(x, segs, open_mm):
    shape = box(x, 0, x + 4, 6.5)
    return {"kind": "satin", "color": 0, "segments": segs, "reversible": False,
            "shape": shape, "area_mm2": shape.area, "seq": (0, int(x), 0), "punct": False,
            "text_h": 6.5, "open_mm": open_mm, "text_row": 0, "alt": None, "block": False,
            "thin": False, "sew_first": False, "sew_last": False, "stop": None, "src": None}


def test_no_thread_is_sewn_across_the_gap_between_fitted_letters():
    a = [(0.5, 6.0), (3.5, 6.0), (3.5, 0.5), (3.9, 0.3)]
    b = [(5.1, 0.3), (5.5, 0.5), (8.5, 6.0)]

    def trims(open_mm):
        st = {"objects": [_letter(0.0, [a], open_mm), _letter(5.0, [b], open_mm)]}
        return sequence.run(st, [(255, 100, 0)], HAT)["trims"]

    assert trims(None) == 0                     # ordinary lettering: joined, as a font is
    assert trims(L.FIT_OPEN_MM) == 1            # fitted to a logo: cut
