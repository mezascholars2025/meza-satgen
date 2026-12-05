"""Meza Problem-Solving and Data Analysis: SAT PSDA questions built in code, so every answer is computed (Dec 4-5).

Same approach as Algebra (meza_math.py) and Advanced Math (meza_advmath.py): each family picks numbers that come out
clean, computes the answer exactly, and builds every wrong choice from a named student mistake;
tests/test_meza_psda.py re-checks every question independently. Source: the Meza team's own notes on each of the seven
PSDA skills (written by Gabriel from Meza's own questions and from memory): the question types, what changes from easy
to hard, the mistakes behind the wrong answers, and how often each type is a grid-in. Levels the notes marked as a
guess, and a few hard levels, were written by Claude; every skill was reviewed in a round before the next one.

The skills, in portal order: ratios, rates, proportional relationships, and units (12 families); percentages (8);
one-variable data (6); two-variable data (7); probability and conditional probability (4); inference from sample
statistics and margin of error (4); evaluating statistical claims (3). A family with several types or versions picks
one per question ("variants"), weighted so that grid-ins and multiple-choice questions each get the mix the notes
describe (GRID_IN_WEIGHT in meza_math).

    python meza_math.py run --domain psda --count 24     # free: no API calls
    python meza_bank.py psda --count 500 --seed 2026     # the portal bank (banks/psda.json)
"""

from __future__ import annotations

import html
import math
import random
from dataclasses import dataclass
from fractions import Fraction

import meza_math as mm
from meza_math import MINUS, MathItem, dec, num

DOMAIN = "Problem-Solving and Data Analysis"
RATIOS = "Ratios, rates, proportional relationships, and units"
SKILLS = (
    RATIOS,
    "Percentages",
    "One-variable data: distributions and measures of center and spread",
    "Two-variable data: models and scatterplots",
    "Probability and conditional probability",
    "Inference from sample statistics and margin of error",
    "Evaluating statistical claims: observational studies and experiments",
)  # the order the portal lists them in
NAMES = mm.NAMES

# ----------------------------------------------------------------------------- numbers


def F(x, d=1) -> Fraction:
    """Fraction from an int, a Fraction, or a decimal string ('2.54'), over d; never from a float (not exact)."""
    return (Fraction(x) if not isinstance(x, float) else Fraction(str(x))) / d


def clean(v) -> bool:
    """A positive value that prints as a short exact decimal (at most 4 places): 0.035 yes, 7/12 no."""
    v = Fraction(v)
    return v > 0 and (v * 10_000).denominator == 1


def rnd(v, places: int) -> Fraction:
    """Round half up to `places` decimal places, exactly (v may be a float for answers with π or roots)."""
    v = Fraction(v) if not isinstance(v, float) else Fraction(v)
    scale = Fraction(10) ** places
    return Fraction(math.floor(v * scale + Fraction(1, 2))) / scale


def near_tie(v, places: int) -> bool:
    """True when v sits so close to a rounding boundary that floating-point error could flip it."""
    x = float(v) * 10**places
    return abs(x - math.floor(x) - 0.5) < 1e-6


PLACE_WORD = {0: "whole number", 1: "tenth", 2: "hundredth"}


def places_for(v) -> int:
    """How precisely to round an answer: tenths below 100, whole numbers above."""
    return 1 if abs(v) < 100 else 0


def show(v) -> str:
    """A value inside a worked step: exact when it is a short decimal, otherwise about four significant digits
    ('≈ 82.68', '≈ 0.02083')."""
    v = Fraction(v)
    if clean(abs(v)) or v == 0:
        return dec(v)
    places = max(2, 3 - math.floor(math.log10(abs(float(v)))))
    return f"≈ {dec(rnd(v, places))}"


def eq(v) -> str:
    """'= 350' or '≈ 82.68' (the sign that belongs in front of a worked value)."""
    s = show(v)
    return s if s.startswith("≈") else f"= {s}"


def fits_grid(v) -> bool:
    """A positive grid-in answer fits the SAT's 5 characters (decimal point included)."""
    return len(mm.grid_decimal(v)) <= 5


def ordinal_places(places: int, unit_singular: str) -> str:
    """'to the nearest tenth of a foot' / 'to the nearest centimeter'."""
    if places == 0:
        return f"to the nearest {unit_singular}"
    return f"to the nearest {PLACE_WORD[places]} of {'an' if unit_singular[0] in 'aeiou' else 'a'} {unit_singular}"


# ----------------------------------------------------------------------------- variants and grid-ins

# family -> level -> [(variant, weight, chance it is a grid-in)], from the notes' grid-in remarks ("mostly MC" = 0.15,
# "about even" = 0.5, "mostly grid-in" = 0.75, "MC only" = 0).
VARIANTS: dict[str, dict[str, list[tuple[str, float, float]]]] = {}


def pick(rng: random.Random, family: str, level: str, fmt: str) -> tuple[str, str]:
    """Choose a variant for this slot. Each variant is weighted by how often it comes in this format, so a level's
    grid-ins and multiple-choice questions each get the mix the notes describe; a slot asking for a grid-in where no
    variant allows one becomes multiple choice."""
    options = VARIANTS[family][level]
    w = [wt * (p if fmt == "spr" else 1 - p) for _, wt, p in options]
    if sum(w) == 0:
        fmt = "mcq"
        w = [wt * (1 - p) for _, wt, p in options]
    return rng.choices([o[0] for o in options], weights=w)[0], fmt


def grid_weight(family: str, level: str) -> float:
    options = VARIANTS[family][level]
    return sum(wt * p for _, wt, p in options) / sum(wt for _, wt, _ in options)


def _item(family, level, fmt, stem, answer, steps, mistakes, decimals: bool = False, skill: str = "", **kw) -> MathItem:
    """A numeric question. Non-whole answers show as decimals (choices and grid-in), as students would write them;
    decimals=True also lets decimal wrong answers sit beside a whole answer (unit conversions: 0.75, 3, 27)."""
    answer = Fraction(answer)
    item = MathItem(family, skill or RATIOS, level, fmt, stem, answer, steps, mistakes, **kw)
    if (decimals or answer.denominator != 1) and not kw.get("fractions_ok"):
        item.decimals = item.fractions_ok = item.spr_decimal = True
    return item


def _text_item(family, level, stem, key, steps, mistakes, skill: str = "", **kw) -> MathItem:
    """Multiple choice whose choices are expressions, ratios, or phrases."""
    return MathItem(family, skill or RATIOS, level, "mcq", stem, Fraction(0), steps, mistakes, key_text=key, **kw)


def keep(
    answer, mistakes, places: int | None = None, gap: float = 0.0, spread: int = 4000
) -> list[tuple[Fraction, str]]:
    """Wrong answers worth showing: positive, clean (or rounded to `places`), not equal to the answer, no repeats, at
    least `gap` (a share of the answer) away from it, so a 'closest to' question has one clear answer, and within a
    factor of `spread` of it (a wrong answer millions of times too big convinces nobody)."""
    out, seen = [], {Fraction(answer)}
    for v, why in mistakes:
        v = Fraction(v)
        if places is not None:
            if v <= 0:
                continue
            v = rnd(v, min(places, places_for(v)))
        if v in seen or not clean(v) or abs(v - answer) < gap * abs(answer):
            continue
        if not answer / spread <= v <= answer * spread:
            continue
        seen.add(v)
        out.append((v, why))
    return out


# ----------------------------------------------------------------------------- units

UNIT = {
    "mm": ("millimeter", "millimeters"),
    "cm": ("centimeter", "centimeters"),
    "m": ("meter", "meters"),
    "km": ("kilometer", "kilometers"),
    "in": ("inch", "inches"),
    "ft": ("foot", "feet"),
    "yd": ("yard", "yards"),
    "mi": ("mile", "miles"),
    "mg": ("milligram", "milligrams"),
    "g": ("gram", "grams"),
    "kg": ("kilogram", "kilograms"),
    "oz": ("ounce", "ounces"),
    "lb": ("pound", "pounds"),
    "mL": ("milliliter", "milliliters"),
    "L": ("liter", "liters"),
    "qt": ("quart", "quarts"),
    "gal": ("gallon", "gallons"),
    "s": ("second", "seconds"),
    "min": ("minute", "minutes"),
    "h": ("hour", "hours"),
    "day": ("day", "days"),
}
# (bigger unit, smaller unit) -> (how many smaller in one bigger, students know it without being told)
FACTOR = {
    ("cm", "mm"): (10, True),
    ("m", "cm"): (100, True),
    ("m", "mm"): (1000, True),
    ("km", "m"): (1000, True),
    ("g", "mg"): (1000, True),
    ("kg", "g"): (1000, True),
    ("L", "mL"): (1000, True),
    ("ft", "in"): (12, True),
    ("yd", "ft"): (3, True),
    ("yd", "in"): (36, False),
    ("mi", "ft"): (5280, False),
    ("lb", "oz"): (16, False),
    ("gal", "qt"): (4, False),
    ("min", "s"): (60, True),
    ("h", "min"): (60, True),
    ("h", "s"): (3600, True),
    ("day", "h"): (24, True),
}
METRIC = {"mm", "cm", "m", "km", "mg", "g", "kg", "mL", "L"}
# Real mix-ups: a neighboring unit's factor, or decimal time (an hour taken as 100 minutes).
NEAR = {
    ("ft", "in"): [(3, "the number of feet in a yard"), (36, "the number of inches in a yard")],
    ("yd", "ft"): [(12, "the number of inches in a foot"), (36, "the number of inches in a yard")],
    ("h", "min"): [(100, "as if an hour had 100 minutes"), (3600, "the number of seconds in an hour")],
    ("min", "s"): [(100, "as if a minute had 100 seconds"), (3600, "the number of seconds in an hour")],
    ("day", "h"): [(60, "the number of minutes in an hour"), (12, "as if a day had 12 hours")],
}
# Cross-system facts, always printed (approximate ones with "approximately").
CROSS = {
    ("in", "cm"): (F("2.54"), "1 inch = 2.54 centimeters"),
    ("oz", "g"): (F("28.35"), "1 ounce is approximately 28.35 grams"),
    ("L", "qt"): (F("1.06"), "1 liter is approximately 1.06 quarts"),
    ("mi", "km"): (F("1.61"), "1 mile is approximately 1.61 kilometers"),
    ("kg", "lb"): (F("2.2"), "1 kilogram is approximately 2.2 pounds"),
    ("m", "ft"): (F("3.28"), "1 meter is approximately 3.28 feet"),
}


def sing(u: str) -> str:
    return UNIT[u][0]


def plural(u: str) -> str:
    return UNIT[u][1]


def fact_text(big: str, small: str) -> str:
    f, _ = FACTOR[(big, small)]
    return f"1 {sing(big)} = {num(f)} {plural(small)}"


@dataclass
class Step:
    """One conversion step: multiply or divide by f**power."""

    f: Fraction
    mul: bool
    unit: str  # the unit after this step, as the explanation writes it ("inches", "square feet", "pages per hour")
    why: str  # "1 foot = 12 inches, so multiply by 12"
    power: int = 1
    near: tuple = ()  # (wrong factor, what it really is)
    metric: bool = False
    rev: str = ""  # a custom reason for doing this step the wrong way round
    skip: str = ""  # a custom reason for leaving this step out


def unit_step(frm: str, to: str, power: int = 1, sq: str = "") -> Step:
    """A step from unit frm to unit to (within one system, or across systems with a printed fact)."""
    pre = f"{sq} " if sq else ""
    if (frm, to) in FACTOR or (to, frm) in FACTOR:
        mul = (frm, to) in FACTOR
        big, small = (frm, to) if mul else (to, frm)
        f, _ = FACTOR[(big, small)]
        fact = fact_text(big, small)
        near = tuple(NEAR.get((big, small), ()))
        metric = frm in METRIC and to in METRIC
    else:
        mul = (frm, to) in CROSS
        f, fact = CROSS[(frm, to) if mul else (to, frm)]
        near, metric = (), False
    f = Fraction(f)
    if power == 2:
        big, small = (frm, to) if mul else (to, frm)
        why = f"{fact}, so 1 square {sing(big)} = {num(f)}² = {dec(f**2)} square {plural(small)}"
    else:
        why = fact
    why += f"; {'multiply' if mul else 'divide'} by {dec(f**power)}"
    return Step(f, mul, pre + plural(to), why, power, near, metric)


def chain(start, steps: list[Step], mods: dict | None = None) -> Fraction:
    """Run the steps on start. mods[i]: 'skip', 'rev' (wrong way round), 'nosq' (factor not squared), 'double'
    (2·f instead of f²), or a number (a wrong factor)."""
    v = Fraction(start)
    for i, s in enumerate(steps):
        f, mul, p = s.f, s.mul, s.power
        m = (mods or {}).get(i)
        if m == "skip":
            continue
        if m == "rev":
            mul = not mul
        elif m == "nosq":
            p = 1
        elif m == "double":
            f, p = 2 * s.f, 1
        elif m is not None:
            f = Fraction(m)
        v = v * f**p if mul else v / f**p
    return v


def chain_mistakes(start, steps: list[Step], final_unit: str) -> list[tuple[Fraction, str]]:
    """The named mistakes of a conversion, most common first."""
    out = []
    for i, s in enumerate(steps):
        k = dec(s.f**s.power)
        out.append(
            (
                chain(start, steps, {i: "rev"}),
                s.rev
                or (
                    f"this divides by {k} instead of multiplying"
                    if s.mul
                    else f"this multiplies by {k} instead of dividing"
                ),
            )
        )
    for i, s in enumerate(steps):
        if s.power == 2:
            op = "multiplies" if s.mul else "divides"
            out.append(
                (
                    chain(start, steps, {i: "nosq"}),
                    f"this {op} by {dec(s.f)} instead of {dec(s.f)}² = {dec(s.f**2)}; squared units need the factor "
                    "squared",
                )
            )
    for k in range(1, len(steps)):
        out.append((chain(start, steps[:k]), f"this stops at {steps[k - 1].unit}; the question asks for {final_unit}"))
    if len(steps) > 1:
        for i, s in enumerate(steps):
            out.append((chain(start, steps, {i: "skip"}), s.skip or f"this leaves out the step that gives {s.unit}"))
    for i, s in enumerate(steps):
        if s.power == 2 and s.f != 2:
            op = "multiplies" if s.mul else "divides"
            out.append(
                (
                    chain(start, steps, {i: "double"}),
                    f"this {op} by 2 × {dec(s.f)} = {dec(2 * s.f)}; squaring {dec(s.f)} gives {dec(s.f**2)}, not "
                    f"{dec(2 * s.f)}",
                )
            )
        if len(steps) == 1:  # a neighboring unit's factor is a one-step slip; in a chain, stopping or skipping is
            for g, what in s.near:
                out.append((chain(start, steps, {i: g}), f"this uses {num(g)}, {what}, instead of {num(s.f)}"))
        if s.metric:
            for g in (s.f * 10, s.f / 10):
                if g >= 10:
                    out.append(
                        (chain(start, steps, {i: g}), f"this uses {num(g)} instead of {num(s.f)}, a power of ten off")
                    )
    return out


def chain_steps(start, steps: list[Step], start_unit: str) -> list[str]:
    lines, v = [], Fraction(start)
    for s in steps:
        new = chain(v, [s])
        lines.append(f"{s.why}: {show(v)} {'×' if s.mul else '÷'} {dec(s.f**s.power)} {eq(new)} {s.unit}.")
        v = new
    return lines


def converted(
    family: str,
    level: str,
    fmt: str,
    setup: str,
    ask: str,
    start,
    start_unit: str,
    steps: list[Step],
    final: tuple[str, str],
    facts: list[str],
    places: int | None = None,
    extra: list[tuple[Fraction, str]] = (),
    first: list[tuple[Fraction, str]] = (),
) -> MathItem | None:
    """A conversion question from its steps. `final` = (singular, plural) of the answer's unit; `facts` are printed
    after the question. With `places`, the answer is rounded ('to the nearest tenth of a foot' for a grid-in, 'closest
    to' for multiple choice). Returns None when the numbers don't make a fair question (the caller picks new ones)."""
    exact = chain(start, steps)
    sing_u, plural_u = final
    if places is None:
        if not clean(exact) or (exact * 100).denominator != 1 or (fmt == "spr" and not fits_grid(exact)) or start == 1:
            return None
        answer = exact
        question = f"What is the {ask}, in {plural_u}?"
    else:
        if near_tie(exact, places):
            return None
        answer = rnd(exact, places)
        if answer <= 0 or (fmt == "spr" and not fits_grid(answer)):
            return None
        question = (
            f"What is the {ask}, {ordinal_places(places, sing_u)}?"
            if fmt == "spr"
            else f"Which of the following is closest to the {ask}, in {plural_u}?"
        )
    mistakes = keep(answer, list(first) + chain_mistakes(start, steps, plural_u) + list(extra), places, gap=0.03)
    if len(mistakes) < (3 if fmt == "mcq" else 2):
        return None
    stem = f"{setup} {question}" + (f" ({' and '.join(facts)})" if facts else "")
    lines = chain_steps(start, steps, start_unit)
    if places is not None:
        lines.append(f"Round to the nearest {PLACE_WORD[places]}: {dec(answer)} {plural_u if answer != 1 else sing_u}.")
    return _item(family, level, fmt, stem, answer, lines, mistakes, decimals=True)


def retry(make, rng: random.Random, *args):
    """Call make(rng, *args) until it returns a question (it returns None when its numbers don't work out)."""
    for _ in range(400):
        item = make(rng, *args)
        if item is not None:
            return item
    raise RuntimeError(f"{make.__name__}: no workable numbers in 400 tries")


# ----------------------------------------------------------------------------- 1. unit conversions (types 1-3)

# Things that are measured, with the units they are measured in and a realistic range in each.
MEASURES = [
    dict(
        say="A rope is {v} long.",
        ask="length of the rope",
        units={"ft": (6, 60), "yd": (2, 20), "in": (48, 400), "m": (2, 20), "cm": (150, 2000)},
    ),
    dict(say="A hiking trail is {v} long.", ask="length of the trail", units={"km": (2, 18), "m": (1500, 18000)}),
    dict(
        say="A desk is {v} wide.",
        ask="width of the desk",
        units={"cm": (90, 180), "mm": (900, 1800), "m": (1, 2), "in": (36, 72), "ft": (3, 6)},
    ),
    dict(
        say="A banner is {v} long.", ask="length of the banner", units={"yd": (3, 12), "ft": (9, 36), "in": (108, 432)}
    ),
    dict(say="A race is {v} long.", ask="length of the race", units={"m": (3000, 42000), "km": (3, 42), "mi": (2, 26)}),
    dict(
        say="A bike path is {v} long.",
        ask="length of the bike path",
        units={"mi": (Fraction(1, 4), 5), "ft": (1320, 26400)},
    ),
    dict(
        say="A bag of rice has a mass of {v}.", ask="mass of the bag of rice", units={"kg": (2, 25), "g": (2000, 25000)}
    ),
    dict(
        say="A vitamin tablet contains {v} of vitamin C.",
        ask="amount of vitamin C in the tablet",
        units={"mg": (250, 1000), "g": (Fraction(1, 4), 1)},
    ),
    dict(
        say="A bag of flour weighs {v}.",
        ask="weight of the bag of flour",
        units={"lb": (2, 25), "oz": (32, 400), "g": (900, 11000)},
    ),
    dict(
        say="A package weighs {v}.",
        ask="weight of the package",
        units={"kg": (Fraction(1, 2), 5), "lb": (1, 11), "oz": (16, 176)},
    ),
    dict(say="A water jug holds {v}.", ask="capacity of the jug", units={"L": (2, 20), "mL": (2000, 20000)}),
    dict(
        say="A fish tank holds {v}.",
        ask="capacity of the tank",
        units={"gal": (5, 75), "qt": (20, 300), "L": (20, 280)},
    ),
    dict(say="A volunteer shift lasts {v}.", ask="length of the shift", units={"h": (2, 8), "min": (120, 480)}),
    dict(
        say="A bike ride lasted {v}.",
        ask="length of the bike ride",
        units={"h": (Fraction(1, 2), 3), "min": (30, 180), "s": (1800, 10800)},
    ),
    dict(say="A video is {v} long.", ask="length of the video", units={"min": (2, 30), "s": (120, 1800)}),
    dict(
        say="A camping trip lasts {v}.",
        ask="length of the trip",
        units={"day": (2, 10), "h": (48, 240), "min": (2880, 14400)},
    ),
]


def _measure(rng: random.Random, a: str, b: str) -> dict:
    options = [m for m in MEASURES if a in m["units"] and b in m["units"]]
    assert options, f"no measure in both {a} and {b}"
    return rng.choice(options)


def _value_in(rng: random.Random, lo, hi, step) -> Fraction:
    """A random multiple of step between lo and hi."""
    step = F(step)
    n_lo, n_hi = math.ceil(F(lo) / step), math.floor(F(hi) / step)
    return step * rng.randint(n_lo, max(n_lo, n_hi))


def _say(v, u: str) -> str:
    return f"{dec(v)} {sing(u) if v == 1 else plural(u)}"


def facts_for(units: list[str]) -> list[str]:
    """The facts a student isn't expected to know, for each step between these units."""
    out = []
    for x, y in zip(units, units[1:], strict=False):
        pair = (x, y) if (x, y) in FACTOR else (y, x)
        if pair in FACTOR:
            if not FACTOR[pair][1]:
                out.append(fact_text(*pair))
        else:
            out.append(CROSS[(x, y) if (x, y) in CROSS else (y, x)][1])
    return out


EASY_PAIRS = [
    ("m", "cm"),
    ("km", "m"),
    ("cm", "mm"),
    ("kg", "g"),
    ("g", "mg"),
    ("L", "mL"),
    ("ft", "in"),
    ("yd", "ft"),
    ("h", "min"),
    ("min", "s"),
    ("day", "h"),
]
CHAINS_2 = [("m", "cm", "mm"), ("h", "min", "s"), ("yd", "ft", "in"), ("day", "h", "min")]
GIVEN_PAIRS = [("lb", "oz"), ("gal", "qt"), ("mi", "ft")]
HARD_CHAINS = [
    ("cm", "in", "ft"),
    ("ft", "in", "cm"),
    ("g", "oz", "lb"),
    ("L", "qt", "gal"),
    ("m", "km", "mi"),
    ("kg", "lb", "oz"),
]
FINE = [Fraction(1, 2), Fraction(1, 4), Fraction(1, 10)]


def _single(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 1: one measurement. Easy one step with a whole answer; medium two chained steps, a decimal answer, or a
    printed fact (pounds to ounces); hard through an in-between unit with a non-whole factor, rounded."""
    places = None
    if level == "easy":
        big, small = rng.choice(EASY_PAIRS)
        units = [big, small] if rng.random() < 0.6 else [small, big]
    elif level == "medium":
        r = rng.random()
        if r < 0.45:
            units = list(rng.choice(CHAINS_2))
            if rng.random() < 0.4:
                units.reverse()
        elif r < 0.75:
            big, small = rng.choice(EASY_PAIRS)
            units = [small, big]  # smaller to bigger, so the answer is a decimal
        else:
            big, small = rng.choice(GIVEN_PAIRS)
            units = [big, small] if rng.random() < 0.6 else [small, big]
    else:
        units = list(rng.choice(HARD_CHAINS))
    a, z = units[0], units[-1]
    m = _measure(rng, a, z)
    steps = [unit_step(units[i], units[i + 1]) for i in range(len(units) - 1)]
    lo, hi = m["units"][a]
    grow = chain(1, steps)  # what one starting unit becomes
    if level == "easy":
        if grow > 1:  # bigger to smaller: a starting decimal that clears
            start = _value_in(rng, lo, hi, rng.choice([1, Fraction(1, 2)] + (FINE[1:] if a in METRIC else [])))
        else:  # smaller to bigger: a whole answer
            start = _value_in(rng, lo * grow, hi * grow, 1) / grow
        if chain(start, steps).denominator != 1:
            return None
    elif level == "medium":
        if grow > 1:
            start = _value_in(rng, lo, hi, rng.choice(FINE + [1]))
        else:  # a decimal answer from a whole start
            start = _value_in(rng, lo * grow, hi * grow, rng.choice(FINE)) / grow
            if start.denominator != 1 or chain(start, steps).denominator == 1:
                return None
    else:
        start = _value_in(rng, lo, hi, rng.choice([1, Fraction(1, 2)]) if hi <= 50 else rng.choice([5, 10, 25, 50]))
        places = places_for(chain(start, steps))
    setup = m["say"].format(v=_say(start, a))
    return converted("unit_convert", level, fmt, setup, m["ask"], start, a, steps, UNIT[z], facts_for(units), places)


def per_step(frm: str, to: str, unit_after: str, power: int = 1) -> Step:
    """Change the time (or other unit) a rate is measured per: per minute -> per hour multiplies by 60."""
    sq_word = " squared" if power == 2 else ""
    if (to, frm) in FACTOR:  # the new unit is bigger: more happens in it
        f, known = FACTOR[(to, frm)]
        k = dec(F(f) ** power)
        why = (
            f"1 {sing(to)} = {num(f)} {plural(frm)}, so the rate per {sing(to)}{sq_word} is "
            + (f"{num(f)}² = {k}" if power == 2 else k)
            + f" times the rate per {sing(frm)}{sq_word}; multiply by {k}"
        )
        rev = f"this divides by {k}, but a {sing(to)} is longer than a {sing(frm)}, so more happens per {sing(to)}"
        mul = True
    else:
        f, known = FACTOR[(frm, to)]
        k = dec(F(f) ** power)
        why = (
            f"1 {sing(frm)} = {num(f)} {plural(to)}, so the rate per {sing(to)}{sq_word} is the rate per "
            f"{sing(frm)}{sq_word} divided by " + (f"{num(f)}² = {k}" if power == 2 else k)
        )
        rev = f"this multiplies by {k}, but a {sing(to)} is shorter than a {sing(frm)}, so less happens per {sing(to)}"
        mul = False
    near = tuple(NEAR.get((to, frm) if mul else (frm, to), ()))
    return Step(
        F(f),
        mul,
        unit_after,
        why,
        power,
        near,
        rev=rev,
        skip=f"this converts only the amount and leaves the rate per {sing(frm)}{sq_word}",
    )


# Rate settings: what is happening and how the question names the rate.
RATE_SETTINGS = {
    "printer": dict(say="A printer prints {amt} per {per}.", ask="printer's rate"),
    "hose": dict(say="Water flows from a garden hose at a rate of {amt} per {per}.", ask="rate of the water flow"),
    "runner": dict(say="A runner's average speed is {amt} per {per}.", ask="runner's average speed"),
    "train": dict(say="A train travels at a constant speed of {amt} per {per}.", ask="train's speed"),
    "snail": dict(say="A snail crawls at a constant speed of {amt} per {per}.", ask="snail's speed"),
    "drip": dict(say="A leaky faucet drips water at a rate of {amt} per {per}.", ask="rate of the leak"),
    "painter": dict(say="A paint sprayer covers {amt} of wall per {per}.", ask="paint sprayer's rate"),
    "vacuum": dict(say="A robot vacuum cleans {amt} of floor per {per}.", ask="robot vacuum's rate"),
    "sled": dict(say="A sled speeds up at a constant rate of {amt} per {per}.", ask="sled's acceleration"),
}
# (setting, amount unit before, time unit before, amount unit after, time unit after, low, high, step, area?, time²?)
# The amount is a unit from UNIT, or a counted noun ("pages") that never changes.
RATE_CASES = {
    "easy": [
        ("printer", "pages", "min", "pages", "h", 12, 60, 1),
        ("printer", "pages", "h", "pages", "min", 600, 3000, 60),
        ("hose", "L", "min", "L", "h", 8, 30, 1),
        ("hose", "L", "min", "mL", "min", 6, 30, F("0.5")),
        ("runner", "m", "s", "m", "min", 3, 8, F("0.5")),
        ("train", "km", "h", "m", "h", 60, 140, 5),
        ("snail", "cm", "min", "mm", "min", F("1.5"), 9, F("0.5")),
        ("drip", "mL", "min", "mL", "h", 2, 15, 1),
        ("drip", "mL", "h", "L", "h", 150, 900, 50),
    ],
    "medium": [
        ("runner", "m", "s", "km", "h", 3, 8, F("0.5")),
        ("train", "km", "h", "m", "s", 36, 144, 18),
        ("hose", "L", "h", "mL", "min", 30, 300, 6),
        ("snail", "cm", "min", "m", "h", 2, 9, F("0.5")),
        ("printer", "pages", "s", "pages", "h", 1, 3, F("0.5")),
        ("drip", "mL", "s", "L", "h", 1, 5, F("0.5")),
        ("train", "ft", "s", "mi", "h", 44, 132, 22),
    ],
    "hard": [
        ("painter", "ft", "min", "yd", "h", 12, 60, 3, True, False),
        ("painter", "in", "s", "ft", "min", 36, 144, 12, True, False),
        ("vacuum", "m", "h", "cm", "min", 6, 30, 3, True, False),
        ("sled", "m", "s", "m", "min", F("0.5"), 4, F("0.1"), False, True),
        ("sled", "m", "s", "km", "h", F("0.5"), 4, F("0.1"), False, True),
    ],
}


def _amount_name(u: str, area: bool) -> tuple[str, str]:
    if u not in UNIT:
        return u, u
    return (("square " if area else "") + sing(u), ("square " if area else "") + plural(u))


def _rate_parts(v, top: str, bottom: str, area: bool, tsq: bool) -> tuple[str, str]:
    """('16 liters', 'minute') or ('0.5 meters', 'second squared')."""
    one, many = _amount_name(top, area)
    return f"{dec(v)} {one if v == 1 else many}", sing(bottom) + (" squared" if tsq else "")


def _rate(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 2: a rate. Easy: one part changes (per minute -> per hour). Medium: both parts change, or two time steps
    (meters per second -> kilometers per hour). Hard: squared units (square feet per minute -> square yards per hour,
    or meters per second squared), rounded."""
    case = rng.choice(RATE_CASES[level])
    name, a_top, a_bot, z_top, z_bot, lo, hi, stepv = case[:8]
    area, tsq = (case[8], case[9]) if len(case) > 8 else (False, False)
    setting = RATE_SETTINGS[name]
    start = _value_in(rng, lo, hi, stepv)
    z_one, z_many = _amount_name(z_top, area)
    tail = " squared" if tsq else ""
    steps = []
    if a_top != z_top:
        st = unit_step(a_top, z_top, power=2 if area else 1)
        st.unit = f"{z_many} per {sing(a_bot)}{tail}"
        st.skip = f"this converts only the time and leaves the {_amount_name(a_top, area)[1]}"
        steps.append(st)
    if a_bot != z_bot:
        pair = (a_bot, z_bot) if (a_bot, z_bot) in FACTOR else (z_bot, a_bot)
        if pair in FACTOR:
            steps.append(per_step(a_bot, z_bot, f"{z_many} per {sing(z_bot)}{tail}", 2 if tsq else 1))
        else:  # seconds to hours in two familiar steps
            steps.append(per_step(a_bot, "min", f"{z_many} per minute{tail}", 2 if tsq else 1))
            steps.append(per_step("min", z_bot, f"{z_many} per {sing(z_bot)}{tail}", 2 if tsq else 1))
    places = places_for(chain(start, steps)) if level == "hard" else None
    if level == "easy" and chain(start, steps).denominator != 1:
        return None
    amt, per = _rate_parts(start, a_top, a_bot, area, tsq)
    setup = setting["say"].format(amt=amt, per=per)
    facts = facts_for([a_top, z_top]) if a_top != z_top else []
    extra = []
    grow = chain(1, steps)
    if len(steps) == 1 and grow > 1:  # the rate turned upside down
        extra.append((grow / start, f"this divides {dec(grow)} by {dec(start)}, which turns the rate upside down"))
    final = (f"{z_one} per {sing(z_bot)}{tail}", f"{z_many} per {sing(z_bot)}{tail}")
    return converted(
        "unit_convert", level, fmt, setup, setting["ask"], start, a_top, steps, final, facts, places, extra
    )


AREAS = [
    dict(
        say="A rug has an area of {v}.",
        ask="area of the rug",
        units={"yd": (2, 12), "ft": (18, 108), "m": (2, 10), "in": (2592, 15552)},
    ),
    dict(
        say="A classroom floor has an area of {v}.",
        ask="area of the classroom floor",
        units={"yd": (60, 120), "ft": (540, 1080), "m": (50, 100)},
    ),
    dict(
        say="A phone screen has an area of {v}.",
        ask="area of the phone screen",
        units={"in": (12, 18), "cm": (80, 115), "mm": (8000, 11500)},
    ),
    dict(
        say="A poster has an area of {v}.",
        ask="area of the poster",
        units={"in": (288, 1296), "ft": (2, 9), "cm": (1800, 8400)},
    ),
    dict(
        say="A garden plot has an area of {v}.",
        ask="area of the garden plot",
        units={"yd": (8, 40), "ft": (72, 360), "m": (6, 35)},
    ),
    dict(say="A state park has an area of {v}.", ask="area of the park", units={"mi": (12, 90), "km": (30, 230)}),
]
AREA_PAIRS = {
    "easy": [("yd", "ft"), ("cm", "mm")],
    "medium": [("ft", "in"), ("m", "cm"), ("in", "ft"), ("ft", "yd"), ("mm", "cm")],
    "hard": [("cm", "in"), ("m", "ft"), ("ft", "m"), ("in", "yd"), ("mi", "km")],
}


def _sq(v, u: str) -> str:
    return f"{dec(v)} square {sing(u) if v == 1 else plural(u)}"


def _area(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 3: an area. Easy: a small factor squared, bigger to smaller units (square yards to square feet). Medium: a
    larger factor or a decimal answer. Hard: a large or non-whole factor squared, across systems, rounded."""
    a, z = rng.choice(AREA_PAIRS[level])
    options = [m for m in AREAS if a in m["units"] and z in m["units"]]
    if not options:
        return None
    m = rng.choice(options)
    lo, hi = m["units"][a]
    step = unit_step(a, z, power=2, sq="square")
    grow = chain(1, [step])
    places = None
    if level == "easy":
        start = _value_in(rng, lo, hi, 1)
    elif level == "medium":
        if grow > 1:
            start = _value_in(rng, lo, hi, rng.choice([Fraction(1, 2), Fraction(1, 4), 1]))
        else:  # a decimal answer
            start = _value_in(rng, lo, hi, 1)
            if chain(start, [step]).denominator == 1:
                return None
    else:
        start = _value_in(rng, lo, hi, 1 if hi < 200 else 10)
        places = places_for(chain(start, [step]))
    extra = []
    root = math.isqrt(start.numerator) if start.denominator == 1 else 0
    if root and root * root == start:  # a side length converted instead of the area
        extra.append(
            (
                chain(root, [Step(step.f, step.mul, "", "")]),
                f"this takes the square root of {dec(start)} (a side length) and converts that; the question asks for "
                "an area",
            )
        )
    facts = facts_for([a, z])
    setup = m["say"].format(v=_sq(start, a))
    final = (f"square {sing(z)}", f"square {plural(z)}")
    return converted("unit_convert", level, fmt, setup, m["ask"], start, a, [step], final, facts, places, extra)


VARIANTS["unit_convert"] = {
    "easy": [("single", 3, 0.4), ("rate", 2, 0.15), ("area", 1, 0.15)],
    "medium": [("single", 3, 0.75), ("rate", 2, 0.15), ("area", 1.5, 0.15)],
    "hard": [("single", 2, 0.75), ("rate", 2, 0.0), ("area", 2, 0.15)],
}


def unit_convert(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Types 1-3: converting a measurement, a rate, or an area."""
    kind, fmt = pick(rng, "unit_convert", level, fmt)
    return retry({"single": _single, "rate": _rate, "area": _area}[kind], rng, level, fmt)


# ----------------------------------------------------------------------------- shared builder for numeric questions


def numeric(
    family: str,
    level: str,
    fmt: str,
    stem: str,
    exact,
    steps: list[str],
    mistakes,
    places: int | None = None,
    gap: float = 0.0,
    decimals: bool = True,
    unit: str = "",
    **kw,
) -> MathItem | None:
    """A numeric question, or None when the numbers don't make a fair one: an exact answer must be a short decimal (at
    most 2 places), a grid-in must fit 5 characters, and multiple choice needs three real wrong answers. With `places`,
    the answer and the wrong answers are rounded."""
    exact = Fraction(exact)
    steps = list(steps)
    if places is None:
        if not clean(exact) or (exact * 100).denominator != 1:
            return None
        answer = exact
    else:
        if near_tie(exact, places):
            return None
        answer = rnd(exact, places)
        if answer <= 0:
            return None
        steps.append(f"Round to the nearest {PLACE_WORD[places]}: {dec(answer)}{' ' + unit if unit else ''}.")
    if fmt == "spr" and not fits_grid(answer):
        return None
    kept = keep(answer, mistakes, places, gap=gap or (0.03 if places is not None else 0))
    if len(kept) < (3 if fmt == "mcq" else 2):  # a grid-in still lists its common wrong answers
        return None
    return _item(family, level, fmt, stem, answer, steps, kept, decimals=decimals, **kw)


def rounded_question(fmt: str, what: str, unit_plural: str, unit_singular: str, places: int, verb: str = "is") -> str:
    """'What is the runner's speed, to the nearest tenth of a mile per hour?' (grid-in) or 'Which of the following is
    closest to the runner's speed, in miles per hour?' (multiple choice)."""
    if fmt == "spr":
        return f"What {verb} the {what}, {ordinal_places(places, unit_singular)}?"
    return f"Which of the following is closest to the {what}, in {unit_plural}?"


# ----------------------------------------------------------------------------- 2. rate problems (types 4-6)

TOTAL_EASY = [
    dict(
        say="A machine fills {r} bottles per minute.",
        q="How many bottles does the machine fill in {t} minutes?",
        r=(12, 60),
        t=(5, 30),
        what="bottles",
    ),
    dict(
        say="{n} types {r} words per minute.",
        q="At this rate, how many words does {n} type in {t} minutes?",
        r=(30, 80),
        t=(5, 20),
        what="words",
    ),
    dict(
        say="A bakery makes {r} loaves of bread per hour.",
        q="At this rate, how many loaves does the bakery make in {t} hours?",
        r=(20, 90),
        t=(3, 12),
        what="loaves",
    ),
    dict(
        say="A cyclist rides at a constant speed of {r} miles per hour.",
        q="How many miles does the cyclist ride in {t} hours?",
        r=(8, 18),
        t=(3, 7),
        what="miles",
    ),
]
EVERY_EASY = [
    dict(
        say="A machine fills {a} bottles every {b} minutes.",
        q="At this rate, how many bottles does the machine fill in {t} minutes?",
        what="bottles",
        per="minutes",
    ),
    dict(
        say="A garden sprinkler uses {a} gallons of water every {b} minutes.",
        q="At this rate, how many gallons of water does the sprinkler use in {t} minutes?",
        what="gallons",
        per="minutes",
    ),
    dict(
        say="A copier makes {a} copies every {b} seconds.",
        q="At this rate, how many copies does the copier make in {t} seconds?",
        what="copies",
        per="seconds",
    ),
]
TOTAL_MED = [
    dict(
        say="A pump moves {r} gallons of water per minute.",
        q="How many gallons of water does the pump move in {h} hours?",
        r=(8, 40),
        what="gallons",
    ),
    dict(
        say="A printer prints {r} pages per minute.",
        q="How many pages does the printer print in {h} hours?",
        r=(12, 40),
        what="pages",
    ),
    dict(
        say="A conveyor belt carries {r} boxes per minute.",
        q="How many boxes does the belt carry in {h} hours?",
        r=(6, 30),
        what="boxes",
    ),
]
PER_HOUR_MED = [
    dict(
        say="A factory machine makes {r} parts per hour.",
        q="At this rate, how many parts does the machine make in {m} minutes?",
        what="parts",
    ),
    dict(
        say="A volunteer packs {r} bags of food per hour.",
        q="At this rate, how many bags does the volunteer pack in {m} minutes?",
        what="bags",
    ),
]
DECIMAL_RATE_MED = [
    dict(
        say="A car uses {u} gallons of gas for each mile it drives.",
        q="How many gallons of gas does the car use to drive {d} miles?",
        u=["0.04", "0.05", "0.025", "0.03"],
        d=(100, 400),
        what="gallons",
    ),
    dict(
        say="A store sells cheese for ${u} per pound.",
        q="What is the cost, in dollars, of {d} pounds of cheese?",
        u=["6.40", "8.40", "7.20", "9.60", "5.60"],
        d=["1.5", "2.5", "3.5", "1.25", "2.25"],
        what="dollars",
    ),
]
UNIT_EASY = [
    dict(
        say="A cyclist rode {d} miles in {t} hours at a constant speed.",
        q="What was the cyclist's speed, in miles per hour?",
        d=(30, 90),
        t=(2, 6),
        top="miles",
        bot="hours",
    ),
    dict(
        say="A car traveled {d} miles using {t} gallons of gas.",
        q="On average, how many miles did the car travel for each gallon of gas?",
        d=(150, 450),
        t=(5, 15),
        top="miles",
        bot="gallons",
    ),
    dict(
        say="A printer printed {d} pages in {t} minutes.",
        q="On average, how many pages did the printer print each minute?",
        d=(60, 400),
        t=(4, 16),
        top="pages",
        bot="minutes",
    ),
    dict(
        say="{n} earned ${d} for working {t} hours.",
        q="How much did {n} earn per hour, in dollars?",
        d=(60, 300),
        t=(4, 12),
        top="dollars",
        bot="hours",
    ),
]
UNIT_MED = [
    dict(
        say="A runner ran {d} kilometers in {m} minutes.",
        what="runner's average speed",
        unit=("kilometer per hour", "kilometers per hour"),
        d=(3, 15),
        m=(14, 80),
        top="kilometers",
        conv="h",
    ),
    dict(
        say="A faucet filled a {d}-liter bucket in {m} seconds.",
        what="rate at which the faucet filled the bucket",
        unit=("liter per minute", "liters per minute"),
        d=(8, 20),
        m=(40, 150),
        top="liters",
        conv="min",
    ),
    dict(
        say="A factory produced {d} phone cases in {m} hours.",
        what="factory's rate",
        unit=("phone case per minute", "phone cases per minute"),
        d=(500, 4000),
        m=(3, 9),
        top="phone cases",
        conv="per_min",
    ),
]


def _total(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 4: rate to total. Easy: rate × amount (or 'a every b minutes'). Medium: the time in another unit, or a
    decimal rate. Hard: work out the rate first, then change units."""
    name = rng.choice(NAMES)
    fam = "rate_problems"
    if level == "easy":
        if rng.random() < 0.5:
            f = rng.choice(TOTAL_EASY)
            r, t = rng.randint(*f["r"]), rng.randint(*f["t"])
            ans = r * t
            stem = f"{f['say']} {f['q']}".format(n=name, r=num(r), t=num(t))
            steps = [f"Multiply the rate by the time: {num(r)} × {num(t)} = {num(ans)} {f['what']}."]
            mistakes = [
                (F(r) / t, f"this divides {num(r)} by {num(t)} instead of multiplying"),
                (r + t, f"this adds {num(r)} and {num(t)} instead of multiplying"),
                (r, f"this is the rate for one {'minute' if 'minute' in f['say'] else 'hour'}, not the total"),
                (r * (t + 1), "this counts one extra period"),
            ]
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        f = rng.choice(EVERY_EASY)
        b = rng.choice([2, 3, 4, 5])
        a = b * rng.randint(2, 9) + rng.choice([1, 2, 3]) if rng.random() < 0.5 else rng.randint(3, 20)
        t = b * rng.randint(4, 15)
        ans = F(a * t, b)
        stem = f"{f['say']} {f['q']}".format(a=num(a), b=num(b), t=num(t))
        steps = [
            f"{num(t)} {f['per']} is {num(t)} ÷ {num(b)} = {num(t // b)} groups of {num(b)} {f['per']}.",
            f"Each group gives {num(a)} {f['what']}: {num(t // b)} × {num(a)} = {num(ans)} {f['what']}.",
        ]
        mistakes = [
            (
                a * t,
                f"this multiplies {num(a)} by {num(t)}, as if {num(a)} {f['what']} came every single {f['per'][:-1]}",
            ),
            (F(t, b), f"this counts the groups of {num(b)} {f['per']} but doesn't multiply by {num(a)}"),
            (F(b * t, a), f"this turns the rate upside down: {num(b)} {f['per']} per {num(a)} {f['what']}"),
            (a + t, f"this adds {num(a)} and {num(t)}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        r_ = rng.random()
        if r_ < 0.4:
            f = rng.choice(TOTAL_MED)
            r = rng.randint(*f["r"])
            h = rng.choice([F(3, 2), 2, F(5, 2), 3, F(7, 2), 4])
            ans = r * 60 * h
            stem = f"{f['say']} {f['q']}".format(r=num(r), h=dec(h))
            steps = [
                f"Change the hours to minutes: {dec(h)} × 60 = {num(60 * h)} minutes.",
                f"Multiply by the rate: {num(r)} × {num(60 * h)} = {num(ans)} {f['what']}.",
            ]
            mistakes = [
                (r * h, f"this multiplies by {dec(h)} without changing the hours to minutes"),
                (r * 100 * h, f"this treats each hour as 100 minutes ({dec(h)} hours as {num(100 * h)} minutes)"),
                (r * h / 60, "this divides by 60 instead of multiplying"),
            ]
            if h.denominator == 2:
                mins = 60 * (h.numerator // 2) + 50
                mistakes.append((r * mins, f"this reads {dec(h)} hours as {h.numerator // 2} hours 50 minutes"))
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        if r_ < 0.7:
            f = rng.choice(PER_HOUR_MED)
            m = rng.choice([15, 20, 30, 40, 45, 50])
            r = 60 // math.gcd(60, m) * rng.randint(2, 12)
            if r < 12:
                return None
            ans = F(r * m, 60)
            stem = f"{f['say']} {f['q']}".format(r=num(r), m=num(m))
            steps = [
                f"The rate per minute is {num(r)} ÷ 60 = {dec(F(r, 60))} {f['what']}.",
                f"Multiply by the minutes: {dec(F(r, 60))} × {num(m)} = {num(ans)} {f['what']}.",
            ]
            mistakes = [
                (r * m, f"this multiplies the rate per hour by {num(m)} minutes without changing units"),
                (F(r * m, 100), "this treats an hour as 100 minutes"),
                (F(r, 60), "this is the rate per minute, not the total"),
                (r, "this is the rate for a whole hour"),
            ]
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        f = rng.choice(DECIMAL_RATE_MED)
        u = F(rng.choice(f["u"]))
        d = F(rng.choice(f["d"])) if isinstance(f["d"], list) else F(10 * rng.randint(f["d"][0] // 10, f["d"][1] // 10))
        ans = u * d
        money_ = f["what"] == "dollars"
        stem = f"{f['say']} {f['q']}".format(u=f"{float(u):.2f}" if money_ else dec(u), d=dec(d))
        steps = [f"Multiply the rate by the amount: {dec(u)} × {dec(d)} = {dec(ans)} {f['what']}."]
        mistakes = [
            (d / u, f"this divides {dec(d)} by {dec(u)} instead of multiplying"),
            (ans * 10, "this misplaces the decimal point (10 times too big)"),
            (ans / 10, "this misplaces the decimal point (10 times too small)"),
            (u + d, f"this adds {dec(u)} and {dec(d)}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    # hard: the rate comes from a total first
    if rng.random() < 0.5:
        q, T = rng.randint(2, 12), rng.choice([2, 3, 4, 5])
        N, m = q * 60 * T, rng.choice([15, 20, 25, 35, 40, 45])
        stem = (
            f"A machine filled {num(N)} bottles in {num(T)} hours. At this rate, how many bottles will the machine "
            "fill in "
            f"{num(m)} minutes?"
        )
        ans = q * m
        steps = [
            f"The rate per hour is {num(N)} ÷ {num(T)} = {num(N // T)} bottles.",
            f"The rate per minute is {num(N // T)} ÷ 60 = {num(q)} bottles.",
            f"In {num(m)} minutes: {num(q)} × {num(m)} = {num(ans)} bottles.",
        ]
        mistakes = [
            (F(N, T) * m, f"this uses the rate per hour ({num(N // T)}) with minutes"),
            (F(N * m, 60), f"this forgets to divide by the {num(T)} hours"),
            (q, "this is the rate per minute, not the total"),
            (F(N, T), "this is the rate per hour"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    m = rng.choice([4, 5, 6, 8, 10, 12])
    rate = rng.randint(3, 25)
    N, h = rate * m, rng.choice([F(1, 2), F(3, 2), 2, F(5, 2), 3])
    ans = rate * 60 * h
    stem = (
        f"A printer printed {num(N)} pages in {num(m)} minutes. At this rate, how many pages will the printer print in "
        f"{dec(h)} {'hour' if h == 1 else 'hours'}?"
    )
    steps = [
        f"The rate is {num(N)} ÷ {num(m)} = {num(rate)} pages per minute.",
        f"{dec(h)} hours is {dec(h)} × 60 = {num(60 * h)} minutes.",
        f"Multiply: {num(rate)} × {num(60 * h)} = {num(ans)} pages.",
    ]
    mistakes = [
        (rate * h, f"this multiplies the rate per minute by {dec(h)} without changing hours to minutes"),
        (N * 60 * h, f"this multiplies the {num(N)} pages by the minutes instead of the rate"),
        (rate * 100 * h, "this treats each hour as 100 minutes"),
        (F(N, m) * 60, "this is the number of pages in one hour"),
    ]
    return numeric(fam, level, fmt, stem, ans, steps, mistakes)


def _unit_rate(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 5: a unit rate. Easy: total ÷ time. Medium: a unit change, then rounding. Hard: find the total (or the
    time) first."""
    name = rng.choice(NAMES)
    fam = "rate_problems"
    if level == "easy":
        f = rng.choice(UNIT_EASY)
        t = rng.randint(*f["t"])
        ans = rng.randint(max(2, -(-f["d"][0] // t)), max(2, f["d"][1] // t))
        d = ans * t
        stem = f"{f['say']} {f['q']}".format(n=name, d=num(d), t=num(t))
        steps = [
            f"Divide the {f['top']} by the {f['bot']}: {num(d)} ÷ {num(t)} = {num(ans)} {f['top']} per {f['bot'][:-1]}."
        ]
        mistakes = [
            (F(t, d), f"this divides the {f['bot']} by the {f['top']}, the wrong way round"),
            (d * t, f"this multiplies {num(d)} by {num(t)} instead of dividing"),
            (d, f"this is the total number of {f['top']}, not the rate"),
            (t, f"this is the number of {f['bot']}, a number from the question, not the rate"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        f = rng.choice(UNIT_MED)
        d = rng.randint(*f["d"]) if f["d"][1] < 100 else 50 * rng.randint(f["d"][0] // 50, f["d"][1] // 50)
        m = rng.randint(*f["m"])
        if f["conv"] in ("h", "min"):  # per minute (or second) -> per hour (or minute): × 60
            exact = F(d * 60, m)
            per_small = F(d, m)
            steps = [
                f"Rate per {'minute' if f['conv'] == 'h' else 'second'}: {num(d)} ÷ {num(m)} {eq(per_small)}.",
                f"There are 60 {'minutes in an hour' if f['conv'] == 'h' else 'seconds in a minute'}, so multiply by "
                "60: "
                f"{num(d)} × 60 ÷ {num(m)} {eq(exact)} {f['unit'][1]}.",
            ]
            mistakes = [
                (
                    per_small,
                    f"this divides {num(d)} by {num(m)} and stops, without changing to a rate per "
                    f"{f['unit'][0].split(' per ')[1]}",
                ),
                (F(m, d), "this divides the time by the amount, the wrong way round"),
                (F(100 * d, m), "this treats the bigger time unit as 100 of the smaller ones instead of 60"),
                (F(d * m, 60), "this multiplies the amount by the time and divides by 60"),
            ]
        else:  # per hour -> per minute: ÷ 60
            exact = F(d, 60 * m)
            steps = [
                f"Rate per hour: {num(d)} ÷ {num(m)} {eq(F(d, m))}.",
                f"There are 60 minutes in an hour, so divide by 60: {show(F(d, m))} ÷ 60 {eq(exact)} {f['unit'][1]}.",
            ]
            mistakes = [
                (F(d, m), "this is the rate per hour, not per minute"),
                (F(d * 60, m), "this multiplies by 60 instead of dividing"),
                (F(d, 100 * m), "this treats an hour as 100 minutes"),
                (F(60 * m, d), "this divides the time by the amount, the wrong way round"),
            ]
        places = places_for(exact) if exact >= 1 else 2
        stem = f"{f['say'].format(d=num(d), m=num(m))} " + rounded_question(
            fmt, f["what"], f["unit"][1], f["unit"][0], places, "was"
        )
        return numeric(fam, level, fmt, stem, exact, steps, mistakes, places=places, unit=f["unit"][1])
    if rng.random() < 0.5:
        k, A = rng.randint(2, 5), 10 * rng.randint(20, 45)
        h = rng.choice([F(5, 2), 3, F(7, 2), 4, F(9, 2), 5, 6, F(15, 2)])
        ans = k * A / h
        stem = (
            f"{name} painted {num(k)} rooms in {dec(h)} hours. Each room has {num(A)} square feet of wall. What was "
            f"{name}'s average painting rate, in square feet per hour?"
        )
        steps = [
            f"Total wall area: {num(k)} × {num(A)} = {num(k * A)} square feet.",
            f"Divide by the time: {num(k * A)} ÷ {dec(h)} {eq(ans)} square feet per hour.",
        ]
        mistakes = [
            (A / h, "this uses the wall area of only one room"),
            (k * A, "this is the total wall area; it still needs dividing by the time"),
            (k / h, "this is the number of rooms per hour, not square feet per hour"),
            (h / k * A, "this divides the hours by the rooms, the wrong way round"),
        ]
        return numeric("rate_problems", level, fmt, stem, ans, steps, mistakes)
    for _ in range(50):
        h1, h2 = rng.choice([2, 3, 4]), rng.choice([F(3, 2), F(5, 2), 3, 5])
        r1, r2 = rng.randint(15, 45), rng.randint(15, 45)
        p1, p2 = r1 * h1, r2 * h2
        if p2.denominator == 1 and r1 != r2 and h1 != h2:
            break
    ans = (p1 + p2) / (h1 + h2)
    stem = (
        f"{name} read {num(p1)} pages on Saturday in {dec(h1)} hours and {num(p2)} pages on Sunday in {dec(h2)} hours. "
        f"What was {name}'s average reading rate for the two days, in pages per hour?"
    )
    steps = [
        f"Total pages: {num(p1)} + {num(p2)} = {num(p1 + p2)}. Total time: {dec(h1)} + {dec(h2)} = {dec(h1 + h2)} "
        "hours.",
        f"Divide: {num(p1 + p2)} ÷ {dec(h1 + h2)} {eq(ans)} pages per hour.",
    ]
    mistakes = [
        (
            (F(r1) + r2) / 2,
            f"this averages the two days' rates ({num(r1)} and {num(r2)}), which ignores that the times differ",
        ),
        (r1, "this is Saturday's rate only"),
        (r2, "this is Sunday's rate only"),
        ((p1 + p2) / h1, "this divides the total pages by Saturday's hours only"),
    ]
    return numeric("rate_problems", level, fmt, stem, ans, steps, mistakes, gap=0.02)


def _time_needed(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 6: the time (or amount) needed. Easy: total ÷ rate, or a proportion. Medium: a unit change first, a
    decimal answer, or only part of the job left. Hard: build the rate first ('3 liters every 8 minutes')."""
    name = rng.choice(NAMES)
    fam = "rate_problems"
    if level == "easy":
        if rng.random() < 0.5:
            r = rng.randint(8, 40)
            t = rng.choice([4, 5, 8, 10, 12, 15, 16, 20, 25])
            N = r * t
            stem = (
                f"A printer prints {num(r)} pages per minute. How many minutes will it take the printer to print "
                f"{num(N)} pages?"
            )
            steps = [f"Divide the pages by the rate: {num(N)} ÷ {num(r)} = {num(t)} minutes."]
            mistakes = [
                (F(r, N), f"this divides {num(r)} by {num(N)}, the wrong way round"),
                (N * r, "this multiplies instead of dividing"),
                (N - r, f"this subtracts {num(r)} from {num(N)}"),
                (N + r, f"this adds {num(r)} and {num(N)}"),
            ]
            return numeric(fam, level, fmt, stem, t, steps, mistakes)
        a = rng.randint(2, 5)
        b = rng.choice([12, 18, 24, 30, 36])
        c = b * rng.randint(2, 6)
        ans = F(a * c, b)
        stem = (
            f"A recipe uses {num(a)} cups of flour to make {num(b)} cookies. At this rate, how many cups of flour does "
            f"a cook need to make {num(c)} cookies?"
        )
        steps = [
            f"{num(c)} cookies is {num(c)} ÷ {num(b)} = {num(c // b)} times the recipe.",
            f"So the flour is {num(c // b)} × {num(a)} = {num(ans)} cups.",
        ]
        mistakes = [
            (F(b * c, a), f"this sets up the proportion upside down ({num(b)} cookies per {num(a)} cups)"),
            (c - b + a, f"this adds the {num(c - b)} extra cookies to the {num(a)} cups"),
            (F(c, b), "this is how many times the recipe is made, not the cups of flour"),
            (a * c, f"this multiplies the {num(a)} cups by {num(c)} cookies"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        r_ = rng.random()
        if r_ < 0.35:
            r = rng.choice([4, 5, 6, 8, 10, 12, 15])
            h = rng.choice([F(3, 2), 2, F(5, 2), 3, 4, 5])
            N = r * 60 * h
            stem = (
                f"A garden hose fills a pool at a rate of {num(r)} gallons per minute. How many hours will it take the "
                "hose "
                f"to fill the pool with {num(N)} gallons of water?"
            )
            steps = [
                f"Minutes needed: {num(N)} ÷ {num(r)} = {num(N / r)} minutes.",
                f"Change to hours: {num(N / r)} ÷ 60 = {dec(h)} hours.",
            ]
            mistakes = [
                (N / r, "this is the time in minutes; the question asks for hours"),
                (N / r / 100, "this treats an hour as 100 minutes"),
                (N / r * 60, "this multiplies by 60 instead of dividing"),
                (N * r / 60, "this multiplies by the rate instead of dividing by it"),
            ]
            return numeric(fam, level, fmt, stem, h, steps, mistakes)
        if r_ < 0.65:
            r = rng.choice([8, 16, 24, 32, 40, 12, 20])
            N = r * rng.randint(5, 30) + rng.choice([r // 2, r // 4, 3 * r // 4])
            ans = F(N, r)
            stem = (
                f"A machine makes {num(r)} parts per minute. How many minutes will it take the machine to make "
                f"{num(N)} parts?"
            )
            steps = [f"Divide the parts by the rate: {num(N)} ÷ {num(r)} = {dec(ans)} minutes."]
            q, rem = divmod(N, r)
            mistakes = [
                (F(r, N), f"this divides {num(r)} by {num(N)}, the wrong way round"),
                (N * r, "this multiplies instead of dividing"),
                (
                    F(f"{q}.{rem}"),
                    f"this writes the remainder after a decimal point: {num(N)} ÷ {num(r)} is {q} remainder {rem}, "
                    f"which is {dec(ans)}, not {q}.{rem}",
                ),
                (math.floor(ans), "this drops the part of a minute"),
            ]
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        r = rng.randint(12, 40)
        P, left = r * rng.randint(2, 8), r * rng.randint(3, 10)
        N = P + left
        ans = F(left, r)
        stem = (
            f"{name} needs to pack {num(N)} boxes and has already packed {num(P)} of them. {name} packs {num(r)} boxes "
            "per hour. At this rate, how many more hours will it take " + name + " to finish?"
        )
        steps = [
            f"Boxes left: {num(N)} {MINUS} {num(P)} = {num(left)}.",
            f"Divide by the rate: {num(left)} ÷ {num(r)} = {num(ans)} hours.",
        ]
        mistakes = [
            (F(N, r), "this is the time for all the boxes, including the ones already packed"),
            (F(P, r), "this is the time it took to pack the boxes already done"),
            (F(N + P, r), "this adds the packed boxes instead of subtracting them"),
            (left * r, "this multiplies the boxes left by the rate"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    a, b = rng.choice([(3, 8), (2, 5), (3, 4), (4, 6), (5, 12), (2, 3), (6, 10)])
    hrs = rng.choice([F(1, 2), 1, F(3, 2), 2, F(5, 2), 3, 4])
    A = F(a * 60 * hrs, b)
    if A.denominator != 1:
        return None
    stem = (
        f"A leaky pipe drips {num(a)} liters of water every {num(b)} minutes. At this rate, how many hours will it "
        "take "
        f"for {num(A)} liters of water to drip from the pipe?"
    )
    steps = [
        f"{num(A)} liters is {num(A)} ÷ {num(a)} = {num(A / a)} groups of {num(a)} liters.",
        f"Each group takes {num(b)} minutes: {num(A / a)} × {num(b)} = {num(A * b / a)} minutes.",
        f"Change to hours: {num(A * b / a)} ÷ 60 = {dec(hrs)} hours.",
    ]
    mistakes = [
        (A * b / a, "this is the time in minutes; the question asks for hours"),
        (A / a, f"this counts the groups of {num(a)} liters but doesn't multiply by {num(b)} minutes"),
        (A * b / a / 100, "this treats an hour as 100 minutes"),
        (A * a / b / 60, f"this turns the rate upside down ({num(b)} liters every {num(a)} minutes)"),
    ]
    return numeric(fam, level, fmt, stem, hrs, steps, mistakes)


VARIANTS["rate_problems"] = {
    "easy": [("total", 1, 0.6), ("unit", 1, 0.1), ("time", 1, 0.5)],
    "medium": [("total", 1, 0.6), ("unit", 1, 0.75), ("time", 1, 0.5)],
    "hard": [("total", 1, 0.6), ("unit", 1, 0.5), ("time", 1, 0.5)],
}


def rate_problems(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Types 4-6: a total from a rate, a unit rate, or the time (or amount) needed."""
    kind, fmt = pick(rng, "rate_problems", level, fmt)
    return retry({"total": _total, "unit": _unit_rate, "time": _time_needed}[kind], rng, level, fmt)


# ----------------------------------------------------------------------------- expressions with letters


def cx(c, letters: str) -> str:
    """A coefficient times letters: cx(5, 'p') -> '5p'; cx(F(7, 3), 'm') -> '7m/3'; cx(F(1, 20), 'n') -> 'n/20';
    cx(F('0.024'), 'dw') -> '0.024dw' (a terminating decimal stays a decimal when asked: pass a str)."""
    if isinstance(c, str):
        return f"{c}{letters}"
    c = Fraction(c)
    top = "" if c.numerator == 1 else num(c.numerator)
    body = f"{top}{letters}"
    return body if c.denominator == 1 else f"{body}/{num(c.denominator)}"


# ----------------------------------------------------------------------------- 3. rates with letters (type 7)


def letter_rates(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Type 7 (multiple choice only): a rate with letters. Easy: one rate or a proportion. Medium: one machine a
    multiple of another, or a price with a letter. Hard: all letters with a time-unit change, a speed that is a
    multiple of another, or a leak over days in liters."""
    fam = "letter_rates"
    if level == "easy":
        if rng.random() < 0.5:
            t = rng.randint(5, 30)
            subject, verb, unit = rng.choice(
                [("printer", "prints", "pages"), ("machine", "fills", "bottles"), ("pump", "moves", "gallons of water")]
            )
            stem = (
                f"A {subject} {verb} p {unit} per minute. Which expression represents the number of {unit} the "
                f"{subject} {verb[:-1] if verb.endswith('s') else verb} in {t} minutes?"
            )
            stem = stem.replace(f"the {subject} {verb[:-1]} in", f"the {subject} {verb} in")
            key = cx(t, "p")
            steps = [f"Each minute gives p {unit}, so {t} minutes give {t} × p = {key} {unit}."]
            mistakes = [
                (f"p/{t}", f"this divides p by {t} instead of multiplying"),
                (f"{t}/p", f"this divides {t} by p; that would be minutes per {unit[:-1]}, not {unit}"),
                (f"p + {t}", f"this adds {t} instead of multiplying by {t}"),
            ]
            return _text_item(fam, level, stem, key, steps, mistakes)
        while True:
            a, b = rng.randint(2, 6), rng.randint(3, 12)
            if b != a and F(b, a) != F(a, b) and a * b != b:
                break
        what = rng.choice(
            [
                ("car travels m miles", "miles the car travels", "hours"),
                ("machine makes m toys", "toys the machine makes", "minutes"),
                ("baker frosts m cupcakes", "cupcakes the baker frosts", "minutes"),
            ]
        )
        stem = (
            f"A {what[0]} in {a} {what[2]}. At this rate, which expression represents the number of {what[1]} in "
            f"{b} {what[2]}?"
        )
        key = cx(F(b, a), "m")
        steps = [f"Each {what[2][:-1]} gives m/{a}, so {b} {what[2]} give {b} × m/{a} = {key}."]
        mistakes = [
            (cx(F(a, b), "m"), f"this flips the ratio: it uses {a}/{b} instead of {b}/{a}"),
            (
                f"m + {b - a}" if b > a else f"m {MINUS} {a - b}",
                f"this adds the difference in {what[2]} instead of scaling",
            ),
            (cx(b, "m"), f"this multiplies by {b} but forgets that m took {a} {what[2]}"),
            (cx(a * b, "m"), f"this multiplies by both {a} and {b}"),
        ]
        return _text_item(fam, level, stem, key, steps, mistakes)
    if level == "medium":
        if rng.random() < 0.6:
            c, h = rng.randint(2, 5), rng.randint(2, 8)
            stem = (
                f"Machine A makes k parts per hour. Machine B makes {c} times as many parts per hour as machine A. "
                "Which "
                f"expression represents the total number of parts both machines make in {h} hours?"
            )
            key = cx((c + 1) * h, "k")
            steps = [
                f"Machine B makes {cx(c, 'k')} parts per hour, so together they make k + {cx(c, 'k')} = "
                f"{cx(c + 1, 'k')} per hour.",
                f"In {h} hours: {h} × {cx(c + 1, 'k')} = {key}.",
            ]
            mistakes = [
                (cx(c * h, "k"), "this counts only machine B"),
                (cx(c + 1, "k"), f"this is the number for one hour, not {h} hours"),
                (f"{cx(2 * h, 'k')} + {c * h}", f'this reads "{c} times as many" as "{c} more"'),
                (cx(h, "k"), "this counts only machine A"),
            ]
            return _text_item(fam, level, stem, key, steps, mistakes)
        P, q = rng.choice([10, 12, 15, 18, 20, 24]), rng.randint(3, 9)
        stem = (
            f"A store sells a pack of n notebooks for ${P}. At this price per notebook, which expression represents "
            "the "
            f"cost, in dollars, of {q} notebooks?"
        )
        key = f"{num(P * q)}/n"
        steps = [f"One notebook costs {P}/n dollars, so {q} notebooks cost {q} × {P}/n = {key} dollars."]
        mistakes = [
            (cx(F(q, P), "n"), f"this uses n/{P}, notebooks per dollar, as the price"),
            (cx(P * q, "n"), "this multiplies by n instead of dividing by it"),
            (f"{num(P)}/({cx(q, 'n')})", f"this divides by {q} instead of multiplying"),
            (f"n/{num(P * q)}", "this flips the price upside down"),
        ]
        return _text_item(fam, level, stem, key, steps, mistakes)
    r_ = rng.random()
    if r_ < 0.4:
        stem = (
            "A machine fills b bottles every m minutes. At this rate, which expression represents the number of "
            "bottles "
            "the machine fills in h hours?"
        )
        key = "60bh/m"
        steps = [
            "The rate is b/m bottles per minute.",
            "h hours is 60h minutes, so the machine fills 60h × b/m = 60bh/m bottles.",
        ]
        mistakes = [
            ("bh/m", "this uses h hours as if they were h minutes"),
            ("60mh/b", "this turns the rate upside down (m/b is minutes per bottle)"),
            ("bh/(60m)", "this divides by 60 instead of multiplying"),
            ("60bm/h", "this divides by the hours instead of multiplying"),
        ]
        return _text_item(fam, level, stem, key, steps, mistakes)
    if r_ < 0.7:
        c = rng.choice([2, 3, 4, 5])
        stem = (
            f"Car A travels at a constant speed of r miles per hour. Car B travels at a constant speed that is {c} "
            "times "
            "car A's speed. Which expression represents the number of hours car B takes to travel d miles?"
        )
        key = f"d/({cx(c, 'r')})"
        steps = [
            f"Car B's speed is {cx(c, 'r')} miles per hour.",
            f"Time = distance ÷ speed = d ÷ {cx(c, 'r')} = {key}.",
        ]
        mistakes = [
            (cx(c, "d") + "/r", f"this puts the {c} on top: it treats car B as {c} times slower"),
            ("d/r", "this is car A's time"),
            (f"{cx(c, 'r')}/d", "this divides the speed by the distance, the wrong way round"),
            (f"d/(r + {c})", f'this reads "{c} times" as "{c} more miles per hour"'),
        ]
        return _text_item(fam, level, stem, key, steps, mistakes)
    stem = (
        "A leaky faucet drips w milliliters of water per hour. Which expression represents the number of liters of "
        "water that drip from the faucet in d days? (1 liter = 1,000 milliliters)"
    )
    key = cx("0.024", "dw")
    steps = [
        "In one day the faucet drips 24w milliliters, so in d days it drips 24dw milliliters.",
        "Divide by 1,000 to change to liters: 24dw ÷ 1,000 = 0.024dw.",
    ]
    mistakes = [
        (cx(24, "dw"), "this is the amount in milliliters; it still needs dividing by 1,000"),
        (cx("0.001", "dw"), "this leaves out the 24 hours in each day"),
        (cx(24_000, "dw"), "this multiplies by 1,000 instead of dividing"),
        (cx("0.24", "dw"), "this divides by 100 instead of 1,000"),
    ]
    return _text_item(fam, level, stem, key, steps, mistakes)


# ----------------------------------------------------------------------------- 4. multi-step rates (type 8)

CURRENCIES = [
    ("euros", ["0.85", "0.9", "0.92"]),
    ("Canadian dollars", ["1.35", "1.4", "1.25"]),
    ("Mexican pesos", ["17", "18", "20"]),
]


def _multi_easy(rng: random.Random, fmt: str) -> MathItem | None:
    name = rng.choice(NAMES)
    fam, level = "multi_step_rate", "easy"
    r_ = rng.random()
    if r_ < 0.34:
        L = rng.choice([6, 8, 9, 10, 15, 16, 18])
        n = rng.randint(8, 40)
        if (L * n) % 12:
            return None
        ans = F(L * n, 12)
        stem = (
            f"Each tile in a row is {L} inches long. The row has {n} tiles laid end to end. What is the length of the "
            "row, in feet?"
        )
        steps = [
            f"Length in inches: {L} × {n} = {num(L * n)} inches.",
            f"12 inches = 1 foot, so divide by 12: {num(L * n)} ÷ 12 = {num(ans)} feet.",
        ]
        mistakes = [
            (L * n, "this is the length in inches; it still needs changing to feet"),
            (L * n * 12, "this multiplies by 12 instead of dividing"),
            (F(L * n, 36), "this divides by 36, which gives yards"),
            (F(L * n, 3), "this divides by 3, the number of feet in a yard"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if r_ < 0.67:
        p = F(rng.choice(["1.25", "1.75", "2.40", "3.50", "4.80", "2.25", "1.50"]))
        k = rng.randint(2, 12)
        t = rng.choice([4, 5, 6, 8, 10])
        if (k * p).denominator != 1:
            return None
        base = k * p
        ans = base * (100 + t) / 100
        item_ = rng.choice(["apples", "potatoes", "grapes", "carrots"])
        stem = (
            f"{name} buys {k} pounds of {item_} for ${float(p):.2f} per pound. A sales tax of {t}% is added to the "
            f"price. What is the total cost, in dollars, including tax?"
        )
        steps = [
            f"Price before tax: {k} × {dec(p)} = {dec(base)} dollars.",
            f"Add {t}%: {dec(base)} × {dec(F(100 + t, 100))} = {dec(ans)} dollars.",
        ]
        mistakes = [
            (base, "this leaves out the tax"),
            (base + t, f"this adds {t} dollars instead of {t}%"),
            (base * t / 100, "this is the tax alone"),
            (base * (100 - t) / 100, "this subtracts the tax instead of adding it"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    cur, rates = rng.choice(CURRENCIES)
    r = F(rng.choice(rates))
    D = rng.choice([100, 150, 200, 250, 300, 400, 500])
    t = rng.choice([2, 3, 4, 5])
    got = D * r
    ans = got * (100 - t) / 100
    stem = (
        f"{name} exchanges {D} US dollars for {cur} at a rate of {dec(r)} {cur} per US dollar. The exchange office "
        "keeps a "
        f"fee of {t}% of the {cur}. How many {cur} does {name} receive?"
    )
    steps = [
        f"Convert: {D} × {dec(r)} = {dec(got)} {cur}.",
        f"Keep {100 - t}% after the fee: {dec(got)} × {dec(F(100 - t, 100))} = {dec(ans)} {cur}.",
    ]
    mistakes = [
        (got, "this leaves out the fee"),
        (got * (100 + t) / 100, "this adds the fee instead of taking it away"),
        (D * F(100 - t, 100), "this takes away the fee but never converts the dollars"),
        (got * t / 100, "this is the fee alone"),
        (F(D) / r, f"this divides by {dec(r)} instead of multiplying"),
    ]
    return numeric(fam, level, fmt, stem, ans, steps, mistakes)


def _multi_medium(rng: random.Random, fmt: str) -> MathItem | None:
    fam, level = "multi_step_rate", "medium"
    r_ = rng.random()
    if r_ < 0.4:
        m = rng.choice([24, 25, 28, 30, 32, 35, 40])
        p = F(rng.choice(["3.20", "3.50", "3.60", "4.00", "4.20", "3.80"]))
        g = F(rng.choice(["4", "5", "6", "7.5", "8", "10", "12"]))
        d = m * g
        ans = g * p
        stem = (
            f"A car travels {m} miles for each gallon of gas it uses. Gas costs ${float(p):.2f} per gallon. What is "
            "the "
            f"cost, in dollars, of the gas the car uses to travel {num(d)} miles?"
        )
        steps = [
            f"Gallons used: {num(d)} ÷ {m} = {dec(g)} gallons.",
            f"Cost: {dec(g)} × {dec(p)} = {dec(ans)} dollars.",
        ]
        mistakes = [
            (g, "this is the number of gallons, not the cost"),
            (d * p, f"this multiplies the miles by the price, leaving out the {m} miles per gallon"),
            (g / p, "this divides the gallons by the price instead of multiplying"),
            (m * p, f"this multiplies {m} by the price; that is the cost of {m} gallons"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if r_ < 0.7:
        g = rng.randint(2, 10)
        s = rng.choice([8, 12, 16])
        if (g * 128) % s:
            return None
        ans = F(g * 128, s)
        stem = (
            f"A restaurant made {g} gallons of soup. Each bowl holds {s} fluid ounces of soup. How many bowls can the "
            "restaurant fill with the soup? (1 gallon = 128 fluid ounces)"
        )
        steps = [f"Fluid ounces of soup: {g} × 128 = {num(g * 128)}.", f"Bowls: {num(g * 128)} ÷ {s} = {num(ans)}."]
        mistakes = [
            (g * 128, "this is the soup in fluid ounces; it still needs dividing by the bowl size"),
            (F(128, s), "this is the number of bowls in one gallon"),
            (F(g, s), "this divides the gallons by the bowl size without changing gallons to fluid ounces"),
            (g * 128 * s, "this multiplies by the bowl size instead of dividing"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    L = rng.randint(2, 12)
    ml = rng.choice([200, 250, 400, 500])
    if (L * 1000) % ml:
        return None
    ans = F(L * 1000, ml)
    stem = (
        f"A school kitchen has {L} liters of juice. Each cup holds {ml} milliliters of juice. How many cups can the "
        "kitchen fill with the juice?"
    )
    steps = [
        f"1 liter = 1,000 milliliters, so the juice is {L} × 1,000 = {num(L * 1000)} milliliters.",
        f"Cups: {num(L * 1000)} ÷ {ml} = {num(ans)}.",
    ]
    mistakes = [
        (L * 1000, "this is the juice in milliliters; it still needs dividing by the cup size"),
        (F(1000, ml), "this is the number of cups in one liter"),
        (F(L * 100, ml), "this uses 100 milliliters in a liter instead of 1,000"),
        (F(L * 10000, ml), "this uses 10,000 milliliters in a liter instead of 1,000"),
    ]
    return numeric(fam, level, fmt, stem, ans, steps, mistakes)


def _multi_hard(rng: random.Random, fmt: str) -> MathItem | None:
    fam, level = "multi_step_rate", "hard"
    a = F(rng.choice(["1", "1.5", "2", "3", "2.5"]))
    b = rng.choice([2, 3, 4, 5, 6])
    c = rng.choice([250, 300, 500, 750])
    per_s = a * 1000 / c / b
    ans = per_s * 3600
    if ans.denominator != 1 or ans > 99999:
        return None
    stem = (
        f"A machine pours {dec(a)} liters of juice into bottles every {b} seconds. Each bottle holds {c} milliliters. "
        f"At this rate, how many bottles does the machine fill in one hour?"
    )
    steps = [
        f"{dec(a)} liters is {dec(a * 1000)} milliliters, which fills {dec(a * 1000)} ÷ {c} {eq(a * 1000 / c)} "
        "bottles.",
        f"That happens every {b} seconds, and an hour has 3,600 seconds: 3,600 ÷ {b} = {num(F(3600, b))} times.",
        f"Bottles per hour: {show(a * 1000 / c)} × {num(F(3600, b))} {eq(ans)}.",
    ]
    mistakes = [
        (per_s * 60, "this is the number of bottles per minute"),
        (a * 1000 / c * 3600, f"this leaves out the {b} seconds: it fills bottles every second"),
        (a * 3600 / b, "this is the number of liters per hour, not bottles"),
        (a * 100 / c * 3600 / b, "this uses 100 milliliters in a liter instead of 1,000"),
        (per_s, "this is the number of bottles per second"),
    ]
    return numeric(fam, level, fmt, stem, ans, steps, mistakes)


def _multi_letters(rng: random.Random, fmt: str) -> MathItem:
    stem = (
        "A printer prints p pages per minute, and the ink for each page costs c cents. Which expression represents the "
        "cost of ink, in dollars, for h hours of printing? (100 cents = 1 dollar)"
    )
    key = "3chp/5"
    steps = [
        "In h hours the printer runs 60h minutes and prints 60hp pages.",
        "The ink costs 60hp × c = 60chp cents.",
        "Divide by 100 for dollars: 60chp/100 = 3chp/5.",
    ]
    mistakes = [
        ("60chp", "this is the cost in cents, not dollars"),
        ("chp/100", "this leaves out the 60 minutes in each hour"),
        ("5chp/3", "this multiplies by 100 and divides by 60, both the wrong way round"),
        ("6,000chp", "this multiplies by 100 instead of dividing"),
    ]
    return _text_item("multi_step_rate", "hard", stem, key, steps, mistakes)


VARIANTS["multi_step_rate"] = {
    "easy": [("easy", 1, 0.1)],
    "medium": [("medium", 1, 0.5)],
    "hard": [("hard", 2, 0.3), ("letters", 1, 0.0)],
}


def multi_step_rate(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Type 8: several steps. Easy: a count and a unit change, or a price and a percent fee. Medium: two rates in a
    chain, or a supply changed into a container's unit, then divided. Hard: three steps, or letters."""
    kind, fmt = pick(rng, "multi_step_rate", level, fmt)
    if kind == "letters":
        return _multi_letters(rng, fmt)
    make = {"easy": _multi_easy, "medium": _multi_medium, "hard": _multi_hard}[kind]
    return retry(make, rng, fmt)


# ----------------------------------------------------------------------------- 5. comparing two multipliers (type 9)

FRACTION_PAIRS = [
    (F(3, 8), F(1, 6)),
    (F(2, 5), F(1, 4)),
    (F(1, 3), F(1, 5)),
    (F(3, 4), F(1, 6)),
    (F(5, 8), F(1, 4)),
    (F(2, 3), F(1, 4)),
    (F(3, 5), F(1, 3)),
]
GROUPS = [
    dict(
        say="A school has {N} students. Of these students, {f1} walk to school and {f2} ride a bike to school.",
        q="How many more students walk to school than ride a bike?",
        a="students who walk",
        b="students who ride a bike",
        total="students",
    ),
    dict(
        say="A bookstore had {N} books on sale. Of these books, {f1} were sold on Saturday and {f2} were sold on "
        "Sunday.",
        q="How many more books did the bookstore sell on Saturday than on Sunday?",
        a="books sold on Saturday",
        b="books sold on Sunday",
        total="books",
    ),
    dict(
        say="A survey asked {N} people about their favorite season. Of these people, {f1} chose summer and {f2} "
        "chose winter.",
        q="How many more people chose summer than winter?",
        a="people who chose summer",
        b="people who chose winter",
        total="people",
    ),
]


def compare_multipliers(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "compare_multipliers", level, fmt)
    return retry(_compare, rng, level, fmt, kind)


def _compare(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 9: two multipliers of the same amount, then the difference. Easy: two fractions of a round number.
    Medium: two machines with different repeat times over the same run. Hard: a ratio comparison (two pumps), or a
    letter for the starting amount."""
    fam = "compare_multipliers"
    if level == "easy":
        f1, f2 = rng.choice(FRACTION_PAIRS)
        g = rng.choice(GROUPS)
        lcm = math.lcm(f1.denominator, f2.denominator)
        N = lcm * rng.randint(max(1, 120 // lcm), 1200 // lcm)
        if N % 10:
            return None
        a, b = f1 * N, f2 * N
        ans = a - b
        stem = f"{g['say']} {g['q']}".format(N=num(N), f1=num(f1), f2=num(f2))
        steps = [
            f"{num(f1)} of {num(N)} is {num(a)} {g['a']}.",
            f"{num(f2)} of {num(N)} is {num(b)} {g['b']}.",
            f"The difference is {num(a)} {MINUS} {num(b)} = {num(ans)}.",
        ]
        lcm = math.lcm(f1.denominator, f2.denominator)
        mistakes = [
            (a, f"this is the number of {g['a']}, not how many more"),
            (b, f"this is the number of {g['b']}"),
            (a + b, "this adds the two groups instead of subtracting"),
            (
                N * F(f1.numerator - f2.numerator, lcm),
                f"this subtracts the numerators over {lcm} without first rewriting the fractions with that denominator",
            ),
            (N - a - b, f"this is the number of {g['total']} in neither group"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        T = rng.choice([10, 15, 20, 30, 45, 60])
        secs = 60 * T
        options = [p for p in range(4, 61) if secs % p == 0]
        p1, p2 = sorted(rng.sample(options, 2))
        if p2 - p1 < 3 or secs % (p2 - p1):
            return None
        a, b = secs // p1, secs // p2
        ans = a - b
        stem = (
            f"Machine A finishes a part every {p1} seconds, and machine B finishes a part every {p2} seconds. Both "
            f"machines start at the same time and run for {T} minutes. How many more parts does machine A finish than "
            f"machine B?"
        )
        steps = [
            f"{T} minutes is {T} × 60 = {num(secs)} seconds.",
            f"Machine A: {num(secs)} ÷ {p1} = {num(a)} parts. Machine B: {num(secs)} ÷ {p2} = {num(b)} parts.",
            f"Difference: {num(a)} {MINUS} {num(b)} = {num(ans)}.",
        ]
        mistakes = [
            (a, "this is machine A's total, not how many more"),
            (b, "this is machine B's total"),
            (
                F(secs, p2 - p1),
                f"this divides by the difference in times ({p2 - p1} seconds), which doesn't count parts",
            ),
            (a + b, "this adds the two totals"),
            (F(T, p1) - F(T, p2), "this uses minutes as if they were seconds"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "letters":
        f1, f2 = rng.choice(FRACTION_PAIRS)
        stem = (
            f"A school has n students. Of these students, {num(f1)} walk to school and {num(f2)} ride a bike to "
            "school. "
            "Which expression represents how many more students walk to school than ride a bike?"
        )
        key = cx(f1 - f2, "n")
        steps = [
            f"Walkers: {cx(f1, 'n')}. Bike riders: {cx(f2, 'n')}.",
            f"Difference: {cx(f1, 'n')} {MINUS} {cx(f2, 'n')} = {key}.",
        ]
        lcm = math.lcm(f1.denominator, f2.denominator)
        wrong_sub = F(f1.numerator - f2.numerator, lcm)
        mistakes = [
            (cx(f1 + f2, "n"), "this adds the two groups instead of subtracting"),
            (cx(f1, "n"), "this is the number of students who walk"),
        ]
        if 0 < wrong_sub != f1 - f2:
            mistakes.append(
                (cx(wrong_sub, "n"), f"this subtracts the numerators over {lcm} without rewriting the fractions first")
            )
        mistakes += [
            (cx(1 - f1 - f2, "n"), "this is the number of students in neither group"),
            (cx(f2, "n"), "this is the number of students who ride a bike"),
        ]
        return _text_item(fam, level, stem, key, steps, mistakes)
    a, b = sorted(rng.sample([2, 3, 4, 5, 6, 8, 10, 12], 2))
    k = rng.randint(2, 9)
    ans = F(k * b, a)
    stem = (
        f"Pump A can fill a tank in {a} hours, and pump B can fill the same size tank in {b} hours. In the time it "
        "takes "
        f"pump B to fill {k} tanks, how many tanks can pump A fill?"
    )
    steps = [
        f"Pump B fills {k} tanks in {k} × {b} = {k * b} hours.",
        f"In {k * b} hours, pump A fills {k * b} ÷ {a} {eq(ans)} tanks.",
    ]
    mistakes = [
        (F(k * a, b), "this flips the comparison: it treats pump A as the slower pump"),
        (k * b, "this is the number of hours, not tanks"),
        (F(b, a), f"this compares the pumps for one tank but leaves out the {k} tanks"),
        (k + b - a, f"this adds the {b - a}-hour difference to the {k} tanks"),
    ]
    return numeric(fam, level, fmt, stem, ans, steps, mistakes)


VARIANTS["compare_multipliers"] = {
    "easy": [("numbers", 1, 0.1)],
    "medium": [("numbers", 1, 0.75)],
    "hard": [("numbers", 1, 0.5), ("letters", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 6. density per area (type 10)


def density_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "density_area", level, fmt)
    make = {
        "easy": _density_easy,
        "unused": _density_unused,
        "change": _density_change,
        "ratio": _density_ratio,
        "split": _density_split,
        "formula": _density_formula,
    }[kind]
    return retry(make, rng, fmt)


def _density_easy(rng: random.Random, fmt: str) -> MathItem | None:
    fam, level = "density_area", "easy"
    r_ = rng.random()
    if r_ < 0.4:
        D, A = 10 * rng.randint(5, 60), rng.randint(12, 80)
        ans = D * A
        stem = (
            f"The population density of a county is {num(D)} people per square mile. The county has an area of {A} "
            f"square miles. What is the population of the county?"
        )
        steps = [f"Population = density × area = {num(D)} × {A} = {num(ans)} people."]
        mistakes = [
            (F(D, A), "this divides the density by the area instead of multiplying"),
            (D + A, "this adds the density and the area"),
            (D, "this is the number of people in one square mile"),
            (F(A, D), "this divides the area by the density"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if r_ < 0.75:
        A = rng.choice([8, 12, 15, 16, 20, 24, 25, 40, 50])
        per = rng.randint(15, 90)
        N = A * per
        stem = f"A park has {num(N)} trees on {A} acres of land. What is the number of trees per acre in the park?"
        steps = [f"Trees per acre = trees ÷ acres = {num(N)} ÷ {A} = {num(per)}."]
        mistakes = [
            (F(A, N), "this divides the acres by the trees, the wrong way round"),
            (N * A, "this multiplies instead of dividing"),
            (N - A, "this subtracts the acres from the trees"),
            (N, "this is the total number of trees"),
        ]
        return numeric(fam, level, fmt, stem, per, steps, mistakes)
    D = rng.choice([4, 5, 8, 10, 20, 25])
    A = rng.randint(15, 120)
    N = D * A
    stem = (
        f"A farmer plants {num(N)} seedlings at a density of {D} seedlings per square meter. How many square meters of "
        f"land do the seedlings cover?"
    )
    steps = [f"Area = seedlings ÷ density = {num(N)} ÷ {D} = {num(A)} square meters."]
    mistakes = [
        (N * D, "this multiplies instead of dividing"),
        (F(D, N), "this divides the density by the seedlings, the wrong way round"),
        (N - D, "this subtracts the density from the seedlings"),
        (N + D, "this adds the density and the seedlings"),
    ]
    return numeric(fam, level, fmt, stem, A, steps, mistakes)


def _density_unused(rng: random.Random, fmt: str) -> MathItem | None:
    T = rng.randint(60, 240)
    U = rng.randint(8, T // 4)
    D = 10 * rng.randint(20, 60)
    ans = (T - U) * D
    stem = (
        f"A farm has a total area of {T} acres, and {U} acres of the farm is a pond. The farmer plants {num(D)} trees "
        "per "
        f"acre on the rest of the farm. How many trees does the farmer plant?"
    )
    steps = [f"Land that can be planted: {T} {MINUS} {U} = {T - U} acres.", f"Trees: {T - U} × {num(D)} = {num(ans)}."]
    mistakes = [
        (T * D, "this plants trees on the whole farm, pond included"),
        (U * D, "this is the number for the pond's area only"),
        (T * D - U, f"this subtracts the {U} acres from the number of trees instead of from the area"),
        (T - U, "this is the area that can be planted, not the number of trees"),
        ((T + U) * D, "this adds the pond's area instead of subtracting it"),
    ]
    return numeric("density_area", "medium", fmt, stem, ans, steps, mistakes)


def _density_change(rng: random.Random, fmt: str) -> MathItem | None:
    A = rng.randint(20, 90)
    D1 = 50 * rng.randint(20, 60)
    D2 = D1 + 25 * rng.randint(4, 30)
    ans = (D2 - D1) * A
    y1, y2 = rng.choice([(2000, 2020), (1990, 2010), (2005, 2025)])
    stem = (
        f"A city has an area of {A} square miles. In {y1}, the city's population density was {num(D1)} people per "
        f"square mile. In {y2}, it was {num(D2)} people per square mile. By how many people did the city's population "
        f"increase from {y1} to {y2}?"
    )
    steps = [
        f"The density went up by {num(D2)} {MINUS} {num(D1)} = {num(D2 - D1)} people per square mile.",
        f"Over {A} square miles: {num(D2 - D1)} × {A} = {num(ans)} people.",
    ]
    mistakes = [
        (D2 * A, f"this is the population in {y2}, not the increase"),
        (D1 * A, f"this is the population in {y1}"),
        (D2 - D1, "this is the change in density, not in population"),
        ((D1 + D2) * A, "this adds the two populations"),
        (F(D2, D1) * A, "this divides the densities instead of subtracting them"),
    ]
    return numeric("density_area", "medium", fmt, stem, ans, steps, mistakes)


def _density_ratio(rng: random.Random, fmt: str) -> MathItem | None:
    a, b = rng.choice([(5, 2), (3, 2), (4, 3), (5, 3), (7, 4), (2, 1), (3, 1)])
    w = b * F(rng.choice(["0.5", "1", "1.5", "2", "2.5", "3"]))
    length = w * a / b
    area = length * w
    D = 50 * rng.randint(10, 40)
    ans = area * D
    if ans.denominator != 1:
        return None
    stem = (
        f"A town is shaped like a rectangle. The ratio of the town's length to its width is {a} to {b}, and its width "
        "is "
        f"{dec(w)} {'kilometer' if w == 1 else 'kilometers'}. The town's population density is {num(D)} people per "
        "square kilometer. What is the "
        f"population of the town?"
    )
    steps = [
        f"Length: {dec(w)} × {a}/{b} = {dec(length)} kilometers.",
        f"Area: {dec(length)} × {dec(w)} = {dec(area)} square kilometers.",
        f"Population: {dec(area)} × {num(D)} = {num(ans)} people.",
    ]
    mistakes = [
        (2 * (length + w) * D, "this uses the perimeter instead of the area"),
        (w * w * D, "this squares the width, as if the town were a square"),
        (w * D, "this multiplies the density by the width only"),
        (length * D, "this multiplies the density by the length only"),
        (w * w * b / a * D, f"this uses the ratio the wrong way round (a length of {dec(w * b / a)} kilometers)"),
    ]
    return numeric("density_area", "hard", fmt, stem, ans, steps, mistakes)


def _density_split(rng: random.Random, fmt: str) -> MathItem | None:
    f = rng.choice([F(1, 4), F(1, 3), F(2, 5), F(3, 5), F(1, 5)])
    T = f.denominator * 10 * rng.randint(3, 20)
    D1, D2 = 5 * rng.randint(4, 30), 5 * rng.randint(2, 15)
    if D1 == D2:
        return None
    A1, A2 = f * T, (1 - f) * T
    ans = A1 * D1 + A2 * D2
    stem = (
        f"A county has an area of {num(T)} square miles. The northern part of the county makes up {num(f)} of its area "
        "and "
        f"has a population density of {D1} people per square mile. The rest of the county has a population density of "
        f"{D2} people per square mile. What is the population of the county?"
    )
    steps = [
        f"Northern part: {num(f)} × {num(T)} = {num(A1)} square miles, with {num(A1)} × {D1} = {num(A1 * D1)} people.",
        f"The rest: {num(T)} {MINUS} {num(A1)} = {num(A2)} square miles, with {num(A2)} × {D2} = {num(A2 * D2)} "
        "people.",
        f"Total: {num(A1 * D1)} + {num(A2 * D2)} = {num(ans)} people.",
    ]
    mistakes = [
        (T * F(D1 + D2, 2), "this averages the two densities, but the two parts aren't the same size"),
        (A1 * D1, "this is the population of the northern part only"),
        (T * D1, "this uses the northern density for the whole county"),
        (T * D2, "this uses the other density for the whole county"),
        (A2 * D2, "this is the population of the rest of the county only"),
    ]
    return numeric("density_area", "hard", fmt, stem, ans, steps, mistakes)


def _density_formula(rng: random.Random, fmt: str) -> MathItem | None:
    a, b = 2 * rng.randint(5, 30), 2 * rng.randint(5, 30)
    if a == b:
        return None
    a, b = max(a, b), min(a, b)
    h = rng.randint(6, 25)
    D = rng.choice([2, 3, 4, 5, 6])
    area = F(a + b, 2) * h
    ans = area * D
    stem = (
        f"A garden is shaped like a trapezoid. Its parallel sides are {a} meters and {b} meters long, and the distance "
        f"between them is {h} meters. The area of a trapezoid is half the sum of its parallel sides times the distance "
        f"between them. A gardener plants {D} flowers per square meter in the garden. How many flowers does the "
        f"gardener plant?"
    )
    steps = [
        f"Area: ½ × ({a} + {b}) × {h} = {num(area)} square meters.",
        f"Flowers: {num(area)} × {D} = {num(ans)}.",
    ]
    mistakes = [
        ((a + b) * h * D, "this leaves out the half in the area formula"),
        (a * b * D, "this multiplies the two parallel sides"),
        (F(a + b, 2) * D, "this leaves out the distance between the parallel sides"),
        (a * h * D, "this uses only the longer parallel side"),
        (area, "this is the area, not the number of flowers"),
    ]
    return numeric("density_area", "hard", fmt, stem, ans, steps, mistakes)


VARIANTS["density_area"] = {
    "easy": [("easy", 1, 0.15)],
    "medium": [("unused", 1, 0.5), ("change", 1, 0.5)],
    "hard": [("ratio", 1, 0.85), ("split", 1, 0.85), ("formula", 1, 0.85)],
}


def fraction_item(family: str, level: str, fmt: str, stem: str, answer, steps, mistakes, **kw) -> MathItem | None:
    """A numeric question whose answer and wrong answers may be fractions (shown as 15/8, as the SAT prints them)."""
    answer = Fraction(answer)
    if answer <= 0 or answer.denominator > 50 or (fmt == "spr" and len(mm.spr_answer(answer)) > 5):
        return None
    kept, seen = [], {answer}
    for v, why in mistakes:
        v = Fraction(v)
        if v > 0 and v not in seen and v.denominator <= 50 and v.numerator < 10_000:
            seen.add(v)
            kept.append((v, why))
    if len(kept) < (3 if fmt == "mcq" else 2):
        return None
    return MathItem(family, RATIOS, level, fmt, stem, answer, steps, kept, fractions_ok=True, **kw)


def ratio_text(a, b) -> str:
    """'2 to 3', reduced."""
    g = math.gcd(a, b)
    return f"{num(a // g)} to {num(b // g)}"


# ----------------------------------------------------------------------------- 7. mass density (type 11)

MATERIALS = [
    ("aluminum", F("2.7")),
    ("iron", F("7.9")),
    ("copper", F("8.9")),
    ("lead", F("11.3")),
    ("silver", F("10.5")),
]
WOODS = [("pine", F("0.5")), ("oak", F("0.75")), ("maple", F("0.6")), ("cedar", F("0.4")), ("balsa", F("0.2"))]


def mass_density(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "mass_density", level, fmt)
    return retry(_mass, rng, level, fmt, kind)


def _mass(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 11: mass, volume, and density of a solid. Easy: density × volume. Medium: mass ÷ volume of a cube.
    Hard: the volume from an edge or a diameter (a sphere), or back from the mass to the edge with a cube root,
    rounded."""
    fam = "mass_density"
    if level == "easy":
        wood, d = rng.choice(WOODS + MATERIALS[:2])
        V = 10 * rng.randint(3, 60)
        ans = V * d
        stem = (
            f"A block of {wood} has a volume of {num(V)} cubic centimeters. The density of {wood} is {dec(d)} grams "
            "per "
            f"cubic centimeter. What is the mass of the block, in grams?"
        )
        steps = [f"Mass = density × volume = {dec(d)} × {num(V)} = {dec(ans)} grams."]
        mistakes = [
            (V / d, "this divides the volume by the density instead of multiplying"),
            (d / V, "this divides the density by the volume"),
            (ans * 10, "this misplaces the decimal point (10 times too big)"),
            (ans / 10, "this misplaces the decimal point (10 times too small)"),
            (V, "this is the volume, not the mass"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        e = rng.randint(2, 6)
        friendly = [
            ("a plastic", F("1.25")),
            ("a rubber", F("1.6")),
            ("a ceramic", F("2.5")),
            ("a metal alloy", F("8")),
        ]
        name_, d = rng.choice(friendly if rng.random() < 0.5 else MATERIALS)
        m = d * e**3
        stem = (
            f"A solid cube made of {name_.removeprefix('a ')} has an edge length of {e} centimeters and a mass of "
            f"{dec(m)} grams. What is the density of the cube, in grams per cubic centimeter?"
        )
        steps = [
            f"Volume of the cube: {e}³ = {e**3} cubic centimeters.",
            f"Density = mass ÷ volume = {dec(m)} ÷ {e**3} = {dec(d)} grams per cubic centimeter.",
        ]
        mistakes = [
            (m / e, "this uses the edge length as the volume"),
            (m / e**2, "this squares the edge instead of cubing it"),
            (F(e**3) / m, "this divides the volume by the mass, the wrong way round"),
            (m / (3 * e), "this multiplies the edge by 3 instead of cubing it"),
            (m * e**3, "this multiplies the mass by the volume"),
        ]
        return numeric(fam, level, fmt, stem, d, steps, mistakes)
    if kind == "sphere":
        diam = rng.choice([2, 4, 6, 8, 10, 12])
        r = diam // 2
        name_, d = rng.choice(MATERIALS)
        V = 4 / 3 * math.pi * r**3
        exact = V * float(d)
        stem = (
            f"A solid {name_} ball has a diameter of {diam} centimeters. The density of {name_} is {dec(d)} grams per "
            "cubic "
            f"centimeter. "
            + (
                "What is the mass of the ball, to the nearest gram?"
                if fmt == "spr"
                else "Which of the following is closest to the mass of the ball, in grams?"
            )
            + " (The volume of a sphere with radius r is 4/3 πr³.)"
        )
        steps = [
            f"The radius is half the diameter: {diam} ÷ 2 = {r} centimeters.",
            f"Volume: 4/3 × π × {r}³ ≈ {V:,.2f} cubic centimeters.",
            f"Mass = density × volume ≈ {dec(d)} × {V:,.2f} ≈ {exact:,.2f} grams.",
        ]
        mistakes = [
            (4 / 3 * math.pi * diam**3 * float(d), "this uses the diameter as the radius"),
            (4 / 3 * math.pi * r**2 * float(d), "this squares the radius instead of cubing it"),
            (math.pi * r**3 * float(d), "this leaves out the 4/3 in the volume formula"),
            (V / float(d), "this divides the volume by the density instead of multiplying"),
        ]
        if near_tie(exact, 0):
            return None
        return numeric(
            fam,
            level,
            fmt,
            stem,
            F(rnd(exact, 0)),
            steps,
            [(F(rnd(v, 2)), w) for v, w in mistakes],
            places=0,
            unit="grams",
        )
    if kind == "root":
        name_, d = rng.choice(
            [("gold", F("19.3")), ("silver", F("10.5")), ("copper", F("8.9")), ("aluminum", F("2.7"))]
        )
        e_true = rng.choice([F("2.5"), 3, F("3.5"), 4, F("4.5"), 5, 6]) + F(rng.randint(-3, 3), 10)
        m = rnd(float(d) * float(e_true) ** 3, 0)
        V = float(m) / float(d)
        exact = V ** (1 / 3)
        if near_tie(exact, 1):
            return None
        stem = (
            f"A solid cube of {name_} has a mass of {num(m)} grams. The density of {name_} is {dec(d)} grams per cubic "
            "centimeter. "
            + (
                "What is the edge length of the cube, to the nearest tenth of a centimeter?"
                if fmt == "spr"
                else "Which of the following is closest to the edge length of the cube, in centimeters?"
            )
        )
        steps = [
            f"Volume = mass ÷ density = {num(m)} ÷ {dec(d)} ≈ {V:,.2f} cubic centimeters.",
            f"The volume of a cube is its edge cubed, so the edge is the cube root: ∛{V:,.2f} ≈ {exact:.3f} "
            "centimeters.",
        ]
        mistakes = [
            (V, "this is the volume; the edge is its cube root"),
            (V**0.5, "this takes the square root instead of the cube root"),
            ((float(m) * float(d)) ** (1 / 3), "this multiplies the mass by the density instead of dividing"),
            (float(m) ** (1 / 3), "this takes the cube root of the mass, leaving out the density"),
            (V / 3, "this divides the volume by 3 instead of taking the cube root"),
        ]
        return numeric(
            fam,
            level,
            fmt,
            stem,
            exact_frac(exact),
            steps,
            [(exact_frac(v), w) for v, w in mistakes],
            places=1,
            unit="centimeters",
        )
    e = F(rng.choice(["1.5", "2.5", "3.5", "4.5", "5.5", "2.2", "3.2"]))
    name_, d = rng.choice(MATERIALS)
    exact = d * e**3
    stem = (
        f"A solid cube of {name_} has an edge length of {dec(e)} centimeters. The density of {name_} is {dec(d)} grams "
        "per "
        "cubic centimeter. "
        + (
            "What is the mass of the cube, to the nearest gram?"
            if fmt == "spr"
            else "Which of the following is closest to the mass of the cube, in grams?"
        )
    )
    steps = [
        f"Volume: {dec(e)}³ = {dec(e**3)} cubic centimeters.",
        f"Mass = density × volume = {dec(d)} × {dec(e**3)} = {dec(exact)} grams.",
    ]
    mistakes = [
        (d * e**2, "this squares the edge instead of cubing it"),
        (d * 3 * e, "this multiplies the edge by 3 instead of cubing it"),
        (e**3 / d, "this divides the volume by the density instead of multiplying"),
        (d * e, "this uses the edge length as the volume"),
    ]
    return numeric(fam, level, fmt, stem, exact, steps, mistakes, places=0, unit="grams")


def exact_frac(v: float) -> Fraction:
    """A float answer (with π or a root) as a Fraction, ready for rounding."""
    return Fraction(v).limit_denominator(10**9)


VARIANTS["mass_density"] = {
    "easy": [("block", 1, 0.15)],
    "medium": [("cube", 1, 0.15)],
    "hard": [("sphere", 1, 0.15), ("root", 1, 0.15), ("cube", 1, 0.15)],
}


# ----------------------------------------------------------------------------- 8. ratio in simplest form (type 12)

COUNT_PAIRS = [
    ("A club has {a} girls and {b} boys.", "girls", "boys", "members"),
    ("A bag holds {a} red marbles and {b} blue marbles.", "red marbles", "blue marbles", "marbles"),
    ("A parking lot has {a} cars and {b} trucks.", "cars", "trucks", "vehicles"),
    ("A garden has {a} tomato plants and {b} pepper plants.", "tomato plants", "pepper plants", "plants"),
]
TABLES = [
    dict(
        title="Notebook prices at two stores",
        cols=("Store", "Price (dollars)", "Number of notebooks"),
        rows=("Store A", "Store B"),
        per="price per notebook",
        unit="dollars per notebook",
    ),
    dict(
        title="Fuel use on two trips",
        cols=("Car", "Miles driven", "Gallons of gas used"),
        rows=("Car A", "Car B"),
        per="number of miles per gallon",
        unit="miles per gallon",
    ),
    dict(
        title="Pages read by two students",
        cols=("Student", "Pages read", "Hours spent reading"),
        rows=("Ana", "Ben"),
        per="number of pages read per hour",
        unit="pages per hour",
    ),
]


def simplest_ratio(rng: random.Random, level: str, fmt: str) -> MathItem:
    return retry(_simplest, rng, level)


def _distinct_ratios(key: str, wrong: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen, out = {key}, []
    for t, w in wrong:
        if t not in seen:
            seen.add(t)
            out.append((t, w))
    return out


def _simplest(rng: random.Random, level: str) -> MathItem | None:
    """Type 12 (multiple choice only): a ratio in simplest form. Easy: two counts. Medium: rates from a small table,
    then their ratio. Hard: a part-to-whole ratio, or two ratios joined through a shared quantity (red:blue and
    blue:green give red:green)."""
    fam = "simplest_ratio"
    if level == "easy":
        say, x, y, total = rng.choice(COUNT_PAIRS)
        g = rng.randint(2, 12)
        p, q = rng.sample(range(1, 10), 2)
        if math.gcd(p, q) != 1:
            return None
        a, b = g * p, g * q
        first_x = rng.random() < 0.5
        ask_a, ask_b = (a, b) if first_x else (b, a)
        n_a, n_b = (x, y) if first_x else (y, x)
        stem = f"{say.format(a=a, b=b)} What is the ratio of {n_a} to {n_b}?"
        key = ratio_text(ask_a, ask_b)
        steps = [f"The ratio is {ask_a} to {ask_b}. Divide both by {math.gcd(a, b)}: {key}."]
        wrong = [
            (ratio_text(ask_b, ask_a), f"this reverses the order: it is {n_b} to {n_a}"),
            (ratio_text(ask_a, a + b), f"this compares {n_a} with all the {total}"),
            (ratio_text(ask_b, a + b), f"this compares {n_b} with all the {total}"),
            (ratio_text(abs(a - b), ask_b), f"this compares the difference ({abs(a - b)}) with the {n_b}")
            if a != b
            else ("", ""),
        ]
        wrong = [w for w in _distinct_ratios(key, wrong) if w[0] and w[0] != key]
        if len(wrong) < 3:
            return None
        return _text_item(fam, level, stem, key, steps, wrong)
    if level == "medium":
        t = rng.choice(TABLES)
        while True:
            r1, r2 = rng.sample(
                [F(x) for x in ["1.25", "1.5", "1.75", "2", "2.5", "3", "4", "0.75"]]
                if t["unit"].startswith("dollars")
                else [F(x) for x in range(12, 45, 3)],
                2,
            )
            n1, n2 = rng.sample([2, 3, 4, 5, 6, 8, 10, 12], 2)
            v1, v2 = r1 * n1, r2 * n2
            if v1.denominator == 1 and v2.denominator == 1 and v1 != v2:
                break
        ratio = r1 / r2
        key = ratio_text(ratio.numerator, ratio.denominator)
        rows = [f"| {t['rows'][0]} | {dec(v1)} | {n1} |", f"| {t['rows'][1]} | {dec(v2)} | {n2} |"]
        passage = "\n".join([t["title"], f"| {' | '.join(t['cols'])} |", "|---|---|---|"] + rows)
        stem = (
            f"The table shows information about {t['rows'][0]} and {t['rows'][1]}. What is the ratio of the {t['per']} "
            f"for {t['rows'][0]} to the {t['per']} for {t['rows'][1]}?"
        )
        steps = [
            f"{t['rows'][0]}: {dec(v1)} ÷ {n1} = {dec(r1)} {t['unit']}. {t['rows'][1]}: {dec(v2)} ÷ {n2} = {dec(r2)} "
            f"{t['unit']}.",
            f"Ratio: {dec(r1)} to {dec(r2)}, which simplifies to {key}.",
        ]
        wrong = [
            (ratio_text(int(v1), int(v2)), f"this compares the totals in the second column, not the {t['per']}"),
            (ratio_text(n1, n2), "this compares the third column, not the rates"),
            (ratio_text(ratio.denominator, ratio.numerator), "this reverses the order"),
            (
                ratio_text(int(v1), n1),
                f"this is {t['rows'][0]}'s own ratio of the two columns, not a comparison of the rates",
            ),
        ]
        wrong = [w for w in _distinct_ratios(key, wrong)]
        if len(wrong) < 3:
            return None
        return _text_item(fam, level, stem, key, steps, wrong, passage=passage)
    if rng.random() < 0.5:
        while True:
            a, b, c, d = rng.randint(2, 7), rng.randint(2, 7), rng.randint(2, 7), rng.randint(2, 7)
            if math.gcd(a, b) == 1 and math.gcd(c, d) == 1 and a != b and c != d and b != c:
                break
        red, blue, green = a * c, b * c, b * d
        key = ratio_text(red, green)
        stem = (
            f"In a jar of marbles, the ratio of red marbles to blue marbles is {a} to {b}, and the ratio of blue "
            "marbles to "
            f"green marbles is {c} to {d}. What is the ratio of red marbles to green marbles?"
        )
        steps = [
            f"Make the blue numbers match: {a} to {b} = {red} to {blue}, and {c} to {d} = {blue} to {green}.",
            f"So red : blue : green = {red} : {blue} : {green}, and red to green is {red} to {green}"
            + ("." if f"{red} to {green}" == key else f", which simplifies to {key}."),
        ]
        wrong = [
            (ratio_text(a, d), f"this joins the outer numbers ({a} and {d}) without matching the blue marbles"),
            (ratio_text(green, red), "this reverses the order"),
            (ratio_text(a * d, b * c), "this multiplies across the wrong way"),
            (ratio_text(red, red + blue + green), "this is red marbles to all the marbles"),
        ]
        wrong = _distinct_ratios(key, wrong)
        if len(wrong) < 3:
            return None
        return _text_item(fam, level, stem, key, steps, wrong)
    say, x, y, total = rng.choice(COUNT_PAIRS)
    g = rng.randint(3, 9)
    p, q = rng.sample(range(1, 9), 2)
    if math.gcd(p, q) != 1:
        return None
    a, b = g * p, g * q
    stem = f"{say.format(a=a, b=b)} What is the ratio of {x} to the total number of {total}?"
    key = ratio_text(a, a + b)
    steps = [f"Total: {a} + {b} = {a + b}. The ratio is {a} to {a + b} = {key}."]
    wrong = [
        (ratio_text(a, b), f"this compares {x} with {y}, not with all the {total}"),
        (ratio_text(b, a + b), f"this compares {y} with all the {total}"),
        (ratio_text(a + b, a), "this reverses the order"),
        (ratio_text(b, a), f"this compares {y} with {x}"),
    ]
    wrong = _distinct_ratios(key, wrong)
    if len(wrong) < 3:
        return None
    return _text_item(fam, level, stem, key, steps, wrong)


# ------------------------------------------------------------------- 9. a missing number in a ratio (types 13, 15)


def equivalent_ratio(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "equivalent_ratio", level, fmt)
    return retry(_equiv, rng, level, fmt, kind)


MIXES = [
    dict(
        say="A recipe uses {a} cups of sugar for every {b} cups of flour.",
        A="sugar",
        B="flour",
        unit="cups",
        who="the recipe",
    ),
    dict(
        say="A paint color is made by mixing {a} liters of blue paint with every {b} liters of white paint.",
        A="blue paint",
        B="white paint",
        unit="liters",
        who="the painter",
    ),
    dict(
        say="A fruit punch uses {a} cups of orange juice for every {b} cups of pineapple juice.",
        A="orange juice",
        B="pineapple juice",
        who="the punch",
        unit="cups",
    ),
    dict(
        say="A garden is planted with {a} rose bushes for every {b} tulip plants.",
        A="rose bushes",
        B="tulip plants",
        unit="",
        who="the gardener",
    ),
]


def _equiv(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Types 13 and 15: a missing number in a ratio. Type 13 has no story: 3/4 = x/24 (easy), unfriendly numbers or an
    extra step (medium), the unknown on both sides or decimals (hard). Type 15 (multiple choice only) is a story: a
    whole-number scale-up (easy), a letter for the known amount (medium), the total known or a three-part ratio
    (hard)."""
    fam = "equivalent_ratio"
    if kind == "plain":
        while True:
            a, b = rng.randint(1, 9), rng.randint(2, 12)
            k = rng.randint(2, 8)
            if math.gcd(a, b) == 1 and a != b:
                break
        c = b * k
        ans = a * k
        passage = f"{a}/{b} = x/{c}"
        stem = "In the given equation, what is the value of x?"
        steps = [f"{c} is {k} times {b}, so x is {k} times {a}: x = {ans}."]
        mistakes = [
            (F(b * c, a), f"this flips the first fraction ({b}/{a} = x/{c})"),
            (a + c - b, f"this adds the difference {c} {MINUS} {b} = {c - b} to {a} instead of multiplying"),
            (F(a * b, c), "this cross multiplies the wrong pair of numbers"),
            (k, f"this is how many times bigger {c} is than {b}, not x"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "table":
        while True:
            a, b = rng.randint(2, 9), rng.randint(2, 9)
            if math.gcd(a, b) == 1 and a != b:
                break
        xs = sorted(rng.sample(range(1, 13), 3))
        if xs[2] - xs[1] == xs[1] - xs[0]:
            return None
        rows = [(b * x, a * x) for x in xs]
        ans = rows[2][1]
        passage = "\n".join(
            [
                "| x | y |",
                "|---|---|",
                f"| {rows[0][0]} | {rows[0][1]} |",
                f"| {rows[1][0]} | {rows[1][1]} |",
                f"| {rows[2][0]} | k |",
            ]
        )
        stem = "The table shows values of x and y, where y is proportional to x. What is the value of k?"
        steps = [f"y/x = {rows[0][1]}/{rows[0][0]} = {a}/{b} in every row.", f"So k = {rows[2][0]} × {a}/{b} = {ans}."]
        mistakes = [
            (rows[1][1] + rows[2][0] - rows[1][0], "this adds the same amount to y as was added to x"),
            (F(rows[2][0] * b, a), "this uses the ratio x/y instead of y/x"),
            (2 * rows[1][1] - rows[0][1], "this continues the y pattern as if the x-values went up by equal steps"),
            (rows[2][0], "this is the value of x in that row"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "letter":
        a, b = rng.choice([(3, 7), (2, 5), (4, 9), (5, 8), (3, 4), (2, 9)])
        passage = f"a/b = {a}/{b}"
        stem = "In the given equation, a and b are positive. Which expression is equal to b?"
        key = cx(F(b, a), "a")
        steps = [f"Cross multiply: {b}a = {a}b. Divide by {a}: b = {key}."]
        wrong = [
            (cx(F(a, b), "a"), "this solves for b as if b/a were the given ratio"),
            (f"a + {b - a}", f"this adds the difference {b} {MINUS} {a}"),
            (f"{b}/({cx(a, 'a')})", "this divides by a instead of multiplying"),
            (cx(a * b, "a"), "this multiplies by both numbers"),
        ]
        return _text_item(fam, level, stem, key, steps, wrong, passage=passage)
    if kind == "unfriendly":
        while True:
            a, b = rng.randint(3, 13), rng.randint(7, 24)
            c = rng.randint(b + 3, 3 * b)
            ans = F(a * c, b)
            if math.gcd(a, b) == 1 and c % b and (ans * 100).denominator == 1 and ans.denominator != 1:
                break
        passage = f"{a}/{b} = x/{c}"
        stem = "In the given equation, what is the value of x?"
        steps = [f"Multiply both sides by {c}: x = {a} × {c} ÷ {b} = {num(a * c)} ÷ {b} = {dec(ans)}."]
        mistakes = [
            (F(b * c, a), f"this flips the first fraction ({b}/{a} = x/{c})"),
            (a + c - b, f"this adds the difference {c} {MINUS} {b} to {a} instead of scaling"),
            (F(a * b, c), "this cross multiplies the wrong pair of numbers"),
            (F(a * c), f"this multiplies by {c} but forgets to divide by {b}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "extra":
        while True:
            a, b = rng.randint(2, 9), rng.randint(3, 12)
            k = rng.randint(2, 5)
            s_ = rng.randint(1, 9)
            if math.gcd(a, b) == 1 and a != b and a * k > s_:
                break
        c, d = a * k, b * k  # (x + s)/b = c/d reduces to a/b, so x + s = a
        target = F(b * c, d)
        ans = target - s_
        passage = f"(x + {s_})/{b} = {c}/{d}"
        stem = "What value of x is the solution to the given equation?"
        steps = [f"{c}/{d} = {a}/{b}, so x + {s_} = {a}.", f"Subtract {s_}: x = {a} {MINUS} {s_} = {num(ans)}."]
        mistakes = [
            (target, f"this is the value of x + {s_}, not x"),
            (target + s_, f"this adds {s_} instead of subtracting it"),
            (F(b * d, c) - s_, "this flips the fraction on the right"),
            (F(c - s_), f"this subtracts {s_} from the numerator {c} without simplifying"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "both":
        while True:
            a, b = rng.randint(1, 6), rng.randint(2, 9)
            s_ = rng.randint(2, 12)
            if math.gcd(a, b) == 1 and a < b and (a * s_) % (b - a) == 0:
                break
        ans = F(a * s_, b - a)
        passage = f"x/(x + {s_}) = {a}/{b}"
        stem = "What value of x is the solution to the given equation?"
        steps = [
            f"Cross multiply: {b}x = {a}(x + {s_}) = {cx(a, 'x')} + {a * s_}.",
            f"Subtract {cx(a, 'x')}: {cx(b - a, 'x')} = {a * s_}" + (f", so x = {num(ans)}." if b - a != 1 else "."),
        ]
        mistakes = [
            (ans + s_, f"this is the value of x + {s_}, not x"),
            (F(a * s_, b), f"this solves x/{s_} = {a}/{b}, dropping the x in the denominator"),
            (F(a * s_, a + b), f"this adds {cx(a, 'x')} instead of subtracting it"),
            (F(b * s_, b - a), "this flips the ratio on the right"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "decimal":
        a, b, c = (
            F(rng.choice(["0.6", "0.8", "1.2", "0.4", "1.5"])),
            F(rng.choice(["1.5", "2.5", "0.5", "2", "3.6"])),
            F(rng.choice(["4", "3", "6", "5"])),
        )
        if a == b:
            return None
        ans = a * c / b
        passage = f"{dec(a)}/x = {dec(b)}/{dec(c)}"
        stem = "What value of x is the solution to the given equation?"
        steps = [
            f"Cross multiply: {dec(b)}x = {dec(a)} × {dec(c)} = {dec(a * c)}.",
            f"Divide by {dec(b)}: x = {dec(ans)}.",
        ]
        mistakes = [
            (
                b * c / a,
                f"this flips one fraction ({dec(b)}x = {dec(c)} × {dec(a)} becomes x = {dec(b)} × {dec(c)} ÷ {dec(a)})",
            ),
            (a * b / c, "this cross multiplies the wrong pair of numbers"),
            (a * c * b, f"this multiplies by {dec(b)} instead of dividing"),
            (a * c, f"this forgets to divide by {dec(b)}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    # type 15: a story
    if kind == "story":
        mix = rng.choice(MIXES)
        while True:
            a, b = rng.randint(1, 7), rng.randint(2, 9)
            if math.gcd(a, b) == 1 and a != b:
                break
        k = rng.randint(3, 9)
        unit = f" {mix['unit']} of" if mix["unit"] else ""
        if rng.random() < 0.5:  # know B, find A
            known, ans, scale_from = b * k, a * k, b
            q = f"At this rate, how many{unit} {mix['A']} does {mix['who']} need for {known}{unit} {mix['B']}?"
            other = a
        else:
            known, ans, scale_from = a * k, b * k, a
            q = f"At this rate, how many{unit} {mix['B']} does {mix['who']} need for {known}{unit} {mix['A']}?"
            other = b
        q = q.replace("  ", " ")
        stem = f"{mix['say'].format(a=a, b=b)} {q}"
        steps = [f"{known} is {k} times {scale_from}, so multiply {other} by {k}: {other} × {k} = {ans}."]
        mistakes = [
            (F(known * scale_from, other), "this sets up the ratio backward"),
            (known, "this is the amount given in the question"),
            (
                other + known - scale_from,
                f"this adds the difference ({known} {MINUS} {scale_from}) instead of multiplying",
            ),
            (k, "this is the scale factor, not the amount"),
        ]
        return numeric(fam, level, "mcq", stem, ans, steps, mistakes)
    if kind == "story_letter":
        mix = rng.choice(MIXES[:3])
        while True:
            a, b = rng.randint(2, 7), rng.randint(2, 9)
            if math.gcd(a, b) == 1 and a != b:
                break
        stem = (
            f"{mix['say'].format(a=a, b=b)} If w {mix['unit']} of {mix['B']} are used, which expression represents the "
            f"number of {mix['unit']} of {mix['A']} needed?"
        )
        key = cx(F(a, b), "w")
        steps = [
            f"Each {mix['unit'][:-1]} of {mix['B']} needs {a}/{b} {mix['unit'][:-1]} of {mix['A']}, so w {mix['unit']} "
            f"need {key}."
        ]
        wrong = [
            (cx(F(b, a), "w"), "this sets up the ratio backward"),
            (
                f"w {MINUS} {b - a}" if b > a else f"w + {a - b}",
                f"this keeps the same difference ({abs(b - a)}) instead of the same ratio",
            ),
            (cx(a, "w"), f"this multiplies by {a} but forgets to divide by {b}"),
            (cx(F(a + b, b), "w"), f"this uses the total ({a} + {b}) instead of the {mix['A']}"),
        ]
        return _text_item(fam, level, stem, key, steps, wrong)
    if kind == "story_total":
        while True:
            a, b = rng.randint(2, 9), rng.randint(2, 9)
            if math.gcd(a, b) == 1 and a != b:
                break
        k = rng.randint(4, 25)
        N = (a + b) * k
        stem = (
            f"The ratio of boys to girls in a club is {a} to {b}. The club has {N} members. How many members of the "
            "club "
            "are girls?"
        )
        ans = b * k
        steps = [
            f"There are {a} + {b} = {a + b} parts, so each part is {N} ÷ {a + b} = {k} members.",
            f"Girls: {b} × {k} = {ans}.",
        ]
        mistakes = [
            (a * k, "this is the number of boys"),
            (F(N * b, a), f"this treats {N} as the number of boys"),
            (F(N * a, b), "this uses the ratio backward on the whole club"),
            (k, "this is the size of one part"),
        ]
        return numeric(fam, level, "mcq", stem, ans, steps, mistakes)
    parts = rng.choice([(1, 2, 4), (1, 2, 3), (2, 3, 5), (1, 3, 4), (2, 3, 4)])
    k = rng.randint(5, 60)
    N = sum(parts) * k
    which = rng.randint(0, 2)
    names_ = ("cement", "sand", "gravel")
    stem = (
        f"A concrete mix is made of cement, sand, and gravel in the ratio {parts[0]} : {parts[1]} : {parts[2]} by "
        "weight. "
        f"How many pounds of {names_[which]} does {num(N)} pounds of the mix contain?"
    )
    ans = parts[which] * k
    steps = [
        f"There are {parts[0]} + {parts[1]} + {parts[2]} = {sum(parts)} parts, so each part is {num(N)} ÷ {sum(parts)} "
        f"= {k} pounds.",
        f"{names_[which].capitalize()}: {parts[which]} × {k} = {num(ans)} pounds.",
    ]
    mistakes = [(parts[j] * k, f"this is the amount of {names_[j]}") for j in range(3) if j != which]
    mistakes += [
        (F(N, parts[which]), f"this divides the mix by {parts[which]} instead of finding one part first"),
        (N * parts[which], f"this multiplies the mix by {parts[which]}"),
        (k, "this is the weight of one part"),
    ]
    return numeric(fam, level, "mcq", stem, ans, steps, mistakes)


VARIANTS["equivalent_ratio"] = {
    "easy": [("plain", 2, 0.15), ("table", 1, 0.15), ("letter", 1, 0.0), ("story", 2, 0.0)],
    "medium": [("unfriendly", 1, 0.75), ("extra", 1, 0.75), ("story_letter", 1, 0.0)],
    "hard": [("both", 1, 0.6), ("decimal", 1, 0.6), ("story_total", 1, 0.0), ("story_three", 1, 0.0)],
}


# -------------------------------------------------------------------------- 10. ratio equations to rearrange (type 14)


def ratio_equations(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "ratio_equations", level, fmt)
    return retry(_ratio_eq, rng, level, fmt)


def _ratio_eq(rng: random.Random, level: str, fmt: str) -> MathItem | None:
    """Type 14: rearrange ratio equations. Easy: multiply or divide one equation (3x = 12y, so x/y = 4). Medium: rewrite
    and substitute ((x − y)/y when 5x = 8y). Hard: chain two equations to a small fraction (2a = 5b and 4b = 3c, so
    a/c = 15/8)."""
    fam = "ratio_equations"
    if level == "easy":
        if rng.random() < 0.5:
            a, k = rng.randint(2, 9), rng.randint(2, 6)
            b = a * k
            ask_xy = rng.random() < 0.6
            passage = f"{a}x = {b}y"
            ans = F(b, a) if ask_xy else F(a, b)
            target = "x/y" if ask_xy else "y/x"
            stem = f"If {passage}, what is the value of {target}?"
            steps = [f"Divide both sides by {a}y: x/y = {b}/{a} = {k}."] + (
                [] if ask_xy else [f"So y/x is the reciprocal: {num(ans)}."]
            )
            mistakes = [
                (1 / ans, f"this is the value of {'y/x' if ask_xy else 'x/y'}, the reciprocal"),
                (a * b, f"this multiplies {a} and {b}"),
                (b - a, f"this subtracts {a} from {b}"),
                (a + b, f"this adds {a} and {b}"),
            ]
            return fraction_item(fam, level, fmt, stem, ans, steps, mistakes, passage="")
        r, c = rng.randint(2, 9), rng.randint(2, 6)
        stem = f"If x/y = {r}, what is the value of {c}x/y?"
        ans = c * r
        steps = [f"{c}x/y = {c} × (x/y) = {c} × {r} = {ans}."]
        mistakes = [
            (F(r, c), f"this divides by {c} instead of multiplying"),
            (r + c, f"this adds {c} instead of multiplying"),
            (F(c, r), f"this divides {c} by {r}"),
            (r, f"this is x/y, before multiplying by {c}"),
        ]
        return fraction_item(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        r_ = rng.random()
        if r_ < 0.35:
            k, p, q = rng.randint(2, 9), rng.randint(2, 6), rng.randint(2, 6)
            if p == q:
                return None
            stem = f"If a = {k}b, what is the value of {p}a/({q}b)?"
            ans = F(p * k, q)
            steps = [f"Substitute a = {k}b: {p}({k}b)/({q}b) = {p * k}b/({q}b) = {num(ans)}."]
            mistakes = [
                (F(q * k, p), f"this swaps the {p} and the {q}"),
                (p * q * k, f"this multiplies by {q} instead of dividing"),
                (1 / ans, "this is the reciprocal"),
                (F(p, q), "this leaves out a = " + f"{k}b"),
            ]
            return fraction_item(fam, level, fmt, stem, ans, steps, mistakes)
        while True:
            a, b = rng.randint(2, 9), rng.randint(2, 9)
            if math.gcd(a, b) == 1 and b > a:
                break
        if r_ < 0.7:  # a x = b y: (x − y)/y = b/a − 1
            stem = f"If {a}x = {b}y and y ≠ 0, what is the value of (x {MINUS} y)/y?"
            ans = F(b, a) - 1
            steps = [
                f"From {a}x = {b}y, x/y = {b}/{a}.",
                f"(x {MINUS} y)/y = x/y {MINUS} 1 = {b}/{a} {MINUS} 1 = {num(ans)}.",
            ]
            mistakes = [
                (F(b, a), "this is x/y; it still needs the 1 subtracted"),
                (1 - F(a, b), "this is (x − y)/x, which divides by x instead of y"),
                (1 / ans, "this is the reciprocal"),
                (F(b, a) + 1, "this adds 1 instead of subtracting it"),
            ]
            return fraction_item(fam, level, fmt, stem, ans, steps, mistakes)
        stem = f"If x/y = {a}/{b}, what is the value of (x + y)/y?"
        ans = F(a, b) + 1
        steps = [f"(x + y)/y = x/y + y/y = {a}/{b} + 1 = {num(ans)}."]
        mistakes = [
            (F(a, b), "this is x/y; it leaves out the + 1"),
            (F(a + b, a), "this is (x + y)/x, which divides by x instead of y"),
            (1 / ans, "this is the reciprocal"),
            (F(a + 1, b), "this adds 1 to the numerator only"),
        ]
        return fraction_item(fam, level, fmt, stem, ans, steps, mistakes)
    while True:
        p, q, r, s_ = (rng.randint(2, 9) for _ in range(4))
        ans = F(q * s_, p * r)
        if (
            p != q
            and r != s_
            and ans.denominator != 1
            and ans.numerator < 40
            and ans.denominator < 20
            and F(q, p) != F(s_, r)
        ):
            break
    stem = f"If {p}a = {q}b and {r}b = {s_}c, what is the value of a/c?"
    steps = [
        f"From {p}a = {q}b, a = ({q}/{p})b. From {r}b = {s_}c, b = ({s_}/{r})c.",
        f"Substitute: a = ({q}/{p})({s_}/{r})c = {num(ans)}c, so a/c = {num(ans)}.",
    ]
    mistakes = [
        (1 / ans, "this is c/a, the reciprocal"),
        (F(q, p), "this is a/b; it stops after the first equation"),
        (F(q * r, p * s_), "this flips the second equation (it uses b/c = " + f"{r}/{s_})"),
        (F(p * s_, q * r), "this flips the first equation"),
        (F(s_, r), "this is b/c, from the second equation only"),
    ]
    return fraction_item(fam, level, fmt, stem, ans, steps, mistakes)


VARIANTS["ratio_equations"] = {
    "easy": [("one", 1, 0.1)],
    "medium": [("two", 1, 0.75)],
    "hard": [("chain", 1, 0.75)],
}


# ----------------------------------------------------------------------------- 11. scale and similar shapes (type 16)


def scale_shapes(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "scale_shapes", level, fmt)
    return retry(_scale, rng, level, fmt, kind)


def _scale(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 16: scale drawings and similar shapes. Easy: a map scale, or similar triangles. Medium: two rectangles with
    the same length-to-width ratio and a letter, or a model with unfriendly numbers. Hard: a scale in two units with a
    letter answer (1/4 inch represents 1 foot; the actual length in inches)."""
    fam = "scale_shapes"
    if level == "easy":
        if kind == "map":
            s_ = rng.choice([5, 10, 20, 25, 40, 50])
            d = F(rng.choice(["1.5", "2", "2.5", "3", "3.5", "4", "4.5", "6", "7"]))
            ans = s_ * d
            stem = (
                f"On a map, 1 inch represents {s_} miles. Two towns are {dec(d)} inches apart on the map. What is the "
                f"actual distance between the towns, in miles?"
            )
            steps = [f"Each inch is {s_} miles, so {dec(d)} inches is {dec(d)} × {s_} = {dec(ans)} miles."]
            mistakes = [
                (s_ / d, f"this divides {s_} by {dec(d)} instead of multiplying"),
                (d / s_, f"this divides {dec(d)} by {s_}, using the scale the wrong way"),
                (s_ + d, f"this adds {dec(d)} to {s_}"),
                (F(s_), "this is the distance for 1 inch only"),
            ]
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        while True:
            ab, k = rng.randint(3, 12), F(rng.choice([2, 3, F(3, 2), F(5, 2), F(4, 3), F(5, 3)]))
            de = ab * k
            bc = rng.randint(3, 14)
            ef = bc * k
            if de.denominator == 1 and ef.denominator == 1 and bc != ab and ef not in (ab, de, bc):
                break
        stem = (
            f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. "
            f"AB = {ab}, DE = {num(de)}, and BC = {bc}. What is the length of EF?"
        )
        steps = [
            f"The scale factor from ABC to DEF is {num(de)}/{ab} = {num(k)}.",
            f"EF = {bc} × {num(k)} = {num(ef)}.",
        ]
        mistakes = [
            (bc / k, "this uses the scale factor the wrong way round"),
            (bc + de - ab, f"this adds the difference ({num(de)} {MINUS} {ab}) instead of multiplying"),
            (de, "this is the length of DE, the known side"),
            (bc * de, f"this multiplies {bc} by {num(de)} without dividing by {ab}"),
        ]
        return numeric(fam, level, fmt, stem, ef, steps, mistakes)
    if level == "medium":
        if kind == "letter":
            while True:
                L, W = rng.randint(6, 20), rng.randint(4, 16)
                if math.gcd(L, W) not in (1, L, W) and L > W:
                    break
            stem = (
                f"Rectangles P and Q have the same ratio of length to width. Rectangle P has a length of {L} inches "
                "and a "
                "width of "
                + f"{W} inches. Rectangle Q has a width of w inches. Which expression represents the length "
                "of rectangle Q, in inches?"
            )
            key = cx(F(L, W), "w")
            steps = [f"Length ÷ width is {L}/{W} = {num(F(L, W))} for both, so Q's length is {key}."]
            wrong = [
                (cx(F(W, L), "w"), "this uses width ÷ length, the ratio upside down"),
                (f"w + {L - W}", f"this adds the difference ({L} {MINUS} {W}) instead of keeping the ratio"),
                (cx(L, "w"), f"this multiplies by {L} but forgets to divide by {W}"),
                (cx(F(L + W, W), "w"), f"this uses the sum {L} + {W} instead of the length"),
            ]
            return _text_item(fam, level, stem, key, steps, wrong)
        while True:
            a, b = rng.choice([2, 3, 4, 5]), rng.choice([6, 7, 9, 12, 15, 18])
            h = rng.randint(12, 60)
            ans = F(h * b, a)
            if math.gcd(a, b) == 1 and ans.denominator == 1:
                break
        stem = (
            f"A scale model of a building uses a scale in which {a} centimeters represent {b} meters. The model is {h} "
            f"centimeters tall. How tall is the actual building, in meters?"
        )
        steps = [
            f"{h} centimeters is {h} ÷ {a} = {dec(F(h, a))} groups of {a} centimeters.",
            f"Each group is {b} meters: {dec(F(h, a))} × {b} = {num(ans)} meters.",
        ]
        mistakes = [
            (F(h * a, b), "this uses the scale the wrong way round"),
            (h * b, f"this multiplies by {b} but forgets to divide by {a}"),
            (h + b - a, f"this adds the difference ({b} {MINUS} {a}) instead of scaling"),
            (F(h, a), f"this counts the groups of {a} centimeters but doesn't multiply by {b}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if rng.random() < 0.5:
        stem = (
            "On a blueprint, 1/4 inch represents 1 foot. A wall is k inches long on the blueprint. Which expression "
            "represents the actual length of the wall, in inches? (1 foot = 12 inches)"
        )
        key = cx(48, "k")
        steps = [
            "Each inch on the blueprint is 4 quarter inches, so it represents 4 feet: k inches represent 4k feet.",
            "4k feet is 4k × 12 = 48k inches.",
        ]
        wrong = [
            (cx(4, "k"), "this is the length in feet; it still needs changing to inches"),
            (cx(3, "k"), "this uses the scale the wrong way round (12 ÷ 4 instead of 12 × 4)"),
            (cx(12, "k"), "this treats 1 inch on the blueprint as 1 foot"),
            ("k/48", "this divides by 48 instead of multiplying"),
        ]
        return _text_item(fam, level, stem, key, steps, wrong)
    m = rng.choice([2, 4, 5, 10])
    stem = (
        f"On a map, 1 centimeter represents {m} meters. A park is c centimeters wide on the map. Which expression "
        "represents the actual width of the park, in centimeters? (1 meter = 100 centimeters)"
    )
    key = cx(100 * m, "c")
    steps = [
        f"c centimeters on the map represent {cx(m, 'c')} meters.",
        f"{cx(m, 'c')} meters is {cx(m, 'c')} × 100 = {key} centimeters.",
    ]
    wrong = [
        (cx(m, "c"), "this is the width in meters; it still needs changing to centimeters"),
        (f"c/{100 * m}", f"this divides by {100 * m} instead of multiplying"),
        (cx(10 * m, "c"), "this uses 10 centimeters in a meter instead of 100"),
        (cx(F(100, m), "c"), f"this uses the scale the wrong way round (100 ÷ {m})"),
    ]
    return _text_item(fam, level, stem, key, steps, wrong)


VARIANTS["scale_shapes"] = {
    "easy": [("map", 1, 0.15), ("triangle", 1, 0.15)],
    "medium": [("letter", 1, 0.0), ("model", 1, 0.5)],
    "hard": [("letters", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 12. keeping a ratio (type 17)


def keep_ratio(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "keep_ratio", level, fmt)
    return retry(_keep, rng, level, fmt, kind)


def _keep(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 17: keep a ratio when one amount changes. Easy: one amount is multiplied, so the other is too. Medium: one
    amount increases by a number, so the other increases by the ratio times that number. Hard: the choices are changes
    in words; pick the one that keeps the ratio."""
    fam = "keep_ratio"
    if level == "easy":
        a, b = rng.sample(range(2, 9), 2)
        k = rng.randint(2, 5)
        A, B = rng.choice([("flour", "milk"), ("rice", "water"), ("oats", "milk")])
        stem = (
            f"A recipe uses {a} cups of {A} and {b} cups of {B}. A cook makes a bigger batch with {k} times as much "
            f"{A}. "
            f"How many cups of {B} should the cook use to keep the same ratio of {A} to {B}?"
        )
        ans = k * b
        steps = [f"Keeping the ratio means multiplying both amounts by {k}: {k} × {b} = {ans} cups of {B}."]
        mistakes = [
            (b + k * a - a, f"this adds the same {k * a - a} cups to the {B} as were added to the {A}"),
            (F(b, k), f"this divides by {k}, as if the {B} went down"),
            (b + k, f"this adds {k} cups instead of multiplying by {k}"),
            (k * a, f"this is the new amount of {A}"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if level == "medium":
        if rng.random() < 0.5:
            x0, y0 = rng.choice([(8, 20), (6, 15), (4, 10), (10, 25), (12, 18), (9, 12), (15, 6), (20, 8)])
            g = math.gcd(x0, y0)
            step = x0 // g
            c = step * rng.randint(1, 4)
            ans = F(c * y0, x0)
            stem = (
                f"The value of y is proportional to the value of x. When x = {x0}, y = {y0}. If x increases by {c}, by "
                f"how much does y increase?"
            )
            steps = [
                f"y/x = {y0}/{x0} = {num(F(y0, x0))}.",
                f"An increase of {c} in x gives an increase of {c} × {num(F(y0, x0))} = {num(ans)} in y.",
            ]
            mistakes = [
                (F(c), f"this increases y by the same {c}"),
                (F(c * x0, y0), "this uses x/y instead of y/x"),
                (y0 + ans, "this is the new value of y, not the increase"),
                (y0 + c, f"this adds {c} to y"),
            ]
            return numeric(fam, level, fmt, stem, ans, steps, mistakes)
        r = rng.choice([45, 50, 55, 60, 65])
        t = rng.choice([2, 3, 4])
        e = rng.choice([1, 2, F(1, 2), F(3, 2)])
        ans = r * e
        stem = (
            f"A car travels {r * t} miles in {t} hours at a constant speed. If the trip takes {dec(e)} "
            f"{'hour' if e == 1 else 'hours'} longer at the same speed, how many more miles does the car travel?"
        )
        steps = [
            f"The speed is {r * t} ÷ {t} = {r} miles per hour.",
            f"In {dec(e)} more {'hour' if e == 1 else 'hours'}: {r} × {dec(e)} = {dec(ans)} miles.",
        ]
        mistakes = [
            (r * (t + e), "this is the total distance for the longer trip, not how many more miles"),
            (e, "this adds the same number of miles as hours"),
            (F(r * t) * e, f"this multiplies the {r * t} miles by {dec(e)} instead of the speed"),
            (F(e, r), "this divides the extra time by the speed"),
        ]
        return numeric(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "mix":
        a, b = rng.choice([(4, 6), (2, 5), (3, 4), (6, 9), (4, 10), (3, 9), (2, 3)])
        g = math.gcd(a, b)
        u, v = a // g, b // g
        m = rng.randint(1, 3)
        A, B, nA, nB = rng.choice(
            [
                ("scoops of drink powder", "cups of water", "drink powder", "water"),
                ("cups of rice", "cups of water", "rice", "water"),
                ("drops of blue dye", "drops of yellow dye", "blue dye", "yellow dye"),
            ]
        )
        stem = (
            f"A mixture has {a} {A} and {b} {B}. Which of the following changes keeps the same ratio of {nA} to {nB}?"
        )
        key = f"Add {m * u} {A} and {m * v} {B}"
        steps = [
            f"The ratio is {a} to {b} = {u} to {v}.",
            f"Adding {m * u} and {m * v} keeps it: {a + m * u} to {b + m * v} = {u} to {v}.",
        ]
        wrong = [
            (f"Add {m * u} {A} and {m * u} {B}", "adding the same amount to both changes the ratio"),
            (f"Add {m * v} {A} and {m * u} {B}", "this swaps the two amounts, which flips the ratio"),
            (f"Double the {A} and keep the {B} the same", "only one amount changes, so the ratio changes"),
            (f"Add {m * v} {A} and {m * v} {B}", "adding the same amount to both changes the ratio"),
        ]
        wrong = [w for w in wrong if w[0] != key]
        if len({w[0] for w in wrong}) < 3:
            return None
        return _text_item(fam, level, stem, key, steps, wrong)
    rate, t = rng.randint(6, 25), rng.randint(2, 6)
    k = rng.choice([2, 3, 4])
    if t + k == k * t:  # 'add k hours' would be right by accident (t = k = 2)
        return None
    stem = (
        f"A machine makes {rate * t} parts in {t} hours, working at a constant rate. The manager wants the machine to "
        f"make {k} times as many parts at the same rate. Which of the following changes does this?"
    )
    key = f"Run the machine for {_hours(k * t)}"
    steps = [
        f"The rate stays {rate} parts per hour, so {k} times as many parts takes {k} times as long: {k} × {t} = "
        f"{k * t} hours."
    ]
    wrong = [
        (f"Run the machine for {_hours(t + k)}", f"this adds {k} hours instead of multiplying the time by {k}"),
        (f"Run the machine for {_hours(F(t, k))}", "this divides the time, as if more parts took less time"),
        (
            f"Make {rate * k} parts per hour for {_hours(t)}",
            "this multiplies the rate instead of the time, but the rate must stay the same",
        ),
        (
            f"Run the machine for {_hours(t + k * t)}",
            f"this adds {k} times the time to the time, which gives {k + 1} times as many parts",
        ),
    ]
    return _text_item(fam, level, stem, key, steps, wrong)


def _hours(h) -> str:
    h = Fraction(h)
    shown = dec(h) if (h * 100).denominator == 1 else num(h)
    return f"{shown} {'hour' if h == 1 else 'hours'}"


VARIANTS["keep_ratio"] = {
    "easy": [("times", 1, 0.15)],
    "medium": [("increase", 1, 0.3)],
    "hard": [("mix", 1, 0.0), ("machine", 1, 0.0)],
}


# ============================================================================= Skill 2: Percentages
# From the Meza notes on skill 2 (8 types). Percent answers: multiple choice prints "35%"; a grid-in asks for the value
# of p in "p%", so students enter 35, as on the SAT.

PERCENT = "Percentages"


def pct(v) -> str:
    """'35%', '92.5%'."""
    return f"{dec(v)}%"


def sp(x) -> str:
    """A signed percent change: '+10%' or '−5%' (true minus sign)."""
    return f"+{dec(x)}%" if x >= 0 else f"{MINUS}{dec(-x)}%"


def money2(v) -> str:
    """'$67.50', '$60'."""
    v = Fraction(v)
    return f"${int(v):,}" if v.denominator == 1 else f"${float(v):,.2f}"


def pnum(
    family, level, fmt, stem, exact, steps, mistakes, money: bool = False, counts: bool = False, **kw
) -> MathItem | None:
    """numeric() for the Percentages skill. money=True: a price, so wrong answers are rounded to whole cents and
    multiple-choice choices print as $67.50. counts=True: the answer counts things (students, tickets), so only
    whole-number wrong answers are shown (78.75 tickets would give itself away)."""
    if counts:
        mistakes = [(v, w) for v, w in mistakes if Fraction(v).denominator == 1]
    if money:
        mistakes = [(rnd(v, 2), w) for v, w in mistakes]
        if fmt == "mcq":
            kw["style"] = "money"
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=PERCENT, **kw)


def a_an(text: str) -> str:
    """'a 12%' but 'an 8%', 'an 18%', 'an 80%', 'an 11%'."""
    return "an" if text.startswith("8") or text.split(".")[0] in ("11", "18") else "a"


def ptext(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=PERCENT, **kw)


def as_percent(fmt: str, mc: str, spr: str) -> tuple[str, dict]:
    """A question whose answer is a percent: multiple choice shows choices like 35%; a grid-in asks for p in p%."""
    return (mc, {"style": "percent"}) if fmt == "mcq" else (spr, {})


def mult(p) -> Fraction:
    """A percent change as a multiplier: 20 -> 1.2, -15 -> 0.85."""
    return 1 + Fraction(p) / 100


# ----------------------------------------------------------------------------- 1. part, whole, and percent

PW_SETTINGS = [
    dict(
        say="A school has {N} students.",
        whole="students",
        trait="are in the band",
        noun="students in the band",
        other="students who are not in the band",
    ),
    dict(
        say="A library has {N} books.",
        whole="books",
        trait="are mysteries",
        noun="mystery books",
        other="books that are not mysteries",
    ),
    dict(
        say="A survey asked {N} people how they get to work.",
        whole="people",
        trait="take the bus",
        noun="people who take the bus",
        other="people who do not take the bus",
    ),
    dict(
        say="A farm has {N} animals.",
        whole="animals",
        trait="are chickens",
        noun="chickens on the farm",
        other="animals that are not chickens",
    ),
]
FRUIT_TABLES = [
    ("Favorite fruit", "Fruit", ["Apples", "Bananas", "Grapes", "Oranges"]),
    ("Favorite sport", "Sport", ["Soccer", "Basketball", "Tennis", "Swimming"]),
    ("Way of getting to school", "Way", ["Walk", "Bus", "Car", "Bike"]),
]


def percent_part_whole(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_part_whole", level, fmt)
    return retry(_part_whole, rng, level, fmt, kind)


def _part_whole(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1: part, whole, and percent. Easy: a part from a round total, or what percent a part is (sometimes after a
    unit change, or after adding two rows of a percent table). Medium: work back from a part to the whole, a percent
    over 100, a percent taken again each period, or a two-way table (rounded to a whole percent). Hard: a fraction of a
    percent of a decimal amount, or groups given as percents with only the leftover group as a count."""
    fam = "percent_part_whole"
    g = rng.choice(PW_SETTINGS)
    name = rng.choice(NAMES)
    if kind == "part":
        p = rng.choice([10, 15, 20, 25, 30, 35, 40, 45, 60, 75])
        N = 20 * rng.randint(4, 60)
        part = F(N * p, 100)
        if part.denominator != 1:
            return None
        stem = (
            f"{g['say'].format(N=num(N))} Of these {g['whole']}, {p}% {g['trait']}. What is the number of {g['noun']}?"
        )
        steps = [f"{p}% of {num(N)} is {dec(F(p, 100))} × {num(N)} = {num(part)}."]
        mistakes = [
            (p, "this is the percent itself, not the number"),
            (N - part, f"this is the number of {g['other']}"),
            (part * 10, f"this moves the decimal point the wrong way: it uses {dec(F(p, 10))} for {p}%"),
            (part / 10, f"this moves the decimal point too far: it uses {dec(F(p, 1000))} for {p}%"),
            (F(N, p), f"this divides the total by {p}"),
        ]
        return pnum(fam, level, fmt, stem, part, steps, mistakes, counts=True)
    if kind == "what_percent":
        p = rng.choice([10, 20, 25, 40, 50, 60, 75, 80, 30, 35])
        N = 20 * rng.randint(4, 60)
        part = F(N * p, 100)
        if part.denominator != 1:
            return None
        q, kw = as_percent(
            fmt,
            f"What percent of the {g['whole']} {g['trait']}?",
            f"If p% of the {g['whole']} {g['trait']}, what is the value of p?",
        )
        stem = f"{g['say'].format(N=num(N))} Of these {g['whole']}, {num(part)} {g['trait']}. {q}"
        steps = [
            f"Part ÷ whole: {num(part)} ÷ {num(N)} = {dec(F(p, 100))}.",
            f"As a percent: {dec(F(p, 100))} × 100 = {p}%.",
        ]
        mistakes = [
            (100 - p, f"this is the percent of {g['other']}"),
            (F(p, 100), "this leaves the answer as a decimal instead of a percent"),
            (F(N * 100, part), "this divides the whole by the part"),
            (F(p, 10), "this moves the decimal point one place too few"),
        ]
        return pnum(fam, level, fmt, stem, p, steps, mistakes, **kw)
    if kind == "unit":
        h = rng.choice([F(3, 2), 2, F(5, 2), 3, 4, 5, 6, 8])
        p = rng.choice([5, 10, 15, 20, 25, F(25, 2), 30])
        m = F(p) * 60 * h / 100
        if m.denominator != 1 or m < 10:
            return None
        event, part = rng.choice(
            [("hike", "lunch break"), ("workday", "meeting"), ("road trip", "rest stop"), ("practice", "warm-up")]
        )
        q, kw = as_percent(
            fmt,
            f"What percent of the {event} is the {part}?",
            f"If the {part} is p% of the {event}, what is the value of p?",
        )
        stem = f"A {dec(h)}-hour {event} includes a {num(m)}-minute {part}. {q}"
        steps = [
            f"Change the hours to minutes: {dec(h)} × 60 = {num(60 * h)} minutes.",
            f"Part ÷ whole: {num(m)} ÷ {num(60 * h)} = {dec(p / 100)}, which is {dec(p)}%.",
        ]
        mistakes = [
            (100 - p, f"this is the percent of the {event} that is not the {part}"),
            (m / h, "this treats each hour as 100 minutes"),
            (p / 100, "this leaves the answer as a decimal instead of a percent"),
            (p / 10, "this moves the decimal point one place too few"),
        ]
        return pnum(fam, level, fmt, stem, p, steps, mistakes, **kw)
    if kind == "table":
        title, col, cats = rng.choice(FRUIT_TABLES)
        while True:
            ps = [5 * rng.randint(2, 8) for _ in range(3)]
            if sum(ps) < 90 and len(set(ps)) == 3:
                break
        ps.append(100 - sum(ps))
        N = 20 * rng.randint(5, 40)
        i, j = sorted(rng.sample(range(4), 2))
        a, b = F(N * ps[i], 100), F(N * ps[j], 100)
        if a.denominator != 1 or b.denominator != 1:
            return None
        rows = "\n".join(f"| {c} | {pp}% |" for c, pp in zip(cats, ps, strict=True))
        passage = f"{title}\n| {col} | Percent of students |\n|---|---|\n{rows}"
        stem = (
            f"The table shows the results of a survey of {num(N)} students. How many of the students chose "
            f"{cats[i].lower()} or {cats[j].lower()}?"
        )
        steps = [
            f"Add the two rows: {ps[i]}% + {ps[j]}% = {ps[i] + ps[j]}%.",
            f"{ps[i] + ps[j]}% of {num(N)} is {num(a + b)}.",
        ]
        mistakes = [
            (a, f"this counts only {cats[i].lower()}"),
            (b, f"this counts only {cats[j].lower()}"),
            (ps[i] + ps[j], "this is the percent, not the number of students"),
            (N - a - b, "this counts the students who chose something else"),
        ]
        return pnum(fam, level, fmt, stem, a + b, steps, mistakes, passage=passage, counts=True)
    if kind == "backward":
        p = rng.choice([4, 6, 8, 12, 15, 24, 35, 45, 16, 18])
        N = rng.randint(8, 120) * (100 // math.gcd(100, p))
        part = F(N * p, 100)
        if part.denominator != 1 or N > 5000:
            return None
        if rng.random() < 0.5:
            stem = f"If {num(part)} is {p}% of n, what is the value of n?"
        else:
            stem = (
                f"At a school, {num(part)} students walk to school. These students make up {p}% of all the students at "
                "the school. What is the total number of students at the school?"
            )
        steps = [f"Part = {dec(F(p, 100))} × whole, so whole = {num(part)} ÷ {dec(F(p, 100))} = {num(N)}."]
        mistakes = [
            (part * p / 100, f"this takes {p}% of {num(part)} instead of working back"),
            (part * mult(p), f"this adds {p}% to {num(part)}"),
            (part / p, f"this divides by {p} instead of by {dec(F(p, 100))}"),
            (part * mult(-p), f"this takes {p}% off {num(part)}"),
            (part * 10 / p, f"this divides by {dec(F(p, 10))}, moving the decimal point one place too few"),
        ]
        return pnum(fam, level, fmt, stem, N, steps, mistakes, counts=True)
    if kind == "over100":
        r = F(rng.choice(["1.25", "1.6", "1.36", "1.44", "1.5", "1.75", "1.2", "1.4", "1.8", "1.15", "2.4"]))
        old = 4 * rng.randint(20, 150)
        new = old * r
        if new.denominator != 1:
            return None
        q, kw = as_percent(
            fmt,
            "The number of bikes sold this year is what percent of the number sold last year?",
            "The number of bikes sold this year is p% of the number sold last year. What is the value of p?",
        )
        stem = f"A bike shop sold {num(old)} bikes last year and {num(new)} bikes this year. {q}"
        steps = [
            f"This year ÷ last year: {num(new)} ÷ {num(old)} = {dec(r)}.",
            f"As a percent: {dec(r)} × 100 = {dec(100 * r)}%.",
        ]
        mistakes = [
            (100 * (r - 1), "this is the percent increase, not this year's sales as a percent of last year's"),
            (100 / r, "this divides last year's sales by this year's"),
            (new - old, "this is the difference in bikes, not a percent"),
            (r, "this leaves the answer as a decimal instead of a percent"),
        ]
        return pnum(fam, level, fmt, stem, 100 * r, steps, mistakes, **kw)
    if kind == "repeat":
        p = rng.choice([2, 3, 4, 5, 6, F(5, 2), 8])
        S = 250 * rng.randint(4, 20)
        w = rng.randint(3, 12)
        once = S * F(p) / 100
        ans = once * w
        if (ans * 100).denominator != 1:
            return None
        if rng.random() < 0.5:
            stem = (
                f"{name} earns a commission of {dec(p)}% of the value of the furniture {name} sells. Each week, {name} "
                f"sells ${num(S)} worth of furniture. What is {name}'s total commission, in dollars, for {w} weeks?"
            )
            kw = {"money": True}
            what = "commission"
        else:
            stem = (
                f"A water tank holds {num(S)} liters. Each day, an amount equal to {dec(p)}% of the original {num(S)} "
                f"liters is used. What is the total number of liters used in {w} days?"
            )
            kw = {}
            what = "liters used"
        steps = [
            f"Each period: {dec(p)}% of {num(S)} is {dec(once)}.",
            f"For {w} periods: {dec(once)} × {w} = {dec(ans)}.",
        ]
        mistakes = [
            (once, f"this is the {what} for one period only"),
            (F(p) * w, f"this multiplies the percent by {w} without taking it of {num(S)}"),
            (ans * 10, "this moves the decimal point the wrong way"),
            (S * w, "this never takes the percent"),
            (S * w - ans, f"this is the amount left out of the {num(S * w)}, not the {what}"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)
    if kind == "twoway":
        a, b, c, d = (rng.randint(12, 90) for _ in range(4))
        row, N, col = c + d, a + b + c + d, a + c
        exact = F(100 * c, row)
        A, B = rng.choice([("Pizza", "Salad"), ("Walk", "Bus"), ("Yes", "No")])
        passage = "\n".join(
            [
                "Choices of 9th and 10th graders",
                f"| | {A} | {B} | Total |",
                "|---|---|---|---|",
                f"| 9th grade | {a} | {b} | {a + b} |",
                f"| 10th grade | {c} | {d} | {row} |",
                f"| Total | {col} | {b + d} | {N} |",
            ]
        )
        q, kw = as_percent(
            fmt,
            f"Which of the following is closest to the percent of 10th graders who chose {A.lower()}?",
            f"p% of the 10th graders chose {A.lower()}. To the nearest whole number, what is the value of p?",
        )
        stem = f"The table shows how a group of students answered a survey question. {q}"
        steps = [f"Use the 10th grade row total: {c} ÷ {row} {eq(F(c, row))}.", f"As a percent: {show(exact)}%."]
        mistakes = [
            (F(100 * c, N), "this divides by the grand total instead of the 10th grade total"),
            (F(100 * c, col), f"this divides by the {A.lower()} column total instead of the 10th grade total"),
            (F(100 * row, N), "this is the percent of all students who are 10th graders"),
            (100 - exact, f"this is the percent of 10th graders who chose {B.lower()}"),
        ]
        return pnum(fam, level, fmt, stem, exact, steps, mistakes, places=0, passage=passage, unit="percent", **kw)
    if kind == "tiny":
        p = F(rng.choice(["0.2", "0.25", "0.4", "0.5", "0.6", "0.8", "0.35", "0.15", "0.05"]))
        M = F(rng.randint(400, 4000)) + F(rng.choice([0, 0, 5]), 10)
        ans = p * M / 100
        if (ans * 100).denominator != 1 or ans < F(1, 2):
            return None
        if rng.random() < 0.5:
            stem = (
                f"A metal alloy is {dec(p)}% silver by mass. What is the mass of the silver, in grams, in a "
                f"{dec(M)}-gram bar of the alloy?"
            )
        else:
            stem = (
                f"A mineral makes up {dec(p)}% of the mass of a {dec(M)}-gram rock sample. What is the mass of the "
                "mineral in the sample, in grams?"
            )
        steps = [f"{dec(p)}% is {dec(p)} ÷ 100 = {dec(p / 100)}.", f"{dec(p / 100)} × {dec(M)} = {dec(ans)} grams."]
        mistakes = [
            (ans * 100, f"this uses {dec(p)} instead of {dec(p / 100)} (treats {dec(p)}% as {dec(100 * p)}%)"),
            (ans * 10, f"this moves the decimal point one place too few ({dec(p / 10)})"),
            (ans / 10, f"this moves the decimal point one place too many ({dec(p / 1000)})"),
            (M - ans, "this is the mass of the rest of the sample"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes)
    # leftover: groups as percents, the last group as a count
    while True:
        p1, p2, p3 = (5 * rng.randint(2, 9) for _ in range(3))
        rest = 100 - p1 - p2 - p3
        if rest in (10, 15, 20, 25, 30, 40) and p2 != p3 and len({p1, p2, p3}) == 3:
            break
    N = 20 * rng.randint(2, 12)
    c = F(N * rest, 100)
    counts = [F(N * x, 100) for x in (p1, p2, p3)]
    if c.denominator != 1 or any(x.denominator != 1 for x in counts):
        return None
    hi, lo = (2, 3) if p2 > p3 else (3, 2)
    names_ = {1: "seniors", 2: "juniors", 3: "sophomores"}
    ask_diff = rng.random() < 0.6
    stem = (
        f"In a club, {p1}% of the members are seniors, {p2}% are juniors, {p3}% are sophomores, and the other "
        f"{num(c)} members are freshmen. "
        + (
            f"What is the difference between the number of {names_[hi]} and the number of {names_[lo]} in the club?"
            if ask_diff
            else "What is the number of juniors in the club?"
        )
    )
    pc = {1: p1, 2: p2, 3: p3}
    cnt = {1: counts[0], 2: counts[1], 3: counts[2]}
    steps = [
        f"The freshmen are 100% {MINUS} {p1}% {MINUS} {p2}% {MINUS} {p3}% = {rest}% of the club.",
        f"{num(c)} is {rest}% of the club, so the club has {num(c)} ÷ {dec(F(rest, 100))} = {num(N)} members.",
    ]
    if ask_diff:
        ans = cnt[hi] - cnt[lo]
        steps.append(
            f"{names_[hi].capitalize()}: {pc[hi]}% of {num(N)} = {num(cnt[hi])}; {names_[lo]}: {pc[lo]}% of {num(N)} = "
            f"{num(cnt[lo])}. Difference: {num(ans)}."
        )
        mistakes = [
            (pc[hi] - pc[lo], "this is the difference in percents, not in members"),
            (cnt[hi], f"this is the number of {names_[hi]}"),
            (N, "this is the total number of members"),
            (c * (pc[hi] - pc[lo]) / 100, f"this takes the percent difference of the {num(c)} freshmen"),
            (cnt[lo], f"this is the number of {names_[lo]}"),
        ]
    else:
        ans = cnt[2]
        steps.append(f"Juniors: {p2}% of {num(N)} = {num(ans)}.")
        mistakes = [
            (p2, "this is the percent of juniors, not the number"),
            (N, "this is the total number of members"),
            (c * p2 / 100, f"this takes {p2}% of the {num(c)} freshmen"),
            (N - ans, "this counts everyone except the juniors"),
            (cnt[3], "this is the number of sophomores"),
        ]
    return pnum(fam, level, fmt, stem, ans, steps, mistakes, counts=True)


VARIANTS["percent_part_whole"] = {
    "easy": [("part", 2, 0.15), ("what_percent", 2, 0.15), ("unit", 1, 0.15), ("table", 1, 0.15)],
    "medium": [("backward", 2, 0.65), ("over100", 1, 0.65), ("repeat", 1, 0.65), ("twoway", 1, 0.5)],
    "hard": [("tiny", 1, 0.8), ("leftover", 1, 0.8)],
}


# ----------------------------------------------------------------------------- 2. percent increase and decrease


def percent_change(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_change", level, fmt)
    return retry(_change, rng, level, fmt, kind)


def _change_mistakes(old, new) -> list[tuple[Fraction, str]]:
    old, new = Fraction(old), Fraction(new)
    word = "increase" if new > old else "decrease"
    return [
        (100 * abs(new - old) / new, f"this divides the {word} by the new value instead of the starting value"),
        (abs(new - old), f"this is the raw {word} ({num(abs(new - old))}), not a percent"),
        (100 * new / old, "this is the new value as a percent of the old one, not the percent change"),
        (abs(new - old) / old, "this leaves the answer as a decimal instead of a percent"),
    ]


def _change(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2: percent increase and decrease. Easy: a round percent applied to a round value (a tax, a discount, '20%
    more'), or the percent change between two clean values in a table. Medium: values that round to a tenth of a
    percent, or 'y is 1.35 times x' as 'y is 35% greater'. Hard: values read off a line graph, or a change over 100%."""
    fam = "percent_change"
    if kind == "apply":
        p = rng.choice([10, 15, 20, 25, 30, 40, 50])
        which = rng.choice(["discount", "tax", "more", "fewer"])
        if which in ("discount", "tax"):
            P = F(rng.choice([4, 5, 10, 20]) * rng.randint(3, 30))
            if which == "tax":
                p = rng.choice([5, 6, 8, 10])
            new = P * mult(p if which == "tax" else -p)
            stem = (
                f"A jacket originally costs ${num(P)}. The jacket is on sale for {p}% off the original price. What is "
                "the sale price, in dollars?"
                if which == "discount"
                else f"The price of a meal is ${num(P)} before tax. A sales tax of {p}% is added to the price. "
                "What is the "
                "total cost of the meal, in dollars?"
            )
            kw = {"money": True}
        else:
            P = F(20 * rng.randint(10, 200))
            new = P * mult(p if which == "more" else -p)
            stem = (
                f"Town A has {num(P)} residents. Town B has {p}% more residents than town A. What is the number of "
                "residents in town B?"
                if which == "more"
                else f"Last year a store sold {num(P)} bikes. This year it sold {p}% fewer bikes than last year. "
                "What is "
                "the number of bikes the store sold this year?"
            )
            kw = {"counts": True}
        up = which in ("tax", "more")
        steps = [
            f"{p}% of {num(P)} is {dec(P * p / 100)}.",
            f"{'Add' if up else 'Subtract'}: {num(P)} {'+' if up else MINUS} {dec(P * p / 100)} = {dec(new)}.",
        ]
        mistakes = [
            (P * p / 100, f"this is only the {'increase' if up else 'decrease'}, not the new total"),
            (P * mult(-p if up else p), f"this {'subtracts' if up else 'adds'} the {p}% instead"),
            (P + (p if up else -p), f"this treats {p}% as {p} {'dollars' if which in ('discount', 'tax') else 'more'}"),
            (P, "this is the starting value"),
        ]
        return pnum(fam, level, fmt, stem, new, steps, mistakes, **kw)
    if kind == "table":
        p = rng.choice([10, 20, 25, 40, 50, 60, 75, 15])
        up = rng.random() < 0.65
        old = 20 * rng.randint(3, 40)
        new = old * mult(p if up else -p)
        if new.denominator != 1:
            return None
        y = rng.choice([2019, 2020, 2021, 2022])
        passage = "\n".join(
            [
                "Members of a hiking club",
                "| Year | Number of members |",
                "|---|---|",
                f"| {y} | {num(old)} |",
                f"| {y + 1} | {num(new)} |",
            ]
        )
        word = "increase" if up else "decrease"
        q, kw = as_percent(
            fmt,
            f"By what percent did the number of members {word} from {y} to {y + 1}?",
            f"The number of members {word}d by p% from {y} to {y + 1}. What is the value of p?",
        )
        stem = f"The table shows the number of members of a hiking club in two years. {q}"
        steps = [
            f"The {word}: {num(abs(new - old))} members.",
            f"Divide by the starting value: {num(abs(new - old))} ÷ {num(old)} = {dec(F(p, 100))}, which is {p}%.",
        ]
        return pnum(fam, level, fmt, stem, p, steps, _change_mistakes(old, new), passage=passage, **kw)
    if kind == "unfriendly":
        while True:
            old = rng.randint(300, 2400)
            new = old + rng.choice([-1, 1]) * rng.randint(old // 20, old // 3)
            exact = F(100 * abs(new - old), old)
            if not near_tie(exact, 1) and exact.denominator != 1:
                break
        word = "increase" if new > old else "decrease"
        month = rng.choice([("March", "April"), ("May", "June"), ("September", "October")])
        q, kw = as_percent(
            fmt,
            f"Which of the following is closest to the percent {word} in the number of phones sold from {month[0]} to "
            f"{month[1]}?",
            f"The number of phones sold {word}d by p% from {month[0]} to {month[1]}. To the nearest tenth, what is the "
            "value of p?",
        )
        stem = f"A store sold {num(old)} phones in {month[0]} and {num(new)} phones in {month[1]}. {q}"
        steps = [
            f"The {word}: {num(abs(new - old))} phones.",
            f"Divide by the starting value: {num(abs(new - old))} ÷ {num(old)} {eq(F(abs(new - old), old))}, about "
            f"{show(exact)}%.",
        ]
        return pnum(fam, level, fmt, stem, exact, steps, _change_mistakes(old, new), places=1, unit="percent", **kw)
    if kind == "times":
        r = F(rng.choice(["1.35", "1.08", "1.6", "1.45", "1.12", "0.82", "0.65", "0.9", "0.76", "1.25"]))
        up = r > 1
        p = 100 * abs(r - 1)
        word = "greater" if up else "less"
        q, kw = as_percent(
            fmt, f"By what percent is y {word} than x?", f"y is p% {word} than x. What is the value of p?"
        )
        stem = f"The positive number y is {dec(r)} times the positive number x. {q}"
        steps = [
            f"y = {dec(r)}x = x {'+' if up else MINUS} {dec(abs(r - 1))}x.",
            f"So y is {dec(abs(r - 1))} × 100 = {dec(p)}% {word} than x.",
        ]
        mistakes = [
            (100 * r, f"this is y as a percent of x, not how much {word}"),
            (r, "this is the multiplier, not a percent"),
            (abs(r - 1), "this leaves the change as a decimal instead of a percent"),
            (100 - p, f"this subtracts {dec(p)} from 100"),
        ]
        return pnum(fam, level, fmt, stem, p, steps, mistakes, **kw)
    if kind == "over100":
        ratio = F(rng.choice(["2.5", "3", "4", "2.2", "3.5", "2.75", "5", "2.4"]))
        old = 20 * rng.randint(2, 40)
        new = old * ratio
        if new.denominator != 1:
            return None
        p = 100 * (ratio - 1)
        q, kw = as_percent(
            fmt,
            "By what percent did the number of visitors increase from January to June?",
            "The number of visitors increased by p% from January to June. What is the value of p?",
        )
        stem = f"A website had {num(old)} visitors in January and {num(new)} visitors in June. {q}"
        steps = [
            f"The increase: {num(new)} {MINUS} {num(old)} = {num(new - old)}.",
            f"Divide by the starting value: {num(new - old)} ÷ {num(old)} = {dec(ratio - 1)}, which is {dec(p)}%.",
        ]
        return pnum(fam, level, fmt, stem, p, steps, _change_mistakes(old, new), **kw)
    # a line graph: read two years, then the percent change
    ystep = rng.choice([5, 10, 20, 25, 50])
    n_years = 7
    while True:
        vals = [ystep * rng.randint(3, 7)]
        for _ in range(n_years - 1):  # a realistic line: small changes from year to year
            vals.append(min(11 * ystep, max(ystep, vals[-1] + ystep * rng.randint(-2, 3))))
        i, j = sorted(rng.sample(range(n_years), 2))
        old, new = vals[i], vals[j]
        p = F(100 * abs(new - old), old)
        if old != new and (p * 100).denominator == 1 and p != 100:
            break

    def line(x, vals=vals):  # noqa: E306 (a broken line through the data)
        if x < 0 or x > n_years - 1:
            return float("inf")
        k = min(int(x), n_years - 2)
        return vals[k] + (vals[k + 1] - vals[k]) * (x - k)

    fig = mm.graph_svg(
        "Years since 2018",
        "Members",
        1,
        n_years - 1,
        ystep,
        12,
        points=list(enumerate(vals)),
        curves=[line],
        label_every=(1, 2),
    )
    word = "increase" if new > old else "decrease"
    q, kw = as_percent(
        fmt,
        f"By what percent did the number of members {word} from {2018 + i} to {2018 + j}?",
        f"The number of members {word}d by p% from {2018 + i} to {2018 + j}. What is the value of p?",
    )
    stem = f"The line graph shows the number of members of a swim club x years after 2018. {q}"
    steps = [
        f"Read the graph: {num(old)} members in {2018 + i} (x = {i}) and {num(new)} in {2018 + j} (x = {j}).",
        f"The {word} is {num(abs(new - old))}; divided by the starting value, {num(abs(new - old))} ÷ {num(old)} = "
        f"{dec(p / 100)}, which is {dec(p)}%.",
    ]
    return pnum(fam, level, fmt, stem, p, steps, _change_mistakes(old, new), figure=fig, **kw)


VARIANTS["percent_change"] = {
    "easy": [("apply", 2, 0.1), ("table", 1, 0.1)],
    "medium": [("unfriendly", 1, 0.5), ("times", 1, 0.5)],
    "hard": [("graph", 1, 0.65), ("over100", 1, 0.65)],
}


# ----------------------------------------------------------------------------- 3. percent change as a multiplier


def percent_multiplier(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_multiplier", level, fmt)
    return retry(_multiplier, rng, level, fmt, kind)


def _multiplier(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3: a percent change as a multiplier or an expression. Easy: a round percent as 1.2x or 0.8x. Medium: a less
    round percent, the multiplier k after an increase, or the percent behind a multiplier. Hard: a starting amount that
    is already a multiple of x (1.5x grows 20%: 1.8x), or a per-item percent as an equation that stays in percent
    form."""
    fam = "percent_multiplier"
    if kind == "expr":
        p = F(
            rng.choice([10, 20, 25, 30, 40, 50, 60, 75])
            if level == "easy"
            else rng.choice(["9", "7", "12", "3.5", "6", "15", "4.5", "2", "18"])
        )
        up = rng.random() < 0.55
        m = mult(p if up else -p)
        stem = (
            f"Which expression represents the result of {'increasing' if up else 'decreasing'} a positive quantity x "
            "by "
            f"{dec(p)}%?"
        )
        key = f"{dec(m)}x"
        steps = [
            f"{dec(p)}% of x is {dec(p / 100)}x.",
            f"x {'+' if up else MINUS} {dec(p / 100)}x = {key}.",
        ]
        if p < 10:  # 7% read as 0.7
            slip = (
                f"{dec(mult(p * 10 if up else -p * 10))}x",
                f"this uses {dec(p / 10)} for {dec(p)}%, moving the decimal point only one place",
            )
        else:
            slip = (
                f"x {'+' if up else MINUS} {dec(p / 100)}",
                f"this {'adds' if up else 'subtracts'} {dec(p / 100)} as a plain number",
            )
        mistakes = [
            (f"{dec(p / 100)}x", f"this is only the {'increase' if up else 'decrease'}, not the new amount"),
            (f"x {'+' if up else MINUS} {dec(p)}", f"this {'adds' if up else 'subtracts'} {dec(p)} as a plain number"),
            (f"{dec(mult(-p if up else p))}x", f"this is the multiplier for a{' decrease' if up else 'n increase'}"),
            slip,
        ]
        if level == "easy":
            mistakes[3] = (f"{dec(p)}x", f"this multiplies by {dec(p)} instead of using {dec(p)}%")
        return ptext(fam, level, stem, key, steps, mistakes)
    if kind == "k":
        p = F(rng.choice(["37.5", "12.5", "4", "15", "62.5", "8", "140", "2.5", "45"]))
        k = mult(p)
        stem = (
            f"A quantity increases by {dec(p)}%. The new amount is k times the original amount. What is the value of k?"
        )
        steps = [f"New amount = original + {dec(p / 100)} × original = {dec(k)} × original, so k = {dec(k)}."]
        mistakes = [
            (p / 100, "this is only the increase, not the new amount"),
            (mult(-p), "this is the multiplier for a decrease"),
            (100 + p, f"this writes {dec(100 + p)}% without changing it to a decimal"),
            (p, "this is the percent itself"),
        ]
        return pnum(fam, level, fmt, stem, k, steps, mistakes)
    if kind == "from_multiplier":
        m = F(rng.choice(["0.76", "0.85", "0.6", "0.92", "0.35", "1.15", "1.4", "1.08", "1.65"]))
        up = m > 1
        p = 100 * abs(m - 1)
        stem = (
            f"The expression {dec(m)}x represents the result of {'increasing' if up else 'decreasing'} a positive "
            "quantity x by p%. What is the value of p?"
        )
        steps = [
            f"{dec(m)}x = x {'+' if up else MINUS} {dec(abs(m - 1))}x, so the change is {dec(abs(m - 1))} × 100 = "
            f"{dec(p)}%."
        ]
        mistakes = [
            (100 * m, "this reads the multiplier as the percent"),
            (abs(m - 1), "this leaves the change as a decimal instead of a percent"),
            (m, "this is the multiplier itself"),
            (100 - p, f"this subtracts {dec(p)} from 100"),
        ]
        return pnum(fam, level, fmt, stem, p, steps, mistakes)
    if kind == "b":
        c = F(rng.choice(["1.5", "2.5", "1.2", "0.8", "3", "2", "1.6"]))
        p = rng.choice([10, 20, 25, 30, 40, 15])
        up = rng.random() < 0.6
        b = c * mult(p if up else -p)
        change = "increased" if up else "decreased"
        stem = rng.choice(
            [
                f"A store had {dec(c)}x items in stock, where x is a positive constant. The number of items in stock "
                "then "
                f"{change} by {p}%. The store now has bx items in stock. What is the value of b?",
                f"A tank held {dec(c)}x liters of water, where x is a positive constant. The amount of water then "
                f"{change} by {p}%. The tank now holds bx liters of water. What is the value of b?",
                f"A club had {dec(c)}x members, where x is a positive constant. The number of members then {change} by "
                f"{p}%. The club now has bx members. What is the value of b?",
            ]
        )
        steps = [
            f"{'Increasing' if up else 'Decreasing'} by {p}% multiplies by {dec(mult(p if up else -p))}.",
            f"b = {dec(c)} × {dec(mult(p if up else -p))} = {dec(b)}.",
        ]
        mistakes = [
            (
                c + (p if up else -p) / F(100),
                f"this {'adds' if up else 'subtracts'} {dec(F(p, 100))} instead of multiplying",
            ),
            (c * p / 100, "this is only the change, not the new amount"),
            (mult(p if up else -p), f"this leaves out the starting {dec(c)}"),
            (c * mult(-p if up else p), f"this uses the multiplier for a{' decrease' if up else 'n increase'}"),
        ]
        return pnum(fam, level, fmt, stem, b, steps, mistakes)
    r = F(rng.choice(["2.5", "3", "4", "1.5", "2", "5", "3.5"]))
    thing, unit = rng.choice(
        [
            ("Each bag of fertilizer a farmer uses increases the crop's yield by {r}% of the original yield.", "bags"),
            (
                "Each extra line added to a phone plan increases the monthly price by {r}% of the base price.",
                "extra lines",
            ),
            (
                "Each hour of overtime a worker puts in adds {r}% of the worker's base weekly pay to the week's pay.",
                "hours of overtime",
            ),
        ]
    )
    stem = f"{thing.format(r=dec(r))} Which equation gives P, the total percent increase, after x {unit}?"
    key = f"P = {dec(r)}x"
    steps = [
        f"Each one adds {dec(r)} percentage points of the original amount, so x of them add {dec(r)}x percent: {key}."
    ]
    mistakes = [
        (f"P = {dec(r / 100)}x", "this changes the percent to a decimal, but P is a percent"),
        (f"P = 100({dec(mult(r))})^x", "this makes the increase grow on itself, but each one adds the same amount"),
        (f"P = x + {dec(r)}", f"this adds {dec(r)} once instead of {dec(r)} for each one"),
        (f"P = {dec(mult(r))}x", "this uses the multiplier for one increase as the rate"),
    ]
    return ptext(fam, level, stem, key, steps, mistakes)


VARIANTS["percent_multiplier"] = {
    "easy": [("expr", 1, 0.0)],
    "medium": [("expr", 1, 0.0), ("k", 1, 0.3), ("from_multiplier", 1, 0.15)],
    "hard": [("b", 1, 0.5), ("equation", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 4. the original amount


def percent_original(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_original", level, fmt)
    return retry(_original, rng, level, fmt, kind)


ORIGINAL_SETTINGS = [  # (what, short name, a price?, low, high, step of the original)
    ("the price of a book", "the price", True, 10, 60, 2),
    ("a town's population", "the population", False, 2000, 40000, 100),
    ("the number of members in a club", "the number of members", False, 40, 400, 10),
    ("the price of a bike", "the price", True, 150, 900, 10),
]


def _original(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 4: the amount before a change. Easy: a round increase with a clean result (10% more gives 110). Medium: a
    less round percent, found by dividing by the multiplier (8% more gives 270, so 250). Hard: a less friendly percent,
    a letter in place of the number, or the amount removed instead of the original."""
    fam = "percent_original"
    if kind == "letters":
        p = F(rng.choice(["12", "8", "15", "25", "6", "20"]))
        up = rng.random() < 0.6
        m = mult(p if up else -p)
        stem = (
            f"After {a_an(dec(p))} {dec(p)}% {'increase' if up else 'decrease'}, the price of an item is d dollars. "
            "Which expression "
            f"represents the price of the item, in dollars, before the {'increase' if up else 'decrease'}?"
        )
        key = f"d/{dec(m)}"
        steps = [f"New price = {dec(m)} × old price, so old price = d ÷ {dec(m)} = {key}."]
        mistakes = [
            (
                f"{dec(mult(-p if up else p))}d",
                f"this {'takes' if up else 'adds'} {dec(p)}% {'off' if up else 'to'} the new price",
            ),
            (f"{dec(m)}d", "this applies the change again instead of undoing it"),
            (f"d {MINUS} {dec(p)}" if up else f"d + {dec(p)}", f"this treats {dec(p)}% as {dec(p)} dollars"),
            (f"d/{dec(p / 100)}", f"this divides by {dec(p / 100)} alone instead of by {dec(m)}"),
        ]
        return ptext(fam, level, stem, key, steps, mistakes)
    if kind == "removed":
        p = rng.choice([35, 40, 25, 60, 45, 30, 15, 65])
        N = 20 * rng.randint(3, 25)
        sold = F(N * p, 100)
        left = N - sold
        if sold.denominator != 1:
            return None
        stem = (
            f"A theater had some tickets to sell for a show. After {p}% of the tickets were sold, {num(left)} tickets "
            "were left. How many tickets were sold?"
        )
        steps = [
            f"The {num(left)} tickets left are {100 - p}% of all the tickets, so there were {num(left)} ÷ "
            f"{dec(F(100 - p, 100))} = {num(N)} tickets.",
            f"Sold: {p}% of {num(N)} = {num(sold)} (or {num(N)} {MINUS} {num(left)}).",
        ]
        mistakes = [
            (N, "this is the number of tickets at the start, not the number sold"),
            (left * p / 100, f"this takes {p}% of the {num(left)} tickets left"),
            (left * (100 - p) / 100, f"this takes {100 - p}% of the {num(left)} tickets left"),
            (left / F(p, 100) - left, f"this treats the {num(left)} tickets left as {p}% of all the tickets"),
            (left, "this is the number of tickets left, not the number sold"),
            (N - left * p / 100, f"this takes {p}% of the tickets left and subtracts it from the {num(N)} tickets"),
        ]
        return pnum(fam, level, fmt, stem, sold, steps, mistakes, counts=True)
    if level == "easy":
        p = rng.choice([10, 20, 25, 50])
    elif level == "medium":
        p = rng.choice([8, 12, 6, 15, 35, 4, 18, 30])
    else:
        p = F(rng.choice(["6.5", "2.5", "17.5", "12.5", "7.5", "4.5"]))
    up = rng.random() < 0.6
    m = mult(p if up else -p)
    what, short, money_, lo, hi, step = rng.choice(ORIGINAL_SETTINGS)
    orig = F(step * rng.randint(lo // step, hi // step))
    new = orig * m
    if (new * 100).denominator != 1 or (not money_ or level == "easy") and new.denominator != 1:
        return None
    shown = money2(new) if money_ else num(new)
    change = "increase" if up else "decrease"
    stem = (
        f"After {a_an(dec(p))} {dec(p)}% {change}, {what} is {shown}. What was {short} before the {change}"
        f"{', in dollars' if money_ else ''}?"
    )
    steps = [f"The new amount is {dec(m)} times the original, so divide: {dec(new)} ÷ {dec(m)} = {dec(orig)}."]
    mistakes = [
        (
            new * mult(-p if up else p),
            f"this {'takes' if up else 'adds'} {dec(p)}% {'off' if up else 'to'} the new amount instead of undoing the "
            "change",
        ),
        (new - p if up else new + p, f"this {'subtracts' if up else 'adds'} {dec(p)} instead of a percent"),
        (new * m, "this applies the change again"),
        (new / (F(p) / 100), f"this divides by {dec(F(p) / 100)} alone instead of by {dec(m)}"),
    ]
    return pnum(fam, level, fmt, stem, orig, steps, mistakes, money=money_, counts=not money_)


VARIANTS["percent_original"] = {
    "easy": [("plain", 1, 0.15)],
    "medium": [("plain", 1, 0.15)],
    "hard": [("plain", 1, 0.15), ("removed", 1, 0.15), ("letters", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 5. two changes in a row


def two_changes(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "two_changes", level, fmt)
    return retry(_two, rng, level, fmt, kind)


def _two(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 5: two percent changes in a row. Easy: two round changes on a round price. Medium: the same percent twice
    (a value that drops two years running). Hard: a markup (sometimes over 100%) then a discount, the net percent
    change, working back through two changes, or a second change that is twice the first."""
    fam = "two_changes"
    if kind == "price":
        if level == "easy":
            p, q = rng.choice([10, 20, 25, 50]), rng.choice([10, 20, 25, 50])
            P = F(20 * rng.randint(2, 25))
        else:
            p, q = rng.choice([60, 80, 100, 120, 150, 75]), rng.choice([20, 25, 30, 40, 50])
            P = F(rng.choice([4, 10, 20]) * rng.randint(2, 20))
        first_up = level != "easy" or rng.random() < 0.6
        a, b = (p, -q) if first_up else (-q, p)
        mid = P * mult(a)
        final = mid * mult(b)
        if (final * 100).denominator != 1 or a + b == 0:
            return None
        w1 = f"increased by {abs(a)}%" if a > 0 else f"decreased by {abs(a)}%"
        w2 = f"increased by {abs(b)}%" if b > 0 else f"decreased by {abs(b)}%"
        if level == "easy":
            stem = (
                f"The price of a jacket was ${num(P)}. The price was {w1}, and then the new price was {w2}. What is "
                "the "
                "final price of the jacket, in dollars?"
            )
        else:
            stem = (
                f"A store buys a lamp for ${num(P)}. The store marks up the price by {p}% and later puts the lamp on "
                "sale "
                f"for {q}% off the marked-up price. What is the sale price of the lamp, in dollars?"
            )
        steps = [
            f"First change: {num(P)} × {dec(mult(a))} = {dec(mid)}.",
            f"Second change, on the new price: {dec(mid)} × {dec(mult(b))} = {dec(final)}.",
        ]
        mistakes = [
            (P * mult(a + b), f"this combines the changes into one change of {sp(a + b)}"),
            (mid, "this stops after the first change"),
            (mid + P * b / 100, "this takes the second percent of the original price instead of the new price"),
            (P * mult(b), "this applies only the second change"),
        ]
        return pnum(fam, level, fmt, stem, final, steps, mistakes, money=True)
    if kind == "twice":
        p = rng.choice([10, 15, 20, 25, 5, 30])
        down = rng.random() < 0.65
        V = F(rng.choice([400, 800, 1000, 2000]) * rng.randint(3, 30))
        m = mult(-p if down else p)
        final = V * m * m
        if final.denominator != 1:
            return None
        if down:
            stem = (
                f"A car is worth ${num(V)}. Its value decreases by {p}% each year. What is the car's value, in "
                "dollars, "
                "after 2 years?"
            )
            kw = {"money": True}
        else:
            stem = (
                f"A town has {num(V)} residents. The population increases by {p}% each year. What is the population "
                "after 2 years?"
            )
            kw = {"counts": True}
        steps = [
            f"After 1 year: {num(V)} × {dec(m)} = {num(V * m)}.",
            f"After 2 years: {num(V * m)} × {dec(m)} = {num(final)}.",
        ]
        mistakes = [
            (
                V * mult(-2 * p if down else 2 * p),
                f"this {'subtracts' if down else 'adds'} {2 * p}% once instead of {p}% twice",
            ),
            (V * m, "this is the value after 1 year"),
            (abs(V - final), f"this is the total {'loss' if down else 'gain'}, not the new value"),
            (V * m * p / 100, f"this is only the second year's {'loss' if down else 'gain'}"),
        ]
        return pnum(fam, level, fmt, stem, final, steps, mistakes, **kw)
    if kind == "net":
        while True:
            a, b = rng.choice([20, 25, 40, 50, 60, 80, 30]), rng.choice([10, 20, 25, 40, 30])
            first_up = rng.random() < 0.6
            net = (mult(a) * mult(-b) if first_up else mult(-b) * mult(a)) - 1
            if net > 0 and (net * 1000).denominator == 1 and a - b != 100 * net:
                break
        w = (
            f"increases by {a}% and then decreases by {b}%"
            if first_up
            else f"decreases by {b}% and then increases by {a}%"
        )
        q, kw = as_percent(
            fmt,
            "By what percent is the final value greater than the original value?",
            "The final value is p% greater than the original value. What is the value of p?",
        )
        stem = f"A value {w}. {q}"
        steps = [
            f"Multiply the two changes: {dec(mult(a) if first_up else mult(-b))} × "
            f"{dec(mult(-b) if first_up else mult(a))} = {dec(1 + net)}.",
            f"{dec(1 + net)} is {dec(100 * net)}% more than 1.",
        ]
        mistakes = [
            (a - b, f"this subtracts the percents ({a} {MINUS} {b})"),
            (100 * (1 + net), "this is the final value as a percent of the original"),
            (a * F(100 - b, 100), f"this takes {b}% off the {a}% itself"),
            (a + b, "this adds the two percents"),
        ]
        return pnum(fam, level, fmt, stem, 100 * net, steps, mistakes, **kw)
    if kind == "back":
        p, q = rng.choice([20, 25, 50, 10, 60, 40]), rng.choice([10, 20, 25, 40])
        orig = F(10 * rng.randint(3, 60))
        final = orig * mult(p) * mult(-q)
        if (final * 100).denominator != 1 or p == q:
            return None
        stem = (
            f"The price of a coat was increased by {p}%, and then the new price was decreased by {q}%. The final price "
            f"was {money2(final)}. What was the original price of the coat, in dollars?"
        )
        steps = [
            f"Together the changes multiply the price by {dec(mult(p))} × {dec(mult(-q))} = {dec(mult(p) * mult(-q))}.",
            f"Undo that: {dec(final)} ÷ {dec(mult(p) * mult(-q))} = {dec(orig)}.",
        ]
        mistakes = [
            (final / mult(p - q), f"this undoes one combined change of {sp(p - q)}"),
            (final / mult(-q), "this undoes only the second change"),
            (final / mult(p), "this undoes only the first change"),
            (final * mult(-p) * mult(q), "this applies the opposite changes to the final price"),
        ]
        return pnum(fam, level, fmt, stem, orig, steps, mistakes, money=True)
    p = rng.choice([5, 10, 15, 20, 25])
    N = F(20 * rng.randint(10, 100))
    final = N * mult(p) * mult(2 * p)
    if final.denominator != 1:
        return None
    y = rng.choice([2018, 2019, 2020])
    stem = (
        f"A club had {num(N)} members in {y}. From {y} to {y + 1}, the number of members increased by {p}%. From "
        f"{y + 1} "
        f"to {y + 2}, the number of members increased by twice that percent. What is the number of members in {y + 2}?"
    )
    steps = [
        f"{y + 1}: {num(N)} × {dec(mult(p))} = {num(N * mult(p))}.",
        f"Twice {p}% is {2 * p}%, so {y + 2}: {num(N * mult(p))} × {dec(mult(2 * p))} = {num(final)}.",
    ]
    mistakes = [
        (N * mult(3 * p), f"this adds the percents ({p}% + {2 * p}%) into one change"),
        (N * mult(p), f"this is the number in {y + 1}"),
        (N * mult(p) * mult(p), f"this uses {p}% both years instead of doubling it"),
        (N * mult(p) + N * 2 * p / 100, f"this takes {2 * p}% of the {y} number instead of the {y + 1} number"),
    ]
    return pnum(fam, level, fmt, stem, final, steps, mistakes, counts=True)


VARIANTS["two_changes"] = {
    "easy": [("price", 1, 0.15)],
    "medium": [("twice", 1, 0.15)],
    "hard": [("price", 1, 0.6), ("net", 1, 0.1), ("back", 1, 0.6), ("doubled", 1, 0.5)],
}


# ----------------------------------------------------------------------------- 6. percents of percents


def percent_of_percent(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_of_percent", level, fmt)
    return retry(_of_percent, rng, level, fmt, kind)


def _of_percent(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 6: percents of percents. Easy: half of a group, then a round percent of that half. Medium: a percent of a
    percent as a percent of the whole, or two percents applied in turn to a count. Hard: three layers, asking for the
    part left out; or a whole split in two parts with their own percents, combined into one overall percent."""
    fam = "percent_of_percent"
    if level == "easy":
        p = rng.choice([10, 20, 30, 40, 60, 70, 80, 50])
        N = 20 * rng.randint(5, 60)
        half = F(N, 2)
        n = half * p / 100
        if n.denominator != 1:
            return None
        base = (
            f"Of the {num(N)} students at a school, half take Spanish. Of the students who take Spanish, {p}% are in "
            "an "
            "honors class."
        )
        if kind == "count":
            stem = f"{base} What is the number of students in honors Spanish?"
            steps = [f"Half of {num(N)} is {num(half)}.", f"{p}% of {num(half)} is {num(n)}."]
            mistakes = [
                (N * p / 100, f"this takes {p}% of all {num(N)} students instead of the Spanish students"),
                (half, "this is the number of students who take Spanish"),
                (half - n, "this is the number of Spanish students who are not in honors"),
                (N * (50 - p) / 100 if p < 50 else N * (p - 50) / 100, "this subtracts the two percents"),
            ]
            return pnum(fam, level, fmt, stem, n, steps, mistakes, counts=True)
        q, kw = as_percent(
            fmt,
            "What percent of all the students at the school are in honors Spanish?",
            "If p% of all the students at the school are in honors Spanish, what is the value of p?",
        )
        stem = f"{base} {q}"
        ans = F(p, 2)
        steps = [f"Half is 50%, and {p}% of 50% is {dec(F(p, 100))} × 50% = {dec(ans)}%."]
        mistakes = [
            (p, "this is the percent of the Spanish students, not of all the students"),
            (50 + p, "this adds the two percents"),
            (abs(50 - p), "this subtracts the two percents"),
            (100 - ans, "this is the percent who are not in honors Spanish"),
            (ans / 100, "this leaves the answer as a decimal instead of a percent"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)
    if kind == "percent":
        a, b = rng.choice([40, 60, 80, 25, 50, 30, 75, 20]), rng.choice([25, 50, 20, 40, 60, 75, 10, 30])
        ans = F(a * b, 100)
        if a == b:
            return None
        q, kw = as_percent(
            fmt,
            "What percent of the town's residents own an electric car?",
            "If p% of the town's residents own an electric car, what is the value of p?",
        )
        stem = f"In a town, {a}% of the residents own a car, and {b}% of the car owners own an electric car. {q}"
        steps = [f"{b}% of {a}% is {dec(F(b, 100))} × {a}% = {dec(ans)}%."]
        mistakes = [
            (a + b, "this adds the two percents"),
            (abs(a - b), "this subtracts the two percents"),
            (b, "this is the percent of car owners, not of all residents"),
            (100 - ans, "this is the percent who do not own an electric car"),
            (ans / 100, "this leaves the answer as a decimal instead of a percent"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)
    if kind == "count":
        a, b = rng.choice([35, 40, 25, 60, 45, 30, 15]), rng.choice([60, 40, 20, 25, 50, 80, 30])
        N = 200 * rng.randint(2, 15)
        ex = F(N * a, 100)
        n = ex * b / 100
        if n.denominator != 1:
            return None
        stem = (
            f"A survey of {num(N)} people found that {a}% of them exercise every day. Of the people who exercise every "
            f"day, {b}% run. What is the number of people in the survey who run?"
        )
        steps = [f"Exercise every day: {a}% of {num(N)} = {num(ex)}.", f"Run: {b}% of {num(ex)} = {num(n)}."]
        mistakes = [
            (N * b / 100, f"this takes {b}% of everyone surveyed instead of the people who exercise every day"),
            (ex, "this is the number who exercise every day"),
            (ex - n, "this is the number who exercise every day but do not run"),
            (N * (a + b) / 100, "this adds the two percents"),
            ((N - ex) * b / 100, f"this takes {b}% of the people who do not exercise every day"),
        ]
        return pnum(fam, level, fmt, stem, n, steps, mistakes, counts=True)
    if kind == "layers":
        a = rng.choice([40, 60, 80, 50, 70])
        b = rng.choice([50, 40, 25, 60, 75])
        c = rng.choice([25, 20, 10, 50, 40])
        has = F(a * b * c, 10_000)
        ans = 100 - has
        if (has * 100).denominator != 1:
            return None
        middle = "Half" if b == 50 else f"{b}%"
        q, kw = as_percent(
            fmt,
            "What percent of the students at the school are not team captains?",
            "p% of the students at the school are not team captains. What is the value of p?",
        )
        stem = (
            f"At a school, {a}% of the students play a sport. {middle} of the students who play a sport are on a "
            "school "
            f"team, and {c}% of the students on a school team are team captains. {q}"
        )
        steps = [
            f"Captains: {c}% of {b}% of {a}% = {dec(F(c, 100))} × {dec(F(b, 100))} × {a}% = {dec(has)}%.",
            f"Not captains: 100% {MINUS} {dec(has)}% = {dec(ans)}%.",
        ]
        mistakes = [
            (has, "this is the percent who are captains, not the percent who are not"),
            (100 - F(a * c, 100), "this leaves out the middle step (the students on a team)"),
            (100 - F(a * b, 100), "this stops after two steps and leaves out the captains"),
            (100 - c, f"this uses only the last percent, {c}%"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)
    f = rng.choice([40, 30, 60, 25, 20, 70])
    a, b = rng.choice([25, 50, 20, 40, 30, 60]), rng.choice([10, 20, 5, 15, 30])
    ans = F(f * a + (100 - f) * b, 100)
    if a == b or (ans * 100).denominator != 1:
        return None
    q, kw = as_percent(
        fmt,
        "What percent of the whole field is watered?",
        "If p% of the whole field is watered, what is the value of p?",
    )
    stem = (
        f"A field is {f}% crops and {100 - f}% grass. Of the crops, {a}% are watered, and of the grass, {b}% is "
        f"watered. {q}"
    )
    steps = [
        f"Crops watered: {a}% of {f}% = {dec(F(a * f, 100))}% of the field.",
        f"Grass watered: {b}% of {100 - f}% = {dec(F(b * (100 - f), 100))}% of the field.",
        f"Total: {dec(F(a * f, 100))}% + {dec(F(b * (100 - f), 100))}% = {dec(ans)}%.",
    ]
    mistakes = [
        (F(a + b, 2), "this averages the two percents, but the two parts are not the same size"),
        (a + b, "this adds the two percents"),
        (F(a * f, 100), "this counts only the watered crops"),
        (100 - ans, "this is the percent of the field that is not watered"),
        (F(b * (100 - f), 100), "this counts only the watered grass"),
    ]
    return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)


VARIANTS["percent_of_percent"] = {
    "easy": [("count", 1, 0.15), ("percent", 1, 0.15)],
    "medium": [("percent", 1, 0.5), ("count", 1, 0.5)],
    "hard": [("layers", 1, 0.5), ("split", 1, 0.5)],
}


# ----------------------------------------------------------------------------- 7. chained percent relationships


def chained_percent(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "chained_percent", level, fmt)
    return retry(_chained, rng, level, fmt, kind)


def _rel(p, kind: str) -> str:
    return {"of": f"{dec(p)}% of", "more": f"{dec(p)}% greater than", "less": f"{dec(p)}% less than"}[kind]


def _rel_mult(p, kind: str) -> Fraction:
    return {"of": Fraction(p) / 100, "more": mult(p), "less": mult(-p)}[kind]


def _chained(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 7: letters linked by percents. Easy: one relationship with a number. Medium: two relationships, both 'of'.
    Hard: two relationships mixing 'greater than', 'less than', and 'of', with the answer a number, a multiplier, or
    an expression. The letters stand for positive numbers."""
    fam = "chained_percent"
    if level == "easy":
        p = rng.choice([10, 20, 25, 30, 40, 50, 60, 75])
        if kind == "of":
            n = 20 * rng.randint(2, 40)
            v = F(n * p, 100)
            if v.denominator != 1:
                return None
            stem = f"If {p}% of n is {num(v)}, what is the value of n?"
            steps = [f"{dec(F(p, 100))}n = {num(v)}, so n = {num(v)} ÷ {dec(F(p, 100))} = {num(n)}."]
            mistakes = [
                (v * p / 100, f"this takes {p}% of {num(v)} instead"),
                (v * mult(p), f"this adds {p}% to {num(v)}"),
                (v / p, f"this divides by {p} instead of {dec(F(p, 100))}"),
                (v * mult(-p), f"this takes {p}% off {num(v)}"),
            ]
            return pnum(fam, level, fmt, stem, n, steps, mistakes)
        N = 20 * rng.randint(2, 40)
        up = rng.random() < 0.6
        a = N * mult(p if up else -p)
        word = "greater" if up else "less"
        stem = f"The number a is {p}% {word} than {num(N)}. What is the value of a?"
        steps = [f"a = {num(N)} × {dec(mult(p if up else -p))} = {dec(a)}."]
        mistakes = [
            (N * p / 100, f'this treats "{p}% {word} than" as "{p}% of"'),
            (N * mult(-p if up else p), f"this makes a {p}% {'less' if up else 'greater'} than {num(N)}"),
            (N + p if up else N - p, f"this {'adds' if up else 'subtracts'} {p} instead of {p}%"),
            (F(100 * N, 100 + p) if up else F(100 * N, 100 - p), f"this treats {num(N)} as {p}% {word} than a"),
        ]
        return pnum(fam, level, fmt, stem, a, steps, mistakes)
    if level == "medium":
        p, q = rng.choice([20, 25, 40, 50, 60, 75, 30]), rng.choice([20, 25, 40, 50, 10, 80])
        if p == q:
            return None
        if kind == "value":
            N = 100 * rng.randint(2, 20)
            b = F(N * q, 100)
            a = b * p / 100
            if a.denominator != 1:
                return None
            stem = f"The number a is {p}% of b, and b is {q}% of {num(N)}. What is the value of a?"
            steps = [f"b = {dec(F(q, 100))} × {num(N)} = {num(b)}.", f"a = {dec(F(p, 100))} × {num(b)} = {num(a)}."]
            mistakes = [
                (b, "this is the value of b"),
                (N * F(p, 100), f"this takes {p}% of {num(N)}, skipping b"),
                (N * F(p + q, 100), "this adds the two percents"),
                (F(N * 100, q) * p / 100, f"this flips the second relationship ({num(N)} is {q}% of b)"),
            ]
            return pnum(fam, level, fmt, stem, a, steps, mistakes)
        ans = F(p * q, 100)
        q_, kw = as_percent(
            fmt, "The number a is what percent of c?", "The number a is r% of c. What is the value of r?"
        )
        stem = f"The positive number a is {p}% of b, and b is {q}% of c. {q_}"
        steps = [
            f"a = {dec(F(p, 100))}b and b = {dec(F(q, 100))}c, so a = {dec(F(p, 100))} × {dec(F(q, 100))}c = "
            f"{dec(ans / 100)}c, which is {dec(ans)}% of c."
        ]
        mistakes = [
            (p + q, "this adds the two percents"),
            (F(100 * p, q), f"this flips the second relationship (c is {q}% of b)"),
            (abs(p - q), "this subtracts the two percents"),
            (p, "this uses only the first relationship"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes, **kw)
    if kind == "value":
        p, q = rng.choice([20, 25, 50, 10, 40, 30]), rng.choice([25, 20, 40, 10, 50, 60])
        N = F(20 * rng.randint(2, 20))
        k1 = rng.choice(["more", "less"])
        k2 = "less" if k1 == "more" else rng.choice(["more", "of"])
        B = N * _rel_mult(q, k2)
        A = B * _rel_mult(p, k1)
        if (A * 100).denominator != 1 or (B * 100).denominator != 1:
            return None
        stem = f"A is {_rel(p, k1)} B, and B is {_rel(q, k2)} {num(N)}. What is the value of A?"
        steps = [
            f"B = {num(N)} × {dec(_rel_mult(q, k2))} = {dec(B)}.",
            f"A = {dec(B)} × {dec(_rel_mult(p, k1))} = {dec(A)}.",
        ]
        sign1 = 1 if k1 == "more" else -1
        sign2 = 1 if k2 == "more" else -1 if k2 == "less" else None
        mistakes = [
            (B, "this is the value of B"),
            (N * _rel_mult(p, k1), f'this applies "{_rel(p, k1)}" to {num(N)}, skipping B'),
        ]
        if sign2 is not None:
            mistakes.append(
                (
                    N * mult(sign1 * p + sign2 * q),
                    f"this combines the percents into one change of {sp(sign1 * p + sign2 * q)}",
                )
            )
            mistakes.append((N * F(q, 100) * _rel_mult(p, k1), f'this treats "{_rel(q, k2)}" as "{q}% of"'))
        else:
            mistakes.append((N * F(q, 100) * F(p, 100), f'this treats "{_rel(p, k1)}" as "{p}% of"'))
            mistakes.append((N * F(q + sign1 * p, 100), "this adds the percents"))
        return pnum(fam, level, fmt, stem, A, steps, mistakes)
    if kind == "times":
        a, b = rng.choice([40, 20, 25, 30, 50, 10]), rng.choice([10, 20, 25, 50, 40])
        ans = mult(-a) * mult(b)
        stem = f"C is {a}% less than D, and E is {b}% greater than C. If E = kD, what is the value of k?"
        steps = [
            f"C = {dec(mult(-a))}D and E = {dec(mult(b))}C.",
            f"E = {dec(mult(b))} × {dec(mult(-a))}D = {dec(ans)}D.",
        ]
        mistakes = [
            (mult(b - a), f"this combines the percents into one change of {sp(b - a)}"),
            (mult(-a), "this is C ÷ D, not E ÷ D"),
            (mult(b), "this is E ÷ C, not E ÷ D"),
            (mult(-a) * mult(-b), f'this treats "{b}% greater" as "{b}% less"'),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes)
    a, b = rng.choice([30, 20, 50, 25, 40, 60]), rng.choice([50, 40, 25, 80, 60, 20])
    key_m = mult(a) * F(b, 100)
    stem = (
        f"The positive number p is {a}% greater than q, and q is {b}% of r. Which expression represents p in terms "
        "of r?"
    )
    key = f"{dec(key_m)}r"
    steps = [f"q = {dec(F(b, 100))}r and p = {dec(mult(a))}q.", f"p = {dec(mult(a))} × {dec(F(b, 100))}r = {key}."]
    mistakes = [
        (f"{dec(mult(a) + F(b, 100))}r", "this adds the two multipliers instead of multiplying them"),
        (f"{dec(F(a * b, 10_000))}r", f'this treats "{a}% greater than" as "{a}% of"'),
        (f"{dec(mult(a) * 100 / b)}r", f"this flips the second relationship (r is {b}% of q)"),
        (f"{dec(mult(a + b))}r", "this adds the two percents"),
    ]
    return ptext(fam, level, stem, key, steps, mistakes)


VARIANTS["chained_percent"] = {
    "easy": [("of", 1, 0.5), ("more", 1, 0.5)],
    "medium": [("value", 1, 0.5), ("percent", 1, 0.5)],
    "hard": [("value", 1, 0.75), ("times", 1, 0.75), ("expression", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 8. percent change on a scale drawing

SCALES = [
    ("centimeter", "kilometers", "map"),
    ("inch", "miles", "map"),
    ("centimeter", "meters", "floor plan"),
    ("inch", "feet", "blueprint"),
]


def scale_percent(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "scale_percent", level, fmt)
    return retry(_scale_pct, rng, level, fmt, kind)


def _scale_pct(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 8: a scale drawing printed larger or smaller. Easy: the drawing is doubled (or tripled), so each unit covers
    half (or a third) as much. Medium: a round percent enlargement (25% larger: 1 cm = 10 km becomes 8 km). Hard: a
    reduction, or a less friendly percent with the closest choice."""
    fam = "scale_percent"
    u, real, thing = rng.choice(SCALES)
    if level == "easy":
        k = rng.choice([2, 2, 3])
        s_ = k * rng.randint(3, 30)
        ans = F(s_, k)
        size = "twice its original size" if k == 2 else "three times its original size"
        stem = (
            f"On a {thing}, 1 {u} represents {s_} {real}. The {thing} is enlarged to {size}. On the enlarged {thing}, "
            f"how many {real} does 1 {u} represent?"
        )
        steps = [
            f"Everything on the {thing} is {k} times as long, so each {u} now covers 1/{k} as much: {s_} ÷ {k} = "
            f"{num(ans)} {real}."
        ]
        mistakes = [
            (s_ * k, f"this multiplies by {k} instead of dividing"),
            (F(s_), "this is the scale before the change"),
            (F(s_, k * k), f"this divides by {k * k}, as if the area mattered"),
            (F(s_, 2 * k), f"this halves the answer again after dividing by {k}"),
            (s_ + k, f"this adds {k}"),
        ]
        return pnum(fam, level, fmt, stem, ans, steps, mistakes)
    up = level == "medium" or kind == "odd"
    if level == "medium":
        p = rng.choice([25, 50, 20, 60, 75])
    elif kind == "odd":
        p = rng.choice([15, 35, 12, 30, 45, 40])
    else:
        p = rng.choice([20, 25, 40, 50, 10, 60])
    m = mult(p if up else -p)
    s_ = rng.randint(4, 60)
    exact = F(s_) / m
    places = None
    if kind == "odd":
        if clean(exact) and (exact * 10).denominator == 1:
            return None
        places = 0 if exact >= 10 else 1
        if fmt == "spr":
            fmt = "mcq"  # an "about" answer stays multiple choice
    elif (exact * 100).denominator != 1:
        return None
    how = f"enlarged by {p}%" if up else f"printed {p}% smaller"
    q = (
        f"Which of the following is closest to the number of {real} that 1 {u} represents on the new {thing}?"
        if places is not None
        else f"On the new {thing}, how many {real} does 1 {u} represent?"
    )
    stem = f"On a {thing}, 1 {u} represents {s_} {real}. The {thing} is {how} when it is copied. {q}"
    steps = [
        f"A distance that was 1 {u} long is now {dec(m)} {u}{'' if m == 1 else 'es' if u == 'inch' else 's'} long and "
        f"still stands for {s_} {real}.",
        f"So 1 {u} now represents {s_} ÷ {dec(m)} {eq(exact)} {real}.",
    ]
    mistakes = [
        (s_ * m, f"this multiplies by {dec(m)} instead of dividing"),
        (s_ * mult(-p if up else p), f"this {'takes' if up else 'adds'} {p}% {'off' if up else 'to'} the {s_} {real}"),
        (F(s_) / mult(-p if up else p), "this divides by the multiplier for the opposite change"),
        (F(s_) / (F(p) / 100), f"this divides by {dec(F(p, 100))}, using only the {p}%"),
        (F(s_) * p / 100, f"this takes {p}% of the {s_} {real}, using only the {p}%"),
    ]
    return pnum(fam, level, fmt, stem, exact, steps, mistakes, places=places, unit=real)


VARIANTS["scale_percent"] = {
    "easy": [("double", 1, 0.15)],
    "medium": [("round", 1, 0.15)],
    "hard": [("reduce", 1, 0.15), ("odd", 1, 0.0)],
}

PCT_FAMILIES = {
    "percent_part_whole": percent_part_whole,
    "percent_change": percent_change,
    "percent_multiplier": percent_multiplier,
    "percent_original": percent_original,
    "two_changes": two_changes,
    "percent_of_percent": percent_of_percent,
    "chained_percent": chained_percent,
    "scale_percent": scale_percent,
}


# ============================================================================= Skill 3: one-variable data
# Charts for one-variable data, drawn in code like meza_math.graph_svg (same type, grid, and axes), so every bar,
# dot, and box edge sits exactly on a gridline or tick and the value a student reads is exact.


def _svg(W: int, H: int, label: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="Georgia, serif" font-size="12" role="img" aria-label="{html.escape(label)}">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]


def _count_step(counts: list[int]) -> int:
    """A gridline step for counts (1, 2, 5, 10, ...) that every count lands on, with at most 15 gridlines."""
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500):
        if all(c % step == 0 for c in counts) and max(counts) / step <= 15:
            return step
    raise ValueError(f"no gridline step fits {counts}")


def _count_axis(out: list[str], L: int, T: int, pw: int, ph: int, top: int, step: int, y_label: str) -> tuple:
    n = max(4, -(-top // step) + 1)
    ymax = n * step

    def Y(v) -> float:
        return T + ph - float(v) / ymax * ph

    every = 2 if n > 10 else 1
    for j in range(n + 1):
        out.append(
            f'<line x1="{L}" y1="{Y(j * step):.1f}" x2="{L + pw}" y2="{Y(j * step):.1f}" stroke="#cfcfcf" '
            'stroke-width="1"/>'
        )
        if j % every == 0:
            out.append(f'<text x="{L - 6}" y="{Y(j * step) + 4:.1f}" text-anchor="end">{num(j * step)}</text>')
    out.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{T + ph}" stroke="black" stroke-width="1.5"/>')
    out.append(f'<line x1="{L}" y1="{T + ph}" x2="{L + pw}" y2="{T + ph}" stroke="black" stroke-width="1.5"/>')
    out.append(
        f'<text transform="translate(16 {T + ph / 2:.1f}) rotate(-90)" text-anchor="middle" font-style="italic">'
        f"{html.escape(y_label)}</text>"
    )
    return Y


def bar_svg(labels: list[str], counts: list[int], x_label: str, y_label: str, title: str = "") -> str:
    """A bar graph: one bar per category, heights on gridlines."""
    n = len(labels)
    step = _count_step(counts)
    W, H = max(380, 110 + 72 * n), 330 + (22 if title else 0)
    L, R, T, B = 62, 16, 18 + (22 if title else 0), 62
    pw, ph = W - L - R, H - T - B
    out = _svg(W, H, title or f"{y_label} by {x_label}")
    if title:
        out.append(f'<text x="{W / 2:.1f}" y="18" text-anchor="middle" font-weight="bold">{html.escape(title)}</text>')
    Y = _count_axis(out, L, T, pw, ph, max(counts), step, y_label)
    slot = pw / n
    for i, (lab, c) in enumerate(zip(labels, counts, strict=True)):
        x0 = L + slot * i + slot * 0.2
        out.append(
            f'<rect x="{x0:.1f}" y="{Y(c):.1f}" width="{slot * 0.6:.1f}" height="{Y(0) - Y(c):.1f}" fill="#b5b5b5" '
            'stroke="black" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{L + slot * (i + 0.5):.1f}" y="{T + ph + 16}" text-anchor="middle">{html.escape(str(lab))}'
            "</text>"
        )
    out.append(
        f'<text x="{L + pw / 2:.1f}" y="{H - 14}" text-anchor="middle" font-style="italic">{html.escape(x_label)}'
        "</text>"
    )
    out.append("</svg>")
    return "".join(out)


def hist_svg(edges: list[int], counts: list[int], x_label: str, y_label: str) -> str:
    """A histogram: touching bars over the intervals [edges[i], edges[i+1]), heights on gridlines."""
    n = len(counts)
    step = _count_step(counts)
    W, H = max(380, 120 + 60 * n), 330
    L, R, T, B = 62, 20, 18, 62
    pw, ph = W - L - R, H - T - B
    out = _svg(W, H, f"Histogram of {x_label}")
    Y = _count_axis(out, L, T, pw, ph, max(counts), step, y_label)
    slot = pw / (n + 0.5)
    for i, c in enumerate(counts):
        x0 = L + slot * (i + 0.25)
        out.append(
            f'<rect x="{x0:.1f}" y="{Y(c):.1f}" width="{slot:.1f}" height="{Y(0) - Y(c):.1f}" fill="#b5b5b5" '
            'stroke="black" stroke-width="1"/>'
        )
    for i, e in enumerate(edges):
        x = L + slot * (i + 0.25)
        out.append(f'<text x="{x:.1f}" y="{T + ph + 16}" text-anchor="middle">{num(e)}</text>')
    out.append(
        f'<text x="{L + pw / 2:.1f}" y="{H - 14}" text-anchor="middle" font-style="italic">{html.escape(x_label)}'
        "</text>"
    )
    out.append("</svg>")
    return "".join(out)


def dot_svg(values: list[int], lo: int, hi: int, x_label: str, step: int = 1) -> str:
    """A dot plot: a number line from lo to hi with one dot per data value, stacked."""
    counts = {v: values.count(v) for v in range(lo, hi + 1, step)}
    stack = max(counts.values())
    n = (hi - lo) // step
    W = max(380, 70 + 40 * (n + 1))
    H = 90 + 14 * stack
    L, R = 30, 30
    y0 = H - 52

    def X(v) -> float:
        return L + (v - lo) / (hi - lo) * (W - L - R)

    out = _svg(W, H, f"Dot plot of {x_label}")
    out.append(f'<line x1="{L - 10}" y1="{y0}" x2="{W - R + 10}" y2="{y0}" stroke="black" stroke-width="1.5"/>')
    for v in range(lo, hi + 1, step):
        out.append(
            f'<line x1="{X(v):.1f}" y1="{y0 - 5}" x2="{X(v):.1f}" y2="{y0 + 5}" stroke="black" stroke-width="1.2"/>'
        )
        out.append(f'<text x="{X(v):.1f}" y="{y0 + 20}" text-anchor="middle">{num(v)}</text>')
        for k in range(counts[v]):
            out.append(f'<circle cx="{X(v):.1f}" cy="{y0 - 12 - 14 * k:.1f}" r="5.5" fill="black"/>')
    out.append(
        f'<text x="{W / 2:.1f}" y="{H - 8}" text-anchor="middle" font-style="italic">{html.escape(x_label)}</text>'
    )
    out.append("</svg>")
    return "".join(out)


def box_svg(plots: list[tuple[str, tuple]], lo: int, hi: int, step: int, x_label: str) -> str:
    """Box plots on one number line: (name, (minimum, Q1, median, Q3, maximum)) each, every value on a tick."""
    for _, five in plots:
        assert all((v - lo) % step == 0 for v in five), "box plot values must sit on ticks"
    named = any(name for name, _ in plots)
    W = 470
    L, R, T = (80 if named else 30), 24, 16
    row = 56
    H = T + row * len(plots) + 62

    def X(v) -> float:
        return L + float(Fraction(v - lo, hi - lo)) * (W - L - R)

    y_axis = T + row * len(plots) + 8
    out = _svg(W, H, f"Box plot of {x_label}")
    for v in range(lo, hi + 1, step):
        out.append(f'<line x1="{X(v):.1f}" y1="{T}" x2="{X(v):.1f}" y2="{y_axis}" stroke="#e1e1e1" stroke-width="1"/>')
    out.append(
        f'<line x1="{X(lo):.1f}" y1="{y_axis}" x2="{X(hi):.1f}" y2="{y_axis}" stroke="black" stroke-width="1.5"/>'
    )
    n_ticks = (hi - lo) // step
    every = 2 if n_ticks > 12 else 1
    for i, v in enumerate(range(lo, hi + 1, step)):
        out.append(
            f'<line x1="{X(v):.1f}" y1="{y_axis}" x2="{X(v):.1f}" y2="{y_axis + 6}" stroke="black" stroke-width="1.2"/>'
        )
        if i % every == 0:
            out.append(f'<text x="{X(v):.1f}" y="{y_axis + 20}" text-anchor="middle">{num(v)}</text>')
    for r, (name, (mn, q1, md, q3, mx)) in enumerate(plots):
        yc = T + row * r + row / 2
        if name:
            out.append(
                f'<text x="{L - 12}" y="{yc + 4:.1f}" text-anchor="end" font-weight="bold">{html.escape(name)}</text>'
            )
        out.append(
            f'<line x1="{X(mn):.1f}" y1="{yc:.1f}" x2="{X(q1):.1f}" y2="{yc:.1f}" stroke="black" stroke-width="1.5"/>'
        )
        out.append(
            f'<line x1="{X(q3):.1f}" y1="{yc:.1f}" x2="{X(mx):.1f}" y2="{yc:.1f}" stroke="black" stroke-width="1.5"/>'
        )
        for v in (mn, mx):
            out.append(
                f'<line x1="{X(v):.1f}" y1="{yc - 9:.1f}" x2="{X(v):.1f}" y2="{yc + 9:.1f}" stroke="black" '
                'stroke-width="1.5"/>'
            )
        out.append(
            f'<rect x="{X(q1):.1f}" y="{yc - 15:.1f}" width="{X(q3) - X(q1):.1f}" height="30" fill="white" '
            'stroke="black" '
            'stroke-width="1.5"/>'
        )
        out.append(
            f'<line x1="{X(md):.1f}" y1="{yc - 15:.1f}" x2="{X(md):.1f}" y2="{yc + 15:.1f}" stroke="black" '
            'stroke-width="2"/>'
        )
    out.append(
        f'<text x="{(X(lo) + X(hi)) / 2:.1f}" y="{H - 10}" text-anchor="middle" font-style="italic">'
        f"{html.escape(x_label)}</text>"
    )
    out.append("</svg>")
    return "".join(out)


ONEVAR = "One-variable data: distributions and measures of center and spread"


def onum(family, level, fmt, stem, exact, steps, mistakes, counts: bool = False, **kw) -> MathItem | None:
    """numeric() for one-variable data. counts=True keeps only whole-number wrong answers."""
    if counts:
        mistakes = [(v, w) for v, w in mistakes if Fraction(v).denominator == 1]
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=ONEVAR, **kw)


def otext(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=ONEVAR, **kw)


def mean(xs) -> Fraction:
    return Fraction(sum(xs)) / len(xs)


def median(xs) -> Fraction:
    s = sorted(xs)
    n = len(s)
    return Fraction(s[n // 2]) if n % 2 else Fraction(s[n // 2 - 1] + s[n // 2], 2)


def expand(values, freqs) -> list:
    return [v for v, f in zip(values, freqs, strict=True) for _ in range(f)]


def freq_table(values, freqs, vh: str = "Value", fh: str = "Frequency", title: str = "") -> str:
    lines = ([title] if title else []) + [f"| {vh} | {fh} |", "|---|---|"]
    lines += [f"| {num(v)} | {num(f)} |" for v, f in zip(values, freqs, strict=True)]
    return "\n".join(lines)


def listed(xs) -> str:
    """A data set as the SAT prints it: '4, 7, 9, 12'."""
    return ", ".join(num(x) for x in xs)


def listed_and(xs) -> str:
    """Numbers in a sentence: '30, 23, and 25'."""
    xs = [num(x) for x in xs]
    return xs[0] if len(xs) == 1 else f"{xs[0]} and {xs[1]}" if len(xs) == 2 else ", ".join(xs[:-1]) + f", and {xs[-1]}"


def nth(k: int) -> str:
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


# ----------------------------------------------------------------------------- 1. reading charts and tables

BAR_SETS = [
    ("Favorite pet", "Pet", ["Dog", "Cat", "Fish", "Bird", "Rabbit"], "chose"),
    ("Favorite season", "Season", ["Winter", "Spring", "Summer", "Fall"], "chose"),
    ("Favorite sport", "Sport", ["Soccer", "Basketball", "Tennis", "Swimming", "Track"], "chose"),
]
DOT_SETS = [
    ("Number of books read last month", "students", "read exactly {v} books", "read more than {v} books"),
    ("Number of goals scored in a game", "games", "had exactly {v} goals", "had more than {v} goals"),
    ("Number of pets owned", "students", "own exactly {v} pets", "own more than {v} pets"),
]


def read_charts(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "read_charts", level, fmt)
    return retry(_read, rng, level, fmt, kind)


def _bars(rng: random.Random, n: int, step: int) -> list[int]:
    while True:
        counts = [step * rng.randint(1, 12 if step == 1 else 10) for _ in range(n)]
        if len(set(counts)) == n:
            return counts


def _read(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1: read a bar graph, dot plot, or frequency table. Easy: one bar, the difference or sum of two bars, which
    bar has a count, a count from a dot plot, or the table that matches a list. Medium: the largest (or smallest) data
    value in a frequency table, or everything at or above a cutoff in a grouped table. Hard: several readings feed
    another step (the total of all values, or how many lie above a cutoff)."""
    fam = "read_charts"
    if kind in ("one", "diff", "sum", "which"):
        title, axis, cats, verb = rng.choice(BAR_SETS)
        step = rng.choice([1, 2, 5])
        counts = _bars(rng, len(cats), step)
        fig = bar_svg(cats, counts, axis, "Number of students", title)
        intro = f"The bar graph shows the results of a survey in which each student chose a favorite {axis.lower()}."
        i, j = rng.sample(range(len(cats)), 2)
        if counts[i] < counts[j]:
            i, j = j, i
        a, b = cats[i].lower(), cats[j].lower()
        if kind == "which":
            shown = [k for k in range(len(cats)) if k != i]
            rng.shuffle(shown)
            stem = f"{intro} Which {axis.lower()} was chosen by exactly {counts[i]} students?"
            wrong = [(cats[k], f"the {cats[k].lower()} bar shows {counts[k]} students") for k in shown]
            return otext(fam, level, stem, cats[i], [f"The {a} bar reaches {counts[i]}."], wrong, figure=fig)
        if kind == "one":
            stem = f"{intro} How many students chose {a}?"
            nb = [counts[k] for k in (i - 1, i + 1) if 0 <= k < len(cats)]
            mistakes = [(c, "this reads the bar next to it") for c in nb] + [
                (max(counts), "this is the tallest bar, not the one asked about"),
                (sum(counts), "this is the total for all the bars"),
            ]
            return onum(fam, level, fmt, stem, counts[i], [f"The {a} bar reaches {counts[i]}."], mistakes, figure=fig)
        if kind == "diff":
            stem = f"{intro} How many more students chose {a} than {b}?"
            ans = counts[i] - counts[j]
            steps = [
                f"{cats[i]}: {counts[i]}. {cats[j]}: {counts[j]}.",
                f"Difference: {counts[i]} {MINUS} {counts[j]} = {ans}.",
            ]
            mistakes = [
                (counts[i], f"this is the {a} bar alone, not the difference"),
                (counts[j], f"this is the {b} bar alone"),
                (counts[i] + counts[j], "this adds the two bars instead of subtracting"),
                (ans + step, "this misreads one bar by a gridline"),
            ]
            return onum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
        stem = f"{intro} How many students chose {a} or {b}?"
        ans = counts[i] + counts[j]
        steps = [f"{cats[i]}: {counts[i]}. {cats[j]}: {counts[j]}.", f"Together: {counts[i]} + {counts[j]} = {ans}."]
        mistakes = [
            (counts[i], f"this counts only {a}"),
            (counts[j], f"this counts only {b}"),
            (counts[i] - counts[j], "this subtracts the two bars"),
            (sum(counts) - ans, f"this counts the students who chose neither {a} nor {b}"),
        ]
        return onum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    if kind == "dot":
        title, who, exact_, more_ = rng.choice(DOT_SETS)
        hi = rng.choice([5, 6, 7, 8])
        freqs = [rng.randint(0, 6) for _ in range(hi + 1)]
        v = rng.randint(1, hi - 1)
        if freqs[v] in (0, v) or sum(freqs) < 10:
            return None
        values = expand(range(hi + 1), freqs)
        fig = dot_svg(values, 0, hi, title)
        stem = f"The dot plot shows the data for {len(values)} {who}. How many of the {who} {exact_.format(v=v)}?"
        steps = [f"Count the dots above {v}: there are {freqs[v]}."]
        mistakes = [
            (v, f"this is the value {v}, not the number of dots above it"),
            (freqs[v - 1], f"this counts the dots above {v - 1}"),
            (freqs[v + 1], f"this counts the dots above {v + 1}"),
            (len(values), f"this is the total number of {who}"),
        ]
        return onum(fam, level, fmt, stem, freqs[v], steps, mistakes, figure=fig)
    if kind == "match":
        values_ = sorted(rng.sample(range(0, 7), 4))
        freqs = [rng.randint(1, 5) for _ in values_]
        if len(set(freqs)) < 3 or sorted(freqs) == freqs:
            return None
        data = expand(values_, freqs)
        rng.shuffle(data)
        stem = (
            f"The list shows the number of goals a soccer team scored in each of its {len(data)} games: "
            f"{listed(data)}. "
            "Which frequency table matches the list?"
        )
        key = freq_table(values_, freqs, "Goals", "Number of games")
        k = rng.randrange(len(values_))
        off = list(freqs)
        off[k] += 1
        shifted = [freqs[-1]] + freqs[:-1]
        wrong = [
            (freq_table(freqs, values_, "Goals", "Number of games"), "this swaps the two columns"),
            (freq_table(values_, off, "Goals", "Number of games"), f"this miscounts the games with {values_[k]} goals"),
            (
                freq_table(values_, shifted, "Goals", "Number of games"),
                "this lines up each count with the wrong number of goals",
            ),
        ]
        if len({w for w, _ in wrong} | {key}) < 4:
            return None
        steps = [
            "Count each value in the list: "
            + ", ".join(f"{v} goals: {f} games" for v, f in zip(values_, freqs, strict=True))
            + "."
        ]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "maxval":
        start, gap = rng.choice([(2, 2), (4, 2), (5, 5), (10, 5), (1, 1), (3, 3)])
        values_ = [start + gap * k for k in range(5)]
        freqs = [rng.randint(1, 9) for _ in range(5)]
        ask_max = rng.random() < 0.65
        if ask_max:
            freqs[-1] = 0
            if rng.random() < 0.4:
                freqs[-2] = 0
        else:
            freqs[0] = 0
        present = [v for v, f in zip(values_, freqs, strict=True) if f]
        ans = max(present) if ask_max else min(present)
        mode_v = values_[freqs.index(max(freqs))]
        if len(set(freqs)) < 4 or freqs.count(max(freqs)) > 1:
            return None
        passage = freq_table(values_, freqs)
        word = "maximum" if ask_max else "minimum"
        stem = f"The frequency table summarizes a data set. What is the {word} data value?"
        steps = [
            "A value with frequency 0 is not in the data, so skip it.",
            f"The {'largest' if ask_max else 'smallest'} value with a frequency greater than 0 is {num(ans)}.",
        ]
        mistakes = [
            (values_[-1] if ask_max else values_[0], "this value has a frequency of 0, so it never occurs"),
            (max(freqs), "this is the largest frequency, not a data value"),
            (mode_v, "this is the value that occurs most often"),
            (freqs[values_.index(ans)], f"this is how often {num(ans)} occurs, not a data value"),
        ]
        return onum(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "cutoff":
        width = 10
        lows = [10 * k for k in range(1, 6)] if rng.random() < 0.5 else [10 * k for k in range(2, 7)]
        freqs = [rng.randint(2, 15) for _ in lows]
        c = rng.randint(1, 3)
        cut = lows[c]
        ans = sum(freqs[c:])
        rows = "\n".join(f"| {lo} to {lo + width - 1} | {f} |" for lo, f in zip(lows, freqs, strict=True))
        passage = f"Ages of people at a park\n| Age (years) | Number of people |\n|---|---|\n{rows}"
        stem = (
            f"The table shows the ages of {sum(freqs)} people at a park. How many of the people are at least {cut} "
            "years old?"
        )
        steps = [f"Add the rows from {cut} up: " + " + ".join(num(f) for f in freqs[c:]) + f" = {ans}."]
        mistakes = [
            (freqs[c], f"this counts only the {cut} to {cut + width - 1} row"),
            (
                sum(freqs[c + 1 :]),
                f"this leaves out the {cut} to {cut + width - 1} row, but at least {cut} includes it",
            ),
            (sum(freqs[:c]), f"this counts the people younger than {cut}"),
            (sum(freqs), "this counts everyone"),
        ]
        return onum(fam, level, fmt, stem, ans, steps, mistakes, passage=passage, counts=True)
    if kind == "total":
        values_ = list(range(0, 5))
        freqs = [rng.randint(1, 9) for _ in values_]
        ans = sum(v * f for v, f in zip(values_, freqs, strict=True))
        passage = freq_table(values_, freqs, "Number of pets", "Number of students")
        stem = (
            "The table shows how many pets each student in a class owns. What is the total number of pets owned by "
            "the "
            "students in the class?"
        )
        steps = [
            "Multiply each number of pets by how many students own that many: "
            + " + ".join(f"{v}({f})" for v, f in zip(values_, freqs, strict=True))
            + f" = {ans}."
        ]
        mistakes = [
            (sum(freqs), "this is the number of students, not the number of pets"),
            (sum(values_), "this adds the numbers of pets listed, ignoring how many students own each"),
            (sum(v + f for v, f in zip(values_, freqs, strict=True)), "this adds each row instead of multiplying"),
            (max(values_) * sum(freqs), "this gives every student the largest number of pets"),
        ]
        return onum(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    # above: a dot plot, then everything above a cutoff
    title, who, exact_, more_ = rng.choice(DOT_SETS)
    hi = rng.choice([7, 8, 9, 10])
    freqs = [rng.randint(0, 5) for _ in range(hi + 1)]
    v = rng.randint(3, hi - 2)
    ans = sum(freqs[v + 1 :])
    if freqs[v] == 0 or ans == 0 or sum(freqs) < 14:
        return None
    values = expand(range(hi + 1), freqs)
    fig = dot_svg(values, 0, hi, title)
    stem = f"The dot plot shows the data for {len(values)} {who}. How many of the {who} {more_.format(v=v)}?"
    steps = [f"Add the dots above {v + 1} through {hi}: " + " + ".join(str(f) for f in freqs[v + 1 :]) + f" = {ans}."]
    mistakes = [
        (ans + freqs[v], f"this also counts the {who} at exactly {v}"),
        (freqs[v + 1], f"this counts only the dots above {v + 1}"),
        (len(values) - ans, f"this counts the {who} at {v} or less"),
        (hi - v, "this counts the values on the number line, not the dots"),
    ]
    return onum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig, counts=True)


VARIANTS["read_charts"] = {
    "easy": [("one", 1, 0.5), ("diff", 1, 0.5), ("sum", 1, 0.5), ("which", 1, 0.0), ("dot", 1, 0.5), ("match", 1, 0.0)],
    "medium": [("maxval", 1, 0.75), ("cutoff", 1, 0.75)],
    "hard": [("total", 1, 0.75), ("above", 1, 0.75)],
}


# ----------------------------------------------------------------------------- 2. mean, median, mode, range

DAY_BARS = [  # (title, x axis, bars, y axis, what the question asks for)
    (
        "Books sold each day",
        "Day",
        ["Mon", "Tue", "Wed", "Thu", "Fri"],
        "Number of books",
        "mean number of books sold per day",
    ),
    (
        "Rainfall each month",
        "Month",
        ["Mar", "Apr", "May", "Jun"],
        "Rainfall (millimeters)",
        "mean monthly rainfall, in millimeters",
    ),
    (
        "Visitors each day",
        "Day",
        ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        "Number of visitors",
        "mean number of visitors per day",
    ),
]
ORDERINGS = [
    "mode < median < mean",
    "mean < median < mode",
    "median < mode < mean",
    "mode < mean < median",
    "median < mean < mode",
    "mean < mode < median",
]


def _order_reason(order: str, trio: dict) -> str:
    """Why an ordering of mean, median, and mode is wrong, named by the pairs it puts in the wrong order."""
    names = order.split(" < ")
    bad = [(x, y) for i, x in enumerate(names) for y in names[i + 1 :] if trio[x] > trio[y]]

    def the(n: str) -> str:
        return f"the {n} ({_about(trio[n])})"

    if len(bad) == 3:
        true = " < ".join(f"{n} ({_about(trio[n])})" for n in sorted(trio, key=trio.get))
        return f"this is the true order reversed: {true}"
    if len(bad) == 1:
        (x, y) = bad[0]
        return f"{the(x)} is greater than {the(y)}, not less"
    (x1, y1), (x2, y2) = bad
    if x1 == x2:
        return f"{the(x1)} is greater than both {the(y1)} and {the(y2)}"
    return f"{the(y1)} is less than both {the(x1)} and {the(x2)}"


def center_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "center_measures", level, fmt)
    return retry(_center, rng, level, fmt, kind)


def _center(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2: the mean, median, mode, or range. Easy: the median of a short ordered list, the mean of a few small
    numbers, or the mean of bars read off a bar graph. Medium: an unordered or even-count list, a frequency table,
    ordering the mean, median, and mode when one far-out value pulls the mean, or which measure is not equal to a
    value. Hard: compare the medians of two frequency tables of different sizes."""
    fam = "center_measures"
    if kind == "median_odd":
        n = rng.choice([5, 7])
        xs = sorted(rng.sample(range(2, 60), n))
        md, mn = median(xs), mean(xs)
        if mn == md:
            return None
        stem = f"What is the median of the data set {listed(xs)}?"
        steps = [
            f"The list is already in order and has {n} values, so the median is the {nth(n // 2 + 1)} value: {num(md)}."
        ]
        mistakes = [
            (mn, "this is the mean, not the median"),
            (xs[-1] - xs[0], "this is the range"),
            (xs[n // 2 - 1], "this is the value just before the middle"),
            (xs[n // 2 + 1], "this is the value just after the middle"),
        ]
        return onum(fam, level, fmt, stem, md, steps, mistakes)
    if kind == "mean_small":
        n = rng.choice([3, 4, 5])
        xs = sorted(rng.sample(range(1, 30), n))
        mn, md = mean(xs), median(xs)
        if mn.denominator != 1 or mn == md:
            return None
        stem = f"What is the mean of the numbers {listed(xs)}?"
        steps = [f"Add: {' + '.join(num(x) for x in xs)} = {sum(xs)}.", f"Divide by {n}: {sum(xs)} ÷ {n} = {num(mn)}."]
        mistakes = [
            (md, "this is the median, not the mean"),
            (sum(xs), f"this is the sum; it still needs dividing by {n}"),
            (Fraction(sum(xs), n - 1), f"this divides by {n - 1} instead of {n}"),
            (xs[-1] - xs[0], "this is the range"),
        ]
        return onum(fam, level, fmt, stem, mn, steps, mistakes)
    if kind == "bar_mean":
        title, axis, cats, ylab, ask = rng.choice(DAY_BARS)
        step = rng.choice([2, 5, 10])
        counts = [step * rng.randint(1, 10) for _ in cats]
        mn = mean(counts)
        if mn.denominator != 1 or mn == median(counts) or len(set(counts)) < len(cats) - 1:
            return None
        fig = bar_svg(cats, counts, axis, ylab, title)
        stem = (
            f"The bar graph shows {title.lower()} for {len(cats)} {axis.lower()}s. What is the {ask} for these "
            f"{len(cats)} {axis.lower()}s?"
        )
        steps = [f"Read the bars: {listed(counts)}.", f"Mean: {sum(counts)} ÷ {len(cats)} = {num(mn)}."]
        mistakes = [
            (median(counts), "this is the median of the bars"),
            (sum(counts), f"this is the total; it still needs dividing by {len(cats)}"),
            (max(counts), "this is the tallest bar"),
            (Fraction(max(counts) + min(counts), 2), "this averages only the tallest and shortest bars"),
        ]
        return onum(fam, level, fmt, stem, mn, steps, mistakes, figure=fig)
    if kind == "median_even":
        n = rng.choice([6, 8])
        xs = rng.sample(range(3, 80), n)
        s = sorted(xs)
        md = median(xs)
        if xs == s or md.denominator != 1 and (md * 2).denominator != 1:
            return None
        unsorted_mid = Fraction(xs[n // 2 - 1] + xs[n // 2], 2)
        stem = f"What is the median of the data set {listed(xs)}?"
        steps = [
            f"Put the values in order: {listed(s)}.",
            f"There are {n} values, so the median is the mean of the {nth(n // 2)} and {nth(n // 2 + 1)} values: "
            f"({num(s[n // 2 - 1])} + {num(s[n // 2])}) ÷ 2 = {dec(md)}.",
        ]
        mistakes = [
            (unsorted_mid, "this takes the middle of the list without putting it in order first"),
            (s[n // 2 - 1], "this uses only one of the two middle values"),
            (s[n // 2], "this uses only one of the two middle values"),
            (mean(xs), "this is the mean, not the median"),
        ]
        return onum(fam, level, fmt, stem, md, steps, mistakes, decimals=True)
    if kind in ("freq_mean", "freq_median"):
        start, gap = rng.choice([(1, 1), (2, 2), (10, 5), (5, 5), (0, 1)])
        values_ = [start + gap * k for k in range(5)]
        freqs = [rng.randint(1, 8) for _ in range(5)]
        data = expand(values_, freqs)
        if kind == "freq_mean":
            mn = mean(data)
            if (mn * 100).denominator != 1 or mn == values_[2]:
                return None
            stem = "The frequency table summarizes a data set. What is the mean of the data?"
            steps = [
                "Total of the values: "
                + " + ".join(f"{num(v)}({f})" for v, f in zip(values_, freqs, strict=True))
                + f" = {sum(data)}.",
                f"There are {len(data)} values in all, so the mean is {sum(data)} ÷ {len(data)} = {dec(mn)}.",
            ]
            mistakes = [
                (Fraction(sum(data), 5), "this divides by the number of rows instead of the number of values"),
                (mean(values_), "this averages the listed values without using their frequencies"),
                (median(data), "this is the median, not the mean"),
                (Fraction(sum(freqs), 5), "this averages the frequencies"),
            ]
            return onum(fam, level, fmt, stem, mn, steps, mistakes, passage=freq_table(values_, freqs), decimals=True)
        if len(data) % 2 == 0:
            return None
        md = median(data)
        k = len(data) // 2 + 1
        mode_v = values_[freqs.index(max(freqs))]
        if md == values_[2] or freqs.count(max(freqs)) > 1:
            return None
        stem = "The frequency table summarizes a data set. What is the median of the data?"
        steps = [
            f"There are {len(data)} values, so the median is the {nth(k)} value in order.",
            "Count down the frequencies: "
            + ", ".join(
                f"{num(v)} covers values {sum(freqs[:i]) + 1}–{sum(freqs[: i + 1])}" for i, v in enumerate(values_)
            )
            + f". The {nth(k)} value is {num(md)}.",
        ]
        mistakes = [
            (values_[2], "this is the value in the middle row, not the middle data value"),
            (mode_v, "this is the mode, the value with the largest frequency"),
            (mean(data), "this is the mean, not the median"),
            (k, "this is the position of the median, not its value"),
        ]
        return onum(fam, level, fmt, stem, md, steps, mistakes, passage=freq_table(values_, freqs), decimals=True)
    if kind == "order":
        m = rng.randint(8, 30)
        a, b = sorted(rng.sample(range(1, 5), 2))
        if rng.random() < 0.65:  # the mode at the low end, one far-out large value: mode < median < mean
            xs = [m, m, m, m + a, m + a, m + b, m + b + rng.randint(10, 25)]
        else:  # the mode at the high end, one far-out small value: mean < median < mode
            xs = [m - b - rng.randint(10, 25), m - b, m - a, m - a, m, m, m]
            if xs[0] <= 0:
                return None
        xs = sorted(xs)
        out_v = xs[-1] if xs[-1] - xs[-2] > 5 else xs[0]
        mn, md = mean(xs), median(xs)
        mode_v = max(set(xs), key=xs.count)
        trio = {"mean": mn, "median": md, "mode": Fraction(mode_v)}
        if len(set(trio.values())) < 3:
            return None
        key = " < ".join(sorted(trio, key=trio.get))
        stem = (
            f"A data set consists of the values {listed(xs)}. Which of the following correctly orders the mean, "
            "median, and mode of the data set?"
        )
        steps = [
            f"Mode: {mode_v} (it appears {xs.count(mode_v)} times). Median: the {nth(len(xs) // 2 + 1)} value, "
            f"{dec(md)}.",
            f"Mean: {sum(xs)} ÷ {len(xs)} {eq(mn)}, pulled {'up' if mn > md else 'down'} by {out_v}.",
            f"So {key}.",
        ]
        wrong = [(o, "this ordering doesn't match the values found above") for o in ORDERINGS if o != key]
        rng.shuffle(wrong)
        wrong = wrong[:4]
        wrong = [(o, _order_reason(o, trio)) for o, _ in wrong]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "not_equal":
        X = rng.choice([8, 10, 12, 14, 16, 18, 20])
        odd = rng.choice(["range", "mean"])
        if odd == "range":
            a = rng.randint(2, X // 2 - 1)
            b = rng.randint(1, a - 1) if a > 1 else 0
            xs = sorted([X - a, X - b, X, X, X + b, X + a])
            if 2 * a == X:
                return None
        else:
            d1 = rng.randint(1, X // 2 - 1)
            xs = sorted([X - d1, X, X, X, 2 * X - d1])
            if Fraction(6 * X - 2 * d1, 5) == X:
                return None
        meas = {
            "The mean": mean(xs),
            "The median": median(xs),
            "The mode": Fraction(max(set(xs), key=xs.count)),
            "The range": Fraction(xs[-1] - xs[0]),
        }
        if sum(v == X for v in meas.values()) != 3:
            return None
        key = next(k for k, v in meas.items() if v != X)
        stem = f"For the data set {listed(xs)}, which of the following is NOT equal to {X}?"
        steps = [
            f"Mean {eq(meas['The mean'])}, median = {dec(meas['The median'])}, mode = {dec(meas['The mode'])}, range = "
            f"{xs[-1]} {MINUS} {xs[0]} = {dec(meas['The range'])}."
        ]
        wrong = [(k, f"{k.lower()} is {dec(v)}, which does equal {X}") for k, v in meas.items() if k != key]
        return otext(fam, level, stem, key, steps, wrong, fixed_choices=list(meas))
    # hard: two medians from frequency tables of different sizes
    gap = rng.choice([1, 2, 5])
    values_ = [gap * k for k in range(1, 6)]
    while True:
        fa = [rng.randint(1, 4) for _ in range(5)]
        fb = [rng.randint(1, 5) for _ in range(5)]
        if sum(fa) % 2 == 1 and sum(fb) % 2 == 0 and sum(fa) != sum(fb):
            break
    da, db = expand(values_, fa), expand(values_, fb)
    ma, mb = median(da), median(db)
    if ma == mb:
        return None
    hi_, lo_ = ("B", "A") if mb > ma else ("A", "B")
    diff = abs(mb - ma)
    sb = sorted(db)
    nb = len(db)
    one_mid = abs(Fraction(sb[nb // 2 - 1]) - ma) if hi_ == "B" else abs(ma - sb[nb // 2 - 1])
    passage = "\n".join(
        ["| Value | Group A frequency | Group B frequency |", "|---|---|---|"]
        + [f"| {num(v)} | {a} | {b} |" for v, a, b in zip(values_, fa, fb, strict=True)]
    )
    stem = (
        f"The table shows the frequencies of the values in two data sets, group A ({len(da)} values) and group B "
        f"({len(db)} values). How much greater is the median of group {hi_} than the median of group {lo_}?"
    )
    steps = [
        f"Group A has {len(da)} values, so its median is the {nth(len(da) // 2 + 1)} value: {dec(ma)}.",
        f"Group B has {len(db)} values, so its median is the mean of the {nth(nb // 2)} and {nth(nb // 2 + 1)} values: "
        f"({num(sb[nb // 2 - 1])} + {num(sb[nb // 2])}) ÷ 2 = {dec(mb)}.",
        f"Difference: {dec(diff)}.",
    ]
    other_mid = abs(Fraction(sb[nb // 2]) - ma)
    mistakes = [
        (one_mid, "this uses only the first of group B's two middle values"),
        (other_mid, "this uses only the second of group B's two middle values"),
        (abs(mean(db) - mean(da)), "this compares the means, not the medians"),
        (max(ma, mb), f"this is the median of group {hi_} alone"),
        (min(ma, mb), f"this is the median of group {lo_} alone"),
    ]
    return onum(fam, level, fmt, stem, diff, steps, mistakes, passage=passage, decimals=True)


VARIANTS["center_measures"] = {
    "easy": [("median_odd", 1, 0.5), ("mean_small", 1, 0.5), ("bar_mean", 1, 0.5)],
    "medium": [
        ("median_even", 1, 0.75),
        ("freq_mean", 1, 0.75),
        ("freq_median", 1, 0.75),
        ("order", 1, 0.0),
        ("not_equal", 1, 0.0),
    ],
    "hard": [("two_medians", 1, 0.75)],
}


# ----------------------------------------------------------------------------- 3. box plots and grouped data

BOX_TOPICS = [
    ("Test score", 5, 40, 100),
    ("Height (centimeters)", 2, 10, 40),
    ("Time (minutes)", 5, 0, 60),
    ("Number of points", 1, 0, 20),
]


def _five(rng: random.Random, step: int, lo: int, hi: int) -> tuple[int, ...]:
    """Five distinct tick values lo <= min < Q1 < median < Q3 < max <= hi."""
    ticks = list(range(lo, hi + 1, step))
    return tuple(sorted(rng.sample(ticks, 5)))


def box_grouped(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "box_grouped", level, fmt)
    return retry(_box, rng, level, fmt, kind)


def _box(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3: box plots and grouped data. Easy: read the median from a box plot. Medium: find the interval that holds
    the median in a grouped table, then pick a value that could be the median. Hard: compare two box plots (the
    difference of their ranges, or which statement must be true), or the smallest possible mean from intervals."""
    fam = "box_grouped"
    topic, step, lo, hi = rng.choice(BOX_TOPICS)
    if kind == "median":
        mn, q1, md, q3, mx = _five(rng, step, lo, hi)
        if (mn + mx) / 2 == md:
            return None
        fig = box_svg([("", (mn, q1, md, q3, mx))], lo, hi, step, topic)
        stem = "The box plot summarizes a data set. What is the median of the data set?"
        steps = [f"The median is the line inside the box: {num(md)}."]
        mistakes = [
            (q1, "this is the left edge of the box (the first quartile)"),
            (q3, "this is the right edge of the box (the third quartile)"),
            (Fraction(mn + mx, 2), "this is halfway between the smallest and largest values, not the median"),
            (mx, "this is the largest value"),
        ]
        return onum(fam, level, fmt, stem, md, steps, mistakes, figure=fig)
    if kind == "interval":
        lows = [10 * k for k in range(1, 6)]
        while True:
            freqs = [rng.randint(3, 14) for _ in lows]
            N = sum(freqs)
            if N % 2:
                break
        k = N // 2 + 1
        cum = [sum(freqs[: i + 1]) for i in range(5)]
        g = next(i for i, c in enumerate(cum) if c >= k)
        if g in (0, 4):
            return None
        rows = "\n".join(f"| {lo_} to {lo_ + 9} | {f} |" for lo_, f in zip(lows, freqs, strict=True))
        passage = f"Minutes spent exercising\n| Minutes | Number of people |\n|---|---|\n{rows}"
        stem = (
            f"The table summarizes the number of minutes {N} people spent exercising on one day. Which of the "
            "following "
            "could be the median number of minutes?"
        )
        ans = lows[g] + rng.randint(1, 8)
        steps = [
            f"With {N} values, the median is the {nth(k)} value in order.",
            "Running totals: " + ", ".join(f"{lows[i]} to {lows[i] + 9}: {cum[i]}" for i in range(5)) + ".",
            f"The {nth(k)} value falls in the {lows[g]} to {lows[g] + 9} row, so only a value in that row could be the "
            f"median: {ans}.",
        ]
        mistakes = [
            (
                lows[g - 1] + rng.randint(1, 8),
                f"this is in the {lows[g - 1]} to {lows[g - 1] + 9} row, but the {nth(k)} value is in a later row",
            ),
            (
                lows[g + 1] + rng.randint(1, 8),
                f"this is in the {lows[g + 1]} to {lows[g + 1] + 9} row, but the {nth(k)} value is in an earlier row",
            ),
            (Fraction(k), "this is the position of the median, not its value"),
        ]
        if g != 2:
            mistakes.append(
                (lows[2] + 5, "this is from the middle row of the table, not the row with the middle value")
            )
        mistakes = [(v, w) for v, w in mistakes if not lows[g] <= v <= lows[g] + 9]
        return onum(fam, level, "mcq", stem, ans, steps, mistakes, passage=passage)
    if kind in ("ranges", "must"):
        topic, step, lo, hi = rng.choice(BOX_TOPICS[:2])
        a, b = _five(rng, step, lo, hi), _five(rng, step, lo, hi)
        ra, rb = a[4] - a[0], b[4] - b[0]
        ia, ib = a[3] - a[1], b[3] - b[1]
        fig = box_svg([("Class A", a), ("Class B", b)], lo, hi, step, topic)
        if kind == "ranges":
            if ra == rb or ia - ib == ra - rb:
                return None
            big, small = ("A", "B") if ra > rb else ("B", "A")
            diff = abs(ra - rb)
            stem = (
                "The box plots summarize the data for class A and class B. What is the difference between the range of "
                f"class {big}'s data and the range of class {small}'s data?"
            )
            steps = [
                f"Range of A: {num(a[4])} {MINUS} {num(a[0])} = {ra}. Range of B: {num(b[4])} {MINUS} {num(b[0])} = "
                f"{rb}.",
                f"Difference: {diff}.",
            ]
            mistakes = [
                (abs(ia - ib), "this compares the lengths of the boxes, not whisker to whisker"),
                (abs(a[2] - b[2]), "this compares the medians"),
                (max(ra, rb), f"this is the range of class {big} alone"),
                (abs(a[4] - b[4]), "this compares only the largest values"),
            ]
            return onum(fam, level, fmt, stem, diff, steps, mistakes, figure=fig)
        facts = {
            "median": (a[2], b[2], "median"),
            "range": (ra, rb, "range"),
            "iqr": (ia, ib, "interquartile range"),
        }
        if len({x[0] - x[1] for x in facts.values()} | {0}) < 4 or any(x[0] == x[1] for x in facts.values()):
            return None
        true_k = rng.choice(list(facts))
        fa, fb, name = facts[true_k]
        top, bot = ("A", "B") if fa > fb else ("B", "A")
        key = f"The {name} of class {top}'s data is greater than the {name} of class {bot}'s data."
        wrong = [
            (
                f"The mean of class {top}'s data is greater than the mean of class {bot}'s data.",
                "a box plot does not show the mean, so this cannot be known",
            )
        ]
        for k_, (x, y, nm) in facts.items():
            if k_ == true_k:
                continue
            t2, b2 = ("A", "B") if x < y else ("B", "A")  # the false direction
            wrong.append(
                (
                    f"The {nm} of class {t2}'s data is greater than the {nm} of class {b2}'s data.",
                    f"this is false: the {nm} of class {b2}'s data is greater",
                )
            )
        stem = (
            "The box plots summarize the data for class A and class B. Which of the following statements must be true?"
        )
        steps = [
            f"Medians: A {num(a[2])}, B {num(b[2])}. Ranges: A {ra}, B {rb}. Interquartile ranges: A {ia}, B {ib}.",
            f"So the {name} of class {top}'s data is greater; a box plot never shows the mean.",
        ]
        return otext(fam, level, stem, key, steps, wrong, figure=fig)
    # the smallest (or largest) possible mean from intervals of whole numbers
    lows = [10 * k for k in range(1, 5)]
    freqs = [rng.randint(1, 8) for _ in lows]
    N = sum(freqs)
    smallest = rng.random() < 0.6
    ends = lows if smallest else [x + 9 for x in lows]
    exact = Fraction(sum(e * f for e, f in zip(ends, freqs, strict=True)), N)
    if (exact * 100).denominator != 1:
        return None
    rows = "\n".join(f"| {x} to {x + 9} | {f} |" for x, f in zip(lows, freqs, strict=True))
    passage = f"Scores on a quiz\n| Score | Number of students |\n|---|---|\n{rows}"
    word = "smallest" if smallest else "largest"
    stem = f"The table summarizes the whole-number quiz scores of {N} students. What is the {word} possible mean score?"
    steps = [
        f"For the {word} mean, give every student in a row the {'lowest' if smallest else 'highest'} score that row "
        "allows.",
        "Total: "
        + " + ".join(f"{e}({f})" for e, f in zip(ends, freqs, strict=True))
        + f" = {sum(e * f for e, f in zip(ends, freqs, strict=True))}.",
        f"Mean: {sum(e * f for e, f in zip(ends, freqs, strict=True))} ÷ {N} = {dec(exact)}.",
    ]
    other = [x + 9 for x in lows] if smallest else lows
    mids = [Fraction(2 * x + 9, 2) for x in lows]
    mistakes = [
        (
            Fraction(sum(e * f for e, f in zip(other, freqs, strict=True)), N),
            f"this is the {'largest' if smallest else 'smallest'} possible mean",
        ),
        (
            Fraction(sum(e * f for e, f in zip(mids, freqs, strict=True)), N),
            "this uses the middle of each row, which is only an estimate",
        ),
        (
            Fraction(sum(e * f for e, f in zip(ends, freqs, strict=True)), len(lows)),
            "this divides by the number of rows instead of the number of students",
        ),
        (mean(ends), "this averages the row ends without using how many students are in each row"),
    ]
    return onum(fam, level, fmt, stem, exact, steps, mistakes, passage=passage, decimals=True)


VARIANTS["box_grouped"] = {
    "easy": [("median", 1, 0.15)],
    "medium": [("interval", 1, 0.0)],
    "hard": [("ranges", 1, 0.5), ("must", 1, 0.0), ("bounds", 1, 0.4)],
}


# ----------------------------------------------------------------------------- 4. how changes affect the measures

MEAN_STATES = {
    1: "The mean of the new data set is greater than the mean of the original data set.",
    -1: "The mean of the new data set is less than the mean of the original data set.",
    0: "The mean of the new data set is equal to the mean of the original data set.",
}
ROMAN = ["I only", "II only", "I and II", "Neither I nor II"]


def data_change(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "data_change", level, fmt)
    return retry(_change_data, rng, level, kind)


def _roman_reason(choice: str, truth: tuple[bool, bool], one: tuple[str, str], two: tuple[str, str]) -> str:
    """Why an I / II choice is wrong: name each statement it gets wrong. one, two = (wording if true, if false)."""
    claims = {
        "I only": (True, False),
        "II only": (False, True),
        "I and II": (True, True),
        "Neither I nor II": (False, False),
    }
    bad = []
    for claim, real, (yes, no), n in zip(claims[choice], truth, (one, two), ("I", "II"), strict=True):
        if claim != real:
            bad.append(f"statement {n} is {'true' if real else 'false'}: {yes if real else no}")
    return "; ".join(bad)


def _about(v) -> str:
    """'36.5' or 'about 36.86' (a value in a sentence)."""
    v = Fraction(v)
    return dec(v) if (v * 100).denominator == 1 else f"about {dec(rnd(v, 2))}"


def _roman(truth: tuple[bool, bool]) -> str:
    return {
        (True, False): "I only",
        (False, True): "II only",
        (True, True): "I and II",
        (False, False): "Neither I nor II",
    }[truth]


def _change_data(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Type 4 (multiple choice only): how a change to the data affects the measures. Easy: one far-off value is added
    (the mean). Medium: the same number added to every value, the smallest value corrected, or which removal changes
    the mean most. Hard: a value added to a dot plot or frequency table (mean and median, in the I / II format), or
    values moved away from the median so only the spread changes."""
    fam = "data_change"
    if kind == "add":
        xs = sorted(rng.sample(range(20, 60), rng.choice([5, 6, 7])))
        low = rng.random() < 0.5
        v = xs[0] - rng.randint(8, 18) if low else xs[-1] + rng.randint(8, 25)
        if v <= 0:
            return None
        key = MEAN_STATES[-1 if low else 1]
        stem = (
            f"A data set consists of the values {listed(xs)}. The value {v} is added to the data set. Which of the "
            "following is true about the mean of the new data set?"
        )
        steps = [
            f"The original mean is {_about(mean(xs))}. Adding {v}, which is {'less' if low else 'greater'} than that "
            f"mean, pulls the mean {'down' if low else 'up'}."
        ]
        wrong = [
            (
                MEAN_STATES[1 if low else -1],
                f"{v} is {'less' if low else 'greater'} than the original mean, so it pulls the mean "
                f"{'down' if low else 'up'}",
            ),
            (
                MEAN_STATES[0],
                f"the mean stays the same only if the added value equals the old mean, {_about(mean(xs))}",
            ),
            (
                "There is not enough information to compare the means.",
                "every value is given, so the means can be compared",
            ),
        ]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "shift":
        c = rng.randint(3, 15)
        key = f"The median increases by {c}, and the range stays the same."
        stem = (
            f"Each value in a data set is increased by {c}. Which of the following is true about the median and the "
            "range of the new data set?"
        )
        steps = [
            f"Every value moves up by {c}, so the middle value moves up by {c}.",
            "The largest and smallest values both move up by the same amount, so their difference, the range, does not "
            "change.",
        ]
        wrong = [
            (
                f"The median and the range both increase by {c}.",
                "the range is a difference of two values that both move up, so it does not change",
            ),
            (
                f"The median stays the same, and the range increases by {c}.",
                f"the middle value moves up by {c} like every other value",
            ),
            ("Neither the median nor the range changes.", f"the median moves up by {c}"),
        ]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "fix_min":
        xs = sorted(rng.sample(range(20, 70), rng.choice([5, 7])))
        right = xs[0]
        wrong_v = right - rng.randint(5, 15)
        if wrong_v <= 0:
            return None
        shown = sorted([wrong_v] + xs[1:])
        stem = (
            f"A data set consists of the values {listed(shown)}. The value {wrong_v} was recorded by mistake; the "
            f"correct value is {right}. When {wrong_v} is replaced by {right}, which of the following is true?"
        )
        key = "The mean increases, and the median stays the same."
        steps = [
            f"Replacing {wrong_v} with {right} raises the total, so the mean increases.",
            f"{right} is still below the middle value, so the median, {num(median(shown))}, stays the same.",
        ]
        wrong = [
            (
                "The mean and the median both increase.",
                f"{right} is still below the middle value, so the median does not move",
            ),
            (
                "The mean stays the same, and the median increases.",
                "a larger value raises the total, so the mean increases",
            ),
            ("Neither the mean nor the median changes.", "the total goes up, so the mean increases"),
        ]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "remove":
        while True:
            xs = sorted(rng.sample(range(10, 80), 6))
            m = mean(xs)
            far = max(xs, key=lambda x: abs(x - m))
            dists = sorted(abs(x - m) for x in xs)
            if dists[-1] != dists[-2]:
                break
        near = min(xs, key=lambda x: abs(x - m))
        other_end = xs[-1] if far == xs[0] else xs[0]
        mid = sorted(xs)[2] if sorted(xs)[2] not in (far, near, other_end) else sorted(xs)[3]
        if len({far, near, other_end, mid}) < 4:
            return None
        stem = (
            f"A data set consists of the values {listed(xs)}. Removing which of the following values would change the "
            "mean the most?"
        )
        steps = [
            f"The mean is {_about(m)}.",
            f"Removing a value changes the mean most when that value is farthest from the mean: {far} is "
            f"{_about(abs(far - m))} away.",
        ]
        wrong = [
            (str(other_end), f"{other_end} is {_about(abs(other_end - m))} from the mean, closer than {far}"),
            (
                str(near),
                f"{near} is close to the mean ({_about(abs(near - m))} away), so removing it barely changes the mean",
            ),
            (str(mid), f"{mid} is only {_about(abs(mid - m))} from the mean"),
        ]
        return otext(fam, level, stem, str(far), steps, wrong)
    if kind == "dot_add":
        while True:
            m = rng.randint(5, 9)
            vals = sorted(
                [m - rng.randint(1, 4) for _ in range(3)] + [m, m, m] + [m + rng.randint(1, 4) for _ in range(3)]
            )
            same_mid = rng.random() < 0.6
            if not same_mid:
                vals[5] = m + 1
                vals = sorted(vals)
            if min(vals) >= 2:
                break
        low = rng.random() < 0.6
        add = 0 if low else 14
        new = sorted(vals + [add])
        mean_moves = mean(new) != mean(vals)
        med_moves = median(new) != median(vals)
        word = "decreases" if low else "increases"
        truth = (mean_moves, med_moves)
        fig = dot_svg(vals, 0, 14, "Number of hours")
        stem = (
            f"The dot plot shows the number of hours each of 9 students volunteered last month. A tenth student, who "
            f"volunteered {add} hours, is added to the data. Which of the following must be true for the new data set "
            f"of 10 values? I. The mean {word}. II. The median {word}."
        )
        steps = [
            f"Mean: before {_about(mean(vals))}, after {_about(mean(new))}, so the mean {word}.",
            f"Median: before, the 5th value is {num(median(vals))}; after, the mean of the 5th and 6th values is "
            f"{dec(median(new))}, " + ("so it stays the same." if not med_moves else f"so it {word}."),
        ]
        key = _roman(truth)
        verb = word[:-1]
        one = (f"the mean {word}", f"the mean does not {verb}")
        two = (f"the median {word}", f"the median stays at {num(median(vals))}")
        wrong = [(r, _roman_reason(r, truth, one, two)) for r in ROMAN if r != key]
        return otext(fam, level, stem, key, steps, wrong, figure=fig, fixed_choices=list(ROMAN))
    # spread: move the values above the median up and below it down
    while True:
        xs = sorted(rng.sample(range(10, 60), 7))
        d = rng.randint(2, 6)
        if xs[3] - xs[2] > 1:
            break
    new = [x - d for x in xs[:3]] + [xs[3]] + [x + d for x in xs[4:]]
    stmts = rng.choice(
        [
            ("The median changes.", "The range increases."),
            ("The range increases.", "The mean changes."),
            ("The mean stays the same.", "The standard deviation increases."),
        ]
    )
    facts = {
        "The median changes.": False,
        "The range increases.": True,
        "The mean changes.": False,
        "The mean stays the same.": True,
        "The standard deviation increases.": True,
    }
    truth = (facts[stmts[0]], facts[stmts[1]])
    stem = (
        f"A data set consists of the values {listed(xs)}. Each of the 3 values less than the median is decreased by "
        f"{d}, "
        f"and each of the 3 values greater than the median is increased by {d}. Which of the following must be true? "
        f"I. {stmts[0]} II. {stmts[1]}"
    )
    key = _roman(truth)
    steps = [
        f"The median, {xs[3]}, does not move. The total changes by {MINUS}3({d}) + 3({d}) = 0, so the mean stays the "
        "same.",
        "The values move farther from the center, so the range and the standard deviation increase.",
    ]
    words = {
        "The median changes.": ("the median changes", f"the median stays at {xs[3]}"),
        "The range increases.": ("the range increases", "the range does not increase"),
        "The mean changes.": ("the mean changes", "the total, and so the mean, stays the same"),
        "The mean stays the same.": ("the total, and so the mean, stays the same", "the mean changes"),
        "The standard deviation increases.": (
            "the values move away from the center, so the standard deviation increases",
            "",
        ),
    }
    wrong = [(r, _roman_reason(r, truth, words[stmts[0]], words[stmts[1]])) for r in ROMAN if r != key]
    return otext(fam, level, stem, key, steps, wrong, fixed_choices=list(ROMAN))


VARIANTS["data_change"] = {
    "easy": [("add", 1, 0.0)],
    "medium": [("shift", 1, 0.0), ("fix_min", 1, 0.0), ("remove", 1, 0.0)],
    "hard": [("dot_add", 1, 0.0), ("spread", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 5. comparing two data sets

CMP_STATES = {
    1: "The mean of data set A is greater than the mean of data set B.",
    -1: "The mean of data set A is less than the mean of data set B.",
    0: "The mean of data set A is equal to the mean of data set B.",
}
SD_STATES = {
    "A": "The standard deviation of data set A is greater than the standard deviation of data set B.",
    "B": "The standard deviation of data set B is greater than the standard deviation of data set A.",
    "=": "The standard deviations of data sets A and B are equal.",
    "?": "There is not enough information to compare the standard deviations.",
}


def compare_sets(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "compare_sets", level, fmt)
    return retry(_compare_sets, rng, level, fmt, kind)


def _sign(x) -> int:
    return (x > 0) - (x < 0)


def _cmp_reason(wrong_s: int, s: int, x: str, xv: str, y: str, yv: str, pre: str = "") -> str:
    """Why a comparison choice (greater / less / equal) is wrong, given the true sign s of x - y."""
    if s == 0:
        return f"{pre}{x} and {y} are both {xv}"
    if wrong_s == 0:
        return f"{pre}{x} is {xv} and {y} is {yv}, so they are not equal"
    return f"this reverses the comparison: {pre}{x} is {xv} and {y} is {yv}"


def _compare_sets(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 5: compare two data sets. Easy: compute and compare two short lists' means, or one list is the other plus
    one value, or how much greater one mean is. Medium: standard deviation by looking (a shifted copy has the same
    spread; values bunched near the center have less), or which list has a mean greater than its median. Hard: a
    frequency table with letters (symmetry decides), a summary table (what it can and cannot show), or how much the
    mean exceeds the median."""
    fam = "compare_sets"
    if kind in ("means", "extra"):
        a = sorted(rng.sample(range(2, 30), rng.choice([4, 5])))
        if kind == "means":
            b = sorted(rng.sample(range(2, 30), len(a)))
        else:
            b = sorted(a + [rng.randint(2, 40)])
        s = _sign(mean(a) - mean(b))
        key = CMP_STATES[s]
        intro = (
            f"Data set A consists of the values {listed(a)}. Data set B consists of the values {listed(b)}."
            if kind == "means"
            else f"Data set A consists of the values {listed(a)}. Data set B consists of the same values and one more "
            f"value, {num([x for x in b if b.count(x) > a.count(x)][0])}."
        )
        stem = f"{intro} Which of the following is true?"
        steps = [f"Mean of A: {sum(a)} ÷ {len(a)} {eq(mean(a))}. Mean of B: {sum(b)} ÷ {len(b)} {eq(mean(b))}."]
        wrong = [
            (t, _cmp_reason(k_, s, "the mean of A", show(mean(a)), "the mean of B", show(mean(b))))
            for k_, t in CMP_STATES.items()
            if k_ != s
        ]
        wrong.append(
            (
                "There is not enough information to compare the means.",
                "every value is given, so both means can be found",
            )
        )
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "howmuch":
        a = sorted(rng.sample(range(5, 40), 5))
        b = sorted(rng.sample(range(5, 40), 5))
        d = mean(a) - mean(b)
        if d <= 0 or (d * 10).denominator != 1:
            return None
        stem = (
            f"Data set A consists of the values {listed(a)}, and data set B consists of the values {listed(b)}. How "
            "much greater is the mean of data set A than the mean of data set B?"
        )
        steps = [
            f"Mean of A: {sum(a)} ÷ 5 = {dec(mean(a))}. Mean of B: {sum(b)} ÷ 5 = {dec(mean(b))}.",
            f"Difference: {dec(d)}.",
        ]
        mistakes = [
            (abs(median(a) - median(b)), "this compares the medians, not the means"),
            (sum(a) - sum(b), "this compares the totals without dividing by 5"),
            (mean(a), "this is the mean of A alone"),
            (abs((a[-1] - a[0]) - (b[-1] - b[0])), "this compares the ranges"),
        ]
        return onum(fam, level, fmt, stem, d, steps, mistakes, decimals=True)
    if kind in ("shift_sd", "bunched"):
        base_f = [rng.randint(0, 3) for _ in range(5)]
        base_f[2] = rng.randint(2, 4)
        if sum(base_f) < 8:
            return None
        if kind == "shift_sd":
            k = rng.randint(2, 4)
            va = expand(range(1, 6), base_f)
            vb = [v + k for v in va]
            key_k = "="
            steps = [
                f"Data set B is data set A with every value increased by {k}.",
                "Moving every value by the same amount does not change how spread out the values are, so the standard "
                "deviations are equal.",
            ]
            reasons = {
                "A": "the two plots have exactly the same shape, so neither is more spread out",
                "B": "B's values are larger, but they are not more spread out",
                "?": "the plots show every value, so the spreads can be compared by looking",
            }
        else:
            va = [3] * (sum(base_f) - 4) + [2, 2, 4, 4]
            vb = [3] * 2 + [1, 1, 5, 5] + [2, 4] * ((sum(base_f) - 6) // 2)
            if len(vb) != len(va) or mean(va) != mean(vb):
                vb = vb[: len(va)]
                if len(vb) != len(va) or mean(va) != mean(vb):
                    return None
            k = 0
            key_k = "B"
            steps = [
                "Both data sets are centered at 3.",
                "Data set A's values are bunched near 3, while data set B's values are farther from 3, so B has the "
                "greater standard deviation.",
            ]
            reasons = {
                "A": "A's values are bunched closer to the center, so A is less spread out",
                "=": "the means are equal, but B's values are farther from the center",
                "?": "the plots show every value, so the spreads can be compared by looking",
            }
        hi = max(va + vb)
        fig = dot_svg(va, 0, max(6, hi), "Data set A") + dot_svg(vb, 0, max(6, hi), "Data set B")
        stem = (
            "The dot plots show data sets A and B. Which of the following is true about the standard deviations of "
            "the two data sets?"
        )
        wrong = [(SD_STATES[x], reasons[x]) for x in SD_STATES if x != key_k]
        return otext(fam, level, stem, SD_STATES[key_k], steps, wrong, figure=fig)
    if kind == "skew":
        m = rng.randint(8, 14)  # every list stays positive
        right = [m - 2, m - 1, m, m + 1, m + rng.randint(15, 30)]
        left = [m - rng.randint(15, 30) + 20, m + 19, m + 20, m + 21, m + 22]
        sym1 = [m - 4, m - 2, m, m + 2, m + 4]
        sym2 = [m - 6, m - 1, m, m + 1, m + 6]
        if min(left) <= 0:
            return None
        sets = {"right": sorted(right), "left": sorted(left), "sym1": sym1, "sym2": sym2}
        if not (mean(sets["right"]) > median(sets["right"]) and mean(sets["left"]) < median(sets["left"])):
            return None
        stem = "For which of the following data sets is the mean greater than the median?"
        key = listed(sets["right"])
        steps = [
            f"In {key}, the one large value, {max(right)}, pulls the mean ({_about(mean(right))}) above the median "
            f"({num(median(right))})."
        ]
        wrong = [
            (
                listed(sets["left"]),
                f"here one small value pulls the mean ({_about(mean(sets['left']))}) below the median",
            ),
            (listed(sym1), "this list is symmetric, so its mean equals its median"),
            (listed(sym2), "this list is symmetric, so its mean equals its median"),
        ]
        return otext(fam, level, stem, key, steps, wrong)
    if kind == "letters":
        values_ = [2 * k for k in range(1, 6)] if rng.random() < 0.5 else [5 * k for k in range(1, 6)]
        sym = rng.random() < 0.5
        if sym:
            a, b, c = rng.sample([1, 2, 3, 4], 3)
            coefs = [a, b, c, b, a]
        else:
            coefs = [rng.randint(1, 4) for _ in range(5)]
            if coefs == coefs[::-1]:
                return None
        data = expand(values_, coefs)
        s = _sign(mean(data) - median(data))
        names = {
            1: "The mean is greater than the median.",
            -1: "The mean is less than the median.",
            0: "The mean is equal to the median.",
        }
        freq_txt = [("k" if c == 1 else f"{c}k") for c in coefs]
        passage = "\n".join(
            ["| Value | Frequency |", "|---|---|"]
            + [f"| {num(v)} | {f} |" for v, f in zip(values_, freq_txt, strict=True)]
        )
        stem = (
            "The frequency table summarizes a data set, where k is a positive integer. Which of the following is true"
            " about the mean and the median of the data set?"
        )
        steps = (
            [
                "The frequencies are the same on both sides of the middle value, so the data are symmetric and the "
                "mean equals the median."
            ]
            if s == 0
            else [
                f"Take k = 1 (the answer is the same for any k): the mean is {_about(mean(data))} and the median is "
                f"{dec(median(data))}."
            ]
        )
        wrong = [
            (
                t,
                _cmp_reason(k_, s, "the mean", _about(mean(data)), "the median", dec(median(data)), "for any k, "),
            )
            for k_, t in names.items()
            if k_ != s
        ]
        wrong.append(
            (
                "It cannot be determined without knowing the value of k.",
                "multiplying every frequency by the same k does not change the mean or the median",
            )
        )
        return otext(fam, level, stem, names[s], steps, wrong, passage=passage)
    if kind == "summary":
        ma, mb = rng.randint(70, 90), rng.randint(70, 90)
        sa, sb = rng.randint(4, 15), rng.randint(4, 15)
        if ma == mb or sa == sb:
            return None
        hi_sd, lo_sd = ("A", "B") if sa > sb else ("B", "A")
        hi_m, lo_m = ("A", "B") if ma > mb else ("B", "A")
        passage = "\n".join(
            [
                "Test scores",
                "| Class | Mean | Standard deviation |",
                "|---|---|---|",
                f"| A | {ma} | {sa} |",
                f"| B | {mb} | {sb} |",
            ]
        )
        stem = "The table summarizes the test scores of two classes. Which of the following statements must be true?"
        key = f"The scores in class {hi_sd} are more spread out than the scores in class {lo_sd}."
        steps = [
            f"A larger standard deviation means the scores are more spread out: {max(sa, sb)} > {min(sa, sb)}, so "
            f"class {hi_sd}'s scores are more spread out."
        ]
        wrong = [
            (f"The highest score was in class {hi_m}.", "the summary does not show any single score"),
            (f"Class {hi_m} has a greater median score than class {lo_m}.", "the summary gives means, not medians"),
            (
                f"Class {lo_m} has a greater mean score than class {hi_m}.",
                f"the table shows class {hi_m} has the greater mean",
            ),
        ]
        return otext(fam, level, stem, key, steps, wrong, passage=passage)
    xs = sorted(rng.sample(range(3, 25), 6) + [rng.randint(40, 70)])
    d = mean(xs) - median(xs)
    if d <= 0 or (d * 100).denominator != 1:
        return None
    stem = (
        f"A data set consists of the values {listed(xs)}. How much greater is the mean of the data set than the median?"
    )
    steps = [
        f"Mean: {sum(xs)} ÷ 7 = {dec(mean(xs))}. Median: the 4th value, {num(median(xs))}.",
        f"Difference: {dec(d)}.",
    ]
    mistakes = [
        (mean(xs), "this is the mean alone"),
        (median(xs), "this is the median alone"),
        (Fraction(sum(xs), 6) - median(xs), "this finds the mean by dividing by 6 instead of 7"),
        (Fraction(xs[0] + xs[-1], 2) - median(xs), "this uses the middle of the range instead of the mean"),
    ]
    return onum(fam, level, fmt, stem, d, steps, mistakes, decimals=True)


VARIANTS["compare_sets"] = {
    "easy": [("means", 1, 0.0), ("extra", 1, 0.0), ("howmuch", 1, 0.5)],
    "medium": [("shift_sd", 1, 0.0), ("bunched", 1, 0.0), ("skew", 1, 0.0)],
    "hard": [("letters", 1, 0.0), ("summary", 1, 0.0), ("mean_minus_median", 1, 0.6)],
}


# ----------------------------------------------------------------------------- 6. missing values and combined groups


def mean_totals(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "mean_totals", level, fmt)
    return retry(_totals, rng, level, fmt, kind)


def _totals(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 6: totals behind a mean. Easy: the missing value from a mean and the other values, or a value that makes
    two lists' means equal. Medium: a value that makes the mean equal the median, or the score needed to raise a mean.
    Hard: a removed value from the means before and after, two groups combined, or one group's mean from the whole."""
    fam = "mean_totals"
    if kind == "missing":
        n = rng.choice([4, 5, 6])
        m = rng.randint(8, 40)
        known = [rng.randint(max(1, m - 12), m + 12) for _ in range(n - 1)]
        last = n * m - sum(known)
        if last <= 0 or last in known or mean(known).denominator != 1 and (mean(known) * 100).denominator != 1:
            return None
        count_word = {3: "Three", 4: "Four", 5: "Five"}[n - 1]
        stem = (
            f"The mean of {n} numbers is {m}. {count_word} of the numbers are {listed_and(known)}. What is the other "
            "number?"
        )
        steps = [
            f"The total of all {n} numbers is {n} × {m} = {n * m}.",
            f"The known numbers add to {sum(known)}, so the other number is {n * m} {MINUS} {sum(known)} = {last}.",
        ]
        mistakes = [
            (m, "this is the mean, not the missing number"),
            (n * m, "this is the total of all the numbers"),
            (sum(known), "this is the total of the known numbers"),
            (mean(known), "this is the mean of the known numbers"),
        ]
        return onum(fam, level, fmt, stem, last, steps, mistakes)
    if kind == "equal_means":
        a = rng.sample(range(2, 30), 3)
        b = rng.sample(range(2, 30), 3)
        x = 4 * mean(a) - sum(b)
        if x.denominator != 1 or x <= 0:
            return None
        stem = (
            f"List A consists of the numbers {listed_and(a)}. List B consists of the numbers {listed(b)}, and x. The "
            "mean of "
            "list A is equal to the mean of list B. What is the value of x?"
        )
        steps = [
            f"Mean of A: {sum(a)} ÷ 3 = {dec(mean(a))}.",
            f"B has 4 numbers, so its total must be 4 × {dec(mean(a))} = {dec(4 * mean(a))}; x = {dec(4 * mean(a))} "
            f"{MINUS} {sum(b)} = {num(x)}.",
        ]
        mistakes = [
            (mean(a), "this is the mean of list A, not x"),
            (
                3 * mean(a) - sum(b) if 3 * mean(a) - sum(b) > 0 else sum(a),
                "this treats list B as having only 3 numbers",
            ),
            (sum(a) - sum(b) if sum(a) > sum(b) else sum(b), "this makes the totals equal instead of the means"),
            (4 * mean(a), "this is the total list B needs, not x"),
        ]
        return onum(fam, level, fmt, stem, x, steps, mistakes)
    if kind == "mean_median":
        a, b = sorted(rng.sample(range(2, 20), 2))
        c, d = sorted(rng.sample(range(25, 50), 2))
        S = a + b + c + d
        x = Fraction(S, 4)
        if not b < x < c or (x * 100).denominator != 1:
            return None
        stem = (
            f"The data set {a}, {b}, x, {c}, {d} is listed from least to greatest. The mean of the data set is equal "
            "to "
            "its median. What is the value of x?"
        )
        steps = [
            f"The median is x, the 3rd value. The mean is ({S} + x) ÷ 5.",
            f"({S} + x) ÷ 5 = x, so {S} + x = 5x and x = {S} ÷ 4 = {dec(x)}.",
        ]
        mistakes = [
            (Fraction(S, 5), "this divides by 5 without counting x in the total"),
            (Fraction(b + c, 2), "this is halfway between the values on either side of x"),
            (Fraction(S), "this is the total of the other four values"),
            (Fraction(S, 6), "this solves 6x = the total of the others"),
        ]
        return onum(fam, level, fmt, stem, x, steps, mistakes, decimals=True)
    if kind == "raise":
        n = rng.choice([3, 4, 5])
        m = rng.randint(70, 88)
        up = rng.randint(1, 4)
        need = (n + 1) * (m + up) - n * m
        if need > 100:
            return None
        stem = (
            f"{rng.choice(NAMES)} has a mean score of {m} on {n} tests. What score on the next test would raise the "
            "mean "
            f"score to {m + up}?"
        )
        steps = [
            f"Current total: {n} × {m} = {n * m}.",
            f"Needed total for {n + 1} tests: {n + 1} × {m + up} = {(n + 1) * (m + up)}.",
            f"Score needed: {(n + 1) * (m + up)} {MINUS} {n * m} = {need}.",
        ]
        mistakes = [
            (m + up, "this is the new mean, not the score needed"),
            (m + 2 * up, f"this adds the {up}-point increase twice"),
            ((n + 1) * (m + up), "this is the total needed, not the score"),
            (m + up * n, f"this adds {up} points for only the {n} earlier tests"),
        ]
        return onum(fam, level, fmt, stem, need, steps, mistakes)
    if kind == "removed":
        n = rng.choice([6, 7, 8, 9, 10])
        a = rng.randint(10, 40)
        b = a - rng.randint(1, 4)
        top = n * a - (n - 1) * b
        if top <= a + 5:
            return None
        stem = (
            f"The mean of {n} scores is {a}. When the highest score is removed, the mean of the remaining {n - 1} "
            "scores "
            f"is {b}. What is the highest score?"
        )
        steps = [
            f"Total of {n} scores: {n} × {a} = {n * a}.",
            f"Total of the other {n - 1}: {n - 1} × {b} = {(n - 1) * b}.",
            f"Highest score: {n * a} {MINUS} {(n - 1) * b} = {top}.",
        ]
        mistakes = [
            (a - b, "this is how much the mean changed, not the removed score"),
            (n * a - n * b, f"this multiplies the new mean by {n} instead of {n - 1}"),
            (n * a, f"this is the total of all {n} scores"),
            (a + (a - b), "this adds the change in the mean to the old mean"),
        ]
        return onum(fam, level, fmt, stem, top, steps, mistakes)
    if kind == "combined":
        n1, n2 = rng.sample([10, 12, 15, 20, 25, 30], 2)
        m1, m2 = rng.randint(20, 60), rng.randint(20, 60)
        if m1 == m2:
            return None
        ans = Fraction(n1 * m1 + n2 * m2, n1 + n2)
        if (ans * 100).denominator != 1:
            return None
        stem = (
            f"A group of {n1} objects has a mean mass of {m1} grams, and a group of {n2} objects has a mean mass of "
            f"{m2} "
            "grams. What is the mean mass, in grams, of all the objects together?"
        )
        steps = [
            f"Totals: {n1} × {m1} = {n1 * m1} and {n2} × {m2} = {n2 * m2}.",
            f"Together: ({n1 * m1} + {n2 * m2}) ÷ {n1 + n2} = {dec(ans)}.",
        ]
        mistakes = [
            (Fraction(m1 + m2, 2), "this averages the two means without weighting by group size"),
            (Fraction(n1 * m1 + n2 * m2), "this is the total mass, not the mean"),
            (Fraction(n1 * m2 + n2 * m1, n1 + n2), "this pairs each mean with the other group's size"),
            (Fraction(n1 * m1 + n2 * m2, 2), "this divides the total by 2 instead of by the number of objects"),
        ]
        return onum(fam, level, fmt, stem, ans, steps, mistakes, decimals=True)
    N = rng.choice([20, 24, 25, 30, 32])
    n1 = rng.randint(N // 4, N // 2)
    M, m1 = rng.randint(70, 90), rng.randint(65, 95)
    ans = Fraction(N * M - n1 * m1, N - n1)
    if m1 == M or (ans * 100).denominator != 1 or not 40 < ans < 100:
        return None
    stem = (
        f"A class of {N} students has a mean test score of {M}. The {n1} students in the first row have a mean score "
        "of "
        f"{m1}. What is the mean score of the other {N - n1} students?"
    )
    steps = [
        f"Class total: {N} × {M} = {N * M}. First row total: {n1} × {m1} = {n1 * m1}.",
        f"Other students: ({N * M} {MINUS} {n1 * m1}) ÷ {N - n1} = {dec(ans)}.",
    ]
    mistakes = [
        (2 * M - m1, "this treats the two groups as the same size"),
        (Fraction(N * M - n1 * m1, N), f"this divides by all {N} students instead of {N - n1}"),
        (Fraction(N * M - n1 * m1), "this is the total for the other students, not their mean"),
        (Fraction(M + m1, 2), "this averages the two means"),
    ]
    return onum(fam, level, fmt, stem, ans, steps, mistakes, decimals=True)


VARIANTS["mean_totals"] = {
    "easy": [("missing", 1, 0.1), ("equal_means", 1, 0.1)],
    "medium": [("mean_median", 1, 0.6), ("raise", 1, 0.6)],
    "hard": [("removed", 1, 0.7), ("combined", 1, 0.7), ("subgroup", 1, 0.7)],
}

ONE_FAMILIES = {
    "read_charts": read_charts,
    "center_measures": center_measures,
    "box_grouped": box_grouped,
    "data_change": data_change,
    "compare_sets": compare_sets,
    "mean_totals": mean_totals,
}


# ============================================================================= Skill 4: two-variable data
# Scatterplots and line graphs, drawn in code in the same style as meza_math.graph_svg, but the axes may start at any
# value (an axis that starts at 1990 or at 60 inches), so a line of best fit can be extended past the drawn grid.
# Lines of best fit are exact: the points are placed so that the line drawn IS the least-squares line of the points
# (fit_cloud), so questions about how the line changes when a point is added or removed are computed, not eyeballed.

TWOVAR = "Two-variable data: models and scatterplots"


def xy_svg(
    x_label: str,
    y_label: str,
    x0,
    x_step,
    x_n: int,
    y0,
    y_step,
    y_n: int,
    points=(),
    lines=(),
    curves=(),
    connect: bool = False,
    label_every: tuple[int, int] = (1, 1),
    title: str = "",
    small: bool = False,
    x_fmt=dec,
    dots: bool = True,
    x_break: bool = True,
) -> str:
    """A grid from x0 to x0 + x_n·x_step and y0 to y0 + y_n·y_step, axes along its left and bottom edges, numbered
    ticks, italic axis titles. points: dots (x, y), joined left to right when connect=True (a line graph); lines:
    (slope, intercept), cut at the grid's edges; curves: functions of x, sampled finely. Every dot must sit inside the
    grid. An axis that does not start at 0 gets a small break mark at the corner, as on printed graphs."""
    x0, xs_, y0, ys_ = Fraction(x0), Fraction(x_step), Fraction(y0), Fraction(y_step)
    x_max, y_max = x0 + xs_ * x_n, y0 + ys_ * y_n
    W, H = (460, 380) if not small else (460, 400)
    L, B, T, R = (70, 55, 15 + (22 if title else 0), 18) if not small else (40, 40, 15, 18)
    pw, ph = W - L - R, H - B - T
    for px, py in points:
        assert x0 <= Fraction(px) <= x_max and y0 <= Fraction(py) <= y_max, f"dot {(px, py)} is off the grid"

    def X(v) -> float:
        return L + float((Fraction(v) - x0) / (x_max - x0)) * pw

    def Y(v) -> float:
        return T + ph - float((Fraction(v) - y0) / (y_max - y0)) * ph

    font = 12 if not small else 17
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="Georgia, serif" font-size="{font}" role="img" aria-label="{html.escape(y_label)} versus '
        f'{html.escape(x_label)}">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    if title:
        out.append(
            f'<text x="{L + pw / 2:.1f}" y="18" text-anchor="middle" font-weight="bold">{html.escape(title)}</text>'
        )
    for i in range(x_n + 1):
        xv = x0 + xs_ * i
        out.append(
            f'<line x1="{X(xv):.1f}" y1="{Y(y0):.1f}" x2="{X(xv):.1f}" y2="{Y(y_max):.1f}" stroke="#cfcfcf" '
            'stroke-width="1"/>'
        )
        if i % label_every[0] == 0 and not small:
            out.append(f'<text x="{X(xv):.1f}" y="{Y(y0) + 16:.1f}" text-anchor="middle">{x_fmt(xv)}</text>')
    for j in range(y_n + 1):
        yv = y0 + ys_ * j
        out.append(
            f'<line x1="{X(x0):.1f}" y1="{Y(yv):.1f}" x2="{X(x_max):.1f}" y2="{Y(yv):.1f}" stroke="#cfcfcf" '
            'stroke-width="1"/>'
        )
        if j % label_every[1] == 0 and not small and (j or x0 != 0 or y0 != 0):
            out.append(f'<text x="{X(x0) - 6:.1f}" y="{Y(yv) + 4:.1f}" text-anchor="end">{dec(yv)}</text>')
    out.append(
        f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x_max):.1f}" y2="{Y(y0):.1f}" stroke="black" '
        'stroke-width="1.5"/>'
    )
    out.append(
        f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x0):.1f}" y2="{Y(y_max):.1f}" stroke="black" '
        'stroke-width="1.5"/>'
    )
    marks = ((x0 != 0 and x_break, (X(x0) + 14, Y(y0), True)), (y0 != 0, (X(x0), Y(y0) - 14, False)))
    for broken, (bx, by, horiz) in marks:
        if broken:  # a small zigzag on the axis: it does not start at 0
            if horiz:
                d = f"M{bx - 6:.1f},{by:.1f} l3,-5 l3,10 l3,-5"
            else:
                d = f"M{bx:.1f},{by + 6:.1f} l-5,-3 l10,-3 l-5,-3"
            out.append(f'<path d="{d}" fill="none" stroke="black" stroke-width="1.5"/>')
    for m, b in lines:  # y = mx + b, cut at the grid's edges
        m, b = Fraction(m), Fraction(b)
        pts = []
        for xv in (x0, x_max):
            yv = m * xv + b
            if y0 <= yv <= y_max:
                pts.append((xv, yv))
        if m:
            for yv in (y0, y_max):
                xv = (yv - b) / m
                if x0 <= xv <= x_max:
                    pts.append((xv, yv))
        pts = sorted(set(pts))
        if len(pts) >= 2:
            (x1, y1), (x2, y2) = pts[0], pts[-1]
            out.append(
                f'<line x1="{X(x1):.1f}" y1="{Y(y1):.1f}" x2="{X(x2):.1f}" y2="{Y(y2):.1f}" stroke="black" '
                'stroke-width="2.2"/>'
            )
    for f in curves:
        segs, cur = [], []
        for i in range(401):
            xv = float(x0) + float(x_max - x0) * i / 400
            try:
                yv = float(f(xv))
            except (OverflowError, ZeroDivisionError, ValueError):
                yv = float("inf")
            if float(y0) <= yv <= float(y_max):
                cur.append(f"{X(Fraction(xv)):.1f},{Y(Fraction(yv)):.1f}")
            elif cur:
                segs.append(cur)
                cur = []
        if cur:
            segs.append(cur)
        for seg in segs:
            if len(seg) > 1:
                out.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="black" stroke-width="2.2"/>')
    if connect:
        path = " ".join(f"{X(px):.1f},{Y(py):.1f}" for px, py in sorted(points))
        out.append(f'<polyline points="{path}" fill="none" stroke="black" stroke-width="1.8"/>')
    for px, py in points if dots else ():
        out.append(f'<circle cx="{X(px):.1f}" cy="{Y(py):.1f}" r="{3.5 if not small else 5}" fill="black"/>')
    if not small or x_label != "x":
        out.append(
            f'<text x="{L + pw / 2:.1f}" y="{T + ph + (42 if not small else 28)}" text-anchor="middle" '
            f'font-style="italic">{html.escape(x_label)}</text>'
        )
        out.append(
            f'<text transform="translate({16 if not small else 24} {T + ph / 2:.1f}) rotate(-90)" '
            f'text-anchor="middle" font-style="italic">{html.escape(y_label)}</text>'
        )
    else:
        out.append(f'<text x="{L + pw - 4:.1f}" y="{Y(y0) - 8:.1f}" text-anchor="end" font-style="italic">x</text>')
        out.append(f'<text x="{X(x0) + 8:.1f}" y="{T + 16:.1f}" font-style="italic">y</text>')
    out.append("</svg>")
    return "".join(out)


def panels(svgs: list[str]) -> str:
    """Four graphs side by side, labeled A to D (graph choices)."""
    import meza_advmath

    return meza_advmath._panel_grid(svgs)


# ----------------------------------------------------------------------------- least squares, exactly


def solve(A: list[list[Fraction]], rhs: list[Fraction]) -> list[Fraction]:
    """Solve A·v = rhs exactly (Gaussian elimination on Fractions)."""
    n = len(A)
    M = [[Fraction(v) for v in row] + [Fraction(r)] for row, r in zip(A, rhs, strict=True)]
    for c in range(n):
        p = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c], strict=True)]
    return [M[i][n] / M[i][i] for i in range(n)]


def ls_fit(pts, degree: int = 1) -> list[Fraction]:
    """Least-squares coefficients [c0, c1(, c2)] of y = c0 + c1·x (+ c2·x²), exactly."""
    k = degree + 1
    A = [[sum(Fraction(x) ** (p + q) for x, _ in pts) for q in range(k)] for p in range(k)]
    rhs = [sum(Fraction(x) ** p * Fraction(y) for x, y in pts) for p in range(k)]
    return solve(A, rhs)


def fit_cloud(rng: random.Random, xs, model, noise, snap, balance=None, degree: int = 1, fixed=None, min_noise=0):
    """Points at the given x-values whose least-squares fit is exactly `model` (coefficients [c0, c1(, c2)]). Points
    in `fixed` ({index: y}) are placed as given; every other point but the balancing ones (default: the first and last)
    sits on a multiple of `snap` within `noise` of the model; the balancing points are then solved for, so the normal
    equations hold exactly. Returns None when a balancing point lands farther than 1.2·noise from the model."""
    n = len(xs)
    fixed = fixed or {}
    bal = list(balance) if balance is not None else ([0, n - 1] if degree == 1 else [0, n // 2, n - 1])
    assert not set(bal) & set(fixed)

    def f(x) -> Fraction:
        return sum(c * Fraction(x) ** p for p, c in enumerate(model))

    # A fixed point far from the model (an outlier inside the data) must be balanced by the others: they sit around
    # the model shifted by a small line alpha + beta·x chosen so the residuals still sum to 0 and stay uncorrelated
    # with x.
    rest = [i for i in range(n) if i not in fixed]
    e0 = sum(Fraction(fixed[i]) - f(xs[i]) for i in fixed)
    e1 = sum(Fraction(xs[i]) * (Fraction(fixed[i]) - f(xs[i])) for i in fixed)
    alpha = beta = Fraction(0)
    if fixed and degree == 1:
        s0, s1 = len(rest), sum(Fraction(xs[i]) for i in rest)
        s2 = sum(Fraction(xs[i]) ** 2 for i in rest)
        alpha, beta = solve([[s0, s1], [s1, s2]], [-e0, -e1])
    ys = [None] * n
    for i, x in enumerate(xs):
        if i in fixed:
            ys[i] = Fraction(fixed[i])
        elif i not in bal:
            off = rng.uniform(float(min_noise), float(noise)) * rng.choice([1, -1])
            target = f(x) + alpha + beta * x + Fraction(off).limit_denominator(100)
            ys[i] = round(target / snap) * Fraction(snap)
    k = degree + 1
    rhs = [-sum(Fraction(xs[i]) ** p * (ys[i] - f(xs[i])) for i in range(n) if i not in bal) for p in range(k)]
    A = [[Fraction(xs[j]) ** p for j in bal] for p in range(k)]
    try:
        r = solve(A, rhs)
    except StopIteration:  # balancing points at the same x
        return None
    for j, rj in zip(bal, r, strict=True):
        if abs(rj - alpha - beta * Fraction(xs[j])) > Fraction(noise) * Fraction(6, 5):
            return None
        ys[j] = f(xs[j]) + rj
    pts = [(Fraction(x), y) for x, y in zip(xs, ys, strict=True)]
    assert ls_fit(pts, degree) == [Fraction(c) for c in model]
    return pts


def lin(m, b) -> str:
    """'y = 2.5x + 40' with decimals (models read from data are written with decimals on the SAT)."""
    m, b = Fraction(m), Fraction(b)
    mx = "x" if m == 1 else f"{MINUS}x" if m == -1 else f"{dec(m)}x"
    if b == 0:
        return f"y = {mx}"
    return f"y = {mx} {'+' if b > 0 else MINUS} {dec(abs(b))}"


def tnum(family, level, fmt, stem, exact, steps, mistakes, counts: bool = False, **kw) -> MathItem | None:
    """numeric() for two-variable data. counts=True keeps only whole-number wrong answers."""
    if counts:
        mistakes = [(v, w) for v, w in mistakes if Fraction(v).denominator == 1]
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=TWOVAR, **kw)


def snum(family, level, fmt, stem, exact, steps, mistakes, **kw) -> MathItem | None:
    """A numeric question whose answer or wrong answers may be negative (a rate of change, a slope, a gap). The answer
    must print with at most 2 decimal places; a grid-in must fit 5 characters, minus sign included."""
    exact = Fraction(exact)
    if exact == 0 or (exact * 100).denominator != 1:
        return None
    if fmt == "spr" and len(mm.grid_decimal(exact)) > 5:
        return None
    seen, kept = {exact}, []
    for v, why in mistakes:
        v = Fraction(v)
        if v in seen or v == 0 or not clean(abs(v)) or not abs(exact) / 4000 <= abs(v) <= abs(exact) * 4000:
            continue
        seen.add(v)
        kept.append((v, why))
    if len(kept) < (3 if fmt == "mcq" else 2):
        return None
    item = _item(family, level, fmt, stem, exact, steps, kept, decimals=True, skill=TWOVAR, **kw)
    item.positive_only = False
    return item


def ttext(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=TWOVAR, **kw)


def _walk(rng: random.Random, n: int, lo: int, hi: int, down: int = -2, up: int = 3) -> list[int]:
    """n values (in grid steps) between lo and hi that change a little from one to the next, like real data."""
    vals = [rng.randint(lo, hi)]
    for _ in range(n - 1):
        vals.append(min(hi, max(lo, vals[-1] + rng.randint(down, up))))
    return vals


def _graph_letters(order: list[str]) -> tuple[list[str], str]:
    """'Graph A'..'Graph D' for four graph choices, and the key's label (order[i] == 'key' marks the right graph)."""
    letters = [f"Graph {c}" for c in "ABCD"]
    return letters, letters[order.index("key")]


# ----------------------------------------------------------------------------- 1. reading line graphs

YEAR_SERIES = [
    dict(
        intro="The line graph shows the number of visitors to a science museum each year from {a} to {b}.",
        y="Visitors (thousands)",
        what="the number of visitors",
        unit=", in thousands,",
        steps=(2, 5, 10),
    ),
    dict(
        intro="The line graph shows the number of members of a hiking club each year from {a} to {b}.",
        y="Number of members",
        what="the number of members",
        unit="",
        steps=(5, 10, 20),
    ),
    dict(
        intro="The line graph shows the number of cakes a bakery sold each year from {a} to {b}.",
        y="Cakes sold (hundreds)",
        what="the number of cakes sold",
        unit=", in hundreds,",
        steps=(1, 2, 5),
    ),
    dict(
        intro="The line graph shows the population of a small town each year from {a} to {b}.",
        y="Population (thousands)",
        what="the population of the town",
        unit=", in thousands,",
        steps=(1, 2, 5),
    ),
]

NUM_SERIES = [
    dict(
        intro="The line graph shows the amount of water in a tank x hours after a hose was turned on.",
        x="Time (hours)",
        y="Water in tank (gallons)",
        what="the amount of water in the tank",
        rate="gallons per hour",
        xs=(1,),
        steps=(10, 20, 25),
        y0=0,
        mono=True,
    ),
    dict(
        intro="The line graph shows a hiker's elevation x hours after the hiker started a hike.",
        x="Time (hours)",
        y="Elevation (feet)",
        what="the hiker's elevation",
        rate="feet per hour",
        xs=(1,),
        steps=(100, 200, 250),
        y0=0,
        mono=False,
    ),
    dict(
        intro="The line graph shows the temperature of a pot of soup x minutes after it was put on a stove.",
        x="Time (minutes)",
        y="Temperature (°F)",
        what="the temperature of the soup",
        rate="degrees Fahrenheit per minute",
        xs=(2, 5),
        steps=(10,),
        y0=60,
        mono=True,
    ),
    dict(
        intro="The line graph shows the charge remaining in a phone's battery x hours after it was unplugged.",
        x="Time (hours)",
        y="Battery charge (percent)",
        what="the battery charge",
        rate="percent per hour",
        xs=(1,),
        steps=(5,),
        y0=0,
        mono=True,
        down=True,
    ),
    dict(
        intro="The line graph shows the height of a candle x hours after it was lit.",
        x="Time (hours)",
        y="Height (centimeters)",
        what="the height of the candle",
        rate="centimeters per hour",
        xs=(1,),
        steps=(1, 2),
        y0=0,
        mono=True,
        down=True,
    ),
    dict(
        intro="The line graph shows the distance a cyclist has traveled x minutes after starting a ride.",
        x="Time (minutes)",
        y="Distance traveled (miles)",
        what="the distance the cyclist has traveled",
        rate="miles per minute",
        xs=(5, 10),
        steps=(1, 2),
        y0=0,
        mono=True,
    ),
]

DATE_SERIES = [
    dict(
        intro="The line graph shows the height of a sunflower x days after {date}.",
        y="Height (centimeters)",
        what="the height of the sunflower",
        unit=", in centimeters,",
        rate="centimeters per day",
        steps=(2, 5),
        mono=True,
    ),
    dict(
        intro="The line graph shows the depth of the water in a reservoir x days after {date}.",
        y="Depth (feet)",
        what="the depth of the water",
        unit=", in feet,",
        rate="feet per day",
        steps=(1, 2),
        mono=False,
    ),
    dict(
        intro="The line graph shows the price of one share of a company's stock x days after {date}.",
        y="Price (dollars)",
        what="the price of one share",
        unit=", in dollars,",
        rate="dollars per day",
        steps=(1, 2, 5),
        mono=False,
    ),
]

DATE_MONTHS = ["March", "April", "May", "June", "August", "September", "October"]

RUNNING = [
    dict(
        intro="The graph shows the total rainfall in a town x days after April 1.",
        x="Days after April 1",
        y="Total rainfall (inches)",
        act="rain fell",
        none="no rain fell",
        unit="inches per day",
        steps=(Fraction(1, 2), 1),
    ),
    dict(
        intro="The graph shows the total number of miles Dana had walked x days after March 3.",
        x="Days after March 3",
        y="Total miles walked",
        act="Dana walked",
        none="Dana did not walk",
        unit="miles per day",
        steps=(2, 5),
    ),
    dict(
        intro="The graph shows the total number of tickets sold for a play x days after tickets went on sale.",
        x="Days after tickets went on sale",
        y="Total tickets sold",
        act="tickets were sold",
        none="no tickets were sold",
        unit="tickets per day",
        steps=(20, 25, 50),
    ),
]

MATCH_STORIES = [
    dict(
        story=(
            "Nadia filled an empty pool with a hose at a constant rate. After a while, she turned the hose off for an "
            "hour, and then she filled the pool the rest of the way with a second hose at a faster constant rate."
        ),
        y="Water in pool",
        ask="the amount of water in the pool",
        key=[(2, 4), (1, 0), (1, 6)],  # (time, rise) of each part
        wrong={
            "slower": ([(2, 4), (1, 0), (2, 3)], "the last part is less steep, so the second hose would be slower"),
            "drain": ([(2, 4), (1, -2), (1, 6)], "the water level drops in the middle, so the pool would be draining"),
            "nostop": ([(2, 4), (2, 6)], "there is no flat part, so the hose was never turned off"),
            "fastfirst": ([(1, 6), (1, 0), (2, 4)], "the first part is the steeper one, so the first hose was faster"),
        },
    ),
    dict(
        story=(
            "Ari walked from home to a library at a constant speed. He stayed at the library for half an hour and "
            "then walked home at the same constant speed."
        ),
        y="Distance from home",
        ask="Ari's distance from home",
        key=[(2, 6), (1, 0), (2, -6)],
        wrong={
            "keeps": (
                [(2, 6), (1, 0), (2, 3)],
                "the distance from home keeps increasing at the end, so Ari never heads home",
            ),
            "nostay": ([(2, 6), (2, -6)], "there is no flat part, so Ari never stops at the library"),
            "faster": (
                [(2, 6), (1, 0), (1, -6)],
                "the last part is steeper, so Ari walks home faster than he walked there",
            ),
            "start": ([(2, -6), (1, 0), (2, 6)], "the graph starts far from home and moves toward it first"),
        },
    ),
    dict(
        story=(
            "A phone's battery was charged at a constant rate until it was full. The phone then sat unused for a "
            "while, and then it was used for a video call, which drained the battery at a constant rate."
        ),
        y="Battery charge",
        ask="the phone's battery charge",
        key=[(2, 6), (1, 0), (1, -4)],
        wrong={
            "order": ([(1, -4), (1, 0), (2, 6)], "the charge falls first and rises last, the reverse of the story"),
            "nounused": ([(2, 6), (1, -4)], "there is no flat part, so the phone was never left unused"),
            "upcall": ([(2, 6), (1, 0), (1, 3)], "the charge rises during the call, but a call drains the battery"),
            "flatcall": ([(2, 6), (1, -4), (1, 0)], "the flat part comes after the drop, so the phone was unused last"),
        },
    ),
]


def read_xy(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "read_xy", level, fmt)
    item = retry(_read_xy, rng, level, fmt, kind)
    item.variant = kind
    return item


def _year_graph(rng: random.Random, n: int, every: int = 1):
    ctx = rng.choice(YEAR_SERIES)
    step = rng.choice(ctx["steps"])
    a = rng.randint(2012, 2016)
    vals = [v * step for v in _walk(rng, n, 2, 10)]
    years = list(range(a, a + n))
    fig = xy_svg(
        "Year",
        ctx["y"],
        a,
        1,
        n - 1,
        0,
        step,
        12,
        points=list(zip(years, vals, strict=True)),
        connect=True,
        x_fmt=str,
        x_break=False,
        label_every=(1, every),
    )
    intro = ctx["intro"].format(a=a, b=a + n - 1)
    return ctx, step, years, vals, fig, intro


def _read_xy(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1: read a line graph. Easy: the year with the greatest (or least) value, one value, or the difference of
    two. Medium: the average rate of change between two times, the mean of several readings, the two years with the
    greatest increase, or the graph that matches a story. Hard: the x-axis counts days from a date, so a date must be
    turned into an x-value first (a reading or a rate); or statements about the rate from a running-total graph."""
    fam = "read_xy"
    if kind == "max":
        ctx, step, years, vals, fig, intro = _year_graph(rng, rng.randint(7, 9))
        big = rng.random() < 0.6
        best = max(vals) if big else min(vals)
        if vals.count(best) > 1:
            return None
        i = vals.index(best)
        word = "greatest" if big else "least"
        stem = f"{intro} In which year was {ctx['what']} the {word}?"
        other = min(vals) if big else max(vals)
        rises = [vals[k] - vals[k - 1] for k in range(1, len(vals))]
        jump = max(range(1, len(vals)), key=lambda k: rises[k - 1] if big else -rises[k - 1])
        wrong = []
        if vals.count(other) == 1:
            wrong.append(
                (str(years[vals.index(other)]), f"this is the year with the {'least' if big else 'greatest'} value")
            )
        if jump != i and rises[jump - 1] != 0:
            wrong.append(
                (
                    str(years[jump]),
                    f"this year had the {'greatest increase' if big else 'greatest drop'} from the year "
                    f"before, not the {word} value",
                )
            )
        for k in (i - 1, i + 1, len(vals) - 1, 0):
            if 0 <= k < len(vals) and k != i:
                wrong.append((str(years[k]), f"the value in {years[k]} is {num(vals[k])}, not the {word}"))
        seen, kept = {str(years[i])}, []
        for t, why in wrong:
            if t not in seen:
                seen.add(t)
                kept.append((t, why))
        if len(kept) < 3:
            return None
        kept = kept[:3]
        order = sorted([str(years[i])] + [t for t, _ in kept])
        steps = [
            f"The {'highest' if big else 'lowest'} point on the graph is at {years[i]}, where the value is {num(best)}."
        ]
        return ttext(fam, level, stem, str(years[i]), steps, kept, figure=fig, fixed_choices=order)
    if kind in ("read", "diff"):
        ctx, step, years, vals, fig, intro = _year_graph(rng, rng.randint(7, 9))
        i = rng.randrange(len(vals))
        if kind == "read":
            stem = f"{intro} What was {ctx['what']}{ctx['unit']} in {years[i]}?"
            mistakes = [
                (vals[k], f"this is the value in {years[k]}, the year next to it")
                for k in (i - 1, i + 1)
                if 0 <= k < len(vals)
            ]
            mistakes += [
                (vals[i] + step, "this reads one gridline too high"),
                (vals[i] - step, "this reads one gridline too low"),
            ]
            steps = [f"Find {years[i]} on the horizontal axis and read across from the point: {num(vals[i])}."]
            return tnum(fam, level, fmt, stem, vals[i], steps, mistakes, figure=fig)
        j = rng.randrange(len(vals))
        if vals[i] <= vals[j]:
            return None
        ya, yb = years[i], years[j]
        stem = f"{intro} How much greater was {ctx['what']}{ctx['unit']} in {ya} than in {yb}?"
        ans = vals[i] - vals[j]
        steps = [
            f"{ya}: {num(vals[i])}. {yb}: {num(vals[j])}.",
            f"Difference: {num(vals[i])} {MINUS} {num(vals[j])} = {num(ans)}.",
        ]
        mistakes = [
            (vals[i], f"this is the value in {ya} alone, not the difference"),
            (vals[j], f"this is the value in {yb} alone"),
            (vals[i] + vals[j], "this adds the two values instead of subtracting"),
            (ans + step, "this misreads one of the points by a gridline"),
            (ans - step, "this misreads one of the points by a gridline"),
        ]
        for k in (j - 1, j + 1):
            if 0 <= k < len(vals) and k != i and vals[k] != vals[j]:
                mistakes.append((vals[i] - vals[k], f"this subtracts the value in {years[k]} instead of {yb}"))
        return tnum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    if kind == "rate":
        ctx = rng.choice(NUM_SERIES)
        xs_, ys_ = rng.choice(ctx["xs"]), rng.choice(ctx["steps"])
        n = 9
        vals = _walk(rng, n, 1, 11, 0 if ctx["mono"] else -2, 3)
        if ctx.get("down"):
            vals = vals[::-1]
        ys = [ctx["y0"] + v * ys_ for v in vals]
        xs = [k * xs_ for k in range(n)]
        i, j = sorted(rng.sample(range(n), 2))
        if ys[j] == ys[i] or j - i < 2 or vals[i] % 2 == 0 and vals[j] % 2 == 0:
            return None  # at least one of the two readings sits on an unnumbered gridline
        dy, dx = ys[j] - ys[i], xs[j] - xs[i]
        ans = F(dy, dx)
        fig = xy_svg(
            ctx["x"],
            ctx["y"],
            0,
            xs_,
            n - 1,
            ctx["y0"],
            ys_,
            12,
            points=list(zip(xs, ys, strict=True)),
            connect=True,
            label_every=(1, 2),
        )
        stem = (
            f"{ctx['intro']} What is the average rate of change, in {ctx['rate']}, of {ctx['what']} from x = "
            f"{xs[i]} to x = {xs[j]}?"
        )
        steps = [
            f"Read the graph (only every other gridline is numbered, so count the gridlines between): at x = {xs[i]} "
            f"the value is {num(ys[i])}, and at x = {xs[j]} it is {num(ys[j])}.",
            f"Average rate of change = change in y ÷ change in x = ({num(ys[j])} {MINUS} {num(ys[i])}) ÷ "
            f"({xs[j]} {MINUS} {xs[i]}) = {num(dy)} ÷ {dx} {eq(ans)}.",
        ]
        mistakes = [
            (
                -ans,
                "this subtracts in the wrong order: the value "
                + ("falls" if dy < 0 else "rises")
                + f", so the rate of change is {'negative' if dy < 0 else 'positive'}",
            ),
            (F(dx, dy), "this divides the change in x by the change in y"),
            (dy, "this is the total change in y, not divided by the change in x"),
            (F(dy + ys_, dx), "this misreads one of the values by a gridline"),
            (F(ys[j], xs[j]), f"this divides the value at x = {xs[j]} by {xs[j]} instead of using the change"),
        ]
        return snum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    if kind == "avg":
        ctx, step, years, vals, fig, intro = _year_graph(rng, rng.randint(8, 9), every=2)
        k = rng.choice([3, 4, 5])
        i = rng.randint(1, len(vals) - k - 1)
        part = vals[i : i + k]
        ans = mean(part)
        stem = (
            f"{intro} What is the mean (average) of {ctx['what']}{ctx['unit']} for the years {years[i]} through "
            f"{years[i + k - 1]}?"
        )
        steps = [
            f"The {k} years from {years[i]} through {years[i + k - 1]} have values {listed_and(part)}.",
            f"Mean: {num(sum(part))} ÷ {k} {eq(ans)}.",
        ]
        mistakes = [
            (mean([part[0], part[-1]]), "this averages only the first and last years"),
            (mean(vals[i : i + k + 1]), f"this also includes {years[i + k]}"),
            (mean(vals[i - 1 : i + k]), f"this also includes {years[i - 1]}"),
            (
                F(sum(part), k - 1),
                f"this divides by {k - 1}, the difference of the years, instead of the {k} years counted",
            ),
        ]
        return tnum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    if kind == "change":
        ctx, step, years, vals, fig, intro = _year_graph(rng, rng.randint(7, 8), every=2)
        ch = [vals[k + 1] - vals[k] for k in range(len(vals) - 1)]
        top = max(ch)
        if top <= 0 or ch.count(top) > 1:
            return None
        i = ch.index(top)
        label = [f"From {years[k]} to {years[k + 1]}" for k in range(len(ch))]
        stem = f"{intro} Between which two consecutive years did {ctx['what']} increase the most?"
        cand = []
        peak = vals.index(max(vals))
        if peak >= 1 and peak - 1 != i:
            cand.append((peak - 1, f"this leads to the greatest value, but it increased by only {num(ch[peak - 1])}"))
        low = min(range(len(ch)), key=lambda k: ch[k])
        if ch[low] < 0:
            cand.append((low, f"{ctx['what']} decreased by {num(-ch[low])} here; this is the greatest drop"))
        for k in sorted(range(len(ch)), key=lambda k: -ch[k]):
            if k != i:
                verb = "increased" if ch[k] > 0 else "decreased" if ch[k] < 0 else "did not change"
                amt = f" by {num(abs(ch[k]))}" if ch[k] else ""
                cand.append(
                    (
                        k,
                        f"{ctx['what']} {verb}{amt} here, less than the increase of {num(top)} from "
                        f"{years[i]} to {years[i + 1]}",
                    )
                )
        seen, kept = {i}, []
        for k, why in cand:
            if k not in seen:
                seen.add(k)
                kept.append((k, why))
        kept = kept[:3]
        order = sorted([i] + [k for k, _ in kept])
        steps = [
            "Compare the rise of each segment of the line: "
            + "; ".join(f"{years[k]}–{years[k + 1]}: {'+' if ch[k] > 0 else ''}{num(ch[k])}" for k in range(len(ch)))
            + ".",
            f"The greatest increase, {num(top)}, is from {years[i]} to {years[i + 1]}.",
        ]
        return ttext(
            fam,
            level,
            stem,
            label[i],
            steps,
            [(label[k], w) for k, w in kept],
            figure=fig,
            fixed_choices=[label[k] for k in order],
        )
    if kind == "match":
        st = rng.choice(MATCH_STORIES)
        names = rng.sample(sorted(st["wrong"]), 3)
        order = ["key"] + names
        rng.shuffle(order)

        def shape(parts):
            pts, x, y = [(0, 0)], 0, 0
            for dx, dy in parts:
                x, y = x + dx, y + dy
                pts.append((x, y))
            low = min(p[1] for p in pts)
            return [(px, py - low) for px, py in pts]

        def draw(parts):
            pts = shape(parts)
            return xy_svg("Time", st["y"], 0, 1, 6, 0, 1, 10, points=pts, connect=True, dots=False, small=True)

        fig = panels([draw(st["key"] if o == "key" else st["wrong"][o][0]) for o in order])
        letters, key = _graph_letters(order)
        mistakes = [(letters[k], st["wrong"][o][1]) for k, o in enumerate(order) if o != "key"]
        stem = f"{st['story']} Which graph could show {st['ask']} over time?"
        steps = [
            "Turn each part of the story into a piece of the graph: a constant rate is a straight segment, "
            "no change is a flat segment, and a faster rate is a steeper segment.",
            f"Only {key} has every piece in the story's order.",
        ]
        return ttext(fam, level, stem, key, steps, mistakes, figure=fig, fixed_choices=letters)
    if kind in ("date_read", "date_rate"):  # every date stays inside one month (no month lengths needed)
        ctx = rng.choice(DATE_SERIES)
        month = rng.choice(DATE_MONTHS)
        d0 = rng.randint(1, 6)
        n = 21
        step = rng.choice(ctx["steps"])
        vals = [v * step for v in _walk(rng, n, 1, 11, 0 if ctx["mono"] else -2, 2)]
        xs = list(range(n))
        date = f"{month} {d0}"
        fig = xy_svg(
            f"Days after {date}",
            ctx["y"],
            0,
            1,
            n - 1,
            0,
            step,
            12,
            points=list(zip(xs, vals, strict=True)),
            connect=True,
            label_every=(2, 2),
        )
        intro = ctx["intro"].format(date=date)
        if kind == "date_read":
            x = rng.randint(5, n - 1 - d0)
            day = d0 + x
            if len({vals[x], vals[day], vals[x + 1]}) < 3:
                return None
            stem = f"{intro} According to the graph, what was {ctx['what']}{ctx['unit']} on {month} {day}?"
            steps = [
                f"{month} {day} is {day} {MINUS} {d0} = {x} days after {date}, so x = {x}.",
                f"At x = {x} the graph shows {num(vals[x])} (count gridlines from a numbered one).",
            ]
            mistakes = [
                (vals[day], f"this uses x = {day}, the date itself, instead of the number of days after {date}"),
                (vals[x + 1], f"this uses x = {x + 1}, counting {date} as day 1"),
                (vals[x] + step, "this reads one gridline too high"),
                (vals[x] - step, "this reads one gridline too low"),
                (vals[x - 1], f"this reads the point at x = {x - 1}"),
            ]
            return tnum(fam, level, fmt, stem, vals[x], steps, mistakes, figure=fig)
        x1 = rng.randint(1, 6)
        x2 = x1 + rng.randint(5, 10)
        if d0 + x2 > n - 1:
            return None
        dy = vals[x2] - vals[x1]
        if dy == 0:
            return None
        ans = F(dy, x2 - x1)
        stem = (
            f"{intro} What is the average rate of change, in {ctx['rate']}, of {ctx['what']} from {month} {d0 + x1} to "
            f"{month} {d0 + x2}?"
        )
        steps = [
            f"{month} {d0 + x1} is x = {d0 + x1} {MINUS} {d0} = {x1}, and {month} {d0 + x2} is x = {d0 + x2} {MINUS} "
            f"{d0} = {x2}.",
            f"Readings: {num(vals[x1])} at x = {x1} and {num(vals[x2])} at x = {x2}.",
            f"Rate: ({num(vals[x2])} {MINUS} {num(vals[x1])}) ÷ ({x2} {MINUS} {x1}) = {num(dy)} ÷ {x2 - x1} {eq(ans)}.",
        ]
        mistakes = [
            (
                F(vals[x2 + d0] - vals[x1 + d0], x2 - x1),
                f"this reads the graph at x = {d0 + x1} and x = {d0 + x2}, the dates themselves",
            ),
            (-ans, "this subtracts in the wrong order"),
            (dy, "this is the change in the value, not divided by the number of days"),
            (F(x2 - x1, dy), "this divides the number of days by the change in the value"),
            (F(vals[x2], x2), f"this divides the value at x = {x2} by {x2} instead of using the change"),
        ]
        return snum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    # kind == "running": statements about the rate from a running-total graph
    ctx = rng.choice(RUNNING)
    step = rng.choice(ctx["steps"])
    nseg = rng.randint(6, 7)
    rises = [rng.choice([0, 1, 1, 2, 2, 3, 4]) for _ in range(nseg)]
    if rises.count(0) not in (1, 2) or rises.count(max(rises)) > 1 or rises[-1] in (0, max(rises)) or rises[0] == 0:
        return None
    if sum(rises) > 12 or sum(rises) < 7:
        return None
    totals = [0]
    for r in rises:
        totals.append(totals[-1] + r)
    xs = [2 * k for k in range(nseg + 1)]
    ys = [t * step for t in totals]
    fig = xy_svg(ctx["x"], ctx["y"], 0, 2, nseg, 0, step, 12, points=list(zip(xs, ys, strict=True)), connect=True)
    if kind == "running_rate":
        k0 = rises.index(0)
        spans = [
            (a, b)
            for a in range(max(0, k0 - 2), k0 + 1)
            for b in range(k0 + 1, min(nseg, k0 + 3) + 1)
            if b - a >= 2
            and any(rises[k] for k in range(a, b))
            and (F(ys[b] - ys[a], xs[b] - xs[a]) * 100).denominator == 1
        ]
        if not spans:
            return None
        a, b = rng.choice(spans)
        ans = F(ys[b] - ys[a], xs[b] - xs[a])
        moving = sum(xs[k + 1] - xs[k] for k in range(a, b) if rises[k] > 0)
        fast = max(range(a, b), key=lambda k: rises[k])
        slow = min((k for k in range(a, b) if rises[k] > 0), key=lambda k: rises[k])
        u = ctx["unit"]
        stem = (
            f"{ctx['intro']} Based on the graph, what is the average rate of change, in {u}, of the total from day "
            f"{xs[a]} to day {xs[b]}?"
        )
        steps = [
            f"Read the totals: {dec(ys[a])} at day {xs[a]} and {dec(ys[b])} at day {xs[b]}.",
            f"Average rate = change in total ÷ number of days = ({dec(ys[b])} {MINUS} {dec(ys[a])}) ÷ ({xs[b]} "
            f"{MINUS} {xs[a]}) {eq(ans)}. The flat days count too: they are part of the time.",
        ]
        mistakes = [
            (F(ys[b] - ys[a], moving), "this leaves out the days when the total did not change"),
            (ys[b] - ys[a], "this is the change in the total, not divided by the number of days"),
            (
                F(rises[fast] * step, 2),
                f"this is the rate on the steepest part only, from day {xs[fast]} to day {xs[fast + 1]}",
            ),
            (
                F(ys[b] - ys[a], xs[b]) if xs[a] else F(ys[b] - ys[a], xs[b] + 2),
                f"this divides by {xs[b]}, the last day, instead of the {xs[b] - xs[a]} days in the stretch"
                if xs[a]
                else "this counts one segment too many",
            ),
        ]
        if rises[slow] != rises[fast]:
            mistakes.append(
                (
                    F(rises[slow] * step, 2),
                    f"this is the rate on the slowest moving part only, from day {xs[slow]} to day {xs[slow + 1]}",
                )
            )
        return tnum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)
    seg = [(xs[k], xs[k + 1], F(rises[k] * step, 2)) for k in range(nseg)]  # (from, to, rate per day)
    act = ctx["act"]
    cap = act[0].upper() + act[1:]
    flat = [k for k in range(nseg) if rises[k] == 0]
    fast = rises.index(max(rises))
    last = nseg - 1
    unit = ctx["unit"]

    def rate_word(v) -> str:
        return dec(F(v))

    def per(v) -> str:  # "1 inch per day", "2 inches per day"
        if F(v) != 1:
            return unit
        return unit.replace("inches", "inch").replace("miles", "mile").replace("tickets", "ticket")

    true_pool = [
        (f"From day {seg[flat[0]][0]} to day {seg[flat[0]][1]}, {ctx['none']}.", "flat"),
        (f"{cap} at the greatest rate from day {seg[fast][0]} to day {seg[fast][1]}.", "fast"),
    ]
    k0 = rng.choice([k for k in range(nseg) if rises[k] > 0 and k != fast])
    true_pool.append(
        (
            f"From day {seg[k0][0]} to day {seg[k0][1]}, {act} at a rate of {rate_word(seg[k0][2])} {per(seg[k0][2])}.",
            "rate",
        )
    )
    key, key_kind = rng.choice(true_pool)
    wrong = []
    wrong.append(
        (
            f"{cap} at the greatest rate from day {seg[last][0]} to day {seg[last][1]}.",
            f"the total is greatest at the end, but the steepest part of the graph is from day {seg[fast][0]} "
            f"to day {seg[fast][1]}; a higher total is not a faster rate",
        )
    )
    up = [k for k in range(nseg) if rises[k] > 0 and k != k0]
    k2 = rng.choice(up)
    wrong.append(
        (
            f"From day {seg[k2][0]} to day {seg[k2][1]}, {ctx['none']}.",
            f"the total rises from {dec(ys[k2])} to {dec(ys[k2 + 1])} then, so {act}",
        )
    )
    if flat:
        kf = flat[0]
        wrong.append(
            (
                f"From day {seg[kf][0]} to day {seg[kf][1]}, {act} at a rate of {dec(ys[kf])} {per(ys[kf])}.",
                f"{dec(ys[kf])} is the total so far, not a rate; the graph is flat there, so the rate is 0",
            )
        )
    k3 = rng.choice([k for k in range(nseg) if rises[k] > 0])
    wrong.append(
        (
            f"From day {seg[k3][0]} to day {seg[k3][1]}, {act} at a rate of {rate_word(seg[k3][2] * 2)} "
            f"{per(seg[k3][2] * 2)}.",
            f"the total rises by {dec(seg[k3][2] * 2)} over 2 days, so the rate is {rate_word(seg[k3][2])} "
            f"{per(seg[k3][2])}",
        )
    )
    kept, seen = [], {key}
    for t, w in wrong:
        if t not in seen:
            seen.add(t)
            kept.append((t, w))
    if len(kept) < 3:
        return None
    kept = rng.sample(kept, 3)
    stem = f"{ctx['intro']} Which of the following statements is true?"
    steps = [
        "On a running-total graph, the steepness of each segment is the rate: a flat segment means a rate of 0, and "
        "a steeper segment means a faster rate.",
        "Segment rates: " + "; ".join(f"days {a}–{b}: {rate_word(r)} {per(r)}" for a, b, r in seg) + ".",
    ]
    return ttext(fam, level, stem, key, steps, kept, figure=fig)


VARIANTS["read_xy"] = {
    "easy": [("max", 1, 0.0), ("read", 1, 0.25), ("diff", 1, 0.25)],
    "medium": [("rate", 1.3, 0.75), ("avg", 0.8, 0.4), ("change", 0.8, 0.0), ("match", 0.8, 0.0)],
    "hard": [("date_read", 1, 0.4), ("date_rate", 1, 0.75), ("running", 0.8, 0.0), ("running_rate", 0.8, 0.5)],
}


# ----------------------------------------------------------------------------- scatterplots with a line of best fit

SCATTER = [
    dict(
        desc="the number of hours each of {n} students studied for a test, x, and the student's score on the test, y",
        x="Hours studied",
        y="Test score",
        sign=1,
        xg=(0, 1, 10),
        yg=[(0, 10, 10), (40, 5, 12)],
        xp="the number of hours studied",
        yp="the test score",
        per="hour studied",
        per_pl="hours studied",
        yq="test score",
        yu="points",
        yin="",
        for_x="for a student who studied {x} hours",
        the_x="the student who studied {x} hours",
        things="students",
    ),
    dict(
        desc="the outside temperature, x, in degrees Fahrenheit, and the number of cups of hot cocoa a café sold, "
        "y, on "
        "each of {n} days",
        x="Temperature (°F)",
        y="Cups of hot cocoa sold",
        sign=-1,
        xg=(20, 5, 10),
        yg=[(0, 10, 12), (0, 20, 10), (40, 10, 12)],
        xp="the temperature",
        yp="the number of cups of hot cocoa sold",
        per="degree Fahrenheit",
        per_pl="degrees Fahrenheit",
        yq="number of cups of hot cocoa sold",
        yu="cups",
        yin="",
        for_x="on a day when the temperature is {x}°F",
        the_x="the day when the temperature was {x}°F",
        things="days",
    ),
    dict(
        desc="the age, x, in years, and the price, y, in thousands of dollars, of each of {n} used cars of the same "
        "model",
        x="Age (years)",
        y="Price (thousands of dollars)",
        sign=-1,
        xg=(0, 1, 10),
        yg=[(0, 2, 12), (0, 4, 10)],
        xp="a car's age",
        yp="its price",
        per="year of age",
        per_pl="years of age",
        yq="price",
        yu="thousand dollars",
        yin=", in thousands of dollars,",
        for_x="for a car that is {x} years old",
        the_x="the car that is {x} years old",
        things="cars",
    ),
    dict(
        desc="the number of weeks after planting, x, when each of {n} tomato plants was measured, and the plant's "
        "height, y, in centimeters",
        x="Weeks after planting",
        y="Height (centimeters)",
        sign=1,
        xg=(0, 1, 10),
        yg=[(0, 5, 12), (0, 10, 10)],
        xp="the number of weeks after planting",
        yp="the height of a plant",
        per="week",
        per_pl="weeks",
        yq="height",
        yu="centimeters",
        yin=", in centimeters,",
        for_x="for a plant measured {x} weeks after planting",
        the_x="the plant measured {x} weeks after planting",
        things="plants",
    ),
    dict(
        desc="the length, x, in centimeters, and the mass, y, in grams, of each of {n} fish caught in a lake",
        x="Length (centimeters)",
        y="Mass (grams)",
        sign=1,
        xg=(20, 2, 10),
        yg=[(0, 50, 12), (0, 100, 10), (100, 50, 12)],
        xp="a fish's length",
        yp="its mass",
        per="centimeter of length",
        per_pl="centimeters of length",
        yq="mass",
        yu="grams",
        yin=", in grams,",
        for_x="for a fish that is {x} centimeters long",
        the_x="the fish that is {x} centimeters long",
        things="fish",
    ),
    dict(
        desc="the elevation, x, in thousands of feet, and the average July temperature, y, in degrees Fahrenheit, of "
        "each of {n} towns",
        x="Elevation (thousands of feet)",
        y="Average July temperature (°F)",
        sign=-1,
        xg=(0, 1, 10),
        yg=[(40, 5, 10), (30, 5, 12)],
        xp="a town's elevation",
        yp="its average July temperature",
        per="thousand feet of elevation",
        per_pl="thousand feet of elevation",
        yq="average July temperature",
        yu="degrees Fahrenheit",
        yin=", in degrees Fahrenheit,",
        for_x="for a town at an elevation of {x} thousand feet",
        the_x="the town at an elevation of {x} thousand feet",
        things="towns",
    ),
    dict(
        desc="the amount a store spent on advertising, x, in thousands of dollars, and the store's sales, y, in "
        "thousands of dollars, in each of {n} months",
        x="Advertising (thousands of dollars)",
        y="Sales (thousands of dollars)",
        sign=1,
        xg=(0, 2, 10),
        yg=[(0, 10, 12), (0, 20, 10)],
        xp="the amount spent on advertising",
        yp="the store's sales",
        per="thousand dollars spent on advertising",
        per_pl="thousand dollars spent on advertising",
        yq="amount of sales",
        yu="thousand dollars",
        yin=", in thousands of dollars,",
        for_x="for a month in which the store spends {x} thousand dollars on advertising",
        the_x="the month in which the store spent {x} thousand dollars on advertising",
        things="months",
    ),
    dict(
        desc="the distance from the city center, x, in miles, and the monthly rent, y, in dollars, of each of {n} "
        "apartments",
        x="Distance from city center (miles)",
        y="Monthly rent (dollars)",
        sign=-1,
        xg=(0, 1, 10),
        yg=[(800, 100, 12), (1000, 50, 12)],
        xp="an apartment's distance from the city center",
        yp="its rent",
        per="mile from the city center",
        per_pl="miles from the city center",
        yq="monthly rent",
        yu="dollars",
        yin=", in dollars,",
        for_x="for an apartment {x} miles from the city center",
        the_x="the apartment {x} miles from the city center",
        things="apartments",
    ),
]

SCATTER += [
    dict(
        desc="the height, x, in inches, and the weight, y, in pounds, of each of {n} adult men",
        x="Height (inches)",
        y="Weight (pounds)",
        sign=1,
        xg=(60, 2, 10),
        yg=[(100, 10, 12), (100, 20, 8)],
        xp="a man's height",
        yp="his weight",
        per="inch of height",
        per_pl="inches of height",
        yq="weight",
        yu="pounds",
        yin=", in pounds,",
        for_x="for a man who is {x} inches tall",
        the_x="the man who is {x} inches tall",
        things="men",
    ),
    dict(
        desc="the daily high temperature, x, in degrees Fahrenheit, and the number of visitors, y, to a public pool on "
        "each of {n} days",
        x="High temperature (°F)",
        y="Visitors",
        sign=1,
        xg=(60, 4, 10),
        yg=[(0, 20, 12), (0, 50, 8), (100, 20, 12)],
        xp="the daily high temperature",
        yp="the number of visitors",
        per="degree Fahrenheit",
        per_pl="degrees Fahrenheit",
        yq="number of visitors",
        yu="visitors",
        yin="",
        for_x="on a day when the high temperature is {x}°F",
        the_x="the day when the high temperature was {x}°F",
        things="days",
    ),
]

GRID_SLOPES = [
    Fraction(1, 2),
    Fraction(2, 3),
    Fraction(3, 4),
    Fraction(1),
    Fraction(3, 5),
    Fraction(2, 5),
    Fraction(4, 5),
]


@dataclass
class Grid:
    """A scatterplot's axes and its line of best fit, in grid units (columns X, rows Y) and in real units."""

    ctx: dict
    x0: Fraction
    xs: Fraction
    xn: int
    y0: Fraction
    ys: Fraction
    yn: int
    M: Fraction  # slope in grid units
    c: Fraction  # the line's row at column 0

    @property
    def m(self) -> Fraction:
        return self.M * self.ys / self.xs

    @property
    def b(self) -> Fraction:
        return self.y0 + self.c * self.ys - self.m * self.x0

    def xr(self, col) -> Fraction:
        return self.x0 + Fraction(col) * self.xs

    def row(self, col) -> Fraction:
        """The line's row at a column."""
        return self.c + self.M * Fraction(col)

    def yr(self, row) -> Fraction:
        return self.y0 + Fraction(row) * self.ys

    def line(self, x) -> Fraction:
        return self.m * Fraction(x) + self.b

    def crossings(self) -> list[int]:
        """Inner columns where the line passes through a grid crossing (its value there can be read exactly)."""
        return [k for k in range(1, self.xn) if self.row(k).denominator == 1]

    def fig(self, pts, line: bool = True, **kw) -> str:
        return xy_svg(
            self.ctx["x"],
            self.ctx["y"],
            self.x0,
            self.xs,
            self.xn,
            self.y0,
            self.ys,
            self.yn,
            points=pts,
            lines=[(self.m, self.b)] if line else [],
            **kw,
        )


def _grid(rng: random.Random, ctx: dict | None = None, slopes=GRID_SLOPES, nice_inverse: bool = False) -> Grid | None:
    """A context and a line of best fit that stays well inside the grid, with a slope that prints as a short decimal."""
    ctx = ctx or rng.choice(SCATTER)
    x0, xs, xn = (Fraction(v) for v in ctx["xg"])
    y0, ys, yn = (Fraction(v) for v in rng.choice(ctx["yg"]))
    M = ctx["sign"] * rng.choice(slopes)
    m = M * ys / xs
    if (m * 100).denominator != 1 or nice_inverse and (abs(m) == 1 or (100 / m).denominator != 1):
        return None
    lo, hi = 1.5, int(yn) - 1.5
    cands = [c for c in range(int(yn) + 1) if all(lo <= c + M * k <= hi for k in (1, int(xn) - 1))]
    if not cands:
        return None
    g = Grid(ctx, x0, xs, int(xn), y0, ys, int(yn), M, Fraction(rng.choice(cands)))
    if (g.b * 100).denominator != 1:
        return None
    return g


def _scatter(rng: random.Random, g: Grid, n: int, fixed=(), clear: bool = False, noise: float = 1.3, avoid=()):
    """Points whose least-squares line is exactly g's line. fixed: (column, row) points placed exactly (a point to read
    or a point on the line); the rest sit on half-gridlines around the line, except two balancing points solved so the
    fit is exact. clear=True: every point not fixed on the line is at least a third of a gridline off it (so counting
    points above or below the line is never a judgment call). Returns (points, index of each fixed point) or None."""
    free = n - len(fixed) - 2
    fixed_cols = {c for c, _ in fixed}
    # a fixed point is the only point at its x; columns in `avoid` get no points at all
    open_cols = [c for c in range(1, g.xn) if c not in fixed_cols and c not in avoid]
    base = rng.sample(open_cols, min(free, len(open_cols)))  # every column at most once, then a few repeats
    cols = sorted(base + rng.choices(open_cols, k=free - len(base)))
    left, right = rng.choice([1, 2]), rng.choice([g.xn - 1, g.xn - 2])
    if {left, right} & (fixed_cols | set(avoid)):
        return None
    xs = [g.xr(c) for c in cols] + [g.xr(left), g.xr(right)] + [g.xr(c) for c, _ in fixed]
    fixed_ys = {len(cols) + 2 + i: g.yr(r) for i, (_, r) in enumerate(fixed)}
    bal = [len(cols), len(cols) + 1]
    pts = fit_cloud(
        rng,
        xs,
        [g.b, g.m],
        g.ys * Fraction(noise).limit_denominator(10),
        g.ys / 2,
        balance=bal,
        fixed=fixed_ys,
        min_noise=g.ys * Fraction(3, 5) if clear else 0,
    )
    if pts is None or len(set(pts)) < len(pts):
        return None
    top = g.y0 + g.ys * g.yn
    if any(not g.y0 + g.ys / 4 <= y <= top - g.ys / 4 for _, y in pts):
        return None
    if clear:
        on = {i for i, (c, r) in zip(fixed_ys, fixed, strict=True) if g.row(c) == r}
        if any(i not in on and abs(y - g.line(x)) < g.ys / 3 for i, (x, y) in enumerate(pts)):
            return None
    return pts, sorted(fixed_ys)


def _intro(g: Grid, n: int, line: bool = True) -> str:
    return f"The scatterplot shows {g.ctx['desc'].format(n=n)}." + (
        " A line of best fit is also shown." if line else ""
    )


def fit_predict(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "fit_predict", level, fmt)
    item = retry(_fit_predict, rng, level, fmt, kind)
    item.variant = kind
    return item


CURVES = [
    dict(
        kind="quad",
        desc="the speed, x, in miles per hour, and the fuel economy, y, in miles per gallon, of a car tested at {n} "
        "speeds",
        x="Speed (miles per hour)",
        y="Fuel economy (miles per gallon)",
        xg=(0, 10, 8),
        yg=(0, 5, 10),
        model="A quadratic model for the data is also shown.",
        yq="fuel economy",
        yin=", in miles per gallon,",
        for_x="at a speed of {x} miles per hour",
        shape=[(Fraction(-1, 4), 5, 8), (Fraction(-1, 2), 4, 8)],
    ),
    dict(
        kind="quad",
        desc="the time, x, in hours, after a patient took a dose of a medicine, and the amount of the medicine, y, in "
        "milligrams, in the patient's blood, measured {n} times",
        x="Time (hours)",
        y="Medicine in blood (milligrams)",
        xg=(0, 1, 10),
        yg=(0, 10, 12),
        model="A quadratic model for the data is also shown.",
        yq="amount of medicine in the blood",
        yin=", in milligrams,",
        for_x="{x} hours after the dose",
        shape=[(Fraction(-1, 2), 4, 9), (Fraction(-1, 4), 5, 10)],
    ),
    dict(
        kind="exp",
        desc="the number of years since 2015, x, and the number of members of an online club, y, in thousands, at {n} "
        "times",
        x="Years since 2015",
        y="Members (thousands)",
        xg=(0, 1, 10),
        yg=(0, 5, 12),
        model="An exponential model for the data is also shown.",
        yq="number of members",
        yin=", in thousands,",
        for_x="{x} years after 2015",
        shape=[(Fraction(1, 4), 2), (Fraction(1, 3), 1), (Fraction(1, 5), 3)],
    ),
]


def _curve(rng: random.Random, n: int, target: bool = False):
    """A curved model (quadratic or exponential) in grid units, a scatter of points around it, and its figure (every
    other gridline numbered). Quadratic: row = p(col − h)² + k. Exponential: row = start · 2^(p · col), doubling every
    1/p columns. target=True also places one point exactly, on a gridline 1.5 to 3 gridlines from the curve at a
    column where the curve passes through a grid crossing; it is the only point at that x. Returns the context, the
    grid, the model (rows by column), the points, the figure, and the placed point (or None)."""
    ctx = rng.choice(CURVES)
    x0, xs, xn = (Fraction(v) for v in ctx["xg"])
    y0, ys, yn = (Fraction(v) for v in ctx["yg"])
    xn, yn = int(xn), int(yn)
    if ctx["kind"] == "quad":
        p, h, k = rng.choice(ctx["shape"])
        h += rng.choice([0, 1]) if xn > 8 else 0
        k += rng.choice([0, 1])

        def row(col):
            return p * (Fraction(col) - h) ** 2 + k
    else:
        p, start = rng.choice(ctx["shape"])

        def row(col):
            e = p * Fraction(col)
            return start * Fraction(2) ** int(e) if e.denominator == 1 else start * 2 ** float(e)

    ok = [c for c in range(1, xn) if 0.8 <= float(row(c)) <= yn - 0.8]
    placed = None
    if target:
        exact = [c for c in ok if isinstance(row(c), Fraction) and row(c).denominator == 1]
        if not exact:
            return None
        c = rng.choice(exact)
        r = row(c) + rng.choice([-3, -2, Fraction(-3, 2), Fraction(3, 2), 2, 3])
        if r.denominator != 1 or not 0.5 <= r <= yn - 0.5:
            r = row(c) + rng.choice([-2, 2])
            if not 0.5 <= r <= yn - 0.5:
                return None
        placed = (x0 + c * xs, y0 + r * ys)
        ok = [k for k in ok if k != c]
    if len(ok) < 6:
        return None
    pts = []
    for c in sorted(rng.choices(ok, k=n - (1 if placed else 0))):
        rr = Fraction(round((float(row(c)) + rng.uniform(-1.1, 1.1)) * 2), 2)
        if not 0.3 <= rr <= yn - 0.3:
            return None
        pts.append((x0 + c * xs, y0 + rr * ys))
    if placed:
        pts.append(placed)
    if len(set(pts)) < len(pts):
        return None

    def f_real(x: float) -> float:
        return float(y0) + float(ys) * float(row(Fraction(x - float(x0)).limit_denominator(10**6) / xs))

    fig = xy_svg(ctx["x"], ctx["y"], x0, xs, xn, y0, ys, yn, points=pts, curves=[f_real], label_every=(1, 2))
    return ctx, (x0, xs, xn, y0, ys, yn), row, pts, fig, placed


def _fit_predict(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2: predictions and residuals. Easy: read a prediction where the line passes through a grid crossing, or
    follow the trend of the points when no line is drawn. Medium (every other gridline numbered): a prediction between
    gridlines, sometimes at an x halfway between gridlines (closest choice); the gap between a point on a half-gridline
    and the line; or how many points lie above the line. Hard: the point is picked by two conditions (the greatest
    y-value among the points on one side of an x-value) and the line's equation is given, so the gap is calculated;
    a prediction from a curved model, or the gap between a point and the curve; or, among the points on one side of an
    x-value, how many the line predicts too much for (points below the line)."""
    fam = "fit_predict"
    n = rng.randint(10, 14)
    halves = {"label_every": (1, 2)} if level != "easy" else {}
    if kind in ("curve", "curve_gap"):
        got = _curve(rng, n, target=kind == "curve_gap")
        if got is None:
            return None
        ctx, (x0, xs, xn, y0, ys, yn), row, pts, fig, placed = got
        intro = f"The scatterplot shows {ctx['desc'].format(n=n)}. {ctx['model']}"
        if kind == "curve_gap":
            x, actual = placed
            c = (x - x0) / xs
            pred = y0 + row(c) * ys
            gap, word = abs(actual - pred), "greater" if actual > pred else "less"
            stem = (
                f"{intro} For the data point at x = {dec(x)}, how much {word} is its actual {ctx['yq']}{ctx['yin']} "
                f"than the {ctx['yq']} predicted by the model?"
            )
            steps = [
                f"The data point at x = {dec(x)} is at {dec(actual)} (count gridlines from a numbered one).",
                f"The curve at x = {dec(x)} is at {dec(pred)}.",
                f"Difference: {dec(max(actual, pred))} {MINUS} {dec(min(actual, pred))} = {dec(gap)}.",
            ]
            mistakes = [
                (actual, "this is the actual value alone, not the difference"),
                (pred, "this is the predicted value alone, not the difference"),
                (gap + ys, "this misreads the point or the curve by a gridline"),
                (abs(gap - ys), "this misreads the point or the curve by a gridline"),
            ]
            for d in (-1, 1):
                if 1 <= c + d <= xn - 1 and isinstance(row(c + d), Fraction) and row(c + d).denominator == 1:
                    mistakes.insert(
                        2,
                        (
                            abs(actual - y0 - row(c + d) * ys),
                            f"this reads the curve at x = {dec(x + d * xs)} instead of x = {dec(x)}",
                        ),
                    )
            return tnum(fam, level, fmt, stem, gap, steps, mistakes, figure=fig)
        cols = [
            c
            for c in range(1, xn)
            if isinstance(row(c), Fraction) and row(c).denominator == 1 and 1 <= row(c) <= yn - 1
        ]
        if not cols:
            return None
        c = rng.choice(cols)
        x, pred = x0 + c * xs, y0 + row(c) * ys
        actual = [y for px, y in pts if px == x and y != pred]
        stem = (
            f"{intro} Based on the model, what is the predicted {ctx['yq']}{ctx['yin']} "
            f"{ctx['for_x'].format(x=dec(x))}?"
        )
        steps = [
            f"Find x = {dec(x)} on the horizontal axis, go up to the curve (not to a data point), and read across: "
            f"{dec(pred)}."
        ]
        mistakes = [(a, "this is an actual data value at that x, not the model's prediction") for a in actual[:1]]
        for d in (-1, 1):
            if 1 <= c + d <= xn - 1 and isinstance(row(c + d), Fraction) and row(c + d).denominator == 1:
                mistakes.append((y0 + row(c + d) * ys, f"this reads the curve at x = {dec(x + d * xs)}"))
        mistakes += [(pred + ys, "this reads one gridline too high"), (pred - ys, "this reads one gridline too low")]
        if ctx["kind"] == "quad":
            top = max(row(k) for k in range(xn + 1))
            mistakes.insert(1, (y0 + top * ys, "this is the model's greatest value, not its value at this x"))
        else:
            mistakes.insert(1, (y0 + row(0) * ys, "this is the model's value at x = 0, where it starts"))
        return tnum(fam, level, fmt, stem, pred, steps, mistakes, figure=fig)
    g = _grid(rng)
    if g is None:
        return None
    ctx = g.ctx
    cross = g.crossings()
    if kind == "between" and g.xs >= 2 and rng.random() < 0.6:  # an x-value halfway between two gridlines
        c = rng.randint(2, g.xn - 3)
        x = g.xr(c) + g.xs / 2
        pred = g.line(x)
        got = _scatter(rng, g, n)
        if got is None or ((pred - g.y0) / g.ys).denominator == 1:
            return None
        pts, _ = got
        fig = g.fig(pts, **halves)
        stem = (
            f"{_intro(g, n)} Based on the line of best fit, which of the following is closest to the predicted "
            f"{ctx['yq']}{ctx['yin']} {ctx['for_x'].format(x=dec(x))}?"
        )
        steps = [
            f"x = {dec(x)} is halfway between the gridlines at {dec(x - g.xs / 2)} and {dec(x + g.xs / 2)}.",
            f"There, the line is at about {dec(pred)} (halfway between its values at those gridlines, "
            f"{dec(g.line(x - g.xs / 2))} and {dec(g.line(x + g.xs / 2))}).",
        ]
        mistakes = [
            (g.line(x - g.xs / 2), f"this reads the line at x = {dec(x - g.xs / 2)}, the gridline before"),
            (g.line(x + g.xs / 2), f"this reads the line at x = {dec(x + g.xs / 2)}, the gridline after"),
            (pred + g.ys, "this reads one gridline too high"),
            (pred - g.ys, "this reads one gridline too low"),
            (g.line(g.x0), "this is where the line meets the vertical axis, not its value at this x"),
        ]
        return tnum(fam, level, fmt, stem, pred, steps, mistakes, places=0, gap=0.04, figure=fig)
    if kind in ("clean", "trend", "between"):
        if kind == "clean":
            if not cross:
                return None
            c = rng.choice(cross)
        else:
            c = rng.randint(2, g.xn - 2)
            if kind == "between" and g.row(c).denominator == 1:
                return None
        r = g.row(c)
        if kind == "clean":
            target = r + rng.choice([-2, -1, 1, 2])
        else:
            target = Fraction(round((r + rng.choice([-2, Fraction(-3, 2), Fraction(3, 2), 2])) * 2), 2)
        got = _scatter(rng, g, n, fixed=[(c, target)])
        if got is None:
            return None
        pts, (t,) = got
        x, pred, actual = g.xr(c), g.line(g.xr(c)), pts[t][1]
        fig = g.fig(pts, line=kind != "trend", **halves)
        if kind == "clean":
            stem = (
                f"{_intro(g, n)} Based on the line of best fit, what is the predicted {ctx['yq']}{ctx['yin']} "
                f"{ctx['for_x'].format(x=dec(x))}?"
            )
            steps = [
                f"Find x = {dec(x)} on the horizontal axis, go up to the line (not to the data point), and read "
                f"across: {dec(pred)}."
            ]
            mistakes = [(actual, "this is the actual data point at that x, not the value predicted by the line")]
            mistakes += [(g.line(g.xr(c + d)), f"this reads the line at x = {dec(g.xr(c + d))}") for d in (-1, 1)]
            mistakes += [
                (pred + g.ys, "this reads one gridline too high"),
                (pred - g.ys, "this reads one gridline too low"),
            ]
            return tnum(fam, level, fmt, stem, pred, steps, mistakes, figure=fig)
        if kind == "trend":
            stem = (
                f"{_intro(g, n, line=False)} Based on the trend of the data, which of the following is closest to the "
                f"predicted {ctx['yq']}{ctx['yin']} {ctx['for_x'].format(x=dec(x))}?"
            )
            far = g.xr(g.xn - c)
            mistakes = [
                (g.line(far), "this follows the trend the wrong way: it is the value the trend gives at the other end"),
                (g.line(g.x0), f"this is where the trend starts, at x = {dec(g.x0)}, not its value near this x"),
                (g.line(g.xr(g.xn)), f"this is where the trend ends up at x = {dec(g.xr(g.xn))}"),
                (2 * pred - g.line(g.x0), "this doubles the change from the start of the trend"),
            ]
            spaced = [(v, w) for v, w in mistakes if abs(v - pred) >= 2 * g.ys]
            steps = [
                f"The points {'rise' if g.m > 0 else 'fall'} from left to right. Near x = {dec(x)}, they sit around "
                f"{dec(pred)}."
            ]
            return tnum(fam, level, fmt, stem, pred, steps, spaced, places=0, figure=fig)
        stem = (
            f"{_intro(g, n)} Based on the line of best fit, which of the following is closest to the predicted "
            f"{ctx['yq']}{ctx['yin']} {ctx['for_x'].format(x=dec(x))}?"
        )
        steps = [
            f"At x = {dec(x)}, the line is between the gridlines at {dec(g.yr(math.floor(r)))} and "
            f"{dec(g.yr(math.floor(r) + 1))}, at about {dec(pred)}."
        ]
        mistakes = [(actual, "this is the actual data point at that x, not the value predicted by the line")]
        mistakes += [(g.line(g.xr(c + d)), f"this reads the line at x = {dec(g.xr(c + d))}") for d in (-1, 1)]
        mistakes += [(g.line(g.x0), "this is where the line meets the vertical axis, not its value at this x")]
        return tnum(fam, level, fmt, stem, pred, steps, mistakes, places=0, gap=0.04, figure=fig)
    if kind == "residual":  # the point sits halfway between two gridlines; only every other gridline is numbered
        if not cross:
            return None
        c = rng.choice(cross)
        r = g.row(c) + rng.choice([Fraction(-5, 2), Fraction(-3, 2), Fraction(3, 2), Fraction(5, 2)])
        if not 0.5 <= r <= g.yn - 0.5:
            return None
        got = _scatter(rng, g, n, fixed=[(c, r)])
        if got is None:
            return None
        pts, (t,) = got
        x = g.xr(c)
        actual, pred = pts[t][1], g.line(x)
        fig = g.fig(pts, **halves)
        gap = abs(actual - pred)
        word = "greater" if actual > pred else "less"
        stem = (
            f"{_intro(g, n)} For {ctx['the_x'].format(x=dec(x))}, how much {word} is the actual {ctx['yq']}"
            f"{ctx['yin']} than the {ctx['yq']} predicted by the line of best fit?"
        )
        steps = [
            f"The data point at x = {dec(x)} is halfway between two gridlines, at {dec(actual)}; the line at "
            f"x = {dec(x)} is at {dec(pred)}.",
            f"Difference: {dec(max(actual, pred))} {MINUS} {dec(min(actual, pred))} = {dec(gap)}.",
        ]
        mistakes = [
            (actual, "this is the actual value alone, not the difference"),
            (pred, "this is the predicted value alone, not the difference"),
            (gap + g.ys / 2, "this reads the point as if it were on the gridline beyond it"),
            (gap - g.ys / 2, "this reads the point as if it were on the gridline before it"),
        ]
        mistakes += [
            (
                abs(actual - g.line(g.xr(c + d))),
                f"this reads the line at x = {dec(g.xr(c + d))} instead of x = {dec(x)}",
            )
            for d in (-1, 1)
        ]
        return tnum(fam, level, fmt, stem, gap, steps, mistakes, figure=fig)
    if kind == "described":  # two conditions: one side of an x-value, then the greatest y-value there
        left = g.m > 0  # the line is low on the left, so the highest point overall is on the other side
        cs = rng.randint(4, g.xn - 4)
        split = g.xr(cs)
        side = [k for k in range(1, g.xn) if (k < cs if left else k > cs)]
        other = [k for k in range(1, g.xn) if (k > cs if left else k < cs)]
        t = rng.choice(side)
        rt = math.floor(g.row(t)) + rng.choice([2, 3])
        ru = rt + rng.choice([1, 2])
        us = [k for k in other if g.row(k) <= ru - Fraction(1, 2)]
        if ru > g.yn - 0.5 or not us:
            return None
        u = rng.choice(us)
        got = _scatter(rng, g, n, fixed=[(t, rt), (u, ru)], avoid=(cs,))
        if got is None:
            return None
        pts, (it, iu) = got
        xt, actual = pts[it]
        xu, top = pts[iu]
        if max(y for _, y in pts) != top or [y for _, y in pts].count(top) > 1:
            return None
        if any(y >= actual - g.ys / 2 for i, (px, y) in enumerate(pts) if i != it and (px < split) == left):
            return None
        pred = g.line(xt)
        gap = actual - pred
        fig = g.fig(pts, **halves)
        stem = (
            f"{_intro(g, n)} The line of best fit has equation {lin(g.m, g.b)}. Of the data points with x-values "
            f"{'less' if left else 'greater'} than {dec(split)}, consider the one with the greatest {ctx['yq']}. "
            f"How much greater is its actual {ctx['yq']}{ctx['yin']} than the {ctx['yq']} predicted by the line of "
            "best fit?"
        )
        steps = [
            f"Only the points {'left' if left else 'right'} of x = {dec(split)} count. Of those, the highest is at "
            f"({dec(xt)}, {dec(actual)}).",
            f"Predicted value: y = {dec(g.m)}({dec(xt)}) + {dec(g.b)} = {dec(pred)}.".replace("+ −", f"{MINUS} "),
            f"Difference: {dec(actual)} {MINUS} {dec(pred)} = {dec(gap)}.",
        ]
        mistakes = [
            (
                top - g.line(xu),
                f"this uses the highest point overall, at x = {dec(xu)}, which is not "
                f"{'left' if left else 'right'} of x = {dec(split)}",
            ),
            (pred, "this is the predicted value alone, not the difference"),
            (actual, "this is the actual value alone, not the difference"),
            (actual - g.m * xt, "this leaves out the y-intercept when finding the predicted value"),
            (gap + g.ys, "this misreads the point by a gridline"),
        ]
        return tnum(fam, level, fmt, stem, gap, steps, mistakes, figure=fig)
    # kind in ("count", "greater"): count the points above (or below) the line; one point sits exactly on it
    if not cross:
        return None
    if kind == "count":
        c = rng.choice(cross)
        got = _scatter(rng, g, n, fixed=[(c, g.row(c))], clear=True)
        if got is None:
            return None
        pts, _ = got
        above = sum(1 for x, y in pts if y > g.line(x))
        below = sum(1 for x, y in pts if y < g.line(x))
        on = n - above - below
        fig = g.fig(pts)
        stem = (
            f"{_intro(g, n)} What is the number of {ctx['things']} for which the actual {ctx['yq']} is greater than "
            f"the {ctx['yq']} predicted by the line of best fit?"
        )
        steps = [
            f"An actual value greater than the predicted one is a point above the line. Count them: {above}.",
            f"({below} {'point is' if below == 1 else 'points are'} below the line and {on} is on it.)",
        ]
        mistakes = [
            (below, "this counts the points below the line, where the actual value is less than predicted"),
            (above + on, "this also counts the point that sits on the line, where the prediction is exact"),
            (n, f"this is the total number of {ctx['things']}"),
            (below + on, "this counts the wrong side of the line and the point on it"),
        ]
        return tnum(fam, level, fmt, stem, above, steps, mistakes, figure=fig)
    # hard: among the points on one side of an x-value, how many the line predicts too much for
    cs = rng.randint(3, g.xn - 4)
    split = g.xr(cs)
    right = rng.random() < 0.5
    inside = [k for k in cross if (k > cs if right else k < cs)]
    if not inside:
        return None
    c = rng.choice(inside)
    got = _scatter(rng, g, n, fixed=[(c, g.row(c))], clear=True, avoid=(cs,))
    if got is None:
        return None
    pts, _ = got
    sub = [(x, y) for x, y in pts if (x > split if right else x < split)]
    below = sum(1 for x, y in sub if y < g.line(x))
    above = sum(1 for x, y in sub if y > g.line(x))
    on = len(sub) - above - below
    all_below = sum(1 for x, y in pts if y < g.line(x))
    if all_below == below or below == 0:
        return None
    fig = g.fig(pts)
    word = "greater" if right else "less"
    stem = (
        f"{_intro(g, n)} What is the number of data points with x-values {word} than {dec(split)} for which the line "
        f"of best fit predicts a greater {ctx['yq']} than the actual {ctx['yq']}?"
    )
    steps = [
        f"Only the {len(sub)} points {'right' if right else 'left'} of x = {dec(split)} count.",
        "The line predicts more than the actual value when the actual value is lower: a point below the line.",
        f"Of those {len(sub)} points, {below} {'is' if below == 1 else 'are'} below the line ({above} "
        f"{'is' if above == 1 else 'are'} above it and {on} is on it).",
    ]
    mistakes = [
        (above, "this counts the points above the line, where the actual value is greater than predicted"),
        (all_below, f"this counts the points below the line on both sides of x = {dec(split)}"),
        (below + on, "this also counts the point that sits on the line, where the prediction is exact"),
        (len(sub), f"this counts every point {'right' if right else 'left'} of x = {dec(split)}"),
    ]
    return tnum(fam, level, fmt, stem, below, steps, mistakes, figure=fig)


VARIANTS["fit_predict"] = {
    "easy": [("clean", 1, 0.5), ("trend", 1, 0.0)],
    "medium": [("between", 1, 0.0), ("residual", 1, 0.35), ("count", 1, 0.6)],
    "hard": [("described", 1, 0.3), ("curve", 0.5, 0.15), ("curve_gap", 0.7, 0.3), ("greater", 1, 0.5)],
}


# ----------------------------------------------------------------------------- 3. slope of a line of best fit

GROUPED = [
    dict(
        desc="the average price, y, in dollars, of a movie ticket in a city for {n} years, where x is the number of "
        "years since 1970",
        x="Years since 1970",
        y="Average ticket price (dollars)",
        y0=0,
        ys=1,
        yn=12,
        per="year",
        yq="average ticket price",
        yu="dollars",
        slopes=[Fraction(1, 10), Fraction(1, 5), Fraction(1, 4)],
    ),
    dict(
        desc="the number of farms, y, in thousands, in a state for {n} years, where x is the number of years since "
        "1960",
        x="Years since 1960",
        y="Farms (thousands)",
        y0=0,
        ys=5,
        yn=12,
        per="year",
        yq="number of farms",
        yu="thousand",
        slopes=[Fraction(-1, 2), Fraction(-1, 4), Fraction(-3, 4)],
    ),
    dict(
        desc="the average age, y, in years, of first-time home buyers in a country for {n} years, where x is the "
        "number of years since 1980",
        x="Years since 1980",
        y="Average age (years)",
        y0=20,
        ys=1,
        yn=12,
        per="year",
        yq="average age",
        yu="years",
        slopes=[Fraction(1, 10), Fraction(1, 5)],
    ),
]


def fit_slope(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "fit_slope", level, fmt)
    item = retry(_fit_slope, rng, level, fmt, kind)
    item.variant = kind
    return item


def _slope_item(fam, level, stem, m, steps, mistakes, **kw) -> MathItem | None:
    """'Which is closest to the slope?': numeric choices that may be negative (the sign is part of the answer)."""
    seen, kept = {Fraction(m)}, []
    for v, why in mistakes:
        v = Fraction(v)
        if v in seen or v == 0 or not clean(abs(v)):
            continue
        seen.add(v)
        kept.append((v, why))
    if len(kept) < 3:
        return None
    item = _item(fam, level, "mcq", stem, m, steps, kept, decimals=True, skill=TWOVAR, **kw)
    item.positive_only = False
    return item


def _fit_slope(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3: the slope of a line of best fit. Easy: whether the relationship is positive or negative, or a slope
    where the sign rules out most choices. Medium: the slope from two points on the line when the axes have different
    scales, or the slope in words. Hard: the slope over a change of several units, a slope when the axis is marked
    every 10 years but x is in years, or a slope with no line drawn."""
    fam = "fit_slope"
    n = rng.randint(10, 14)
    if kind == "grouped":
        ctx = rng.choice(GROUPED)
        m = rng.choice(ctx["slopes"])
        xs, xn, ys, yn, y0 = Fraction(10), 5, Fraction(ctx["ys"]), ctx["yn"], Fraction(ctx["y0"])
        # the line passes through grid crossings at x = 0 and x = 40: rise = 40·m in y units
        rows = 40 * m / ys
        if rows.denominator != 1:
            return None
        start = rng.randint(2, yn - 2) if m > 0 else rng.randint(int(-rows) + 1, yn - 1)
        if not 1 <= start + rows <= yn - 1:
            return None
        b = y0 + start * ys
        g = Grid(
            dict(ctx, xg=(0, 10, 5), sign=1 if m > 0 else -1),
            Fraction(0),
            xs,
            xn,
            y0,
            ys,
            yn,
            rows / 4,
            Fraction(start),
        )
        assert g.m == m and g.b == b
        xs_data = sorted(rng.sample(range(2, 49), n))
        pts = fit_cloud(rng, xs_data, [b, m], ys * Fraction(9, 10), ys / 2)
        if pts is None or any(not y0 + ys / 4 <= y <= y0 + ys * (yn - Fraction(1, 4)) for _, y in pts):
            return None
        fig = xy_svg(ctx["x"], ctx["y"], 0, 10, xn, y0, ys, yn, points=pts, lines=[(m, b)])
        stem = (
            f"The scatterplot shows {ctx['desc'].format(n=n)}. A line of best fit is also shown. Which of the "
            f"following "
            "is closest to the slope of the line of best fit?"
        )
        steps = [
            f"The line passes through (0, {dec(b)}) and (40, {dec(b + 40 * m)}).",
            f"Slope = ({dec(b + 40 * m)} {MINUS} {dec(b)}) ÷ (40 {MINUS} 0) = {dec(40 * m)} ÷ 40 = {dec(m)} per year.",
        ]
        mistakes = [
            ((40 * m + ys) / 40, "this misreads one end of the line by a gridline"),
            ((40 * m - ys) / 40, "this misreads one end of the line by a gridline"),
            (10 * m, "this is the change for each gridline (10 years), not for each year"),
            (1 / m, "this divides the change in x by the change in y"),
            (-m, f"the line {'rises' if m > 0 else 'falls'}, so the slope is {'positive' if m > 0 else 'negative'}"),
            (m / 10, "this divides by 10 twice"),
        ]
        return _slope_item(fam, level, stem, m, steps, mistakes, figure=fig)
    units = ("Age (years)", "Elevation (thousands of feet)", "Advertising (thousands of dollars)", "Hours studied")
    ctx = rng.choice([c for c in SCATTER if c["x"] in units]) if kind == "several" else None
    g = _grid(rng, ctx, nice_inverse=kind in ("sign", "two_points", "noline"))
    if g is None:
        return None
    ctx = g.ctx
    got = _scatter(rng, g, n, noise=1.0)
    if got is None:
        return None
    pts, _ = got
    m, b = g.m, g.b
    up = m > 0
    cross = g.crossings()
    if kind == "assoc":
        fig = g.fig(pts, line=False)
        xp, yp = ctx["xp"], ctx["yp"]
        inc = f"As {xp} increases, {yp} tends to increase."
        dec_ = f"As {xp} increases, {yp} tends to decrease."
        same = f"As {xp} increases, {yp} tends to stay about the same."
        rev = f"As {yp} increases, {xp} tends to {'decrease' if up else 'increase'}."
        key = inc if up else dec_
        wrong = [
            (
                dec_ if up else inc,
                f"the points {'rise' if up else 'fall'} from left to right, so the relationship is "
                f"{'positive' if up else 'negative'}",
            ),
            (
                same,
                f"the points clearly {'rise' if up else 'fall'} from left to right, so y does not stay about the same",
            ),
            (
                rev,
                f"the relationship is {'positive' if up else 'negative'} both ways: as either quantity increases, "
                f"the other tends to {'increase' if up else 'decrease'}",
            ),
        ]
        stem = f"{_intro(g, n, line=False)} Which of the following best describes the relationship between x and y?"
        steps = [
            f"The points {'rise' if up else 'fall'} from left to right, so the association is "
            f"{'positive' if up else 'negative'}."
        ]
        return ttext(fam, level, stem, key, steps, wrong, figure=fig)
    if kind in ("sign", "two_points", "noline"):
        fig = g.fig(pts, line=kind != "noline", **({"label_every": (1, 2)} if kind == "two_points" else {}))
        if len(cross) < 2:
            return None
        c1, c2 = cross[0], cross[-1]
        if kind == "two_points":  # two crossings far apart whose one-gridline misreadings give clean slopes
            pairs = [
                (a, b)
                for a in cross
                for b in cross
                if b - a >= 4
                and all(
                    clean(abs((g.line(g.xr(b)) - g.line(g.xr(a)) + d) / (g.xr(b) - g.xr(a)))) for d in (g.ys, -g.ys)
                )
            ]
            if not pairs:
                return None
            c1, c2 = rng.choice(pairs)
        x1, x2 = g.xr(c1), g.xr(c2)
        y1, y2 = g.line(x1), g.line(x2)
        what = (
            "the slope of the line of best fit" if kind != "noline" else "the slope of a line of best fit for the data"
        )
        stem = f"{_intro(g, n, line=kind != 'noline')} Which of the following is closest to {what}?"
        steps = [
            f"The line passes through ({dec(x1)}, {dec(y1)}) and ({dec(x2)}, {dec(y2)})."
            if kind != "noline"
            else f"A line through the middle of the points passes close to ({dec(x1)}, {dec(y1)}) and ({dec(x2)}, "
            f"{dec(y2)}).",
            f"Slope = ({dec(y2)} {MINUS} {dec(y1)}) ÷ ({dec(x2)} {MINUS} {dec(x1)}) = {dec(y2 - y1)} ÷ "
            f"{dec(x2 - x1)} = "
            f"{dec(m)}.",
        ]
        sign_ = (
            -m,
            f"the line {'rises' if up else 'falls'} from left to right, so the slope is "
            f"{'positive' if up else 'negative'}",
        )
        flip = (1 / m, "this divides the change in x by the change in y")
        both = (-1 / m, "this has the wrong sign and divides the change in x by the change in y")
        if kind == "sign":  # the sign rules out two choices; size decides between the other two
            mistakes = [sign_, flip, both]
        elif kind == "two_points":  # close choices: one reading off by a gridline, or the scale misread
            dy, dx = y2 - y1, x2 - x1
            mistakes = [
                ((dy + g.ys) / dx, "this misreads one end of the line by a gridline"),
                ((dy - g.ys) / dx, "this misreads one end of the line by a gridline"),
                (dy / (dx - g.xs), "this misreads the run by a gridline"),
                (dy / (dx + g.xs), "this misreads the run by a gridline"),
                (g.M, "this counts grid squares instead of reading the scales on the axes"),
                (m * g.xs, f"this is the change for one gridline ({dec(g.xs)} units of x), not for 1 unit of x"),
                sign_,
                flip,
            ]
        else:
            mistakes = [sign_, flip, (g.M, "this counts grid squares instead of reading the scales on the axes")]
            if g.xs != 1:
                mistakes.append(
                    (m * g.xs, f"this is the change for one gridline ({dec(g.xs)} units of x), not for 1 unit of x")
                )
            mistakes.append(both)
        if g.xs == g.ys and kind == "noline":
            return None
        return _slope_item(fam, level, stem, m, steps, mistakes, figure=fig)
    if kind == "meaning":
        fig = g.fig(pts)
        stem = (
            f"{_intro(g, n)} The line of best fit has equation {lin(m, b)}. Which of the following is the best "
            "interpretation of the slope of the line of best fit in this context?"
        )
        verb, other = ("increases", "decreases") if up else ("decreases", "increases")
        am, yq, yu, per = dec(abs(m)), ctx["yq"], ctx["yu"], ctx["per"]
        if yu == "thousand dollars" and rng.random() < 0.6:  # say it in dollars: y is in thousands of dollars
            say = lambda v: f"${float(v) * 1000:,.0f}"  # noqa: E731
            key = f"For each additional {per}, the predicted {yq} {verb} by about {say(abs(m))}."
            wrong = [
                (
                    f"For each additional {per}, the predicted {yq} {verb} by about ${am}.",
                    "the y-values are in thousands of dollars, so a slope of " + am + " means " + say(abs(m)),
                ),
                (
                    f"For each additional {per}, the predicted {yq} {verb} by about {say(abs(m) * 10)}.",
                    "this moves the decimal point one place too far",
                ),
            ]
            if g.xs != 1:
                wrong.append(
                    (
                        f"For each additional {per}, the predicted {yq} {verb} by about {say(abs(m) * g.xs)}.",
                        f"this is the change for one gridline ({dec(g.xs)} units of x)",
                    )
                )
            wrong.append(
                (
                    f"For each additional {per}, the predicted {yq} {verb} by about {say(abs(b))}.",
                    f"{dec(b)} is the y-intercept, not the rate of change",
                )
            )
            wrong.append(
                (
                    f"For each additional {per}, the predicted {yq} {other} by about {say(abs(m))}.",
                    f"the slope is {'positive' if up else 'negative'}, so the predicted {yq} {verb}",
                )
            )
            steps = [
                f"The slope, {dec(m)}, is the predicted change in y for each increase of 1 in x.",
                f"y is in thousands of dollars, so {am} thousand dollars is {say(abs(m))}.",
            ]
            seen, uniq = {key}, []
            for t_, w_ in wrong:
                if t_ not in seen:
                    seen.add(t_)
                    uniq.append((t_, w_))
            return ttext(fam, level, stem, key, steps, uniq[:3], figure=fig)
        key = f"For each additional {per}, the predicted {yq} {verb} by about {am} {yu}."
        wrong = []
        if g.xs != 1:
            wrong.append(
                (
                    f"For each additional {per}, the predicted {yq} {verb} by about {dec(abs(m) * g.xs)} {yu}.",
                    f"this is the change for one gridline ({dec(g.xs)} units of x), not for 1 unit",
                )
            )
            wrong.append(
                (
                    f"For each additional {dec(g.xs)} {ctx['per_pl']}, the predicted {yq} {verb} by about {am} {yu}.",
                    f"the slope is the change for 1 unit of x, not for one gridline of {dec(g.xs)}",
                )
            )
        if abs(m) != 1 and abs(m).denominator == 1:
            wrong.append(
                (
                    f"For each additional {am} {ctx['per_pl']}, the predicted {yq} {verb} by about "
                    f"1 {yu[:-1] if yu.endswith('s') else yu}.",
                    f"this swaps the two changes: the slope means {am} {yu} for each 1 {per}",
                )
            )
        wrong.append(
            (
                f"For each additional {per}, the predicted {yq} {verb} by about {dec(abs(b))} {yu}.",
                f"{dec(b)} is the y-intercept, not the rate of change",
            )
        )
        wrong.append(
            (
                f"The predicted {yq} is about {am} {yu} when x is 0.",
                f"the value when x is 0 is the y-intercept, {dec(b)}; {am} is the rate of change",
            )
        )
        wrong.append(
            (
                f"For each additional {per}, the predicted {yq} {other} by about {am} {yu}.",
                f"the slope is {'positive' if up else 'negative'}, so the predicted {yq} {verb}",
            )
        )
        steps = [
            f"The slope, {dec(m)}, is the predicted change in y for each increase of 1 in x.",
            f"So for each additional {per}, the predicted {yq} {verb} by about {am} {yu}.",
        ]
        seen, uniq = {key}, []
        for t_, w_ in wrong:
            if t_ not in seen:
                seen.add(t_)
                uniq.append((t_, w_))
        return ttext(fam, level, stem, key, steps, uniq[:3], figure=fig)
    # kind == "several": the equation is given; the predicted change over a stretch, often in other units
    fig = g.fig(pts)
    am = abs(m)
    verb = "increase" if up else "decrease"
    head = f"{_intro(g, n)} The line of best fit has equation {lin(m, b)}. Based on this equation, "
    first = [f"The slope, {dec(m)}, is the change in y for each increase of 1 in x."]
    if ctx["x"] == "Age (years)":  # y in thousands of dollars, asked in dollars
        k = rng.choice([2, 3, 4])
        ans = am * k * 1000
        stem = head + f"what is the predicted {verb}, in dollars, in the price of a car for each additional {k} years?"
        steps = first + [f"For {k} years: {dec(am)} × {k} = {dec(am * k)} thousand dollars = {num(ans)} dollars."]
        mistakes = [
            (am * k, "this leaves the answer in thousands of dollars"),
            (am * 1000, f"this is the change for 1 year, not {k}"),
            (am * k * 100, "this multiplies by 100 instead of 1,000"),
            (am * (k + 1) * 1000, f"this uses {k + 1} years"),
        ]
    elif ctx["x"] == "Elevation (thousands of feet)":  # x in thousands of feet, asked per hundreds of feet
        ft = rng.choice([500, 1500, 2500])
        ans = am * F(ft, 1000)
        stem = head + (
            f"what is the predicted {verb}, in degrees Fahrenheit, in the average July temperature for each additional "
            f"{num(ft)} feet of elevation?"
        )
        steps = first + [
            f"x is in thousands of feet, so {num(ft)} feet is {dec(F(ft, 1000))} in x.",
            f"{dec(am)} × {dec(F(ft, 1000))} = {dec(ans)}.",
        ]
        mistakes = [
            (am * ft, "this treats x as feet; x is in thousands of feet"),
            (am, "this is the change for 1,000 feet"),
            (am * F(ft, 100), f"this uses {dec(F(ft, 100))} instead of {dec(F(ft, 1000))} for {num(ft)} feet"),
            (F(ft, 1000) / am, "this divides by the slope instead of multiplying"),
        ]
    elif ctx["x"] == "Advertising (thousands of dollars)":  # both in thousands of dollars, asked in dollars
        spend = rng.choice([500, 1500, 2500])
        ans = am * spend
        stem = head + (
            f"what is the predicted {verb}, in dollars, in the store's sales for each additional ${num(spend)} spent "
            "on advertising?"
        )
        steps = first + [
            f"${num(spend)} is {dec(F(spend, 1000))} thousand dollars, so sales change by {dec(am)} × "
            f"{dec(F(spend, 1000))} = {dec(am * F(spend, 1000))} thousand dollars = ${num(ans)}."
        ]
        mistakes = [
            (am * F(spend, 1000), "this leaves the answer in thousands of dollars"),
            (am * 1000, "this is the change for $1,000 spent, not $" + num(spend)),
            (am * spend * 10, "this moves the decimal point one place too far"),
            (am, "this is the slope itself"),
        ]
    elif ctx["x"] == "Hours studied":  # x in hours, asked per minutes
        mins = rng.choice([30, 90, 150])
        ans = am * F(mins, 60)
        stem = head + (
            f"what is the predicted {verb}, in points, in the test score for each additional {mins} minutes spent "
            "studying?"
        )
        steps = first + [
            f"x is in hours, so {mins} minutes is {dec(F(mins, 60))} hours.",
            f"{dec(am)} × {dec(F(mins, 60))} = {dec(ans)}.",
        ]
        mistakes = [
            (am * mins, "this treats x as minutes; x is in hours"),
            (am, "this is the change for 1 hour"),
            (am * F(mins, 100), f"this writes {mins} minutes as {dec(F(mins, 100))} hours"),
            (am * F(mins, 60) + am, "this adds one extra hour"),
        ]
    else:
        k = rng.choice([2, 3, 4, 5, 10])
        ans = am * k
        stem = (
            head + f"by how much is the {ctx['yq']}{ctx['yin']} predicted to {verb} for each additional {k} "
            f"{ctx['per_pl']}?"
        )
        steps = first + [f"For an increase of {k}: {dec(am)} × {k} = {dec(ans)}."]
        mistakes = [
            (am, f"this is the change for 1 unit of x, not for {k}"),
            (am + k, f"this adds {k} to the slope instead of multiplying"),
            (F(k) / am, "this divides by the slope instead of multiplying"),
            (abs(b), "this is the y-intercept, not a change"),
            (am * g.xs * k, f"this treats the slope as the change per gridline of {dec(g.xs)}"),
        ]
    return tnum(fam, level, fmt, stem, ans, steps, mistakes, figure=fig)


VARIANTS["fit_slope"] = {
    "easy": [("assoc", 1, 0.0), ("sign", 1, 0.0)],
    "medium": [("two_points", 1, 0.1), ("meaning", 1, 0.0)],
    "hard": [("several", 1.2, 0.6), ("grouped", 1, 0.0), ("noline", 0.8, 0.0)],
}


# ----------------------------------------------------------------------------- 4. choosing the best model

EXP_GROW = [
    dict(
        desc="the number of bacteria, y, in thousands, in a sample x hours after it was placed in a dish",
        x="Time (hours)",
        y="Bacteria (thousands)",
    ),
    dict(
        desc="the number of subscribers, y, in thousands, to a video channel x months after the channel started",
        x="Time (months)",
        y="Subscribers (thousands)",
    ),
    dict(
        desc="the number of downloads, y, in thousands, of a new app x weeks after it was released",
        x="Time (weeks)",
        y="Downloads (thousands)",
    ),
]
EXP_DECAY = [
    dict(
        desc="the amount of a medicine, y, in milligrams, in a patient's blood x hours after a dose",
        x="Time (hours)",
        y="Medicine (milligrams)",
    ),
    dict(
        desc="the value, y, in thousands of dollars, of a machine x years after it was bought",
        x="Time (years)",
        y="Value (thousands of dollars)",
    ),
    dict(
        desc="the temperature difference, y, in degrees Celsius, between a cup of tea and the room x minutes after the "
        "tea was poured",
        x="Time (minutes)",
        y="Temperature difference (°C)",
    ),
]
# base -> (how many x-steps the graph shows, starting values that keep every point on the grid)
GROW_BASES = {Fraction(2): (5, [2, 3, 4, 5]), Fraction(3, 2): (7, [2, 3, 4]), Fraction(5, 4): (10, [8, 10, 12])}
NEAR_BASE = {Fraction(1, 2): Fraction(7, 10), Fraction(4, 5): Fraction(9, 10), Fraction(3, 4): Fraction(9, 10)}
DECOY = {
    Fraction(2): Fraction(1, 2),
    Fraction(3, 2): Fraction(1, 2),
    Fraction(5, 4): Fraction(3, 4),
    Fraction(1, 2): Fraction(3, 2),
    Fraction(4, 5): Fraction(6, 5),
    Fraction(3, 4): Fraction(5, 4),
}  # wrong-way bases
DECAY_BASES = {
    Fraction(1, 2): (5, [40, 64, 80, 96]),
    Fraction(4, 5): (10, [50, 60, 80, 100]),
    Fraction(3, 4): (8, [40, 60, 80, 100]),
}


def best_model(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "best_model", level, fmt)
    item = retry(_best_model, rng, level, kind)
    item.variant = kind
    return item


def _exp_scatter(rng: random.Random, grow: bool):
    """Exponential data: y = a·bˣ with a little noise, on a real-world grid. Returns (ctx, a, b, points, figure)."""
    ctx = rng.choice(EXP_GROW if grow else EXP_DECAY)
    b = rng.choice(sorted(GROW_BASES if grow else DECAY_BASES))
    xn, starts = (GROW_BASES if grow else DECAY_BASES)[b]
    a = rng.choice(starts)
    top = max(a, a * b**xn)
    ys, yn = mm.nice_axis(Fraction(top) * Fraction(11, 10), 10)
    yn = int(yn / ys)
    pts = []
    for x in range(xn + 1):
        y = Fraction(a) * b**x + Fraction(rng.uniform(-0.05, 0.05) * float(top)).limit_denominator(100)
        y = max(ys / 2, round(y / (ys / 2)) * ys / 2)
        pts.append((Fraction(x), y))
    fig = xy_svg(ctx["x"], ctx["y"], 0, 1, xn, 0, ys, yn, points=pts)
    return ctx, a, b, pts, fig


def _ends(g: Grid, pts, m, b) -> str:
    """'at x = 2 it gives 72 and at x = 18 it gives 136, but the trend there is about 60 and 140'."""
    xl, xr = min(x for x, _ in pts), max(x for x, _ in pts)
    return (
        f"at x = {dec(xl)} this line gives {dec(m * xl + b)} and at x = {dec(xr)} it gives {dec(m * xr + b)}, but the "
        f"trend of the data there is about {dec(g.line(xl))} and {dec(g.line(xr))}"
    )


def _fits_best(pts, key, others, margin=Fraction(3, 2)) -> bool:
    """The key (m, b) fits the points clearly better (in squared error) than every other (m, b)."""
    err = lambda mb: sum((y - mb[0] * x - mb[1]) ** 2 for x, y in pts)  # noqa: E731
    return all(err(o) >= margin * err(key) for o in others)


def _exp_eq(a, b) -> str:
    return f"y = {dec(a)}({dec(b)})^x"


def _best_model(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Type 4: which model fits the data. Easy: linear choices where only one has the right signs for the slope and
    the y-intercept; an exponential growth model (base greater than 1, the right starting value); or the graph whose
    line has points on both sides. Medium: every choice has the same signs, so the slope and intercept must be
    estimated, and one choice swaps them. Hard: the x-axis does not start at 0, so the intercept comes from extending
    the line (an equation, or the value of the intercept); a quadratic model (which way it opens, where it crosses
    the y-axis); or exponential decay (a base between 0 and 1)."""
    fam = "best_model"
    stem_eq = "Which of the following equations best represents the line of best fit for the data?"
    if kind == "signs":
        m = rng.choice([1, Fraction(3, 2), 2, Fraction(1, 2), Fraction(3, 4)]) * rng.choice([1, -1])
        b = rng.choice([2, 3, 4, 5]) * rng.choice([1, -1])
        xs = sorted(rng.sample(range(0, 9), 8) + rng.sample(range(1, 8), 3))
        pts = fit_cloud(rng, xs, [b, m], Fraction(3, 2), Fraction(1, 2))
        if pts is None:
            return None
        lo, hi = min(y for _, y in pts), max(y for _, y in pts)
        if lo < -9.5 or hi > 9.5:
            return None
        fig = mm.graph_svg("x", "y", 1, 9, 1, 10, points=pts, x_lo=1, y_lo=10, plane=True, label_every=(2, 2))
        stem = f"The scatterplot shows {len(pts)} data points. {stem_eq}"
        key = lin(m, b)
        up = m > 0
        mistakes = [
            (
                lin(-m, b),
                f"the points {'rise' if up else 'fall'} from left to right, so the slope is "
                f"{'positive' if up else 'negative'}",
            ),
            (
                lin(m, -b),
                f"a line through the points crosses the y-axis {'above' if b > 0 else 'below'} 0, so the "
                f"y-intercept is {'positive' if b > 0 else 'negative'}",
            ),
            (lin(-m, -b), "both the slope and the y-intercept have the wrong sign"),
        ]
        steps = [
            f"The points {'rise' if up else 'fall'} from left to right, so the slope is "
            f"{'positive' if up else 'negative'}.",
            f"A line through the points crosses the y-axis {'above' if b > 0 else 'below'} the x-axis, so the "
            f"y-intercept is {'positive' if b > 0 else 'negative'}.",
            f"Only {key} has both signs right.",
        ]
        return ttext(fam, level, stem, key, steps, mistakes, figure=fig)
    if kind in ("exp_growth", "decay"):
        ctx, a, b, pts, fig = _exp_scatter(rng, kind == "exp_growth")
        grow = b > 1
        stem = (
            f"The scatterplot shows {ctx['desc']}. Which of the following equations is the most appropriate model for "
            "the data?"
        )
        key = _exp_eq(a, b)
        if kind == "decay":  # close choices: another decay base, another starting value
            nb = NEAR_BASE[b]
            na = a + rng.choice([-1, 1]) * (a // 4 if a >= 40 else 10)
            mistakes = [
                (
                    _exp_eq(a, nb),
                    f"this base is {'smaller' if nb < b else 'larger'}: each step multiplies by {dec(nb)}, "
                    f"so the values would fall {'faster' if nb < b else 'more slowly'} than the data do",
                ),
                (_exp_eq(na, b), f"this starts at {dec(na)}, but the data start near {dec(a)} at x = 0"),
                (_exp_eq(a, DECOY[b]), "a base greater than 1 gives growth, but the data decrease"),
                (_exp_eq(na, nb), "both the starting value and the base are off"),
            ]
            pts_err = lambda a_, b_: sum((y - a_ * b_**x) ** 2 for x, y in pts)  # noqa: E731
            if any(pts_err(*ab) < Fraction(3, 2) * pts_err(a, b) for ab in ((a, nb), (na, b), (na, nb))):
                return None
            steps = [
                f"At x = 0 the data are near {dec(a)}, so the starting value is about {dec(a)}.",
                f"Each step of 1 in x multiplies y by about {dec(b)} (for example, {dec(a)} × {dec(b)} = {dec(a * b)} "
                "near x = 1), so the base is between 0 and 1: decay.",
                f"So the model is {key}.",
            ]
            return ttext(fam, level, stem, key, steps, mistakes[:3], figure=fig)
        flip = (
            f"a base {'less' if grow else 'greater'} than 1 gives {'decay' if grow else 'growth'}, but the data "
            f"{'increase' if grow else 'decrease'}"
        )
        mistakes = [
            (_exp_eq(a, DECOY[b]), flip),
            (_exp_eq(b, a), "this swaps the starting value and the base"),
            (_exp_eq(a * b, b), f"this starts at {dec(a * b)}, the value near x = 1, not the value at x = 0"),
            (
                f"y = {dec(a)} + {dec(a * (b - 1))}x" if grow else f"y = {dec(a)} {MINUS} {dec(a * (1 - b))}x",
                f"this is a linear model, but the data {'rise by more' if grow else 'drop by less'} each step: they "
                f"curve",
            ),
        ]
        steps = [
            f"At x = 0 the data are near {dec(a)}, so the starting value is about {dec(a)}.",
            f"Each step of 1 in x multiplies y by about {dec(b)} "
            f"({'growth: a base greater than 1' if grow else 'decay: a base between 0 and 1'}).",
            f"So the model is {key}.",
        ]
        return ttext(fam, level, stem, key, steps, mistakes, figure=fig)
    if kind == "graph_fit":
        m = rng.choice([Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), 1]) * rng.choice([1, -1])
        b = Fraction(5) - m * 5
        xs = sorted(rng.sample(range(1, 10), 7) + rng.sample(range(1, 10), 4))
        pts = fit_cloud(rng, xs, [b, m], Fraction(3, 2), Fraction(1, 2))
        if pts is None or any(not 0.4 <= y <= 9.6 for _, y in pts):
            return None
        below = min(y - m * x for x, y in pts) - 1  # every point above this line
        panels_ = {
            "key": (m, b),
            "under": (m, below),
            "flip": (-m, Fraction(5) + m * 5),
            "steep": (m * 3, Fraction(5) - m * 3 * 5),
        }
        whys = {
            "under": "every point is above this line; a line of best fit has points on both sides",
            "flip": f"this line {'falls' if m > 0 else 'rises'}, but the data {'rise' if m > 0 else 'fall'}",
            "steep": "this line is much steeper than the data, so most points on one side of the graph are above it "
            "and "
            "most on the other side are below it",
        }
        order = ["key", "under", "flip", "steep"]
        rng.shuffle(order)

        def draw(mb):
            return xy_svg("x", "y", 0, 1, 10, 0, 1, 10, points=pts, lines=[mb], small=True)

        fig = panels([draw(panels_[o]) for o in order])
        letters, key = _graph_letters(order)
        mistakes = [(letters[i], whys[o]) for i, o in enumerate(order) if o != "key"]
        stem = (
            "Each graph shows the same scatterplot with a different line. Which graph shows the line that best fits "
            "the data?"
        )
        steps = [
            "A line of best fit follows the direction of the data and has about as many points above it as "
            "below it, spread along its whole length.",
            f"Only {key} does both.",
        ]
        return ttext(fam, level, stem, key, steps, mistakes, figure=fig, fixed_choices=letters)
    if kind in ("estimate", "large", "const"):
        if kind == "estimate":
            ctx = rng.choice([c for c in SCATTER if c["xg"][0] == 0])
        else:
            ctx = rng.choice([c for c in SCATTER if c["xg"][0] != 0])
        g = _grid(rng, ctx)
        if g is None or kind == "large" and g.y0 == 0 and any(o[0] for o in ctx["yg"]) and rng.random() < 0.7:
            return None
        n = rng.randint(10, 14)
        got = _scatter(rng, g, n, noise=1.0)
        if got is None:
            return None
        pts, _ = got
        m, b = g.m, g.b
        if kind == "estimate":  # four close equations with the same signs: estimate both numbers
            fig = g.fig(pts, line=False)
            span = g.xs * g.xn
            dm = rnd(2 * g.ys / span, 2) or Fraction(1, 100)
            if dm >= abs(m):
                dm = abs(m) / 2
            sg = 1 if m > 0 else -1
            db = 2 * g.ys
            cands = [
                ((m + sg * dm, b), "this slope is too steep: " + "{e}"),
                ((m, b - db), "this y-intercept is too low: " + "{e}"),
                ((m, b + db), "this y-intercept is too high: " + "{e}"),
                ((m + 2 * sg * dm, b - 3 * g.ys), "this line is too steep and starts too low: " + "{e}"),
                ((m - sg * dm, b + db), "this line is too flat and starts too high: " + "{e}"),
            ]
            cands = [(mb, w.format(e=_ends(g, pts, *mb))) for mb, w in cands if (mb[0] * 100).denominator == 1]
            rng.shuffle(cands)
            pick3 = cands[:3]
            if len(pick3) < 3 or not _fits_best(pts, (m, b), [mb for mb, _ in pick3]):
                return None
            stem = f"{_intro(g, n, line=False)} {stem_eq}"
            x2 = g.xr(g.xn)
            steps = [
                f"At x = 0, the trend of the data is near {dec(b)}, so the y-intercept is about {dec(b)}.",
                f"From x = 0 to x = {dec(x2)}, the trend goes from about {dec(b)} to about {dec(g.line(x2))}, so the "
                f"slope is about ({dec(g.line(x2))} {MINUS} {dec(b)}) ÷ {dec(x2)} = {dec(m)}.",
                f"So the line is about {lin(m, b)}; check the other choices against the ends of the data.",
            ]
            return ttext(fam, level, stem, lin(m, b), steps, [(lin(*mb), w) for mb, w in pick3], figure=fig)
        fig = g.fig(pts)
        y_left = g.line(g.x0)
        if kind == "const":
            stem = (
                f"{_intro(g, n)} An equation of the line of best fit is y = mx + b, where m and b are constants. Which "
                "of the following is closest to the value of b?"
            )
            steps = [
                f"The line passes through ({dec(g.x0)}, {dec(y_left)}) and ({dec(g.xr(g.xn))}, "
                f"{dec(g.line(g.xr(g.xn)))}"
                f"), so its slope is {dec(m)}.",
                f"b is the value of y at x = 0, which is off the graph: {dec(y_left)} {MINUS} {dec(m)} × {dec(g.x0)} = "
                f"{dec(b)}.",
            ]
            mistakes = [
                (y_left, f"this is the value where the line meets the vertical axis, at x = {dec(g.x0)}, not at x = 0"),
                (m, "this is the slope, m"),
                (y_left + m * g.x0, f"this adds {dec(m)} × {dec(g.x0)} instead of subtracting it"),
                (-b, "this has the wrong sign"),
            ]
            return _slope_item(fam, level, stem, b, steps, mistakes, figure=fig)
        stem = f"{_intro(g, n)} {stem_eq}"
        sg = 1 if m > 0 else -1
        steeps = [m + sg * abs(m) / k for k in (5, 4, 2, 10)]
        steeps = [v for v in steeps if (v * 100).denominator == 1 and ((y_left - v * g.x0) * 10).denominator == 1]
        if not steeps:
            return None
        steep = steeps[0]
        cands = [
            (
                (m, y_left),
                f"this uses {dec(y_left)}, where the line meets the vertical axis at x = {dec(g.x0)}, as the "
                "y-intercept; the y-intercept is the value at x = 0",
            ),
            (
                (steep, y_left - steep * g.x0),
                f"this line starts at the same point on the left, ({dec(g.x0)}, "
                f"{dec(y_left)}), but it is too steep: {_ends(g, pts, steep, y_left - steep * g.x0)}",
            ),
            ((m * g.xs, b), f"this slope is the change for one gridline ({dec(g.xs)} units of x), not for 1 unit"),
            ((steep, y_left), "this is too steep and uses the value at the left edge as the y-intercept"),
            (
                (-m, b),
                f"the line {'rises' if m > 0 else 'falls'}, so the slope is {'positive' if m > 0 else 'negative'}",
            ),
        ]
        cands = [(mb, w) for mb, w in cands if (mb[0] * 100).denominator == 1 and (mb[1] * 100).denominator == 1]
        pick3 = [cands[0]] + rng.sample(cands[1:4], 2)
        steps = [
            f"The line passes through ({dec(g.x0)}, {dec(y_left)}) and ({dec(g.xr(g.xn))}, {dec(g.line(g.xr(g.xn)))}), "
            f"so its slope is ({dec(g.line(g.xr(g.xn)))} {MINUS} {dec(y_left)}) ÷ ({dec(g.xr(g.xn))} {MINUS} "
            f"{dec(g.x0)}) = {dec(m)}.",
            f"The x-axis starts at {dec(g.x0)}, not 0, so extend the line back to x = 0: {dec(y_left)} {MINUS} "
            f"({dec(m)})({dec(g.x0)}) = {dec(b)}.",
            f"So the line is {lin(m, b)}.",
        ]
        return ttext(fam, level, stem, lin(m, b), steps, [(lin(*mb), w) for mb, w in pick3], figure=fig)
    # kind == "quad": a parabola-shaped scatter; which way it opens and where it crosses the y-axis
    import meza_advmath

    a = rng.choice([1, -1])
    h = rng.choice([2, 3, 4]) * rng.choice([1, -1]) if rng.random() < 0.3 else rng.choice([2, 3, 4])
    k = rng.randint(4, 8) * (1 if a < 0 else -1)
    bq, c = -2 * a * h, a * h * h + k
    if c == 0 or abs(c) > 9:
        return None
    xs = [x for x in range(h - 4, h + 5) if -4 <= x <= 8]
    pts = []
    for x in xs:
        y = a * (x - h) ** 2 + k
        if not -9 <= y <= 9:
            continue
        pts.append((Fraction(x), Fraction(round((y + rng.uniform(-0.8, 0.8)) * 2), 2)))
    if len(pts) < 6:
        return None
    fig = mm.graph_svg("x", "y", 1, 9, 1, 10, points=pts, x_lo=5, y_lo=10, plane=True, label_every=(2, 2))
    stem = (
        f"The scatterplot shows {len(pts)} data points. Which of the following equations is the most appropriate "
        "model for the data?"
    )
    q = lambda a_, b_, c_: "y = " + meza_advmath.poly([a_, b_, c_])  # noqa: E731
    key = q(a, bq, c)
    mistakes = [
        (
            q(-a, bq, c),
            f"a {'positive' if a < 0 else 'negative'} x² coefficient opens {'up' if a < 0 else 'down'}, but the data "
            f"{'rise and then fall' if a < 0 else 'fall and then rise'}",
        ),
        (
            q(a, -bq, c),
            f"this parabola turns at x = {num(-h)}, on the other side of the y-axis; the data turn near x = {num(h)}",
        ),
        (q(a, bq, -c), f"this crosses the y-axis at {num(-c)}, but the data cross it near {num(c)}"),
    ]
    steps = [
        f"The data {'rise and then fall' if a < 0 else 'fall and then rise'}, so the parabola opens "
        f"{'down' if a < 0 else 'up'}: the x² coefficient is {'negative' if a < 0 else 'positive'}.",
        f"The data turn near x = {num(h)}. The turning point of y = ax² + bx + c is at x = −b ÷ (2a), so b must have "
        f"{'the same sign as' if (bq > 0) == (a > 0) else 'the opposite sign from'} a: b = {num(bq)} gives "
        f"x = {num(h)}.",
        f"The data cross the y-axis near y = {num(c)}, so the constant term is {'positive' if c > 0 else 'negative'}.",
        f"Only {key} has all three.",
    ]
    return ttext(fam, level, stem, key, steps, mistakes, figure=fig)


VARIANTS["best_model"] = {
    "easy": [("signs", 1, 0.0), ("exp_growth", 1, 0.0), ("graph_fit", 1, 0.0)],
    "medium": [("estimate", 1, 0.0)],
    "hard": [("large", 1, 0.0), ("const", 0.6, 0.0), ("quad", 1, 0.0), ("decay", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 5. linear vs. exponential

FUNC_TYPES = ["Decreasing exponential", "Decreasing linear", "Increasing exponential", "Increasing linear"]

FIXED_STORIES = [
    (
        "A tank holds {N} gallons of water. Each hour, {k} gallons are drained from the tank.",
        "the amount of water in the tank",
        -1,
        (400, 900),
        (10, 40),
    ),
    (
        "Maya has ${N} in a savings account. Each month, she deposits ${k} into the account and makes no withdrawals.",
        "the amount of money in Maya's account",
        1,
        (200, 900),
        (25, 80),
    ),
    (
        "A candle is {N} centimeters tall. As it burns, its height decreases by {k} centimeters each hour.",
        "the height of the candle",
        -1,
        (20, 40),
        (2, 4),
    ),
    ("A tree is {N} feet tall and grows {k} feet taller each year.", "the height of the tree", 1, (8, 30), (2, 3)),
]
PCT_STORIES = [
    ("The population of a town is {N} and increases by {p}% each year.", "the population of the town", 1),
    ("A car is worth ${N}. Its value decreases by {p}% each year.", "the value of the car", -1),
    (
        "An account has ${N} and earns {p}% interest each year, added to the account at the end of the year.",
        "the amount of money in the account",
        1,
    ),
    ("A lake has {N} fish, and the number of fish decreases by {p}% each year.", "the number of fish in the lake", -1),
]
PCT_FIXED_STORIES = [
    (
        "Each day, a worker earns a bonus equal to {p}% of a fixed amount of ${N}. The worker has earned no bonuses "
        "before the first day.",
        "the total amount of bonus money the worker has earned",
        1,
    ),
    (
        "A library charges a late fee each day a book is overdue. The fee is {p}% of the book's original price of "
        "${N}.",
        "the total late fee owed for the book",
        1,
    ),
    (
        "A forest has {N} trees. Each year, a number of trees equal to {p}% of the original {N} trees is cut down, and "
        "no new trees are planted.",
        "the number of trees in the forest",
        -1,
    ),
]
PCT_OF_X = [
    (
        "The function f gives the sales tax, in dollars, on an item that costs x dollars. The sales tax is {p}% of the "
        "cost of the item.",
        1,
    ),
    (
        "A salesperson earns a commission of {p}% of the value of each sale. The function f gives the commission, in "
        "dollars, on a sale of x dollars.",
        1,
    ),
    (
        "A store discounts every item by {p}%. The function f gives the sale price, in dollars, of an item whose "
        "original price is x dollars.",
        1,
    ),
]


def lin_vs_exp(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "lin_vs_exp", level, fmt)
    item = retry(_lin_vs_exp, rng, level, kind)
    item.variant = kind
    return item


def _type_reasons(key: str) -> dict[str, str]:
    """Why each of the other three model types is wrong, given the right one."""
    up, exp_ = key.startswith("Increasing"), key.endswith("exponential")
    out = {}
    for t in FUNC_TYPES:
        if t == key:
            continue
        bad = []
        if t.startswith("Increasing") != up:
            bad.append(
                f"the quantity {'increases' if up else 'decreases'}, so the model is "
                f"{'increasing' if up else 'decreasing'}"
            )
        if t.endswith("exponential") != exp_:
            bad.append(
                "it changes by the same percent each step (a constant factor), so it is exponential"
                if exp_
                else "it changes by the same amount each step, so it is linear"
            )
        out[t] = "; ".join(bad)
    return out


def _table_md(xs, ys) -> str:
    return "\n".join(["| x | y |", "|---|---|"] + [f"| {num(x)} | {num(y)} |" for x, y in zip(xs, ys, strict=True)])


def _lin_vs_exp(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Type 5: linear or exponential. Easy: a graph that is clearly a line or clearly a curve, or a story where a
    fixed amount is added or taken away each period. Medium: the table that is not linear, a story with a percent
    change each period (exponential), or a percent of a FIXED amount each period (still linear). Hard: a function
    that is a percent of x (linear), comparing percent growth with fixed growth over time, or the first x at which an
    exponential function passes a linear one."""
    fam = "lin_vs_exp"
    if kind in ("graph", "story_fixed", "story_pct", "pct_fixed", "pct_x"):
        if kind == "graph":
            up, exp_ = rng.random() < 0.5, rng.random() < 0.5
            if exp_:
                b = rng.choice([Fraction(3, 2), Fraction(2)]) if up else rng.choice([Fraction(1, 2), Fraction(2, 3)])
                a = 1 if up else 9
                f = lambda x, a=a, b=b: float(a) * float(b) ** x  # noqa: E731
            else:
                m = rng.choice([Fraction(1), Fraction(3, 4), Fraction(1, 2)]) * (1 if up else -1)
                a = 1 if up else 9
                f = lambda x, a=a, m=m: float(a) + float(m) * x  # noqa: E731
            pts = [(Fraction(x), Fraction(f(x)).limit_denominator(1000)) for x in range(0, 9) if 0.2 <= f(x) <= 9.8]
            fig = xy_svg("x", "y", 0, 1, 10, 0, 1, 10, points=pts, curves=[f])
            key = f"{'Increasing' if up else 'Decreasing'} {'exponential' if exp_ else 'linear'}"
            stem = (
                "The graph models the relationship between x and y. Which of the following best describes this "
                "relationship?"
            )
            steps = [
                f"The graph {'rises' if up else 'falls'} from left to right, so the relationship is "
                f"{'increasing' if up else 'decreasing'}.",
                "It curves: equal steps in x change y by different amounts, so it is exponential."
                if exp_
                else "It is a straight line: equal steps in x change y by the same amount, so it is linear.",
            ]
        else:
            if kind == "story_fixed":
                text, what, s, nr, kr = rng.choice(FIXED_STORIES)
                story = text.format(
                    N=num(rng.randint(*nr) // 5 * 5 if nr[1] > 100 else rng.randint(*nr)),
                    k=num(rng.randint(*kr) // 5 * 5 if kr[1] > 10 else rng.randint(*kr)),
                )
                key = f"{'Increasing' if s > 0 else 'Decreasing'} linear"
                steps = [
                    f"The same amount is {'added' if s > 0 else 'taken away'} each period, so the change is "
                    f"constant: the relationship is linear and {'increasing' if s > 0 else 'decreasing'}."
                ]
            elif kind == "story_pct":
                text, what, s = rng.choice(PCT_STORIES)
                story = text.format(
                    N=num(rng.choice([2000, 5000, 12000, 18000, 25000])), p=rng.choice([3, 4, 5, 8, 12, 15])
                )
                key = f"{'Increasing' if s > 0 else 'Decreasing'} exponential"
                steps = [
                    f"The quantity changes by the same percent each year, so each year it is multiplied by the same "
                    f"factor ({'more than 1' if s > 0 else 'less than 1'}): the relationship is exponential and "
                    f"{'increasing' if s > 0 else 'decreasing'}."
                ]
            elif kind == "pct_fixed":
                text, what, s = rng.choice(PCT_FIXED_STORIES)
                story = text.format(
                    N=num(rng.choice([40, 50, 80, 120, 200]) if s > 0 else rng.choice([5000, 8000, 10000])),
                    p=rng.choice([2, 5, 10, 20, 30]),
                )
                key = f"{'Increasing' if s > 0 else 'Decreasing'} linear"
                steps = [
                    f"The percent is always taken of the same fixed amount, so the same number is "
                    f"{'added' if s > 0 else 'taken away'} each period: the relationship is linear, not exponential."
                ]
            else:
                text, s = rng.choice(PCT_OF_X)
                story = text.format(p=rng.choice([5, 6, 8, 15, 20, 25]))
                what = "f"
                key = "Increasing linear"
                steps = [
                    "f(x) is a fixed percent of x, so f(x) = (a constant) × x: each increase of 1 in x adds the "
                    "same amount to f(x). That is an increasing linear function, not an exponential one."
                ]
            fig = ""
            if kind == "pct_x":
                stem = f"{story} Which of the following best describes the function f?"
            else:
                stem = f"{story} Which of the following best describes how {what} changes over time?"
        why = _type_reasons(key)
        if kind in ("pct_fixed", "pct_x"):
            trap = key.replace("linear", "exponential")
            why[trap] = (
                "the percent is of a fixed amount, so the same amount is added each time; this is linear"
                if kind == "pct_fixed"
                else "a percent of x is a constant times x, which is linear"
            )
        return ttext(
            fam,
            level,
            stem,
            key,
            steps,
            [(t, why[t]) for t in FUNC_TYPES if t != key],
            fixed_choices=FUNC_TYPES,
            figure=fig,
        )
    if kind == "table":  # the non-linear table looks almost linear; two linear ones look uneven
        xs = [0, 1, 2, 3]
        if rng.random() < 0.5:  # y-changes that grow slowly: 3, 5, 7
            y0_, d0 = rng.randint(2, 9), rng.choice([2, 3, 4])
            ys = [y0_ + d0 * x + x * (x - 1) for x in xs]
            kx = xs
            why = (
                f"In the correct table, y changes by {listed_and([ys[i + 1] - ys[i] for i in range(3)])} as x "
                "increases by 1 each time: the changes are not the same, so it is not linear."
            )
        else:  # equal y-changes, but the x-values are not equally spaced
            kx = [0, 1, 2, 4]
            y0_, d0 = rng.randint(2, 9), rng.choice([3, 4, 5, 6])
            ys = [y0_ + d0 * i for i in range(4)]
            why = (
                f"In the correct table, y changes by {d0} each time, but x changes by 1, 1, and 2: the rate is "
                f"{d0}, {d0}, and {dec(F(d0, 2))} per unit of x, so it is not linear."
            )
        key_t = _table_md(kx, ys)
        m2, b2 = rng.choice([-5, -6, -9, -11]), rng.choice([40, 50, 60])
        m3, b3 = rng.choice([2, 3, 4]), rng.choice([1, 2, 5])
        m4, b4 = rng.choice([3, 5, 7]), rng.choice([1, 4, 10])
        xu = [0, 1, 3, 4]  # uneven x-steps: the y-steps look uneven too, but the rate is constant
        x2 = [2, 4, 6, 8]
        wrong = [
            (
                _table_md(xu, [b3 + m3 * x for x in xu]),
                f"the y-values change by {m3}, {2 * m3}, and {m3}, but x changes by 1, 2, and 1: y always changes by "
                f"{m3} for each 1 in x, so this is linear",
            ),
            (
                _table_md(xs, [b2 + m2 * x for x in xs]),
                f"the y-values decrease by {-m2} each time x increases by 1; a decreasing relationship can still be "
                "linear",
            ),
            (
                _table_md(x2, [b4 + m4 * x for x in x2]),
                f"the x-values go up by 2 each time and the y-values go up by {2 * m4} each time: {m4} for each 1 in "
                "x, so this is linear",
            ),
        ]
        stem = "Which of the following tables shows a relationship between x and y that is NOT linear?"
        steps = ["A relationship is linear when y changes by the same amount for each increase of 1 in x.", why]
        return ttext(fam, level, stem, key_t, steps, wrong)
    if kind == "compare":
        PA = rng.choice([1000, 2000, 4000, 5000])
        p = rng.choice([2, 3, 4, 5])
        first = PA * p // 100
        case1 = rng.random() < 0.5
        d = first - rng.choice([1, 2, 3, 5]) if case1 else first + rng.choice([1, 2, 3, 5])
        PB = rng.choice([PA, PA + 500, PA - 500])
        if d <= 0 or PB <= 0:
            return None
        stem = (
            f"The population of town A was {num(PA)} in 2020 and increases by {p}% each year. The population of town B "
            f"was {num(PB)} in 2020 and increases by {num(d)} people each year. Which of the following statements "
            "best compares the yearly increases in the two populations after 2020?"
        )
        always = "Each year, town A's population increases by more people than town B's population does."
        later = (
            "At first, town B's population increases by more people each year, but eventually town A's yearly "
            "increase is greater."
        )
        key = always if case1 else later
        steps = [
            f"Town B always adds {num(d)} people a year. Town A adds {p}% of its current population: {num(first)} "
            f"people the first year, and more every year after that, because the population it takes {p}% of keeps "
            "growing.",
            "So town A adds more than town B every year."
            if case1
            else f"So town B adds more at first ({num(d)} > {num(first)}), but town A's yearly increase keeps "
            f"growing and "
            "eventually passes it.",
        ]
        wrong = [
            (
                "Each year, both populations increase by the same number of people.",
                f"town A's yearly increase changes (it starts at {num(first)} and grows), while town B's stays "
                f"{num(d)}",
            ),
            (
                "Each year, town B's population increases by more people than town A's population does.",
                "town A's yearly increase keeps growing, so it eventually passes town B's"
                if not case1
                else f"town A adds {num(first)} the first year, already more than {num(d)}",
            ),
            (
                f"Town A's population increases by {num(first)} people every year.",
                f"{p}% of a growing population is a growing number; {num(first)} is only the first year's increase",
            ),
            (
                later if case1 else always,
                f"town A adds {num(first)} people in the first year, already more than town B's {num(d)}"
                if case1
                else f"in the first year, town A adds only {num(first)}, fewer than town B's {num(d)}",
            ),
        ]
        return ttext(fam, level, stem, key, steps, wrong)
    # kind == "cross": the least whole number x for which an exponential function passes a linear one
    P, d = rng.choice([100, 150, 200, 250, 300, 500]), rng.choice([20, 25, 30, 35, 40, 50])
    a = rng.choice([10, 16, 20, 25, 32, 40, 50, 64])
    b = rng.choice([Fraction(3, 2), Fraction(6, 5), Fraction(2), Fraction(5, 4), Fraction(11, 10)])
    f = lambda x: P + d * x  # noqa: E731
    g = lambda x: a * b**x  # noqa: E731
    if g(0) >= f(0):
        return None
    k = next((x for x in range(1, 40) if g(x) > f(x)), None)
    if (
        k is None or not 4 <= k <= 12 or f(k - 1) - g(k - 1) > f(k - 1) / 6
    ):  # close at the step before: no rough guessing
        return None
    j = next(x for x in range(1, 60) if g(x) - g(x - 1) > d)  # where g's yearly increase first passes d
    s = next(x for x in range(0, 60) if g(x) > P)  # where g passes f's starting value
    stem = (
        f"The functions f and g are defined by f(x) = {num(P)} + {num(d)}x and g(x) = {num(a)}({dec(b)})^x. What is "
        "the least integer value of x for which g(x) is greater than f(x)?"
    )
    steps = [
        f"g starts below f: g(0) = {num(a)} and f(0) = {num(P)}. Because g is exponential, it eventually passes f.",
        f"x = {k - 1}: g({k - 1}) {eq(g(k - 1))} and f({k - 1}) = {num(f(k - 1))}, so g is still smaller.",
        f"x = {k}: g({k}) {eq(g(k))} and f({k}) = {num(f(k))}, so g is greater for the first time.",
    ]
    mistakes = [
        (k - 1, f"at x = {k - 1}, g(x) is still less than f(x)"),
        (j, f"this is where g's increase from one x to the next first passes {num(d)}, not where g(x) passes f(x)"),
        (s, f"this is where g(x) first passes {num(P)}, f's starting value, not f(x)"),
        (k + 1, f"at x = {k}, g(x) is already greater than f(x)"),
    ]
    mistakes = [(v, w) for v, w in mistakes if v != k]
    return tnum(fam, level, "mcq", stem, k, steps, mistakes)


VARIANTS["lin_vs_exp"] = {
    "easy": [("graph", 1.5, 0.0), ("story_fixed", 1, 0.0)],
    "medium": [("table", 1, 0.0), ("story_pct", 1, 0.0), ("pct_fixed", 1, 0.0)],
    "hard": [("pct_x", 0.8, 0.0), ("compare", 1, 0.0), ("cross", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 6. changes to the data and the model

LINE_STATES = {
    "same": "The line of best fit stays the same.",
    "up": "The line of best fit moves up, and its slope stays the same.",
    "down": "The line of best fit moves down, and its slope stays the same.",
    "steeper": "The line of best fit keeps the same y-intercept, and its slope increases.",
}


def model_change(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "model_change", level, fmt)
    item = retry(_model_change, rng, level, kind)
    item.variant = kind
    return item


def _model_change(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Type 6: how adding, removing, or rescaling data changes the line of best fit (every answer is computed: the
    least-squares line of the new data). Easy: a point added exactly on the line (the line does not change), or a
    point far above or below the line at the mean x-value (the line moves up or down without tilting). Medium: every
    y-value multiplied by a number (slope and intercept both multiplied). Hard: a point far from the trend added at
    one end, or an outlier removed: which statements about the new slope and y-intercept must be true (I / II), or
    which equation could be the new line."""
    fam = "model_change"
    g = _grid(rng, rng.choice([c for c in SCATTER if c["xg"][0] == 0]))
    if g is None:
        return None
    n = rng.randint(10, 13)
    m, b = g.m, g.b
    eq0 = lin(m, b)
    if kind in ("on_line", "above"):
        got = _scatter(rng, g, n, noise=1.0)
        if got is None:
            return None
        pts, _ = got
        xbar = sum(x for x, _ in pts) / n
        if kind == "on_line":
            c = rng.choice(g.crossings() or [0])
            if not g.crossings():
                return None
            new = (g.xr(c), g.line(g.xr(c)))
            truth = "same"
            how = "This point lies exactly on the line of best fit."
        else:
            if ((xbar - g.x0) / g.xs).denominator != 1:
                return None
            up = rng.random() < 0.5
            r = g.row((xbar - g.x0) / g.xs)
            off = rng.choice([4, 5]) * (1 if up else -1)
            if not 0 <= r + off <= g.yn:
                return None
            new = (xbar, g.yr(math.floor(r) + off) if up else g.yr(math.ceil(r) + off))
            truth = "up" if up else "down"
            how = f"This point is far {'above' if up else 'below'} the line of best fit."
        m2, b2 = ls_fit(pts + [new])[1], ls_fit(pts + [new])[0]
        if truth == "same":
            assert (m2, b2) == (m, b)
        else:
            assert m2 == m and (b2 > b) == (truth == "up")
        fig = g.fig(pts)
        stem = (
            f"{_intro(g, n)} The line of best fit has equation {eq0}. A new data point, ({dec(new[0])}, "
            f"{dec(new[1])}), "
            f"is added to the data. {how} Which of the following statements about the line of best fit for the new "
            "data is true?"
        )
        if truth == "same":
            steps = [
                "The new point is exactly on the line, so the line already passes through it; adding it does "
                "not pull the line in any direction. The line of best fit stays the same."
            ]
        else:
            steps = [
                f"The new point's x-value, {dec(xbar)}, is the mean of the x-values, the middle of the data.",
                f"A point far {'above' if truth == 'up' else 'below'} the line at the middle pulls the whole line "
                f"{truth} without tilting it: the slope stays the same and the line moves {truth}.",
            ]
        whys = {
            "same": "the new point is not on the line, so the line moves toward it" if truth != "same" else "",
            "up": "the new point is below the line, so it pulls the line down"
            if truth == "down"
            else "the new point is on the line, so it does not move the line",
            "down": "the new point is above the line, so it pulls the line up"
            if truth == "up"
            else "the new point is on the line, so it does not move the line",
            "steeper": "the new point is at the middle of the x-values, so it shifts the line without tilting it"
            if truth != "same"
            else "the new point is on the line, so the slope does not change",
        }
        return ttext(
            fam,
            level,
            stem,
            LINE_STATES[truth],
            steps,
            [(LINE_STATES[k], whys[k]) for k in LINE_STATES if k != truth],
            figure=fig,
        )
    if kind == "scale":  # two changes at once: multiply every y-value, then add a number
        got = _scatter(rng, g, n, noise=1.0)
        if got is None:
            return None
        pts, _ = got
        k = rng.choice([2, 3, 4, 10])
        add = rng.choice([5, 10, 20, 50])
        assert ls_fit([(x, k * y + add) for x, y in pts]) == [k * b + add, k * m]
        fig = g.fig(pts)
        stem = (
            f"{_intro(g, n)} The line of best fit has equation {eq0}. Each y-value in the data is multiplied by {k}, "
            f"and then {add} is added to the result. Which of the following is an equation of the line of best fit "
            "for the new data?"
        )
        key = lin(k * m, k * b + add)
        mistakes = [
            (lin(k * m, k * b), f"this multiplies by {k} but forgets to add {add}"),
            (
                lin(k * m, b + add),
                f"the y-intercept is a y-value too, so it is multiplied by {k} before {add} is added",
            ),
            (
                lin(m, k * b + add),
                f"multiplying every y-value by {k} also multiplies every rise, so the slope is "
                f"multiplied by {k}; adding {add} does not change the slope",
            ),
            (lin(k * m, k * (b + add)), f"this adds {add} before multiplying"),
            (
                lin(k * m + add, k * b + add),
                f"adding {add} to every y-value moves the line up; it does not change the slope",
            ),
        ]
        steps = [
            f"Multiplying every y-value by {k} multiplies every height on the line by {k}: the slope and the "
            f"y-intercept are both multiplied by {k}, giving y = {k}({lin(m, b)[4:]}) = {lin(k * m, k * b)[4:]}.",
            f"Adding {add} to every y-value moves the whole line up {add}: the slope stays the same and the "
            f"y-intercept goes up by {add}.",
            f"New line: {key}.",
        ]
        seen, uniq = {key}, []
        for t_, w_ in mistakes:
            if t_ not in seen:
                seen.add(t_)
                uniq.append((t_, w_))
        if len(uniq) < 3:
            return None
        core, extra = uniq[:3], uniq[3:]
        pick3 = rng.sample(core, 2) + [rng.choice(extra)] if extra else core
        return ttext(fam, level, stem, key, steps, pick3, figure=fig)
    # hard: a point far from the trend is added or removed, at one end of the data or inside it
    adding = kind in ("add", "add_eq")
    eqv = kind.endswith("_eq")
    above = rng.random() < 0.5
    spot = rng.choice(["left_end", "right_end", "inside_left"] + ([] if eqv else ["inside_right", "inside_right"]))
    c = 1 if spot == "left_end" else g.xn - 1 if spot == "right_end" else rng.randint(2, g.xn - 2)
    far = Fraction(rng.choice([4, 5, 6]))
    r = (math.floor(g.row(c)) + far) if above else (math.ceil(g.row(c)) - far)
    if not 0.3 <= r <= g.yn - 0.3:
        return None
    outlier = (g.xr(c), g.yr(r))
    if adding:
        got = _scatter(rng, g, n, noise=1.0)
        if got is None:
            return None
        pts, _ = got
        base_pts = pts
        b2, m2 = ls_fit(pts + [outlier])
        action = (
            f"A new data point, ({dec(outlier[0])}, {dec(outlier[1])}), is added to the data. This point is far "
            f"{'above' if above else 'below'} the line."
        )
    else:
        got = _scatter(rng, g, n, fixed=[(c, r)], noise=1.0)
        if got is None:
            return None
        pts, (t,) = got
        base_pts = pts[:t] + pts[t + 1 :]
        b2, m2 = ls_fit(base_pts)
        action = f"The data point ({dec(outlier[0])}, {dec(outlier[1])}) is removed from the data."
    xbar = sum(x for x, _ in base_pts) / len(base_pts)
    side = "right" if outlier[0] > xbar else "left"
    if spot.startswith("inside") and (abs(outlier[0] - xbar) < Fraction(3, 2) * g.xs or spot[7:] != side):
        return None
    if spot.endswith("end") and spot[:-4] != side:
        return None
    up = above == adding  # adding pulls the line toward the point; removing lets it move away
    move = "up" if up else "down"
    xp = outlier[0]
    new_at, old_at = m2 * xp + b2, m * xp + b
    if m2 == m or b2 == b or (m2 > m) != (up if side == "right" else not up) or (new_at > old_at) != up:
        return None
    b_known = side == "left" or spot == "right_end"  # where the y-intercept's change can be reasoned out
    if b_known and (b2 > b) != (up if side == "left" else not up):
        return None
    where = "above" if above else "below"
    place = (
        f"at the {side} end of the data"
        if spot.endswith("end")
        else (f"{side} of the middle of the data (the mean of the x-values is about {dec(rnd(xbar, 1))})")
    )
    steps = [
        f"The point is far {where} the line, {place}.",
        (
            f"Adding it pulls the line toward it, so near x = {dec(xp)} the line moves {move}."
            if adding
            else f"It was pulling the line toward it; removing it lets the line move away, so near x = {dec(xp)} the "
            f"line moves {move}."
        ),
        f"Moving {move} on the {side} side of the middle tilts the line, so the slope becomes "
        f"{'greater' if m2 > m else 'less'}.",
    ]
    if side == "left":
        b_step = (
            f"x = 0 is to the left of all the data, where the line moves {move} too, so the y-intercept becomes "
            f"{'greater' if b2 > b else 'less'}."
        )
    elif spot == "right_end":
        b_step = (
            "The line pivots near the middle of the data, so at x = 0 (on the far left) it moves the other way: "
            f"the y-intercept becomes {'greater' if b2 > b else 'less'}."
        )
    else:
        b_step = ""
    exact = f"(Exactly: the new line is about y = {dec(rnd(m2, 2))}x + {dec(rnd(b2, 1))}.)".replace("+ −", f"{MINUS} ")
    fig = g.fig(pts)
    if not eqv:
        s_up = rng.random() < 0.5
        st1 = f"The slope of the new line of best fit is {'greater' if s_up else 'less'} than {dec(m)}."
        t1 = (m2 > m) == s_up
        one = (
            f"the slope becomes {'greater' if s_up else 'less'}",
            f"the slope becomes {'less' if s_up else 'greater'}",
        )
        i_up = rng.random() < 0.5
        if b_known and rng.random() < 0.6:
            st2 = f"The y-intercept of the new line of best fit is {'greater' if i_up else 'less'} than {dec(b)}."
            t2 = (b2 > b) == i_up
            two = (
                f"the y-intercept becomes {'greater' if i_up else 'less'}",
                f"the y-intercept becomes {'less' if i_up else 'greater'}",
            )
            steps.append(b_step)
        else:
            st2 = (
                f"At x = {dec(xp)}, the new line of best fit predicts a {'greater' if i_up else 'smaller'} y-value "
                "than the original line does."
            )
            t2 = (new_at > old_at) == i_up
            two = (
                f"the new line is {'higher' if i_up else 'lower'} at x = {dec(xp)}",
                f"the new line is {'lower' if i_up else 'higher'} at x = {dec(xp)}",
            )
            steps.append(
                f"At x = {dec(xp)} itself, the line moves {move}, so the new line predicts a "
                f"{'greater' if up else 'smaller'} value there."
            )
        steps.append(exact)
        truth = (t1, t2)
        key = _roman(truth)
        stem = (
            f"{_intro(g, n)} The line of best fit has equation {eq0}. {action} Which of the following must be true "
            f"about the line of best fit for the new data? I. {st1} II. {st2}"
        )
        wrong = [(c_, _roman_reason(c_, truth, one, two)) for c_ in ROMAN if c_ != key]
        return ttext(fam, level, stem, key, steps, wrong, fixed_choices=ROMAN, figure=fig)
    # an equation that could be the new line: the directions of the changes decide
    stem = (
        f"{_intro(g, n)} The line of best fit has equation {eq0}. {action} Which of the following could be an "
        "equation of the line of best fit for the new data?"
    )
    dm, db = (1 if m2 > m else -1), (1 if b2 > b else -1)
    step_m = rnd(abs(m) / 5 if abs(m) >= 1 else abs(m) / 2, 2) or Fraction(1, 10)
    step_b = max(g.ys / 2, rnd(abs(b) / 10, 0))

    def cand(sm, sb):
        return lin(m + sm * step_m, b + sb * step_b)

    key = cand(dm, db)
    wrong = [
        (cand(-dm, db), f"the slope should become {'greater' if dm > 0 else 'less'}"),
        (cand(dm, -db), f"the y-intercept should become {'greater' if db > 0 else 'less'}"),
        (cand(-dm, -db), "both the slope and the y-intercept change the wrong way"),
        (eq0, "this is the original line; the change to the data moves it"),
    ]
    steps += [b_step, exact]
    return ttext(
        fam, level, stem, key, steps, wrong[:3] if rng.random() < 0.5 else [wrong[0], wrong[1], wrong[3]], figure=fig
    )


VARIANTS["model_change"] = {
    "easy": [("on_line", 1, 0.0), ("above", 1, 0.0)],
    "medium": [("scale", 1, 0.0)],
    "hard": [("add", 1, 0.0), ("remove", 1, 0.0), ("add_eq", 0.6, 0.0), ("remove_eq", 0.6, 0.0)],
}


# ----------------------------------------------------------------------------- 7. repeated doubling

DOUBLE = [
    dict(say="The number of bacteria in a dish doubles every {per}.", noun="number of bacteria in the dish"),
    dict(
        say="The number of people who have seen a video online doubles every {per}.",
        noun="number of people who have seen the video",
    ),
    dict(
        say="The area of a pond covered by algae doubles every {per}.",
        noun="area of the pond covered by algae, in square meters,",
    ),
]
MONTHS = ["March", "April", "May", "June", "July"]


def doubling(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "doubling", level, fmt)
    item = retry(_doubling, rng, level, fmt, kind)
    item.variant = kind
    return item


def _doubling(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 7 (skill 1 notes, type 19): an amount doubles every period. Easy: two or three doublings, back to the start
    or forward from it. Medium: forward over many periods, or how long until an amount is reached (count the doublings,
    then turn them into minutes or hours). Hard: a span that needs counting first (9:20 a.m. to 2:40 p.m. in minutes,
    or the days between two dates in one month), then divide by the right power of 2."""
    fam = "doubling"
    ctx = rng.choice(DOUBLE)
    if kind == "back":
        k = rng.choice([2, 3]) if level == "easy" else rng.choice([5, 6, 7])
        per = rng.choice(["hour", "day", "week"])
        start = rng.choice(range(15, 400, 5 if level == "easy" else 3))
        final = start * 2**k
        stem = (
            f"{ctx['say'].format(per=per)} After {k} {per}s, the {ctx['noun']} is {num(final)}. What was the "
            f"{ctx['noun']} at the start?"
        )
        steps = [
            f"{k} {per}s is {k} doublings, so the amount was multiplied by 2^{k} = {2**k}.",
            f"Start: {num(final)} ÷ {2**k} = {num(start)}.",
        ]
        mistakes = [
            (F(final, 2), "this undoes only one doubling"),
            (F(final, 2 * k), f"this divides by 2 × {k} = {2 * k} instead of by 2^{k} = {2**k}"),
            (F(final, 2 ** (k - 1)), f"this undoes only {k - 1} doublings"),
            (F(final, 2 ** (k + 1)), f"this undoes {k + 1} doublings"),
            (final * 2**k, "this doubles forward instead of undoing the doublings"),
        ]
        return tnum(fam, level, fmt, stem, start, steps, mistakes, counts=True)
    if kind == "forward" and level == "easy":  # a few doublings forward from the start
        k = 3
        per = rng.choice(["hour", "day", "week"])
        start = rng.choice(range(15, 200, 5))
        final = start * 2**k
        stem = (
            f"{ctx['say'].format(per=per)} At the start, the {ctx['noun']} is {num(start)}. What will the "
            f"{ctx['noun']} be after {k} {per}s?"
        )
        steps = [
            f"{k} {per}s is {k} doublings, so the amount is multiplied by 2^{k} = {2**k}.",
            f"{num(start)} × {2**k} = {num(final)}.",
        ]
        mistakes = [
            (start * 2 * k, f"this multiplies by 2 × {k} = {2 * k} instead of by 2^{k} = {2**k}"),
            (start * 2 ** (k - 1), f"this doubles only {k - 1} times"),
            (start * 2 ** (k + 1), f"this doubles {k + 1} times"),
            (start * 2, "this doubles only once"),
        ]
        return tnum(fam, level, fmt, stem, final, steps, mistakes, counts=True)
    if kind == "forward":
        per_n = rng.choice([2, 3, 4, 5, 6, 8, 10])
        k = rng.choice([3, 5, 6])
        years = per_n * k
        start = rng.choice([25, 40, 50, 75, 120, 150, 200, 300])
        final = start * 2**k
        stem = (
            f"A town's population was {num(start * 10)} in 2000. The population doubles every {per_n} years. If it "
            f"continues to double at this rate, what will the town's population be {years} years after 2000?"
        )
        start *= 10
        final *= 10
        steps = [
            f"{years} years ÷ {per_n} years per doubling = {k} doublings.",
            f"{num(start)} × 2^{k} = {num(start)} × {2**k} = {num(final)}.",
        ]
        mistakes = [
            (start * 2 * k, f"this multiplies by 2 × {k} = {2 * k} instead of by 2^{k} = {2**k}"),
            (start * 2 ** (k - 1), f"this counts {k - 1} doublings"),
            (start * 2 ** (k + 1), f"this counts {k + 1} doublings"),
            (start * years, f"this multiplies by the number of years, {years}"),
            (start * 2, "this doubles only once"),
        ]
        return tnum(fam, level, fmt, stem, final, steps, mistakes, counts=True)
    if kind == "time":  # how long until a given amount: count the doublings, then turn them into time
        per = rng.choice([15, 20, 30, 40])
        k = rng.choice([3, 4, 5, 6, 7])
        start = rng.choice([25, 40, 50, 75, 100, 120, 150, 200])
        final = start * 2**k
        hours = per in (15, 30) and (k * per) % 30 == 0 and k * per != 60 and rng.random() < 0.6
        unit = "hours" if hours else "minutes"
        ans = F(k * per, 60) if hours else F(k * per)
        conv = (lambda v: F(v, 60)) if hours else (lambda v: F(v))  # noqa: E731
        stem = (
            f"A scientist puts {num(start)} bacteria in a dish. The number of bacteria doubles every {per} minutes. "
            f"What is the number of {unit} it will take for the dish to have {num(final)} bacteria?"
        )
        steps = [
            f"{num(final)} ÷ {num(start)} = {2**k} = 2^{k}, so the bacteria must double {k} times.",
            f"{k} doublings × {per} minutes = {k * per} minutes" + (f" = {dec(ans)} hours." if hours else "."),
        ]
        mistakes = [
            (k, "this is the number of doublings, not the time"),
            (
                conv(2**k * per),
                f"this multiplies the growth factor, {2**k}, by {per} minutes instead of the number of doublings",
            ),
            (conv((k + 1) * per), "this counts one doubling too many"),
            (conv((k - 1) * per), "this counts one doubling too few"),
            (conv(2**k // 2 * per), f"this uses half of the growth factor, {2**k // 2}, as the number of doublings"),
        ]
        if hours:
            mistakes.insert(1, (k * per, "this is the time in minutes, not hours"))
        return tnum(fam, level, fmt, stem, ans, steps, mistakes)
    # kind == "span": count the doublings in a time span that needs a unit change
    if rng.random() < 0.55:  # a clock span with minutes, often past noon
        per = rng.choice([15, 20, 40, 45])
        k = rng.randint(4, 9)
        total = k * per
        if total < 120 or total % 60 == 0:  # the span always has minutes in it
            return None
        h0, m0 = rng.choice([7, 8, 9, 10]), rng.choice([0, 15, 20, 30, 40, 45])
        t_end = h0 * 60 + m0 + total
        h1, m1 = divmod(t_end, 60)
        if m1 == 0 and m0 == 0 or h1 >= 18:
            return None

        def clock(h, mi):
            return f"{(h - 1) % 12 + 1}:{mi:02d} {'a.m.' if h < 12 else 'p.m.'}"

        t0, t1 = clock(h0, m0), clock(h1, m1)
        hh, mm_ = divmod(total, 60)
        span = (
            f"From {t0} to {t1} is {hh} hour{'s' if hh != 1 else ''}"
            + (f" {mm_} minutes" if mm_ else "")
            + (f" = {total} minutes")
        )
        unit = "minutes"
        start = rng.choice(range(3, 40))
        final = start * 2**k
        stem = (
            f"A scientist first counted the bacteria in a dish at {t0}, and the number of bacteria doubles every "
            f"{per} minutes. At {t1}, there were {num(final)} bacteria. What was the number of bacteria in the dish "
            "when the scientist first counted them?"
        )
        extra = []
        whole = (h1 - h0) * 60  # ignoring the minutes on the clocks
        if whole != total and whole % per == 0 and whole > 0:
            extra.append(
                (F(final, 2 ** (whole // per)), f"this uses {h1 - h0} hours, ignoring the minutes on the clocks")
            )
        if hh and hh != k:
            extra.append(
                (F(final, 2**hh), f"this counts one doubling per hour ({hh} hours) instead of one every {per} minutes")
            )
    else:  # a calendar span inside one month
        ctx = rng.choice(DOUBLE[1:])
        per = rng.choice([2, 3, 4])
        k = rng.choice([5, 6, 7])
        month = rng.choice(MONTHS)
        total = per * k
        if total > 27:
            return None
        d0 = rng.randint(1, 28 - total)
        d1 = d0 + total
        span = f"From {month} {d0} to {month} {d1} is {d1} {MINUS} {d0} = {total} days"
        unit = "days"
        start = rng.choice(range(3, 40)) * (10 if ctx is DOUBLE[1] else 1)
        final = start * 2**k
        stem = (
            f"{ctx['say'].format(per=f'{per} days')} On {month} {d1}, the {ctx['noun']} was {num(final)}. What was "
            f"the {ctx['noun']} on {month} {d0}?"
        )
        extra = []
        if d1 % per == 0 and d1 // per != k:
            extra.append((F(final, 2 ** (d1 // per)), f"this uses {d1}, the date itself, as the number of days"))
        if (total + 1) % per == 0:
            extra.append(
                (
                    F(final, 2 ** ((total + 1) // per)),
                    f"this counts both {month} {d0} and {month} {d1}, {total + 1} days instead of {total}",
                )
            )
    if final > 2_000_000:
        return None
    steps = [
        f"{span}. At one doubling every {per} {unit}, that is {total} ÷ {per} = {k} doublings.",
        f"{num(final)} ÷ 2^{k} = {num(final)} ÷ {2**k} = {num(start)}.",
    ]
    mistakes = extra + [
        (F(final, 2 ** (k - 1)), f"this counts {k - 1} doublings"),
        (F(final, 2 ** (k + 1)), f"this counts {k + 1} doublings"),
        (F(final, 2 * k), f"this divides by 2 × {k} = {2 * k} instead of by 2^{k} = {2**k}"),
        (F(final, 2), "this undoes only one doubling"),
    ]
    return tnum(fam, level, fmt, stem, start, steps, mistakes, counts=True)


VARIANTS["doubling"] = {
    "easy": [("back", 1, 0.5), ("forward", 1, 0.5)],
    "medium": [("forward", 1, 0.6), ("time", 1, 0.6)],
    "hard": [("span", 1, 0.75)],
}

TWO_FAMILIES = {
    "read_xy": read_xy,
    "fit_predict": fit_predict,
    "fit_slope": fit_slope,
    "best_model": best_model,
    "lin_vs_exp": lin_vs_exp,
    "model_change": model_change,
    "doubling": doubling,
}


# ============================================================================= Skill 5: probability
# Probabilities from counts, one-way and two-way tables, "given that" probabilities, and working backward from a
# probability. Multiple-choice probabilities are fractions in simplest form, as on the SAT (decimals when the question
# uses them); grid-ins ask for a fraction or decimal, not a percent.

PROB = "Probability and conditional probability"
GRID_NOTE = " Enter your answer as a fraction or a decimal, not as a percent."


def ftext(a, b) -> str:
    """'24/40 = 3/5', or '3/5' when it is already in simplest form."""
    f = F(a, b)
    return f"{num(a)}/{num(b)}" + ("" if (f.numerator, f.denominator) == (a, b) else f" = {num(f)}")


def prob_item(family, level, fmt, stem, answer, steps, mistakes, decimals: bool = False, **kw) -> MathItem | None:
    """A probability question. Multiple choice shows fractions in simplest form (decimals=True: decimals, for 0.004
    style questions). A grid-in takes the fraction if it fits the 5 characters, otherwise a short decimal."""
    answer = Fraction(answer)
    if not 0 < answer <= 1:
        return None
    use_dec = decimals
    if fmt == "spr":
        if not decimals and len(mm.spr_answer(answer)) > 5:
            use_dec = True
        if use_dec and (not clean(answer) or len(mm.grid_decimal(answer)) > 5):
            return None
        stem += GRID_NOTE
    seen, kept = {answer}, []
    for v, why in mistakes:
        v = Fraction(v)
        if v <= 0 or v >= 1 or v in seen or v.denominator > 2000 or decimals and not clean(v):
            continue
        seen.add(v)
        kept.append((v, why))
    if len(kept) < (3 if fmt == "mcq" else 2):
        return None
    item = MathItem(family, PROB, level, fmt, stem, answer, steps, kept, fractions_ok=True, **kw)
    if decimals:
        item.decimals = True
    item.spr_decimal = use_dec
    return item


def pcount(family, level, fmt, stem, exact, steps, mistakes, **kw) -> MathItem | None:
    """A count (people, marbles, a missing table cell): whole-number wrong answers only."""
    mistakes = [(v, w) for v, w in mistakes if Fraction(v).denominator == 1]
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=PROB, **kw)


def ppct(family, level, fmt, stem_mc, stem_spr, exact, steps, mistakes, **kw) -> MathItem | None:
    """A percent answer: choices like 35%, a grid-in asks for p in p%."""
    stem, extra = as_percent(fmt, stem_mc, stem_spr)
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=PROB, **kw, **extra)


def ptxt(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=PROB, **kw)


def a_or_an(word: str) -> str:
    return "an" if word[0] in "aeiou" else "a"


# ----------------------------------------------------------------------------- 1. basic probability from counts

COLLECTIONS = [  # kinds are adjectives (marbles, pens, books) or nouns (fruit); how "N of them are" and "it is" read
    dict(
        say="A bag contains {list} marbles.",
        kinds=["red", "blue", "green", "yellow"],
        unit="marble",
        units="marbles",
        place="bag",
        head="Color",
        them="{k}",
        it="{k}",
    ),
    dict(
        say="A box contains {list} pens.",
        kinds=["black", "blue", "red", "green"],
        unit="pen",
        units="pens",
        place="box",
        head="Color",
        them="{k}",
        it="{k}",
    ),
    dict(
        say="A basket contains {list}.",
        kinds=["apples", "pears", "plums", "peaches"],
        unit="piece of fruit",
        units="pieces of fruit",
        place="basket",
        head="Fruit",
        them="{k}",
        it="{one}",
    ),
    dict(
        say="A shelf holds {list} books.",
        kinds=["mystery", "history", "poetry", "science"],
        unit="book",
        units="books",
        place="shelf",
        head="Kind of book",
        them="{k} books",
        it="{a} {k} book",
    ),
]
SINGULAR = {"apples": "an apple", "pears": "a pear", "plums": "a plum", "peaches": "a peach"}
RATE_FACTS = [  # (the fact, the event, the other event)
    (
        "At a factory, {k} out of every {m} light bulbs made are defective.",
        "a light bulb made at the factory is defective",
        "a light bulb made at the factory is not defective",
    ),
    (
        "A store finds that {k} out of every {m} phones it sells are returned.",
        "a phone sold by the store is returned",
        "a phone sold by the store is not returned",
    ),
    (
        "A seed company finds that {k} out of every {m} seeds it sells do not sprout.",
        "a seed from the company does not sprout",
        "a seed from the company sprouts",
    ),
]
RULES = [  # (description, the first condition's plural, the first condition, "most" or "greater", how to count)
    (
        "an even number that is at most {c}",
        "even numbers",
        lambda v: v % 2 == 0,
        "most",
        "the even numbers from 2 to {c}",
    ),
    (
        "a multiple of 3 that is greater than {c}",
        "multiples of 3",
        lambda v: v % 3 == 0,
        "greater",
        "the multiples of 3 above {c}",
    ),
    (
        "an odd number that is greater than {c}",
        "odd numbers",
        lambda v: v % 2 == 1,
        "greater",
        "the odd numbers above {c}",
    ),
    (
        "a multiple of 5 that is at most {c}",
        "multiples of 5",
        lambda v: v % 5 == 0,
        "most",
        "the multiples of 5 up to {c}",
    ),
]


def _kind_text(tmpl: str, kind: str) -> str:
    return tmpl.format(k=kind, one=SINGULAR.get(kind, kind), a=a_or_an(kind))


def _list_counts(counts, kinds) -> str:
    parts = [f"{num(c)} {k}" for c, k in zip(counts, kinds, strict=True)]
    return ", ".join(parts[:-1]) + f", and {parts[-1]}" if len(parts) > 2 else " and ".join(parts)


def prob_counts(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "prob_counts", level, fmt)
    item = retry(_prob_counts, rng, level, fmt, kind)
    item.variant = kind
    return item


def _prob_counts(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1: probability from counts. Easy: the count with the trait over a given total, from a sentence or a one-way
    table, or 'k out of every m' (a decimal). Medium: add the groups to get the total first, 'neither A nor B,' a
    group found from a fraction of the total, or the probability as an expression in n. Hard: count the members of a
    set by a rule (an even number at most 20, from 1 to 60), or an expression in n with three groups."""
    fam = "prob_counts"
    if kind == "rate":
        say, what, other = rng.choice(RATE_FACTS)
        m = rng.choice([200, 250, 500, 1000])
        k = rng.choice([c for c in range(1, 13) if F(c, m).denominator <= 1000 and clean(F(c, m))])
        a = F(k, m)
        steps = [f"The probability is {num(k)} out of {num(m)}: {num(k)} ÷ {num(m)} = {dec(a)}."]
        if rng.random() < 0.4:  # the other event: 1 minus the rate
            ans = 1 - a
            stem = f"{say.format(k=num(k), m=num(m))} What is the probability that {other}?"
            steps.append(f"The probability that {other} is 1 {MINUS} {dec(a)} = {dec(ans)}.")
            mistakes = [
                (a, f"this is the probability that {what}"),
                (1 - a * 10, f"this moves the decimal point in {dec(a)} one place too far before subtracting"),
                (1 - a / 10, f"this moves the decimal point in {dec(a)} one place the wrong way before subtracting"),
                (
                    F(m - k, 1000) if m != 1000 else F(m - k, 10_000),
                    f"this writes {num(m - k)} out of {num(m)} with the wrong number of decimal places",
                ),
            ]
        else:
            ans = a
            stem = f"{say.format(k=num(k), m=num(m))} What is the probability that {what}?"
            mistakes = [
                (a * 10, "this moves the decimal point one place too far"),
                (a / 10, "this moves the decimal point one place the wrong way"),
                (1 - a, f"this is the probability that {other}"),
                (a * 100, "this is the percent, written as a probability"),
            ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, decimals=True)
    if kind == "rule":
        N = rng.choice([40, 50, 60, 80, 100])
        desc, plural, first, side, how = rng.choice(RULES)
        c = rng.choice([v for v in range(10, N - 9) if v % 10 == 0])
        inside = (lambda v: v <= c) if side == "most" else (lambda v: v > c)
        hits = sum(1 for v in range(1, N + 1) if first(v) and inside(v))
        base = sum(1 for v in range(1, N + 1) if first(v))  # the first condition alone
        if hits == 0:
            return None
        ans = F(hits, N)
        stem = (
            f"An integer from 1 to {N}, inclusive, is selected at random. What is the probability that the integer is "
            f"{desc.format(c=c)}?"
        )
        steps = [
            f"Count {how.format(c=c)}: there are {hits}.",
            f"There are {N} integers from 1 to {N}, so the probability is {ftext(hits, N)}.",
        ]
        other_side = "greater than" if side == "most" else "at most"
        mistakes = [
            (F(base, N), f"this counts all the {plural} from 1 to {N}, ignoring the second condition"),
            (F(base - hits, N), f"this counts the {plural} that are {other_side} {c}, the wrong side of {c}"),
            (
                F(hits, c) if side == "most" else F(hits, N - c),
                f"this divides by the size of the range in the second condition instead of by all {N} integers",
            ),
            (1 - ans, "this is the probability that the integer does not fit the rule"),
            (F(c, N) if side == "most" else F(N - c, N), "this uses only the second condition"),
        ]
        if side == "most":
            mistakes.insert(2, (F(hits - 1, N), f"this leaves out {c} itself, but 'at most {c}' includes {c}"))
        elif first(c):
            mistakes.insert(2, (F(hits + 1, N), f"this counts {c} itself, but the integer must be greater than {c}"))
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes)
    if kind in ("expr", "expr3"):
        while True:
            a1, b1 = rng.choice([1, 2, 3]), rng.choice([0, 0, 2, 3, 4])
            a2, b2 = rng.choice([1, 2, 3]), rng.choice([1, 3, 5, 6])
            if (a1, b1) != (a2, b2):
                break
        groups = [(a1, b1), (a2, b2)]
        names = rng.sample(["red", "blue", "green", "white"], 3)
        if kind == "expr3":
            groups.append((rng.choice([1, 2]), rng.choice([0, 2, 4])))
            if len(set(groups)) < 3:
                return None
        tot = (sum(g[0] for g in groups), sum(g[1] for g in groups))
        ex = lambda g: mm.lin(g[0], g[1], "n")  # noqa: E731
        par = lambda g: ex(g) if g[1] == 0 else f"({ex(g)})"  # noqa: E731

        def frac(top, bot):  # the bottom keeps its parentheses unless it is just n: (n + 2)/(3n)
            return f"{par(top)}/{'n' if bot == (1, 0) else f'({ex(bot)})'}"

        listing = " and ".join(f"{ex(g)} {nm}" for g, nm in zip(groups, names, strict=False))
        if kind == "expr3":
            listing = f"{ex(groups[0])} {names[0]}, {ex(groups[1])} {names[1]}, and {ex(groups[2])} {names[2]}"
            target = (groups[0][0] + groups[1][0], groups[0][1] + groups[1][1])  # not the third color
            ask = f"not {names[2]}"
            key = frac(target, tot)
            wrong = [
                (frac(groups[2], tot), f"this is the probability that the marble is {names[2]}"),
                (
                    frac(groups[2], target),
                    f"this divides the {names[2]} marbles by the marbles that are not {names[2]}",
                ),
            ] + rng.sample(
                [
                    (frac(target, (tot[0], 0)), "this leaves the constant terms out of the total"),
                    (frac(groups[0], tot), f"this counts only the {names[0]} marbles"),
                    (frac(groups[1], tot), f"this counts only the {names[1]} marbles"),
                ],
                3,
            )
            steps = [
                f"Total: {ex(groups[0])} + {ex(groups[1])} + {ex(groups[2])} = {ex(tot)}.",
                f"Marbles that are not {names[2]}: {ex(groups[0])} + {ex(groups[1])} = {ex(target)}.",
                f"Probability: {key}.",
            ]
        else:
            ask = names[0]
            key = frac(groups[0], tot)
            wrong = [
                (frac(groups[0], groups[1]), f"this divides by the number of {names[1]} marbles instead of the total"),
                (frac(groups[1], tot), f"this is the probability that the marble is {names[1]}"),
                (frac(groups[0], (tot[0], 0)), "this leaves the constant term out of the total"),
                (frac(tot, groups[0]), "this divides the total by the part"),
            ]
            steps = [f"Total: {ex(groups[0])} + {ex(groups[1])} = {ex(tot)}.", f"Probability: {key}."]
        stem = (
            f"A bag contains {listing} marbles, where n is a positive integer. If one marble is selected at random "
            f"from the bag, which expression gives the probability that the marble is {ask}?"
        )
        seen, uniq = {key}, []
        for t_, w_ in wrong:
            if t_ not in seen:
                seen.add(t_)
                uniq.append((t_, w_))
        if len(uniq) < 3:
            return None
        return ptxt(fam, level, stem, key, steps, uniq[:3])
    col = rng.choice(COLLECTIONS)
    kinds, unit, units, place = col["kinds"], col["unit"], col["units"], col["place"]
    counts = [rng.randint(3, 20) for _ in kinds]
    total = sum(counts)
    i = rng.randrange(len(kinds))
    it = _kind_text(col["it"], kinds[i])
    them = _kind_text(col["them"], kinds[i])
    ask = f"If one {unit} is selected at random from the {place}, what is the probability that it is"
    common = [
        (
            lambda a: F(counts[i], total - counts[i]),
            f"this divides by the number that are not {them}, not by the total",
        ),
        (lambda a: 1 - a, f"this is the probability that it is not {it}"),
        (lambda a: F(1, len(kinds)), f"this treats each of the {len(kinds)} kinds as equally likely"),
    ]
    if kind == "count":
        j = rng.choice([k for k in range(len(kinds)) if k != i])
        them_j, it_j = _kind_text(col["them"], kinds[j]), _kind_text(col["it"], kinds[j])
        ki, kj = counts[i], counts[j]
        head = f"A {place} contains {num(total)} {units}. Of these, {ki} are {them} and {kj} are {them_j}."
        if rng.random() < 0.4:  # "not": everything else in the place counts
            ans = F(total - ki, total)
            stem = f"{head} {ask} not {it}?"
            steps = [
                f"The number that are not {them} is {num(total)} {MINUS} {ki} = {num(total - ki)}.",
                f"Probability: {ftext(total - ki, total)}.",
            ]
            mistakes = [
                (F(ki, total), f"this is the probability that it is {it}"),
                (F(kj, total), f"this counts only the {them_j} as not {them}"),
                (F(total - ki - kj, total), f"this takes away the {them_j} too"),
                (F(total - ki, total + ki), f"this adds the {ki} {them} to the total instead of taking them away"),
            ]
        else:
            ans = F(ki, total)
            stem = f"{head} {ask} {it}?"
            steps = [f"Probability = (number that are {them}) ÷ (total) = {ftext(ki, total)}."]
            mistakes = [
                (F(kj, total), f"this is the probability that it is {it_j}"),
                (F(ki, ki + kj), f"this divides by the {them} and {them_j} only, not by every {unit}"),
                (F(ki, total - ki), f"this divides by the number that are not {them}, not by the total"),
                (1 - ans, f"this is the probability that it is not {it}"),
            ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "table1":
        passage = "\n".join(
            [f"| {col['head']} | Number |", "|---|---|"]
            + [f"| {k.title()} | {num(c)} |" for k, c in zip(kinds, counts, strict=True)]
            + [f"| Total | {num(total)} |"]
        )
        intro = f"The table shows the number of each kind of {unit} in a {place}."
        lo_k = min((k for k in range(len(kinds)) if k != i), key=lambda k: counts[k])
        if rng.random() < 0.4:  # "not"
            ans = F(total - counts[i], total)
            stem = f"{intro} {ask} not {it}?"
            steps = [
                f"Every row except {kinds[i]}: {num(total)} {MINUS} {counts[i]} = {num(total - counts[i])}.",
                f"Probability: {ftext(total - counts[i], total)}.",
            ]
            mistakes = [
                (F(counts[i], total), f"this is the probability that it is {it}"),
                (F(total - counts[i] - counts[lo_k], total), f"this also leaves out the {kinds[lo_k]} row"),
                (F(total - counts[i], total + counts[i]), f"this adds the {kinds[i]} row to the total"),
                (F(len(kinds) - 1, len(kinds)), f"this counts rows instead of {units}"),
            ]
        else:
            ans = F(counts[i], total)
            stem = f"{intro} {ask} {it}?"
            steps = [f"Read the row for {kinds[i]} ({counts[i]}) and the total ({total}): {ftext(counts[i], total)}."]
            mistakes = [(f(ans), w) for f, w in common] + [
                (F(counts[lo_k], total), f"this reads the {kinds[lo_k]} row"),
                (F(counts[i], max(counts)), "this divides by the largest row instead of the total"),
            ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    head = col["say"].format(list=_list_counts(counts, kinds))
    if kind == "sum":
        stem = f"{head} {ask} {it}?"
        ans = F(counts[i], total)
        steps = [
            f"Total: {' + '.join(num(c) for c in counts)} = {num(total)}.",
            f"Probability: {ftext(counts[i], total)}.",
        ]
        k2 = (i + 1) % len(kinds)
        mistakes = [(f(ans), w) for f, w in common] + [
            (F(counts[i], total - counts[k2]), f"this leaves the {_kind_text(col['them'], kinds[k2])} out of the total")
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "neither":
        i, j = sorted(rng.sample(range(len(kinds)), 2))
        a, b = _kind_text(col["it"], kinds[i]), _kind_text(col["it"], kinds[j])
        ta, tb = _kind_text(col["them"], kinds[i]), _kind_text(col["them"], kinds[j])
        rest = total - counts[i] - counts[j]
        ans = F(rest, total)
        stem = f"{head} {ask} neither {a} nor {b}?"
        steps = [
            f"Total: {' + '.join(num(c) for c in counts)} = {num(total)}.",
            f"Neither {ta} nor {tb}: {num(total)} {MINUS} {counts[i]} {MINUS} {counts[j]} = {rest}.",
            f"Probability: {ftext(rest, total)}.",
        ]
        mistakes = [
            (1 - ans, f"this is the probability that it is {a} or {b}"),
            (F(rest, counts[i] + counts[j]), f"this divides by the number of {ta} and {tb}, not by the total"),
            (F(total - counts[i], total), f"this takes away only the {ta}"),
            (
                F(len(kinds) - 2, len(kinds)),
                f"this counts kinds ({len(kinds) - 2} of the {len(kinds)}) instead of {units}",
            ),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes)
    # kind == "frac": one group is a fraction of the total, so it must be found first
    total = rng.choice([40, 48, 60, 72, 80, 96, 120])
    p, q = rng.choice([(1, 4), (3, 8), (1, 3), (2, 5), (3, 10), (5, 12), (1, 6)])
    if total % q:
        return None
    a = total * p // q
    b = rng.randint(4, total - a - 4)
    c = total - a - b
    x, y, z, one, ones, place = rng.choice(
        [
            ("dimes", "nickels", "pennies", "coin", "coins", "jar"),
            ("roses", "tulips", "daisies", "flower", "flowers", "bouquet"),
            ("cars", "trucks", "vans", "vehicle", "vehicles", "parking lot"),
        ]
    )
    ans = F(c, total)
    stem = (
        f"A {place} has {num(total)} {ones}. Exactly {num(p)}/{num(q)} of them are {x}, {num(b)} are {y}, and the rest "
        f"are {z}. If one {one} is selected at random, what is the probability that it is one of the {z}?"
    )
    steps = [
        f"{x.title()}: {num(p)}/{num(q)} × {num(total)} = {num(a)}.",
        f"{z.title()}: {num(total)} {MINUS} {num(a)} {MINUS} {num(b)} = {num(c)}.",
        f"Probability: {ftext(c, total)}.",
    ]
    mistakes = [
        (F(c, a + b), f"this divides by the number of {x} and {y} instead of the total"),
        (F(a, total), f"this is the probability that it is one of the {x}"),
        (F(total - a, total), f"this takes away the {x} but not the {y}"),
        (F(total - b, total), f"this takes away the {y} but not the {x}"),
        (F(total - p - b, total), f"this takes away {num(p)}, the top of the fraction, instead of the number of {x}"),
    ]
    return prob_item(fam, level, fmt, stem, ans, steps, mistakes)


VARIANTS["prob_counts"] = {
    "easy": [("count", 1, 0.15), ("table1", 1, 0.15), ("rate", 1, 0.2)],
    "medium": [("sum", 1, 0.7), ("neither", 1, 0.7), ("frac", 1, 0.7), ("expr", 0.8, 0.0)],
    "hard": [("rule", 1.5, 0.5), ("expr3", 1, 0.0)],
}


# ----------------------------------------------------------------------------- two-way tables

# rows and columns: (label in the table, "the student ___", "the students ___", "students ___",
# "the student did not ___")
PROB_TABLES = [
    dict(
        intro="The table shows the results of a survey in which each of {N} students chose one after-school activity.",
        unit="student",
        units="students",
        rows=[
            ("10th grade", "is in 10th grade", "are in 10th grade", "in 10th grade"),
            ("11th grade", "is in 11th grade", "are in 11th grade", "in 11th grade"),
            ("12th grade", "is in 12th grade", "are in 12th grade", "in 12th grade"),
        ],
        cols=[
            ("Sports", "chose sports", "chose sports", "who chose sports", "did not choose sports"),
            ("Music", "chose music", "chose music", "who chose music", "did not choose music"),
            ("Art", "chose art", "chose art", "who chose art", "did not choose art"),
        ],
    ),
    dict(
        intro="The table shows the color and size of each of {N} rose bushes at a garden center.",
        unit="rose bush",
        units="rose bushes",
        rows=[
            ("Red", "is red", "are red", "that are red"),
            ("White", "is white", "are white", "that are white"),
            ("Pink", "is pink", "are pink", "that are pink"),
        ],
        cols=[
            ("Small", "is small", "are small", "that are small", "is not small"),
            ("Large", "is large", "are large", "that are large", "is not large"),
        ],
    ),
    dict(
        intro="The table shows the age group of each of {N} visitors to a museum and whether the visitor is a member.",
        unit="visitor",
        units="visitors",
        rows=[
            ("Under 18", "is under 18", "are under 18", "under 18"),
            ("18 to 64", "is 18 to 64 years old", "are 18 to 64 years old", "18 to 64 years old"),
            ("65 or older", "is 65 or older", "are 65 or older", "65 or older"),
        ],
        cols=[
            ("Member", "is a member", "are members", "who are members", "is not a member"),
            ("Not a member", "is not a member", "are not members", "who are not members", "is a member"),
        ],
    ),
    dict(
        intro="The table shows the kind of fish and the lake for each of {N} fish caught in a fishing contest.",
        unit="fish",
        units="fish",
        rows=[
            ("Lake A", "was caught in Lake A", "were caught in Lake A", "caught in Lake A"),
            ("Lake B", "was caught in Lake B", "were caught in Lake B", "caught in Lake B"),
        ],
        cols=[
            ("Bass", "is a bass", "are bass", "that are bass", "is not a bass"),
            ("Trout", "is a trout", "are trout", "that are trout", "is not a trout"),
            ("Perch", "is a perch", "are perch", "that are perch", "is not a perch"),
        ],
    ),
    dict(
        intro="The table shows the department and the usual way of getting to work for each of {N} employees of a "
        "company.",
        unit="employee",
        units="employees",
        rows=[
            ("Sales", "works in sales", "work in sales", "in sales"),
            ("Design", "works in design", "work in design", "in design"),
            ("Support", "works in support", "work in support", "in support"),
        ],
        cols=[
            ("Car", "drives to work", "drive to work", "who drive to work", "does not drive to work"),
            ("Bus", "takes the bus", "take the bus", "who take the bus", "does not take the bus"),
            ("Bike", "bikes to work", "bike to work", "who bike to work", "does not bike to work"),
        ],
    ),
]
AGE_TABLE = dict(
    intro="A library asked {N} people whether they prefer print books or e-books. The table shows the results by age "
    "group.",
    unit="person",
    units="people",
    rows=[
        ("Under 20", "is under 20", "are under 20", "under 20"),
        ("20 to 39", "is 20 to 39 years old", "are 20 to 39 years old", "20 to 39 years old"),
        ("40 to 59", "is 40 to 59 years old", "are 40 to 59 years old", "40 to 59 years old"),
        ("60 or older", "is 60 or older", "are 60 or older", "60 or older"),
    ],
    cols=[
        ("Print books", "prefers print books", "prefer print books", "who prefer print books", "prefers e-books"),
        ("E-books", "prefers e-books", "prefer e-books", "who prefer e-books", "prefers print books"),
    ],
)


@dataclass
class Table2:
    """A two-way table of counts (or proportions), with its row and column phrases."""

    ctx: dict
    cells: list[list[Fraction]]

    @property
    def rows(self):
        return self.ctx["rows"][: len(self.cells)]

    @property
    def cols(self):
        return self.ctx["cols"][: len(self.cells[0])]

    def R(self, i) -> Fraction:
        return sum(self.cells[i])

    def C(self, j) -> Fraction:
        return sum(r[j] for r in self.cells)

    @property
    def G(self) -> Fraction:
        return sum(sum(r) for r in self.cells)

    def md(self, totals: bool = True, blank=(), mark=None, show=num) -> str:
        """The table as Markdown. blank: positions shown empty; mark: the position shown as x. Positions are
        ("cell", i, j), ("row", i), ("col", j), ("all",)."""

        def cell(pos, v):
            return "x" if pos == mark else "" if pos in blank else show(v)

        head = "| | " + " | ".join(c[0] for c in self.cols) + (" | Total |" if totals else " |")
        lines = [head, "|---|" + "---|" * (len(self.cols) + (1 if totals else 0))]
        for i, r in enumerate(self.rows):
            vals = [cell(("cell", i, j), self.cells[i][j]) for j in range(len(self.cols))]
            if totals:
                vals.append(cell(("row", i), self.R(i)))
            lines.append(f"| {r[0]} | " + " | ".join(vals) + " |")
        if totals:
            vals = [cell(("col", j), self.C(j)) for j in range(len(self.cols))]
            vals.append(cell(("all",), self.G))
            lines.append("| Total | " + " | ".join(vals) + " |")
        return "\n".join(lines)


def _table(rng: random.Random, ctx=None, nrows=None, ncols=None, lo=4, hi=40) -> Table2:
    ctx = ctx or rng.choice(PROB_TABLES)
    nr = nrows or rng.randint(2, len(ctx["rows"]))
    nc = ncols or rng.randint(2, len(ctx["cols"]))
    nr, nc = min(nr, len(ctx["rows"])), min(nc, len(ctx["cols"]))
    if ctx["cols"][1][0] == "Not a member":
        nc = 2
    return Table2(ctx, [[Fraction(rng.randint(lo, hi)) for _ in range(nc)] for _ in range(nr)])


def _tintro(t: Table2, count: bool = True) -> str:
    """The table's introduction, with the number of people or things (count=False: without it, so nothing gives
    away the grand total)."""
    if count:
        return t.ctx["intro"].format(N=num(t.G))
    return t.ctx["intro"].replace("each of {N} ", "").replace("{N} ", "")


def table_prob(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "table_prob", level, fmt)
    item = retry(_table_prob, rng, level, fmt, kind)
    item.variant = kind
    return item


def _table_prob(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2: probability for anyone in a two-way table (the grand total is the bottom). Easy: a row or column total
    over the grand total, or a missing cell from the grand total. Medium: one cell over the grand total, or a table
    with no totals, so every cell is added first. Hard: totals missing that must be filled in first, or 'A or B'
    across a row and a column, where the overlap cell must not be counted twice."""
    fam = "table_prob"
    t = _table(rng)
    ctx, rows, cols = t.ctx, t.rows, t.cols
    i, j = rng.randrange(len(rows)), rng.randrange(len(cols))
    u = ctx["unit"]
    pick_ = f"If one of these {ctx['units']} is selected at random, what is the probability that the {u}"
    G = t.G
    if kind == "missing":  # only the grand total is shown; x = grand total − every other cell
        passage = t.md(
            totals=True,
            blank={("row", k) for k in range(len(rows))} | {("col", k) for k in range(len(cols))},
            mark=("cell", i, j),
        )
        others = G - t.cells[i][j]
        stem = f"{_tintro(t)} One count is missing and is shown as x. What is the value of x?"
        steps = [
            f"All the cells add up to the grand total, {num(G)}.",
            f"The other cells add up to {num(others)}, so x = {num(G)} {MINUS} {num(others)} = {num(t.cells[i][j])}.",
        ]
        mistakes = [
            (others, "this is the sum of the other cells, not the missing one"),
            (G - (t.R(i) - t.cells[i][j]), "this subtracts only the other cells in its row"),
            (G - (t.C(j) - t.cells[i][j]), "this subtracts only the other cells in its column"),
            (t.R(i), f"this is the whole {rows[i][0]} row, not the missing cell"),
        ]
        return pcount(fam, level, fmt, stem, t.cells[i][j], steps, mistakes, passage=passage)
    if kind == "total":
        by_row = rng.random() < 0.5
        part = t.R(i) if by_row else t.C(j)
        what = rows[i][1] if by_row else cols[j][1]
        stem = f"{_tintro(t)} {pick_} {what}?"
        ans = F(part, G)
        steps = [
            f"The {rows[i][0] if by_row else cols[j][0]} {'row' if by_row else 'column'} total is {num(part)}, and the "
            f"grand total is {num(G)}.",
            f"Probability: {ftext(part, G)}.",
        ]
        mistakes = [
            (F(part, G - part), "this divides by everyone else instead of the grand total"),
            (1 - ans, "this is the probability of the other " + ("rows" if by_row else "columns")),
            (F(t.cells[i][j], G), "this reads one cell instead of the whole " + ("row" if by_row else "column")),
            (
                F(part, t.C(j) if by_row else t.R(i)),
                f"this divides by the {cols[j][0]} column total instead of the grand total"
                if by_row
                else f"this divides by the {rows[i][0]} row total instead of the grand total",
            ),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md())
    if kind in ("cell", "nototal"):
        both = f"{rows[i][1]} and {cols[j][1]}"
        stem = f"{_tintro(t, count=kind == 'cell')} {pick_} {both}?"
        ans = F(t.cells[i][j], G)
        steps = (
            [] if kind == "cell" else [f"There are no totals, so add every cell: the grand total is {num(G)}."]
        ) + [
            f"The cell for {rows[i][0]} and {cols[j][0]} is {num(t.cells[i][j])}.",
            f"Probability: {ftext(t.cells[i][j], G)}.",
        ]
        mistakes = [
            (F(t.cells[i][j], t.R(i)), f"this divides by the {rows[i][0]} row total instead of the grand total"),
            (F(t.cells[i][j], t.C(j)), f"this divides by the {cols[j][0]} column total instead of the grand total"),
            (F(t.R(i), G), f"this uses the whole {rows[i][0]} row instead of one cell"),
            (F(t.C(j), G), f"this uses the whole {cols[j][0]} column instead of one cell"),
        ]
        if kind == "nototal":
            mistakes.insert(
                0,
                (
                    F(t.cells[i][j], sum(t.cells[i]) + sum(r[j] for r in t.cells)),
                    "this divides by the row and column together instead of every cell",
                ),
            )
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md(totals=kind == "cell"))
    if kind == "fill":  # a cell and its row total are blank: fill in from the column and grand totals
        k = rng.choice([c for c in range(len(cols)) if c != j] or [j])
        passage = t.md(blank={("cell", i, k), ("row", i)})
        stem = f"{_tintro(t)} Some entries in the table are missing. {pick_} {rows[i][1]}?"
        ans = F(t.R(i), G)
        fill_cell = t.C(k) - sum(t.cells[r][k] for r in range(len(rows)) if r != i)
        known = t.R(i) - t.cells[i][k]
        steps = [
            f"The {cols[k][0]} column total is {num(t.C(k))}, so the missing {rows[i][0]} cell is {num(t.C(k))} "
            f"{MINUS} {num(t.C(k) - fill_cell)} = {num(fill_cell)}.",
            f"The {rows[i][0]} row total is {num(known)} + {num(fill_cell)} = {num(t.R(i))}.",
            f"Probability: {ftext(t.R(i), G)}.",
        ]
        mistakes = [
            (F(known, G), "this leaves out the missing cell"),
            (F(t.R(i), G - t.R(i)), "this divides by everyone else instead of the grand total"),
            (1 - ans, f"this is the probability that the {u} is in another row"),
            (F(fill_cell, G), "this uses only the cell that was missing"),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    # kind == "either": a row OR a column; the overlap cell counts once
    union = t.R(i) + t.C(j) - t.cells[i][j]
    if t.R(i) + t.C(j) >= G:
        return None
    ans = F(union, G)
    stem = f"{_tintro(t)} {pick_} {rows[i][1]} or {cols[j][1]}?"
    steps = [
        f"Row {rows[i][0]}: {num(t.R(i))}. Column {cols[j][0]}: {num(t.C(j))}. Both: {num(t.cells[i][j])}.",
        f"The {num(t.cells[i][j])} {ctx['units']} in both are in the row and the column, so count them once: "
        f"{num(t.R(i))} + {num(t.C(j))} {MINUS} {num(t.cells[i][j])} = {num(union)}.",
        f"Probability: {ftext(union, G)}.",
    ]
    mistakes = [
        (F(t.R(i) + t.C(j), G), "this counts the overlap cell twice"),
        (F(t.cells[i][j], G), f"this counts only the {ctx['units']} in both groups"),
        (F(t.R(i), G), f"this counts only the {rows[i][0]} row"),
        (1 - ans, f"this is the probability that the {u} is in neither group"),
        (F(union, t.R(i) + t.C(j)), "this divides by the row total plus the column total instead of the grand total"),
        (F(union, G - t.cells[i][j]), f"this takes the {num(t.cells[i][j])} in both away from the grand total too"),
    ]
    return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md())


VARIANTS["table_prob"] = {
    "easy": [("total", 1.4, 0.2), ("missing", 0.8, 0.4)],
    "medium": [("cell", 1, 0.25), ("nototal", 1, 0.25)],
    "hard": [("fill", 1, 0.35), ("either", 1.3, 0.35)],
}


# ----------------------------------------------------------------------------- 3. "given that" probability

PROB_GROUPED = [  # (intro, item, ranges as (low, high, label), what the ages/values are)
    dict(
        intro="The table shows the ages of the {N} people who signed up for a community class.",
        unit="person",
        units="people",
        what="age",
        edges=[0, 10, 20, 30, 40, 50],
        word="years old",
        who="who are at least {x} years old",
        this="this person is at least {x} years old",
    ),
    dict(
        intro="The table shows the number of minutes each of {N} students spent on homework one night.",
        unit="student",
        units="students",
        what="time",
        edges=[0, 20, 40, 60, 80, 100],
        word="minutes",
        who="whose time is at least {x} minutes",
        this="this student's time is at least {x} minutes",
    ),
]
STORIES = [
    dict(
        say="A theater has two sections. The main floor has {r1} rows with {k1} seats in each row, and the balcony has "
        "{r2} rows with {k2} seats in each row. For one show, {s1} main-floor seats and {s2} balcony seats were sold.",
        locs=("on the main floor", "on the balcony"),
        thing="seats",
        act="was sold",
        act_pl="were sold",
    ),
    dict(
        say="An orchard has two fields. The north field has {r1} rows with {k1} trees in each row, and the south field "
        "has {r2} rows with {k2} trees in each row. This year, {s1} trees in the north field and {s2} trees in the "
        "south field produced fruit.",
        locs=("in the north field", "in the south field"),
        thing="trees",
        act="produced fruit",
        act_pl="produced fruit",
    ),
    dict(
        say="A parking garage has two levels. The upper level has {r1} rows with {k1} spaces in each row, and the "
        "lower level has {r2} rows with {k2} spaces in each row. At noon, {s1} spaces on the upper level and {s2} "
        "spaces on the lower level were in use.",
        locs=("on the upper level", "on the lower level"),
        thing="spaces",
        act="was in use",
        act_pl="were in use",
    ),
]


def cond_prob(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "cond_prob", level, fmt)
    item = retry(_cond_prob, rng, level, fmt, kind)
    item.variant = kind
    return item


def _cond_prob(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3: 'given that' probability: the given group is the bottom of the fraction. Easy: of those in one column,
    the fraction in one row. Medium: 'given that' with one row or column; a grouped table limited to a range (of those
    at least 20, the fraction at least 30); or the group whose count is closest to a fraction of a column total. Hard:
    the condition covers several columns ('sports or music', 'did not choose art'); a table of proportions; counts
    that come from a story (rows times seats per row); or a rounded percent. Every question offers the flipped
    condition and the grand-total version as wrong answers."""
    fam = "cond_prob"
    if kind == "range":
        g = rng.choice(PROB_GROUPED)
        e = g["edges"]
        counts = [rng.randint(2, 15) for _ in range(len(e) - 1)]
        N = sum(counts)
        a = rng.randint(1, len(counts) - 2)  # the given group: at least e[a]
        b = rng.randint(a + 1, len(counts) - 1)  # the asked part: at least e[b]
        top, bot = sum(counts[b:]), sum(counts[a:])
        labels = [
            f"{e[k]}–{e[k + 1] - 1}" if g["what"] == "age" else f"{e[k]} to {e[k + 1] - 1}" for k in range(len(counts))
        ]
        passage = "\n".join(
            [f"| {g['what'].title()} ({g['word']}) | Number of {g['units']} |", "|---|---|"]
            + [f"| {lab} | {c} |" for lab, c in zip(labels, counts, strict=True)]
        )
        stem = (
            f"{g['intro'].format(N=N)} One of the {g['units']} {g['who'].format(x=e[a])} is selected at random. What "
            f"is the probability that {g['this'].format(x=e[b])}?"
        )
        ans = F(top, bot)
        steps = [
            f"The given group is everyone at least {e[a]}: {' + '.join(str(c) for c in counts[a:])} = {bot}. That is "
            "the bottom of the fraction.",
            f"Of those, at least {e[b]}: {' + '.join(str(c) for c in counts[b:])} = {top}.",
            f"Probability: {ftext(top, bot)}.",
        ]
        mistakes = [
            (F(top, N), f"this divides by all {N} {g['units']} instead of only those at least {e[a]}"),
            (F(counts[b], bot), f"this counts only the {labels[b]} group on top"),
            (F(top, bot - top), f"this divides by those at least {e[a]} but under {e[b]}"),
            (F(top, counts[a]), f"this divides by the {labels[a]} group only"),
            (1 - ans, f"this is the probability of being under {e[b]}"),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    if kind == "story":
        st = rng.choice(STORIES)
        r1, k1 = rng.randint(10, 25), rng.choice([12, 15, 16, 20, 24])
        r2, k2 = rng.randint(4, 12), rng.choice([8, 10, 12, 15])
        n1, n2 = r1 * k1, r2 * k2
        s1, s2 = rng.randint(n1 // 3, n1 - 5), rng.randint(n2 // 3, n2 - 3)
        l1, l2 = st["locs"]
        th = st["thing"]
        say = st["say"].format(r1=r1, k1=k1, r2=r2, k2=k2, s1=num(s1), s2=num(s2))
        if rng.random() < 0.5:  # given where it is, the chance it was used
            ans = F(s2, n2)
            stem = f"{say} If one of the {th} {l2} is selected at random, what is the probability that it {st['act']}?"
            steps = [
                f"The given group is every one of the {th} {l2}: {r2} × {k2} = {num(n2)}.",
                f"Of those, {num(s2)} {st['act_pl']}: {ftext(s2, n2)}.",
            ]
            mistakes = [
                (F(s2, s1 + s2), f"this divides by all the {th} that {st['act_pl']}, which flips the condition"),
                (F(s2, n1 + n2), f"this divides by all the {th} in both parts"),
                (F(s2, r2 * 10), f"this divides by {r2 * 10} instead of {r2} × {k2}"),
                (F(n2 - s2, n2), "this is the probability that it did not"),
            ]
        else:  # given that it was used, the chance of where it is
            ans = F(s2, s1 + s2)
            stem = (
                f"{say} If one of the {th} that {st['act_pl']} is selected at random, what is the probability that "
                f"it is {l2}?"
            )
            steps = [
                f"The given group is every one of the {th} that {st['act_pl']}: {num(s1)} + {num(s2)} = "
                f"{num(s1 + s2)}.",
                f"Of those, {num(s2)} are {l2}: {ftext(s2, s1 + s2)}.",
            ]
            mistakes = [
                (F(s2, n2), f"this divides by all the {th} {l2}, which flips the condition"),
                (F(s2, n1 + n2), f"this divides by all the {th} in both parts"),
                (F(n2, n1 + n2), f"this is the share of all the {th} that are {l2}"),
                (F(s1, s1 + s2), f"this is the probability that it is {l1}"),
            ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "closest":
        t = _table(rng, AGE_TABLE, nrows=4, ncols=2, lo=6, hi=60)
        rows, cols = t.rows, t.cols
        j = rng.randrange(2)
        frac_ = rng.choice([F(1, 4), F(1, 3), F(2, 5)])
        target = frac_ * t.C(j)
        gaps = [abs(t.cells[r][j] - target) for r in range(4)]
        best = min(range(4), key=lambda r: gaps[r])
        if sorted(gaps)[1] - gaps[best] < t.C(j) / 20:
            return None
        # the trap: the group in which about that fraction of its own people are in the column
        rowtrap = min(range(4), key=lambda r: abs(t.cells[r][j] / t.R(r) - frac_))
        if rowtrap == best or abs(t.cells[rowtrap][j] / t.R(rowtrap) - frac_) > F(1, 20):
            return None
        key = rows[best][0]
        stem = (
            f"{_tintro(t)} For which age group is the number of people {cols[j][3]} closest to {num(frac_)} of the "
            f"total number of people {cols[j][3]}?"
        )
        steps = [
            f"The {cols[j][0]} column total is {num(t.C(j))}, and {num(frac_)} of it is {show(target)}.",
            "Column: " + "; ".join(f"{r[0]}: {num(t.cells[k][j])}" for k, r in enumerate(rows)) + ".",
            f"The count closest to {show(target)} is {num(t.cells[best][j])}, in the {key} row.",
        ]
        wrong = []
        for r in range(4):
            if r == best:
                continue
            why = (
                f"its count, {num(t.cells[r][j])}, is about {num(frac_)} of its own row total, {num(t.R(r))}, but the "
                f"question compares each count with {num(frac_)} of the {cols[j][0]} column total"
                if r == rowtrap
                else f"its count, {num(t.cells[r][j])}, is farther from {show(target)}"
            )
            wrong.append((rows[r][0], why))
        return ptxt(fam, level, stem, key, steps, wrong, passage=t.md(), fixed_choices=[r[0] for r in rows])
    if kind == "props":
        ctx = rng.choice([c for c in PROB_TABLES if len(c["cols"]) >= 2])
        nr, nc = 2, 2 if ctx["cols"][1][0] == "Not a member" else min(rng.choice([2, 3]), len(ctx["cols"]))
        cells = [[Fraction(rng.randint(2, 12) * 2, 100) for _ in range(nc)] for _ in range(nr)]
        if sum(sum(r) for r in cells) >= 1:
            return None
        cells[-1][-1] += 1 - sum(sum(r) for r in cells)  # the proportions add up to 1
        t = Table2(ctx, cells)
        i, j = rng.randrange(nr), rng.randrange(nc)
        ans = F(t.cells[i][j], t.R(i))
        if ans.denominator > 20:
            return None
        passage = t.md(show=dec)
        stem = (
            f"{_tintro(t, count=False)} Each entry is the proportion of all the {ctx['units']} in that category. If "
            f"one of the {ctx['units']} {t.rows[i][3]} is selected at random, what is the probability that the "
            f"{ctx['unit']} {t.cols[j][1]}?"
        )
        steps = [
            f"The given group's proportion is the {t.rows[i][0]} row total, {dec(t.R(i))}.",
            f"Probability: {dec(t.cells[i][j])} ÷ {dec(t.R(i))} = {num(ans)}.",
        ]
        mistakes = [
            (t.cells[i][j], "this is the proportion of all the " + ctx["units"] + ", not of the given row"),
            (F(t.cells[i][j], t.C(j)), f"this divides by the {t.cols[j][0]} column, which flips the condition"),
            (t.R(i), "this is the row's share of everyone"),
            (1 - ans, "this is the probability of the other column" + ("s" if nc > 2 else "")),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=passage)
    t = _table(rng)
    ctx, rows, cols = t.ctx, t.rows, t.cols
    u, us = ctx["unit"], ctx["units"]
    i, j = rng.randrange(len(rows)), rng.randrange(len(cols))
    c_ = t.cells[i][j]
    if kind == "col":
        stem = f"{_tintro(t)} Of the {us} {cols[j][3]}, what fraction {rows[i][2]}?"
        ans = F(c_, t.C(j))
        steps = [
            f"The given group is the {cols[j][0]} column: {num(t.C(j))} {us}.",
            f"Of those, {num(c_)} {rows[i][2]}: {ftext(c_, t.C(j))}.",
        ]
        mistakes = [
            (F(c_, t.R(i)), f"this divides by the {rows[i][0]} row total, which flips the condition"),
            (F(c_, t.G), "this divides by the grand total instead of the given group"),
            (F(t.C(j) - c_, t.C(j)), f"this is the fraction that are not {rows[i][3]}"),
            (F(t.C(j), t.G), f"this is the fraction of all {us} who are in the {cols[j][0]} column"),
        ]
        return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md())
    if kind in ("given", "pct"):
        by_row = rng.random() < 0.5
        if by_row:  # (singular, group phrase, asked singular, asked plural)
            giv, group, ask, ask_pl = rows[i][1], rows[i][3], cols[j][1], cols[j][2]
            bot, flip, flipname = t.R(i), t.C(j), f"the {cols[j][0]} column"
        else:
            giv, group, ask, ask_pl = cols[j][1], cols[j][3], rows[i][1], rows[i][2]
            bot, flip, flipname = t.C(j), t.R(i), f"the {rows[i][0]} row"
        ans = F(c_, bot)
        steps = [
            f"The given group is the {'row' if by_row else 'column'} for {(rows[i] if by_row else cols[j])[0]}: "
            f"{num(bot)} {us}.",
            f"Of those, {num(c_)} {ask_pl}: {ftext(c_, bot)}.",
        ]
        mistakes = [
            (F(c_, flip), f"this divides by {flipname} total, which flips the condition"),
            (F(c_, t.G), "this divides by the grand total instead of the given group"),
            (F(bot - c_, bot), "this is the probability of the rest of the given group"),
            (F(bot, t.G), "this is the probability of the given group itself"),
        ]
        if kind == "given":
            stem = (
                f"{_tintro(t)} Given that {a_or_an(u)} {u} selected at random {giv}, what is the probability that the "
                f"{u} {ask}?"
            )
            return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md())
        p = 100 * ans
        if (p * 100).denominator == 1 or near_tie(p, 0):  # a percent that needs rounding
            return None
        mc = (
            f"{_tintro(t)} Of the {us} {group}, which of the following is closest to the percent of them that {ask_pl}?"
        )
        spr = f"{_tintro(t)} Of the {us} {group}, p% {ask_pl}. To the nearest whole number, what is the value of p?"
        stem, extra = as_percent(fmt, mc, spr)
        steps.append(f"As a percent: {num(c_)} ÷ {num(bot)} × 100 ≈ {dec(rnd(p, 2))}.")
        pm = [(100 * v, w.replace("probability", "percent")) for v, w in mistakes]
        return numeric(fam, level, fmt, stem, p, steps, pm, places=0, gap=0.08, skill=PROB, passage=t.md(), **extra)
    # kind == "multi": the condition covers two columns (or "not" one column)
    if len(cols) < 3:
        return None
    k = rng.choice([c for c in range(3) if c != j])
    keep_ = [c for c in range(3) if c != k]  # the given group: every column but k
    phrase = cols[k][4] if rng.random() < 0.5 else f"{cols[keep_[0]][1]} or {cols[keep_[1]][1]}"
    top = sum(t.cells[i][c] for c in keep_)
    bot = sum(t.C(c) for c in keep_)
    ans = F(top, bot)
    stem = (
        f"{_tintro(t)} Given that {a_or_an(u)} {u} selected at random {phrase}, what is the probability that the "
        f"{u} {rows[i][1]}?"
    )
    steps = [
        f"The given group is the {cols[keep_[0]][0]} and {cols[keep_[1]][0]} columns together: {num(t.C(keep_[0]))} + "
        f"{num(t.C(keep_[1]))} = {num(bot)}.",
        f"Of those, the {rows[i][0]} row has {num(t.cells[i][keep_[0]])} + {num(t.cells[i][keep_[1]])} = {num(top)}.",
        f"Probability: {ftext(top, bot)}.",
    ]
    mistakes = [
        (F(top, t.R(i)), f"this divides by the {rows[i][0]} row total, which flips the condition"),
        (F(top, t.G), "this divides by the grand total instead of the given group"),
        (F(t.cells[i][keep_[0]], bot), f"this adds only the {cols[keep_[0]][0]} cell on top"),
        (F(t.cells[i][keep_[0]], t.C(keep_[0])), f"this uses only the {cols[keep_[0]][0]} column"),
        (F(t.cells[i][k], t.C(k)), f"this uses the {cols[k][0]} column, the one left out"),
    ]
    return prob_item(fam, level, fmt, stem, ans, steps, mistakes, passage=t.md())


VARIANTS["cond_prob"] = {
    "easy": [("col", 1, 0.15)],
    "medium": [("given", 1.2, 0.2), ("range", 1, 0.25), ("closest", 0.7, 0.0)],
    "hard": [("multi", 1, 0.6), ("props", 0.8, 0.5), ("story", 0.8, 0.6), ("pct", 0.8, 0.6)],
}


# ----------------------------------------------------------------------------- 4. working backward from a probability

BACK = [  # (situation, question, the other group)
    (
        "A bag contains {N} marbles. If one marble is selected at random, the probability that it is red is {p}.",
        "What is the number of red marbles in the bag?",
        "marbles that are not red",
    ),
    (
        "A raffle sold {N} tickets. If one ticket is drawn at random, the probability that it was bought by a student "
        "is {p}.",
        "What is the number of tickets that were bought by students?",
        "tickets bought by others",
    ),
    (
        "A packet holds {N} seeds. If one seed is chosen at random, the probability that it is a sunflower seed "
        "is {p}.",
        "What is the number of sunflower seeds in the packet?",
        "other seeds",
    ),
]


def prob_backward(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "prob_backward", level, fmt)
    item = retry(_prob_backward, rng, level, fmt, kind)
    item.variant = kind
    return item


def _prob_backward(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 4: from a probability back to a count. Easy: probability × total. Medium: two probabilities, so the third
    group is the total minus the other two. Hard: a missing table cell from a 'given that' probability (the given
    row's total comes first), or a probability applied to a large total with rounding."""
    fam = "prob_backward"
    if kind == "times":
        say, what, other = rng.choice(BACK)
        N = rng.choice([20, 25, 40, 50, 60, 80, 120, 150, 200])
        p = rng.choice([F(1, 4), F(2, 5), F(3, 10), F(3, 5), F(7, 20), F(3, 4), F(1, 5)])
        if (N * p).denominator != 1 or 100 * p == N:
            return None
        ans = N * p
        ptxt_ = dec(p) if rng.random() < 0.5 else num(p)
        stem = f"{say.format(N=num(N), p=ptxt_)} {what}"
        steps = [f"Number = probability × total = {ptxt_} × {num(N)} = {num(ans)}."]
        mistakes = [
            (N - ans, f"this is the number of {other}"),
            (100 * p, "this multiplies the probability by 100 instead of by the total"),
            (F(N, p), "this divides the total by the probability"),
            (N * p * 2, "this doubles the answer"),
        ]
        return pcount(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "third":
        N = rng.choice([40, 60, 80, 120, 160, 200, 240])
        p1, p2 = rng.sample([F(1, 4), F(1, 5), F(3, 10), F(2, 5), F(1, 8), F(3, 8), F(1, 10)], 2)
        if p1 + p2 >= 1 or (N * p1).denominator != 1 or (N * p2).denominator != 1:
            return None
        a, b = N * p1, N * p2
        ans = N - a - b
        if ans in (a, b):
            return None
        x, y, z = rng.choice([("red", "blue", "green"), ("strawberry", "lemon", "grape"), ("silver", "gold", "black")])
        thing = {"red": "marbles", "strawberry": "candies", "silver": "keys"}[x]
        stem = (
            f"A jar contains {num(N)} {thing}, and each one is {x}, {y}, or {z}. If one is selected at random, the "
            f"probability that it is {x} is {num(p1)}, and the probability that it is {y} is {num(p2)}. What is the "
            f"number of {z} {thing} in the jar?"
        )
        steps = [
            f"{x.title()}: {num(p1)} × {num(N)} = {num(a)}. {y.title()}: {num(p2)} × {num(N)} = {num(b)}.",
            f"{z.title()}: {num(N)} {MINUS} {num(a)} {MINUS} {num(b)} = {num(ans)}.",
        ]
        mistakes = [
            (a + b, f"this is the number of {x} and {y} {thing} together"),
            (a, f"this is the number of {x} {thing}"),
            (N - a, f"this subtracts only the {x} {thing}"),
            (100 * (1 - p1 - p2), "this is the percent that are " + z + ", not the number"),
        ]
        return pcount(fam, level, fmt, stem, ans, steps, mistakes)
    if kind == "round":
        N = rng.randint(4001, 89999)
        if N % 10 == 0:
            return None
        p = F(rng.randint(12, 88), 100)
        exact = N * p
        if exact.denominator == 1 or near_tie(exact, 0):
            return None
        many, one, who, does, do, dont = rng.choice(
            [
                ("adults in a city", "adult", "who", "owns a bicycle", "own a bicycle", "do not own a bicycle"),
                ("households in a county", "household", "that", "has a dog", "have a dog", "do not have a dog"),
                (
                    "students in a school district",
                    "student",
                    "who",
                    "walks to school",
                    "walk to school",
                    "do not walk to school",
                ),
            ]
        )
        short = many.split(" in ")[0]
        head = f"There are {num(N)} {many}. The probability that a randomly selected {one} {does} is {dec(p)}."
        if fmt == "mcq":
            stem = f"{head} Which of the following is closest to the number of {short} {who} {do}?"
        else:
            stem = f"{head} What is the expected number of {short} {who} {do}, to the nearest whole number?"
        steps = [f"Expected number = probability × total: {dec(p)} × {num(N)} = {dec(exact)}."]
        mistakes = [
            (N - exact, f"this is the number {who} {dont}"),
            (exact * 10, "this moves the decimal point one place too far"),
            (exact / 10, "this moves the decimal point one place the wrong way"),
            (N - 100 * p, "this subtracts the probability, as a percent, from the total"),
        ]
        return numeric(fam, level, fmt, stem, exact, steps, mistakes, places=0, gap=0.05, skill=PROB)
    # kind == "cell": a missing cell from a "given that" probability
    t = _table(rng, nrows=rng.randint(2, 3), ncols=rng.choice([2, 3]), lo=3, hi=30)
    ctx, rows, cols = t.ctx, t.rows, t.cols
    if len(cols) < 2:
        return None
    i = rng.randrange(len(rows))
    j, k = rng.sample(range(len(cols)), 2)  # j: the column in the probability; k: the missing cell
    if rng.random() < 0.5:  # the probability is about x's own column, so x is on both sides
        j = k
    p = F(t.cells[i][j], t.R(i))
    if p.denominator > 12 or p.numerator == p.denominator:
        return None
    x = t.cells[i][k]
    u = ctx["unit"]
    stem = (
        f"{_tintro(t, count=False)} One count is missing and is shown as x. If one of the {ctx['units']} "
        f"{rows[i][3]} is selected at random, the probability that the {u} {cols[j][1]} is {num(p)}. What is the "
        "value of x?"
    )
    passage = t.md(totals=False, mark=("cell", i, k))
    others = t.R(i) - x
    if j == k:
        a, b = p.numerator, p.denominator
        steps = [
            f"The given group is the {rows[i][0]} row, and x is in it: the row total is x + {num(others)}.",
            f"x ÷ (x + {num(others)}) = {num(p)}, so {b}x = {a}x + {num(a * others)}, and "
            + (f"x = {num(x)}." if b - a == 1 else f"{b - a}x = {num(a * others)}."),
        ]
        if b - a > 1:
            steps.append(f"x = {num(a * others)} ÷ {b - a} = {num(x)}.")
        mistakes = [
            (p * others, f"this takes {num(p)} of the other {num(others)} in the row, but the row total includes x"),
            (others, f"this is the total of the other cells in the {rows[i][0]} row"),
            (others / p, f"this divides the other {num(others)} by {num(p)}, as if they were the {cols[k][0]} cell"),
            (t.R(i), f"this is the whole {rows[i][0]} row, x included"),
            (others * (1 - p) / p, f"this flips {num(p)} to {num(1 - p)} ÷ {num(p)}"),
            (a, f"this takes x to be {a}, the top of {num(p)}"),
            (F(a * others, a + b), f"this adds {a}x to {b}x instead of subtracting it"),
        ]
        return pcount(fam, level, fmt, stem, x, steps, mistakes, passage=passage)
    steps = [
        f"The given group is the {rows[i][0]} row. Its {cols[j][0]} cell is {num(t.cells[i][j])}, and that is {num(p)} "
        f"of the row, so the row total is {num(t.cells[i][j])} ÷ {num(p)} = {num(t.R(i))}.",
        f"x = {num(t.R(i))} {MINUS} {num(others)} = {num(x)}.",
    ]
    a, b = p.numerator, p.denominator
    mistakes = [
        (t.R(i), f"this is the whole {rows[i][0]} row; subtract the other cells in the row"),
        (t.R(i) - t.cells[i][j], f"this subtracts only the {cols[j][0]} cell"),
        (
            t.cells[i][j] * b - others,
            f"this multiplies {num(t.cells[i][j])} by {b}, the bottom of {num(p)}, instead of dividing by {num(p)}, "
            "to get the row total",
        ),
        (x + t.cells[i][j], f"this adds the {cols[j][0]} cell to x"),
    ]
    if len(cols) == 2:
        mistakes.insert(
            1, (b - a, f"this treats {num(p)} as {a} out of {b} {ctx['units']}, but the row has {num(t.R(i))}")
        )
    return pcount(fam, level, fmt, stem, x, steps, mistakes, passage=passage)


VARIANTS["prob_backward"] = {
    "easy": [("times", 1, 0.15)],
    "medium": [("third", 1, 0.65)],
    "hard": [("cell", 1.2, 0.65), ("round", 1, 0.65)],
}

PROB_FAMILIES = {
    "prob_counts": prob_counts,
    "table_prob": table_prob,
    "cond_prob": cond_prob,
    "prob_backward": prob_backward,
}


# ============================================================================= skill 6: inference from samples

INFER = "Inference from sample statistics and margin of error"


def icount(family, level, fmt, stem, exact, steps, mistakes, **kw) -> MathItem | None:
    """A whole-number estimate (people, trees, votes): whole-number wrong answers only."""
    mistakes = [(v, w) for v, w in mistakes if Fraction(v).denominator == 1]
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=INFER, **kw)


def inum(family, level, fmt, stem, exact, steps, mistakes, **kw) -> MathItem | None:
    """A measurement or a percent (a plausible value, a margin of error)."""
    return numeric(family, level, fmt, stem, exact, steps, mistakes, skill=INFER, **kw)


def itxt(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=INFER, **kw)


def cap(s: str) -> str:
    return s[0].upper() + s[1:]


def d1(v) -> str:
    """A measurement with one decimal place, as the samples report it: 31.4, 32.0."""
    return f"{float(v):.1f}"


# ----------------------------------------------------------------------------- 1. estimating a total from a sample

SAMPLE_SETS = [  # a random sample from a larger group; how many in the sample have the trait
    dict(
        pop="residents of a town",
        popthe="residents of the town",
        units="residents",
        rel="who",
        how="surveyed",
        yes="support building a new library",
        no="do not support building a new library",
        said="said they support building a new library",
        N=(1500, 40000),
    ),
    dict(
        pop="students at a high school",
        popthe="students at the school",
        units="students",
        rel="who",
        how="surveyed",
        yes="plan to attend the spring concert",
        no="do not plan to attend the spring concert",
        said="said they plan to attend the spring concert",
        N=(600, 3000),
    ),
    dict(
        pop="trees in a state forest",
        popthe="trees in the forest",
        units="trees",
        rel="that",
        how="checked",
        yes="have a fungus on their bark",
        no="do not have the fungus",
        said="had a fungus on their bark",
        N=(4000, 60000),
    ),
    dict(
        pop="light bulbs made at a factory in one week",
        popthe="light bulbs made that week",
        units="light bulbs",
        rel="that",
        how="tested",
        yes="are defective",
        no="are not defective",
        said="were defective",
        N=(5000, 80000),
    ),
    dict(
        pop="households in a county",
        popthe="households in the county",
        units="households",
        rel="that",
        how="surveyed",
        yes="have a dog",
        no="do not have a dog",
        said="said they have a dog",
        N=(3000, 60000),
    ),
    dict(
        pop="registered voters in a city",
        popthe="registered voters in the city",
        units="registered voters",
        rel="who",
        how="surveyed",
        yes="favor the new bus plan",
        no="do not favor the new bus plan",
        said="said they favor the new bus plan",
        N=(5000, 90000),
    ),
]

MEAN_SETS = [  # a random sample of units, each counted or weighed: the mean per unit times the number of units
    dict(
        intro="A farmer grows corn in {U} plots of equal size. She randomly selected {n} of the plots and counted the "
        "corn plants in each one.",
        head=("Plot", "Number of corn plants"),
        lo=40,
        hi=90,
        q="the total number of corn plants in all {U} plots",
        per="plot",
        pers="plots",
    ),
    dict(
        intro="A beekeeper has {U} hives. She randomly selected {n} of the hives and weighed the honey from each one.",
        head=("Hive", "Honey (pounds)"),
        lo=20,
        hi=60,
        q="the total weight of honey, in pounds, from all {U} hives",
        per="hive",
        pers="hives",
    ),
    dict(
        intro="A warehouse holds {U} boxes of books. A worker randomly selected {n} of the boxes and counted the "
        "books in each one.",
        head=("Box", "Number of books"),
        lo=18,
        hi=48,
        q="the total number of books in all {U} boxes",
        per="box",
        pers="boxes",
    ),
    dict(
        intro="A tomato farm has {U} rows of plants. A worker randomly selected {n} of the rows and counted the ripe "
        "tomatoes in each one.",
        head=("Row", "Number of ripe tomatoes"),
        lo=30,
        hi=95,
        q="the total number of ripe tomatoes in all {U} rows",
        per="row",
        pers="rows",
    ),
]

SAMPLE_TABLES = [  # a sample table whose cells must be added first
    dict(
        intro="A random sample of {n} of the {N} students at a school were asked to name their favorite school "
        "lunch. The results are shown in the table.",
        head=("Favorite lunch", "Number of students"),
        cats=[("Pizza", "pizza"), ("Tacos", "tacos"), ("Salad", "salad"), ("Pasta", "pasta")],
        q="the number of the {N} students at the school whose favorite lunch is {a} or {b}",
        units="students",
        N=(800, 3000),
    ),
    dict(
        intro="A random sample of {n} of the {N} employees at a company were asked how they usually get to work. "
        "The results are shown in the table.",
        head=("Way to work", "Number of employees"),
        cats=[("Car", "drive"), ("Bus", "take the bus"), ("Train", "take the train"), ("Bike", "bike")],
        q="the number of the {N} employees at the company who usually {a} or {b} to work",
        units="employees",
        N=(1000, 9000),
    ),
    dict(
        intro="A biologist caught a random sample of {n} of the {N} fish in a pond, recorded the kind of each fish, "
        "and released it. The results are shown in the table.",
        head=("Kind of fish", "Number of fish"),
        cats=[("Bass", "bass"), ("Perch", "perch"), ("Trout", "trout"), ("Catfish", "catfish")],
        q="the number of the {N} fish in the pond that are {a} or {b}",
        units="fish",
        N=(1000, 8000),
    ),
    dict(
        intro="A random sample of {n} of the {N} residents of a town were asked which new feature they would most "
        "like at the town park. The results are shown in the table.",
        head=("New feature", "Number of residents"),
        cats=[("Trails", "trails"), ("Playground", "a playground"), ("Pool", "a pool"), ("Garden", "a garden")],
        q="the number of the {N} residents of the town who would most like {a} or {b}",
        units="residents",
        N=(2000, 30000),
    ),
]

REP_SETS = [  # one representative group gives the fraction; the number of groups times the average size, the total
    dict(
        whole="an orchard",
        wholethe="the orchard",
        groups="rows",
        group="row",
        items="trees",
        rel="that",
        had="had a disease",
        without="trees in the orchard without the disease",
        S=(30, 60),
        G=(40, 120),
    ),
    dict(
        whole="a warehouse",
        wholethe="the warehouse",
        groups="pallets",
        group="pallet",
        items="boxes",
        rel="that",
        had="were damaged",
        without="undamaged boxes in the warehouse",
        S=(24, 60),
        G=(30, 90),
    ),
    dict(
        whole="a school district",
        wholethe="the school district",
        groups="classrooms",
        group="classroom",
        items="students",
        rel="who",
        had="said they walk to school",
        without="students in the district who do not walk to school",
        S=(22, 34),
        G=(60, 200),
    ),
    dict(
        whole="a greenhouse",
        wholethe="the greenhouse",
        groups="trays",
        group="tray",
        items="seedlings",
        rel="that",
        had="had yellow leaves",
        without="seedlings in the greenhouse without yellow leaves",
        S=(36, 72),
        G=(50, 150),
    ),
]

POLLS = [  # (the vote, the two sides, what a voter for each side says, whose voters, what they are called)
    (
        "A town is holding an election for mayor.",
        ("Ramos", "Chen"),
        ("will vote for Ramos", "will vote for Chen"),
        "town's",
        "voters",
    ),
    (
        "A town is holding an election for mayor.",
        ("Patel", "Novak"),
        ("will vote for Patel", "will vote for Novak"),
        "town's",
        "voters",
    ),
    (
        "A school is voting on a new mascot: the Hawks or the Wolves.",
        ("the Hawks", "the Wolves"),
        ("will vote for the Hawks", "will vote for the Wolves"),
        "school's",
        "students",
    ),
    (
        "A city is voting on whether to build a new stadium.",
        ("the yes side", "the no side"),
        ("will vote yes", "will vote no"),
        "city's",
        "voters",
    ),
]


def _sample_numbers(rng, s, level):
    """n sampled, k with the trait (k/n a friendly fraction), N in the whole group, and the estimate N·k/n."""
    n = rng.choice([20, 25, 40, 50, 80, 100, 200, 250, 400, 500])
    k = rng.randint(max(2, n // 20), n * 3 // 4)
    f = F(k, n)
    if f.denominator not in (2, 4, 5, 10, 20, 25, 50):
        return None
    lo, hi = s["N"]
    if level == "easy":
        hi = min(hi, 6000)
    start = -(-max(lo, 10 * n) // 100) * 100
    if start > hi:
        return None
    N = rng.randrange(start, hi + 1, 100)
    est = N * f
    if est.denominator != 1 or N <= 10 * n:
        return None
    return n, k, f, N, est


def sample_estimate(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "sample_estimate", level, fmt)
    item = retry(_sample_estimate, rng, level, fmt, kind)
    item.variant = kind
    return item


def _sample_estimate(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1: estimate how many in the whole group have the trait. Easy: the sample fraction times the group size,
    or the mean per sampled unit times the number of units. Medium: add cells from a sample table first, pick "best
    estimate" over "exactly," or pick the range holding the estimate. Hard: the group without the trait from one
    representative group given as a rounded percent, or the expected winning margin of an election."""
    fam = "sample_estimate"
    if kind in ("frac", "statement"):
        s = rng.choice(SAMPLE_SETS)
        got = _sample_numbers(rng, s, level)
        if got is None:
            return None
        n, k, f, N, est = got
        units, rel, yes = s["units"], s["rel"], s["yes"]
        p = 100 * f
        as_pct = kind == "frac" and p.denominator == 1 and rng.random() < 0.4
        head = f"A random sample of {num(n)} of the {num(N)} {s['pop']} was {s['how']}, and " + (
            f"{num(p)}% of them {s['said']}." if as_pct else f"{num(k)} of them {s['said']}."
        )
        frac_step = (
            f"The sample shows {num(p)}% of the {units} {rel} {yes}."
            if as_pct
            else f"In the sample, {num(k)} of the {num(n)} {units} {yes}: {ftext(k, n)}."
        )
        steps = [
            frac_step,
            f"Best estimate for all {num(N)}: {num(p) + '%' if as_pct else num(f)} × {num(N)} = {num(est)}.",
        ]
        if kind == "statement":
            the = f"the {num(N)} {s['popthe']}"
            key = f"The best estimate is that {num(est)} of {the} {yes}."
            others = [
                (f"The best estimate is that {num(k)} of {the} {yes}.", f"{num(k)} is the number in the sample"),
                (
                    f"The best estimate is that {num(N - est)} of {the} {yes}.",
                    f"{num(N - est)} is the best estimate of the number {rel} {s['no']}",
                ),
                (
                    f"The best estimate is that {num(p)} of {the} {yes}.",
                    f"{num(p)}% is the percent of the sample, not a number of {units}",
                ),
            ]
            others = [o for o in others if o[0] != key]
            if len({o[0] for o in others}) < len(others) or len(others) < 2:
                return None
            wrong = [
                (
                    f"Exactly {num(est)} of {the} {yes}.",
                    f"most of the {num(N)} {units} were not {s['how']}, so the sample gives a best estimate, not an "
                    "exact count",
                )
            ] + rng.sample(others, 2)
            stem = f"{head} Based on the sample, which of the following is the most appropriate conclusion?"
            return itxt(fam, level, stem, key, steps, wrong)
        stem = (
            f"{head} Based on the sample, what is the best estimate of the number of the {num(N)} {units} {rel} {yes}?"
        )
        mistakes = [
            (n * f, f"{num(n * f)} is the number in the sample, not the estimate for all {num(N)}"),
            (N - n, f"this is the number of {units} {rel} were not in the sample"),
            (N - est, f"this is the best estimate of the number {rel} {s['no']}"),
            (p, f"this is the percent of the sample, not a number of {units}"),
        ]
        if not as_pct and k < n - k:
            why = f"this divides by the {num(n - k)} in the sample {rel} {s['no']} instead of by all {num(n)}"
            mistakes.append((F(k * N, n - k), why))
        return icount(fam, level, fmt, stem, est, steps, mistakes)

    if kind == "mean":
        s = rng.choice(MEAN_SETS)
        n = 5
        vals = rng.sample(range(s["lo"], s["hi"] + 1), n)
        if sum(vals) % n:
            return None
        mean = sum(vals) // n
        srt = sorted(vals)
        lo_v, mid, hi_v = srt[0], srt[2], srt[-1]
        if len({mean, mid}) < 2:
            return None
        U = rng.randrange(20, 401, 5 if rng.random() < 0.5 else 1)
        est = mean * U
        intro = s["intro"].format(U=num(U), n=n)
        passage = "\n".join(
            [f"| {s['head'][0]} | {s['head'][1]} |", "|---|---|"] + [f"| {i} | {v} |" for i, v in enumerate(vals, 1)]
        )
        stem = (
            f"{intro} The results are shown in the table. Based on the sample, what is the best estimate of "
            f"{s['q'].format(U=num(U))}?"
        )
        steps = [
            f"Mean of the sample: ({' + '.join(str(v) for v in vals)}) ÷ {n} = {sum(vals)} ÷ {n} = {mean} per "
            f"{s['per']}.",
            f"Best estimate for all {num(U)} {s['pers']}: {mean} × {num(U)} = {num(est)}.",
        ]
        mistakes = [
            (mid * U, f"this uses the middle value, {mid}, instead of the mean"),
            (lo_v * U, f"this uses the smallest value, {lo_v}, instead of the mean"),
            (hi_v * U, f"this uses the largest value, {hi_v}, instead of the mean"),
            (sum(vals), f"this is the total for the {n} sampled {s['pers']} only"),
            (sum(vals) * U, f"this multiplies the sample's total, {sum(vals)}, instead of its mean, by {num(U)}"),
            (mean, f"this is the mean for one {s['per']}, not the total for all {num(U)}"),
        ]
        return icount(fam, level, fmt, stem, est, steps, mistakes, passage=passage)

    if kind == "table":
        s = rng.choice(SAMPLE_TABLES)
        n = rng.choice([40, 50, 60, 80, 100, 120, 150, 200])
        cuts = sorted(rng.sample(range(3, n - 2), 3))
        counts = [cuts[0], cuts[1] - cuts[0], cuts[2] - cuts[1], n - cuts[2]]
        if min(counts) < 3:
            return None
        i, j = sorted(rng.sample(range(4), 2))
        both = counts[i] + counts[j]
        lo, hi = s["N"]
        start = -(-max(lo, 10 * n) // 100) * 100
        if start > hi:
            return None
        N = rng.randrange(start, hi + 1, 100)
        est = F(both * N, n)
        if est.denominator != 1:
            return None
        cats = s["cats"]
        passage = "\n".join(
            [f"| {s['head'][0]} | {s['head'][1]} |", "|---|---|"]
            + [f"| {c[0]} | {v} |" for c, v in zip(cats, counts, strict=True)]
        )
        a, b = cats[i][1], cats[j][1]
        stem = (
            f"{s['intro'].format(n=num(n), N=num(N))} Based on the sample, what is the best estimate of "
            f"{s['q'].format(N=num(N), a=a, b=b)}?"
        )
        steps = [
            f"Add the two rows: {counts[i]} + {counts[j]} = {both} of the {n} in the sample.",
            f"That is {ftext(both, n)} of the sample. Best estimate for all {num(N)}: {num(F(both, n))} × {num(N)} = "
            f"{num(est)}.",
        ]
        mistakes = [
            (F(counts[i] * N, n), f"this counts only the {cats[i][0]} row"),
            (F(counts[j] * N, n), f"this counts only the {cats[j][0]} row"),
            (both, f"{both} is the number in the sample, not the estimate for all {num(N)}"),
            (N - est, "this is the best estimate for the other two rows"),
            (N - F(counts[i] * N, n), f"this is the best estimate for every row except {cats[i][0]}"),
            (F(100 * both, n), f"this is the percent of the sample, not a number of {s['units']}"),
        ]
        return icount(fam, level, fmt, stem, est, steps, mistakes, passage=passage)

    if kind == "range":  # less friendly numbers, so the question asks which range holds the estimate
        s = rng.choice(SAMPLE_SETS)
        n = rng.choice([120, 150, 160, 180, 240, 300, 360])
        k = rng.randint(n // 10, n * 7 // 10)
        lo, hi = s["N"]
        if max(lo, 10 * n) > hi:
            return None
        N = rng.randrange(max(lo, 10 * n), hi + 1, 10)
        est = F(k * N, n)
        if est.denominator == 1:
            return None
        w = next((w for w in (100, 200, 250, 500, 1000, 2000, 2500, 5000, 10_000) if 3 <= est / w <= 8), None)
        if w is None:
            return None
        pos = est / w - math.floor(est / w)
        if not 0.1 <= pos <= 0.9:
            return None
        idx = rng.randrange(4)
        start = math.floor(est / w) - idx
        if start < 0:
            return None
        buckets = [(w * (start + t), w * (start + t + 1)) for t in range(4)]
        texts = [f"Between {num(a)} and {num(b)}" for a, b in buckets]
        units, rel, yes = s["units"], s["rel"], s["yes"]
        named = [
            (N - est, f"it holds about {num(round(N - est))}, the best estimate of the number {rel} {s['no']}"),
            (
                F(k * (N - n), n),
                f"it holds about {num(round(F(k * (N - n), n)))}, which applies the sample fraction "
                f"to only the {units} not in the sample",
            ),
        ]
        wrong = []
        for t, (a, b) in enumerate(buckets):
            if t == idx:
                continue
            why = next((w_ for v, w_ in named if a <= v < b), None)
            if why is None:
                side = "greater" if t < idx else "less"
                why = f"the best estimate, about {num(round(est))}, is {side} than every number in this range"
            wrong.append((texts[t], why))
        stem = (
            f"A random sample of {num(n)} of the {num(N)} {s['pop']} was {s['how']}, and {num(k)} of them {s['said']}. "
            f"Based on the sample, which of the following ranges contains the best estimate of the number of the "
            f"{num(N)} {units} {rel} {yes}?"
        )
        steps = [
            f"In the sample, {num(k)} of the {num(n)} {units} {yes}: {ftext(k, n)}.",
            f"Best estimate: {ftext(k, n).split(' = ')[-1]} × {num(N)} {eq(est)}.",
            f"{num(round(est))} is {texts[idx][0].lower() + texts[idx][1:]}.",
        ]
        return itxt(fam, level, stem, texts[idx], steps, wrong, fixed_choices=texts)

    if kind == "without":  # one representative group, given as a rounded percent; the group without the trait
        s = rng.choice(REP_SETS)
        S = rng.randint(*s["S"])
        G = rng.randint(*s["G"])
        k = rng.randint(max(2, S // 10), S * 2 // 5)
        exact_pct = F(100 * k, S)
        if (exact_pct * 10).denominator == 1:  # the percent must look messy, so the count has to be recovered
            return None
        pct = rnd(exact_pct, 1)
        back = pct * S / 100
        if round(back) != k or back.denominator == 1:
            return None
        ans = (S - k) * G
        items, group = s["items"], s["group"]
        stem = (
            f"{cap(s['whole'])} has {G} {s['groups']}, with an average of {S} {items} per {group}. In one {group} of "
            f"{S} {items}, which is considered representative of {s['wholethe']}, {dec(pct)}% of the {items} "
            f"{s['had']}. Based on this {group}, what is the best estimate of the number of {s['without']}?"
        )
        steps = [
            f"{dec(pct)}% of {S} is {dec(back)}, and a number of {items} must be a whole number, so {k} {items} in "
            f"the {group} {s['had']}.",
            f"Without: {S} {MINUS} {k} = {S - k} {items} in one {group}.",
            f"There are {G} {s['groups']} with an average of {S} {items} each, so the best estimate is "
            f"{S - k} × {G} = {num(ans)}.",
        ]
        mistakes = [
            (k * G, f"this is the best estimate of the number of {items} {s['rel']} {s['had']}"),
            (S * G, f"this is the number of all the {items}, with and without"),
            (F(S * G, 2), f"this is half of all the {items}; the {group} shows the actual share"),
            (S - k, f"this is the number in one {group} only"),
            (S * G - k, f"this subtracts only the {k} {items} in the one {group} from all {num(S * G)}"),
        ]
        return icount(fam, level, fmt, stem, ans, steps, mistakes)

    # kind == "win": the expected winning margin of a vote
    say, (A, B), (vA, vB), whose, voters = rng.choice(POLLS)
    n = rng.choice([200, 250, 400, 500, 800, 1000])
    undecided = rng.random() < 0.5
    a = rng.randint(n * 2 // 5, n * 3 // 5) if undecided else rng.randint(n * 11 // 20, n * 7 // 10)
    u = rng.randint(n // 20, n // 8) if undecided else 0
    b = n - a - u
    if b <= 0 or a <= b:
        return None
    N = rng.randrange(max(2000, 5 * n), 60_001, 100)
    lead = F((a - b) * N, n)
    if lead.denominator != 1 or F(a * N, n).denominator != 1:
        return None
    if undecided:
        poll = f"{num(a)} said they {vA}, {num(b)} said they {vB}, and the rest were undecided."
        q = (
            f"Based on the poll, what is the best estimate of how many more of the {num(N)} {voters} favor {A} "
            f"than favor {B}?"
        )
    else:
        poll = f"{num(a)} said they {vA}, and the rest said they {vB}."
        q = (
            f"Based on the poll, what is the best estimate of how many votes {A} would win by if all {num(N)} "
            f"{voters} vote?"
        )
    stem = f"{say} In a random poll of {num(n)} of the {whose} {num(N)} {voters}, {poll} {q}"
    steps = [
        f"In the poll: {A}, {num(a)} of {num(n)}; {B}, {num(b)} of {num(n)}.",
        f"Best estimates for all {num(N)}: {A}, {ftext(a, n).split(' = ')[-1]} × {num(N)} = {num(F(a * N, n))}; "
        f"{B}, {ftext(b, n).split(' = ')[-1]} × {num(N)} = {num(F(b * N, n))}.",
        f"Difference: {num(F(a * N, n))} {MINUS} {num(F(b * N, n))} = {num(lead)}.",
    ]
    mistakes = [
        (F(a * N, n), f"this is the best estimate of the votes for {A}, not the difference"),
        (a - b, f"{num(a - b)} is the difference in the poll, not among all {num(N)} {voters}"),
        (F(b * N, n), f"this is the best estimate of the votes for {B}"),
        (F(100 * (a - b), n), "this is the difference in percentage points, not in votes"),
        (F((a + b) * N, n), "this adds the two estimates instead of subtracting them"),
    ]
    if undecided and 2 * a > n:
        mistakes.insert(1, (F((2 * a - n) * N, n), f"this counts the undecided {voters} as voting for {B}"))
    return icount(fam, level, fmt, stem, lead, steps, mistakes)


VARIANTS["sample_estimate"] = {
    "easy": [("frac", 1.4, 0.25), ("mean", 1, 0.25)],
    "medium": [("table", 1, 0.3), ("statement", 0.8, 0.0), ("range", 0.8, 0.0)],
    "hard": [("without", 1.2, 0.3), ("win", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 2-4. margin of error

MOE_SETS = [  # an estimate (a mean or a percent) from a random sample, with a margin of error
    dict(
        kind="mean",
        intro="A biologist selected a random sample of {n} rainbow trout from a lake and measured the length of "
        "each one.",
        stat="The sample mean length was {est} centimeters",
        who="a biologist",
        units="rainbow trout",
        values="lengths",
        unit="centimeters",
        what="mean length",
        of="of all rainbow trout in the lake",
        ofa="of all rainbow trout in a certain lake",
        wider="of all fish in the lake",
        every="Every rainbow trout in the lake has a length between {lo} and {hi} centimeters.",
        most="Most rainbow trout in the lake have a length of {est} centimeters.",
        est=(25, 40),
        m=(4, 20),
        var="m",
        col="Sample mean length (centimeters)",
        mcol="Margin of error (centimeters)",
    ),
    dict(
        kind="mean",
        intro="A researcher selected a random sample of {n} tenth-grade students at a high school and asked how "
        "many hours each one sleeps on a school night.",
        stat="The sample mean was {est} hours",
        who="a researcher",
        units="tenth-grade students",
        values="answers",
        unit="hours",
        what="mean number of hours of sleep on a school night",
        of="of all tenth-grade students at the school",
        ofa="of all tenth-grade students at a certain high school",
        wider="of all students at the school",
        every="Every tenth-grade student at the school sleeps between {lo} and {hi} hours on a school night.",
        most="Most tenth-grade students at the school sleep {est} hours on a school night.",
        est=(6, 8),
        m=(2, 6),
        var="h",
        col="Sample mean (hours)",
        mcol="Margin of error (hours)",
    ),
    dict(
        kind="mean",
        intro="A farmer selected a random sample of {n} pumpkins from one field on her farm and weighed each one.",
        stat="The sample mean weight was {est} pounds",
        who="a farmer",
        units="pumpkins",
        values="weights",
        unit="pounds",
        what="mean weight",
        of="of all pumpkins in the field",
        ofa="of all pumpkins in one field on a farm",
        wider="of all pumpkins on the farm",
        every="Every pumpkin in the field weighs between {lo} and {hi} pounds.",
        most="Most pumpkins in the field weigh {est} pounds.",
        est=(9, 18),
        m=(3, 12),
        var="w",
        col="Sample mean weight (pounds)",
        mcol="Margin of error (pounds)",
    ),
    dict(
        kind="mean",
        intro="A transit agency selected a random sample of {n} riders of the city's Route 9 bus and asked how "
        "long each one's trip took.",
        stat="The sample mean trip time was {est} minutes",
        who="a transit agency",
        units="Route 9 riders",
        values="trip times",
        unit="minutes",
        what="mean trip time",
        of="of all Route 9 riders",
        ofa="of all riders of a city's Route 9 bus",
        wider="of all bus riders in the city",
        every="Every Route 9 rider has a trip time between {lo} and {hi} minutes.",
        most="Most Route 9 riders have a trip time of {est} minutes.",
        est=(18, 45),
        m=(8, 30),
        var="t",
        col="Sample mean trip time (minutes)",
        mcol="Margin of error (minutes)",
    ),
    dict(
        kind="pct",
        intro="A city surveyed a random sample of {n} registered voters in the city.",
        big="A city has {N} registered voters. The city surveyed a random sample of {n} of them",
        who="a city",
        units="registered voters",
        values="answers",
        pop="registered voters in the city",
        wider="registered voters in the state",
        trait="support adding a bike lane on Main Street",
        no="do not support adding a bike lane on Main Street",
        said="said they support adding a bike lane on Main Street",
        N=(10_000, 90_000),
    ),
    dict(
        kind="pct",
        intro="A grocery store surveyed a random sample of {n} of its customers.",
        big="A grocery store has {N} customers with store accounts. The store surveyed a random sample of {n} of them",
        who="a grocery store",
        units="customers",
        values="answers",
        pop="customers of the store",
        wider="grocery shoppers in the city",
        trait="use the store's app",
        no="do not use the store's app",
        said="said they use the store's app",
        N=(4000, 40_000),
    ),
    dict(
        kind="pct",
        intro="A college surveyed a random sample of {n} of its students.",
        big="A college has {N} students. The college surveyed a random sample of {n} of them",
        who="a college",
        units="students",
        values="answers",
        pop="students at the college",
        wider="college students in the state",
        trait="live on campus",
        no="do not live on campus",
        said="said they live on campus",
        N=(3000, 30_000),
    ),
    dict(
        kind="pct",
        intro="A county health department surveyed a random sample of {n} adults in the county.",
        big="A county has {N} adults. The county health department surveyed a random sample of {n} of them",
        who="a county health department",
        units="adults",
        values="answers",
        pop="adults in the county",
        wider="adults in the country",
        trait="exercise at least three times a week",
        no="do not exercise at least three times a week",
        said="said they exercise at least three times a week",
        N=(20_000, 90_000),
    ),
]


def pct_moe(n: int) -> Fraction:
    """A realistic margin of error for a percent from a random sample of n (about 98/√n, to the nearest half):
    7% for 200 people, 5% for 400, 3% for 1,000."""
    return F(round(2 * 98 / math.sqrt(n)), 2)


def _the(who: str) -> str:
    return "the " + who.split(" ", 1)[1]


@dataclass
class Est:
    """An estimate and its margin of error, worded for one setting."""

    s: dict
    n: int
    est: Fraction
    m: Fraction

    @property
    def pct(self) -> bool:
        return self.s["kind"] == "pct"

    @property
    def lo(self) -> Fraction:
        return self.est - self.m

    @property
    def hi(self) -> Fraction:
        return self.est + self.m

    def v(self, x) -> str:
        """A value as the setting writes it: 52% or 31.4 centimeters."""
        return f"{dec(x)}%" if self.pct else f"{d1(x)} {self.s['unit']}"

    def bare(self, x) -> str:
        return dec(x) if self.pct else d1(x)

    def span(self) -> str:
        """'between 41% and 45%' / 'between 21.2 and 25.2 minutes'."""
        if self.pct:
            return f"between {self.v(self.lo)} and {self.v(self.hi)}"
        return f"between {d1(self.lo)} and {self.v(self.hi)}"

    def mtext(self) -> str:
        return f"{dec(self.m)}%" if self.pct else f"{d1(self.m)} {self.s['unit']}"

    def head(self) -> str:
        s = self.s
        if self.pct:
            return (
                f"{s['intro'].format(n=num(self.n))} Of those surveyed, {dec(self.est)}% {s['said']}, with an "
                f"associated margin of error of {self.mtext()}."
            )
        return (
            f"{s['intro'].format(n=num(self.n))} {s['stat'].format(est=d1(self.est))}, with an associated margin of "
            f"error of {self.mtext()}."
        )

    def target(self, wider: bool = False, first: bool = False) -> str:
        """'the mean length of all rainbow trout in the lake' / 'the percent of all registered voters ... who ...'.
        first=True: the first mention, with no introduction before it ('in a certain lake')."""
        s = self.s
        if self.pct:
            group = s["wider"] if wider else s["pop"]  # the one who surveys names the place: "the city"
            return f"the percent of all {group} who {s['trait']}"
        return f"the {s['what']} {s['wider'] if wider else s['ofa'] if first else s['of']}"

    def between(self, a, b, wider: bool = False) -> str:
        s = self.s
        if self.pct:
            group = s["wider"] if wider else s["pop"]
            return f"It is plausible that between {dec(a)}% and {dec(b)}% of all {group} {s['trait']}."
        return f"It is plausible that {self.target(wider)} is between {d1(a)} and {d1(b)} {s['unit']}."

    def statements(self) -> dict[str, tuple[str, str]]:
        """Every wrong conclusion the notes name, with why it is wrong."""
        s, lo, hi, est = self.s, self.lo, self.hi, self.est
        t = self.target()
        T = cap(t)
        out = {
            "exact": (
                f"Exactly {dec(est)}% of all {s['pop']} {s['trait']}."
                if self.pct
                else f"{T} is exactly {d1(est)} {s['unit']}.",
                f"{self.v(est)} is only an estimate from a sample; the margin of error gives a range of plausible "
                "values",
            ),
            "less": (
                f"It is plausible that fewer than {dec(lo)}% of all {s['pop']} {s['trait']}."
                if self.pct
                else f"It is plausible that {t} is less than {d1(lo)} {s['unit']}.",
                f"values less than {self.v(lo)} are outside the plausible range",
            ),
            "greater": (
                f"It is plausible that more than {dec(hi)}% of all {s['pop']} {s['trait']}."
                if self.pct
                else f"It is plausible that {t} is greater than {d1(hi)} {s['unit']}.",
                f"values greater than {self.v(hi)} are outside the plausible range",
            ),
            "upper": (self.between(est, hi), "this adds the margin of error but does not subtract it"),
            "lower": (self.between(lo, est), "this subtracts the margin of error but does not add it"),
            "wider": (
                self.between(lo, hi, wider=True),
                f"the sample was taken only from {s['pop'] if self.pct else s['of'][len('of all ') :]}, so the "
                "results cannot be applied to a larger group",
            ),
        }
        if self.pct:
            out["sample"] = (
                f"Between {dec(lo)}% and {dec(hi)}% of the {num(self.n)} {s['units']} surveyed {s['trait']}.",
                f"the percent for the sample is known exactly ({dec(est)}%); the margin of error is about all "
                f"{s['pop']}",
            )
        else:
            out["every"] = (
                s["every"].format(lo=d1(lo), hi=d1(hi)),
                f"the margin of error is about the {s['what']}, not about each individual value",
            )
            out["most"] = (
                s["most"].format(est=d1(est)),
                f"{d1(est)} {s['unit']} is a mean; individual values vary, and few may equal the mean exactly",
            )
        return out


def _est(rng, s=None, kinds=("mean", "pct")) -> Est | None:
    s = s or rng.choice([x for x in MOE_SETS if x["kind"] in kinds])
    if s["kind"] == "pct":
        n = rng.choice([200, 250, 300, 400, 500, 600, 800, 1000, 1200])
        est = F(rng.randint(18, 76))
        m = pct_moe(n)
    else:
        n = rng.choice([40, 50, 60, 80, 100, 120, 150])
        a, b = s["est"]
        est = F(rng.randint(10 * a, 10 * b), 10)
        m = F(rng.randint(*s["m"]), 10)
        if any((x * 1).denominator == 1 for x in (est, est - m, est + m)):  # every value shows a tenths digit
            return None
    return Est(s, n, est, m)


def moe_conclusion(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "moe_conclusion", level, fmt)
    item = retry(_moe_conclusion, rng, level, fmt, kind)
    item.variant = kind
    return item


def _moe_conclusion(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2: what an estimate with a margin of error does and does not say. Easy: add and subtract the margin and
    pick the "between" statement. Medium: wrong choices apply the range to individuals, to the sample, or to a wider
    group than was sampled. Hard: a value outside the range is doubtful, not impossible; the margin of error says
    nothing about recording mistakes; the true value is not known to sit at an edge."""
    fam = "moe_conclusion"
    e = _est(rng)
    if e is None:
        return None
    st = e.statements()
    key = e.between(e.lo, e.hi)
    t = e.target()
    steps = [
        f"Plausible values: {e.bare(e.est)} {MINUS} {e.bare(e.m)} = {e.bare(e.lo)} to {e.bare(e.est)} + "
        f"{e.bare(e.m)} = {e.bare(e.hi)}.",
        f"The sample supports a conclusion about {t}: it is plausible that the value is in this range.",
    ]
    if kind == "between":
        wrong = [st["exact"]] + rng.sample([st[k] for k in ("less", "greater", "upper", "lower")], 2)
        stem = f"{e.head()} Which of the following is the most appropriate conclusion about {t}?"
        return itxt(fam, level, stem, key, steps, wrong)
    if kind == "misuse":
        wrong = [st["wider"]] + ([st["sample"], st["exact"]] if e.pct else [st["every"], st["most"]])
        steps[1] = (
            f"The margin of error is about {t}, so the range applies to that one value: not to individuals, not to "
            "the sample itself, and not to any group that was not sampled."
        )
        stem = f"{e.head()} Which conclusion is best supported by the sample?"
        return itxt(fam, level, stem, key, steps, wrong)
    T = cap(t)
    if kind == "outside":
        gap = e.m * rng.choice([F(3, 2), 2, F(5, 2)])
        x = e.lo - gap if rng.random() < 0.5 else e.hi + gap
        if x <= 0 or (not e.pct and (x * 10).denominator != 1):
            return None
        key = f"{T} could be {e.v(x)}, but that value is not plausible based on the sample."
        wrong = [
            (f"{T} cannot be {e.v(x)}.", "a value outside the range is unlikely, not impossible"),
            (
                f"It is certain that {t} is {e.span()}.",
                "the range holds the plausible values; a random sample cannot make it certain",
            ),
            (
                f"{T} is as likely to be {e.v(x)} as {e.v(e.est)}.",
                f"{e.v(x)} is outside the plausible range, so it is much less likely than the estimate",
            ),
        ]
        steps = steps[:1] + [
            f"{e.v(x)} is outside that range, so it is not plausible. A random sample cannot rule it out "
            "completely, so it is not impossible."
        ]
        stem = f"{e.head()} Which statement is supported by the margin of error?"
        return itxt(fam, level, stem, key, steps, wrong)
    if kind == "recording":
        vals, the_who = e.s["values"], _the(e.s["who"])
        key = f"The margin of error does not account for {vals} that were recorded incorrectly."
        wrong = [
            (
                f"The margin of error accounts for the {vals} that were recorded incorrectly.",
                "a margin of error comes from random sampling only; it cannot correct mistakes in the data",
            ),
            (
                f"The margin of error shows that {e.mtext()} of the answers were recorded incorrectly."
                if e.pct
                else f"The margin of error shows that no {vals[:-1]} was recorded more than {e.mtext()} off.",
                "the margin of error measures how far a sample estimate is likely to be from the true value, not "
                "how many mistakes were made",
            ),
            (
                f"Because some {vals} were recorded incorrectly, {t} cannot be {e.span()}.",
                "recording mistakes make the results less reliable, but they do not show the true value is outside "
                "the range",
            ),
        ]
        steps = [
            "A margin of error describes only the variation that comes from choosing a random sample.",
            f"Mistakes in recording the {vals} are a different problem, and the margin of error does not cover them.",
        ]
        stem = (
            f"{e.head()} Later, {the_who} learned that some of the {vals} had been recorded incorrectly. Which of the "
            "following statements is true?"
        )
        return itxt(fam, level, stem, key, steps, wrong)
    # kind == "edges"
    wrong = [
        (
            f"{T} is exactly {e.v(e.hi)}, the greatest plausible value.",
            "the true value could be anywhere in the plausible range; nothing points to the greatest value",
        ),
        (
            f"{T} is either {e.v(e.lo)} or {e.v(e.hi)}.",
            "the ends of the range are not the only plausible values; every value between them is plausible too",
        ),
        (
            f"It is impossible for {t} to be greater than {e.v(e.hi)}.",
            "values outside the range are unlikely, not impossible",
        ),
    ]
    stem = f"{e.head()} Which conclusion is best supported by the sample?"
    return itxt(fam, level, stem, key, steps, wrong)


VARIANTS["moe_conclusion"] = {
    "easy": [("between", 1, 0.0)],
    "medium": [("misuse", 1, 0.0)],
    "hard": [("outside", 1, 0.0), ("recording", 1, 0.0), ("edges", 0.8, 0.0)],
}


def plausible_range(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "plausible_range", level, fmt)
    item = retry(_plausible_range, rng, level, fmt, kind)
    item.variant = kind
    return item


def _plausible_range(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3: the plausible range itself. Easy: an end of the range. Medium: the margin of error from the estimate
    and the range (or one end), or the range as an inequality. Hard: a percent range turned into a range of counts
    in the whole population, then a plausible count or the inequality for the counts."""
    fam = "plausible_range"
    if kind in ("ends", "find_moe", "inequality"):
        e = _est(rng)
        if e is None:
            return None
        t, pct = e.target(), e.pct
        style = {"style": "percent"} if pct else {}
        if kind == "ends":
            top = rng.random() < 0.5
            word = "greatest" if top else "least"
            ans, other = (e.hi, e.lo) if top else (e.lo, e.hi)
            far = e.est + 2 * e.m if top else e.est - 2 * e.m
            unit = "" if pct else f", in {e.s['unit']}"
            stem = f"{e.head()} Based on these results, what is the {word} plausible value for {t}{unit}?"
            steps = [
                f"The plausible values run from {e.bare(e.est)} {MINUS} {e.bare(e.m)} = {e.bare(e.lo)} to "
                f"{e.bare(e.est)} + {e.bare(e.m)} = {e.bare(e.hi)}.",
                f"The {word} plausible value is {e.v(ans)}.",
            ]
            mistakes = [
                (e.est, "this is the estimate, the center of the range"),
                (other, f"this is the {'least' if top else 'greatest'} plausible value"),
                (far, f"this {'adds' if top else 'subtracts'} the margin of error twice"),
                (e.m, "this is the margin of error itself"),
            ]
            return inum(fam, level, fmt, stem, ans, steps, mistakes, **style)
        if kind == "find_moe":
            both = rng.random() < 0.5
            if pct:
                said = f"{dec(e.est)}% {e.s['said']}"
                head = f"{e.s['intro'].format(n=num(e.n))} Of those surveyed, {said}."
            else:
                head = f"{e.s['intro'].format(n=num(e.n))} {e.s['stat'].format(est=d1(e.est))}."
            top = rng.random() < 0.5
            end = e.hi if top else e.lo
            if both:
                head += f" Based on the sample, the plausible values for {t} are from {e.v(e.lo)} to {e.v(e.hi)}."
            else:
                head += (
                    f" Based on the sample, the {'greatest' if top else 'least'} plausible value for {t} is {e.v(end)}."
                )
            if fmt == "spr":
                q = (
                    "If the margin of error for the estimate is m%, what is the value of m?"
                    if pct
                    else f"What is the margin of error for the estimate, in {e.s['unit']}?"
                )
            else:
                q = "What is the margin of error for the estimate?"
            stem = f"{head} {q}"
            steps = [
                f"The margin of error is the distance from the estimate to an end of the range: "
                f"{e.bare(e.hi)} {MINUS} {e.bare(e.est)} = {e.bare(e.m)}."
                if top or both
                else f"The margin of error is the distance from the estimate to an end of the range: "
                f"{e.bare(e.est)} {MINUS} {e.bare(e.lo)} = {e.bare(e.m)}."
            ]
            mistakes = [
                (2 * e.m, "this is the full width of the range; the margin of error is half of it"),
                (end, "this is an end of the range, not the margin of error"),
                (e.est, "this is the estimate, not the margin of error"),
                (
                    e.m / 2,
                    "this takes half of that distance; the distance from the estimate to an end is the whole "
                    "margin of error",
                ),
            ]
            if both:
                mistakes.append((e.hi if not top else e.lo, "this is an end of the range, not the margin of error"))
            if fmt == "spr":
                style = {}
            return inum(fam, level, fmt, stem, e.m, steps, mistakes, **style)
        # inequality
        var = "p" if pct else e.s["var"]
        ineq = lambda a, b: f"{e.bare(a)} ≤ {var} ≤ {e.bare(b)}"  # noqa: E731
        stem = f"{e.head()} Which inequality gives the plausible values of {var}, {t}, in {e.s.get('unit', '')}?"
        if pct:
            stem = f"{e.head()} Which inequality gives the plausible values of p, where p% is {t}?"
        key = ineq(e.lo, e.hi)
        wrong = [
            (ineq(e.est, e.hi), "this adds the margin of error but does not subtract it"),
            (ineq(e.lo, e.est), "this subtracts the margin of error but does not add it"),
            (ineq(e.est - 2 * e.m, e.est + 2 * e.m), "this uses twice the margin of error on each side"),
            (ineq(e.m, e.est), f"this uses the margin of error, {e.bare(e.m)}, as the low end"),
        ]
        steps = [
            f"Plausible values: from {e.bare(e.est)} {MINUS} {e.bare(e.m)} = {e.bare(e.lo)} to {e.bare(e.est)} + "
            f"{e.bare(e.m)} = {e.bare(e.hi)}.",
            f"As an inequality: {key}.",
        ]
        return itxt(fam, level, stem, key, steps, wrong)

    # hard: a percent range in a population of N, as counts
    s = rng.choice([x for x in MOE_SETS if x["kind"] == "pct"])
    n = rng.choice([200, 250, 400, 500, 800, 1000])
    est = rng.randint(12, 70)
    m = pct_moe(n)
    if abs(2 * est - 100) <= 2 * m + 2:  # near 50%, the group without the trait overlaps the plausible range
        return None
    N = rng.randrange(s["N"][0], s["N"][1] + 1, 200)
    if (F(n * est, 100)).denominator != 1:
        return None
    lo_c, est_c, hi_c = F(N * (est - m), 100), F(N * est, 100), F(N * (est + m), 100)
    head = (
        f"{s['big'].format(N=num(N), n=num(n))}, and {est}% {s['said']}. The margin of error for this estimate is "
        f"{dec(m)}%."
    )
    steps = [
        f"Plausible percents: {est} {MINUS} {dec(m)} = {dec(est - m)}% to {est} + {dec(m)} = {dec(est + m)}%.",
        f"As numbers of the {num(N)} {s['units']}: {dec(est - m)}% of {num(N)} = {num(lo_c)} and {dec(est + m)}% of "
        f"{num(N)} = {num(hi_c)}.",
    ]
    if kind == "count_pick":
        inside = [v for v in range(int(lo_c) + 1, int(hi_c)) if v % 10 == 0 and abs(v - est_c) > (hi_c - lo_c) / 8]
        if not inside:
            return None
        ans = rng.choice(inside)
        stem = f"{head} Which of the following is a plausible number of the {num(N)} {s['units']} who {s['trait']}?"
        steps.append(f"Only {num(ans)} is between {num(lo_c)} and {num(hi_c)}.")
        mistakes = [
            (F(n * est, 100), f"this is the number in the sample of {num(n)}, not among all {num(N)}"),
            (F(N * m, 100), f"this is {dec(m)}% of {num(N)}: the margin of error as a number of {s['units']}"),
            (F(N * (100 - est), 100), f"this is the best estimate of the number who {s['no']}"),
            (F(N * (est + 2 * m), 100), "this adds the margin of error twice, so it is outside the range"),
            (F(N * (est - 2 * m), 100), "this subtracts the margin of error twice, so it is outside the range"),
        ]
        mistakes = [(v, w) for v, w in mistakes if not lo_c <= v <= hi_c]
        return icount(fam, level, fmt, stem, ans, steps, mistakes)
    # kind == "count_range"
    ineq = lambda a, b: f"{num(a)} ≤ x ≤ {num(b)}"  # noqa: E731
    key = ineq(lo_c, hi_c)
    stem = (
        f"{head} Which inequality gives the most plausible range for x, the number of the {num(N)} {s['units']} who "
        f"{s['trait']}?"
    )
    wrong = [
        (
            ineq(F(n * (est - m), 100), F(n * (est + m), 100)),
            f"this uses the {num(n)} in the sample instead of all {num(N)} {s['units']}",
        ),
        (
            ineq(F(N * (100 - est - m), 100), F(N * (100 - est + m), 100)),
            f"this is the range for the {s['units']} who {s['no']}",
        ),
        (ineq(F(N * m, 100), hi_c), f"this uses {dec(m)}% of {num(N)}, the margin of error as a count, as the low end"),
        (ineq(est_c, hi_c), "this adds the margin of error but does not subtract it"),
    ]
    if (F(n * (est - m), 100)).denominator != 1 or (F(n * (est + m), 100)).denominator != 1:
        wrong.pop(0)
    steps.append(f"As an inequality: {key}.")
    return itxt(fam, level, stem, key, steps, wrong)


VARIANTS["plausible_range"] = {
    "easy": [("ends", 1, 0.0)],
    "medium": [("find_moe", 1.2, 0.5), ("inequality", 1, 0.0)],
    "hard": [("count_pick", 1, 0.0), ("count_range", 1, 0.0)],
}


def sample_size_moe(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "sample_size_moe", level, fmt)
    item = retry(_sample_size_moe, rng, level, fmt, kind)
    item.variant = kind
    return item


def _sample_size_moe(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 4: sample size and the margin of error. Easy: a larger random sample gives a smaller margin of error.
    Medium: a larger sample changes the margin of error, not the estimate. Hard: the reason one sample's margin of
    error is larger (a table of two samples), or doubling the sample (smaller, but not necessarily half)."""
    fam = "sample_size_moe"
    e = _est(rng)
    if e is None:
        return None
    s, t = e.s, e.target(first=True)
    who, the_who, units = s["who"], _the(s["who"]), s["units"]
    if kind in ("effect", "estimate"):
        n1 = rng.choice([100, 150, 200, 250, 300])
        n2 = n1 * rng.choice([2, 3, 4])
        stem = (
            f"{cap(who)} plans to use a random sample of {units} to estimate {t}. {cap(the_who)} is deciding between a "
            f"sample of {num(n1)} {units} and a sample of {num(n2)} {units}, and the margin of error will be "
            "calculated the same way for either sample. Which of the following is the most likely effect of using "
            "the larger sample instead of the smaller one?"
        )
        steps = [
            "A larger random sample gives an estimate that is likely to be closer to the true value, so its margin "
            "of error is likely to be smaller."
        ]
        if kind == "effect":
            key = "The margin of error would likely be smaller."
            wrong = [
                ("The margin of error would likely be larger.", "more data narrows the range of plausible values"),
                (
                    "The margin of error would likely be the same, because the population is the same.",
                    "the margin of error depends on the sample size, not only on the population",
                ),
                (
                    "There would be no margin of error, because the sample would be large.",
                    "any sample leaves out part of the population, so there is still a margin of error",
                ),
            ]
            return itxt(fam, level, stem, key, steps, wrong)
        steps.append(
            "The size of a random sample does not push the estimate in either direction; the estimate could come out "
            "a little higher or a little lower."
        )
        same = "the estimate would not be expected to be higher or lower"
        key = f"The margin of error would likely be smaller, and {same}."
        wrong = [
            (
                "The margin of error would likely be smaller, and the estimate would likely be higher.",
                "a larger sample does not push the estimate up",
            ),
            (
                "The margin of error would likely be smaller, and the estimate would likely be lower.",
                "a larger sample does not push the estimate down",
            ),
            (f"The margin of error would likely be larger, and {same}.", "a larger sample gives a smaller margin"),
        ]
        return itxt(fam, level, stem, key, steps, wrong)
    if kind == "reason":
        n_small = rng.choice([100, 120, 150, 200, 250])
        n_big = 4 * n_small
        m_big = pct_moe(n_big) if e.pct else e.m
        m_small = pct_moe(n_small) if e.pct else 2 * e.m + rng.choice([F(-1, 10), 0, F(1, 10)])
        est_small = e.est + (rng.randint(2, 6) if e.pct else F(rng.randint(2, 9), 10))  # tempting: also greater
        small_first = rng.random() < 0.5
        rows = [(n_small, est_small, m_small), (n_big, e.est, m_big)]
        if not small_first:
            rows.reverse()
        i = 1 if small_first else 2
        j = 3 - i
        if e.pct:
            header = f"| Sample | Number of {units} | Percent who {s['trait']} | Margin of error |"
            cell = lambda r: f"| {num(r[0])} | {dec(r[1])}% | {dec(r[2])}% |"  # noqa: E731
            stat = "percent"
        else:
            header = f"| Sample | Number of {units} | {s['col']} | {s['mcol']} |"
            cell = lambda r: f"| {num(r[0])} | {d1(r[1])} | {d1(r[2])} |"  # noqa: E731
            stat = "sample mean"
        passage = "\n".join([header, "|---|---|---|---|"] + [f"| {k} {cell(r)}" for k, r in enumerate(rows, 1)])
        stem = (
            f"{cap(who)} selected two random samples of {units} to estimate {t}. Both samples came from the same "
            "population, and the margins of error were calculated the same way. The results are shown in the table. "
            f"Which of the following is the most appropriate reason that the margin of error for Sample {i} is "
            f"greater than the margin of error for Sample {j}?"
        )
        key = f"Sample {i} had fewer {units} than Sample {j}."
        wrong = [
            (
                f"The {stat} for Sample {i} was greater than the {stat} for Sample {j}.",
                f"the {stat} is the estimate itself; a greater estimate does not make the margin of error greater",
            ),
            (
                f"Some {s['values']} in Sample {i} were not recorded.",
                "nothing says any were missing, and a margin of error does not measure recording problems",
            ),
            (
                f"Sample {i} was selected from a different population than Sample {j}.",
                "both samples came from the same population",
            ),
        ]
        steps = [
            f"Sample {i} has {num(n_small)} {units}, and Sample {j} has {num(n_big)}.",
            "With margins of error calculated the same way, the smaller random sample gives the larger margin of "
            "error.",
        ]
        return itxt(fam, level, stem, key, steps, wrong, passage=passage)
    # kind == "double"
    n = rng.choice([150, 200, 250, 300, 400, 500])
    if e.pct:
        n = rng.choice([150, 250, 400, 600])  # whole-number margins: 8%, 6%, 5%, 4%
        m = pct_moe(n)
        mt, half = f"{dec(m)}%", f"{dec(m / 2)}%"
    else:
        m = e.m
        if (m / 2 * 100).denominator != 1:
            return None
        mt, half = f"{d1(m)} {s['unit']}", f"{dec(m / 2)} {s['unit']}"
    stem = (
        f"{cap(who)} used a random sample of {num(n)} {units} to estimate {t}. The margin of error for the estimate "
        f"was {mt}. If {the_who} had used a random sample of {num(2 * n)} {units} instead, with the margin of error "
        "calculated the same way, which of the following would most likely be true about the new margin of error?"
    )
    key = f"It would be less than {mt}."
    wrong = [
        (
            f"It would be exactly {half}.",
            "doubling the sample makes the margin of error smaller, but not necessarily half as large",
        ),
        (f"It would be greater than {mt}.", "a larger sample gives a smaller margin of error, not a larger one"),
        (
            f"It would be exactly {mt}, because the population did not change.",
            "the margin of error depends on the sample size, so a larger sample changes it",
        ),
    ]
    steps = [
        f"{num(2 * n)} is a larger random sample than {num(n)}, so the margin of error is likely to be smaller.",
        "Doubling the sample does not halve the margin of error, so the most that can be said is that it would be "
        f"less than {mt}.",
    ]
    return itxt(fam, level, stem, key, steps, wrong)


VARIANTS["sample_size_moe"] = {
    "easy": [("effect", 1, 0.0)],
    "medium": [("estimate", 1, 0.0)],
    "hard": [("reason", 1, 0.0), ("double", 1, 0.0)],
}

INF_FAMILIES = {
    "sample_estimate": sample_estimate,
    "moe_conclusion": moe_conclusion,
    "plausible_range": plausible_range,
    "sample_size_moe": sample_size_moe,
}


# ============================================================================= skill 7: evaluating statistical claims

CLAIMS = "Evaluating statistical claims: observational studies and experiments"


def ctxt(family, level, stem, key, steps, mistakes, **kw) -> MathItem:
    return _text_item(family, level, stem, key, steps, mistakes, skill=CLAIMS, **kw)


# ----------------------------------------------------------------------------- 1. the largest group results apply to

ONE_LIMIT = [  # easy: one clear limit on who was sampled; every wrong group is broader (or the sample itself)
    dict(
        say="A phone company selected a random sample of {n} people who bought its Zephyr X2 phone in the past "
        "year and asked each one whether they are satisfied with the phone.",
        trait="are satisfied with the phone",
        key="all people who bought a Zephyr X2 phone in the past year",
        sample="the {n} people who were surveyed",
        wider=[
            "all people who own a phone",
            "all people who bought any phone in the past year",
            "all people who own any Zephyr phone",
        ],
    ),
    dict(
        say="The Northside Fitness Center selected a random sample of {n} of its members and asked each one whether "
        "they would use a new swimming pool at the center.",
        trait="would use a new swimming pool at the center",
        key="all members of the Northside Fitness Center",
        sample="the {n} members who were surveyed",
        wider=[
            "all adults in the city",
            "all members of every fitness center in the city",
            "all people who exercise in the city",
        ],
    ),
    dict(
        say="Brightway Internet selected a random sample of {n} of its customers and asked each one whether they are "
        "satisfied with their internet speed.",
        trait="are satisfied with their internet speed",
        key="all customers of Brightway Internet",
        sample="the {n} customers who were surveyed",
        wider=[
            "all internet users in the country",
            "all customers of every internet company in the state",
            "all people who use the internet at home",
        ],
    ),
    dict(
        say="A wildlife biologist selected a random sample of {n} deer in Hollow Creek State Park and checked each one "
        "for ticks.",
        trait="have ticks",
        study="study",
        key="all deer in Hollow Creek State Park",
        sample="the {n} deer that were checked",
        wider=["all deer in the state", "all animals in Hollow Creek State Park", "all deer in every state park"],
    ),
]

LIMITS = [  # two or three limits; drops[0] is the bigger group in the same place, each drop removes one limit
    dict(
        say="A researcher selected a random sample of {n} tenth-grade students in the Lincoln School District and "
        "asked each one whether they have a part-time job.",
        units="students",
        trait="have a part-time job",
        said="said they have a part-time job",
        key="all tenth-grade students in the Lincoln School District",
        sample="the {n} tenth-grade students in the sample",
        drops=[
            ("all students in the Lincoln School District", "only tenth-grade students could be chosen"),
            ("all tenth-grade students in the state", "only students in the Lincoln School District could be chosen"),
        ],
        elsewhere="all tenth-grade students in the Jefferson School District",
        part=(
            "attend Central High School, one of the district's high schools",
            "all tenth-grade students at Central High School",
        ),
        rows=("Has a part-time job", "Does not have a part-time job"),
    ),
    dict(
        say="A researcher selected a random sample of {n} eleventh-grade students taking chemistry at high schools "
        "in Marion County and asked each one whether they study for the class more than 3 hours a week.",
        units="students",
        trait="study for chemistry more than 3 hours a week",
        said="said they study for the class more than 3 hours a week",
        key="all eleventh-grade chemistry students in Marion County",
        sample="the {n} eleventh-grade chemistry students in the sample",
        drops=[
            ("all eleventh-grade students in Marion County", "only students taking chemistry could be chosen"),
            ("all eleventh-grade chemistry students in the state", "only students in Marion County could be chosen"),
            ("all chemistry students in Marion County", "only eleventh-grade students could be chosen"),
        ],
        elsewhere="all eleventh-grade chemistry students in Jasper County",
        part=(
            "attend Westview High School, one of the county's high schools",
            "all eleventh-grade chemistry students at Westview High School",
        ),
        rows=("More than 3 hours a week", "3 hours a week or less"),
    ),
    dict(
        say="A city agency selected a random sample of {n} adults ages 18 to 25 who live in Riverside and asked each "
        "one whether they ride a bike to work or school.",
        units="adults",
        trait="ride a bike to work or school",
        said="said they ride a bike to work or school",
        key="all adults ages 18 to 25 who live in Riverside",
        sample="the {n} adults in the sample",
        drops=[
            ("all adults who live in Riverside", "only adults ages 18 to 25 could be chosen"),
            ("all adults ages 18 to 25 in the state", "only adults who live in Riverside could be chosen"),
        ],
        elsewhere="all adults ages 18 to 25 who live in Oakdale",
        part=("live on the north side of the city", "all adults ages 18 to 25 who live on the north side of Riverside"),
        rows=("Rides a bike", "Does not ride a bike"),
    ),
    dict(
        say="A hospital group selected a random sample of {n} registered nurses who work night shifts at hospitals in "
        "Clark County and asked each one whether they get at least 7 hours of sleep on workdays.",
        units="nurses",
        trait="get at least 7 hours of sleep on workdays",
        said="said they get at least 7 hours of sleep on workdays",
        key="all night-shift registered nurses at hospitals in Clark County",
        sample="the {n} nurses in the sample",
        drops=[
            ("all registered nurses at hospitals in Clark County", "only nurses who work night shifts could be chosen"),
            (
                "all night-shift registered nurses in the state",
                "only nurses at hospitals in Clark County could be chosen",
            ),
            ("all night-shift hospital workers in Clark County", "only registered nurses could be chosen"),
        ],
        elsewhere="all night-shift registered nurses at hospitals in Lake County",
        part=(
            "work at Mercy Hospital, one of the county's hospitals",
            "all night-shift registered nurses at Mercy Hospital",
        ),
        rows=("At least 7 hours", "Fewer than 7 hours"),
    ),
]

TREATMENTS = [  # a random sample, with or without random assignment of a treatment
    dict(
        pop="adults in Springfield",
        wider="adults in the country",
        unit="adults",
        pick="a random sample of {n} adults in Springfield",
        assign="randomly assigned half of them to take a 30-minute walk every day and the other half to keep their "
        "usual routine. After 8 weeks, the adults who walked had a much lower mean blood pressure than the others",
        observe="asked each one how often they walk for exercise and measured their blood pressure. The adults who "
        "walk every day had a much lower mean blood pressure than the others",
        cause="taking a daily 30-minute walk causes lower blood pressure",
        link="taking a daily walk is associated with lower blood pressure",
        ncause="that walking causes lower blood pressure",
    ),
    dict(
        pop="students at Hillcrest High School",
        wider="high school students in the state",
        unit="students",
        pick="a random sample of {n} students at Hillcrest High School",
        assign="randomly assigned half of them to study for a test with practice quizzes and the other half to "
        "study by rereading their notes. The students who used practice quizzes had a much higher mean test score",
        observe="asked each one how they study for tests and collected their test scores. The students who study "
        "with practice quizzes had a much higher mean test score than the others",
        cause="studying with practice quizzes causes higher test scores",
        link="studying with practice quizzes is associated with higher test scores",
        ncause="that practice quizzes cause higher test scores",
    ),
    dict(
        pop="employees at Delmar Company",
        wider="office workers in the country",
        unit="employees",
        pick="a random sample of {n} employees at Delmar Company",
        assign="randomly assigned half of them to use a standing desk for 3 months and the other half to keep their "
        "usual desk. The employees with standing desks reported much less back pain",
        observe="asked each one what kind of desk they use and how often they have back pain. The employees who use "
        "standing desks reported much less back pain than the others",
        cause="using a standing desk causes less back pain",
        link="using a standing desk is associated with less back pain",
        ncause="that standing desks cause less back pain",
    ),
    dict(
        pop="tomato plants in the Greenleaf greenhouse",
        wider="tomato plants everywhere",
        unit="plants",
        pick="a random sample of {n} tomato plants in the Greenleaf greenhouse",
        assign="randomly assigned half of them to get a new fertilizer and the other half to get the usual one. "
        "The plants that got the new fertilizer produced many more tomatoes on average",
        observe="recorded which fertilizer the workers had used on each plant and counted its tomatoes. The plants "
        "that had gotten the new fertilizer produced many more tomatoes on average",
        cause="the new fertilizer causes more tomatoes",
        link="the new fertilizer is associated with more tomatoes",
        ncause="that the new fertilizer causes more tomatoes",
    ),
]


def apply_group(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "apply_group", level, fmt)
    item = retry(_apply_group, rng, level, fmt, kind)
    item.variant = kind
    return item


def _apply_group(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 1 (multiple choice only): the largest group a random sample's results apply to. Easy: one limit; every
    wrong group is broader, or the sample itself. Medium: the sample, the group sampled from, a bigger group in the
    same place, and the same kind of group somewhere else. Hard: two or three limits with each wrong choice dropping
    one, a table showing only part of the sample, or a study with (or without) random assignment, where only random
    assignment allows a conclusion about cause and effect."""
    fam = "apply_group"
    n = rng.choice([80, 100, 120, 150, 200, 250, 300, 400])
    ask = "Which of the following is the largest group to which the results of the survey can be applied?"
    if kind == "one":
        s = rng.choice(ONE_LIMIT)
        say = s["say"].format(n=n)
        ask = ask.replace("survey", s.get("study", "survey"))
        key = cap(s["key"])
        wrong = [
            (
                cap(s["sample"].format(n=n)),
                f"the results apply to more than the sample; it was chosen at random to represent {s['key']}",
            )
        ] + [(cap(w), f"this group is too big: only {s['key'][len('all ') :]} could be chosen") for w in s["wider"]]
        steps = [
            f"The sample was chosen at random from {s['key']}, so the results apply to that group.",
            "They do not apply to anyone outside it, because no one outside it could have been chosen.",
        ]
        return ctxt(fam, level, f"{say} {ask}", key, steps, [wrong[0]] + rng.sample(wrong[1:], 2))
    if kind in ("four", "limits", "table"):
        s = rng.choice(LIMITS)
        say = s["say"].format(n=n)
        key = cap(s["key"])
        sample = (
            cap(s["sample"].format(n=n)),
            f"the results apply to more than the sample; it was chosen at random to represent {s['key']}",
        )
        drop = lambda d: (cap(d[0]), f"this group is too big: {d[1]}")  # noqa: E731
        steps = [
            f"Every member of the sample was chosen at random from {s['key']}.",
            "So the results apply to that whole group, but not to any group that includes people who could not have "
            "been chosen.",
        ]
        if kind == "four":
            wrong = [
                sample,
                drop(s["drops"][0]),
                (cap(s["elsewhere"]), "no one in this group could have been chosen for the sample"),
            ]
            return ctxt(fam, level, f"{say} {ask}", key, steps, wrong)
        if kind == "limits":
            wrong = [drop(d) for d in s["drops"]]
            if len(wrong) < 3:
                wrong.append(sample)
            return ctxt(fam, level, f"{say} {ask}", key, steps, wrong)
        # table: the responses of only part of the sample
        k = rng.randint(n // 4, n // 2)
        yes = rng.randint(k // 5, k * 4 // 5)
        passage = "\n".join(
            [
                f"| Response | Number of {s['units']} |",
                "|---|---|",
                f"| {s['rows'][0]} | {yes} |",
                f"| {s['rows'][1]} | {k - yes} |",
                f"| Total | {k} |",
            ]
        )
        part, part_group = s["part"]
        say += f" The table shows the responses of the {k} {s['units']} in the sample who {part}."
        wrong = [
            (
                cap(part_group),
                f"the table shows only part of the sample; all {n} were chosen at random from {s['key']}",
            ),
            drop(rng.choice(s["drops"])),
            sample,
        ]
        steps.insert(
            1, f"The table shows only the {k} who {part.split(',')[0]}, but the sample was not limited to them."
        )
        return ctxt(fam, level, f"{say} {ask}", key, steps, wrong, passage=passage)
    # kind == "cause": random assignment or not
    s = rng.choice(TREATMENTS)
    assigned = rng.random() < 0.5
    pop, wider = s["pop"], s["wider"]
    head = f"A researcher selected {s['pick'].format(n=n)} and " + (s["assign"] if assigned else s["observe"]) + "."
    cause_here = f"{cap(s['cause'])} for {pop}."
    link_here = f"{cap(s['link'])} for {pop}, but it cannot be concluded {s['ncause']}."
    if assigned:
        key = cause_here
        wrong = [
            (f"{cap(s['cause'])} for all {wider}.", f"the sample was chosen only from {pop}"),
            (link_here, "the treatments were randomly assigned, so cause and effect can be concluded"),
            (
                f"{cap(s['cause'])} only for the {n} {s['unit']} in the study.",
                f"the {s['unit']} were a random sample of {pop}, so the conclusion applies to all of them",
            ),
        ]
        steps = [
            f"The {s['unit']} were a random sample of {pop}, so the results apply to all {pop}.",
            "The treatments were randomly assigned, so the difference can be attributed to the treatment: cause and "
            "effect can be concluded.",
        ]
    else:
        key = link_here
        wrong = [
            (
                cause_here,
                "nothing was randomly assigned, so only a relationship can be concluded, not cause and effect",
            ),
            (
                f"{cap(s['link'])} for all {wider}, but it cannot be concluded {s['ncause']}.",
                f"the sample was chosen only from {pop}",
            ),
            (
                f"{cap(s['cause'])} for the {n} {s['unit']} in the study.",
                "nothing was randomly assigned, so cause and effect cannot be concluded, even for the sample",
            ),
        ]
        steps = [
            f"The {s['unit']} were a random sample of {pop}, so the results apply to all {pop}.",
            "Nothing was randomly assigned; the researcher only observed. So a relationship can be concluded, but not "
            "cause and effect.",
        ]
    stem = f"{head} Which of the following is the most appropriate conclusion?"
    return ctxt(fam, level, stem, key, steps, wrong)


VARIANTS["apply_group"] = {
    "easy": [("one", 1, 0.0)],
    "medium": [("four", 1, 0.0)],
    "hard": [("limits", 1, 0.0), ("table", 1, 0.0), ("cause", 1.2, 0.0)],
}


# ----------------------------------------------------------------------------- 2. what a random sample guarantees

GUARANTEE_SETS = [  # (what was asked, the population, a population somewhere else)
    dict(
        kind="pct",
        say="A random sample of {n} residents of Maple Town were asked whether they support building a new park. "
        "Of those surveyed, {p}% said they support it.",
        pop="residents of Maple Town",
        units="residents",
        other="residents of Elm City",
        trait="support building a new park",
        said="said they support building a new park",
    ),
    dict(
        kind="pct",
        say="A random sample of {n} students at Kennedy High School were asked whether they have a part-time job. "
        "Of those surveyed, {p}% said they do.",
        pop="students at Kennedy High School",
        units="students",
        other="students at Roosevelt High School",
        trait="have a part-time job",
        said="said they have a part-time job",
    ),
    dict(
        kind="pct",
        say="A random sample of {n} customers of Sunrise Bakery were asked whether they would buy a new whole-wheat "
        "bread. Of those surveyed, {p}% said they would.",
        pop="customers of Sunrise Bakery",
        units="customers",
        other="customers of Main Street Bakery",
        trait="would buy the new bread",
        said="said they would buy the new bread",
    ),
    dict(
        kind="mean",
        say="A random sample of {n} students at Kennedy High School reported the number of hours they sleep on a "
        "school night. The mean of their answers was {p} hours.",
        pop="students at Kennedy High School",
        units="students",
        other="students at Roosevelt High School",
        what="number of hours of sleep on a school night",
        unit="hours",
    ),
    dict(
        kind="mean",
        say="A random sample of {n} households in Fairview reported the number of books they bought last year. The "
        "mean of their answers was {p} books.",
        pop="households in Fairview",
        units="households",
        other="households in Brookside",
        what="number of books bought last year",
        unit="books",
    ),
]

THREE = [
    "I only",
    "II only",
    "III only",
    "I and II only",
    "I and III only",
    "II and III only",
    "I, II, and III",
    "None",
]


def _guarantee_statements(rng, s, n, p) -> dict[str, str]:
    """The claims the notes name: three that go beyond the sample (never guaranteed) and two that must be true."""
    if s["kind"] == "pct":
        count = n * p // 100
        half = "More than half" if p > 50 else "Fewer than half"
        fact = (
            f"{half} of the {n} {s['units']} surveyed {s['said']}."
            if rng.random() < 0.5
            else f"{num(count)} of the {n} {s['units']} surveyed {s['said']}."
        )
        return {
            "exact": f"Exactly {p}% of all {s['pop']} {s['trait']}.",
            "repeat": f"If another random sample of {n} {s['pop']} were asked, exactly {p}% of them would say they "
            f"{s['trait']}.",
            "other": f"If a random sample of {n} {s['other']} were asked, {p}% of them would say they {s['trait']}.",
            "fact": fact,
            "best": f"The best estimate of the percent of all {s['pop']} who {s['trait']} is {p}%.",
        }
    v = f"{dec(p)} {s['unit']}"
    return {
        "exact": f"The mean {s['what']} for all {s['pop']} is exactly {v}.",
        "repeat": f"Another random sample of {n} {s['pop']} would have a mean of exactly {v}.",
        "other": f"A random sample of {n} {s['other']} would have a mean of {v}.",
        "fact": f"The mean for the {n} {s['units']} in the sample is {v}.",
        "best": f"The best estimate of the mean {s['what']} for all {s['pop']} is {v}.",
    }


WHY_NOT = {
    "exact": "a sample estimates the population; the population's value need not match the sample's exactly",
    "repeat": "another random sample would likely give a somewhat different result",
    "other": "the sample tells nothing exact about a different population that was not sampled",
}
WHY_YES = {
    "fact": "it describes the people who were actually in the sample",
    "best": "a random sample's result is the best estimate for the population it was chosen from",
}


def sample_guarantee(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "sample_guarantee", level, fmt)
    item = retry(_sample_guarantee, rng, level, fmt, kind)
    item.variant = kind
    return item


def _sample_guarantee(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 2 (multiple choice only): what must be true after a random sample. Must-be-true statements describe the
    sample itself or call its result the best estimate; every other statement claims something exact beyond the
    sample (the population matches, another sample matches, a sample from somewhere else matches). Easy: four
    sentences. Medium: two statements (I, II). Hard: three statements (I, II, III). About 60% of medium and hard
    questions have no statement that must be true."""
    fam = "sample_guarantee"
    s = rng.choice(GUARANTEE_SETS)
    n = rng.choice([80, 100, 120, 150, 200, 250, 300, 400, 500])
    if s["kind"] == "pct":
        p = rng.randint(15, 85)
        if p == 50 or (n * p) % 100:
            return None
    else:
        p = F(rng.randint(55, 90), 10) if s["unit"] == "hours" else F(rng.randint(15, 120), 10)
        if p.denominator == 1:
            return None
    st = _guarantee_statements(rng, s, n, p)
    head = s["say"].format(n=n, p=dec(p))
    if kind == "easy":
        good = rng.choice(["fact", "best"])
        key = st[good]
        wrong = [(st[k], WHY_NOT[k]) for k in ("exact", "repeat", "other")]
        steps = [
            f"Only one statement must be true: {WHY_YES[good]}.",
            "The others claim something exact beyond the sample, which a random sample cannot guarantee.",
        ]
        return ctxt(fam, level, f"{head} Which of the following statements must be true?", key, steps, wrong)
    count = 2 if kind == "two" else 3
    supported = rng.random() < 0.4
    if count == 2:
        bad = ["exact", "repeat"] if not supported else [rng.choice(["exact", "repeat"])]
    else:
        bad = ["exact", "repeat", "other"] if not supported else rng.sample(["exact", "repeat", "other"], 2)
    picks = bad + ([rng.choice(["fact", "best"])] if supported else [])
    rng.shuffle(picks)
    names = ["I", "II", "III"][:count]
    truth = [k in WHY_YES for k in picks]
    listing = " ".join(f"{nm}. {st[k]}" for nm, k in zip(names, picks, strict=True))
    stem = f"{head} Which of the following statements must be true? {listing}"
    explain = [
        f"Statement {nm} must be true: {WHY_YES[k]}."
        if k in WHY_YES
        else f"Statement {nm} does not have to be true: {WHY_NOT[k]}."
        for nm, k in zip(names, picks, strict=True)
    ]
    if count == 2:
        key = _roman(tuple(truth))
        wrong = []
        for choice in ROMAN:
            if choice != key:
                claims = {"I only": (1, 0), "II only": (0, 1), "I and II": (1, 1), "Neither I nor II": (0, 0)}[choice]
                bad_ = [
                    f"statement {nm} {'must' if t else 'does not have to'} be true"
                    for nm, c, t in zip(names, claims, truth, strict=True)
                    if bool(c) != t
                ]
                wrong.append((choice, "; ".join(bad_)))
        return ctxt(fam, level, stem, key, explain, wrong, fixed_choices=ROMAN)
    key = "None" if not supported else f"{names[truth.index(True)]} only"
    chosen = {key} | ({"None"} if key != "None" else set())
    chosen |= set(rng.sample([c for c in THREE if c not in chosen], 4 - len(chosen)))
    shown = [c for c in THREE if c in chosen]  # in the usual order, "None" last
    wrong = []
    for choice in shown:
        if choice == key:
            continue
        said = (
            set() if choice == "None" else set(choice.replace(" only", "").replace(",", "").replace(" and", "").split())
        )
        bad_ = [
            f"statement {nm} {'must' if t else 'does not have to'} be true"
            for nm, t in zip(names, truth, strict=True)
            if (nm in said) != t
        ]
        wrong.append((choice, "; ".join(bad_)))
    return ctxt(fam, level, stem, key, explain, wrong, fixed_choices=shown)


VARIANTS["sample_guarantee"] = {
    "easy": [("easy", 1, 0.0)],
    "medium": [("two", 1, 0.0)],
    "hard": [("three", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 3. spotting a biased sample

STAKE = [  # easy: only people with an obvious stake were asked
    dict(
        goal="To estimate the percent of residents of Pine City who support building a dog park",
        how="a council member surveyed {n} people selected at random from the city's list of dog licenses",
        pop="residents of Pine City",
        who="dog owners",
        lean="Dog owners are more likely than other residents to support a dog park",
    ),
    dict(
        goal="To estimate the percent of residents of Lakeview who support adding bike lanes on Main Street",
        how="a planner surveyed {n} members of the Lakeview Cycling Club selected at random",
        pop="residents of Lakeview",
        who="members of a cycling club",
        lean="Members of a cycling club are more likely than other residents to support bike lanes",
    ),
    dict(
        goal="To estimate the percent of students at Oak Ridge High School who want the school library open later",
        how="the librarian surveyed {n} students selected at random from the students who checked out a book that week",
        pop="students at Oak Ridge High School",
        who="students who already use the library",
        lean="Students who already use the library are more likely than other students to want it open later",
    ),
    dict(
        goal="To estimate the percent of residents of Bayside who support raising taxes to repair the town pool",
        how="the pool manager surveyed {n} people selected at random from the pool's season-pass holders",
        pop="residents of Bayside",
        who="season-pass holders at the pool",
        lean="People who use the pool are more likely than other residents to support paying to repair it",
    ),
]

PLACE = [  # medium: a convenient place tied to what is measured
    dict(
        goal="To estimate the mean number of days per week that adults in Westfield exercise",
        how="a researcher asked {n} adults at a Westfield gym how many days per week they exercise",
        place="a gym",
        pop="adults in Westfield",
        what="the mean number of days per week that adults in Westfield exercise",
        lean="People at a gym are likely to exercise more often than adults in general",
        high=True,
    ),
    dict(
        goal="To estimate the mean number of books that residents of Glendale read last year",
        how="a researcher asked {n} people at the Glendale Public Library how many books they read last year",
        place="the library",
        pop="residents of Glendale",
        what="the mean number of books that residents of Glendale read last year",
        lean="People at a library are likely to read more books than residents in general",
        high=True,
    ),
    dict(
        goal="To estimate the percent of residents of Harbor City who ride the bus at least once a week",
        how="a researcher asked {n} people waiting at bus stops downtown how often they ride the bus",
        place="bus stops",
        pop="residents of Harbor City",
        what="the percent of residents of Harbor City who ride the bus at least once a week",
        lean="People waiting at bus stops are more likely than residents in general to ride the bus often",
        high=True,
    ),
    dict(
        goal="To estimate the mean number of hours per week that students at Valley College spend in the library",
        how="a researcher asked {n} students at a campus basketball game how many hours per week they spend in the "
        "library",
        place="a basketball game",
        pop="students at Valley College",
        what="the mean number of hours per week that students at Valley College spend in the library",
        lean="Students at a basketball game during study hours may spend less time in the library than students in "
        "general",
        high=False,
    ),
]

VOLUNTEER = [  # hard: people chose to respond
    dict(
        say="A TV news show asked viewers to call in and vote on whether the city should build a new stadium. Of the "
        "{n} viewers who called, {p}% voted yes and {q}% voted no.",
        pop="residents of the city",
        how="viewers chose whether to call",
        more="call-in",
    ),
    dict(
        say="A website posted a poll asking visitors whether the town should ban leaf blowers. Of the {n} visitors "
        "who answered, {p}% said yes and {q}% said no.",
        pop="residents of the town",
        how="visitors chose whether to answer",
        more="online",
    ),
    dict(
        say="A radio station invited listeners to text whether the school year should start after Labor Day. Of the "
        "{n} listeners who texted, {p}% said yes and {q}% said no.",
        pop="families in the school district",
        how="listeners chose whether to text",
        more="text-in",
    ),
]


def biased_sample(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "biased_sample", level, fmt)
    item = retry(_biased_sample, rng, level, fmt, kind)
    item.variant = kind
    return item


def _biased_sample(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Type 3 (multiple choice only): a sample chosen in a way that does not represent the population. Easy: only
    people with an obvious stake were asked. Medium: a convenient place tied to what is measured. Hard: volunteers
    chose to respond; the wrong choices blame the sample size, percents that do not add to 100, the response time, a
    bigger version of the same sample, or a sample biased the other way."""
    fam = "biased_sample"
    n = rng.choice([150, 200, 250, 300, 400, 500])
    size_why = "the problem is how the sample was chosen, not how many were asked"
    if kind == "stake":
        s = rng.choice(STAKE)
        stem = f"{s['goal']}, {s['how'].format(n=n)}. Which of the following statements about the survey is true?"
        key = f"The results may not represent all {s['pop']}, because only {s['who']} were surveyed."
        wrong = [
            (
                f"The results represent all {s['pop']}, because the {s['who']} were selected at random.",
                f"they were selected at random only from {s['who']}, not from all {s['pop']}",
            ),
            (f"The results are not reliable, because {n} people is too small a sample.", size_why),
            (
                f"The results would represent all {s['pop']} if twice as many {s['who']} had been surveyed.",
                f"a bigger sample of {s['who']} has the same problem",
            ),
        ]
        steps = [f"Only {s['who']} could be chosen. {s['lean']}.", f"So the sample does not represent all {s['pop']}."]
        return ctxt(fam, level, stem, key, steps, wrong)
    if kind == "place":
        s = rng.choice(PLACE)
        if rng.random() < 0.5:
            stem = (
                f"{s['goal']}, {s['how'].format(n=n)}. Which of the following best explains why the results may not "
                f"represent all {s['pop']}?"
            )
            key = f"{s['lean']}."
            wrong = [
                (f"The researcher asked only {n} people.", size_why),
                (
                    f"The researcher should have asked twice as many people at {s['place']}.",
                    f"a bigger sample at {s['place']} has the same problem",
                ),
                (
                    f"The people at {s['place']} were not asked the same question.",
                    "every person was asked the same question",
                ),
            ]
        else:
            stem = (
                f"{s['goal']}, {s['how'].format(n=n)}. Which of the following statements about the survey's estimate "
                f"of {s['what']} is most likely true?"
            )
            word, other = ("greater", "less") if s["high"] else ("less", "greater")
            key = f"The estimate is likely to be {word} than the actual value."
            wrong = [
                (f"The estimate is likely to be {other} than the actual value.", f"{s['lean'].lower()}"),
                (
                    "The estimate is likely to be accurate, because the researcher asked " + num(n) + " people.",
                    size_why,
                ),
                (
                    "The estimate is likely to be accurate, because everyone was asked the same question.",
                    f"asking the same question does not fix who was asked: {s['lean'][0].lower() + s['lean'][1:]}",
                ),
            ]
        steps = [
            f"The sample came only from people at {s['place']}, who differ from {s['pop']} in exactly what is being "
            "measured.",
            f"{s['lean']}, so the estimate is likely to be {'too high' if s['high'] else 'too low'}.",
        ]
        return ctxt(fam, level, stem, key, steps, wrong)
    # kind == "volunteer"
    s = rng.choice(VOLUNTEER)
    n = rng.choice([1200, 1800, 2400, 3500, 5200])
    p = rng.randint(52, 80)
    q = 100 - p - rng.choice([2, 3, 4, 5, 6])
    say = s["say"].format(n=num(n), p=p, q=q)
    if rng.random() < 0.5:
        stem = f"{say} Which of the following best explains why the results may not represent all {s['pop']}?"
        key = "The people who responded chose to respond, and they may have stronger opinions than others."
    else:
        stem = f"{say} Which of the following statements must be true about the sampling method?"
        key = f"The sample was not selected at random, because {s['how']}."
    wrong = [
        (f"The sample of {num(n)} people is too small.", f"{num(n)} is a large number of responses; {size_why}"),
        (
            "The percents do not add up to 100%.",
            "some people may not have answered either way; that does not explain why the sample is biased",
        ),
        (
            "The responses were collected over too short a time.",
            "nothing in the poll shows its timing was the problem; the problem is who chose to respond",
        ),
        (
            f"The results would represent all {s['pop']} if a larger {s['more']} poll were held.",
            "a bigger poll of volunteers still has the same problem",
        ),
        (
            f"The results would represent all {s['pop']} if a second {s['more']} poll, run by a group with the "
            "opposite view, were averaged in.",
            "a second poll biased the other way does not cancel the bias",
        ),
    ]
    steps = [
        f"No one was chosen at random: {s['how']}.",
        "People who choose to respond often feel strongly, so they may not represent everyone.",
    ]
    return ctxt(fam, level, stem, key, steps, rng.sample(wrong, 3))


VARIANTS["biased_sample"] = {
    "easy": [("stake", 1, 0.0)],
    "medium": [("place", 1, 0.0)],
    "hard": [("volunteer", 1, 0.0)],
}

CLAIM_FAMILIES = {
    "apply_group": apply_group,
    "sample_guarantee": sample_guarantee,
    "biased_sample": biased_sample,
}


# ----------------------------------------------------------------------------- registration

FAMILY_LEVELS = {name: mm.LEVELS for name in VARIANTS}
FAMILIES = {
    "unit_convert": unit_convert,
    "rate_problems": rate_problems,
    "letter_rates": letter_rates,
    "multi_step_rate": multi_step_rate,
    "compare_multipliers": compare_multipliers,
    "density_area": density_area,
    "mass_density": mass_density,
    "simplest_ratio": simplest_ratio,
    "equivalent_ratio": equivalent_ratio,
    "ratio_equations": ratio_equations,
    "scale_shapes": scale_shapes,
    "keep_ratio": keep_ratio,
}
VARIANTS["letter_rates"] = {lv: [("letters", 1, 0.0)] for lv in mm.LEVELS}
VARIANTS["simplest_ratio"] = {lv: [("ratio", 1, 0.0)] for lv in mm.LEVELS}
FAMILIES.update(PCT_FAMILIES)
FAMILIES.update(ONE_FAMILIES)
FAMILIES.update(TWO_FAMILIES)
FAMILIES.update(PROB_FAMILIES)
FAMILIES.update(INF_FAMILIES)
FAMILIES.update(CLAIM_FAMILIES)
FAMILY_LEVELS = {name: mm.LEVELS for name in FAMILIES}

mm.FAMILIES.update(FAMILIES)
mm.FAMILY_LEVELS.update(FAMILY_LEVELS)
mm.DOMAIN_OF.update({s: DOMAIN for s in SKILLS})
mm.GRID_IN_WEIGHT.update({(f, lv): grid_weight(f, lv) for f in FAMILIES for lv in mm.LEVELS})
