"""Geometry and Trigonometry (meza_geometry.py): every question re-solved from its given numbers, independently.

Each family records the numbers behind a question in `truth`. The solvers below use their own formulas (not the
family's code) to get the answer, and the test checks that the key matches, that the given numbers really appear in
the question or its figure, and that the choices are four distinct, sorted values with no stray fractions.
"""

import math
import random
import re
from fractions import Fraction

import pytest

import meza_geometry as G
import meza_math as mm

CASES = [(f, lv) for f in G.AREA_FAMILIES for lv in mm.LEVELS]


def make(family, level, fmt, seed):
    rng = random.Random(seed)
    item = G.FAMILIES[family](rng, level, fmt)
    item.build_choices(rng, {})
    return item


def shown(item) -> str:
    """Everything a student sees, with the figure's text pulled out of the SVG."""
    fig = " ".join(re.findall(r">([^<>]+)</text>", item.figure))
    return " ".join([item.passage, item.stem, fig, " ".join(item.choices.values())]).replace(",", "")


def has(text: str, v) -> bool:
    """The number v appears in the text (as written: 12, 7/4, 181.5, or −3)."""
    v = Fraction(v)
    forms = {mm.num(v).replace(",", ""), mm.dec(v).replace(",", "")}
    return any(re.search(rf"(?<!\d)(?<!\d\.){re.escape(f)}(?!\d)(?!\.\d)", text) for f in forms)


def F(x) -> Fraction:
    return Fraction(x)


# ----------------------------------------------------------------------------- independent solvers


def solve_rect(t):
    L, W = t["L"], t["W"]
    k = t["kind"]
    if k in ("LW_A", "PW_A"):
        return F(L * W)
    if k in ("LW_P", "AL_P", "rel_A_P"):
        return F(2 * L + 2 * W)
    if k in ("AL_W", "PL_W"):
        return F(W)
    # AP_side: solve w² − (P/2)w + A = 0
    s, p = Fraction(t["P"], 2), t["A"]
    disc = s * s - 4 * p
    root = Fraction(math.isqrt(int(disc)))
    big, small = (s + root) / 2, (s - root) / 2
    return big if t["ask"] == "longer" else small


def solve_tri_area(t):
    k = t["kind"]
    if k == "bh_A":
        return F(t["b"]) * t["h"] / 2
    if k == "Ab_h":
        return F(2 * t["A"]) / t["b"]
    if k == "right_legs":
        a, b, c = t["a"], t["b"], t["c"]
        assert a * a + b * b == c * c
        return F(a * b) / 2
    h = Fraction(math.isqrt(int(2 * t["A"] / t["k"])))
    assert t["k"] * h * h / 2 == t["A"]
    return t["k"] * h


def solve_tri_per(t):
    k = t["kind"]
    if k == "two_sides":
        return F(t["P"] - t["a"] - t["b"])
    if k == "isosceles":
        return F(t["P"] - t["base"]) / 2 if t["ask"] == "leg" else F(t["P"] - 2 * t["leg"])
    x = Fraction(t["P"] - t["p"] + t["r"], 2 + t["q"])
    return max(x, x + t["p"], t["q"] * x - t["r"])


def solve_two_rect(t):
    if t["kind"] == "same_width":
        w = Fraction(t["aa"], t["la"])
        lb = t["ab"] / w
        return 2 * (lb + w) if t.get("ask") == "perimeter" else lb
    side = Fraction(t["ap"], t["wp"])
    return t["aq"] / side


def solve_scale(t):
    if t["kind"] == "reverse":
        return Fraction(math.isqrt(t["area_factor"]))
    return Fraction(t["f"]) ** t["power"]


def solve_sim_per(t):
    if t["kind"] == "sides":
        return Fraction(t["def"][t["i"]]) * t["p1"] / sum(t["def"])
    return Fraction(t["side"]) * t["p_to"] / t["p_from"]


def solve_circle(t):
    k = t["kind"]
    if k == "C_to_rd":
        d = Fraction(t["C"])  # circumference dπ
        return d / 2 if t["ask"] == "radius" else d
    if k == "C_to_A":
        r = Fraction(t["C"], 2)
        return r * r
    r = Fraction(math.isqrt(t["A"]))
    return 2 * r


def solve_three(t):
    a, b, c = t["A"], t["B"], t["C"]
    d2 = (c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2
    if t["kind"] == "right":  # the right angle at B makes AC a diameter
        ba, bc = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
        assert ba[0] * bc[0] + ba[1] * bc[1] == 0
    d = math.isqrt(d2)
    assert d * d == d2
    # B is on the circle with diameter AC
    mx, my = Fraction(a[0] + c[0], 2), Fraction(a[1] + c[1], 2)
    assert (b[0] - mx) ** 2 + (b[1] - my) ** 2 == Fraction(d2, 4)
    return Fraction(d)


def solve_cyl(t):
    r, h = t["r"], t["h"]
    k = t["kind"]
    if k in ("rh_V", "dh_V"):
        return F(r * r * h)
    if k == "Vh_r":
        return F(r)
    if k == "Vh_d":
        return F(2 * r)
    return F(h)


def solve_cone(t):
    r, h = t["r"], t["h"]
    return F(r * r * h) / 3 if t["kind"] in ("rh", "dh") else F(2 * r)


def solve_sphere(t):
    r = t["r"]
    return F(4 * r**3) / 3 if t["kind"] in ("r", "d") else F(r)


def solve_pct(t):
    r2 = Fraction(t["r"]) * (100 + t["p"] if t["more"] else 100 - t["p"]) / 100
    v = r2 * r2 * t["h2"]
    return v / 3 if t["solid"] == "cone" else v


def solve_prism(t):
    ln, w, h = t["l"], t["w"], t["h"]
    k = t["kind"]
    if k in ("V", "SA_to_V"):
        return F(ln * w * h)
    if k == "SA":
        return F(2 * (ln * w + ln * h + w * h))
    if k == "sum_V":
        return F(ln * w * h + t["l2"] * t["w2"] * t["h2"])
    return F(2 * (ln * w + ln * h + w * h) * t["k"] ** 2)


def solve_cube(t):
    s = t["s"]
    if t["kind"] == "edge":
        return F(s**3 if t["ask"] == "volume" else 6 * s * s)
    return F(6 * s * s) if t["kind"] == "V_SA" else F(s**3)


def solve_removed(t):
    k = t["kind"]
    if k == "areas":
        return F(t["big"] - t["small"])
    if k == "dims":
        return F(t["W"] * t["H"] - t["w"] * t["h"])
    return F(t["W"] * t["H"] - 4 * t["s"] ** 2)


def solve_sim_area(t):
    if t["kind"] == "sides":
        return Fraction(t["A1"]) * Fraction(t["b"], t["a"]) ** 2
    if t["kind"] == "bigger":
        return F(t["A"] * t["k"] ** 2)
    return Fraction(t["A"], t["k"] ** 2)


def solve_rect_pct(t):
    return t["A"] * Fraction(t["f1"]) * Fraction(t["f2"])


SOLVE = {
    "rect_measures": solve_rect,
    "triangle_area": solve_tri_area,
    "triangle_perimeter": solve_tri_per,
    "two_rectangles": solve_two_rect,
    "scale_factor": solve_scale,
    "similar_perimeter": solve_sim_per,
    "circle_measures": solve_circle,
    "circle_three_points": solve_three,
    "cylinder_measures": solve_cyl,
    "cone_volume": solve_cone,
    "sphere_volume": solve_sphere,
    "percent_radius_volume": solve_pct,
    "prism_measures": solve_prism,
    "cube_measures": solve_cube,
    "removed_area": solve_removed,
    "similar_area": solve_sim_area,
    "rect_percent_area": solve_rect_pct,
}
TEXT_FAMILIES = {"area_perimeter_expression", "dimension_expression"}

# numbers in truth that the student must be able to see (the rest are hidden facts used to check the key)
SHOWN = {
    "rect_measures": {
        "LW_A": "L W",
        "LW_P": "L W",
        "AL_W": "A L",
        "PL_W": "P L",
        "PW_A": "P W",
        "AL_P": "A L",
        "AP_side": "A P",
        "rel_A_P": "A",
    },
    "triangle_area": {"bh_A": "b h", "Ab_h": "A b", "right_legs": "a b", "rel": "k A"},
    "triangle_perimeter": {"two_sides": "P a b", "isosceles": "P", "expressions": "P p q r"},
    "two_rectangles": {"same_width": "aa ab la", "chain": "ap wp aq"},
    "cylinder_measures": {"rh_V": "r h", "dh_V": "h", "Vh_r": "h", "Vh_d": "h", "Vr_h": "r"},
    "cone_volume": {"rh": "r h", "dh": "h", "Vh_d": "h"},
    "prism_measures": {"V": "l w h", "SA": "l w h", "sum_V": "l w h l2 w2 h2", "SA_scale": "l w h k", "SA_to_V": "l w"},
    "removed_area": {"areas": "big small", "dims": "W H w h", "corners": "W H s"},
    "similar_area": {"sides": "a b A1", "bigger": "k A", "smaller": "k A"},
    "rect_percent_area": {"one": "A", "same": "A", "mixed": "A"},
    "percent_radius_volume": {"cylinder": "r p h", "cone": "r p h", "cone_less": "r p h", "both": "r p h"},
}


@pytest.mark.parametrize("family,level", CASES)
def test_every_key_is_right(family, level):
    for seed in range(60):
        for fmt in ("mcq", "spr"):
            item = make(family, level, fmt, seed)
            assert item.skill == G.AREA and mm.DOMAIN_OF[item.skill] == G.DOMAIN
            if family in TEXT_FAMILIES:
                assert item.fmt == "mcq" and item.choices[item.key] == item.key_text
                assert len(set(item.choices.values())) == 4
                continue
            assert item.answer == SOLVE[family](item.truth), (family, level, item.truth, item.stem)
            text = shown(item)
            for name in SHOWN.get(family, {}).get(item.truth["kind"], "").split():
                assert has(text, item.truth[name]), (family, name, item.truth[name], item.stem)
            if item.fmt == "mcq":
                assert item.choices[item.key] == item.show_choice(item.answer)
                assert len(set(item.choices.values())) == 4
                assert all(v != item.answer for v, _ in item.mistakes)
            else:
                assert len(mm.spr_answer(item.answer)) <= 5


@pytest.mark.parametrize("family,level", CASES)
def test_pi_answers_ask_for_k_on_grid_ins(family, level):
    for seed in range(20):
        item = make(family, level, "spr", seed)
        if item.style == "pi":
            assert "kπ" in item.stem and item.stem.endswith("What is the value of k?")
            assert "π" not in mm.spr_answer(item.answer)
        mc = make(family, level, "mcq", seed)
        if mc.style == "pi":
            assert all("π" in c for c in mc.choices.values())


def test_figures_are_plain_svg():
    for family, level in [(f, lv) for f in G.FAMILIES for lv in mm.LEVELS]:
        for seed in range(5):
            fig = make(family, level, "mcq", seed).figure
            if fig:
                assert fig.startswith("<svg") and fig.endswith("</svg>")
                assert not re.search(r"<script|on\w+=|href=|<style|<foreignObject", fig, re.I)


def test_three_points_figure_labels_every_point():
    for level in mm.LEVELS:
        for seed in range(30):
            item = make("circle_three_points", level, "mcq", seed)
            for name in "ABC":
                x, y = item.truth[name]
                assert f"{name}({mm.num(x)}, {mm.num(y)})" in item.figure


def test_expression_keys_check_by_substitution():
    """The key expression equals the area or perimeter for a sample value of the letter; the wrong choices don't."""

    def value(expr: str, letter: str, v: int) -> Fraction:
        e = expr.split("=")[-1].strip().replace(MINUS, "-").replace("π", "")
        e = e.replace("⅓", "F(1, 3)").replace("½", "F(1, 2)")
        e = re.sub(rf"(\d|\))\s*(?={letter}|\()", r"\1*", e)
        e = re.sub(rf"{letter}²", f"({letter}**2)", e)
        e = re.sub(rf"{letter}(?=\s*\()", f"{letter}*", e)
        e = e.replace(")(", ")*(").replace("²", "**2")
        e = re.sub(rf"\*\*2\s*(?={letter}|\()", "**2*", e)
        return Fraction(eval(e, {"__builtins__": {}, "F": Fraction}, {letter: Fraction(v)}))  # noqa: S307

    MINUS = mm.MINUS
    for level in mm.LEVELS:
        for seed in range(40):
            for family in sorted(TEXT_FAMILIES):
                item = make(family, level, "mcq", seed)
                t = item.truth
                letter = (
                    "w"
                    if "w" in item.key_text and "width, w" in item.stem
                    else (
                        "s"
                        if "(s +" in item.stem
                        else "r"
                        if " r " in item.stem + " " or "radius, r" in item.stem
                        else "h"
                        if "height, h" in item.stem
                        else "x"
                    )
                )
                k = t["kind"]

                def want(v, t=t, k=k):
                    return {
                        "rect_area": F(v * (v + t.get("c", 0))),
                        "rect_perimeter": F(2 * (t.get("k", 1) * v + t.get("c", 0) + v)),
                        "square_area": F((v + t.get("c", 0)) ** 2),
                        "triangle_area": F(t.get("k", 0) * v * (v + t.get("c", 0))) / 2,
                        "triangle": F(v * (2 * v - t.get("c", 0))) / 2,
                        "binomials": F((v + t.get("a", 0)) * (v + t.get("b", 0))),
                        "rectangle": F(v * (v + t.get("c", 0))),
                        "cylinder": F(v * v * (v + t.get("c", 0))),
                        "cone": F(v * v * (v + t.get("c", 0))) / 3,
                    }[k]

                for key, text in item.choices.items():
                    right = all(value(text, letter, v) == want(v) for v in (7, 11))
                    assert right == (key == item.key), (family, k, text)


# ----------------------------------------------------------------------------- Lines, angles, and triangles


def expr_value(text: str, x) -> Fraction:
    """'(3x + 10)°' or '(5x − 30)°' at x."""
    m = re.fullmatch(r"\((\d+)x ([+−]) (\d+)\)°", text)
    assert m, text
    c = int(m.group(3)) * (1 if m.group(2) == "+" else -1)
    return int(m.group(1)) * Fraction(x) + c


def fig_labels(item) -> list[str]:
    return re.findall(r">([^<>]+)</text>", item.figure)


def solve_inter(t, item):
    if t["kind"] == "two":
        return F(t["a"] if t["across"] else 180 - t["a"])
    if t["kind"] == "expr":
        exprs = [lab for lab in fig_labels(item) if "x" in lab and lab.startswith("(")]
        assert len(exprs) == 2 and expr_value(exprs[0], t["x"]) == expr_value(exprs[1], t["x"]) == t["v"]
        return F(180 - t["v"]) if t["adj"] else F(t["x"])
    return F(180 - t["a"] - t["b"])


def solve_par(t, item):
    group = {"UR": 0, "LL": 0, "UL": 1, "LR": 1}
    if t["kind"] == "between":
        return F(180 - t["alpha"] - t["beta"])
    a = t["a"]
    m1 = a if group[t["p1"]] == 0 else 180 - a
    m2 = a if group[t["p2"]] == 0 else 180 - a
    if t["kind"] == "direct":
        return F(m2)
    exprs = [lab for lab in fig_labels(item) if "x" in lab and lab.startswith("(")]
    assert expr_value(exprs[0], t["x"]) == m1 and expr_value(exprs[1], t["x"]) == m2
    return F(t["x"])


def solve_tri_ang(t, item):
    if t["kind"] == "two":
        return F(180 - t["a"] - t["b"])
    if t["kind"] == "could":
        room = 180 - t["a"]
        assert item.answer < room and all(v >= room for v, _ in item.mistakes)
        return item.answer
    x, c, d = t["x"], t["c"], t["d"]
    angles = [x, 2 * x + c, 3 * x - d]
    assert sum(angles) == 180
    return F(max(angles))


def solve_sim_parts(t, item):
    if t["kind"] == "side":
        return Fraction(t["bc"]) * Fraction(t["de"]) / t["ab"]
    return F(180 - t["a"] - t["e"])


def solve_cong(t, item):
    return F(90 - t["p"]) if t["kind"] == "right" else F(180 - t["a"] - t["e"])


def solve_rtp(t, item):
    a = 90 - t["b"]
    if t["kind"] == "easy":
        return F(180 - a - t["aed"])
    ade = 180 - a - (180 - t["ced"])
    return F(ade) if t["kind"] == "medium" else F(180 - ade)


def solve_par_tri(t, item):
    if t["kind"] == "nested":
        return Fraction(t["de"] * (t["ad"] + t["db"]), t["ad"])
    if t["kind"] == "bowtie":
        return Fraction(t["ab"] * t["ce"], t["ac"])
    de = Fraction(t["bc"] * t["ad"], t["ad"] + t["db"])
    return de * t["ad"] / 2


def solve_inner(t, item):
    if t["kind"] == "exterior":
        return F(t["b"] + t["bad"])
    if t["kind"] == "inside":
        return F(180 - (180 - t["adb"]) - t["c"])
    bad = 180 - t["b"] - (180 - t["adc"])
    return F(bad + t["dac"])


def solve_pent(t, item):
    if t["kind"] == "sum":
        return F(540 - sum(t["angs"]))
    if t["kind"] == "pair":
        return F(180 - t["g"])
    return F(540 - 180 - t["f"] - t["j"])


def solve_square(t, item):
    p = t["p"]
    if t["kind"] == "corner":
        return F(90 - p)
    return F(180 - (90 - p) - (90 - t["q"]))


def solve_dilate(t, item):
    if t["kind"] == "same":
        return F(t["b"])
    if t["kind"] == "third":
        return F(180 - t["a"] - t["b"])
    x = t["x"]
    assert t["p"] * x + t["c1"] == t["q"] * x + t["c2"]  # angle A equals angle D
    return F(180 - (t["p"] * x + t["c1"]) - t["other"])


def solve_inner_pyth(t, item):
    ad, cd = t["ad"], t["cd"]
    ac = math.isqrt(ad * ad - cd * cd)
    assert ac * ac + cd * cd == ad * ad
    if t["kind"] == "small":
        return Fraction(ac * cd, 2)
    if t["kind"] == "big":
        return Fraction(ac * (cd + t["db"]), 2)
    return Fraction(ac * t["db"], 2)


LINE_SOLVE = {
    "intersecting_lines": solve_inter,
    "parallel_angles": solve_par,
    "triangle_angles": solve_tri_ang,
    "similar_parts": solve_sim_parts,
    "congruent_angle": solve_cong,
    "right_triangle_points": solve_rtp,
    "parallel_triangles": solve_par_tri,
    "inner_triangle_angle": solve_inner,
    "pentagon_angles": solve_pent,
    "square_triangles": solve_square,
    "dilation_angle": solve_dilate,
    "inner_pythagorean_area": solve_inner_pyth,
}


@pytest.mark.parametrize("family", sorted(G.LINE_FAMILIES))
def test_lines_keys(family):
    for level in mm.LEVELS:
        for seed in range(60):
            for fmt in ("mcq", "spr"):
                item = make(family, level, fmt, seed)
                assert item.skill == G.LINES and mm.DOMAIN_OF[item.skill] == G.DOMAIN
                if item.key_text:
                    assert item.choices[item.key] == item.key_text and len(set(item.choices.values())) == 4
                    continue
                assert item.answer == LINE_SOLVE[family](item.truth, item), (family, level, item.truth, item.stem)
                if item.fmt == "mcq":
                    assert item.choices[item.key] == item.show_choice(item.answer)
                    assert all(0 < v for v, _ in item.mistakes)


def test_coordinate_dilation_key():
    for seed in range(40):
        item = make("similar_parts", "hard", "mcq", seed)
        assert item.key_text == ("t°" if item.truth["ask_e"] else f"(90 {mm.MINUS} t)°")


def test_roman_numeral_keys_follow_the_statements():
    for level in mm.LEVELS:
        for seed in range(60):
            item = make("must_be_true", level, "mcq", seed)
            truth = item.truth["truth"]
            picked = {
                "I only": [0],
                "II only": [1],
                "I and II": [0, 1],
                "I and II only": [0, 1],
                "Neither I nor II": [],
                "I, II, and III": [0, 1, 2],
            }[item.key_text]
            assert [i in picked for i in range(len(truth))] == truth
            if item.truth["kind"] == "parallel":  # each statement's verdict matches the rule for parallel lines
                stmts = re.findall(r"Angle (\d) and angle (\d) (are equal|add to 180°)", item.stem)
                equal_ok = {(1, 5), (3, 7), (3, 5), (4, 6), (2, 8), (2, 6), (4, 8), (1, 7)}
                supp_ok = {(3, 6), (4, 5), (2, 7), (1, 8)}
                for (p, q, rel), ok in zip(stmts, truth, strict=True):
                    pair = (int(p), int(q))
                    assert ok == (pair in (equal_ok if rel == "are equal" else supp_ok)), (pair, rel, ok)


# ----------------------------------------------------------------------------- Right triangles and trigonometry

SQRT = {"√2": math.sqrt(2), "√3": math.sqrt(3)}


def radical_value(text: str) -> float:
    """'7√2' -> 9.899..., '√3/3' -> 0.577..., '63√3/2', '14', '1/2', and sums like '4 + 4√2'."""
    if " + " in text:
        return sum(radical_value(part) for part in text.split(" + "))
    m = re.fullmatch(r"(\d*)(√[23])?(?:/(\d+))?", text.replace(",", ""))
    assert m, text
    coef = int(m.group(1)) if m.group(1) else 1
    val = coef * (SQRT[m.group(2)] if m.group(2) else 1)
    return val / (int(m.group(3)) if m.group(3) else 1)


def legs(t):
    """The triangle's sides (opposite A, adjacent A, hypotenuse) recovered from what the question gives."""
    if "hyp" in t and "s" in t:
        opp = t["hyp"] * t["s"]
        return opp, math.isqrt(int(t["hyp"] ** 2 - opp**2)), t["hyp"]
    if "opp" in t and "s" in t:
        hyp = t["opp"] / t["s"]
        return t["opp"], math.isqrt(int(hyp**2 - t["opp"] ** 2)), hyp
    if "hyp" in t and "c" in t:
        adj = t["hyp"] * t["c"]
        return math.isqrt(int(t["hyp"] ** 2 - adj**2)), adj, t["hyp"]
    if "adj" in t and "c" in t:
        hyp = t["adj"] / t["c"]
        return math.isqrt(int(hyp**2 - t["adj"] ** 2)), t["adj"], hyp
    if "opp" in t and "c" in t:  # the leg across from A and cos A
        c = t["c"]
        s = Fraction(math.isqrt(c.denominator**2 - c.numerator**2), c.denominator)
        hyp = t["opp"] / s
        return t["opp"], hyp * c, hyp
    raise AssertionError(t)


def solve_trig(family, t, item):
    k = t["kind"]
    if family == "sine_side":
        opp, adj, hyp = legs(t)
        assert opp * opp + adj * adj == hyp * hyp
        return F(opp) if k == "opp" else F(adj)
    if family == "cosine_side":
        opp, adj, hyp = legs(t)
        assert opp * opp + adj * adj == hyp * hyp
        return F(hyp) if k == "adj_hyp" else F(adj)
    if family == "trig_ratio":
        if k == "sin":
            return Fraction(t["opp"], t["hyp"])
        if k == "legs":
            return Fraction(t["opp"], math.isqrt(t["opp"] ** 2 + t["adj"] ** 2))
        return Fraction(t["adj"], math.isqrt(t["hyp"] ** 2 - t["adj"] ** 2))  # tan B = AC / BC
    if family == "pythagorean_side":
        if k == "hyp":
            return F(math.isqrt(t["a"] ** 2 + t["b"] ** 2))
        return F(math.isqrt(t["c"] ** 2 - t["a"] ** 2))
    if family == "nested_right_trig":
        hyp, adj = t["hyp"], t["adj"]
        opp = math.isqrt(hyp * hyp - adj * adj)
        return {"cos": Fraction(adj, hyp), "tan": Fraction(opp, adj), "tan_other": Fraction(adj, opp)}[k]
    if family == "pythagorean_square":
        if k == "c2":
            return F(t["a"] ** 2 + t["b"] ** 2)
        if k == "b2":
            return F(t["c"] ** 2 - t["a"] ** 2)
        return F(t["p"] ** 2 * t["k"] + t["b"] ** 2)
    if family == "similar_tangent":  # BC (opp) is across from A, AC (adj) is next to A
        opp, adj = t["opp"], t["adj"]
        if k == "shuffled":
            assert math.isqrt(t["hyp"] ** 2 - adj**2) == opp
        return Fraction(opp, adj) if t["ask"] == "D" else Fraction(adj, opp)
    if family == "hypotenuse_form":
        n = (t["a"] ** 2 + t["b"] ** 2) * t.get("r", 1)  # the hypotenuse is √n
        if k == "root_k":
            return F(n)
        if k == "front":  # n = a² × ins
            return F(math.isqrt(n // t["ins"]))
        assert n % (t["co"] ** 2) == 0
        return F(n // t["co"] ** 2)
    if family == "inscribed_rectangle":  # sides s and s√3, diagonal 2s = the diameter; the circle's radius is s
        return F(t["s"] ** 2) if k == "circle_area" else F(2 * t["s"])
    if family == "equilateral_height":
        side = 2 * t["k"]  # height k√3 = side·√3/2
        return F(side if k == "side" else 3 * side)
    raise AssertionError(family)


@pytest.mark.parametrize("family", sorted(G.TRIG_FAMILIES))
def test_trig_keys(family):
    for level in mm.LEVELS:
        for seed in range(60):
            for fmt in ("mcq", "spr"):
                item = make(family, level, fmt, seed)
                assert item.skill == G.TRIG and mm.DOMAIN_OF[item.skill] == G.DOMAIN
                if item.key_text:
                    assert item.choices[item.key] == item.key_text and len(set(item.choices.values())) == 4
                    continue
                assert item.answer == solve_trig(family, item.truth, item), (family, level, item.truth, item.stem)


def test_radical_keys_are_right():
    for level in mm.LEVELS:
        for seed in range(40):
            iso = make("isosceles_right", level, "mcq", seed)
            t = iso.truth
            want = {
                "leg_hyp": t.get("s", 0) * math.sqrt(2),
                "perimeter": t.get("k", 0),
                "perimeter_leg": t.get("k", 0) / math.sqrt(2),
                "hyp_leg_easy": t.get("k", 0),
                "hyp_leg": t.get("h", 0) / math.sqrt(2),
                "hyp_perimeter": t.get("h", 0) + 2 * t.get("h", 0) / math.sqrt(2),
            }[t["kind"]]
            assert abs(radical_value(iso.key_text) - want) < 1e-9
            assert all(abs(radical_value(c) - want) > 1e-6 for k, c in iso.choices.items() if k != iso.key)
            sp = make("special_angle_trig", level, "mcq", seed)
            t = sp.truth
            a = math.radians(t["a"])
            if t["kind"] == "sin":
                want = math.sin(a)
            elif t["kind"] == "tan_other":
                want = math.tan(math.pi / 2 - a)
            else:  # a leg: BC is across from A
                want = t["h"] * (math.sin(a) if t["want"] == "BC" else math.cos(a))
            assert abs(radical_value(sp.key_text) - want) < 1e-9, (t, sp.key_text)
    for seed in range(40):
        eq = make("equilateral_height", "hard", "mcq", seed)
        side = 2 * eq.truth["h"] / math.sqrt(3)
        assert abs(radical_value(eq.key_text) - 3 * side) < 1e-9


def test_hypotenuse_expression_by_substitution():
    for level in mm.LEVELS:
        for seed in range(40):
            item = make("hypotenuse_expression", level, "mcq", seed)
            c = item.truth["c"]
            for x in (11, 17):
                other = c if item.truth["kind"] == "number" else x - c
                want = math.sqrt(x * x + other * other)
                for key, text in item.choices.items():
                    e = text.replace(mm.MINUS, "-").replace("√", "sqrt").replace("²", "**2")
                    e = re.sub(r"(\d)x", r"\1*x", e).replace(")sqrt", ")*sqrt")
                    got = eval(e, {"__builtins__": {}, "sqrt": math.sqrt}, {"x": x})  # noqa: S307 (our own text)
                    assert (abs(got - want) < 1e-9) == (key == item.key), (text, got, want)


def test_radical_legs_and_inscribed_rectangle():
    for level in mm.LEVELS:
        for seed in range(50):
            item = make("radical_legs_hyp", level, "mcq", seed)
            t = item.truth
            want = math.sqrt((t["a"] ** 2 + t["b"] ** 2) * t["k"])
            vals = {k: re.sub(r"(\d)√", r"\1*√", c).replace(",", "") for k, c in item.choices.items()}
            for key, e in vals.items():
                got = eval(re.sub(r"√(\d+)", r"sqrt(\1)", e), {"__builtins__": {}, "sqrt": math.sqrt})  # noqa: S307
                assert (abs(got - want) < 1e-9) == (key == item.key), (item.stem, e)
            ins = make("inscribed_rectangle", level, "mcq", seed)
            s = ins.truth["s"]
            assert re.search(rf"\b{s}\b" if ins.truth["kind"] == "side" else rf"{s * s}√3", ins.stem)
            assert ins.answer == (s * s if ins.truth["kind"] == "circle_area" else 2 * s)
            assert (ins.style == "pi") == (ins.truth["kind"] == "circle_area")


def test_hypotenuse_form_is_fully_simplified():
    for level in ("medium", "hard"):
        for seed in range(60):
            item = make("hypotenuse_form", level, "mcq", seed)
            if item.truth["kind"] in ("inside", "root_legs"):
                k = item.answer
                assert not any(k % (f * f) == 0 for f in range(2, 12)), (item.stem, k)  # nothing left to pull out


# ----------------------------------------------------------------------------- Circles


def read_circle(eq: str):
    """(h, k, r²) from either printed form of a circle's equation, by reading its terms."""
    s = eq.replace(mm.MINUS, "-").replace(",", "").replace(" ", "")
    left, right = s.split("=")
    rhs = Fraction(right)
    if left.startswith("x²+y²") and left != "x²+y²":  # multiplied out: x² + y² + ax + by = e
        mx, my = re.search(r"([+-]\d*)x(?!²)", left[5:]), re.search(r"([+-]\d*)y(?!²)", left[5:])
        a, b = (0 if m is None else int(m.group(1) + ("1" if len(m.group(1)) == 1 else "")) for m in (mx, my))
        h, k = Fraction(-a, 2), Fraction(-b, 2)
        return h, k, rhs + h * h + k * k
    out = []
    for v in "xy":
        m = re.search(rf"\({v}([+-]\d+)\)²", left)
        out.append(-int(m.group(1)) if m else 0)
    return out[0], out[1], rhs


def points_in(text: str):
    t = text.replace(mm.MINUS, "-")
    return [(int(a), int(b)) for a, b in re.findall(r"\((-?\d+), (-?\d+)\)", t)]


def crossings(dist, r2):
    return 1 if dist * dist == r2 else 2 if dist * dist < r2 else 0


def solve_circle_family(item):
    """The numeric answer, worked out from the printed question only."""
    fam, k = item.family, item.truth["kind"]
    s = item.stem.replace(",", "")
    if fam == "radius_from_equation":
        r2 = read_circle(item.passage)[2]
        r = math.isqrt(int(r2))
        assert r * r == r2
        return 2 * r if "diameter" in s else r
    if fam == "general_form_constant":
        pts = points_in(item.stem)
        h, kk = pts[0]
        r2 = (
            (pts[1][0] - h) ** 2 + (pts[1][1] - kk) ** 2
            if k == "c_point"
            else int(re.search(r"radius of (\d+)", s)[1]) ** 2
        )
        want = re.search(r"value of ([abc])\?", s)[1]
        return {"a": -2 * h, "b": -2 * kk, "c": h * h + kk * kk - r2}[want]
    if fam == "arc_circumference":
        deg = int(re.search(r"(\d+)°", s)[1])
        length = Fraction(re.search(r"length of m\w+ arc \w+ is (\d+)", s)[1])
        if "major arc ADB" in s:
            deg = 360 - deg
        whole = length * 360 / deg
        return whole / 2 if k == "pi_radius" else whole  # circumference wπ -> radius w/2
    if k == "algebra":
        a, b, c, e = map(int, re.search(r"\((\d+)x . (\d+)\).*?\((\d+)x \+ (\d+)\)", s).groups())
        x = Fraction(e + 2 * b, 2 * a - c)
        assert 2 * (a * x - b) == c * x + e
        return a * x - b
    n = Fraction(re.search(r"of (\d+) \w+\.", s)[1])
    return {"d_to_r": n / 2, "r_to_d": 2 * n, "ft_to_in": n * 6, "in_to_ft": n / 6}[k]


NUMERIC_CIRCLES = ["radius_diameter", "arc_circumference", "general_form_constant", "radius_from_equation"]


def test_circle_families_are_registered():
    assert set(NUMERIC_CIRCLES) < set(G.CIRCLE_FAMILIES)
    for f in G.CIRCLE_FAMILIES:
        item = make(f, "medium", "mcq", 1)
        assert item.skill == "Circles" and mm.DOMAIN_OF[item.skill] == G.DOMAIN


@pytest.mark.parametrize("family", NUMERIC_CIRCLES)
def test_circle_numeric_keys(family):
    for level in mm.LEVELS:
        for seed in range(150):
            for fmt in ("mcq", "spr"):
                item = make(family, level, fmt, seed)
                assert item.answer == solve_circle_family(item), (family, level, item.stem, item.passage)
                if item.fmt == "mcq":
                    assert len(set(item.choices.values())) == 4


def test_same_center_choices():
    for level in mm.LEVELS:
        for seed in range(150):
            item = make("same_center_circle", level, "mcq", seed)
            h, k, r2 = read_circle(item.passage)
            for key, eq in item.choices.items():
                right = read_circle(eq) == (h, k, r2 * item.truth["f"] ** 2)
                assert right == (key == item.key), (item.passage, item.stem, eq)
            assert item.passage not in item.choices.values()


def test_circle_equation_choices():
    for level in mm.LEVELS:
        for seed in range(150):
            item = make("circle_equation", level, "mcq", seed)
            pts = points_in(item.stem)
            h, k = pts[0]
            if level == "hard":
                r2 = (pts[1][0] - h) ** 2 + (pts[1][1] - k) ** 2
            else:
                n = int(re.search(r"(?:radius|diameter) of (\d+)", item.stem)[1])
                r2 = n * n if level == "easy" else Fraction(n, 2) ** 2
            for key, eq in item.choices.items():
                assert (read_circle(eq) == (h, k, r2)) == (key == item.key), (item.stem, eq)


def test_tangent_axis_has_exactly_one_right_choice():
    for level in mm.LEVELS:
        for seed in range(200):
            item = make("tangent_axis", level, "mcq", seed)
            wants = {a: int(n) for a, n in re.findall(r"the ([xy])-axis at exactly (\d) point", item.stem)}
            assert len(wants) == (2 if level == "hard" else 1)
            for key, eq in item.choices.items():
                h, k, r2 = read_circle(eq)
                got = {"x": crossings(k, r2), "y": crossings(h, r2)}
                assert all(got[a] == n for a, n in wants.items()) == (key == item.key), (item.stem, eq)


def test_diameter_endpoint_choices():
    for level in mm.LEVELS:
        for seed in range(200):
            item = make("diameter_endpoint", level, "mcq", seed)
            h, k, r2 = read_circle(item.passage)
            ((x, y),) = points_in(item.stem)
            assert (x - h) ** 2 + (y - k) ** 2 == r2
            for key, text in item.choices.items():
                ((a, b),) = points_in(text)
                on_circle = (a - h) ** 2 + (b - k) ** 2 == r2
                assert (on_circle and (a + x, b + y) == (2 * h, 2 * k)) == (key == item.key), (item.stem, text)


def test_center_right_angle_choices():
    def value(text):
        m = re.fullmatch(r"(\d*)(?:√(\d+))?", text.replace(",", ""))
        return int(m[1] or 1) * math.sqrt(int(m[2] or 1))

    for level in mm.LEVELS:
        for seed in range(150):
            item = make("center_right_angle", level, "mcq", seed)
            p, q = re.search(r"\(h \+ (√?\d+), k \+ (√?\d+)\)", item.stem).groups()
            a = (value(p), value(q))  # A from the center; B is A turned 90°
            want = math.dist(a, (-a[1], a[0]))
            for key, text in item.choices.items():
                assert (abs(value(text) - want) < 1e-9) == (key == item.key), (item.stem, text)


# ----------------------------------------------------------------------------- Circles, batch 2


def pi_value(text: str) -> Fraction:
    """'3π/4' -> 3/4 (the multiple of π); '−π/6' -> −1/6."""
    m = re.fullmatch(r"(-?)(\d*)π(?:/(\d+))?", text.replace(mm.MINUS, "-").replace(",", ""))
    assert m, text
    return Fraction(int(m[2] or 1) * (-1 if m[1] else 1), int(m[3] or 1))


PI_TEXT = rf"{mm.MINUS}?\d*π(?:/\d+)?"


def trig_value(text: str) -> float:
    m = re.fullmatch(r"(-?)(\d*)(?:√(\d))?(?:/(\d))?", text.replace(mm.MINUS, "-"))
    assert m, text
    return (-1 if m[1] else 1) * int(m[2] or 1) * math.sqrt(int(m[3] or 1)) / int(m[4] or 1)


def moved_circle(item):
    """Circle B's (h, k, r²) from the printed equation and the words about the shift and the radius."""
    h, k, r2 = read_circle(item.passage)
    for way, n in re.findall(r"(up|down|left|right) (\d+) unit", item.stem):
        n = int(n)
        h, k = {"up": (h, k + n), "down": (h, k - n), "right": (h + n, k), "left": (h - n, k)}[way]
    r = math.isqrt(int(r2))
    if m := re.search(r"is (\d+) units longer than", item.stem):
        r += int(m[1])
    elif m := re.search(r"circle B is (twice|half|one-third|\d times) the radius", item.stem):
        r *= {"twice": 2, "half": Fraction(1, 2), "one-third": Fraction(1, 3)}.get(m[1]) or int(m[1][0])
    return h, k, r * r


def test_all_circle_types_are_registered():
    assert len(G.CIRCLE_FAMILIES) == 20
    for f in G.CIRCLE_FAMILIES:
        for level in mm.LEVELS:
            assert make(f, level, "mcq", 3).skill == "Circles"


@pytest.mark.parametrize("family", ["shift_circle", "shift_resize_circle"])
def test_shifted_circles(family):
    for level in mm.LEVELS:
        for seed in range(200):
            item = make(family, level, "mcq", seed)
            want = moved_circle(item)
            for key, eq in item.choices.items():
                assert (read_circle(eq) == want) == (key == item.key), (item.passage, item.stem, eq)


def test_angle_radians_choices():
    for level in mm.LEVELS:
        for seed in range(150):
            item = make("angle_radians", level, "mcq", seed)
            s = item.stem
            given = int(re.search(r"(\d+)°", s)[1])
            if "line segment" in s:
                d = 180 - given
            elif "right triangle" in s:
                d = 90 - given
            elif "triangle ABC" in s:
                d = 180 - given - 180 * pi_value(re.search(rf"is ({PI_TEXT}) radians", s)[1])
            else:
                d = given
            for key, text in item.choices.items():
                assert (pi_value(text) == Fraction(d) / 180) == (key == item.key), (s, text)


def test_angle_difference():
    for seed in range(150):
        item = make("angle_difference", "medium", "mcq", seed)
        d = int(re.search(r"is (\d+)° greater", item.stem)[1])
        for key, text in item.choices.items():
            assert (pi_value(text) == Fraction(d, 180)) == (key == item.key)
        for fmt in ("mcq", "spr"):
            easy = make("angle_difference", "easy", fmt, seed)
            assert easy.answer == 180 * pi_value(re.search(rf"is ({PI_TEXT}) radians", easy.stem)[1])
            hard = make("angle_difference", "hard", fmt, seed)
            v, way = re.search(rf"({PI_TEXT}) radians (less|greater)", hard.stem).groups()
            g = int(re.search(r"(\d+)°", hard.stem)[1])
            assert hard.answer == g + (1 if way == "greater" else -1) * 180 * pi_value(v)


def test_two_diameters_arcs():
    for level in mm.LEVELS:
        for seed in range(150):
            for fmt in ("mcq", "spr"):
                item = make("two_diameters_arc", level, fmt, seed)
                C = int(re.search(r"circumference of the circle is ([\d,]+)", item.stem)[1].replace(",", ""))
                word = re.search(r"AB is ([a-z-]+) the length", item.stem)[1]
                f = {v: k for k, v in G.PART_WORDS.items()}[word]
                ab = item.answer if "length of minor arc AB, in" in item.stem else item.answer * f
                assert 2 * (ab + ab / f) == C, item.stem


def test_arc_fraction_and_radian_letter():
    for level in mm.LEVELS:
        for seed in range(150):
            for fmt in ("mcq", "spr"):
                item = make("arc_fraction", level, fmt, seed)
                L = pi_value(re.search(rf"length of ({PI_TEXT})", item.stem)[1])
                if level == "hard":
                    r = math.isqrt(int(pi_value(re.search(rf"area of ({PI_TEXT})", item.stem)[1])))
                else:
                    r = int(re.search(r"radius of (\d+)", item.stem)[1])
                assert item.answer == L / (2 * r)
                item = make("radian_letter", level, fmt, seed)
                d = int(re.search(r"(\d+)°", item.stem)[1])
                if level == "hard":
                    d = (90 if "right triangle" in item.stem else 180) - d
                n = int(re.search(r"is (\d*)π/[a-z] radians", item.stem)[1] or 1)
                assert n / item.answer == Fraction(d, 180), item.stem


def test_interior_points():
    for level in mm.LEVELS:
        for seed in range(200):
            item = make("interior_point", level, "mcq", seed)
            h, k, r2 = read_circle(item.passage)
            want_inside = "NOT" not in item.stem
            for key, text in item.choices.items():
                ((x, y),) = points_in(text)
                inside = (x - h) ** 2 + (y - k) ** 2 < r2
                assert (inside == want_inside) == (key == item.key), (item.passage, item.stem, text)


@pytest.mark.parametrize("family", ["trig_of_radians", "angle_multiple_trig"])
def test_trig_in_radians(family):
    for level in mm.LEVELS:
        for seed in range(250):
            item = make(family, level, "mcq", seed)
            turn = float(pi_value(re.search(PI_TEXT, item.stem)[0]))
            fn = re.search(r"value of (sin|cos|tan)", item.stem)[1]
            if family == "angle_multiple_trig":
                word = re.search(r"angle [BQS] is (twice|half|one-third|one-fourth|\d times)", item.stem)[1]
                turn *= {"twice": 2, "half": 1 / 2, "one-third": 1 / 3, "one-fourth": 1 / 4}.get(word) or int(word[0])
            want = getattr(math, fn)(turn * math.pi)
            for key, text in item.choices.items():
                got = 0.0 if text == "0" else trig_value(text)
                assert (abs(got - want) < 1e-9) == (key == item.key), (item.stem, text, want)


def test_circle_letter_constant():
    for level in mm.LEVELS:
        for seed in range(200):
            for fmt in ("mcq", "spr"):
                item = make("circle_letter_constant", level, fmt, seed)
                s = item.passage.replace(mm.MINUS, "-").replace(" ", "")
                m = re.fullmatch(r"x²\+y²([+-]\d+)x([+-]\d+)y\+(\d+)[a-z]=0", s)
                a, b, coef = map(int, m.groups())
                r2 = Fraction(a * a + b * b, 4) - coef * item.answer  # circle A's r², using the key
                assert r2 > 0
                if level == "easy":
                    assert r2 == int(re.search(r"circle is (\d+)", item.stem)[1]) ** 2
                    continue
                ((x, y),) = points_in(item.stem)
                d2 = (x + Fraction(a, 2)) ** 2 + (y + Fraction(b, 2)) ** 2
                f = 1 if level == "medium" else 2 if "twice" in item.stem else 3
                assert d2 == f * f * r2, (item.passage, item.stem, item.answer)


def test_prove_parallel_figures_do_not_mark_the_lines_parallel():
    """A question that asks what would prove ℓ ∥ m can't show ℓ and m already marked parallel."""
    for family in ("must_be_true", "proof_statement"):
        for level in mm.LEVELS:
            for seed in range(40):
                item = make(family, level, "mcq", seed)
                if "prove that line ℓ is parallel" in item.stem:
                    assert item.figure and "polyline" not in item.figure and "arallel" not in item.figure
                elif "line ℓ is parallel to line m, and" in item.stem:
                    assert "polyline" in item.figure
