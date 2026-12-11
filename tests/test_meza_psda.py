"""Meza PSDA (Ratios, rates, proportional relationships, and units): every answer re-derived from the question's own
numbers, independently of how meza_psda.py built it, and no wrong choice is also right."""

import json
import math
import random
import re
import statistics
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import meza_bank  # noqa: E402
import meza_math as mm  # noqa: E402
import meza_psda as P  # noqa: E402

LEVELS = mm.LEVELS
NUM = r"\d[\d,]*(?:\.\d+)?"


def value(text: str) -> Fraction:
    return Fraction(text.replace(",", "").replace(mm.MINUS, "-").replace("$", "").replace("%", ""))


def nums(text: str) -> list[Fraction]:
    """Every number in the text, in order (fractions like 3/8 stay whole)."""
    return [value(t) for t in re.findall(r"\d[\d,]*(?:\.\d+)?(?:/\d+)?", text)]


def items(family: str, n: int = 120, fmt: str = "mcq"):
    for seed in range(n):
        rng = random.Random(seed)
        for level in LEVELS:
            item = P.FAMILIES[family](rng, level, fmt)
            item.build_choices(rng, {})
            yield item


def rounded(v, places: int) -> Fraction:
    scale = 10**places
    return Fraction(math.floor(Fraction(v) * scale + Fraction(1, 2)), scale)


def check_numeric(item, exact):
    """The key is the exact answer, or the rounded one when the question asks to round ('nearest' or 'closest')."""
    stem = item.stem
    if item.fmt == "mcq":
        choices = {k: value(v) for k, v in item.choices.items()}
        if "closest to" in stem:
            best = min(choices, key=lambda k: abs(choices[k] - Fraction(exact)))
            assert best == item.key, (stem, item.choices, float(exact))
            for k, v in choices.items():
                if k != item.key:
                    assert abs(v - choices[item.key]) >= Fraction(3, 100) * choices[item.key], (stem, item.choices)
        else:
            assert choices[item.key] == exact, (stem, item.choices, exact)
            assert list(choices.values()).count(exact) == 1
    else:
        m = re.search(r"[Tt]o the nearest (tenth|hundredth|whole number|[a-z ]+?)(?: of|\?|,)", stem)
        if m:
            places = {"tenth": 1, "hundredth": 2}.get(m.group(1), 0)
            assert item.answer == rounded(exact, places), (stem, item.answer, float(exact))
        else:
            assert item.answer == exact, (stem, item.answer, exact)


# --- registration, formats, and banks


def test_families_register_in_their_own_domain_with_grid_in_shares():
    assert len(P.FAMILIES) == 44 and all(f in mm.FAMILIES for f in P.FAMILIES)
    for fam in P.FAMILIES:
        for level in LEVELS:
            w = mm.GRID_IN_WEIGHT[(fam, level)]
            assert 0 <= w <= 1
            item = P.FAMILIES[fam](random.Random(1), level, "mcq")
            item.build_choices(random.Random(1), {})
            assert item.domain == "Problem-Solving and Data Analysis"
            want = (
                P.PERCENT
                if fam in P.PCT_FAMILIES
                else P.ONEVAR
                if fam in P.ONE_FAMILIES
                else P.TWOVAR
                if fam in P.TWO_FAMILIES
                else P.PROB
                if fam in P.PROB_FAMILIES
                else P.INFER
                if fam in P.INF_FAMILIES
                else P.CLAIMS
                if fam in P.CLAIM_FAMILIES
                else P.RATIOS
            )
            assert item.skill == want
    # the notes: rates with letters, ratios in simplest form, and the hard 'keep a ratio' items are multiple choice only
    for fam in ("letter_rates", "simplest_ratio"):
        assert all(mm.GRID_IN_WEIGHT[(fam, lv)] == 0 for lv in LEVELS)
    assert mm.GRID_IN_WEIGHT[("keep_ratio", "hard")] == 0
    assert mm.GRID_IN_WEIGHT[("density_area", "hard")] >= 0.75  # "hard grid-in"
    # skill 4: choosing a model, linear vs. exponential, and changes to the model are multiple choice only
    for fam in ("best_model", "lin_vs_exp", "model_change"):
        assert all(mm.GRID_IN_WEIGHT[(fam, lv)] == 0 for lv in LEVELS)
    # skill 5: easy is mostly multiple choice; medium and hard counts and backward questions lean grid-in
    assert mm.GRID_IN_WEIGHT[("prob_counts", "easy")] < 0.25 < mm.GRID_IN_WEIGHT[("prob_counts", "medium")]
    assert mm.GRID_IN_WEIGHT[("table_prob", "easy")] < 0.35
    assert mm.GRID_IN_WEIGHT[("cond_prob", "hard")] >= 0.5
    assert mm.GRID_IN_WEIGHT[("prob_backward", "easy")] < 0.25 < 0.5 <= mm.GRID_IN_WEIGHT[("prob_backward", "hard")]
    # skill 6: estimates are usually multiple choice; margin-of-error conclusions and sample size never grid-ins
    for fam in ("moe_conclusion", "sample_size_moe"):
        assert all(mm.GRID_IN_WEIGHT[(fam, lv)] == 0 for lv in LEVELS)
    assert all(0 < mm.GRID_IN_WEIGHT[("sample_estimate", lv)] < 0.35 for lv in LEVELS)
    assert mm.GRID_IN_WEIGHT[("plausible_range", "medium")] > 0 == mm.GRID_IN_WEIGHT[("plausible_range", "easy")]
    # skill 7: multiple choice only
    for fam in P.CLAIM_FAMILIES:
        assert all(mm.GRID_IN_WEIGHT[(fam, lv)] == 0 for lv in LEVELS)


def test_grid_ins_fit_and_multiple_choice_only_types_stay_multiple_choice():
    for fam in P.FAMILIES:
        for seed in range(60):
            for level in LEVELS:
                rng = random.Random(seed)
                item = P.FAMILIES[fam](rng, level, "spr")
                item.build_choices(rng, {})
                record = item.to_record()
                if mm.GRID_IN_WEIGHT[(fam, level)] == 0:
                    assert record["format"] == "mcq", (fam, level)
                if record["format"] == "spr":
                    assert len(record["answer"]) <= 5 and not item.key_text, (fam, level, record["answer"])
                    assert Fraction(record["answer"]) == item.answer


def test_planned_grid_in_share_follows_the_notes():
    rng = random.Random(7)
    counts: dict[tuple[str, str], list[int]] = {}
    slots = [s for _ in range(150) for s in mm.plan(36, list(P.FAMILIES), rng)]
    for fam, level, fmt in slots:
        counts.setdefault((fam, level), [0, 0])[fmt == "spr"] += 1
    for (fam, level), (mc, spr) in counts.items():
        w = mm.GRID_IN_WEIGHT[(fam, level)]
        assert abs(spr / (mc + spr) - w) < 0.15, (fam, level, spr / (mc + spr), w)


def test_psda_stays_out_of_the_algebra_and_advanced_math_banks():
    assert not set(P.FAMILIES) & set(meza_bank.bank_families("algebra"))
    assert not set(P.FAMILIES) & set(meza_bank.bank_families("advanced-math"))
    assert meza_bank.bank_families("algebra") == list(mm.ALGEBRA_FAMILIES)


def test_psda_run_is_free_and_writes_review_files(tmp_path, monkeypatch):
    def no_api(*a, **k):
        raise AssertionError("a default run must not call the API")

    monkeypatch.setattr(mm, "claude_caller", no_api)
    assert mm.main(["run", "--domain", "psda", "--count", "44", "--seed", "3", "--out", str(tmp_path)]) == 0
    qs = json.loads((tmp_path / "questions.json").read_text())
    assert len(qs) == 44 and (tmp_path / "review.html").exists()
    assert all(q["explanation"].startswith("[Domain: Problem-Solving and Data Analysis]") for q in qs)
    assert {q["family"] for q in qs} == set(P.FAMILIES)


# --- 1. unit conversions, against a separate table of units

SIZE = {  # size of one unit in a base unit of its kind (exact definitions)
    "millimeter": ("len_m", Fraction(1, 1000)),
    "centimeter": ("len_m", Fraction(1, 100)),
    "meter": ("len_m", Fraction(1)),
    "kilometer": ("len_m", Fraction(1000)),
    "inch": ("len_us", Fraction(1)),
    "foot": ("len_us", Fraction(12)),
    "yard": ("len_us", Fraction(36)),
    "mile": ("len_us", Fraction(63360)),
    "milligram": ("mass_m", Fraction(1, 1000)),
    "gram": ("mass_m", Fraction(1)),
    "kilogram": ("mass_m", Fraction(1000)),
    "ounce": ("mass_us", Fraction(1)),
    "pound": ("mass_us", Fraction(16)),
    "milliliter": ("vol_m", Fraction(1, 1000)),
    "liter": ("vol_m", Fraction(1)),
    "quart": ("vol_us", Fraction(1)),
    "gallon": ("vol_us", Fraction(4)),
    "second": ("time", Fraction(1)),
    "minute": ("time", Fraction(60)),
    "hour": ("time", Fraction(3600)),
    "day": ("time", Fraction(86400)),
}
SINGULAR = {"feet": "foot", "inches": "inch"}


def unit_name(word: str) -> str:
    word = SINGULAR.get(word, word)
    return word[:-1] if word.endswith("s") and word[:-1] in SIZE else word


def bridge(stem: str, kind_a: str, kind_b: str) -> Fraction:
    """How many base units of kind_b are in one base unit of kind_a, from the facts printed in the stem."""
    for m in re.finditer(r"1 (\w+) (?:=|is approximately) (" + NUM + r") (\w+)", stem):
        a, f, b = unit_name(m.group(1)), value(m.group(2)), unit_name(m.group(3))
        if a in SIZE and b in SIZE and {SIZE[a][0], SIZE[b][0]} == {kind_a, kind_b}:
            # 1 a = f b  ->  (base_b per base_a)
            if SIZE[a][0] == kind_a:
                return f * SIZE[b][1] / SIZE[a][1]
            return SIZE[a][1] / (f * SIZE[b][1])
    raise AssertionError(f"no printed fact links {kind_a} and {kind_b}: {stem}")


def factor(frm: str, to: str, stem: str) -> Fraction:
    """How many `to` units are in one `frm` unit."""
    (ka, sa), (kb, sb) = SIZE[frm], SIZE[to]
    if ka == kb:
        return sa / sb
    return sa * bridge(stem, ka, kb) / sb


def target_unit(stem: str) -> str:
    q = stem.split("?")[0]
    m = re.search(r"of an? ([a-z ]+)$", q) or re.search(r"nearest ([a-z ]+)$", q) or re.search(r", in ([a-z ]+)$", q)
    return m.group(1)


def test_unit_conversions_match_a_separate_unit_table():
    for item in list(items("unit_convert")) + list(items("unit_convert", 60, "spr")):
        stem = item.stem
        setup = stem.split(". ")[0]
        m = re.search(rf"({NUM}) (square )?([a-z]+)(?: of (?:wall|floor))?(?: per ([a-z]+)( squared)?)?", setup)
        v, sq, amt, per, tsq = value(m.group(1)), bool(m.group(2)), m.group(3), m.group(4), bool(m.group(5))
        tgt = target_unit(stem).replace("square ", "")
        t = re.match(r"([a-z]+)(?: per ([a-z]+))?( squared)?", tgt)
        t_amt, t_per = t.group(1), t.group(2)
        amt_f = factor(unit_name(amt), unit_name(t_amt), stem) if unit_name(amt) in SIZE else Fraction(1)
        exact = v * amt_f ** (2 if sq else 1)
        if per:
            time_f = factor(per, unit_name(t_per), stem)
            exact /= time_f ** (2 if tsq else 1)
        check_numeric(item, exact)


# --- 2. rate problems, re-solved from the story

RATE_RULES = [
    (
        r"every (\d+) (?:minutes|seconds)\. At this rate, how many \w+(?: of water)? does the \w+ (?:fill|use|make) in",
        lambda n: n[0] * n[2] / n[1],
    ),
    (r"per minute\. How many [\w ]+ in [\d.]+ hours", lambda n: n[0] * 60 * n[1]),
    (r"per hour\. At this rate, how many [\w ]+ in \d+ minutes", lambda n: n[0] * n[1] / 60),
    (r"filled [\d,]+ bottles in \d+ hours", lambda n: n[0] / n[1] / 60 * n[2]),
    (r"printed [\d,]+ pages in \d+ minutes\. At this rate, how many pages", lambda n: n[0] / n[1] * 60 * n[2]),
    (
        r"(?:per minute|per hour)\. (?:At this rate, )?[Hh]ow many [\w ]+ (?:does|do) (?:the )?\w+ \w+ in",
        lambda n: n[0] * n[1],
    ),
    (r"for each mile it drives", lambda n: n[0] * n[1]),
    (r"cheese for \$", lambda n: n[0] * n[1]),
    (r"(?:rode|traveled|printed) [\d,]+ \w+ (?:in|using) \d+ \w+[^.]*\. (?:What|On average)", lambda n: n[0] / n[1]),
    (r"earned \$", lambda n: n[0] / n[1]),
    (r"ran \d+ kilometers in \d+ minutes|liter bucket in \d+ seconds", lambda n: n[0] * 60 / n[1]),
    (r"phone cases in \d+ hours", lambda n: n[0] / (60 * n[1])),
    (r"painted \d+ rooms", lambda n: n[0] * n[2] / n[1]),
    (r"pages on Saturday", lambda n: (n[0] + n[2]) / (n[1] + n[3])),
    (r"prints \d+ pages per minute\. How many minutes", lambda n: n[1] / n[0]),
    (r"cups of flour to make", lambda n: n[0] * n[2] / n[1]),
    (r"gallons per minute\. How many hours", lambda n: n[1] / n[0] / 60),
    (r"parts per minute\. How many minutes", lambda n: n[1] / n[0]),
    (r"has already packed", lambda n: (n[0] - n[1]) / n[2]),
    (r"drips \d+ liters of water every", lambda n: n[2] / n[0] * n[1] / 60),
]


def solve_by_rules(stem: str, rules) -> Fraction:
    for pattern, rule in rules:
        if re.search(pattern, stem):
            return Fraction(rule(nums(stem)))
    raise AssertionError(f"no rule for: {stem}")


def test_rate_problems_re_solve_from_the_story():
    for item in list(items("rate_problems")) + list(items("rate_problems", 60, "spr")):
        check_numeric(item, solve_by_rules(item.stem, RATE_RULES))


# --- expressions with letters: the key matches the story for any values; no wrong choice does


def evaluate(expr: str, **values) -> Fraction:
    e = expr.replace(mm.MINUS, "-")
    e = re.sub(r"(?<=\d),(?=\d{3})", "", e)
    e = re.sub(r"\d+(?:\.\d+)?", lambda m: f'F("{m.group(0)}")', e)
    e = re.sub(r"(\))\s*(?=[A-Za-z(])", r"\1*", e)
    e = re.sub(r"\b([a-z])\s*(?=\()", r"\1*", e)
    e = re.sub(r"(?<![A-Za-z])([a-z])(?=[a-z])", r"\1*", e)
    e = re.sub(r"(?<![A-Za-z])([a-z])(?=[a-z])", r"\1*", e)
    names = {"F": Fraction, **{k: Fraction(v) for k, v in values.items()}}
    return eval(e, {"__builtins__": {}}, names)  # noqa: S307 (test-only, our own generated text)


LETTER_RULES = [
    (r"p (?:pages|bottles|gallons of water) per minute\. Which", lambda n, v: n[0] * v["p"]),
    (r"m \w+ in \d+ \w+\. At this rate", lambda n, v: n[1] * v["m"] / n[0]),
    (r"Machine B makes \d+ times", lambda n, v: (n[0] + 1) * n[1] * v["k"]),
    (r"pack of n notebooks", lambda n, v: n[0] * n[1] / v["n"]),
    (r"b bottles every m minutes", lambda n, v: 60 * v["b"] * v["h"] / v["m"]),
    (r"Car B travels", lambda n, v: v["d"] / (n[0] * v["r"])),
    (r"drips w milliliters", lambda n, v: 24 * v["d"] * v["w"] / 1000),
    (r"p pages per minute, and the ink", lambda n, v: 60 * v["h"] * v["p"] * v["c"] / 100),
    (r"A school has n students", lambda n, v: (n[0] - n[1]) * v["n"]),
    (r"Which expression is equal to b\?", lambda n, v: v["a"] / n[0]),
    (r"If w \w+ of", lambda n, v: n[0] * v["w"] / n[1]),
    (r"Rectangles P and Q", lambda n, v: n[0] * v["w"] / n[1]),
    (r"1/4 inch represents 1 foot", lambda n, v: 48 * v["k"]),
    (r"1 centimeter represents \d+ meters", lambda n, v: 100 * n[1] * v["c"]),
]


LETTER_FAMILIES = ("letter_rates", "multi_step_rate", "compare_multipliers", "equivalent_ratio", "scale_shapes")


def letter_items():
    for fam in LETTER_FAMILIES:
        for item in items(fam, 80):
            if item.key_text and " to " not in item.key_text:
                stem = item.passage + " " + item.stem
                rule = next((r for p_, r in LETTER_RULES if re.search(p_, stem)), None)
                assert rule, stem
                yield item, nums(stem), rule


def test_letter_keys_match_the_story_for_any_values():
    seen = set()
    for item, n, rule in letter_items():
        seen.add(item.family)
        for trial in range(4):
            rng = random.Random(trial)
            vals = {c: Fraction(rng.randint(2, 40), rng.choice([1, 3, 7])) for c in "abcdhkmnprw"}
            assert evaluate(item.key_text, **vals) == rule(n, vals), (item.stem, item.key_text)
    assert seen == set(LETTER_FAMILIES)


def test_wrong_letter_choices_never_match_the_story():
    vals = dict(zip("abcdhkmnprw", map(Fraction, (17, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61)), strict=True))
    for item, n, rule in letter_items():
        want = rule(n, vals)
        for k, text in item.choices.items():
            assert (evaluate(text, **vals) == want) == (k == item.key), (item.stem, text)


# --- 4-7. multi-step rates, comparisons, densities, mass

MULTI_RULES = [
    (r"tiles laid end to end", lambda n: n[0] * n[1] / 12),
    (r"sales tax of", lambda n: n[0] * n[1] * (100 + n[2]) / 100),
    (r"exchange office keeps", lambda n: n[0] * n[1] * (100 - n[2]) / 100),
    (r"miles for each gallon", lambda n: n[2] / n[0] * n[1]),
    (r"gallons of soup", lambda n: n[0] * 128 / n[1]),
    (r"liters of juice\. Each cup", lambda n: n[0] * 1000 / n[1]),
    (r"into bottles every", lambda n: n[0] * 1000 / n[2] * 3600 / n[1]),
]
COMPARE_RULES = [
    (r"Of these", lambda n: n[0] * (n[1] - n[2])),
    (r"finishes a part every", lambda n: 60 * n[2] / n[0] - 60 * n[2] / n[1]),
    (r"Pump A can fill", lambda n: n[2] * n[1] / n[0]),
]
DENSITY_RULES = [
    (r"population density of a county is", lambda n: n[0] * n[1]),
    (r"trees on \d+ acres", lambda n: n[0] / n[1]),
    (r"seedlings at a density", lambda n: n[0] / n[1]),
    (r"is a pond", lambda n: (n[0] - n[1]) * n[2]),
    (r"By how many people", lambda n: (n[4] - n[2]) * n[0]),
    (r"ratio of the town's length", lambda n: n[2] * n[0] / n[1] * n[2] * n[3]),
    (r"northern part", lambda n: n[1] * n[0] * n[2] + (1 - n[1]) * n[0] * n[3]),
    (r"trapezoid", lambda n: (n[0] + n[1]) / 2 * n[2] * n[3]),
]
MASS_RULES = [
    (r"A block of", lambda n: n[0] * n[1]),
    (r"edge length of \d+ centimeters and a mass", lambda n: n[1] / n[0] ** 3),
    (r"ball has a diameter", lambda n: Fraction(4 / 3 * math.pi * float(n[0] / 2) ** 3 * float(n[1]))),
    (r"has a mass of [\d,]+ grams\. The density", lambda n: Fraction(float(n[0] / n[1]) ** (1 / 3))),
    (r"edge length of [\d.]+ centimeters\. The density", lambda n: n[1] * n[0] ** 3),
]


def test_multi_step_compare_density_and_mass_re_solve():
    for fam, rules in (
        ("multi_step_rate", MULTI_RULES),
        ("compare_multipliers", COMPARE_RULES),
        ("density_area", DENSITY_RULES),
        ("mass_density", MASS_RULES),
    ):
        for fmt in ("mcq", "spr"):
            for item in items(fam, 80, fmt):
                if item.key_text:
                    continue
                stem = item.stem.split(" (The volume")[0]
                check_numeric(item, solve_by_rules(stem, rules))


# --- 8-12. ratios


def reduced(a, b) -> str:
    r = Fraction(a) / Fraction(b)
    return f"{r.numerator} to {r.denominator}"


def ratio_value(text: str) -> Fraction:
    a, b = text.split(" to ")
    return value(a) / value(b)


def test_simplest_ratios_are_right_and_only_once():
    for item in items("simplest_ratio", 150):
        stem = item.stem
        if item.passage:  # a table: rates first
            rows = [r for r in item.passage.split("\n")[3:]]
            (n1, v1, c1), (n2, v2, c2) = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            want = (value(v1) / value(c1)) / (value(v2) / value(c2))
        elif "red marbles to blue marbles is" in stem:
            a, b, c, d = nums(stem)
            want = (a * c) / (b * d)
        else:
            counts = {m.group(2): value(m.group(1)) for m in re.finditer(r"(\d+) ([a-z ]+?)(?= and |\.)", stem)}
            ask = re.search(r"ratio of ([a-z ]+?) to (?:the total number of [a-z]+|([a-z ]+))\?", stem)
            top = counts[ask.group(1)]
            bottom = counts[ask.group(2)] if ask.group(2) else sum(counts.values())
            want = top / bottom
        assert ratio_value(item.key_text) == want, (stem, item.key_text)
        assert math.gcd(want.numerator, want.denominator) == 1
        assert [ratio_value(t) for t in item.choices.values()].count(want) == 1, (stem, item.choices)


def satisfies(equation: str, x: Fraction) -> bool:
    left, right = equation.split("=")
    try:
        return evaluate(left, x=x) == evaluate(right, x=x)
    except ZeroDivisionError:
        return False


def test_missing_numbers_in_ratios_solve_the_equation_or_story():
    for fmt in ("mcq", "spr"):
        for item in items("equivalent_ratio", 120, fmt):
            if item.key_text:
                continue
            stem, passage = item.stem, item.passage
            if passage.startswith("| x | y |"):
                rows = [
                    [value(c) for c in r.strip("|").split("|") if c.strip() != "k"] for r in passage.split("\n")[2:]
                ]
                want = rows[2][0] * rows[0][1] / rows[0][0]
                check_numeric(item, want)
            elif passage:
                assert satisfies(passage, item.answer), (passage, item.answer)
                if item.fmt == "mcq":
                    for k, text in item.choices.items():
                        assert satisfies(passage, value(text)) == (k == item.key), (passage, text)
            elif "concrete mix" in stem:
                a, b, c, total = nums(stem)
                part = {"cement": a, "sand": b, "gravel": c}[re.search(r"pounds of (\w+) does", stem).group(1)]
                check_numeric(item, total * part / (a + b + c))
            elif "boys to girls" in stem:
                b, g, total = nums(stem)
                check_numeric(item, total * g / (b + g))
            else:  # 'a of A for every b of B ... how many of X are needed for known of Y?'
                a, b, known = nums(stem)
                first, question = stem.split(". ", 1)
                asked = re.search(r"how many(?: \w+ of)? ([a-z ]+?) does", question).group(1)
                other = re.search(r"need for \d+(?: \w+ of)? ([a-z ]+)\?", question).group(1)
                asked_first = first.index(asked) < first.index(other)
                check_numeric(item, known * a / b if asked_first else known * b / a)


def test_ratio_equations_by_choosing_numbers_that_fit():
    for fmt in ("mcq", "spr"):
        for item in items("ratio_equations", 120, fmt):
            stem = item.stem
            n = nums(stem)
            if m := re.match(r"If (\d+)x = (\d+)y, what is the value of (x/y|y/x)\?", stem):
                x, y = value(m.group(2)), value(m.group(1))
                want = x / y if m.group(3) == "x/y" else y / x
            elif m := re.match(r"If x/y = (\d+), what is the value of (\d+)x/y\?", stem):
                want = value(m.group(1)) * value(m.group(2))
            elif m := re.match(r"If a = (\d+)b, what is the value of (.+)\?", stem):
                want = evaluate(m.group(2), a=value(m.group(1)), b=1)
            elif m := re.match(r"If (\d+)x = (\d+)y and y ≠ 0, what is the value of (.+)\?", stem):
                want = evaluate(m.group(3), x=value(m.group(2)), y=value(m.group(1)))
            elif m := re.match(r"If x/y = (\d+)/(\d+), what is the value of (.+)\?", stem):
                want = evaluate(m.group(3), x=value(m.group(1)), y=value(m.group(2)))
            else:
                p, q, r, s = n
                c = Fraction(1)
                b = s * c / r
                a = q * b / p
                want = a / c
            if item.fmt == "mcq":
                assert value(item.choices[item.key]) == want, (stem, item.choices)
                assert [value(v) for v in item.choices.values()].count(want) == 1
            else:
                assert item.answer == want, (stem, item.answer)


SCALE_RULES = [
    (r"1 inch represents", lambda n: n[1] * n[2]),
    (r"Triangle ABC", lambda n: n[2] * n[1] / n[0]),
    (r"scale model", lambda n: n[2] * n[1] / n[0]),
]
KEEP_RULES = [
    (r"times as much", lambda n: n[2] * n[1]),
    (r"proportional to", lambda n: n[2] * n[1] / n[0]),
    (r"hours? longer", lambda n: n[0] / n[1] * n[2]),
]


def test_scale_and_keep_ratio_re_solve():
    for fam, rules in (("scale_shapes", SCALE_RULES), ("keep_ratio", KEEP_RULES)):
        for fmt in ("mcq", "spr"):
            for item in items(fam, 80, fmt):
                if not item.key_text:
                    check_numeric(item, solve_by_rules(item.stem, rules))


def test_only_the_key_keeps_the_ratio_in_word_choices():
    for item in items("keep_ratio", 150):
        if not item.key_text:
            continue
        if item.stem.startswith("A mixture"):
            a, b = nums(item.stem)[:2]
            for k, text in item.choices.items():
                if text.startswith("Double"):
                    keeps = False
                else:
                    da, db = nums(text)
                    keeps = (a + da) / (b + db) == a / b
                assert keeps == (k == item.key), (item.stem, text)
        else:
            parts, hours, times = nums(item.stem)[:3]
            rate = parts / hours
            for k, text in item.choices.items():
                n = nums(text)
                made = rate * n[0] if text.startswith("Run") else None  # 'Make R parts per hour' changes the rate
                keeps = made == times * parts and text.startswith("Run")
                assert keeps == (k == item.key), (item.stem, text)


def test_wrong_answers_are_real_mistakes_with_reasons():
    for fam in P.FAMILIES:
        for item in items(fam, 40):
            assert len(item.mistakes) == 3 and all(w for _, w in item.mistakes)
            assert not any("slip" in w for _, w in item.mistakes), (fam, item.mistakes)


# --- Skill 2: Percentages, re-solved from the numbers in each question


def grow(p, word: str) -> Fraction:
    """The multiplier for 'increased', 'greater', or 'more' (1 + p/100); for 'decreased', 'less', 'fewer', or 'off'
    (1 - p/100); or for 'of' (p/100)."""
    p = Fraction(p) / 100
    if word in ("of",):
        return p
    return 1 + p if word in ("increased", "increase", "increases", "greater", "more", "marks") else 1 - p


def changes(stem: str) -> list[Fraction]:
    """Multipliers for every 'increased/decreased by p%' in order."""
    return [
        grow(value(m.group(2)), m.group(1)) for m in re.finditer(r"(increase[sd]?|decrease[sd]?) by ([\d.]+)%", stem)
    ]


def percent_expected(item) -> Fraction:
    stem, passage = item.stem, item.passage
    n = nums(stem)
    fam = item.family
    if fam == "percent_part_whole":
        if passage.startswith("Choices of"):
            rows = {
                r.split("|")[1].strip(): [value(c) for c in r.strip("|").split("|")[1:]]
                for r in passage.split("\n")[3:]
            }
            col = ["Pizza", "Walk", "Yes", "Salad", "Bus", "No"]
            head = [c.strip() for c in passage.split("\n")[1].strip("|").split("|")]
            chosen = re.search(r"who chose ([a-z]+)\?|chose ([a-z]+)\.", stem)
            name = (chosen.group(1) or chosen.group(2)).capitalize()
            assert name in col
            r = rows["10th grade"]
            return 100 * r[head.index(name) - 1] / r[-1]
        if passage:
            pc = {r.split("|")[1].strip().lower(): value(r.split("|")[2]) for r in passage.split("\n")[3:]}
            a, b = re.search(r"chose ([a-z]+) or ([a-z]+)\?", stem).groups()
            return n[0] * (pc[a] + pc[b]) / 100
        if "-hour" in stem:
            return 100 * n[1] / (60 * n[0])
        if " is what percent of the number sold" in stem or "is p% of the number sold" in stem:
            return 100 * n[1] / n[0]
        if "commission" in stem:
            return n[0] * n[1] * n[2] / 100
        if "Each day, an amount" in stem:
            return n[0] * n[1] * n[3] / 100
        if "silver by mass" in stem or "rock sample" in stem:
            return n[0] * n[1] / 100
        if "are freshmen" in stem:
            p1, p2, p3, c = n[:4]
            N = c / (1 - (p1 + p2 + p3) / 100)
            cnt = {"seniors": p1 * N / 100, "juniors": p2 * N / 100, "sophomores": p3 * N / 100}
            if m := re.search(r"number of (\w+) and the number of (\w+)", stem):
                return cnt[m.group(1)] - cnt[m.group(2)]
            return cnt["juniors"]
        if re.search(r"of n, what is the value of n|make up \d+% of all", stem):
            return n[0] * 100 / n[1]
        if "What is the number of" in stem:
            return n[0] * n[1] / 100
        return 100 * n[1] / n[0]  # what percent of the whole is the part
    if fam == "percent_change":
        if passage.startswith("Members"):
            old, new = (value(r.split("|")[2]) for r in passage.split("\n")[3:5])
            return 100 * abs(new - old) / old
        if item.figure:
            old, new = (
                value(x)
                for x in re.search(r"Read the graph: ([\d,]+) members .*? and ([\d,]+) in", item.steps[0]).groups()
            )
            assert item.figure.count("<circle") == 7
            return 100 * abs(new - old) / old
        if "times the positive number" in stem:
            return 100 * abs(n[0] - 1)
        if "phones in" in stem or "visitors in January" in stem:
            return 100 * abs(n[1] - n[0]) / n[0]
        word = re.search(r"(off|sales tax|more residents|fewer bikes)", stem).group(1)
        return n[0] * grow(
            n[1], {"off": "off", "sales tax": "more", "more residents": "more", "fewer bikes": "less"}[word]
        )
    if fam == "percent_multiplier":
        if "k times" in stem:
            return grow(n[0], "increased")
        if "represents the result of" in stem:
            return 100 * abs(n[0] - 1)
        return n[0] * changes(stem)[0]
    if fam == "percent_original":
        if "tickets were sold" in stem:
            p, left = n[:2]
            return left / (1 - p / 100) * p / 100
        p, new = n[:2]
        return new / grow(p, re.search(r"% (increase|decrease)", stem).group(1))
    if fam == "two_changes":
        if "marks up" in stem:
            return n[0] * grow(n[1], "more") * grow(n[2], "off")
        if "each year" in stem:
            return n[0] * changes(stem)[0] ** 2
        if "twice that percent" in stem:
            p = value(re.search(r"increased by (\d+)%", stem).group(1))
            return n[0] * grow(p, "more") * grow(2 * p, "more")
        if "final value" in stem:
            a, b = changes(stem)
            return 100 * (a * b - 1)
        if "The final price was" in stem:
            a, b = changes(stem)
            return n[2] / (a * b)
        a, b = changes(stem)
        return n[0] * a * b
    if fam == "percent_of_percent":
        if "half take Spanish" in stem:
            return n[0] * n[1] / 200 if "What is the number" in stem else n[1] / 2
        if "own a car" in stem:
            return n[0] * n[1] / 100
        if "exercise every day" in stem:
            return n[0] * n[1] * n[2] / 10_000
        if "team captains" in stem:
            a = n[0]
            b = Fraction(50) if "Half of the students" in stem else n[1]
            c = n[-1] if "Half" in stem else n[2]
            return 100 - a * b * c / 10_000
        f, g, a, b = n[:4]
        return (f * a + g * b) / 100
    if fam == "chained_percent":
        if "% of n is" in stem:
            return n[1] * 100 / n[0]
        if m := re.match(r"The number a is ([\d.]+)% (greater|less) than ([\d,]+)\.", stem):
            return value(m.group(3)) * grow(value(m.group(1)), m.group(2))
        if m := re.match(r"The number a is (\d+)% of b, and b is (\d+)% of ([\d,]+)\.", stem):
            return value(m.group(3)) * value(m.group(2)) * value(m.group(1)) / 10_000
        if "of c." in stem:
            return n[0] * n[1] / 100
        if m := re.match(
            r"A is (\d+)% (greater than|less than|of) B, and B is (\d+)% (greater than|less than|of) ([\d,]+)\.", stem
        ):
            k1, k2 = m.group(2).split()[0], m.group(4).split()[0]
            return value(m.group(5)) * grow(value(m.group(3)), k2) * grow(value(m.group(1)), k1)
        return grow(n[0], "less") * grow(n[1], "greater")
    if fam == "scale_percent":
        s_ = n[1]
        if "twice its" in stem:
            return s_ / 2
        if "three times its" in stem:
            return s_ / 3
        return s_ / grow(n[2], "more" if "enlarged" in stem else "less")
    raise AssertionError(stem)


def test_percentages_re_solve_from_the_question():
    for fam in P.PCT_FAMILIES:
        for fmt in ("mcq", "spr"):
            for item in items(fam, 100, fmt):
                if not item.key_text:
                    check_numeric(item, percent_expected(item))


def test_percent_choices_print_as_percents_or_prices():
    for fam in P.PCT_FAMILIES:
        for item in items(fam, 40):
            if item.key_text or item.fmt != "mcq":
                continue
            asks_percent = re.search(r"[Ww]hat percent|By what percent|closest to the percent", item.stem)
            assert all(v.endswith("%") for v in item.choices.values()) == bool(asks_percent), item.stem
            if "in dollars" in item.stem:
                assert all(v.startswith("$") for v in item.choices.values()), item.stem


def pct_letter_rule(stem: str):
    """The value an expression choice must have, as a function of the letters, from the stem's own numbers."""
    n = nums(stem)
    if m := re.search(r"(increasing|decreasing) a positive quantity x by ([\d.]+)%", stem):
        return lambda v: v["x"] * grow(value(m.group(2)), m.group(1)[:-3] + "ed")
    if m := re.search(r"After an? ([\d.]+)% (increase|decrease), the price of an item is d dollars", stem):
        return lambda v: v["d"] / grow(value(m.group(1)), m.group(2))
    if "is in terms of r" in stem or "represents p in terms of r" in stem:
        return lambda v: v["r"] * n[1] / 100 * grow(n[0], "greater")
    raise AssertionError(stem)


def test_percent_expressions_only_the_key_matches():
    vals = {"x": Fraction(37), "d": Fraction(53), "r": Fraction(41)}
    for fam in ("percent_multiplier", "percent_original", "chained_percent"):
        for item in items(fam, 100):
            if not item.key_text or item.key_text.startswith("P ="):
                continue
            rule = pct_letter_rule(item.stem)
            for k, text in item.choices.items():
                letters = set(re.findall(r"[a-z]", text))
                got = evaluate(text, **{c: vals[c] for c in letters})
                assert (got == rule(vals)) == (k == item.key), (item.stem, text)


def test_per_item_percent_equation_stays_in_percent_form():
    for item in items("percent_multiplier", 150):
        if item.key_text.startswith("P ="):
            r = nums(item.stem)[0]
            assert item.key_text == f"P = {mm.dec(r)}x"
            assert list(item.choices.values()).count(item.key_text) == 1


# --- Skill 3: one-variable data, re-solved from what the student sees (the drawn chart or the printed table)


def svgs(fig: str) -> list[str]:
    return [p + "</svg>" for p in fig.split("</svg>") if p.strip()]


def read_bars(svg: str) -> dict[str, int]:
    """Bar heights read off the drawing, using the y-axis labels as the scale."""
    labels = [
        (float(y), value(v))
        for y, v in re.findall(r'<text x="[\d.]+" y="([\d.]+)" text-anchor="end">([\d,]+)</text>', svg)
    ]
    (y1, v1), (y2, v2) = labels[0], labels[1]
    per_px = (v2 - v1) / Fraction(str(round(y1 - y2, 1)))
    heights = [
        Fraction(h)
        for h in re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="([\d.]+)" fill="#b5b5b5"', svg)
    ]
    cats = re.findall(r'<text x="[\d.]+" y="[\d.]+" text-anchor="middle">([^<]+)</text>', svg)
    return {c: round(h * per_px) for c, h in zip(cats, heights, strict=True)}


def read_dots(svg: str) -> list[int]:
    """Every dot in a dot plot, as the value of the tick it sits over."""
    ticks = {
        float(x): value(v)
        for x, v in re.findall(r'<text x="([\d.]+)" y="[\d.]+" text-anchor="middle">([\d,]+)</text>', svg)
    }
    return sorted(int(ticks[float(cx)]) for cx in re.findall(r'<circle cx="([\d.]+)"', svg))


def read_boxes(svg: str) -> list[tuple]:
    """(min, Q1, median, Q3, max) for each box plot, read off the drawing with the tick labels as the scale."""
    ticks = [
        (float(x), value(v))
        for x, v in re.findall(r'<text x="([\d.]+)" y="[\d.]+" text-anchor="middle">([\d,]+)</text>', svg)
    ]
    (x1, v1), (x2, v2) = ticks[0], ticks[1]

    def val(x) -> Fraction:
        return v1 + (Fraction(str(x)) - Fraction(str(x1))) * (v2 - v1) / (Fraction(str(x2)) - Fraction(str(x1)))

    def r(x) -> int:
        return round(val(float(x)))

    boxes = re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="30"', svg)
    medians = re.findall(
        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="[\d.]+" y2="[\d.]+" stroke="black" stroke-width="2"/>', svg
    )
    caps = re.findall(
        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="[\d.]+" y2="([\d.]+)" stroke="black" stroke-width="1.5"/>', svg
    )
    out = []
    for (bx, by, bw), (mx, _) in zip(boxes, medians, strict=True):
        yc = float(by) + 15
        ends = sorted(
            float(x) for x, ya, yb in caps if abs(float(ya) - (yc - 9)) < 0.2 and abs(float(yb) - (yc + 9)) < 0.2
        )
        out.append((r(ends[0]), r(bx), r(mx), r(float(bx) + float(bw)), r(ends[-1])))
    return out


def table_rows(passage: str) -> list[list[str]]:
    rows = [r for r in passage.split("\n") if r.startswith("|") and not re.fullmatch(r"\|[-| ]+\|", r)]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows[1:]]


def data_from_table(passage: str) -> tuple[list[int], list[int]]:
    rows = table_rows(passage)
    return [int(value(r[0])) for r in rows], [int(value(r[1])) for r in rows]


def from_list(stem: str, after: str) -> list[int]:
    m = re.search(after + r" ((?:\d+, )+\d+)", stem, re.I)
    return [int(x) for x in m.group(1).split(", ")]


def pmedian(xs) -> Fraction:
    return P.median(xs)


def pmean(xs) -> Fraction:
    return Fraction(sum(xs), len(xs))


def onevar_expected(item):
    stem, passage, fig = item.stem, item.passage, item.figure
    fam = item.family
    if fam == "read_charts":
        if fig and 'fill="#b5b5b5"' in fig:
            bars = {k.lower(): v for k, v in read_bars(fig).items()}
            if m := re.search(r"How many more students chose (\w+) than (\w+)\?", stem):
                return bars[m.group(1)] - bars[m.group(2)]
            if m := re.search(r"How many students chose (\w+) or (\w+)\?", stem):
                return bars[m.group(1)] + bars[m.group(2)]
            return bars[re.search(r"How many students chose (\w+)\?", stem).group(1)]
        if fig:
            dots = read_dots(fig)
            if m := re.search(r"exactly (\d+)", stem):
                return dots.count(int(m.group(1)))
            v = int(re.search(r"more than (\d+)", stem).group(1))
            return sum(d > v for d in dots)
        if "people at a park" in stem:
            cut = int(re.search(r"at least (\d+)", stem).group(1))
            return sum(int(r[1]) for r in table_rows(passage) if int(r[0].split()[0]) >= cut)
        values_, freqs = data_from_table(passage)
        if "total number of pets" in stem:
            return sum(v * f for v, f in zip(values_, freqs, strict=True))
        present = [v for v, f in zip(values_, freqs, strict=True) if f]
        return max(present) if "maximum" in stem else min(present)
    if fam == "center_measures":
        if fig:
            bars = list(read_bars(fig).values())
            return pmean(bars)
        if "Group A frequency" in passage:
            rows = table_rows(passage)
            a = P.expand([int(r[0]) for r in rows], [int(r[1]) for r in rows])
            b = P.expand([int(r[0]) for r in rows], [int(r[2]) for r in rows])
            assert [int(r[0]) for r in rows] == sorted({int(r[0]) for r in rows})  # values listed once, in order
            return abs(pmedian(a) - pmedian(b))
        if passage:
            data = P.expand(*data_from_table(passage))
            return pmean(data) if "mean" in stem else pmedian(data)
        xs = from_list(stem, r"(?:data set|numbers)")
        return pmean(xs) if "mean of the numbers" in stem else pmedian(xs)
    if fam == "box_grouped":
        if fig:
            boxes = read_boxes(fig)
            if len(boxes) == 1:
                return boxes[0][2]
            (a, b) = boxes
            return abs((a[4] - a[0]) - (b[4] - b[0]))
        rows = table_rows(passage)
        lows, freqs = [int(r[0].split()[0]) for r in rows], [int(r[1]) for r in rows]
        ends = lows if "smallest possible" in stem else [x + 9 for x in lows]
        return Fraction(sum(e * f for e, f in zip(ends, freqs, strict=True)), sum(freqs))
    if fam == "compare_sets":
        if "How much greater is the mean of data set A" in stem:
            a, b = (
                from_list(stem, "data set A consists of the values"),
                from_list(stem, "data set B consists of the values"),
            )
            return pmean(a) - pmean(b)
        xs = from_list(stem, "consists of the values")
        return pmean(xs) - pmedian(xs)
    n = nums(stem)
    if "Four of the numbers" in stem or "of the numbers are" in stem:
        known = [
            int(x)
            for x in re.search(r"numbers are ([\d, and]+)\.", stem)
            .group(1)
            .replace("and", "")
            .replace(",", " ")
            .split()
        ]
        return n[0] * n[1] - sum(known)
    if "List A consists" in stem:
        a = [
            int(x)
            for x in re.search(r"List A consists of the numbers ([\d, and]+)\.", stem)
            .group(1)
            .replace("and", "")
            .replace(",", " ")
            .split()
        ]
        b = [int(x) for x in re.search(r"List B consists of the numbers ([\d, ]+), and x", stem).group(1).split(", ")]
        return 4 * pmean(a) - sum(b)
    if "listed from least to greatest" in stem:
        return Fraction(sum(n[:4]), 4)
    if "next test" in stem:
        m, k, target = n[0], n[1], n[2]
        return (k + 1) * target - k * m
    if "highest score is removed" in stem:
        k, a, _, b = n[:4]
        return k * a - (k - 1) * b
    if "group of" in stem:
        n1, m1, n2, m2 = n[:4]
        return (n1 * m1 + n2 * m2) / (n1 + n2)
    N, M, n1, m1 = n[:4]
    return (N * M - n1 * m1) / (N - n1)


def test_one_variable_numbers_re_solve_from_the_chart_or_table():
    for fam in ("read_charts", "center_measures", "box_grouped", "compare_sets", "mean_totals"):
        for fmt in ("mcq", "spr"):
            for item in items(fam, 100, fmt):
                if not item.key_text and "could be the median" not in item.stem:
                    check_numeric(item, onevar_expected(item))


def test_could_be_median_choices_only_the_key_is_in_the_middle_row():
    for item in items("box_grouped", 150):
        if "could be the median" not in item.stem:
            continue
        rows = table_rows(item.passage)
        lows, freqs = [int(r[0].split()[0]) for r in rows], [int(r[1]) for r in rows]
        k = sum(freqs) // 2 + 1
        g = next(i for i in range(len(freqs)) if sum(freqs[: i + 1]) >= k)
        for letter, text in item.choices.items():
            assert (lows[g] <= value(text) <= lows[g] + 9) == (letter == item.key), (item.stem, item.choices)


def test_one_variable_word_answers_are_right():
    for item in items("center_measures", 120):
        if not item.key_text:
            continue
        xs = from_list(item.stem, "(?:data set|values)")
        mode = max(set(xs), key=xs.count)
        if "orders" in item.stem:
            m = {"mean": pmean(xs), "median": pmedian(xs), "mode": Fraction(mode)}
            assert item.key_text == " < ".join(sorted(m, key=m.get))
        else:
            X = int(re.search(r"NOT equal to (\d+)", item.stem).group(1))
            m = {
                "The mean": pmean(xs),
                "The median": pmedian(xs),
                "The mode": Fraction(mode),
                "The range": Fraction(xs[-1] - xs[0]),
            }
            assert [k for k, v in m.items() if v != X] == [item.key_text]
    for item in items("box_grouped", 120):
        if item.key_text:
            a, b = read_boxes(item.figure)
            facts = {
                "median": (a[2], b[2]),
                "range": (a[4] - a[0], b[4] - b[0]),
                "interquartile range": (a[3] - a[1], b[3] - b[1]),
            }
            for text in item.choices.values():
                m = re.match(r"The (median|range|interquartile range|mean) of class (\w)'s data is greater", text)
                name, who = m.groups()
                true = name != "mean" and (facts[name][0] > facts[name][1]) == (who == "A")
                assert true == (text == item.key_text), (text, facts)
    for item in items("data_change", 120):
        s = item.stem
        if s.startswith("A data set consists") and "is added" in s:
            xs, v = from_list(s, "values"), int(re.search(r"The value (\d+) is added", s).group(1))
            assert ("greater" in item.key_text) == (pmean(xs + [v]) > pmean(xs)) and "mean of the new" in item.key_text
        elif "recorded by mistake" in s:
            xs = from_list(s, "values")
            wrong_v, right = (
                int(x)
                for x in re.search(r"The value (\d+) was recorded by mistake; the correct value is (\d+)", s).groups()
            )
            fixed = sorted([right] + [x for x in xs if x != wrong_v])
            assert pmean(fixed) > pmean(xs) and pmedian(fixed) == pmedian(xs)
            assert item.key_text == "The mean increases, and the median stays the same."
        elif "Removing which" in s:
            xs = from_list(s, "values")
            far = max(xs, key=lambda x: abs(x - pmean(xs)))
            assert item.key_text == str(far)
        elif "dot plot" in s:
            vals = read_dots(item.figure)
            add = int(re.search(r"volunteered (\d+) hours, is added", s).group(1))
            new = vals + [add]
            down = "decreases" in s
            one = pmean(new) < pmean(vals) if down else pmean(new) > pmean(vals)
            two = pmedian(new) < pmedian(vals) if down else pmedian(new) > pmedian(vals)
            assert item.key_text == P._roman((one, two))
        elif "Each of the 3 values" in s:
            xs = from_list(s, "values")
            d = int(re.search(r"decreased by (\d+)", s).group(1))
            new = [x - d for x in xs[:3]] + [xs[3]] + [x + d for x in xs[4:]]
            truth = {
                "The median changes.": pmedian(new) != pmedian(xs),
                "The range increases.": new[-1] - new[0] > xs[-1] - xs[0],
                "The mean changes.": pmean(new) != pmean(xs),
                "The mean stays the same.": pmean(new) == pmean(xs),
                "The standard deviation increases.": statistics.pstdev(new) > statistics.pstdev(xs),
            }
            one, two = re.search(r"I\. (.+?) II\. (.+)$", s).groups()
            assert item.key_text == P._roman((truth[one], truth[two]))
    for item in items("compare_sets", 120):
        s = item.stem
        if not item.key_text:
            continue
        if "dot plots" in s:
            a, b = (read_dots(x) for x in svgs(item.figure))
            sa, sb = statistics.pstdev(a), statistics.pstdev(b)
            want = "equal" if abs(sa - sb) < 1e-9 else ("data set A is greater" if sa > sb else "data set B is greater")
            assert want in item.key_text, (item.key_text, sa, sb)
        elif "mean greater than the median" in s:
            for text in item.choices.values():
                xs = [int(x) for x in text.split(", ")]
                assert (pmean(xs) > pmedian(xs)) == (text == item.key_text)
        elif "where k is a positive integer" in s:
            rows = table_rows(item.passage)
            vals_ = [int(r[0]) for r in rows]
            coefs = [int(r[1][:-1] or 1) for r in rows]
            for k in (1, 3):
                data = P.expand(vals_, [c * k for c in coefs])
                mn, md = pmean(data), pmedian(data)
                want = "equal" if mn == md else "greater" if mn > md else "less"
                assert want in item.key_text
        elif "test scores of two classes" in s:
            rows = table_rows(item.passage)
            sd = {r[0]: int(r[2]) for r in rows}
            assert item.key_text.startswith(f"The scores in class {max(sd, key=sd.get)} are more spread out")
        else:
            a = from_list(s, "Data set A consists of the values")
            if "one more value" in s:
                b = a + [int(re.search(r"one more value, (\d+)", s).group(1))]
            else:
                b = from_list(s, "Data set B consists of the values")
            want = "greater" if pmean(a) > pmean(b) else "less" if pmean(a) < pmean(b) else "equal"
            assert want in item.key_text, (item.stem, item.key_text)


def test_charts_put_every_value_on_a_gridline_or_tick():
    assert read_bars(P.bar_svg(["A", "B", "C"], [4, 10, 7], "Letter", "Count")) == {"A": 4, "B": 10, "C": 7}
    assert read_dots(P.dot_svg([1, 1, 2, 4, 4, 4], 0, 5, "Value")) == [1, 1, 2, 4, 4, 4]
    assert read_boxes(P.box_svg([("A", (2, 6, 8, 12, 18)), ("B", (4, 8, 10, 14, 16))], 0, 20, 2, "Value")) == [
        (2, 6, 8, 12, 18),
        (4, 8, 10, 14, 16),
    ]
    with pytest.raises(AssertionError):
        P.box_svg([("", (3, 6, 8, 12, 18))], 0, 20, 2, "Value")  # 3 is not on a tick


# --- Skill 4: Two-variable data. Every chart is read back from the drawing (pixels and tick labels), and every answer
# is re-derived from what a student sees: the plotted points, the line or curve drawn, and the numbers in the question.


def kinds(family: str, inner, n: int = 25):
    """(variant, item) for every variant of a family at every level, n seeds each, in the formats it allows."""
    for level, options in P.VARIANTS[family].items():
        for kind, _, p_grid in options:
            for seed in range(n):
                rng = random.Random(1000 + seed)
                fmt = "spr" if p_grid and seed % 3 == 0 else "mcq"
                args = (rng, level, fmt, kind) if inner.__code__.co_argcount == 4 else (rng, level, kind)
                item = P.retry(inner, *args)
                item.build_choices(rng, {})
                yield kind, item


def _lin_map(pairs):
    (p1, v1), (p2, v2) = pairs[0], pairs[-1]
    return lambda p: float(v1) + (float(p) - p1) * (float(v2) - float(v1)) / (p2 - p1)


def read_xy(svg: str):
    """(points, lines, polylines, step_y) of an xy_svg drawing, in data units, using its tick labels as the scale."""
    xt = [
        (float(x), value(v))
        for x, v in re.findall(r'<text x="([\d.]+)" y="[\d.]+" text-anchor="middle">([^<]+)</text>', svg)
    ]
    yt = [
        (float(y) - 4, value(v))
        for y, v in re.findall(r'<text x="[\d.]+" y="([\d.]+)" text-anchor="end">([^<]+)</text>', svg)
    ]
    fx, fy = _lin_map(xt), _lin_map(yt)
    pts = [(fx(cx), fy(cy)) for cx, cy in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg)]
    lines = []
    for x1, y1, x2, y2 in re.findall(
        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="black" stroke-width="2.2"', svg
    ):
        a, b = (fx(x1), fy(y1)), (fx(x2), fy(y2))
        m = (b[1] - a[1]) / (b[0] - a[0])
        lines.append((m, a[1] - m * a[0]))
    polys = [
        [(fx(a), fy(b)) for a, b in (p.split(",") for p in pts_.split())]
        for pts_ in re.findall(r'<polyline points="([^"]+)" fill="none" stroke="black" stroke-width="2.2"', svg)
    ]
    rows = sorted(
        {
            float(a)
            for a, b in re.findall(r'<line x1="[\d.]+" y1="([\d.]+)" x2="[\d.]+" y2="([\d.]+)" stroke="#cfcfcf"', svg)
            if a == b
        }
    )
    # one gridline, numbered or not: the value between two numbered gridlines over the gridlines between them
    (p1, v1), (p2, v2) = yt[0], yt[1]
    between = sum(1 for r in rows if min(p1, p2) - 0.5 < r <= max(p1, p2) - 0.5)
    step_y = abs(float(v2 - v1)) / between
    return pts, lines, polys, step_y


def read_plane(svg: str):
    """Points of a meza_math.graph_svg xy-plane (unit grid), from the axes' position and the grid spacing."""
    vx = sorted(
        {
            float(a)
            for a, b in re.findall(r'<line x1="([\d.]+)" y1="[\d.]+" x2="([\d.]+)" y2="[\d.]+" stroke="#cfcfcf"', svg)
            if a == b
        }
    )
    ax = re.findall(
        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="black" stroke-width="1.5"/>', svg
    )
    y0 = next(float(y1) for x1, y1, x2, y2 in ax if y1 == y2)
    x0 = next(float(x1) for x1, y1, x2, y2 in ax if x1 == x2)
    hy = sorted(
        {
            float(a)
            for a, b in re.findall(r'<line x1="[\d.]+" y1="([\d.]+)" x2="[\d.]+" y2="([\d.]+)" stroke="#cfcfcf"', svg)
            if a == b
        }
    )
    ux, uy = vx[1] - vx[0], hy[1] - hy[0]
    return [
        ((float(cx) - x0) / ux, (y0 - float(cy)) / uy)
        for cx, cy in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg)
    ]


def ls(pts):
    n = len(pts)
    sx, sy = sum(x for x, _ in pts), sum(y for _, y in pts)
    sxx, sxy = sum(x * x for x, _ in pts), sum(x * y for x, y in pts)
    m = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    return m, (sy - m * sx) / n


def parse_line(text: str):
    """'y = −1.5x + 22' -> (-1.5, 22)."""
    t = text.replace(mm.MINUS, "-").replace(" ", "").replace(",", "")
    m = re.fullmatch(r"y=(-?[\d.]*)x([+-][\d.]+)?", t)
    s = m.group(1)
    slope = float(s + "1" if s in ("", "-") else s)
    return slope, float(m.group(2) or 0)


def sse(pts, f) -> float:
    return sum((y - f(x)) ** 2 for x, y in pts)


def test_drawn_line_of_best_fit_is_the_least_squares_line_of_the_drawn_points():
    for fam, inner in (("fit_predict", P._fit_predict), ("fit_slope", P._fit_slope), ("model_change", P._model_change)):
        for kind, item in kinds(fam, inner, 12):
            if kind.startswith("curve") or 'stroke-width="2.2"' not in item.figure:
                continue
            pts, lines, _, step = read_xy(item.figure)
            (m, b), (lm, lb) = lines[0], ls(pts)
            span = max(x for x, _ in pts) - min(x for x, _ in pts)
            assert (
                abs(m - lm) * span < 0.05 * step and abs((m * pts[0][0] + b) - (lm * pts[0][0] + lb)) < 0.05 * step
            ), (
                fam,
                kind,
                (m, b),
                (lm, lb),
            )


MONTH_DAYS = {"March": 31, "April": 30, "May": 31, "June": 30, "July": 31, "August": 31, "September": 30, "October": 31}
MONTH_ORDER = list(MONTH_DAYS) + ["November"]


def days_between(m0: str, d0: int, m1: str, d1: int) -> int:
    """Days from (m0, d0) to (m1, d1), counting real month lengths (same year)."""
    days = 0
    i = MONTH_ORDER.index(m0)
    while MONTH_ORDER[i] != m1:
        days += MONTH_DAYS[MONTH_ORDER[i]]
        i += 1
    return days + d1 - d0


def line_graph_points(svg: str) -> dict[float, float]:
    pts, _, _, step = read_xy(svg)
    return {round(x): round(y / (step / 2)) * (step / 2) for x, y in pts}  # line graphs: whole-number x-values


def test_line_graph_questions_re_solve_from_the_drawing():
    for kind, item in kinds("read_xy", P._read_xy, 25):
        stem = item.stem
        if kind == "match":
            continue
        g = line_graph_points(item.figure)
        if kind == "running":
            xs = sorted(g)
            rate = {(xs[i], xs[i + 1]): (g[xs[i + 1]] - g[xs[i]]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)}
            top = max(rate.values())

            def true(s, rate=rate, top=top):
                if m := re.search(r"From day (\d+) to day (\d+), .* at a rate of ([\d.]+) ", s):
                    return abs(rate[(float(m.group(1)), float(m.group(2)))] - float(m.group(3))) < 1e-9
                if m := re.search(r"at the greatest rate from day (\d+) to day (\d+)", s):
                    return rate[(float(m.group(1)), float(m.group(2)))] == top
                m = re.search(r"From day (\d+) to day (\d+), (no |Dana did not)", s)
                return rate[(float(m.group(1)), float(m.group(2)))] == 0

            assert [k for k, v in item.choices.items() if true(v)] == [item.key], (stem, item.choices)
            continue
        if kind == "max":
            best = (max if "greatest" in stem else min)(g, key=g.get)
            assert item.key_text == str(int(best)), (stem, g, item.key_text)
            continue
        if kind == "change":
            xs = sorted(g)
            ups = {f"From {int(xs[i])} to {int(xs[i + 1])}": g[xs[i + 1]] - g[xs[i]] for i in range(len(xs) - 1)}
            assert item.key_text == max(ups, key=ups.get), (stem, ups)
            continue
        if kind in ("read", "diff", "avg"):
            yrs = [float(y) for y in re.findall(r"\b(20\d\d)\b", stem.split(".", 1)[1])]
            if kind == "read":
                want = g[yrs[0]]
            elif kind == "diff":
                want = g[yrs[0]] - g[yrs[1]]
            else:
                vals = [g[float(y)] for y in range(int(yrs[0]), int(yrs[1]) + 1)]
                want = sum(vals) / len(vals)
        elif kind == "rate":
            a, b = (float(v) for v in re.findall(r"x = (\d+)", stem))
            want = (g[b] - g[a]) / (b - a)
        elif kind == "running_rate":
            a, b = (float(v) for v in re.search(r"from day (\d+) to day (\d+)\?", stem).groups())
            want = (g[b] - g[a]) / (b - a)
        else:  # dates: x is the number of days after the start date in the first sentence
            start = re.search(r"x days after (\w+) (\d+)", stem).groups()

            def x_of(month, day, start=start):
                return days_between(start[0], int(start[1]), month, int(day))

            asked = re.findall(r"(?:on|from|to) ([A-Z]\w+) (\d+)\b", stem.split(".", 1)[1])
            if kind == "date_read":
                want = g[float(x_of(*asked[0]))]
            else:
                a, b = x_of(*asked[0]), x_of(*asked[1])
                want = (g[float(b)] - g[float(a)]) / (b - a)
        check_numeric(item, Fraction(want).limit_denominator(1000))


def test_matching_graph_follows_the_story():
    for _, item in kinds("read_xy", P._read_xy, 30):
        if "Graph A" not in item.choices.get("A", ""):
            continue
        panel = re.findall(r"<svg x=.*?</svg>", item.figure)
        shapes = []
        for p in panel:
            xy = [tuple(map(float, q.split(","))) for q in re.search(r'<polyline points="([^"]+)"', p).group(1).split()]
            shapes.append(
                [(-(b[1] - a[1]) / (b[0] - a[0])) for a, b in zip(xy, xy[1:], strict=False)]
            )  # slopes, upward positive
        good = []
        for s in shapes:
            ok = len(s) == 3 and s[1] == 0
            if "pool" in item.stem:
                ok = ok and 0 < s[0] < s[2]
            elif "library" in item.stem:
                ok = ok and s[0] > 0 and abs(s[2] + s[0]) < 1e-6
            else:  # battery: charged, unused, drained
                ok = ok and s[0] > 0 > s[2]
            good.append(ok)
        assert good.count(True) == 1 and "ABCD"[good.index(True)] == item.key, (item.stem, shapes)


def prediction_x(stem: str) -> float:
    """The x-value in 'predicted ... for a car that is 6 years old?' (the number after 'predicted')."""
    tail = stem.rsplit("predicted", 1)[1]
    return float(re.findall(r"(\d+(?:\.\d+)?)", tail)[0])


def snap(v, step):
    """A reading from the drawing, snapped to the nearest half gridline (the generator places points no finer)."""
    return Fraction(round(v / (step / 2)) * (step / 2)).limit_denominator(100)


def side_of(stem: str):
    """('less' or 'greater', S) from 'x-values less than S', or None."""
    m = re.search(r"x-values (less|greater) than ([\d,.]+)", stem)
    return (m.group(1), float(value(m.group(2)))) if m else None


def test_predictions_residuals_and_counts_re_solve_from_the_drawing():
    for kind, item in kinds("fit_predict", P._fit_predict, 25):
        stem = item.stem
        pts, lines, polys, step = read_xy(item.figure)
        if kind in ("curve", "curve_gap"):
            curve = polys[0]

            def at(x, curve=curve):
                return min(curve, key=lambda q: abs(q[0] - x))[1]

            if kind == "curve":
                check_numeric(item, snap(at(prediction_x(stem)), step))
            else:
                x = float(re.search(r"data point at x = ([\d.]+)", stem).group(1))
                ((px, py),) = [p for p in pts if abs(p[0] - x) < 1e-6]
                gap = snap(py, step) - snap(at(x), step)
                assert ("greater" in stem.split("how much")[1].split()[0]) == (gap > 0), stem
                check_numeric(item, abs(gap))
            continue
        m, b = lines[0] if lines else ls(pts)
        if kind in ("clean", "between", "trend"):
            x = prediction_x(stem)
            want = Fraction(m * x + b).limit_denominator(100)
            if kind == "clean":
                want = snap(float(want), step)
            check_numeric(item, want)
        elif kind == "residual":
            x = float(re.search(r"For the \w+ \D*?(\d+(?:\.\d+)?)", stem).group(1))
            ((px, py),) = [p for p in pts if abs(p[0] - x) < 1e-6]
            gap = snap(py, step) - snap(m * px + b, step)
            assert ("greater" in stem.split("how much")[1].split()[0]) == (gap > 0), stem
            check_numeric(item, abs(gap))
        elif kind == "described":  # two conditions, and the line's equation is given in the question
            word, split = side_of(stem)
            em, eb = parse_line(re.search(r"equation (y = .+?)\. [A-Z]", stem).group(1))
            sub = [p for p in pts if (p[0] < split if word == "less" else p[0] > split)]
            px, py = max(sub, key=lambda p: p[1])
            assert max(pts, key=lambda p: p[1]) not in sub  # the highest point overall is the trap, not the answer
            check_numeric(
                item,
                Fraction(
                    snap(py, step) - Fraction(str(em)) * Fraction(px).limit_denominator(100) - Fraction(str(eb))
                ).limit_denominator(100),
            )
        else:
            cond = side_of(stem)
            if cond:
                pts = [p for p in pts if (p[0] < cond[1] if cond[0] == "less" else p[0] > cond[1])]
            res = [y - (m * x + b) for x, y in pts]
            assert all(abs(r) > step / 4 or abs(r) < 0.02 * step for r in res), res
            above = sum(r > step / 4 for r in res)
            below = sum(r < -step / 4 for r in res)
            check_numeric(item, above if stem.split("for which the ")[1].startswith("actual") else below)


SLOPE_UNITS = [  # (question pattern, answer from |slope| and the number in the question)
    (r"in dollars, in the price of a car for each additional (\d+) years", lambda m, k: m * k * 1000),
    (r"in degrees Fahrenheit, .* for each additional ([\d,]+) feet", lambda m, k: m * k / 1000),
    (r"in dollars, in the store's sales for each additional \$([\d,]+) spent", lambda m, k: m * k),
    (r"in points, .* each additional (\d+) minutes", lambda m, k: m * k / 60),
    (r"for each additional (\d+) ", lambda m, k: m * k),
]


def test_slope_questions_re_solve_from_the_drawing():
    for kind, item in kinds("fit_slope", P._fit_slope, 25):
        stem = item.stem
        if kind in ("meaning", "several"):
            m, b = parse_line(re.search(r"equation (y = .+?)\. [A-Z]", stem).group(1))
            am = Fraction(str(abs(m)))
            if kind == "meaning":
                verb = "increases" if m > 0 else "decreases"
                amount = f"${float(am) * 1000:,.0f}" if "$" in item.key_text else mm.dec(am) + " "
                assert re.search(rf"^For each additional [a-z].* {verb} by about {re.escape(amount)}", item.key_text), (
                    stem,
                    item.key_text,
                )
            else:
                pat, rule = next((p, r) for p, r in SLOPE_UNITS if re.search(p, stem))
                k = value(re.search(pat, stem).group(1))
                check_numeric(item, rule(am, k))
            continue
        pts, lines, _, _ = read_xy(item.figure)
        m = lines[0][0] if lines else ls(pts)[0]
        if kind == "assoc":
            assert item.key_text.endswith("tends to increase." if m > 0 else "tends to decrease."), item.key_text
            assert item.key_text.startswith("As " + item.key_text.split(" increases")[0][3:]), item.key_text
            continue
        choices = {k: float(value(v)) for k, v in item.choices.items()}
        assert min(choices, key=lambda k: abs(choices[k] - m)) == item.key, (stem, item.choices, m)


def test_best_model_is_the_choice_that_fits_the_drawn_data_best():
    for kind, item in kinds("best_model", P._best_model, 25):
        if kind == "graph_fit":
            panels = re.findall(r"<svg x=.*?</svg>", item.figure)
            errs = []
            for p in panels:
                pts = [(float(a), float(b)) for a, b in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', p)]
                x1, y1, x2, y2 = map(
                    float,
                    re.search(
                        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="black" '
                        r'stroke-width="2.2"',
                        p,
                    ).groups(),
                )
                k = (y2 - y1) / (x2 - x1)
                errs.append(sse(pts, lambda x, k=k, x1=x1, y1=y1: y1 + k * (x - x1)))
            assert "ABCD"[errs.index(min(errs))] == item.key, errs
            continue
        if kind == "const":
            pts, lines, _, _ = read_xy(item.figure)
            choices = {k: float(value(v)) for k, v in item.choices.items()}
            assert min(choices, key=lambda k: abs(choices[k] - lines[0][1])) == item.key
            continue
        pts = read_plane(item.figure) if kind in ("signs", "quad") else read_xy(item.figure)[0]

        def model(text):
            t = text.replace(mm.MINUS, "-").replace(" ", "")
            if m := re.fullmatch(r"y=([\d.]+)\(([\d.]+)\)\^x", t):
                a, b = float(m.group(1)), float(m.group(2))
                return lambda x: a * b**x
            if m := re.fullmatch(r"y=(-?)x²([+-]\d+)x([+-]\d+)", t):
                a, b, c = (-1 if m.group(1) else 1), float(m.group(2)), float(m.group(3))
                return lambda x: a * x * x + b * x + c
            if m := re.fullmatch(r"y=([\d.]+)([+-])([\d.]+)x", t):
                a, s, c = float(m.group(1)), m.group(2), float(m.group(3))
                return lambda x: a + (c if s == "+" else -c) * x
            mm_, bb = parse_line(text)
            return lambda x: mm_ * x + bb

        errs = {k: sse(pts, model(v)) for k, v in item.choices.items()}
        assert min(errs, key=errs.get) == item.key, (kind, item.choices, errs)


def linear_table(t: str) -> bool:
    rows = [r.strip("|").split("|") for r in t.splitlines()[2:]]
    xy = [(value(a.strip()), value(b.strip())) for a, b in rows]
    rates = {(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(xy, xy[1:], strict=False)}
    return len(rates) == 1


def test_linear_or_exponential_answers_are_right():
    for kind, item in kinds("lin_vs_exp", P._lin_vs_exp, 25):
        stem, key = item.stem, item.key_text
        if kind == "table":
            assert [k for k, v in item.choices.items() if not linear_table(v)] == [item.key]
        elif kind == "cross":
            P_, d = (value(v) for v in re.search(r"f\(x\) = ([\d,]+) \+ ([\d,]+)x", stem).groups())
            a, b = (value(v) for v in re.search(r"g\(x\) = ([\d,]+)\(([\d.]+)\)\^x", stem).groups())
            check_numeric(item, next(x for x in range(100) if a * b**x > P_ + d * x))
        elif kind == "compare":
            PA, p, d = (
                value(v)
                for v in re.search(
                    r"town A was ([\d,]+) in 2020 and increases by (\d+)% .* increases by ([\d,]+) people", stem
                ).groups()
            )
            incs, pop = [], PA
            for _ in range(200):
                incs.append(pop * p / 100)
                pop += incs[-1]
            truth = {
                "Each year, town A's": all(i > d for i in incs),
                "At first, town B's": incs[0] < d and incs[-1] > d,
                "Each year, both": all(i == d for i in incs),
                "Each year, town B's": all(i < d for i in incs),
                "Town A's population increases by": len(set(incs)) == 1,
            }
            got = [k for k, v in item.choices.items() if next(t for s, t in truth.items() if v.startswith(s))]
            assert got == [item.key], (stem, item.choices)
        elif kind == "graph":
            pts = read_xy(item.figure)[0]
            up = pts[-1][1] > pts[0][1]
            diffs = [round(b[1] - a[1], 2) for a, b in zip(pts, pts[1:], strict=False)]
            exp_ = max(diffs) - min(diffs) > 0.05
            assert key == f"{'Increasing' if up else 'Decreasing'} {'exponential' if exp_ else 'linear'}", (pts, key)
        else:
            down = re.search(r"drained|decreases|burns|cut down|discounts", stem) and kind != "pct_x"
            exp_ = kind == "story_pct"
            assert key == f"{'Decreasing' if down else 'Increasing'} {'exponential' if exp_ else 'linear'}", (stem, key)


def test_changes_to_the_data_move_the_line_as_the_key_says():
    for kind, item in kinds("model_change", P._model_change, 25):
        stem = item.stem
        pts, lines, _, step = read_xy(item.figure)
        m0, b0 = parse_line(re.search(r"equation (y = .+?)\. [A-Z]", stem).group(1))
        if kind == "scale":
            k, add = (int(v) for v in re.search(r"multiplied by (\d+), and then (\d+) is added", stem).groups())
            assert parse_line(item.key_text) == pytest.approx((k * m0, k * b0 + add))
            continue
        pt = tuple(float(value(v)) for v in re.search(r"\((\d[\d,.]*), (\d[\d,.]*)\)", stem).groups())
        if "removed" in stem:
            near = min(pts, key=lambda p: (p[0] - pt[0]) ** 2 + (p[1] - pt[1]) ** 2)
            new = [p for p in pts if p is not near]
        else:
            new = pts + [pt]
        m1, b1 = ls(new)
        if kind in ("on_line", "above"):
            assert abs(m1 - m0) < 0.01 * abs(m0) + 0.01, (m0, m1)
            moved = "up" if b1 - b0 > 0.05 * step else "down" if b0 - b1 > 0.05 * step else "same"
            assert {"up": "moves up", "down": "moves down", "same": "stays the same"}[moved] in item.key_text
        elif kind in ("add", "remove"):
            st = re.search(r"I\. (.+?) II\. (.+)$", stem).groups()
            truth = []
            truth.append((m1 > m0) == ("greater" in st[0]))
            if at := re.match(r"At x = ([\d,.]+), the new line", st[1]):
                x = float(value(at.group(1)))
                truth.append((m1 * x + b1 > m0 * x + b0) == ("greater" in st[1]))
            else:
                truth.append((b1 > b0) == ("greater" in st[1]))
            assert item.key_text == P._roman(tuple(truth)), (stem, (m0, b0), (m1, b1))
        else:
            mk, bk = parse_line(item.key_text)
            assert (mk > m0) == (m1 > m0) and (bk > b0) == (b1 > b0), (stem, item.key_text, (m1, b1))
            for text, _ in item.mistakes:
                mw, bw = parse_line(text)
                assert (mw > m0) != (m1 > m0) or (bw > b0) != (b1 > b0) or (mw, bw) == (m0, b0)


def clock(text: str) -> int:
    """'9:20 a.m.' -> minutes after midnight."""
    h, mi, ap = re.fullmatch(r"(\d+):(\d+) ([ap])\.m\.", text).groups()
    return (int(h) % 12 + (12 if ap == "p" else 0)) * 60 + int(mi)


def test_doubling_re_solves_from_the_story():
    for kind, item in kinds("doubling", P._doubling, 40):
        stem = item.stem
        if kind == "forward" and "in 2000" in stem:
            s, per, yrs = (
                value(v)
                for v in re.search(r"was ([\d,]+) in 2000\. .* every (\d+) years.* be (\d+) years", stem).groups()
            )
            want = s * 2 ** int(yrs / per)
        elif kind == "time":
            s, per, unit, f = re.search(
                r"puts ([\d,]+) bacteria .* every (\d+) minutes\. What is the number of (\w+) .* "
                r"have ([\d,]+) bacteria",
                stem,
            ).groups()
            k = (value(f) / value(s)).numerator.bit_length() - 1
            want = Fraction(k * int(per), 60 if unit == "hours" else 1)
        elif m := re.search(r"At the start, .* is ([\d,]+)\. What will .* be after (\d+) \w+\?", stem):
            want = value(m.group(1)) * 2 ** int(m.group(2))
        elif m := re.search(r"After (\d+) \w+, .* is ([\d,]+)\.", stem):
            want = value(m.group(2)) / 2 ** int(m.group(1))
        elif m := re.search(
            r"at (\d+:\d+ [ap]\.m\.), and the number of bacteria doubles every (\d+) minutes\. At (\d+:\d+ [ap]\.m\.), "
            r"there were ([\d,]+)",
            stem,
        ):
            t0, per, t1, f = m.groups()
            want = value(f) / 2 ** ((clock(t1) - clock(t0)) // int(per))
        else:
            per, m1, d1, f, m0, d0 = re.search(
                r"every (\d+) days\. On (\w+) (\d+), .* was ([\d,]+)\. .* on (\w+) (\d+)\?", stem
            ).groups()
            want = value(f) / 2 ** (days_between(m0, int(d0), m1, int(d1)) // int(per))
        check_numeric(item, want)


def test_every_skill_4_question_that_names_a_chart_shows_one():
    for fam in P.TWO_FAMILIES:
        for item in items(fam, 30):
            if re.search(r"\b(scatterplot|graph|graphs)\b", item.stem):
                assert item.figure.startswith("<svg"), (fam, item.stem)


def test_date_questions_stay_inside_one_month():
    """Gabriel: students should not need to know how many days a month has."""
    months = "January|February|March|April|May|June|July|August|September|October|November|December"
    for fam, inner in (("read_xy", P._read_xy), ("doubling", P._doubling)):
        for kind, item in kinds(fam, inner, 40):
            named = set(re.findall(rf"\b({months}) \d+", item.stem))
            assert len(named) <= 1, (kind, item.stem)


# --- 5. probability and conditional probability: every answer re-solved from the table and the stem


def md_rows(passage: str) -> tuple[list[str], list[list[str]]]:
    """A Markdown table as (header, body rows), every cell as text ('' for a blank, 'x' for the unknown)."""
    lines = [ln.strip() for ln in passage.split("\n") if ln.strip().startswith("|")]
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in lines]
    return cells[0], cells[2:]


def two_way(passage: str):
    """Fill the blanks of a two-way table from whatever totals it shows. Returns (row labels, column labels,
    {(row, column): value}, the value of x or None). Values may be counts or proportions."""
    head, body = md_rows(passage)
    C = [h for h in head[1:] if h != "Total"]
    R = [r[0] for r in body if r[0] != "Total"]
    grid, x_at = {}, None
    for r in body:
        for h, v in zip(head[1:], r[1:], strict=True):
            key = ("T" if r[0] == "Total" else r[0], "T" if h == "Total" else h)
            grid[key] = None if v in ("", "x") else value(v)
            if v == "x":
                x_at = key
    rules = []  # (parts, total): the parts add up to the total
    if (R[0], "T") in grid:
        rules += [([(r, c) for c in C], (r, "T")) for r in R]
    if ("T", C[0]) in grid:
        rules += [([(r, c) for r in R], ("T", c)) for c in C]
    if ("T", "T") in grid:
        rules.append(([(r, c) for r in R for c in C], ("T", "T")))
    changed = True
    while changed:
        changed = False
        for parts, tot in rules:
            unknown = [p for p in [*parts, tot] if grid.get(p) is None]
            if len(unknown) == 1:
                u = unknown[0]
                known = sum(grid[p] for p in parts if p != u)
                grid[u] = known if u == tot else grid[tot] - known
                changed = True
    cells = {(r, c): grid[(r, c)] for r in R for c in C}
    return R, C, cells, (grid[x_at] if x_at else None)


def table_ctx(C: list[str]) -> dict:
    return next(ctx for ctx in [*P.PROB_TABLES, P.AGE_TABLE] if set(C) <= {c[0] for c in ctx["cols"]})


def phrase_sets(ctx: dict, R: list[str], C: list[str]) -> dict[str, frozenset]:
    """Every way the questions name a row, a column, or 'not' a column, as the set of cells it covers."""
    out: dict[str, frozenset] = {}
    for r in ctx["rows"]:
        if r[0] in R:
            for phrase in r[1:]:
                out.setdefault(phrase, frozenset((r[0], c) for c in C))
    for c in ctx["cols"]:
        if c[0] in C:
            for phrase in c[1:4]:
                out.setdefault(phrase, frozenset((r, c[0]) for r in R))
    for c in ctx["cols"]:
        if c[0] in C:
            out.setdefault(c[4], frozenset((r, k) for r in R for k in C if k != c[0]))
    return out


def cover(text: str, sets: dict[str, frozenset]) -> frozenset:
    """The cells a phrase covers: one phrase, 'A and B' (both), or 'A or B' (either)."""
    if text in sets:
        return sets[text]
    for p1, s1 in sets.items():
        for joint, op in ((" and ", frozenset.intersection), (" or ", frozenset.union)):
            if text.startswith(p1 + joint) and text[len(p1) + len(joint) :] in sets:
                return op(s1, sets[text[len(p1) + len(joint) :]])
    raise AssertionError(f"unknown phrase: {text}")


def check_prob(item, exact):
    exact = Fraction(exact)
    if item.fmt == "mcq" and item.choices and "%" not in "".join(item.choices.values()):
        for v in item.choices.values():  # probabilities stay between 0 and 1 and in simplest form
            assert 0 < value(v) <= 1, (item.stem, item.choices)
    check_numeric(item, exact)


def test_two_way_table_probabilities_re_solve():
    for kind, item in kinds("table_prob", P._table_prob, 30):
        R, C, cells, x = two_way(item.passage)
        if kind == "missing":
            check_numeric(item, x)
            continue
        ctx = table_ctx(C)
        sets = phrase_sets(ctx, R, C)
        text = re.search(rf"probability that the {re.escape(ctx['unit'])} (.+?)\?", item.stem).group(1)
        G = sum(cells.values())
        check_prob(item, sum(cells[k] for k in cover(text, sets)) / G)
        if kind == "either":  # the overlap is counted once, so it is not the row plus the column
            assert "or" in text


def test_conditional_probabilities_re_solve():
    for kind, item in kinds("cond_prob", P._cond_prob, 30):
        stem = item.stem
        if kind == "range":
            head, body = md_rows(item.passage)
            lows = [(int(re.match(r"\d+", r[0]).group()), int(r[1])) for r in body]
            a, b = (int(v) for v in re.findall(r"at least (\d+)", stem))
            check_prob(item, Fraction(sum(n for lo, n in lows if lo >= b), sum(n for lo, n in lows if lo >= a)))
            continue
        if kind == "story":
            r1, k1, r2, k2, s1, s2 = nums(stem)[:6]
            st = next(s for s in P.STORIES if s["thing"] in stem and s["act_pl"] in stem)
            l1, l2 = st["locs"]
            if m := re.search(r"If one of the [a-z]+ (on|in) (.+?) is selected", stem):
                second = l2.endswith(m.group(2))
                check_prob(item, Fraction(s2, r2 * k2) if second else Fraction(s1, r1 * k1))
            else:
                where = re.search(r"probability that it is (.+?)\?", stem).group(1)
                check_prob(item, Fraction(s2 if where == l2 else s1, s1 + s2))
            continue
        R, C, cells, _ = two_way(item.passage)
        ctx = table_ctx(C)
        sets = phrase_sets(ctx, R, C)
        u, us = re.escape(ctx["unit"]), re.escape(ctx["units"])
        if kind == "closest":
            col = re.search(r"number of people who (.+?) closest to (\d+/\d+)", stem)
            part = cover(col.group(1), sets)
            target = value(col.group(2)) * sum(cells[k] for k in part)
            gaps = {r: abs(cells[(r, c)] - target) for r, c in part}
            best = min(gaps, key=gaps.get)
            assert item.choices[item.key] == best and sorted(gaps.values())[1] > gaps[best], (stem, gaps)
            continue
        m = (
            re.search(
                rf"Given that an? {u} selected at random (.+?), what is the probability that the {u} (.+?)\?", stem
            )
            or re.search(
                rf"If one of the {us} (.+?) is selected at random, what is the probability that the {u} (.+?)\?", stem
            )
            or re.search(  # "Of the students who chose art, what fraction ..." and the percent versions
                rf"Of the {us} (.+?), (?:what fraction|which of the following is closest to the percent of them "
                r"that|p%) (.+?)[?.]",
                stem,
            )
        )
        given, asked = cover(m.group(1), sets), cover(m.group(2), sets)
        p = Fraction(sum(cells[k] for k in given & asked)) / sum(cells[k] for k in given)
        check_prob(item, 100 * p if kind == "pct" else p)


def test_working_backward_from_a_probability_re_solves():
    for kind, item in kinds("prob_backward", P._prob_backward, 30):
        stem = item.stem
        if kind == "times":
            n = nums(stem)
            check_numeric(item, n[0] * n[1])
        elif kind == "third":
            N, p1, p2 = nums(stem)[:3]
            check_numeric(item, N * (1 - p1 - p2))
        elif kind == "round":
            N, p = nums(stem)[:2]
            check_numeric(item, N * p)
        else:  # a missing cell from a "given that" probability: solve (top in x) = p × (bottom in x)
            head, body = md_rows(item.passage)
            C = head[1:]
            R = [r[0] for r in body]
            ctx = table_ctx(C)
            sets = phrase_sets(ctx, R, C)
            u, us = re.escape(ctx["unit"]), re.escape(ctx["units"])
            m = re.search(
                rf"If one of the {us} (.+?) is selected at random, the probability that the {u} (.+?) is (\d+/\d+)\.",
                stem,
            )
            given, asked, p = cover(m.group(1), sets), cover(m.group(2), sets), value(m.group(3))
            raw = {(r[0], h): v for r in body for h, v in zip(C, r[1:], strict=True)}

            (n0, n1), (d0, d1) = _in_x(given & asked, raw), _in_x(given, raw)
            x = (p * d0 - n0) / (n1 - p * d1)
            assert x.denominator == 1 and x > 0
            check_numeric(item, x)


def _in_x(cells, raw) -> tuple[Fraction, int]:
    """The sum of some table cells as (constant, coefficient of x)."""
    return (sum(value(raw[k]) for k in cells if raw[k] != "x"), sum(1 for k in cells if raw[k] == "x"))


def _kind_of(ctx_text: str) -> dict[str, tuple[dict, str]]:
    out = {}
    for col in P.COLLECTIONS:
        if col["unit"] in ctx_text:
            for k in col["kinds"]:
                for t in (col["it"], col["them"]):
                    out[t.format(k=k, one=P.SINGULAR.get(k, k), a=P.a_or_an(k))] = (col, k)
    return out


def _expr_value(text: str, n: int) -> Fraction:
    """A linear expression in n, or a fraction of two, at a given n: '(n + 2)/(3n + 5)'."""
    py = re.sub(r"(\d)n", r"\1*n", text.replace(mm.MINUS, "-"))
    return eval(py, {"__builtins__": {}}, {"n": Fraction(n)})  # noqa: S307 (our own generated text)


def test_probability_from_counts_re_solves():
    for kind, item in kinds("prob_counts", P._prob_counts, 30):
        stem = item.stem
        if kind == "rule":
            N = int(re.search(r"from 1 to (\d+)", stem).group(1))
            c = int(re.search(r"(?:at most|greater than) (\d+)\?", stem).group(1))
            first = {
                "an even number": (2, 0),
                "an odd number": (2, 1),
                "a multiple of 3": (3, 0),
                "a multiple of 5": (5, 0),
            }
            mod, rest = next(v for k, v in first.items() if f"integer is {k} that" in stem)
            fits = [v for v in range(1, N + 1) if v % mod == rest and ((v <= c) if "at most" in stem else (v > c))]
            check_prob(item, Fraction(len(fits), N))
            continue
        if kind == "rate":
            k, m = nums(stem)[:2]
            fact = next(f for f in P.RATE_FACTS if f[1] in stem or f[2] in stem)
            check_prob(item, k / m if f"that {fact[1]}?" in stem else 1 - k / m)
            continue
        if kind in ("expr", "expr3"):
            listing = re.search(r"contains (.+) marbles, where", stem).group(1)
            groups = re.findall(r"((?:\d*n|\d+)(?: \+ \d+)?) ([a-z]+)", listing)
            asked = re.search(r"marble is (not )?([a-z]+)\?", stem)
            for n in range(1, 8):
                count = {color: _expr_value(e, n) for e, color in groups}
                total = sum(count.values())
                fits = total - count[asked.group(2)] if asked.group(1) else count[asked.group(2)]
                assert _expr_value(item.choices[item.key], n) == fits / total, (stem, item.choices)
            for letter, text in item.choices.items():  # no wrong choice is the same expression as the key
                if letter != item.key:
                    assert any(_expr_value(text, n) != _expr_value(item.choices[item.key], n) for n in range(1, 8))
            continue
        if kind == "frac":
            N, p, b = nums(stem)[:3]
            check_prob(item, (N - N * p - b) / N)
            continue
        if kind == "table1":
            _, body = md_rows(item.passage)
            count = {r[0].lower(): value(r[1]) for r in body}
            total = count.pop("total")
            assert total == sum(count.values())
        else:
            first = stem.split(". If ")[0]
            if kind == "count":
                total = value(re.search(r"contains ([\d,]+)", first).group(1))
                count = {w: value(n) for n, w in re.findall(r"(\d+) are ([a-z]+)", first)}
            else:
                count = {w: value(n) for n, w in re.findall(r"(\d+) ([a-z]+)", first)}
                total = sum(count.values())
        kinds_ = _kind_of(stem)
        asked = re.search(r"probability that it is (.+?)\?", stem).group(1)
        size = {ph: next(v for w, v in count.items() if w == k) for ph, (_, k) in kinds_.items() if k in count}
        if asked.startswith("neither "):
            a, b = asked[len("neither ") :].split(" nor ")
            check_prob(item, (total - size[a] - size[b]) / total)
        elif asked.startswith("not "):
            check_prob(item, (total - size[asked[4:]]) / total)
        else:
            check_prob(item, size[asked] / total)


def test_probability_grid_ins_say_how_to_enter_the_answer():
    for fam, inner in (("prob_counts", P._prob_counts), ("table_prob", P._table_prob), ("cond_prob", P._cond_prob)):
        for _kind, item in kinds(fam, inner, 15):
            if item.fmt == "spr" and "%" not in item.stem and "x" not in re.findall(r"value of (\w)", item.stem):
                assert item.stem.endswith("Enter your answer as a fraction or a decimal, not as a percent."), item.stem


def test_no_two_skills_share_a_top_level_name():
    """Skill 5 once reused the names TABLES, GROUPED and _intro and silently replaced Skill 3's and Skill 4's."""
    import ast

    tree = ast.parse(Path(P.__file__).read_text())
    seen: dict[str, int] = {}
    for node in tree.body:
        names = []
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            names = [node.name]
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        for name in names:
            seen[name] = seen.get(name, 0) + 1
    assert {n for n, k in seen.items() if k > 1} <= {"FAMILY_LEVELS"}, seen


# --- 6. inference from sample statistics and margin of error: every answer re-solved from the stem


def _sample_head(stem: str) -> tuple[int, int, Fraction]:
    """n sampled, N in the whole group, and the sample fraction with the trait."""
    m = re.search(
        r"A random sample of ([\d,]+) of the ([\d,]+) .+? was \w+, and (?:([\d,]+) of them|(\d+)% of them)", stem
    )
    n, N = int(value(m.group(1))), int(value(m.group(2)))
    f = Fraction(int(value(m.group(3))), n) if m.group(3) else Fraction(int(m.group(4)), 100)
    return n, N, f


def test_sample_estimates_re_solve():
    for kind, item in kinds("sample_estimate", P._sample_estimate, 30):
        stem = item.stem
        assert "best estimate" in stem or kind == "statement"
        if kind == "frac":
            _, N, f = _sample_head(stem)
            check_numeric(item, N * f)
        elif kind == "statement":
            _, N, f = _sample_head(stem)
            assert item.choices[item.key].startswith(f"The best estimate is that {mm.num(N * f)} of ")
            exact = [v for v in item.choices.values() if v.startswith("Exactly")]
            assert len(exact) == 1 and f" {mm.num(N * f)} of " in exact[0]
        elif kind == "range":
            _, N, f = _sample_head(stem)
            est = N * f
            inside = [k for k, v in item.choices.items() if value(v.split()[1]) <= est < value(v.split()[3])]
            assert inside == [item.key], (stem, item.choices)
        elif kind == "mean":
            _, body = md_rows(item.passage)
            vals = [int(r[1]) for r in body]
            U = nums(stem)[0]
            check_numeric(item, Fraction(sum(vals), len(vals)) * U)
        elif kind == "table":
            head, body = md_rows(item.passage)
            s = next(t for t in P.SAMPLE_TABLES if t["head"][0] == head[0])
            count = {label: int(c) for label, c in body}
            n, N = (int(value(v)) for v in re.search(r"sample of ([\d,]+) of the ([\d,]+)", stem).groups())
            assert n == sum(count.values())
            pattern = re.escape(s["q"]).replace(re.escape("{N}"), r"[\d,]+")
            pattern = pattern.replace(re.escape("{a}"), "(.+?)").replace(re.escape("{b}"), "(.+?)")
            a, b = re.search(pattern + r"\?", stem).groups()
            label = {phrase: lab for lab, phrase in s["cats"]}
            check_numeric(item, Fraction(count[label[a]] + count[label[b]], n) * N)
        elif kind == "without":
            G, S = nums(stem)[:2]
            pct = value(re.search(r"([\d.]+)% of the", stem).group(1))
            k = round(pct * S / 100)
            assert abs(pct * S / 100 - k) < Fraction(1, 2) and pct * S / 100 != k
            check_numeric(item, (S - k) * G)
        else:  # win
            n, N = (int(value(v)) for v in re.search(r"poll of ([\d,]+) of the \S+ ([\d,]+)", stem).groups())
            said = [int(value(v)) for v in re.findall(r"([\d,]+) said they", stem)]
            a, b = said if len(said) == 2 else (said[0], n - said[0])
            assert a + b <= n
            check_numeric(item, Fraction(a - b, n) * N)


def _est_and_margin(stem: str) -> tuple[Fraction, Fraction, bool]:
    if m := re.search(r"(\d+(?:\.\d+)?)% said .+?, with an associated margin of error of (\d+(?:\.\d+)?)%", stem):
        return value(m.group(1)), value(m.group(2)), True
    m = re.search(r"was (\d+\.\d) [a-z]+, with an associated margin of error of (\d+\.\d) ", stem)
    return value(m.group(1)), value(m.group(2)), False


def _stated_estimate(stem: str) -> Fraction:
    m = re.search(r"(\d+(?:\.\d+)?)% said", stem) or re.search(r" was (\d+\.\d) [a-z]+\.", stem)
    return value(m.group(1))


def _show(v: Fraction, pct: bool) -> str:
    return mm.dec(v) if pct else f"{float(v):.1f}"


def test_margin_of_error_conclusions():
    for kind, item in kinds("moe_conclusion", P._moe_conclusion, 30):
        est, m, pct = _est_and_margin(item.stem)
        lo, hi = _show(est - m, pct), _show(est + m, pct)
        key = item.choices[item.key]
        both = [v for v in item.choices.values() if f" {lo}" in v and f" {hi}" in v]
        if kind in ("between", "misuse", "edges"):
            assert key.startswith("It is plausible that") and key in both, (item.stem, item.choices)
            for v in both:  # any other choice with the same range is about the wrong group or about individuals
                if v != key:
                    assert (
                        not v.startswith("It is plausible that")
                        or "state" in v
                        or "city" in v
                        or "farm" in v
                        or "country" in v
                        or "all fish" in v
                        or "all students at the school" in v
                    ), v
        if kind == "between":
            assert len(both) == 1
        elif kind == "outside":
            x = value(re.search(r"could be (\d+(?:\.\d+)?)", key).group(1))
            assert not est - m <= x <= est + m and "not plausible" in key
        elif kind == "recording":
            assert "does not account" in key
        elif kind == "edges":
            assert {"exactly", "either", "impossible"} <= {w for v in item.choices.values() for w in v.lower().split()}


def test_plausible_ranges_re_solve():
    for kind, item in kinds("plausible_range", P._plausible_range, 30):
        stem = item.stem
        if kind == "ends":
            est, m, _ = _est_and_margin(stem)
            check_numeric(item, est + m if "greatest plausible" in stem else est - m)
        elif kind == "find_moe":
            if mm_ := re.search(r"are from (\d+(?:\.\d+)?)%? (?:[a-z]+ )?to (\d+(?:\.\d+)?)", stem):
                lo, hi = value(mm_.group(1)), value(mm_.group(2))
                est = _stated_estimate(stem)
                assert est * 2 == lo + hi
                check_numeric(item, (hi - lo) / 2)
            else:
                est = _stated_estimate(stem)
                end = value(re.search(r"plausible value for .+? is (\d+(?:\.\d+)?)", stem).group(1))
                check_numeric(item, abs(end - est))
        elif kind == "inequality":
            est, m, pct = _est_and_margin(stem)
            lo, hi = _show(est - m, pct), _show(est + m, pct)
            assert re.fullmatch(rf"{re.escape(lo)} ≤ [a-z] ≤ {re.escape(hi)}", item.choices[item.key])
        else:  # a range of counts in a population of N
            N, n = (int(value(v)) for v in re.search(r"has ([\d,]+) .+? random sample of ([\d,]+)", stem).groups())
            e = int(re.search(r"(\d+)% said", stem).group(1))
            m = value(re.search(r"margin of error for this estimate is (\d+(?:\.\d+)?)%", stem).group(1))
            lo, hi = Fraction(N * (e - m), 100), Fraction(N * (e + m), 100)
            if kind == "count_range":
                assert item.choices[item.key] == f"{mm.num(lo)} ≤ x ≤ {mm.num(hi)}"
            else:
                ok = [k for k, v in item.choices.items() if lo <= value(v) <= hi]
                assert ok == [item.key], (stem, item.choices)


def test_sample_size_and_margin_of_error():
    for kind, item in kinds("sample_size_moe", P._sample_size_moe, 30):
        key = item.choices[item.key]
        if kind == "effect":
            assert key == "The margin of error would likely be smaller."
        elif kind == "estimate":
            assert key.startswith("The margin of error would likely be smaller") and "not be expected" in key
        elif kind == "reason":
            _, body = md_rows(item.passage)
            rows = {r[0]: (int(value(r[1])), value(r[3].split()[0].rstrip("%"))) for r in body}
            small = min(rows, key=lambda r: rows[r][0])
            big = max(rows, key=lambda r: rows[r][0])
            assert rows[small][1] > rows[big][1]  # the smaller sample has the larger margin of error
            assert f"margin of error for Sample {small} is greater" in item.stem
            assert key == f"Sample {small} had fewer {key.split(' fewer ')[1]}"
        else:  # double
            m = re.search(r"margin of error for the estimate was (\d+(?:\.\d+)?)", item.stem).group(1)
            assert key.startswith(f"It would be less than {m}")
            assert any("exactly" in v and v != key for v in item.choices.values())


# --- 7. evaluating statistical claims: every key checked against the study's own description


def test_largest_group_keeps_every_limit():
    for kind, item in kinds("apply_group", P._apply_group, 30):
        stem, key = item.stem, item.choices[item.key]
        if kind == "cause":
            assigned = "randomly assigned" in stem
            assert ("causes" in key and "associated" not in key) == assigned, (stem, key)
            group = re.search(r"random sample of \d+ (.+?) and ", stem).group(1)
            assert key.endswith(f"for {group}.") or f"for {group}, but" in key
            continue
        group = re.search(r"random sample of \d+ (?:of its )?(.+?) and (?:asked|checked)", stem).group(1)
        if (
            kind == "one"
        ):  # one limit: the key names the group sampled from; no wrong choice is narrower than the sample
            s = next(x for x in P.ONE_LIMIT if x["say"].split(" selected")[0] in stem)
            assert key == P.cap(s["key"])
        else:
            assert key.lower() == "all " + group.lower() or key == P.cap(
                next(x for x in P.LIMITS if group in x["say"])["key"]
            )
        for letter, text in item.choices.items():
            if letter != item.key:
                assert text != key and not text.startswith("The ") or text.endswith(("sample", "surveyed", "checked"))


def test_must_be_true_statements():
    seen = {"none": 0, "one": 0}
    for kind, item in kinds("sample_guarantee", P._sample_guarantee, 40):
        stem = item.stem
        if kind == "easy":
            key = item.choices[item.key]
            assert key.startswith("The best estimate") or " surveyed " in key or "in the sample" in key
            for text in item.choices.values():
                if text != key:
                    assert "exactly" in text.lower() or "would" in text
            continue
        statements = re.findall(r"(?:^|\s)(I{1,3})\. (.+?)(?= I{1,3}\. |$)", stem.split("must be true? ", 1)[1])
        true = [
            nm
            for nm, text in statements
            if text.startswith("The best estimate") or " surveyed " in text or "in the sample is" in text
        ]
        for nm, text in statements:  # every other statement claims something exact beyond the sample
            if nm not in true:
                assert "exactly" in text.lower() or " would " in text, text
        key = item.choices[item.key]
        if not true:
            assert key in ("None", "Neither I nor II")
            seen["none"] += 1
        else:
            assert len(true) == 1 and key.startswith(true[0] + " only")
            seen["one"] += 1
            assert key in item.choices.values()
    assert 0.45 < seen["none"] / (seen["none"] + seen["one"]) < 0.75  # about 60% "none"


def test_biased_sample_keys_name_how_the_sample_was_chosen():
    for kind, item in kinds("biased_sample", P._biased_sample, 30):
        key = item.choices[item.key]
        assert "small" not in key and not re.search(r"\d", key)  # the key never blames the sample size
        if kind == "stake":
            assert key.startswith("The results may not represent") and "only" in key
            assert any("too small" in v for v in item.choices.values())
        elif kind == "volunteer":
            assert "chose to respond" in key or "not selected at random" in key
        elif "estimate is likely" in key:
            s = next(x for x in P.PLACE if x["goal"] in item.stem)
            assert ("greater" in key) == s["high"]
        else:
            assert key == next(x for x in P.PLACE if x["goal"] in item.stem)["lean"] + "."
