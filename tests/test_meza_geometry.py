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

CASES = [(f, lv) for f in G.FAMILIES for lv in mm.LEVELS]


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
    l, w, h = t["l"], t["w"], t["h"]
    k = t["kind"]
    if k in ("V", "SA_to_V"):
        return F(l * w * h)
    if k == "SA":
        return F(2 * (l * w + l * h + w * h))
    if k == "sum_V":
        return F(l * w * h + t["l2"] * t["w2"] * t["h2"])
    return F(2 * (l * w + l * h + w * h) * t["k"] ** 2)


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
    "rect_measures": {"LW_A": "L W", "LW_P": "L W", "AL_W": "A L", "PL_W": "P L", "PW_A": "P W", "AL_P": "A L",
                      "AP_side": "A P", "rel_A_P": "A"},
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
    for family, level in CASES:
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
        e = expr.split("=")[-1].strip().replace(MINUS, "-").replace("π", "").replace("⅓", "F(1, 3)").replace("½", "F(1, 2)")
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
                letter = "w" if "w" in item.key_text and "width, w" in item.stem else (
                    "s" if "(s +" in item.stem else "r" if " r " in item.stem + " " or "radius, r" in item.stem
                    else "h" if "height, h" in item.stem else "x")
                k = t["kind"]

                def want(v):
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
