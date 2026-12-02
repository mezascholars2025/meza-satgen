"""Meza Advanced Math: SAT Advanced Math questions built in code, so every answer is computed (Sebastian, Dec 2).

Same approach as Algebra (meza_math.py): each family picks numbers that come out clean, computes the answer exactly,
and builds every wrong choice from a named student mistake; tests/test_meza_advmath.py re-solves every question
independently. Source: Sebastian's own "SAT Advanced Math" lesson deck (Meza material; 8 topics: negative signs,
factoring patterns, solving quadratics, undefined values and extraneous solutions, synthetic division, roots and
zeros, the vertex, transformations), plus his note that solving a formula for one variable belongs here.

The families register themselves in meza_math (meza_math imports this module at its end), so

    python meza_math.py run --domain advanced-math --count 12     # free: no API calls
    python meza_bank.py advanced-math --count 60 --seed 2026      # a bank for the portal (ids adv-001, ...)
"""

from __future__ import annotations

import math
import random
import re
from fractions import Fraction

import meza_math as mm
from meza_math import MINUS, MathItem, num

DOMAIN = "Advanced Math"
EQUIV = "Equivalent expressions"
NONLIN_EQ = "Nonlinear equations in one variable and systems of equations in two variables"
NONLIN_FN = "Nonlinear functions"
SKILLS = (EQUIV, NONLIN_EQ, NONLIN_FN)  # the order the portal lists them in
LEVELS = mm.LEVELS
WHICH = "Which of the following is equivalent to the given expression?"

# ----------------------------------------------------------------------------- formatting

SUP = {2: "²", 3: "³", 4: "⁴"}


def poly(cs, var: str = "x") -> str:
    """Coefficients from the highest power down: [-1, 5, -18] -> '−x² + 5x − 18'; [1, 0, -7, 6] -> 'x³ − 7x + 6'."""
    deg = len(cs) - 1
    out = ""
    for i, c in enumerate(cs):
        c, p = Fraction(c), deg - i
        if c == 0:
            continue
        power = "" if p == 0 else var if p == 1 else var + SUP[p]
        body = power if abs(c) == 1 and p else num(abs(c)) + power
        if not out:
            out = (MINUS if c < 0 else "") + body
        else:
            out += (f" {MINUS} " if c < 0 else " + ") + body
    return out or "0"


def mono(c, p: int, var: str = "x") -> str:
    """One term: mono(-3, 2) -> '−3x²'; mono(0, 1) -> '0'."""
    return poly([c] + [0] * p, var)


def factor(a, b, var: str = "x") -> str:
    """factor(3, -4) -> '(3x − 4)'."""
    return f"({mm.lin(a, b, var)})"


def lead(a) -> str:
    """A number in front of parentheses: 1 -> '', -1 -> '−', 3 -> '3'."""
    return "" if a == 1 else MINUS if a == -1 else num(a)


def signed(n) -> str:
    """' + 5' or ' − 5', to follow an expression."""
    return f" + {num(n)}" if n >= 0 else f" {MINUS} {num(-n)}"


def point(x, y) -> str:
    return f"({num(x).replace(',', '')}, {num(y).replace(',', '')})"


def nz(lo: int, hi: int, *exclude: int) -> list[int]:
    return [n for n in range(lo, hi + 1) if n and n not in exclude]


def evaluate(cs, x) -> Fraction:
    """Value of the polynomial with coefficients cs (highest power first) at x."""
    v = Fraction(0)
    for c in cs:
        v = v * x + c
    return v


def expand(*factors) -> list[int]:
    """Multiply polynomials given as coefficient lists: expand([1, -3], [1, 2]) -> [1, -1, -6]."""
    out = [1]
    for f in factors:
        new = [0] * (len(out) + len(f) - 1)
        for i, a in enumerate(out):
            for j, b in enumerate(f):
                new[i + j] += a * b
        out = new
    return out


def synthetic(cs, k, subtract: bool = False) -> tuple[list, Fraction]:
    """Synthetic division of cs by (x − k): (quotient coefficients, remainder). subtract=True is the classic slip."""
    row = [Fraction(cs[0])]
    for c in cs[1:]:
        row.append(c - k * row[-1] if subtract else c + k * row[-1])
    return row[:-1], row[-1]


def _item(family, skill, level, fmt, stem, answer, steps, mistakes, **kw) -> MathItem:
    return MathItem(family, skill, level, fmt, stem, Fraction(answer), steps, mistakes, **kw)


def _text_item(family, skill, level, stem, key, steps, mistakes, **kw) -> MathItem:
    """Multiple choice whose choices are expressions, equations, points, or phrases."""
    return MathItem(family, skill, level, "mcq", stem, Fraction(0), steps, mistakes, key_text=key, **kw)


def _distinct(key: str, pool: list[tuple[str, str]]) -> bool:
    texts = [key] + [t for t, _ in pool]
    return len(set(texts)) == len(texts)


# ============================================================================= Equivalent expressions


def poly_subtract(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Negative Signs: '(−x² + 5x − 18) − (−x² − 3x + 2)'. The minus sign flips EVERY term in the second group.
    Easy: positive leading terms. Medium: negative leading terms that often cancel (the deck's example). Hard: a number
    in front of the second group, 3(...), so it multiplies every term too. Grid-in asks for one coefficient."""
    k = rng.choice([2, 3, 4]) if level == "hard" else 1
    while True:
        if level == "easy":
            q2 = rng.randint(1, 5)
            p2 = rng.randint(q2 + 1, 9)
        elif level == "medium":
            p2 = rng.randint(-6, -1)
            q2 = p2 if rng.random() < 0.5 else rng.randint(-6, -1)
        else:
            q2, p2 = rng.randint(1, 4), rng.randint(1, 9)
        p1, p0, q1, q0 = (rng.choice(nz(-12, 12)) for _ in range(4))
        P, Q = [p2, p1, p0], [q2, q1, q0]
        key = [P[i] - k * Q[i] for i in range(3)]
        pool = []
        if k > 1:
            pool += [
                ([p2 - k * q2, p1 - q1, p0 - q0], f"this multiplies only the first term of the second group by {k}; "
                 f"the {k} multiplies every term in the parentheses"),
                ([p2 - q2, p1 - q1, p0 - q0], f"this leaves out the {k} in front of the second group"),
            ]
        pool += [
            ([p2 - k * q2, p1 + k * q1, p0 + k * q0], "this flips the sign of only the first term in the second group; "
             "the minus sign flips every term"),
            ([p2 + k * q2, p1 + k * q1, p0 + k * q0], "this adds the second group instead of subtracting it (no signs "
             "flipped)"),
            ([p2 + k * q2, p1 - k * q1, p0 - k * q0], "this flips the signs of the x-term and the constant but not the "
             "x² term"),
            ([p2 - k * q2, p1 - k * q1, p0 + k * q0], "this doesn't flip the sign of the last term in the second group"),
        ]
        if key[1] and key[2] and _distinct(poly(key), [(poly(cs), w) for cs, w in pool]):
            break
    passage = f"({poly(P)}) {MINUS} {k if k > 1 else ''}({poly(Q)})"
    flipped = [-k * q for q in Q]
    x2 = mono(key[0], 2) + (" (they cancel)" if key[0] == 0 else "")
    steps = [
        ("Distribute the minus sign to every term in the second group: " if k == 1 else
         f"Multiply every term in the second group by {MINUS}{k}: ") + f"({poly(P)}) + ({poly(flipped)}).",
        f"Group like terms: the x² terms give {x2}, the x-terms give {mono(key[1], 1)}, and the constants give "
        f"{num(key[2])}.",
        f"So the expression is equivalent to {poly(key)}.",
    ]
    if fmt == "spr":
        letter, idx = rng.choice([("b", 1), ("c", 2)])
        stem = (
            "If the given expression is rewritten in the form ax² + bx + c, where a, b, and c are constants, what is "
            f"the value of {letter}?"
        )
        mistakes = [(Fraction(cs[idx]), why) for cs, why in pool]
        steps.append(f"So {letter} = {num(key[idx])}.")
        item = _item("poly_subtract", EQUIV, level, "spr", stem, key[idx], steps, mistakes, passage=passage,
                     positive_only=False)
    else:
        item = _text_item("poly_subtract", EQUIV, level, WHICH, poly(key), steps,
                          [(poly(cs), why) for cs, why in pool], passage=passage)
    item.truth = {"P": P, "Q": Q, "k": k}
    return item


def factor_patterns(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Factoring Patterns: difference of squares, binomial squares (positive and negative), sum and difference of
    cubes. Easy: x² − 36 or (x + 5)². Medium: with a coefficient, 9x² − 16 or (2x − 3)². Hard: cubes, x³ + 8 or
    8x³ − 27. Choices are expressions; each wrong one is a pattern used wrong."""
    kind = "cubes" if level == "hard" else rng.choice(["squares", "expand"])
    if kind == "squares":
        while True:
            a = 1 if level == "easy" else rng.randint(2, 6)
            b = rng.randint(2, 12) if a == 1 else rng.randint(2, 9)
            if math.gcd(a, b) == 1:
                break
        expr = poly([a * a, 0, -b * b])
        key = factor(a, b) + factor(a, -b)
        pool = [
            (factor(a, -b) + "²", f"this squares {factor(a, -b)}, which gives {poly([a * a, -2 * a * b, b * b])}: it "
             f"has a middle term"),
            (factor(a, b) + "²", f"this squares {factor(a, b)}, which gives {poly([a * a, 2 * a * b, b * b])}: it has "
             f"a middle term"),
            (factor(a, b * b) + factor(a, -b * b), f"this uses {b * b} instead of its square root, {b}"),
        ]
        if a > 1:
            pool.append((factor(a * a, b) + factor(a * a, -b), f"this uses {a * a} instead of its square root, {a}"))
        steps = [
            f"{expr} is a difference of squares: ({mm.term(a)})² {MINUS} {b}², so a = {mm.term(a)} and b = {b}.",
            f"Use (a + b)(a {MINUS} b) = a² {MINUS} b²: {expr} = {key}.",
        ]
    elif kind == "expand":
        a = 1 if level == "easy" else rng.randint(2, 5)
        b, s = rng.randint(1, 9), rng.choice([1, -1])
        expr = factor(a, s * b) + "²"
        key = poly([a * a, 2 * s * a * b, b * b])
        pool = [
            (poly([a * a, 0, b * b]), f"this squares each term but leaves out the middle term, "
             f"2({mm.term(a)})({num(s * b)}) = {mono(2 * s * a * b, 1)}"),
            (poly([a * a, s * a * b, b * b]), "this forgets to double the middle term (it is 2ab, not ab)"),
            (poly([a * a, -2 * s * a * b, b * b]), "this gives the middle term the wrong sign"),
            (poly([a * a, 0, -b * b]), f"this is the difference of squares, {factor(a, b)}{factor(a, -b)}, not a "
             "binomial squared"),
        ]
        if a > 1:
            pool.append((poly([a, 2 * s * a * b, b * b]), f"this doesn't square the {a}: ({mm.term(a)})² = "
                         f"{mono(a * a, 2)}"))
        sign = "+" if s > 0 else MINUS
        steps = [
            f"Use (a {sign} b)² = a² {sign} 2ab + b² with a = {mm.term(a)} and b = {b}.",
            f"a² = {mono(a * a, 2)}, 2ab = 2({mm.term(a)})({b}) = {mono(2 * a * b, 1)}, b² = {b * b}.",
            f"So {expr} = {key}.",
        ]
    else:
        while True:
            a, b = rng.choice([1, 1, 1, 2, 3]), rng.randint(1, 5)
            if a != b:
                break
        s = rng.choice([1, -1])
        expr = poly([a**3, 0, 0, s * b**3])
        key = f"{factor(a, s * b)}({poly([a * a, -s * a * b, b * b])})"
        other = "difference" if s > 0 else "sum"
        pool = [
            (f"{factor(a, s * b)}({poly([a * a, s * a * b, b * b])})", "the middle term of the second factor has the "
             "wrong sign; it is always the opposite of the sign in the first factor"),
            (f"{factor(a, -s * b)}({poly([a * a, s * a * b, b * b])})", f"this is the {other} of cubes pattern, "
             f"a³ {MINUS if s > 0 else '+'} b³"),
            (f"{factor(a, s * b)}({poly([a * a, -2 * s * a * b, b * b])})", "this uses 2ab for the middle term, as in "
             "a binomial square; for cubes the middle term is ab"),
            (factor(a, s * b) + "³", f"{factor(a, s * b)}³ has middle terms when multiplied out; it is not {expr}"),
        ]
        word, sign = ("sum", "+") if s > 0 else ("difference", MINUS)
        anti = MINUS if s > 0 else "+"
        steps = [
            f"{expr} is a {word} of cubes: ({mm.term(a)})³ {sign} {b}³, so a = {mm.term(a)} and b = {b}.",
            f"Use a³ {sign} b³ = (a {sign} b)(a² {anti} ab + b²).",
            f"a² = {mono(a * a, 2)}, ab = {mono(a * b, 1)}, b² = {b * b}, so {expr} = {key}.",
        ]
    item = _text_item("factor_patterns", EQUIV, level, WHICH, key, steps, pool, passage=expr)
    item.truth = {"kind": kind, "expr": expr}
    return item


# Each formula: the level, the formula shown above the question, one sentence of context, and the variables a question
# can ask for: (the other variables, the key, the steps, the wrong choices with the mistake behind each).
FORMULAS = [
    dict(
        level="easy", formula="I = Prt",
        intro="The given formula gives the simple interest I, in dollars, earned when P dollars are invested at an "
        "annual interest rate of r for t years.",
        targets={
            "r": ("I, P, and t", "r = I/(Pt)", ["r is multiplied by P and t, so divide both sides by Pt."], [
                ("r = IPt", "this multiplies by P and t instead of dividing by them"),
                ("r = Pt/I", "this flips the fraction; divide I by Pt"),
                ("r = I − Pt", "this subtracts Pt; r is multiplied by Pt, so divide instead"),
                ("r = It/P", "this divides by P only; t multiplies r too, so divide by t as well")]),
            "t": ("I, P, and r", "t = I/(Pr)", ["t is multiplied by P and r, so divide both sides by Pr."], [
                ("t = IPr", "this multiplies by P and r instead of dividing by them"),
                ("t = Pr/I", "this flips the fraction; divide I by Pr"),
                ("t = I − Pr", "this subtracts Pr; t is multiplied by Pr, so divide instead"),
                ("t = Ir/P", "this divides by P only; r multiplies t too, so divide by r as well")]),
            "P": ("I, r, and t", "P = I/(rt)", ["P is multiplied by r and t, so divide both sides by rt."], [
                ("P = Irt", "this multiplies by r and t instead of dividing by them"),
                ("P = rt/I", "this flips the fraction; divide I by rt"),
                ("P = I − rt", "this subtracts rt; P is multiplied by rt, so divide instead"),
                ("P = It/r", "this divides by r only; t multiplies P too, so divide by t as well")]),
        },
    ),
    dict(
        level="easy", formula="P = 2l + 2w",
        intro="The given formula gives the perimeter P of a rectangle with length l and width w.",
        targets={
            "w": ("P and l", "w = (P − 2l)/2", ["Subtract 2l from both sides: P − 2l = 2w.",
                                               "Divide both sides by 2: w = (P − 2l)/2."], [
                ("w = P − 2l", "this forgets to divide by 2"),
                ("w = P/2 − 2l", "this divides only P by 2; all of P − 2l must be divided by 2"),
                ("w = (P + 2l)/2", "this adds 2l instead of subtracting it"),
                ("w = (P − l)/2", "this subtracts l instead of 2l")]),
            "l": ("P and w", "l = (P − 2w)/2", ["Subtract 2w from both sides: P − 2w = 2l.",
                                               "Divide both sides by 2: l = (P − 2w)/2."], [
                ("l = P − 2w", "this forgets to divide by 2"),
                ("l = P/2 − 2w", "this divides only P by 2; all of P − 2w must be divided by 2"),
                ("l = (P + 2w)/2", "this adds 2w instead of subtracting it"),
                ("l = (P − w)/2", "this subtracts w instead of 2w")]),
        },
    ),
    dict(
        level="easy", formula="d = rt",
        intro="The given formula gives the distance d, in miles, that a car traveling at a constant speed of r miles "
        "per hour covers in t hours.",
        targets={
            "t": ("d and r", "t = d/r", ["t is multiplied by r, so divide both sides by r."], [
                ("t = dr", "this multiplies by r instead of dividing"),
                ("t = r/d", "this flips the fraction; divide d by r"),
                ("t = d − r", "this subtracts r; t is multiplied by r, so divide instead")]),
            "r": ("d and t", "r = d/t", ["r is multiplied by t, so divide both sides by t."], [
                ("r = dt", "this multiplies by t instead of dividing"),
                ("r = t/d", "this flips the fraction; divide d by t"),
                ("r = d − t", "this subtracts t; r is multiplied by t, so divide instead")]),
        },
    ),
    dict(
        level="easy", formula="D = m/V",
        intro="The given formula gives the density D of an object with mass m and volume V.",
        targets={
            "m": ("D and V", "m = DV", ["m is divided by V, so multiply both sides by V."], [
                ("m = D/V", "this divides by V again; to undo dividing by V, multiply by V"),
                ("m = V/D", "this divides V by D instead of multiplying D by V"),
                ("m = D + V", "this adds V instead of multiplying by it")]),
            "V": ("D and m", "V = m/D", ["Multiply both sides by V: DV = m.", "Divide both sides by D: V = m/D."], [
                ("V = mD", "this multiplies by D instead of dividing"),
                ("V = D/m", "this flips the fraction; divide m by D"),
                ("V = m − D", "this subtracts D; V is multiplied by D, so divide instead")]),
        },
    ),
    dict(
        level="medium", formula="A = ½h(b + c)",
        intro="The given formula gives the area A of a trapezoid with height h and parallel sides of lengths b and c.",
        targets={
            "h": ("A, b, and c", "h = 2A/(b + c)", ["Multiply both sides by 2 to undo the ½: 2A = h(b + c).",
                                                    "Divide both sides by the whole sum (b + c): h = 2A/(b + c)."], [
                ("h = A/(2(b + c))", "this divides by 2 instead of multiplying by 2 to undo the ½"),
                ("h = 2A − (b + c)", "this subtracts (b + c); h is multiplied by (b + c), so divide instead"),
                ("h = 2A/b + c", "this divides by b only; the whole sum b + c must be in the denominator"),
                ("h = A/(b + c)", "this leaves out the ½ (multiply both sides by 2 first)")]),
            "b": ("A, h, and c", "b = 2A/h − c", ["Multiply both sides by 2: 2A = h(b + c).",
                                                  "Divide both sides by h: 2A/h = b + c.", "Subtract c: b = 2A/h − c."], [
                ("b = A/(2h) − c", "this divides by 2 instead of multiplying by 2 to undo the ½"),
                ("b = 2A/h + c", "this adds c instead of subtracting it"),
                ("b = (2A − c)/h", "this subtracts c before dividing by h, but c is inside the parentheses that h "
                 "multiplies")]),
        },
    ),
    dict(
        level="medium", formula="F = (9/5)C + 32",
        intro="The given formula converts a temperature of C degrees Celsius to F degrees Fahrenheit.",
        targets={
            "C": ("F", "C = (5/9)(F − 32)", ["Subtract 32 from both sides: F − 32 = (9/5)C.",
                                             "Multiply both sides by 5/9, the reciprocal of 9/5: C = (5/9)(F − 32)."], [
                ("C = (5/9)F − 32", "this multiplies by 5/9 before subtracting 32; subtract 32 first"),
                ("C = (9/5)(F − 32)", "this multiplies by 9/5 again instead of by its reciprocal, 5/9"),
                ("C = (5/9)(F + 32)", "this adds 32 instead of subtracting it")]),
        },
    ),
    dict(
        level="medium", formula="K = ½mv²",
        intro="The given formula gives the kinetic energy K of an object with mass m moving at speed v.",
        targets={
            "m": ("K and v", "m = 2K/v²", ["Multiply both sides by 2: 2K = mv².", "Divide both sides by v²: m = 2K/v²."], [
                ("m = K/(2v²)", "this divides by 2 instead of multiplying by 2 to undo the ½"),
                ("m = 2Kv²", "this multiplies by v² instead of dividing"),
                ("m = 2K/v", "this divides by v instead of v²")]),
        },
    ),
    dict(
        level="medium", formula="A = (x + y + z)/3",
        intro="The given formula gives the average A of three numbers x, y, and z.",
        targets={
            "z": ("A, x, and y", "z = 3A − x − y", ["Multiply both sides by 3: 3A = x + y + z.",
                                                    "Subtract x and y: z = 3A − x − y."], [
                ("z = A/3 − x − y", "this divides by 3 instead of multiplying by 3"),
                ("z = 3A − x + y", "this adds y instead of subtracting it"),
                ("z = 3(A − x − y)", "this multiplies x and y by 3 too; only A is multiplied by 3"),
                ("z = 3A + x + y", "this adds x and y instead of subtracting them")]),
        },
    ),
    dict(
        level="medium", formula="S = 2πr² + 2πrh",
        intro="The given formula gives the surface area S of a closed cylinder with radius r and height h.",
        targets={
            "h": ("S and r", "h = (S − 2πr²)/(2πr)", ["Subtract 2πr² from both sides: S − 2πr² = 2πrh.",
                                                      "Divide both sides by 2πr: h = (S − 2πr²)/(2πr)."], [
                ("h = S/(2πr) − 2πr²", "this divides only S by 2πr; subtract 2πr² first, then divide the whole "
                 "difference"),
                ("h = S − 2πr² − 2πr", "this subtracts 2πr; h is multiplied by 2πr, so divide instead"),
                ("h = (S − 2πr²)/(2π)", "this divides by 2π but not by r"),
                ("h = (S + 2πr²)/(2πr)", "this adds 2πr² instead of subtracting it")]),
        },
    ),
    dict(
        level="hard", formula="K = ½mv²",
        intro="The given formula gives the kinetic energy K of an object with mass m moving at speed v, where v > 0.",
        targets={
            "v": ("K and m", "v = √(2K/m)", ["Multiply both sides by 2 and divide by m: v² = 2K/m.",
                                             "Take the square root (v is positive): v = √(2K/m)."], [
                ("v = √(K/(2m))", "this divides by 2 instead of multiplying by 2 to undo the ½"),
                ("v = 2K/m", "this is v², not v: take the square root"),
                ("v = √(2Km)", "this multiplies by m instead of dividing")]),
        },
    ),
    dict(
        level="hard", formula="V = πr²h",
        intro="The given formula gives the volume V of a cylinder with radius r and height h.",
        targets={
            "r": ("V and h", "r = √(V/(πh))", ["Divide both sides by πh: r² = V/(πh).",
                                               "Take the square root (r is positive): r = √(V/(πh))."], [
                ("r = V/(πh)", "this is r², not r: take the square root"),
                ("r = V/(2πh)", "this divides by 2 to undo the square; undo a square with a square root"),
                ("r = √(πhV)", "this multiplies by πh instead of dividing")]),
        },
    ),
    dict(
        level="hard", formula="F = Gm₁m₂/r²",
        intro="The given formula gives the gravitational force F between two objects with masses m₁ and m₂ whose "
        "centers are a distance r apart, where G is a constant.",
        targets={
            "r": ("F, G, m₁, and m₂", "r = √(Gm₁m₂/F)", ["Multiply both sides by r² and divide by F: r² = Gm₁m₂/F.",
                                                         "Take the square root (r is positive): r = √(Gm₁m₂/F)."], [
                ("r = Gm₁m₂/F", "this is r², not r: take the square root"),
                ("r = √(F/(Gm₁m₂))", "this flips the fraction; r² = Gm₁m₂/F"),
                ("r = √(FGm₁m₂)", "this multiplies by F instead of dividing")]),
        },
    ),
    dict(
        level="hard", formula="T = 2π√(L/g)",
        intro="The given formula gives the time T, in seconds, for one full swing of a pendulum of length L, where g "
        "is a constant.",
        targets={
            "L": ("T and g", "L = gT²/(4π²)", ["Divide both sides by 2π: T/(2π) = √(L/g).",
                                               "Square both sides: T²/(4π²) = L/g.", "Multiply by g: L = gT²/(4π²)."], [
                ("L = gT/(2π)", "this forgets to square both sides to undo the square root"),
                ("L = gT²/(2π)", "this squares T but not 2π: (2π)² = 4π²"),
                ("L = T²/(4π²g)", "this divides by g instead of multiplying by g")]),
        },
    ),
    dict(
        level="hard", formula="1/f = 1/a + 1/b",
        intro="For a thin lens, the given formula relates the focal length f, the distance a from an object to the "
        "lens, and the distance b from the lens to the image.",
        targets={
            "b": ("a and f", "b = af/(a − f)", ["Subtract 1/a: 1/b = 1/f − 1/a = (a − f)/(af).",
                                                "Flip both sides: b = af/(a − f)."], [
                ("b = f − a", "this flips each fraction separately; 1/b = 1/f − 1/a does not mean b = f − a"),
                ("b = af/(f − a)", "this subtracts in the wrong order: 1/f − 1/a = (a − f)/(af)"),
                ("b = (a − f)/(af)", "this is 1/b; flip it to get b")]),
            "f": ("a and b", "f = ab/(a + b)", ["Add the fractions: 1/f = (b + a)/(ab).",
                                                "Flip both sides: f = ab/(a + b)."], [
                ("f = a + b", "this flips each fraction separately; 1/f = 1/a + 1/b does not mean f = a + b"),
                ("f = (a + b)/(ab)", "this is 1/f; flip it to get f"),
                ("f = ab/(a − b)", "this subtracts the fractions instead of adding them")]),
        },
    ),
    dict(
        level="hard", formula="A = P(1 + r)²",
        intro="The given formula gives the amount A in an account after 2 years when P dollars are invested at an "
        "annual interest rate r, compounded once a year, where r > 0.",
        targets={
            "r": ("A and P", "r = √(A/P) − 1", ["Divide both sides by P: (1 + r)² = A/P.",
                                                "Take the square root: 1 + r = √(A/P).", "Subtract 1: r = √(A/P) − 1."], [
                ("r = √(A/P − 1)", "this subtracts 1 before taking the square root; take the square root of A/P first"),
                ("r = A/P − 1", "this forgets the square root"),
                ("r = √(A/P) + 1", "this adds 1 instead of subtracting it"),
                ("r = (A/P − 1)/2", "this divides by 2 to undo the square; undo a square with a square root")]),
        },
    ),
]


def solve_formula(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian (Nov 25): 'A = ½h(b + c); which equation gives h?' belongs in Advanced Math (equivalent expressions).
    Easy: one or two steps (I = Prt, P = 2l + 2w). Medium: undo a fraction or a sum (trapezoid, Celsius, average).
    Hard: square roots, squares, and reciprocals (K = ½mv² for v, the pendulum, the lens formula). Multiple choice."""
    f = rng.choice([f for f in FORMULAS if f["level"] == level])
    var = rng.choice(sorted(f["targets"]))
    terms, key, steps, mistakes = f["targets"][var]
    stem = f"{f['intro']} Which equation correctly gives {var} in terms of {terms}?"
    item = _text_item("solve_formula", EQUIV, level, stem, key, list(steps), list(mistakes), passage=f["formula"])
    item.truth = {"formula": f["formula"], "var": var}
    return item


def poly_division(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Synthetic Division. Easy: which choice is a factor of p(x) (a zero x = k means a factor x − k; Desmos: does
    the graph cross at k?). Medium: the remainder when p(x) is divided by x − k (grid-in allowed). Hard: the quotient,
    sometimes with a missing power, so the 0 placeholder matters."""
    if level == "easy":
        while True:
            roots = rng.sample(nz(-6, 6), 3)
            cs = expand(*[[1, -r] for r in roots])
            pool = []
            for r in roots:  # the zero's sign flipped
                if -r not in roots:
                    pool.append((factor(1, r), f"x + {abs(r)} = 0 at x = {num(-r)}, and p({num(-r)}) = "
                                 f"{num(evaluate(cs, -r))}, not 0; the zero x = {num(r)} gives the factor "
                                 f"{factor(1, -r)}" if r > 0 else
                                 f"x {MINUS} {abs(r)} = 0 at x = {num(-r)}, and p({num(-r)}) = {num(evaluate(cs, -r))}, "
                                 f"not 0; the zero x = {num(r)} gives the factor {factor(1, -r)}"))
            c0 = cs[-1]
            for v in (c0, -c0):  # the constant term read as a zero
                if v not in roots and abs(v) <= 60:
                    pool.append((factor(1, -v), f"{num(v)} comes from the constant term; p({num(v)}) = "
                                 f"{num(evaluate(cs, v))}, not 0"))
            if len(pool) >= 3 and all(c for c in cs[1:]):
                break
        r = rng.choice(roots)
        key = factor(1, -r)
        stem = f"The polynomial p is defined by p(x) = {poly(cs)}. Which of the following is a factor of p(x)?"
        _, rem = synthetic(cs, r)
        steps = [
            f"(x {MINUS} k) is a factor of p(x) exactly when p(k) = 0 (the graph crosses the x-axis at x = k).",
            f"Test the choice {key}: k = {num(r)}, and p({num(r)}) = {num(evaluate(cs, r))}. Synthetic division by "
            f"{key} also leaves a remainder of {num(rem)}.",
            f"So {key} is a factor of p(x).",
        ]
        item = _text_item("poly_division", EQUIV, level, stem, key, steps, pool)
        item.truth = {"cs": cs}
        return item

    if level == "medium":
        while True:
            cs = [1, rng.randint(-6, 6), rng.choice(nz(-9, 9)), rng.choice(nz(-12, 12))]
            k = rng.choice(nz(-3, 4))
            q, rem = synthetic(cs, k)
            pool = [
                (evaluate(cs, -k), f"this is p({num(-k)}); dividing by {mm.lin(1, -k)} means plugging in x = {num(k)}"),
                (Fraction(cs[-1]), "this is the constant term of p(x), not the remainder"),
                (q[-1], "this is the last number of the quotient row; the remainder is the number after it"),
                (synthetic(cs, k, subtract=True)[1], "this subtracts instead of adding in each column of the "
                 "synthetic division"),
            ]
            if k != 1:
                pool.append((evaluate(cs, 1), "this is p(1), the sum of the coefficients"))
            if rem and cs[1] and len({rem} | {v for v, _ in pool}) >= 4:
                break
        stem = f"The polynomial p is defined by p(x) = {poly(cs)}. What is the remainder when p(x) is divided by " \
               f"{mm.lin(1, -k)}?"
        steps = [
            f"Set the divisor to 0: {mm.lin(1, -k)} = 0 gives k = {num(k)}.",
            f"Synthetic division with k = {num(k)} on the coefficients {', '.join(num(c) for c in cs)}: the bottom row "
            f"is {', '.join(num(c) for c in q)}, {num(rem)}.",
            f"The last number is the remainder: {num(rem)}. (Shortcut: the remainder equals p({num(k)}) = {num(rem)}.)",
        ]
        item = _item("poly_division", EQUIV, level, fmt, stem, rem, steps, pool, positive_only=False)
        item.truth = {"cs": cs, "k": k}
        return item

    # hard: the quotient, sometimes with a missing power (0 placeholder)
    while True:
        k = rng.choice(nz(-4, 4))
        u, v = rng.choice(nz(-6, 6)), rng.choice(nz(-9, 9))
        if rng.random() < 0.6:  # force a missing power in p(x)
            if rng.random() < 0.5:
                u = k  # x² coefficient u − k = 0
            elif v % 1 == 0 and k and (k * u) != 0:
                v = k * u  # x coefficient v − ku = 0
        if not (u and v):
            continue
        cs = expand([1, -k], [1, u, v])
        key = poly([1, u, v])
        pool = [
            (poly(synthetic(cs, -k)[0]), f"this uses {num(-k)} (or subtracts in each column); for {mm.lin(1, -k)}, "
             f"divide with k = {num(k)} and add"),
            (poly(cs[:3]), "this drops the last term instead of dividing"),
            (poly([1, u, v, 0]), "this starts the quotient at the same power as p(x); it is one degree lower"),
        ]
        if 0 in cs[1:]:
            short = [c for c in cs if c != 0]
            row, _ = synthetic(short, k)
            pool.append((poly(row + [0] * (3 - len(row))) if len(row) < 3 else poly(row),
                         "this leaves out the 0 for the missing power, so every column after it shifts"))
        seen, kept = {key}, []
        for t_, w in pool:
            if t_ not in seen:
                seen.add(t_)
                kept.append((t_, w))
        pool = kept
        if len(pool) >= 3:
            break
    stem = (f"The polynomial p is defined by p(x) = {poly(cs)}. Which of the following is the quotient when p(x) is "
            f"divided by {mm.lin(1, -k)}?")
    row = [num(c) for c in cs]
    steps = [
        f"Set the divisor to 0: k = {num(k)}. List every coefficient, with 0 for a missing power: {', '.join(row)}.",
        f"Bring down the 1, then multiply by {num(k)} and add, column by column: the bottom row is 1, {num(u)}, "
        f"{num(v)}, 0.",
        f"The last number (0) is the remainder; the rest are the quotient, one degree lower: {key}.",
    ]
    item = _text_item("poly_division", EQUIV, level, stem, key, steps, pool)
    item.truth = {"cs": cs, "k": k}
    return item


# ============================================================================= Nonlinear equations


def surd(n: int) -> tuple[int, int]:
    """n = s² · d with d square-free: surd(40) -> (2, 10)."""
    s = 1
    f = 2
    while f * f <= n:
        while n % (f * f) == 0:
            n //= f * f
            s *= f
        f += 1
    return s, n


def roots_text(p: int, D: int, den: int) -> str:
    """(p ± √D)/den, simplified the way the SAT prints it: roots_text(4, 40, 4) -> '(2 ± √10)/2'."""
    s, d = surd(D)
    g = math.gcd(math.gcd(abs(p), s), abs(den))
    p, s, den = p // g, s // g, den // g
    if den < 0:
        p, den = -p, -den
    rad = (str(s) if s != 1 else "") + f"√{d}" if d != 1 else str(s)
    top = f"{num(p)} ± {rad}" if p else f"±{rad}"
    return top if den == 1 else f"({top})/{den}"


def quadratic_solve(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Solving Quadratics. Easy: x² + bx + c = 0 factors; the positive (or negative) solution. Medium: a ≠ 1, a
    fraction solution, or the sum of the solutions. Hard: the quadratic formula with an irrational answer, the deck's
    traps: the 4 in 4ac forgotten, b used instead of −b, dividing by 2 instead of 2a."""
    if level == "easy":
        while True:
            r1, r2 = rng.randint(2, 9), rng.randint(-9, -1)
            if r1 != -r2:
                break
        cs = [1, -(r1 + r2), r1 * r2]
        want_pos = rng.random() < 0.6
        ans, other = (r1, r2) if want_pos else (r2, r1)
        word = "positive" if want_pos else "negative"
        stem = f"What is the {word} solution to the given equation?"
        mistakes = [
            (Fraction(-ans), f"this has the wrong sign: the factor {factor(1, -ans)} is 0 when x = {num(ans)}"),
            (Fraction(-other), f"this is the number in the other factor, {factor(1, -other)}; that factor gives x = "
             f"{num(other)}"),
            (Fraction(other), f"this is the {'negative' if want_pos else 'positive'} solution; the question asks for "
             f"the {word} one"),
            (Fraction(cs[2]), "this is the constant term of the equation, not a solution"),
            (Fraction(-cs[1]) if -cs[1] not in (ans, 0) else Fraction(cs[1]),
             "this is the sum of the solutions, not one solution"),
        ]
        steps = [
            f"Factor: find two numbers that multiply to {num(cs[2])} and add to {num(cs[1])}: {num(-r1)} and "
            f"{num(-r2)}.",
            f"So {poly(cs)} = {factor(1, -r1)}{factor(1, -r2)} = 0.",
            f"Set each factor equal to 0: x = {num(r1)} or x = {num(r2)}. The {word} solution is {num(ans)}.",
        ]
        item = _item("quadratic_solve", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes,
                     passage=f"{poly(cs)} = 0", positive_only=False)
        item.truth = {"cs": cs}
        return item

    if level == "medium":
        while True:
            p, q, s = rng.randint(2, 5), rng.randint(1, 9), rng.randint(1, 9)
            if math.gcd(p, q) == 1 and q % p and q != s:
                break
        cs = [p, p * s - q, -q * s]  # (px − q)(x + s)
        if cs[1] == 0:
            cs = [p, p * s - q, -q * s]
        if rng.random() < 0.5 or cs[1] == 0:
            ans = Fraction(q, p)
            stem = "What is the positive solution to the given equation?"
            mistakes = [
                (Fraction(q), f"this forgets to divide by {p}: {mm.lin(p, -q)} = 0 gives x = {q}/{p}"),
                (Fraction(-q, p), f"this has the wrong sign: {mm.lin(p, -q)} = 0 gives x = {q}/{p}"),
                (Fraction(s), f"this is the number in the factor {factor(1, s)}; that factor gives x = {num(-s)}"),
                (Fraction(p, q), "this flips the fraction"),
                (Fraction(-s), "this is the negative solution; the question asks for the positive one"),
            ]
            last = f"Set each factor equal to 0: x = {num(ans)} or x = {num(-s)}. The positive solution is {num(ans)}."
        else:
            ans = Fraction(-cs[1], p)
            stem = "What is the sum of the solutions to the given equation?"
            mistakes = [
                (Fraction(cs[1], p), "this has the wrong sign: the sum of the solutions is −b/a"),
                (Fraction(cs[2], p), "this is the product of the solutions, c/a"),
                (Fraction(-cs[1]), f"this forgets to divide by a = {p}"),
                (Fraction(q - s), f"this uses {q} instead of {q}/{p} as a solution"),
                (Fraction(q + s, p), "this adds the two solutions with the wrong sign on one of them"),
            ]
            last = (f"Set each factor equal to 0: x = {num(Fraction(q, p))} or x = {num(-s)}. The sum is "
                    f"{num(Fraction(q, p))} + ({num(-s)}) = {num(ans)}. (Shortcut: −b/a = {num(ans)}.)")
        steps = [
            f"Factor: {poly(cs)} = {factor(p, -q)}{factor(1, s)} (check by multiplying it back out).",
            last,
        ]
        item = _item("quadratic_solve", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes,
                     passage=f"{poly(cs)} = 0", positive_only=False, fractions_ok=True)
        item.truth = {"cs": cs}
        return item

    # hard: the quadratic formula, irrational solutions
    while True:
        a, b, c = rng.randint(1, 4), rng.choice(nz(-9, 9)), rng.choice(nz(-9, 9))
        D = b * b - 4 * a * c
        if D <= 0 or math.isqrt(D) ** 2 == D:
            continue
        key = roots_text(-b, D, 2 * a)
        pool = []
        D2 = b * b - a * c
        if D2 > 0 and math.isqrt(D2) ** 2 != D2:
            pool.append((roots_text(-b, D2, 2 * a), "this forgets the 4 in b² − 4ac"))
        pool.append((roots_text(b, D, 2 * a), "this uses b instead of −b at the start of the formula"))
        if a > 1:
            pool.append((roots_text(-b, D, 2), f"this divides by 2 instead of 2a = {2 * a}"))
        else:
            pool.append((roots_text(-b, D, 1), "this forgets to divide by 2a = 2"))
        D3 = b * b + 4 * a * c
        if D3 > 0 and math.isqrt(D3) ** 2 != D3:
            pool.append((roots_text(-b, D3, 2 * a), "this gets the sign of 4ac wrong (b² − 4ac with c = "
                         f"{num(c)} is {b * b} {'+' if c < 0 else MINUS} {abs(4 * a * c)})"))
        if len(pool) >= 3 and _distinct(key, pool):
            break
    s, d = surd(D)
    steps = [
        f"Identify a = {a}, b = {num(b)}, c = {num(c)}.",
        f"Plug into x = ({MINUS}b ± √(b² {MINUS} 4ac))/(2a): x = ({num(-b)} ± √({b * b} {'+' if c < 0 else MINUS} "
        f"{abs(4 * a * c)}))/{2 * a} = ({num(-b)} ± √{D})/{2 * a}.",
        (f"Simplify the root: √{D} = {s}√{d}, then divide every term by any common factor: {key}." if s > 1 else
         f"Divide every term by any common factor: {key}."),
    ]
    item = _text_item("quadratic_solve", NONLIN_EQ, level, "What are the solutions to the given equation?", key,
                      steps, pool, passage=f"{poly([a, b, c])} = 0")
    item.truth = {"cs": [a, b, c]}
    return item


def _set_text(values) -> str:
    vs = sorted(set(values))
    return " and ".join(num(v) for v in vs) if len(vs) > 1 else f"{num(vs[0])} only"


def extraneous(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Undefined and Extraneous: radical equations. Easy: √(ax + c) = d (square both sides). Medium: the deck's
    √(x + 6) = x, where squaring adds a solution that fails the check. Hard: √(ax + b) + d = x, so the root must be
    isolated first. Multiple choice asks for all the solutions; grid-in asks for the solution."""
    if level == "easy":
        while True:
            a, d, c = rng.choice([1, 1, 2, 3]), rng.randint(2, 9), rng.choice(nz(-9, 12))
            if (d * d - c) % a == 0 and (d * d - c) // a > 0 and (d - c) % a == 0:
                break
        ans = Fraction(d * d - c, a)
        inside = mm.lin(a, c)
        mistakes = [
            (Fraction(d - c, a), f"this forgets to square {d}: undo a square root by squaring both sides"),
            (Fraction(d * d + c, a), f"this adds {num(abs(c))} instead of subtracting it" if c > 0 else
             f"this subtracts {num(abs(c))} instead of adding it"),
            (Fraction(d * d, a), f"this leaves out the {num(c)} under the square root"),
            (Fraction(d * d - c), f"this forgets to divide by {a}") if a > 1 else
            (Fraction((d - c) ** 2), f"this subtracts {num(c)} before squaring"),
        ]
        steps = [
            f"Square both sides: {inside} = {d * d}.",
            (f"Subtract {num(c)}: {mm.term(a)} = {d * d - c}" if c > 0 else f"Add {num(-c)}: {mm.term(a)} = {d * d - c}")
            + (f", so x = {num(ans)}." if a > 1 else "."),
            f"Check: √({inside.replace('x', '(' + num(ans) + ')') if a > 1 else num(ans) + signed(c)}) = √{d * d} = "
            f"{d} ✓",
        ]
        item = _item("extraneous", NONLIN_EQ, level, fmt, "What is the solution to the given equation?", ans, steps,
                     mistakes, passage=f"√({inside}) = {d}", positive_only=False)
        item.truth = {"a": a, "c": c, "d": d, "shift": 0}
        return item

    while True:
        if level == "medium":  # √(px + q) = x
            dd = 0
            r1, r2 = rng.randint(2, 10), rng.randint(-6, -1)
        else:  # √(ax + b) + d = x
            dd = rng.randint(1, 5)
            r1, r2 = rng.randint(dd + 1, dd + 9), rng.randint(dd - 8, dd - 1)
        a, b = r1 + r2 - 2 * dd, dd * dd - r1 * r2
        if a > 0 and b and r2 != 0 and r1 != -r2:
            break
    inside = mm.lin(a, b)
    passage = f"√({inside}) = x" if dd == 0 else f"√({inside}) + {dd} = x"
    quad = [1, -(r1 + r2), r1 * r2]
    iso = "x" if dd == 0 else f"x {MINUS} {dd}"
    steps = [
        (f"Isolate the square root: √({inside}) = {iso}. " if dd else "")
        + f"Square both sides: {inside} = " + ("x²." if dd == 0 else f"({iso})² = {poly([1, -2 * dd, dd * dd])}."),
        f"Set it equal to 0 and factor: {poly(quad)} = {factor(1, -r1)}{factor(1, -r2)} = 0, so x = {num(r1)} or "
        f"x = {num(r2)}.",
        f"Check x = {num(r1)}: √({a * r1 + b}) = {r1 - dd}" + (f", and {r1 - dd} + {dd} = {r1}" if dd else "")
        + " ✓ Keep it.",
        f"Check x = {num(r2)}: √({a * r2 + b}) = {abs(r2 - dd)}" + (f", and {abs(r2 - dd)} + {dd} = "
                                                                     f"{abs(r2 - dd) + dd}" if dd else "")
        + f", not {num(r2)} ✗ Extraneous: a square root is never negative.",
    ]
    if fmt == "spr":
        mistakes = [
            (Fraction(r2), "this is the extraneous solution: it solves the squared equation but fails the check in "
             "the original"),
            (Fraction(-r1), f"this has the wrong sign: the factor {factor(1, -r1)} gives x = {num(r1)}"),
            (Fraction(r1 - dd), "this is the value of the square root, not of x") if dd else
            (Fraction(-r2), f"this reads the number in the factor {factor(1, -r2)} with the wrong sign, and that "
             "solution is extraneous anyway"),
        ]
        item = _item("extraneous", NONLIN_EQ, level, "spr", "What is the solution to the given equation?", r1, steps,
                     mistakes, passage=passage, positive_only=False)
    else:
        key = _set_text([r1])
        pool = [
            (_set_text([r2]), f"this keeps the extraneous solution and drops the real one; x = {num(r1)} checks"),
            (_set_text([r1, r2]), f"this skips the check: x = {num(r2)} solves the squared equation but not the "
             "original"),
            ("There are no solutions.", f"x = {num(r1)} checks in the original equation"),
            (_set_text([-r1, -r2]), "this flips the signs when reading the solutions from the factors"),
        ]
        item = _text_item("extraneous", NONLIN_EQ, level,
                          "Which of the following gives all the solutions to the given equation?", key, steps, pool,
                          passage=passage)
    item.truth = {"a": a, "b": b, "d": dd}
    return item


# ============================================================================= Nonlinear functions


def undefined_value(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Undefined Functions: set the denominator to 0. Easy: f(x) = (2x − 6)/(x + 5). Medium: the denominator is
    px + q, so the answer is a fraction. Hard: f(x) = 7/(x² − 10x + c) is undefined for exactly one value of x, so the
    denominator is a perfect square: c = (b/2)²."""
    if level in ("easy", "medium"):
        while True:
            n = rng.choice(nz(-9, 9))
            na = rng.randint(1, 4)
            if level == "easy":
                p, q = 1, rng.choice(nz(-9, 9, -n, n))
            else:
                p = rng.randint(2, 6)
                q = rng.choice([v for v in nz(-15, 15) if v % p])
            ans = Fraction(-q, p)
            if ans != n:
                break
        top, bottom = mm.lin(na, -na * n), mm.lin(p, q)
        stem = f"The function f is defined by f(x) = ({top})/({bottom}). What value of x makes f(x) undefined?"
        mistakes = [
            (-ans, f"this has the wrong sign: {bottom} = 0 when x = {num(ans)}"),
            (Fraction(n), f"this makes the numerator 0, so f({num(n)}) = 0, which is defined; only a 0 in the "
             "denominator makes f undefined"),
            (Fraction(-n), "this makes neither part 0; only a 0 in the denominator makes f undefined"),
        ]
        if p > 1:
            mistakes = [mistakes[0], (Fraction(-q), f"this forgets to divide by {p}"),
                        (Fraction(-p, q), "this flips the fraction")] + mistakes[1:]
        steps = [
            f"A fraction is undefined when its denominator is 0: {bottom} = 0.",
            f"Solve: x = {num(ans)}.",
        ]
        item = _item("undefined_value", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False,
                     fractions_ok=p > 1)
        item.truth = {"den": [p, q]}
        return item

    m = rng.randint(3, 9)
    sgn = rng.choice([1, -1])
    k = rng.randint(2, 15)
    b = -2 * m * sgn
    stem = (f"The function f is defined by f(x) = {k}/({poly([1, b, 0])} + c), where c is a constant. If f(x) is "
            "undefined for exactly one value of x, what is the value of c?")
    mistakes = [
        (Fraction(abs(b)), f"this uses the coefficient {abs(b)} itself; c must make the denominator a perfect square"),
        (Fraction(m), f"this is half of {abs(b)} but not squared: c = ({abs(b)}/2)²"),
        (Fraction(b * b), f"this squares {abs(b)} without halving it first"),
        (Fraction(b * b, 2), f"this divides {b * b} by 2 instead of by 4"),
        (Fraction(-m * m), "this has the wrong sign"),
    ]
    steps = [
        f"f(x) is undefined where the denominator is 0. Exactly one such value means {poly([1, b, 0])} + c = 0 has "
        "exactly one solution, so the denominator is a perfect square.",
        f"Half of the x-coefficient is {num(b // 2)}, and ({num(b // 2)})² = {m * m}: "
        f"{poly([1, b, m * m])} = {factor(1, b // 2)}².",
        f"So c = {m * m}. (Or: b² {MINUS} 4ac = {b * b} {MINUS} 4c = 0 gives c = {m * m}.)",
    ]
    item = _item("undefined_value", NONLIN_FN, level, fmt, stem, m * m, steps, mistakes, positive_only=False)
    item.truth = {"b": b}
    return item


def poly_zeros(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Roots and Zeros: root = zero = x-intercept, where f(x) = 0. Easy: f(x) = (x − 7)(x + 3); which point is an
    x-intercept (grid-in: the positive zero). Medium: f(x) = x² − x − 6 must be factored first. Hard: three factors, one
    with a coefficient, f(x) = (x + 3)(2x − 5)(x − 1): the sum of the zeros."""
    if level in ("easy", "medium"):
        while True:
            a, b = rng.randint(1, 9), rng.randint(1, 9)  # zeros a and −b
            if a != b:
                break
        cs = [1, b - a, -a * b]
        shown = f"{factor(1, -a)}{factor(1, b)}" if level == "easy" else poly(cs)
        stem = f"The function f is defined by f(x) = {shown}."
        steps = ([] if level == "easy" else
                 [f"Factor: two numbers that multiply to {num(-a * b)} and add to {num(b - a)} are {num(-a)} and "
                  f"{b}, so f(x) = {factor(1, -a)}{factor(1, b)}."])
        steps.append(f"Set each factor equal to 0: x = {a} or x = {num(-b)}. These are the zeros of f, and the "
                     f"x-intercepts are ({a}, 0) and ({num(-b)}, 0).")
        if fmt == "spr":
            stem += " What is the positive zero of f?"
            mistakes = [
                (Fraction(b), f"this reads the number in the factor {factor(1, b)} with the wrong sign; it gives x = "
                 f"{num(-b)}"),
                (Fraction(-a), f"this has the wrong sign: {factor(1, -a)} = 0 when x = {a}"),
                (Fraction(-b), "this is the negative zero"),
                (Fraction(-a * b), "this is f(0), the y-intercept"),
            ]
            item = _item("poly_zeros", NONLIN_FN, level, "spr", stem, a, steps, mistakes, positive_only=False)
        elif level == "easy":
            stem += " Which of the following is an x-intercept of the graph of y = f(x) in the xy-plane?"
            zero, other = rng.choice([(a, -b), (-b, a)])
            key = point(zero, 0)
            pool = [
                (point(-zero, 0), f"this has the wrong sign: f({num(-zero)}) = {num(evaluate(cs, -zero))}, not 0"),
                (point(-other, 0), f"this reads the number in the other factor with the wrong sign: f({num(-other)}) "
                 f"= {num(evaluate(cs, -other))}"),
                (point(0, -a * b), "this is the y-intercept (where x = 0), not an x-intercept"),
            ]
            item = _text_item("poly_zeros", NONLIN_FN, level, stem, key, steps, pool)
        else:
            stem += " Which of the following are the x-intercepts of the graph of y = f(x) in the xy-plane?"

            def two(p, q):
                lo, hi = sorted([p, q])
                return f"{point(lo, 0)} and {point(hi, 0)}"

            key = two(a, -b)
            pool = [
                (two(-a, b), "this flips the signs when reading the zeros from the factors"),
                (f"{point(0, min(a, -b))} and {point(0, max(a, -b))}", "this puts the zeros on the y-axis; an "
                 "x-intercept has y = 0, not x = 0"),
                (point(0, -a * b), f"this is the y-intercept, where x = 0: f(0) = {num(-a * b)}"),
            ]
            for p in range(1, a * b + 1):  # another factor pair of the constant: right product, wrong sum
                q = a * b // p
                if a * b % p == 0 and {p, q} != {a, b} and p < q:
                    pool.append((two(p, -q) if a > b else two(-p, q), f"these multiply to {num(-a * b)} but don't add "
                                 f"to {num(b - a)}, so they don't factor f(x)"))
                    break
            item = _text_item("poly_zeros", NONLIN_FN, level, stem, key, steps, pool)
        item.truth = {"cs": cs}
        return item

    while True:
        p, q, r, a = rng.randint(1, 9), rng.randint(1, 9), rng.randint(1, 9), rng.randint(2, 5)
        if math.gcd(a, q) == 1 and q % a and len({-p, Fraction(q, a), r}) == 3:
            break
    zeros = [Fraction(-p), Fraction(q, a), Fraction(r)]
    ans = sum(zeros)
    stem = (f"The function f is defined by f(x) = {factor(1, p)}{factor(a, -q)}{factor(1, -r)}. What is the sum of "
            "the zeros of f?")
    mistakes = [
        (Fraction(-p + q + r), f"this uses {q} instead of {q}/{a}: {mm.lin(a, -q)} = 0 gives x = {q}/{a}"),
        (-ans, "this flips the sign of every zero"),
        (Fraction(p) + Fraction(q, a) + r, f"this gives the zero from {factor(1, p)} the wrong sign"),
        (Fraction(-p) + Fraction(a, q) + r, "this flips the fraction"),
        (zeros[0] * zeros[1] * zeros[2], "this is the product of the zeros, not the sum"),
    ]
    steps = [
        f"Set each factor equal to 0: x = {num(-p)}, x = {q}/{a}, and x = {r}.",
        f"Add them: {num(-p)} + {q}/{a} + {r} = {num(ans)}.",
    ]
    item = _item("poly_zeros", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False,
                 fractions_ok=True)
    item.truth = {"zeros": zeros}
    return item


def parabola_vertex(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Finding the Vertex. Easy: vertex form f(x) = a(x − h)² + k (watch the sign: (x + 4) means h = −4); the
    vertex, or the minimum/maximum value. Medium: standard form, x = −b/2a, then plug in. Hard: factored form
    f(x) = a(x − p)(x − q): halfway between the zeros, then plug in for the minimum or maximum value."""
    a = rng.choice(nz(-3, 3))
    word = "minimum" if a > 0 else "maximum"
    if level == "easy":
        while True:
            h, k = rng.choice(nz(-9, 9)), rng.choice(nz(-9, 9))
            if abs(h) != abs(k):
                break
        shown = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        stem = f"The function f is defined by f(x) = {shown}."
        steps = [
            f"Vertex form a(x {MINUS} h)² + k shows the vertex (h, k). The sign inside flips: {factor(1, -h)} means "
            f"h = {num(h)}.",
            f"So the vertex is {point(h, k)}. Since a = {num(a)} is {'positive' if a > 0 else 'negative'}, the "
            f"parabola opens {'up' if a > 0 else 'down'} and the vertex is a {word}.",
        ]
        if fmt == "mcq" and rng.random() < 0.5:
            stem += " What is the vertex of the graph of y = f(x) in the xy-plane?"
            pool = [
                (point(-h, k), f"this misses the sign flip: {factor(1, -h)} means h = {num(h)}"),
                (point(h, -k), f"this changes the sign of k; the {signed(k).strip()} outside is k = {num(k)}"),
                (point(-h, -k), "this flips both signs; only the number inside the parentheses flips"),
                (point(k, h), "this swaps the coordinates"),
            ]
            item = _text_item("parabola_vertex", NONLIN_FN, level, stem, point(h, k), steps, pool)
        else:
            stem += f" What is the {word} value of f(x)?"
            mistakes = [
                (Fraction(h), "this is the x-coordinate of the vertex; the value of f(x) is the y-coordinate"),
                (Fraction(-k), "this has the wrong sign"),
                (Fraction(-h), "this is the x-coordinate of the vertex with the wrong sign"),
                (Fraction(a * h * h + k), "this is f(0), the y-intercept"),
            ]
            steps.append(f"The {word} value of f(x) is the y-coordinate of the vertex: {num(k)}.")
            item = _item("parabola_vertex", NONLIN_FN, level, fmt, stem, k, steps, mistakes, positive_only=False)
        item.truth = {"cs": expand([a], [1, -2 * h, h * h]) and [a, -2 * a * h, a * h * h + k]}
        return item

    if level == "medium":
        while True:
            h, c = rng.choice(nz(-6, 6)), rng.choice(nz(-15, 15))
            b = -2 * a * h
            k = c - a * h * h
            if k and k != c and abs(h) > 1:
                break
        cs = [a, b, c]
        stem = f"The function f is defined by f(x) = {poly(cs)}."
        steps = [f"For ax² + bx + c, the vertex has x = {MINUS}b/(2a) = {MINUS}({num(b)})/(2 · {par(a)}) = {num(h)}."]
        if rng.random() < 0.5:
            stem += " What is the x-coordinate of the vertex of the graph of y = f(x) in the xy-plane?"
            ans = h
            mistakes = [
                (Fraction(-h), f"this forgets the minus sign in {MINUS}b/(2a)"),
                (Fraction(2 * h), "this divides by a instead of 2a"),
                (Fraction(-b, 2), "this divides by 2 instead of 2a") if abs(a) > 1 else
                (Fraction(-2 * h), "this divides by a instead of 2a and loses the minus sign"),
                (Fraction(k), "this is the y-coordinate of the vertex"),
            ]
        else:
            stem += f" What is the {word} value of f(x)?"
            ans = k
            steps.append(f"Plug it back in: f({num(h)}) = {par(a)}({num(h)})² + {par(b)}({num(h)}) + {par(c)} = "
                         f"{num(k)}.")
            mistakes = [
                (Fraction(h), "this is the x-coordinate of the vertex; the question asks for the value of f(x)"),
                (Fraction(c), "this is f(0), the y-intercept"),
                (evaluate(cs, -h), f"this plugs in {num(-h)}; the minus sign in {MINUS}b/(2a) was dropped"),
                (Fraction(-k), "this has the wrong sign"),
            ]
        item = _item("parabola_vertex", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False)
        item.truth = {"cs": cs}
        return item

    while True:
        p = rng.randint(-9, 6)
        q = p + 2 * rng.randint(1, 5)
        if p and q and p != -q:
            break
    m = (p + q) // 2
    cs = expand([a], [1, -p], [1, -q])
    ans = evaluate(cs, m)
    stem = f"The function f is defined by f(x) = {lead(a)}{factor(1, -p)}{factor(1, -q)}. What is the {word} value " \
           "of f(x)?"
    mistakes = [
        (Fraction(m), "this is the x-coordinate of the vertex; the question asks for the value of f(x)"),
        (Fraction(a * p * q), "this is f(0), the y-intercept"),
        (-ans, "this has the wrong sign"),
        (evaluate(cs, -m), f"this plugs in {num(-m)} instead of {num(m)}"),
    ]
    steps = [
        f"The zeros are x = {num(p)} and x = {num(q)}. A parabola is symmetric, so the vertex is halfway between "
        f"them: x = ({num(p)} + {par(q)})/2 = {num(m)}.",
        f"Plug it back in: f({num(m)}) = {lead(a)}({num(m)} {MINUS} {par(p)})({num(m)} {MINUS} {par(q)}) = "
        f"{num(ans)}.",
        f"a = {num(a)} is {'positive' if a > 0 else 'negative'}, so this is the {word} value.",
    ]
    item = _item("parabola_vertex", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False)
    item.truth = {"cs": cs}
    return item


def par(n) -> str:
    """A number ready to sit after an operation: '3', '(−2)'."""
    return num(n) if n >= 0 else f"({num(n)})"


def graph_shift(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Deck, Transformations and the K & H trick (K outside tells the truth; H inside lies). Easy: 'shifted 3 units right
    and 2 units up; which equation defines g?'. Medium: f has vertex (2, −3) and g(x) = f(x − 4) + 5: the vertex of g.
    Hard: a reflection too, g(x) = −f(x − 4) + 5. Grid-in asks for one coordinate."""
    if level == "easy":
        while True:
            h, k = rng.randint(1, 9), rng.randint(1, 9)
            if h != k:
                break
        sh, sk = rng.choice([1, -1]), rng.choice([1, -1])  # right/left, up/down

        def g(dx, dy):
            return f"g(x) = f({mm.lin(1, -dx)}){signed(dy)}"

        stem = (f"The graph of y = f(x) is shifted {h} units {'right' if sh > 0 else 'left'} and {k} units "
                f"{'up' if sk > 0 else 'down'} to give the graph of y = g(x). Which equation defines g?")
        key = g(sh * h, sk * k)
        pool = [
            (g(-sh * h, sk * k), f"this moves the graph {h} units {'left' if sh > 0 else 'right'}: inside the "
             "parentheses the sign does the opposite (H lies)"),
            (g(sk * k, sh * h), "this swaps the shifts: the horizontal shift goes inside the parentheses, the vertical "
             "shift outside"),
            (g(-sh * h, -sk * k), "this flips both signs; only the shift inside the parentheses works backwards"),
            (g(sh * h, -sk * k), f"this moves the graph {k} units {'down' if sk > 0 else 'up'}: outside the "
             "parentheses the sign means what it says (K tells the truth)"),
        ]
        steps = [
            f"A shift {'right' if sh > 0 else 'left'} by {h} goes inside the parentheses with the opposite sign: "
            f"f({mm.lin(1, -sh * h)}).",
            f"A shift {'up' if sk > 0 else 'down'} by {k} goes outside with its own sign: {signed(sk * k).strip()}.",
            f"So {key}.",
        ]
        item = _text_item("graph_shift", NONLIN_FN, level, stem, key, steps, pool)
        item.truth = {"dx": sh * h, "dy": sk * k}
        return item

    flip = level == "hard"
    while True:
        h0, k0 = rng.choice(nz(-6, 6)), rng.choice(nz(-6, 6))
        s, t = rng.choice(nz(-5, 5)), rng.choice(nz(-6, 6))
        vx, vy = h0 + s, (-k0 if flip else k0) + t
        if vx and vy and abs(s) != abs(t):
            break
    defn = f"g(x) = {MINUS if flip else ''}f({mm.lin(1, -s)}){signed(t)}"
    stem = (f"The graph of y = f(x) in the xy-plane is a parabola with vertex {point(h0, k0)}. The function g is "
            f"defined by {defn}.")
    steps = [
        f"Inside, x {'−' if s > 0 else '+'} {abs(s)} moves the graph {abs(s)} units {'right' if s > 0 else 'left'} "
        f"(H lies): the x-coordinate becomes {num(h0)} {'+' if s > 0 else MINUS} {abs(s)} = {num(vx)}.",
    ]
    if flip:
        steps.append(f"The minus sign in front of f flips the graph across the x-axis: the y-coordinate {num(k0)} "
                     f"becomes {num(-k0)}.")
    steps.append(f"Outside, {signed(t).strip()} moves it {abs(t)} units {'up' if t > 0 else 'down'} (K tells the "
                 f"truth): the y-coordinate becomes {num(-k0 if flip else k0)} {'+' if t > 0 else MINUS} {abs(t)} = "
                 f"{num(vy)}.")
    steps.append(f"So the vertex of the graph of y = g(x) is {point(vx, vy)}.")
    pool_pts = [
        ((h0 - s, vy), "this moves the graph the wrong way horizontally: inside the parentheses the sign does the "
         "opposite (H lies)"),
        ((s, t), f"this is where the vertex of y = x² would move; f's own vertex starts at {point(h0, k0)}"),
    ]
    if flip:
        pool_pts += [
            ((vx, k0 + t), "this ignores the reflection: the minus sign in front of f flips the y-coordinate"),
            ((vx, -(k0 + t)), "this shifts first and then reflects; the reflection applies to f before the shift "
             "outside"),
        ]
    else:
        pool_pts += [
            ((vx, k0 - t), "this moves the graph the wrong way vertically: outside the parentheses the sign means what "
             "it says"),
            ((h0 + t, k0 + s), "this swaps the shifts: the number inside moves the graph left or right, the number "
             "outside moves it up or down"),
        ]
    if fmt == "spr":
        coord = "y" if flip else "x"
        stem += f" What is the {coord}-coordinate of the vertex of the graph of y = g(x)?"
        idx = 1 if flip else 0
        ans = (vx, vy)[idx]
        mistakes = [(Fraction(p[idx]), why) for p, why in pool_pts if p[idx] != ans]
        item = _item("graph_shift", NONLIN_FN, level, "spr", stem, ans, steps, mistakes, positive_only=False)
    else:
        stem += " What is the vertex of the graph of y = g(x)?"
        pool = [(point(*p), why) for p, why in pool_pts]
        if not _distinct(point(vx, vy), pool):
            pool = [(t_, w) for t_, w in dict(pool).items() if t_ != point(vx, vy)]
        while len(pool) < 3:  # rare collision: add the both-signs-flipped point
            pool.append((point(h0 - s, -vy if vy != -vy else vy + 1), "this moves the graph the wrong way both ways"))
        item = _text_item("graph_shift", NONLIN_FN, level, stem, point(vx, vy), steps, pool)
    item.truth = {"h0": h0, "k0": k0, "s": s, "t": t, "flip": flip}
    return item


# ============================================================================= Sebastian's types (Dec 2)

RECT_UNITS = [("inches", "square inches"), ("feet", "square feet"), ("meters", "square meters"),
              ("centimeters", "square centimeters"), ("yards", "square yards")]


def rectangle_model(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: 'A rectangle has a length that is 3 times its width. The function f(x) = (3x)(x) gives the area ...
    Which is the best interpretation of 3x?' Easy: length = k × width, area, ask about kx, x, or f(x). Medium: the
    other way around (width = k × length), or the perimeter g(x) = 2x + 2(kx), asking about 2(kx). Hard: the length is
    k units MORE than the width, f(x) = x(x + k), asking about x + k or about k itself. Multiple choice only."""
    u, sq = rng.choice(RECT_UNITS)
    k = rng.randint(2, 6) if level != "hard" else rng.randint(3, 12)
    fn = rng.choice(["f", "g", "h"])
    v = rng.choice(["x", "w", "s"])
    kv = f"{k}{v}"
    roles = {  # what each part can mean, worded the same way in every choice
        "length": f"The length of the rectangle, in {u}",
        "width": f"The width of the rectangle, in {u}",
        "area": f"The area of the rectangle, in {sq}",
        "perimeter": f"The perimeter of the rectangle, in {u}",
    }
    mode = {"easy": "times", "medium": rng.choice(["times_flip", "perimeter"]), "hard": "more"}[level]
    if mode == "times":
        setup = f"A rectangle's length is {k} times its width."
        func, measure, var_is = f"{fn}({v}) = ({kv})({v})", "area", "width"
        ask, key = rng.choice([(kv, "length"), (v, "width"), (f"{fn}({v})", "area")])
        why = {
            "length": f"{kv} is {k} times the width, which is the length",
            "width": f"{v} is the width; {kv} is {k} times the width",
            "area": f"the whole product ({kv})({v}) is the area" + ("" if key != "area" else ""),
            "perimeter": f"the perimeter adds all four sides, 2({kv}) + 2{v}; this function multiplies two sides",
        }
        steps = [f"{v} is the width, so {kv} ({k} times the width) is the length.",
                 f"{fn}({v}) = ({kv})({v}) is length × width, the area.",
                 f"So {ask} is {roles[key][0].lower() + roles[key][1:]}."]
    elif mode == "times_flip":
        setup = f"A rectangle's width is {k} times its length."
        func, measure, var_is = f"{fn}({v}) = {v}({kv})", "area", "length"
        ask, key = rng.choice([(kv, "width"), (v, "length")])
        why = {
            "length": f"{v} is the length here; {kv} is {k} times the length",
            "width": f"{kv} is {k} times the length, which is the width",
            "area": f"the whole product {v}({kv}) is the area; {ask} is one of its factors",
            "perimeter": f"the perimeter adds all four sides, 2{v} + 2({kv}); this function multiplies two sides",
        }
        if ask == kv:
            why["length"] = f"{v} is the length; {kv} is {k} times the length, which is the width"
        steps = [f"{v} is the length, so {kv} ({k} times the length) is the width.",
                 f"{fn}({v}) = {v}({kv}) is length × width, the area.",
                 f"So {ask} is {roles[key][0].lower() + roles[key][1:]}."]
    elif mode == "perimeter":
        setup = f"A rectangle's length is {k} times its width."
        func, measure, var_is = f"{fn}({v}) = 2{v} + 2({kv})", "perimeter", "width"
        roles = {
            "two_long": f"The combined length of the two longer sides, in {u}",
            "length": f"The length of the rectangle, in {u}",
            "two_short": f"The combined length of the two shorter sides, in {u}",
            "perimeter": f"The perimeter of the rectangle, in {u}",
            "area": f"The area of the rectangle, in {sq}",
        }
        ask, key = f"2({kv})", "two_long"
        why = {
            "length": f"{kv} is the length; 2({kv}) counts both long sides",
            "two_short": f"2{v} is the two shorter sides (the widths); 2({kv}) is the two longer sides",
            "perimeter": f"the perimeter is the whole sum, 2{v} + 2({kv}); 2({kv}) is only part of it",
            "area": "area multiplies length by width; this function adds sides, so it is the perimeter",
        }
        steps = [f"{v} is the width, so {kv} is the length, the longer side.",
                 f"{fn}({v}) = 2{v} + 2({kv}) adds two widths and two lengths: the perimeter.",
                 f"So 2({kv}) is the two lengths together: {roles[key][0].lower() + roles[key][1:]}."]
    else:  # hard: k more than
        setup = f"A rectangle's length is {k} {u} more than its width."
        func, measure, var_is = f"{fn}({v}) = {v}({v} + {k})", "area", "width"
        if rng.random() < 0.5:
            ask, key = f"{v} + {k}", "length"
            why = {
                "width": f"{v} is the width; {v} + {k} is {k} {u} more than the width",
                "area": f"the whole product {v}({v} + {k}) is the area; {v} + {k} is one of its factors",
                "perimeter": f"the perimeter adds all four sides, 2{v} + 2({v} + {k}); this function multiplies two "
                "sides",
                "length": "",
            }
            steps = [f"{v} is the width, and the length is {k} {u} more than the width: {v} + {k}.",
                     f"{fn}({v}) = {v}({v} + {k}) is width × length, the area.",
                     f"So {v} + {k} is the length of the rectangle, in {u}."]
        else:
            ask, key = str(k), "diff"
            roles = {
                "diff": f"The length of the rectangle is {k} {u} greater than its width",
                "times": f"The length of the rectangle is {k} times its width",
                "flip": f"The width of the rectangle is {k} {u} greater than its length",
                "grow": f"The area of the rectangle increases by {k} {sq} for each 1-{u[:-1] if u != 'feet' else 'foot'} "
                "increase in the width",
            }
            why = {
                "times": f"'{k} times' would be {k}{v}; here {k} is added: {v} + {k}",
                "flip": f"{v} is the width and {v} + {k} is the length, so the length is the longer side",
                "grow": f"the area {v}({v} + {k}) = {v}² + {k}{v} is not linear, so it doesn't grow by the same amount "
                "each time",
            }
            steps = [f"{v} is the width, so {v} + {k} is the length: the length is the width plus {k} {u}.",
                     f"So {k} is how much longer the length is than the width."]
    stem = (f"{setup} The function {func} gives the {measure} of the rectangle, in {sq if measure == 'area' else u}, "
            f"where {v} is the {var_is} of the rectangle, in {u}. Which of the following is the best interpretation "
            f"of {ask} in this context?")
    pool = [(roles[r] + ("." if not roles[r].endswith(".") else ""), w) for r, w in why.items() if r != key and w]
    key_text = roles[key] + "."
    item = _text_item("rectangle_model", NONLIN_FN, level, stem, key_text, steps, pool)
    item.truth = {"mode": mode, "k": k, "ask": ask, "key": key, "func": func, "v": v}
    return item


EXP_RATES = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 50]


def _pow_text(base: Fraction, expo: str) -> str:
    return f"({mm.dec(base)})^{expo}" if expo == "x" or len(expo) == 1 else f"({mm.dec(base)})^({expo})"


def exp_percent(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: 'f(x) = 500(1.1)^(x/3). f(x) increases by p% for every increase of x by 6. What is p?' Easy: exponent
    x, an increase of 1, so p is read from the base. Medium: exponent x/k, an increase of k (the full rate) or 2k (the
    rate compounds twice). Hard: exponent kx (the rate compounds k times per unit) or x/k with an increase of 3k."""
    fn, v, P = rng.choice(["f", "g", "h"]), rng.choice(["x", "t"]), rng.choice(["p", "r", "k"])
    r = rng.choice(EXP_RATES)
    a = rng.choice([100, 150, 200, 250, 300, 400, 500, 600, 750, 800, 1200, 1500])
    if level == "easy":
        expo, step, times = v, 1, 1
    elif level == "medium":
        k = rng.randint(2, 6)
        m = rng.choice([1, 2])
        expo, step, times = f"{v}/{k}", k * m, m
    else:
        if rng.random() < 0.5:
            k = rng.choice([2, 3])
            expo, step, times = f"{k}{v}", 1, k
        else:
            k = rng.randint(2, 5)
            expo, step, times = f"{v}/{k}", rng.choice([2, 3]) * k, None
            times = step // k
    if times == 2:  # keep compounded answers readable: 1.3² = 1.69 -> 69
        r = rng.choice([5, 10, 20, 30, 40, 50])
    elif times == 3:  # 1.1³ = 1.331 -> 33.1
        r = rng.choice([10, 20, 50])
    b = 1 + Fraction(r, 100)
    factor = b**times
    ans = (factor - 1) * 100
    mistakes = [
        (factor * 100, f"this is the growth factor {mm.dec(factor)} written as a percent; the increase is "
         f"{mm.dec(factor)} {MINUS} 1 = {mm.dec(factor - 1)}"),
        (ans / 100, f"this is the increase as a decimal ({mm.dec(factor - 1)}); the question asks for the percent"),
    ]
    if times > 1:
        mistakes.insert(0, (Fraction(r * times), f"this adds {r}% {times} times; percent growth multiplies "
                            f"({mm.dec(b)}^{times} = {mm.dec(factor)}), so the increases compound"))
        mistakes.insert(1, (Fraction(r), f"this is the increase for one step of the exponent, not for an increase of "
                            f"{v} by {step}"))
    if level == "medium" and times == 1:
        mistakes.insert(0, (Fraction(r, step), f"this divides {r}% by {step}; with the exponent {expo}, the full {r}% "
                            f"happens once for every increase of {step}"))
        mistakes.insert(1, (Fraction(r * step), f"this multiplies {r}% by {step}; {v}/{step} goes up by exactly 1 when "
                            f"{v} goes up by {step}"))
    mistakes.append((Fraction(a), f"this is the starting value, {fn}(0), not a percent"))
    mistakes = [(m, w) for m, w in mistakes if mm.terminating(m) and m != ans]
    stem = (f"The function {fn} is defined by {fn}({v}) = {num(a)}{_pow_text(b, expo)}. The value of {fn}({v}) "
            f"increases by {P}% for every increase of {v} by {step}. What is the value of {P}?")
    if times == 1:
        steps = [f"When {v} increases by {step}, the exponent {expo} increases by 1, so {fn}({v}) is multiplied by the "
                 f"base, {mm.dec(b)}."]
    else:
        steps = [f"When {v} increases by {step}, the exponent {expo} increases by {times}, so {fn}({v}) is multiplied "
                 f"by {mm.dec(b)}^{times} = {mm.dec(factor)}."]
    steps.append(f"Multiplying by {mm.dec(factor)} is an increase of {mm.dec(factor)} {MINUS} 1 = {mm.dec(factor - 1)}, "
                 f"or {mm.dec(ans)}%. So {P} = {mm.dec(ans)}.")
    item = _item("exp_percent", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True, decimals=True,
                 spr_decimal=True)
    item.truth = {"a": a, "b": b, "expo": expo, "step": step}
    return item


def exp_crossings(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: 'y = 2(a/5)^(x − b) − c, where a, b, and c are positive constants such that a > 5 and c > b. How many
    times does the graph cross the x-axis?' Three unknown letters, two conditions: one letter against a number (it
    decides the base, growth or decay) and the other two against each other (a distractor: b only slides the graph
    sideways). Easy: as described, so it crosses once. Medium: the shift can be + c (then never). Hard: the number in
    front can be negative too. Choices are 0, 1, 2, 3."""
    a_, b_, c_ = rng.choice([("a", "b", "c"), ("p", "q", "r"), ("h", "j", "k"), ("m", "n", "p")])
    n = rng.randint(2, 9)
    K = rng.randint(2, 9)
    if level == "hard" and rng.random() < 0.5:
        K = -K
    up = level != "easy" and rng.random() < 0.5  # + c instead of − c
    grow = level == "easy" or rng.random() < 0.6  # a > n: base > 1
    xs = rng.choice([MINUS, "+"])
    # the letter in the base is compared with the number; the other two are compared with each other
    cond = f"{a_} {'>' if grow else '<'} {n} and " + rng.choice([f"{c_} > {b_}", f"{b_} > {c_}"])
    eq = f"y = {K if K > 0 else MINUS + str(-K)}({a_}/{n})^(x {xs} {b_}) {'+' if up else MINUS} {c_}"
    crosses = 1 if (K > 0) != up else 0
    sign_word = "positive" if K > 0 else "negative"
    shift = f"{'up' if up else 'down'} {c_} units"
    stem = (f"In the given equation, {a_}, {b_}, and {c_} are positive constants such that {cond}. How many times does "
            "the graph of the given equation in the xy-plane cross the x-axis?")
    base_word = f"{a_}/{n} > 1, the curve rises" if grow else f"0 < {a_}/{n} < 1, the curve falls"
    steps = [
        f"{a_}/{n} is positive, so ({a_}/{n})^(x {xs} {b_}) is always positive, and {K}({a_}/{n})^(x {xs} {b_}) is "
        f"always {sign_word}. Its graph never touches the x-axis; it gets closer and closer to it on one side.",
        f"Because {base_word} the whole way, so it can cross any horizontal line at most once. ({b_} only slides the "
        f"graph left or right, so the condition comparing {b_} and {c_} doesn't change the answer.)",
        f"The {'+' if up else MINUS} {c_} moves the graph {shift}: the horizontal asymptote becomes y = "
        f"{'' if up else MINUS}{c_}. "
        + ("Every y-value is now on the far side of the x-axis, so the graph never crosses it." if not crosses else
           "The curve now runs from near that line to the other side of the x-axis, so it crosses exactly once."),
    ]
    whys = {
        0: (f"the {MINUS if not up else '+'} {c_} moves the graph across the x-axis; the curve starts near y = "
            f"{'' if up else MINUS}{c_} and goes to the other side of the axis, so it crosses once") if crosses else "",
        1: ("" if crosses else f"{K}({a_}/{n})^(…) is always {sign_word}, and {'adding' if up else 'subtracting'} "
            f"{c_} keeps every y-value {'above' if K > 0 else 'below'} the x-axis, so y is never 0"),
        2: "an exponential curve only rises or only falls, so it can cross the x-axis at most once",
        3: f"the three constants don't each add a crossing; {b_} slides the graph sideways and {c_} moves it up or down, and an "
        "exponential curve crosses a horizontal line at most once",
    }
    mistakes = [(str(v_), w) for v_, w in whys.items() if v_ != crosses]
    if fmt == "spr":
        item = _item("exp_crossings", NONLIN_FN, level, "spr", stem, crosses, steps,
                     [(Fraction(int(v_)), w) for v_, w in mistakes], passage=eq, positive_only=False)
    else:
        item = _text_item("exp_crossings", NONLIN_FN, level, stem, str(crosses), steps, mistakes, passage=eq,
                          fixed_choices=["0", "1", "2", "3"])
    item.truth = {"K": K, "n": n, "up": up, "grow": grow, "letters": (a_, b_, c_), "cond": cond, "xs": xs}
    return item


def integer_pair(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: 'The product of two positive integers is 476. If x is 3 less than 5 times the second integer, what is
    the value of x?' Work backwards from a relationship. Easy: the quotient (a linear equation) or 'x is 4 more than y'.
    Medium: the product with 'x is b more/less than a times y'. Hard: 'y is half of 5 more than x', so the relationship
    has a fraction. Asks for x, the other integer, or the smaller/greater one."""
    while True:
        if level == "easy" and rng.random() < 0.5:  # quotient: x / y = Q and x = a·y + b, so a linear equation
            a, b = rng.randint(2, 6), rng.choice(nz(-9, 15))
            Q = a + rng.randint(1, 4)
            if b % (Q - a) or b // (Q - a) <= 1:
                continue
            y = b // (Q - a)
            x = a * y + b
            kind, given = "quotient", Q
        elif level == "hard":  # y = (x + b)/2, product P
            b = rng.choice([v for v in nz(-9, 15) if v % 2])
            x = rng.choice([v for v in range(3, 40) if (v + b) % 2 == 0 and (v + b) // 2 > 1])
            y = (x + b) // 2
            a = None
            kind, given = "half", x * y
        else:
            a = 1 if level == "easy" else rng.randint(2, 6)
            b = rng.choice(nz(-9, 12)) if a > 1 else rng.randint(2, 9)
            y = rng.randint(3, 25)
            x = a * y + b
            kind, given = "product", x * y
        if x > 1 and y > 1 and x != y and given < 2000:
            break
    rel = {
        "product": (f"x is {b} more than y" if a == 1 else
                    f"x is {abs(b)} {'more' if b > 0 else 'less'} than {a} times y"),
        "quotient": f"x is {abs(b)} {'more' if b > 0 else 'less'} than {a} times y",
        "half": f"y is half of {abs(b)} {'more' if b > 0 else 'less'} than x",
    }[kind]
    first = f"When x is divided by y, the result is {given}" if kind == "quotient" else f"Their product is {given:,}"
    target = rng.choice(["x", "y", "smaller", "greater"]) if level != "easy" else rng.choice(["x", "y"])
    ans = {"x": x, "y": y, "smaller": min(x, y), "greater": max(x, y)}[target]
    other = x + y - ans
    ask = {"x": "What is the value of x?", "y": "What is the value of y?",
           "smaller": "What is the smaller of the two integers?", "greater": "What is the greater of the two integers?"}
    stem = f"Two positive integers, x and y, are related as follows. {first}, and {rel}. {ask[target]}"
    mistakes = [
        (Fraction(other), f"this is the other integer; the question asks for {'x' if target == 'x' else 'y' if target == 'y' else 'the ' + target + ' one'}"),
        (Fraction(x + y), "this is the sum of the two integers"),
    ]
    if kind == "half":
        mistakes.append((Fraction(x + b), f"this is {abs(b)} {'more' if b > 0 else 'less'} than x, before halving"))
        mistakes.append((Fraction(2 * x), "this doubles x instead of finding half"))
    else:
        mistakes.append((Fraction(a * y), f"this is {a} times y without the {'+' if b > 0 else MINUS} {abs(b)}"))
        mistakes.append((Fraction(a * y - b), f"this {'subtracts' if b > 0 else 'adds'} {abs(b)} instead of "
                         f"{'adding' if b > 0 else 'subtracting'} it"))
    if kind == "quotient":
        steps = [f"Write both facts as equations: x/y = {given} and x = {mm.lin(a, b, 'y')}.",
                 f"Substitute: ({mm.lin(a, b, 'y')})/y = {given}, so {mm.lin(a, b, 'y')} = {given}y and {b} = "
                 f"{given - a}y. So y = {y}.",
                 f"Then x = {a}({y}) {signed(b).strip()} = {x}."]
    elif kind == "half":
        quad = [1, b, -2 * given]  # x(x + b)/2 = P  ->  x² + bx − 2P = 0
        other_root = Fraction(-quad[1], 1) - x
        steps = [f"Write both facts as equations: xy = {given:,} and y = (x {'+' if b > 0 else MINUS} {abs(b)})/2.",
                 f"Substitute: x(x {'+' if b > 0 else MINUS} {abs(b)})/2 = {given:,}, so {poly(quad)} = 0.",
                 f"Solve (Desmos, or factor): x = {x} or x = {num(other_root)}. Only the positive integer works, so "
                 f"x = {x} and y = ({x} {'+' if b > 0 else MINUS} {abs(b)})/2 = {y}."]
    else:
        quad = [a, b, -given]  # (ay + b)y = P
        other_root = Fraction(-b, a) - y
        steps = [f"Write both facts as equations: xy = {given:,} and x = {mm.lin(a, b, 'y')}.",
                 f"Substitute: ({mm.lin(a, b, 'y')})y = {given:,}, so {poly(quad, 'y')} = 0.",
                 f"Solve (Desmos, or factor): y = {y} or y = {num(other_root)}. Only the positive integer works, so "
                 f"y = {y} and x = {mm.lin(a, b, 'y').replace('y', f'({y})') if a > 1 else f'{y} + {b}'} = {x}."]
    steps.append({"x": f"So x = {x}.", "y": f"So y = {y}.", "smaller": f"The smaller integer is {min(x, y)}.",
                  "greater": f"The greater integer is {max(x, y)}."}[target])
    item = _item("integer_pair", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes)
    item.truth = {"x": x, "y": y, "kind": kind}
    return item


def scaled_input(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a function in x that also has a constant letter, evaluated at inputs like 5n, so everything ends up in
    terms of n (and parts can cancel). Easy: f(x) = x² + 5n; what is f(3n)? Medium: f(x) = x² − 4n²; f(5n) + f(n) or
    f(5n) − f(n) (the constant cancels in the difference). Hard: f(x) = x² + 2nx; f(3n)/f(n), where every n cancels and
    the answer is a number."""
    fn, n = rng.choice(["f", "g", "h", "p"]), rng.choice(["n", "k", "a", "t"])
    if level == "easy":
        while True:
            c, b = rng.randint(2, 6), rng.choice(nz(-9, 9, -1, 1))
            key = poly([c * c, b, 0], n)
            pool = [
                (poly([c, b, 0], n), f"this squares only the {n}: ({c}{n})² = {c * c}{n}², not {c}{n}²"),
                (poly([c * c + b, 0], n), f"this forgets to square {n}: ({c}{n})² = {c * c}{n}²"),
                (poly([c * c, b * c, 0], n), f"this multiplies the {b}{n} by {c} too; only x is replaced by {c}{n}"),
                (mono(2 * c + b, 1, n), f"this doubles {c}{n} instead of squaring it"),
            ]
            pool = [(t, w) for t, w in pool if t != key and t != "0"]
            if len({t for t, _ in pool}) >= 3:
                break
        func = f"{fn}(x) = x²{signed(b)}{n}"
        ask = f"{fn}({c}{n})"
        steps = [f"Replace every x with {c}{n}: {ask} = ({c}{n})²{signed(b)}{n}.",
                 f"({c}{n})² = {c * c}{n}², so {ask} = {key}."]
        stem = f"The function {fn} is defined by {func}, where {n} is a constant. Which expression is equivalent to {ask}?"
        item = _text_item("scaled_input", NONLIN_FN, level, stem, key, steps, pool)
        item.truth = {"func": func, "ask": ask, "n": n}
        return item
    if level == "medium":
        while True:
            c, d, b = rng.randint(2, 7), rng.randint(1, 5), rng.choice(nz(-9, 9))
            if c != d and c * c + d * d + 2 * b != 0 and c * c - d * d != 0:
                break
        func = f"{fn}(x) = x²{signed(b)}{n}²"
        def at(m):
            return f"{fn}({m}{n})" if m != 1 else f"{fn}({n})"
        if rng.random() < 0.5:
            ask = f"{at(c)} + {at(d)}"
            key = mono(c * c + d * d + 2 * b, 2, n)
            pool = [
                (mono((c + d) ** 2 + b, 2, n), f"this finds {fn}({c + d}{n}); {at(c)} + {at(d)} is not {fn} of the sum"),
                (mono(c * c + d * d + b, 2, n), f"this adds the {b}{n}² only once; each function value has its own"),
                (mono((c + d) ** 2 + 2 * b, 2, n), f"this adds {c}{n} and {d}{n} before squaring"),
                (mono(c * c + d * d - 2 * b, 2, n), f"this gives the {b}{n}² terms the wrong sign"),
            ]
            steps = [f"{at(c)} = ({c}{n})²{signed(b)}{n}² = {mono(c * c + b, 2, n)}.",
                     f"{at(d)} = ({d if d > 1 else ''}{n})²{signed(b)}{n}² = {mono(d * d + b, 2, n)}.",
                     f"Add: {key}."]
        else:
            ask = f"{at(c)} {MINUS} {at(d)}"
            key = mono(c * c - d * d, 2, n)
            pool = [
                (mono(c * c - d * d + 2 * b, 2, n), f"this doesn't subtract the second {b}{n}²; the {b}{n}² terms cancel"),
                (mono((c - d) ** 2 + b, 2, n), f"this finds {fn}({c - d}{n}); {at(c)} {MINUS} {at(d)} is not {fn} of the "
                 "difference"),
                (mono((c - d) ** 2, 2, n), f"this subtracts {c}{n} and {d}{n} before squaring"),
                (mono(c * c + d * d, 2, n), "this adds the squares instead of subtracting"),
            ]
            steps = [f"{at(c)} = ({c}{n})²{signed(b)}{n}² = {mono(c * c + b, 2, n)}.",
                     f"{at(d)} = ({d if d > 1 else ''}{n})²{signed(b)}{n}² = {mono(d * d + b, 2, n)}.",
                     f"Subtract: the {b}{n}² terms cancel, leaving {key}."]
        stem = f"The function {fn} is defined by {func}, where {n} is a constant. Which expression is equivalent to {ask}?"
        seen, kept = {key, "0"}, []
        for t, w in pool:
            if t not in seen:
                seen.add(t)
                kept.append((t, w))
        if len(kept) < 3:
            return scaled_input(rng, level, fmt)
        item = _text_item("scaled_input", NONLIN_FN, level, stem, key, steps, kept)
        item.truth = {"func": func, "ask": ask, "n": n}
        return item
    # hard: a quotient where every n cancels
    while True:
        c, d, b = rng.randint(2, 6), rng.randint(1, 4), rng.choice(nz(-6, 8))
        top, bot = c * c + b * c, d * d + b * d
        if (c != d and top and bot and d * d + b and Fraction(top, bot) > 0 and Fraction(top, bot).denominator <= 6
                and Fraction(top, bot) not in (Fraction(c * c, d * d), Fraction(c, d))):
            break
    ans = Fraction(top, bot)
    func = f"{fn}(x) = x²{signed(b)}{n}x"
    cd = lambda m: f"{fn}({m}{n})" if m != 1 else f"{fn}({n})"  # noqa: E731
    stem = (f"The function {fn} is defined by {func}, where {n} is a positive constant. What is the value of "
            f"{cd(c)}/{cd(d)}?")
    mistakes = [
        (Fraction(c * c, d * d), f"this uses only the x² term; the {b}{n}x term changes the value too"),
        (Fraction(c, d), "this divides the inputs instead of the outputs"),
        (Fraction(c * c + b, d * d + b), f"this forgets that {n}x becomes {n} times the input, so {b}{n}x gives "
         f"{b * c}{n}², not {b}{n}²"),
        (Fraction(top, 1), f"this is {cd(c)}/{n}², not divided by {cd(d)}"),
    ]
    steps = [f"{cd(c)} = ({c}{n})²{signed(b)}{n}({c}{n}) = {c * c}{n}²{signed(b * c)}{n}² = {mono(top, 2, n)}.",
             f"{cd(d)} = ({d if d > 1 else ''}{n})²{signed(b)}{n}({d if d > 1 else ''}{n}) = {mono(bot, 2, n)}.",
             f"Divide: {mono(top, 2, n)}/{mono(bot, 2, n)}. The {n}² cancels, leaving {num(top)}/{num(bot)} = {num(ans)}."]
    item = _item("scaled_input", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True,
                 positive_only=False)
    item.truth = {"b": b, "c": c, "d": d}
    return item


# ============================================================================= Sebastian's types, batch 2 (Dec 2)

EXP_SETTINGS = [
    dict(setup="{name} deposits {P} in a savings account that earns {r}% interest, compounded once a year. No other "
         "deposits or withdrawals are made.", y="the amount in the account, in dollars", unit=("year", "years"),
         after="after the deposit", grow=True, money=True, period=False),
    dict(setup="A car is bought for {P}. Its value decreases by {r}% each year.", y="the value of the car, in dollars",
         unit=("year", "years"), after="after it is bought", grow=False, money=True, period=False),
    dict(setup="A biologist places {P} bacteria in a petri dish. The number of bacteria increases by {r}% every "
         "{k}.", y="the number of bacteria", unit=("hour", "hours"), after="after they are placed in the dish",
         grow=True, money=False, period=True),
    dict(setup="In 2020, the population of a town was {P}. The population increases by {r}% every {k}.",
         y="the population of the town", unit=("year", "years"), after="after 2020", grow=True, money=False,
         period=True),
    dict(setup="A patient is given {P} milligrams of a medicine. The amount of the medicine in the patient's body "
         "decreases by {r}% every {k}.", y="the amount of the medicine, in milligrams", unit=("hour", "hours"),
         after="after it is given", grow=False, money=False, period=True),
    dict(setup="A new video has {P} views. The number of views increases by {r}% each day.", y="the number of views",
         unit=("day", "days"), after="after it is posted", grow=True, money=False, period=False),
    dict(setup="A forest has {P} trees. Because of logging, the number of trees decreases by {r}% every {k}.",
         y="the number of trees", unit=("year", "years"), after="from now", grow=False, money=False, period=True),
    dict(setup="A gaming laptop is bought for {P}. Its resale value decreases by {r}% each year.",
         y="the resale value of the laptop, in dollars", unit=("year", "years"), after="after it is bought",
         grow=False, money=True, period=False),
]
NAMES = ["Sofia", "Mateo", "Camila", "Diego", "Valentina", "Lucas", "Isabella", "Andrés"]


def _amount(n, money: bool) -> str:
    return mm.money(n) if money else num(n)


def exp_word_model(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: basic exponential growth and decay, y = P(1 ± r)^x, with varied situations (savings, car value,
    bacteria in a petri dish, a town's population, medicine, views, trees) and exponents. Easy: once per unit, which
    equation? Medium: every k units (x/k), or a yearly rate with x in months (x/12). Hard: the amount after a given
    time (a number), or every k years with x in months (x/(12k))."""
    f = rng.choice(EXP_SETTINGS)
    grow = f["grow"]
    sgn = 1 if grow else -1
    r = rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25])
    b = 1 + sgn * Fraction(r, 100)
    k = rng.randint(2, 8) if f["period"] and level != "easy" else 1
    unit1, units = f["unit"]
    every = f"{k} {units}" if k > 1 else unit1
    hard_number = level == "hard" and rng.random() < 0.5
    if hard_number:
        r = rng.choice([10, 20, 25, 50]) if grow else rng.choice([10, 20, 25, 50])
        b = 1 + sgn * Fraction(r, 100)
        n = rng.randint(2, 3)
        den = b.denominator ** n
        P = den * rng.choice([v for v in (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100)
                              if 100 <= den * v <= 60000])
    else:
        P = rng.choice([500, 800, 1200, 1500, 2000, 2500, 3000, 4800, 6000, 12000, 15000, 24000, 40000])
    name = rng.choice(NAMES)
    setup = f["setup"].format(name=name, P=_amount(P, f["money"]), r=r, k=every)
    btxt = mm.dec(b)
    if hard_number:
        T = n * k
        ans = P * b**n
        stem = (f"{setup} What is {f['y']} {T} {units if T > 1 else unit1} {f['after']}?")
        mistakes = [
            (P * (1 + sgn * Fraction(r * n, 100)), f"this {'adds' if grow else 'subtracts'} {r}% of the starting amount "
             f"{n} times; each {'increase' if grow else 'decrease'} is {r}% of the new amount, so multiply by {btxt} "
             f"{n} times"),
            (P * (1 - sgn * Fraction(r, 100)) ** n, f"this {'decreases' if grow else 'increases'} by {r}% instead"),
            (P * b ** (n - 1), f"this multiplies by {btxt} only {n - 1} times"),
            (P * b ** (n + 1), f"this multiplies by {btxt} {n + 1} times"),
        ]
        if k > 1:
            mistakes.insert(1, (P * b**T, f"this multiplies by {btxt} every {unit1}; it happens only every {k} {units}"))
        mistakes = [(m, w) for m, w in mistakes if m > 0 and mm.terminating(m) and m != ans]
        periods = f"{T} {units} is {n} periods of {k} {units}" if k > 1 else f"{n} {units} is {n} periods"
        steps = [
            f"Each {every}, the amount is multiplied by 1 {'+' if grow else MINUS} {mm.dec(Fraction(r, 100))} = {btxt}.",
            f"{periods}, so multiply {_amount(P, f['money'])} by {btxt} {n} times: {_amount(P, f['money'])}({btxt})^{n}"
            f" = {mm.dec(ans)}.",
        ]
        item = _item("exp_word_model", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True,
                     decimals=True, spr_decimal=True)
        item.truth = {"P": P, "b": b, "n": n}
        return item

    months = level != "easy" and (not f["period"] or (level == "hard" and k > 1))
    if months:
        div = 12 * k
        expo = f"x/{div}"
        x_unit = "months"
        why_div = (f"x is in months, and the {r}% {'increase' if grow else 'decrease'} happens once every "
                   + (f"{k} years, which is {div} months" if k > 1 else "12 months"))
    else:
        div = k
        expo = "x" if k == 1 else f"x/{k}"
        x_unit = units
        why_div = f"the {r}% change happens once every {k} {units}" if k > 1 else ""
    P_txt = num(P)

    def eq(base, e=expo):
        return f"y = {P_txt}({mm.dec(base)})^{e if e == 'x' else '(' + e + ')'}"

    key = eq(b)
    pool = [
        (eq(1 - sgn * Fraction(r, 100)), f"this models a {'decrease' if grow else 'increase'} of {r}%"),
        (eq(Fraction(r, 100)), f"this uses the rate as the base; the base is 1 {'+' if grow else MINUS} the rate"),
        (f"y = {P_txt}(1 {'+' if grow else MINUS} {mm.dec(Fraction(r, 100))}{'x' if expo == 'x' else '(' + expo + ')'})",
         "this is linear: it changes by the same amount each time, but a percent change grows (or shrinks) with the "
         "amount"),
    ]
    if div > 1:
        pool.insert(0, (eq(b, "x"), f"this applies the change every {x_unit[:-1]}; {why_div}"))
        pool.insert(1, (eq(b, f"{div}x"), f"this applies the change {div} times every {x_unit[:-1]} instead of once "
                        f"every {div} {x_unit}"))
    elif r < 10:
        pool.append((eq(1 + sgn * Fraction(r, 10)), f"this moves the decimal point: {r}% is {mm.dec(Fraction(r, 100))}"))
    stem = (f"{setup} Which equation gives y, {f['y']}, x {x_unit} {f['after']}?")
    steps = [
        f"A {r}% {'increase' if grow else 'decrease'} multiplies the amount by 1 {'+' if grow else MINUS} "
        f"{mm.dec(Fraction(r, 100))} = {btxt}, so the base is {btxt} and the starting amount {P_txt} goes in front.",
        (f"x is in {x_unit}, and {why_div}, so the exponent is {expo}." if div > 1 else
         f"The change happens once each {unit1}, so the exponent is x."),
        f"So {key}.",
    ]
    item = _text_item("exp_word_model", NONLIN_FN, level, stem, key, steps, pool)
    item.truth = {"P": P, "b": b, "div": div}
    return item


EXP_GRAPHS = [
    dict(x="Time (years)", y="Value (dollars)", what="the value, in dollars, of a car x years after it was bought",
         start="The car was worth {y} when it was bought", at="The car was worth {y} {x} years after it was bought",
         money=True, grow=False, unit="year", noun="The value of the car"),
    dict(x="Time (hours)", y="Number of bacteria", what="the number of bacteria in a sample x hours after a scientist "
         "started observing it", start="There were {y} bacteria when the scientist started observing the sample",
         at="There were {y} bacteria {x} hours after the scientist started observing the sample", money=False,
         grow=True, unit="hour", noun="The number of bacteria"),
    dict(x="Time (years)", y="Balance (dollars)", what="the balance, in dollars, of a savings account x years after "
         "it was opened", start="The balance was {y} when the account was opened",
         at="The balance was {y} {x} years after the account was opened", money=True, grow=True, unit="year",
         noun="The balance"),
    dict(x="Time (hours)", y="Medicine (mg)", what="the amount of a medicine, in milligrams, in a patient's body x "
         "hours after it was given", start="The patient was given {y} milligrams of the medicine",
         at="There were {y} milligrams of the medicine in the patient's body {x} hours after it was given",
         money=False, grow=False, unit="hour", noun="The amount of the medicine"),
]


def _exp_graph(rng: random.Random, f: dict):
    """A clean rate and a starting value on a grid line that stays a whole number for 3 steps, so every number is
    exact. Returns (P, b, r, y step, y lines)."""
    while True:
        r = rng.choice([20, 25, 50])
        b = 1 + (1 if f["grow"] else -1) * Fraction(r, 100)
        unit = b.denominator**3 * (10 if f["money"] else 1)
        P = unit * rng.choice([1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25])
        peak = P * (b**6 if f["grow"] else 1) * Fraction(11, 10)
        ys, y_max = mm.nice_axis(Fraction(peak), 10)
        if P % ys == 0 and 100 <= P <= 50000:
            return P, b, r, ys, int(y_max / ys)


def graph_intercept_meaning(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a graph (a full grid, at least 10 lines each way, clear axes) of a real situation; what is the best
    interpretation of the y-intercept? Exponential graphs here (Advanced Math). Easy: the y-intercept. Medium: a marked
    point. Hard: the percent change per unit, read from two points on the graph."""
    f = rng.choice(EXP_GRAPHS)
    P, b, r, ys, y_n = _exp_graph(rng, f)
    amt = (lambda v: mm.money(v)) if f["money"] else (lambda v: num(v))  # noqa: E731
    x1 = rng.randint(1, 3)
    y1 = P * b**x1
    pts = [(0, P)] if level == "easy" else [(x1, y1)] if level == "medium" else [(0, P), (1, P * b)]
    fig = mm.graph_svg(f["x"], f["y"], 1, 10, ys, y_n, curves=[lambda x: float(P) * float(b) ** x],
                       label_every=(1, 2), points=pts)
    noun = f["noun"]
    intro = f"The graph shows {f['what']}."
    grow_word = "increases" if f["grow"] else "decreases"
    if level == "hard":
        stem = ""
        ans = Fraction(r)
        mistakes = [
            (abs(P * b - P), f"this is the change in the first {f['unit']}, an amount, not a percent"),
            (b * 100, f"this is {num(P * b)} as a percent of {num(P)}; the change is the difference from 100%"),
            (Fraction(100) - r, "this is the percent that is left (or added up to), not the percent change"),
            (Fraction(r, 100), "this is the change as a decimal; the question asks for the percent"),
        ]
        mistakes = [(m, w) for m, w in mistakes if m != ans and m > 0]
        steps = [f"From x = 0 to x = 1, the amount goes from {num(P)} to {num(P * b)}: it is multiplied by "
                 f"{num(P * b)}/{num(P)} = {mm.dec(b)}.",
                 f"Multiplying by {mm.dec(b)} is a {r}% {'increase' if f['grow'] else 'decrease'}."]
        stem = (f"{intro} The points {point(0, P)} and {point(1, P * b)} are on the graph. {noun} {grow_word} by p% "
                f"each {f['unit']}. What is the value of p?")
        item = _item("graph_intercept_meaning", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, figure=fig)
        item.truth = {"P": P, "b": b}
        return item
    if level == "easy":
        stem = f"{intro} What is the best interpretation of the y-intercept of the graph in this context?"
        key = f["start"].format(y=amt(P)) + "."
        pool = [
            (f"{noun} {grow_word} by {amt(P)} each {f['unit']}.", "the y-intercept is a starting amount, not a "
             "change"),
            (f["at"].format(y=amt(P), x=1).replace(" 1 years", " 1 year").replace(" 1 hours", " 1 hour") + ".",
             "the y-intercept is where x = 0, not x = 1"),
            (f"{noun} {grow_word} by {r}% each {f['unit']}.", "that is how the amount changes, not what the "
             "y-intercept means"),
        ]
        steps = [f"The y-intercept is the point where x = 0: {point(0, P)}.",
                 f"x = 0 is the start, so the y-intercept is the starting amount: {key[0].lower() + key[1:]}"]
    else:
        stem = (f"{intro} The point {point(x1, y1)} is on the graph. What is the best interpretation of this point "
                "in this context?")
        key = f["at"].format(y=amt(y1), x=x1).replace(" 1 years", " 1 year").replace(" 1 hours", " 1 hour") + "."
        pool = [
            (f["at"].format(y=amt(x1), x=num(y1)) + ".", "this swaps x and y"),
            (f"{noun} {grow_word} by {amt(y1)} each {f['unit']}.", "a point gives one amount at one time, not a "
             "change"),
            (f["start"].format(y=amt(y1)) + ".", f"the starting amount is at x = 0; this point is at x = {x1}"),
            (f"{noun} {grow_word} by {amt(abs(y1 - P))} in {x1} {f['unit']}{'s' if x1 > 1 else ''}.",
             "the point gives the amount at that time, not the change since the start"),
        ]
        steps = [f"In the point {point(x1, y1)}, x = {x1} is the time and y = {num(y1)} is the amount at that time.",
                 f"So {key[0].lower() + key[1:]}"]
    pool = [(t, w) for t, w in pool if t != key]
    item = _text_item("graph_intercept_meaning", NONLIN_FN, level, stem, key, steps, pool, figure=fig)
    item.truth = {"P": P, "b": b}
    return item


POINT_SETTINGS = [
    dict(intro="A ball is thrown upward from the top of a platform. The graph shows the height, in feet, of the ball "
         "above the ground x seconds after it is thrown.", x="Time (seconds)", y="Height (feet)", a=16,
         thing="the ball", top="reaches its maximum height of {q} feet {p} seconds after it is thrown",
         start="is thrown from a height of {h} feet", land="hits the ground {z} seconds after it is thrown",
         at="is {h} feet above the ground {t} seconds after it is thrown", xu="seconds", yu="feet"),
    dict(intro="A diver jumps from a diving board. The graph shows the diver's height, in feet, above the water x "
         "seconds after jumping.", x="Time (seconds)", y="Height (feet)", a=16, thing="the diver",
         top="reaches a maximum height of {q} feet {p} seconds after jumping",
         start="jumps from a board {h} feet above the water", land="reaches the water {z} seconds after jumping",
         at="is {h} feet above the water {t} seconds after jumping", xu="seconds", yu="feet"),
    dict(intro="A fountain shoots a stream of water from a nozzle. The graph shows the height, in inches, of the stream "
         "above the ground at a horizontal distance of x inches from the nozzle.", x="Distance (inches)",
         y="Height (inches)", a=1, thing="the stream",
         top="reaches its greatest height, {q} inches, at a horizontal distance of {p} inches from the nozzle",
         start="leaves the nozzle at a height of {h} inches",
         land="reaches the ground at a horizontal distance of {z} inches from the nozzle",
         at="is {h} inches above the ground at a horizontal distance of {t} inches from the nozzle", xu="inches",
         yu="inches"),
]


def graph_point_meaning(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a graph of a real situation with a point marked anywhere (the top, the start, the middle, where it
    lands); what is the significance of the point? A parabola: a ball, a diver, a fountain. Easy: the top. Medium: the
    start or where it lands. Hard: a point that isn't special (the height at some time)."""
    f = rng.choice(POINT_SETTINGS)
    while True:
        p = rng.randint(1, 3) if f["a"] > 1 else 2 * rng.randint(1, 4)
        z = p + rng.randint(p + 1, p + 2 if f["a"] > 1 else p + 6)
        q = f["a"] * (z - p) ** 2
        h0 = q - f["a"] * p * p
        t = rng.choice([v for v in range(1, z) if v != p])
        ht = q - f["a"] * (t - p) ** 2
        if h0 > 0 and len({h0, q, ht}) == 3 and ht > 0:
            break
    which = {"easy": "top", "medium": rng.choice(["start", "land"]), "hard": "at"}[level]
    pt = {"top": (p, q), "start": (0, h0), "land": (z, 0), "at": (t, ht)}[which]
    xs, x_max = mm.nice_axis(Fraction(z + 1), 10)
    ys, y_max = mm.nice_axis(Fraction(q) * Fraction(11, 10), 10)
    fig = mm.graph_svg(f["x"], f["y"], xs, int(x_max / xs), ys, int(y_max / ys),
                       curves=[lambda x: q - f["a"] * (x - p) ** 2], points=[pt],
                       label_every=(2 if x_max / xs > 10 else 1, 2))
    fill = dict(p=p, q=num(q), h=num(h0), z=z, t=t)
    thing = f["thing"].capitalize()
    say = {k_: f"{thing} {f[k_].format(**fill)}." for k_ in ("top", "start", "land")}
    say["at"] = f"{thing} {f['at'].format(h=num(ht), t=t)}."
    key = say[which]
    pool = []
    for k_ in ("top", "start", "land"):
        if k_ != which:
            pool.append((say[k_], f"that describes a different point on the graph, {point(*{'top': (p, q), 'start': (0, h0), 'land': (z, 0)}[k_])}"))
    x_, y_ = pt
    swapped = {"top": f"{thing} {f['top'].format(p=num(q), q=num(p))}.",
               "start": f"{thing} {f['at'].format(h=0, t=num(h0))}.",
               "land": f"{thing} {f['start'].format(h=num(z))}.",
               "at": f"{thing} {f['at'].format(h=num(t), t=num(ht))}."}[which]
    pool.insert(0, (swapped, "this swaps the roles of x and y" if which in ("top", "at") else
                    f"this reads the point's {'x' if which == 'land' else 'y'}-value on the wrong axis"))
    if which == "at":
        pool.append((f"{thing} {f['top'].format(p=t, q=num(ht))}.", "the maximum is at the top of the graph, "
                     f"{point(p, q)}, not at this point"))
    if which == "start":
        pool.append((f"{thing} {f['land'].format(z=num(h0))}.", f"this reads {num(h0)} as a time; it is the height "
                     "where x = 0"))
    if which == "land":
        pool.append((f"{thing} {f['at'].format(h=num(z), t=0)}.", f"this reads {z} as a height; it is the x-value where "
                     "the height is 0"))
    seen, kept = {key}, []
    for tx, w in pool:
        if tx not in seen:
            seen.add(tx)
            kept.append((tx, w))
    pool = kept
    if len(pool) < 3:
        return graph_point_meaning(rng, level, fmt)
    stem = (f"{f['intro']} The point {point(x_, y_)} is on the graph. What is the best interpretation of this point in "
            "this context?")
    meaning = {"top": "the highest point of the graph, so it is the maximum height", "start": "where x = 0, the start",
               "land": "where the height is 0, so it is on the ground", "at": "an ordinary point: one height at one time"}
    steps = [f"In {point(x_, y_)}, x = {num(x_)} {f['xu']} and the height y = {num(y_)} {f['yu']}.",
             f"It is {meaning[which]}.",
             f"So: {key}"]
    item = _text_item("graph_point_meaning", NONLIN_FN, level, stem, key, steps, pool, figure=fig)
    item.truth = {"a": f["a"], "p": p, "q": q, "pt": pt}
    return item


def table_combo(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a table of x and h(x), then another function built from h, like g(x) = 3h(x) − 37; what is the
    y-intercept (or slope) of the graph of y = g(x)? Students find h first, then build g piece by piece. Easy:
    g(x) = h(x) + c or a·h(x). Medium: g(x) = a·h(x) − c, asking the slope or the y-intercept. Hard: g(x) = h(x + k) − c
    or h(kx) + c."""
    hn, gn = rng.sample(["f", "g", "h", "p", "q"], 2)
    while True:
        m, b = rng.choice(nz(-6, 6)), rng.choice(nz(-20, 20))
        x0 = rng.choice([1, 2, 3]) if level != "hard" else rng.choice([-3, -1, 2, 3])
        dx = 1 if level == "easy" else rng.choice([2, 3])
        rows = [(x0 + i * dx, m * (x0 + i * dx) + b) for i in range(rng.choice([3, 4]))]
        if all(x for x, _ in rows) and abs(m) != 1:
            break
    a, c = rng.choice(nz(-5, 5, 1)), rng.choice(nz(-40, 40))
    hx = f"{hn}(x)"
    if level == "easy":
        form = rng.choice(["plus", "times"])
        if form == "plus":
            defn, slope, icpt = f"{gn}(x) = {hx}{signed(c)}", m, b + c
        else:
            defn, slope, icpt = f"{gn}(x) = {num(a)}{hx}", a * m, a * b
        ask = "y"
    elif level == "medium":
        defn, slope, icpt = f"{gn}(x) = {num(a)}{hx}{signed(c)}", a * m, a * b + c
        ask = rng.choice(["y", "slope"])
    else:
        k = rng.choice(nz(-4, 4))
        if rng.random() < 0.5:
            defn, slope, icpt = f"{gn}(x) = {hn}({mm.lin(1, k)}){signed(c)}", m, m * k + b + c
        else:
            k = abs(k) + 1
            defn, slope, icpt = f"{gn}(x) = {hn}({k}x){signed(c)}", m * k, b + c
        ask = rng.choice(["y", "slope"])
    table = mm.md_table("", "x", hx, rows)
    stem_q = (f"What is the y-coordinate of the y-intercept of the graph of y = {gn}(x) in the xy-plane?" if ask == "y"
              else f"What is the slope of the graph of y = {gn}(x) in the xy-plane?")
    stem = (f"The table shows {len(rows)} values of x and their corresponding values of {hx}, where {hn} is a linear "
            f"function. The function {gn} is defined by {defn}. {stem_q}")
    ans = icpt if ask == "y" else slope
    (x1, y1), (x2, y2) = rows[0], rows[1]
    mistakes = [
        (Fraction(b if ask == "y" else m), f"this is the {'y-intercept' if ask == 'y' else 'slope'} of {hn}, not of {gn}"),
        (Fraction(y1), f"this is {hn}({x1}), the first value in the table; the y-intercept is where x = 0"),
        (Fraction(y2 - y1), f"this is the change from one row to the next; the x-values go up by {dx}") if dx > 1 else
        (Fraction(-ans), "this has the wrong sign"),
    ]
    if signed(c) in defn and ask == "y":
        mistakes.append((Fraction(ans - 2 * c), f"this {'adds' if c < 0 else 'subtracts'} {abs(c)} instead of "
                         f"{'subtracting' if c < 0 else 'adding'} it"))
    if ask == "slope":
        mult = slope // m  # what multiplies h's slope: the number in front, or the number inside h(kx)
        if mult != 1:
            mistakes.append((Fraction(mult), f"this is only the {mult}; it multiplies the slope of {hn}, {num(m)}"))
            mistakes.append((Fraction(mult + m), f"this adds {mult} to the slope of {hn} instead of multiplying"))
        mistakes.append((Fraction(icpt), f"this is the y-intercept of {gn}, not the slope"))
    if level == "hard" and ask == "y":
        mistakes.insert(1, (Fraction(b + c), f"this uses {hn}(0) + {num(c)}; {defn.split('=')[1].strip()} at x = 0 "
                            "needs a different input to " + hn))
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    steps = [
        f"Find {hn} from two rows: slope = ({num(y2)} {MINUS} {par(y1)})/({num(x2)} {MINUS} {par(x1)}) = {num(m)}, and "
        f"{num(y1)} = {num(m)}({num(x1)}) + b gives b = {num(b)}. So {hx} = {mm.lin(m, b)}.",
    ]
    inner = defn.split("=", 1)[1].strip()
    if ask == "y":
        steps.append(f"The y-intercept of y = {gn}(x) is {gn}(0). Put x = 0 into {inner}: {gn}(0) = {num(icpt)}.")
    else:
        steps.append(f"Write {gn} as a line: {gn}(x) = {mm.lin(slope, icpt)}, so its slope is {num(slope)}.")
    item = _item("table_combo", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, passage=table, positive_only=False)
    item.truth = {"m": m, "b": b, "defn": defn, "hn": hn, "gn": gn, "ask": ask}
    return item


def quad_letter_intercept(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a quadratic whose graph crosses the x-axis at a given point and at another point with a letter for
    one coordinate. Easy: vertex form, so the other x-intercept is the mirror image across x = h. Medium: standard form
    (the two x-intercepts add to −b/a). Hard: a constant is unknown too (f(x) = 2x² − 16x + c through (3, 0) and
    (t, 0)), or the y-intercept is the letter."""
    while True:
        r1, r2 = rng.sample(range(-9, 11), 2)
        a = rng.choice(nz(-3, 3))
        if (r1 + r2) % 2 == 0 and r1 != -r2 and r1 and r2:
            break
    h = (r1 + r2) // 2
    k = -a * ((r2 - r1) // 2) ** 2
    cs = expand([a], [1, -r1], [1, -r2])
    given, t = (r1, r2) if rng.random() < 0.5 else (r2, r1)
    L = rng.choice(["t", "k", "p", "w"])
    if level == "easy":
        func = f"f(x) = {lead(a)}{factor(1, -h)}²{signed(k)}"
        steps = [f"The vertex is at x = {num(h)}, and a parabola is symmetric about that line.",
                 f"{num(given)} is {abs(given - h)} units from {num(h)}, so the other x-intercept is {abs(given - h)} units "
                 f"on the other side: {L} = {num(t)}."]
    elif level == "medium":
        func = f"f(x) = {poly(cs)}"
        steps = [f"The x-intercepts of ax² + bx + c add to {MINUS}b/a = {num(Fraction(-cs[1], cs[0]))}.",
                 f"So {num(given)} + {L} = {num(Fraction(-cs[1], cs[0]))}, and {L} = {num(t)}."]
    else:
        if rng.random() < 0.5:
            func = f"f(x) = {poly(cs[:2] + [0]).rstrip('0').rstrip()} + c".replace("+ −", "− ")
            func = f"f(x) = {poly([cs[0], cs[1], 0])} + c"
            steps = [f"The x-intercepts of ax² + bx + c add to {MINUS}b/a = {num(Fraction(-cs[1], cs[0]))}, whatever c is.",
                     f"So {num(given)} + {L} = {num(Fraction(-cs[1], cs[0]))}, and {L} = {num(t)}. "
                     f"(Or plug in ({num(given)}, 0) to find c = {num(cs[2])} first, then solve.)"]
            extra = ", where c is a constant"
        else:
            func = None
    if level == "hard" and func is None:
        stem = (f"The graph of the quadratic function f in the xy-plane has x-intercepts ({num(r1)}, 0) and ({num(r2)}, "
                f"0) and y-intercept (0, {L}). If f(x) = {lead(a)}x² + bx + c, where b and c are constants, what is the "
                f"value of {L}?")
        ans = cs[2]
        mistakes = [
            (Fraction(r1 * r2), f"this forgets the {num(a)} in front: f(x) = {lead(a)}(x {MINUS} {par(r1)})(x {MINUS} "
             f"{par(r2)})") if a != 1 else (Fraction(-r1 * r2), "this has the wrong sign"),
            (Fraction(r1 + r2), "this adds the x-intercepts; the y-intercept is f(0)"),
            (Fraction(-ans), "this has the wrong sign"),
            (Fraction(a * (r1 + r2)), "this uses the sum of the x-intercepts instead of their product"),
        ]
        steps = [f"With x-intercepts {num(r1)} and {num(r2)}: f(x) = {lead(a)}(x {MINUS} {par(r1)})(x {MINUS} {par(r2)}).",
                 f"The y-intercept is f(0) = {num(a)}({num(-r1)})({num(-r2)}) = {num(ans)}, so {L} = {num(ans)}."]
    else:
        extra = locals().get("extra", "")
        stem = (f"The function f is defined by {func}{extra}. The graph of y = f(x) in the xy-plane intersects the "
                f"x-axis at ({num(given)}, 0) and ({L}, 0), where {L} is a constant. What is the value of {L}?")
        ans = t
        mistakes = [
            (Fraction(-given), "this reflects across the y-axis; the parabola is symmetric about its vertex line, "
             f"x = {num(h)}"),
            (Fraction(h), f"this is the x-coordinate of the vertex"),
            (Fraction(-t), "this has the wrong sign"),
            (Fraction(2 * h + given), "this adds the distance on the wrong side"),
        ]
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("quad_letter_intercept", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, positive_only=False)
    item.truth = {"cs": cs, "r": (r1, r2)}
    return item


def translate_function(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a graph translated up, down, left, or right; which equation is the new graph? Easy: the graph of
    y = (x − 2)² − 3 is shown and moved. Medium: f in standard form moved up or down. Hard (his): f(x) = x² + 3x − 2
    moved 5 units left, so every x becomes x + 5 and it has to be multiplied out."""
    dirn = rng.choice(["up", "down", "left", "right"]) if level == "easy" else (
        rng.choice(["up", "down"]) if level == "medium" else rng.choice(["left", "right"]))
    d = rng.randint(2, 6)
    if level == "easy":
        h, k = rng.choice(nz(-4, 4)), rng.choice(nz(-5, 4))
        a = rng.choice([1, 1, -1])

        def vf(hh, kk):
            return f"y = {lead(a)}{factor(1, -hh)}²{signed(kk)}" if hh else f"y = {lead(a)}x²{signed(kk)}"

        dh = {"left": -d, "right": d}.get(dirn, 0)
        dk = {"up": d, "down": -d}.get(dirn, 0)
        key = vf(h + dh, k + dk)
        pool = [(vf(h - dh, k + dk), "this moves the graph the wrong way: inside the parentheses the sign does the "
                 "opposite (H lies)") if dh else (vf(h, k - dk), "this moves the graph the wrong way vertically"),
                (vf(h + dk, k) if dk else vf(h, k + dh), "this moves the graph sideways instead of up or down" if dk else
                 "this moves the graph up or down instead of sideways"),
                (vf(h - dk, k) if dk else vf(h, k - dh), "this shifts inside the parentheses, which moves the graph "
                 "sideways, and the wrong way" if dk else "this adds the shift outside the parentheses"),
                (vf(h + dh, k - dk) if dk else vf(h - dh, k), "this moves the graph the wrong way")]
        fig = mm.graph_svg("x", "y", 1, 8, 1, 8, x_lo=8, y_lo=8, plane=True,
                           curves=[lambda x: a * (x - h) ** 2 + k])
        stem = (f"The graph of {vf(h, k)} is shown. If the graph is translated {d} units {dirn}, which equation defines "
                "the resulting graph?")
        steps = [("Up or down changes the number outside: " if dk else
                  "Left or right changes the number inside the parentheses, the opposite way (H lies): ")
                 + f"{dirn} {d} gives {key}."]
        pool = [(tx, w) for tx, w in pool if tx != key]
        seen, kept = {key}, []
        for tx, w in pool:
            if tx not in seen:
                seen.add(tx)
                kept.append((tx, w))
        item = _text_item("translate_function", NONLIN_FN, level, stem, key, steps, kept, figure=fig)
        item.truth = {"cs": expand([a], [1, -h], [1, -h]), "k": k, "dirn": dirn, "d": d}
        item.truth["cs"][-1] += k
        return item
    while True:
        b, c = rng.choice(nz(-7, 7)), rng.choice(nz(-9, 9))
        a = 1 if level == "medium" else rng.choice([1, 1, 2])
        if abs(c) != d:
            break
    cs = [a, b, c]
    s = d if dirn in ("up", "left") else -d
    if level == "medium":
        key = f"y = {poly([a, b, c + s])}"
        pool = [
            (f"y = {poly([a, b, c - s])}", f"this moves the graph {d} units {'down' if s > 0 else 'up'}"),
            (f"y = {poly(expand([a], [1, s], [1, s]) and [a * 1, a * 2 * s + b, a * s * s + b * s + c])}",
             f"this moves the graph {d} units left (it replaces x with x + {d}); up and down change only the outside"),
            (f"y = {poly([a, b + s, c])}", "this changes the x-term; moving up or down adds to the whole function"),
            (f"y = {poly([a + s, b, c])}", "this changes the x²-term; moving up or down adds to the whole function"),
        ]
        steps = [f"Moving {dirn} {d} adds {num(s)} to every output: y = f(x){signed(s)}.",
                 f"So y = {poly(cs)}{signed(s)} = {poly([a, b, c + s])}."]
    else:
        shifted = [a, 2 * a * s + b, a * s * s + b * s + c]  # f(x + s)
        wrong = [a, -2 * a * s + b, a * s * s - b * s + c]  # f(x − s)
        key = f"y = {poly(shifted)}"
        sign = "+" if s > 0 else MINUS
        pool = [
            (f"y = {poly(wrong)}", f"this moves the graph {d} units {'right' if s > 0 else 'left'}: {dirn} means "
             f"replacing x with x {sign} {d} (H lies)"),
            (f"y = {poly([a, b, c + s])}", f"this adds {num(s)} outside, which moves the graph up or down"),
            (f"y = {poly([a, 2 * a * s, a * s * s + b + c])}".replace("", "") if False else
             f"y = {poly([a, 2 * a * s + b, a * s * s + c])}", f"this replaces only the x in x² and leaves "
             f"{mono(b, 1)} unchanged"),
            (f"y = {poly([a, b + a * s, c + a * s * s])}", "this squares x + " + str(abs(s)) + " as x² + "
             f"{s * s} (no middle term)"),
        ]
        steps = [f"Moving {d} units {dirn} replaces every x with x {sign} {d}: y = f(x {sign} {d}).",
                 f"y = {lead(a)}(x {sign} {d})²{signed(b) if b else ''}(x {sign} {d}){signed(c)}"
                 .replace(f"{signed(b)}(x", f" {'+' if b > 0 else MINUS} {abs(b) if abs(b) != 1 else ''}(x"),
                 f"Multiply out: {lead(a)}({poly([1, 2 * s, s * s])}) + ({poly([b, b * s])}) {signed(c).strip()} = "
                 f"{poly(shifted)}."]
    stem = (f"The function f is defined by f(x) = {poly(cs)}. The graph of y = f(x) in the xy-plane is translated {d} "
            f"units {dirn}. Which equation defines the resulting graph?")
    seen, kept = {key}, []
    for tx, w in pool:
        if tx not in seen:
            seen.add(tx)
            kept.append((tx, w))
    item = _text_item("translate_function", NONLIN_FN, level, stem, key, steps, kept)
    item.truth = {"cs": cs, "dirn": dirn, "d": d}
    return item


def func_extreme(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a complicated function; what is its maximum or minimum value? Easy: 5 − 3(x + 2)² (written with the
    constant first). Medium: 2(x − 1)(x − 7) + 9 (halfway between 1 and 7, then plug in). Hard: (x − 4)² + 6(x − 4) +
    11, where u = x − 4 turns it into u² + 6u + 11."""
    fn = rng.choice(["f", "g", "h", "p"])
    if level == "easy":
        a, h, k = rng.choice(nz(-5, 5)), rng.choice(nz(-6, 6)), rng.choice(nz(-12, 12))
        shown = f"{num(k)} {'+' if a > 0 else MINUS} {abs(a) if abs(a) != 1 else ''}{factor(1, -h)}²"
        ans = k
        mistakes = [(Fraction(h), "this is the x-value where it happens, not the value of the function"),
                    (Fraction(-h), "this is the x-value of the vertex with the wrong sign"),
                    (Fraction(a * h * h + k), f"this is {fn}(0), the y-intercept"),
                    (Fraction(k + a), "this plugs in a point one unit from the vertex")]
        steps = [f"{factor(1, -h)}² is never negative and is 0 when x = {num(h)}.",
                 f"So {fn}(x) is {'smallest' if a > 0 else 'largest'} when x = {num(h)}: {fn}({num(h)}) = {num(k)}."]
    elif level == "medium":
        while True:
            p = rng.randint(-8, 6)
            q = p + 2 * rng.randint(1, 5)
            a, c = rng.choice(nz(-3, 3)), rng.choice(nz(-15, 15))
            if p and q:
                break
        m = (p + q) // 2
        ans = a * (m - p) * (m - q) + c
        shown = f"{lead(a)}{factor(1, -p)}{factor(1, -q)}{signed(c)}"
        mistakes = [(Fraction(c), f"this is only the {num(c)}; the product is not 0 at the vertex"),
                    (Fraction(m), "this is the x-value of the vertex"),
                    (Fraction(a * p * q + c), f"this is {fn}(0)"),
                    (Fraction(a * (m - p) * (m - q)), f"this leaves out the {num(c)}")]
        steps = [f"{fn} is a parabola with zeros of the product at x = {num(p)} and x = {num(q)}; the vertex is halfway: "
                 f"x = {num(m)}.",
                 f"{fn}({num(m)}) = {num(a)}({num(m - p)})({num(m - q)}){signed(c)} = {num(ans)}."]
    else:
        while True:
            h, B, C = rng.choice(nz(-6, 6)), 2 * rng.choice(nz(-5, 5)), rng.choice(nz(-12, 15))
            a = rng.choice([1, 1, -1])
            if C - a * (B // 2) ** 2:
                break
        u = factor(1, -h)
        shown = f"{lead(a)}{u}²{signed(a * B)}{u}{signed(C)}"
        # a(u² + Bu) + C, vertex at u = −B/2
        ans = C - a * (B // 2) ** 2
        mistakes = [(Fraction(C), f"this is only the {num(C)}; the other terms are not 0 at the vertex"),
                    (Fraction(C - a * B * B // 2), "this subtracts (b/2)² twice"),
                    (Fraction(h - B // 2), "this is the x-value where it happens"),
                    (Fraction(C + a * (B // 2) ** 2), "this has the wrong sign on (b/2)²")]
        steps = [f"Let u = x {MINUS if h > 0 else '+'} {abs(h)}. Then {fn} = {lead(a)}u²{signed(a * B)}u{signed(C)}.",
                 f"The vertex is at u = {MINUS}b/(2a) = {num(-B // 2)}: {lead(a)}({num(-B // 2)})²{signed(a * B)}"
                 f"({num(-B // 2)}){signed(C)} = {num(ans)}."]
        a = a  # for the word below
    word = "minimum" if a > 0 else "maximum"
    stem = f"The function {fn} is defined by {fn}(x) = {shown}. What is the {word} value of {fn}(x)?"
    steps.append(f"The {word} value of {fn}(x) is {num(ans)}.")
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("func_extreme", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False)
    item.truth = {"shown": shown, "word": word}
    return item


def func_y_intercept(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a complicated function; what is its y-intercept? Easy: a(x − h)² + k. Medium: an exponential with a
    shift, 3(2)^(x + 1) − 5. Hard: a mix of powers, 2(x + 3)³ − 4(x − 1)² + 6, or a product (x − 4)²(2x + 1) − 7.
    Always: put in x = 0."""
    fn = rng.choice(["f", "g", "h", "p"])
    if level == "easy":
        a, h, k = rng.choice(nz(-4, 4)), rng.choice(nz(-6, 6)), rng.choice(nz(-15, 15))
        shown = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        ans = a * h * h + k
        mistakes = [(Fraction(k), "this is the y-coordinate of the vertex, not the y-intercept"),
                    (Fraction(k - a * h * h), f"this treats ({num(-h)})² as negative; a square is never negative"),
                    (Fraction(a * h * h), f"this leaves out the {num(k)}"),
                    (Fraction(a * h + k), f"this forgets to square {num(-h)}")]
        steps = [f"The y-intercept is where x = 0: {fn}(0) = {num(a)}(0 {MINUS} {par(h)})²{signed(k)}.",
                 f"= {num(a)}({h * h}){signed(k)} = {num(ans)}."]
    elif level == "medium":
        A, b, s, c = rng.randint(2, 6), rng.choice([2, 3, 4, 5]), rng.choice(nz(-2, 2)), rng.choice(nz(-12, 12))
        if s < 0:
            b = rng.choice([2, 4])
        ans = A * Fraction(b) ** s + c
        shown = f"{A}({b})^(x {'+' if s > 0 else MINUS} {abs(s)}){signed(c)}"
        mistakes = [(Fraction(A + c), f"this uses ({b})^0 = 1, but at x = 0 the exponent is {num(s)}, not 0"),
                    (A * Fraction(b) ** (-s) + c, "this flips the sign of the exponent"),
                    (Fraction(c), "this is only the constant"),
                    (A * Fraction(b) ** s, f"this leaves out the {num(c)}"),
                    (Fraction(A * b * s + c), f"this multiplies {b} by {num(s)} instead of raising it to that power")]
        steps = [f"At x = 0: {fn}(0) = {A}({b})^({num(s)}){signed(c)}.",
                 f"({b})^({num(s)}) = {num(Fraction(b) ** s)}, so {fn}(0) = {num(A * Fraction(b) ** s)}{signed(c)} = "
                 f"{num(ans)}."]
    else:
        if rng.random() < 0.5:
            A, p, B, q, c = rng.randint(2, 4), rng.choice(nz(-4, 4)), rng.randint(2, 5), rng.choice(nz(-5, 5)), rng.choice(nz(-20, 20))
            shown = f"{A}{factor(1, p)}³ {MINUS} {B}{factor(1, -q)}²{signed(c)}"
            ans = A * p**3 - B * q * q + c
            mistakes = [(Fraction(A * p**3 + B * q * q + c), f"this treats {MINUS}{B}({num(-q)})² as positive"),
                        (Fraction(A * p * 3 - B * q * 2 + c), "this multiplies by the exponents instead of raising to "
                         "the powers"),
                        (Fraction(c), "this is only the constant"),
                        (Fraction(A * abs(p) ** 3 - B * q * q + c), f"this loses the sign of ({num(p)})³; an odd power "
                         "keeps the sign")]
            steps = [f"At x = 0: {fn}(0) = {A}({num(p)})³ {MINUS} {B}({num(-q)})²{signed(c)}.",
                     f"= {A}({num(p**3)}) {MINUS} {B}({q * q}){signed(c)} = {num(ans)}."]
        else:
            r, m, n, c = rng.choice(nz(-5, 5)), rng.randint(2, 4), rng.choice(nz(-6, 6)), rng.choice(nz(-15, 15))
            shown = f"{factor(1, -r)}²{factor(m, n)}{signed(c)}"
            ans = r * r * n + c
            mistakes = [(Fraction(-r * r * n + c), f"this treats ({num(-r)})² as negative"),
                        (Fraction(r * r * (m + n) + c), f"this plugs in x = 1 in the second factor"),
                        (Fraction(c), "this is only the constant"),
                        (Fraction(r * n + c), f"this forgets to square {num(-r)}")]
            steps = [f"At x = 0: {fn}(0) = ({num(-r)})²({num(n)}){signed(c)}.",
                     f"= {r * r}({num(n)}){signed(c)} = {num(ans)}."]
    stem = (f"The function {fn} is defined by {fn}(x) = {shown}. What is the y-coordinate of the y-intercept of the "
            f"graph of y = {fn}(x) in the xy-plane?")
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("func_y_intercept", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False,
                 fractions_ok=True)
    item.truth = {"shown": shown}
    return item


# ============================================================================= Sebastian's types, batch 3 (Dec 2)

SALES = [
    dict(shop="A bakery", item="cookie", items="cookies", prices=[Fraction(3, 2), 2, Fraction(5, 2), 3, Fraction(7, 2), 4]),
    dict(shop="A lemonade stand", item="cup of lemonade", items="cups of lemonade", prices=[1, Fraction(3, 2), 2,
         Fraction(5, 2), 3]),
    dict(shop="A movie theater", item="ticket", items="tickets", prices=[8, 9, 10, 12, 14, 15]),
    dict(shop="A high school soccer team", item="game ticket", items="game tickets", prices=[4, 5, 6, 7, 8]),
    dict(shop="A concert venue", item="ticket", items="tickets", prices=[20, 25, 30, 35, 40, 45]),
    dict(shop="A cupcake shop", item="cupcake", items="cupcakes", prices=[2, Fraction(5, 2), 3, Fraction(7, 2), 4]),
    dict(shop="A smoothie cart", item="smoothie", items="smoothies", prices=[3, 4, 5, 6]),
    dict(shop="A car wash", item="car wash", items="car washes", prices=[8, 10, 12, 15]),
]


def revenue_max(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a sale (cookies, lemonade, movie or game tickets...) where the money made is a quadratic in the price x;
    at what price do they make the most money, or what is the most they can make? Easy: R(x) = −k(x − p)² + q. Medium:
    R(x) = −kx² + Nx. Hard: no equation: 'at x dollars each, it sells N − kx' (at most N), so R = x(N − kx)."""
    f = rng.choice(SALES)
    p = Fraction(rng.choice(f["prices"]))
    k = rng.choice([4, 8, 12, 20]) if p.denominator > 1 else rng.choice([2, 3, 5, 10, 20, 25] if p < 10 else [1, 2, 4, 5])
    N = 2 * k * p
    q = k * p * p
    ask = rng.choice(["price", "money"])
    intro = f"{f['shop']} sells {f['items']}."
    if level == "easy":
        model = f"R(x) = {MINUS}{k}(x {MINUS} {mm.dec(p)})² + {num(q)}"
    elif level == "medium":
        model = f"R(x) = {MINUS}{k}x² + {num(N)}x"
    else:
        model = ""
    if model:
        setup = (f"{intro} The function {model} gives the daily revenue R, in dollars, when the price is x dollars per "
                 f"{f['item']}.")
    else:
        setup = (f"{intro} When it charges x dollars per {f['item']}, it sells {num(N)} {MINUS} {k}x {f['items']} a day, "
                 f"so it can sell at most {num(N)} {f['items']} a day.")
    question = (f"At what price per {f['item']}, in dollars, will it make the most money?" if ask == "price" else
                "What is the greatest daily revenue, in dollars, it can make?")
    stem = f"{setup} {question}"
    ans = p if ask == "price" else q
    sold = N - k * p
    mistakes = ([(q, "this is the greatest revenue; the question asks for the price"),
                 (N / k, "this is the price where it sells nothing, so the revenue is 0"),
                 (sold, f"this is the number of {f['items']} sold at the best price"),
                 (p / 2, "this halves the best price")]
                if ask == "price" else
                [(p, "this is the best price; the question asks for the revenue"),
                 (N * p, f"this sells all {num(N)} {f['items']} at the best price, but raising the price sells fewer"),
                 (Fraction(sold), f"this is the number of {f['items']} sold, not the revenue"),
                 (q / 2, "this halves the revenue")])
    mistakes = [(v, w) for v, w in mistakes if v > 0 and v != ans]
    if level == "easy":
        steps = [f"R(x) = {MINUS}{k}(x {MINUS} {mm.dec(p)})² + {num(q)} opens down, so its vertex ({mm.dec(p)}, {num(q)}) "
                 "is the highest point."]
    elif level == "medium":
        steps = [f"R(x) opens down, so the most money is at the vertex: x = {MINUS}b/(2a) = {num(N)}/(2 · {k}) = "
                 f"{mm.dec(p)}.",
                 f"R({mm.dec(p)}) = {MINUS}{k}({mm.dec(p)})² + {num(N)}({mm.dec(p)}) = {num(q)}."]
    else:
        steps = [f"Revenue = price × number sold: R(x) = x({num(N)} {MINUS} {k}x) = {MINUS}{k}x² + {num(N)}x.",
                 f"It is 0 at x = 0 and x = {mm.dec(N / k)}; the vertex is halfway: x = {mm.dec(p)}.",
                 f"R({mm.dec(p)}) = {mm.dec(p)}({num(N)} {MINUS} {k} · {mm.dec(p)}) = {mm.dec(p)} · {num(sold)} = "
                 f"{num(q)}."]
    steps.append(f"So the best price is ${mm.dec(p)}, and the most it can make is ${num(q)}.")
    item = _item("revenue_max", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True, decimals=True,
                 spr_decimal=True)
    item.truth = {"k": k, "p": p, "N": N}
    return item


def func_in_equation(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a function inside an equation, with things on both sides; what is the maximum or minimum value of f(x)?
    Solve for f(x) first. Easy: f(x) + 5 = 2(x − 3)² + 9. Medium: 3f(x) − 6 = 6(x + 1)² + 15. Hard: 2f(x) + 8 =
    6x² − 24x + 30 (standard form on the right)."""
    fn = rng.choice(["f", "g", "h"])
    sgn = rng.choice([1, -1])
    if level == "easy":
        m, a, h, k, c = 1, sgn * rng.randint(1, 5), rng.choice(nz(-6, 6)), rng.choice(nz(-15, 15)), rng.choice(nz(-12, 12))
        right = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        left = f"{fn}(x){signed(c)}"
        ans = k - c
        mistakes = [(Fraction(k), f"this is the {'minimum' if a > 0 else 'maximum'} of the right side; {fn}(x) still has "
                     f"{num(c)} added to it"),
                    (Fraction(k + c), f"this {'adds' if c > 0 else 'subtracts'} {abs(c)} instead of "
                     f"{'subtracting' if c > 0 else 'adding'} it"),
                    (Fraction(h), "this is the x-value where it happens"),
                    (Fraction(-c), f"this is only the {num(-c)}")]
        steps = [f"Solve for {fn}(x): {fn}(x) = {right} {MINUS if c > 0 else '+'} {abs(c)} = "
                 f"{lead(a)}{factor(1, -h)}²{signed(k - c)}.",
                 f"A square is smallest (0) at x = {num(h)}, so the {'minimum' if a > 0 else 'maximum'} of {fn}(x) is "
                 f"{num(k - c)}."]
    elif level == "medium":
        while True:
            m = rng.randint(2, 5)
            a = sgn * m * rng.randint(1, 3)
            h, c = rng.choice(nz(-6, 6)), rng.choice(nz(-12, 12))
            k = m * rng.choice(nz(-8, 8)) - c
            if k:
                break
        right = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        left = f"{m}{fn}(x){signed(-c)}"
        ans = Fraction(k + c, m)
        mistakes = [(Fraction(k), "this is the extreme value of the right side; divide and undo the constant first"),
                    (Fraction(k + c), f"this forgets to divide by {m}"),
                    (Fraction(k - c, m), f"this {'subtracts' if c > 0 else 'adds'} {abs(c)} instead of "
                     f"{'adding' if c > 0 else 'subtracting'} it"),
                    (Fraction(k, m) - c, f"this divides before undoing the {num(-c)}"),
                    (Fraction(h), "this is the x-value where it happens")]
        steps = [f"Undo the {num(-c)}: {m}{fn}(x) = {lead(a)}{factor(1, -h)}²{signed(k + c)}.",
                 f"Divide by {m}: {fn}(x) = {lead(a // m)}{factor(1, -h)}²{signed(ans)}.",
                 f"The square is 0 at x = {num(h)}, so the {'minimum' if a > 0 else 'maximum'} of {fn}(x) is {num(ans)}."]
    else:
        while True:
            m = rng.randint(2, 4)
            A = sgn * m * rng.randint(1, 3)
            h = rng.choice(nz(-5, 5))
            B = -2 * A * h
            c = rng.choice(nz(-12, 12))
            D = m * rng.choice(nz(-10, 12)) + c
            ext = Fraction(A * h * h + B * h + D - c, m)
            if ext.denominator == 1 and ext:
                break
        right = poly([A, B, D])
        left = f"{m}{fn}(x){signed(c)}"
        a = A
        ans = ext
        mistakes = [(Fraction(A * h * h + B * h + D), "this is the extreme value of the right side; solve for "
                     f"{fn}(x) first"),
                    (Fraction(A * h * h + B * h + D - c), f"this forgets to divide by {m}"),
                    (Fraction(A * h * h + B * h + D + c, m), f"this {'adds' if c > 0 else 'subtracts'} {abs(c)} instead "
                     f"of {'subtracting' if c > 0 else 'adding'} it"),
                    (Fraction(h), "this is the x-value where it happens")]
        steps = [f"Solve for {fn}(x): {fn}(x) = ({right} {MINUS if c > 0 else '+'} {abs(c)})/{m} = "
                 f"{poly([Fraction(A, m), Fraction(B, m), Fraction(D - c, m)])}.",
                 f"The vertex is at x = {MINUS}b/(2a) = {num(h)}.",
                 f"{fn}({num(h)}) = {num(ans)}, the {'minimum' if A > 0 else 'maximum'}."]
    word = "minimum" if a > 0 else "maximum"
    stem = (f"The function {fn} satisfies the equation {left} = {right} for all values of x. What is the {word} value "
            f"of {fn}(x)?")
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("func_in_equation", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, positive_only=False,
                 fractions_ok=True)
    item.truth = {"left": left, "right": right, "word": word, "fn": fn}
    return item


MODELS = [  # quadratic contexts: (vertex meaning, y-intercept meaning, x-intercept meaning)
    dict(setup="The function h(t) = {eq} gives the height, in feet, of a ball t seconds after it is thrown upward from "
         "a platform.", var="t", fn="h", up=False,
         top="the greatest height the ball reaches, {q} feet, {p} seconds after it is thrown",
         top_noun="The greatest height the ball reaches", top_x="The time it takes the ball to reach its greatest height",
         y_int="The height of the platform the ball is thrown from", x_int="The time it takes the ball to hit the ground"),
    dict(setup="The function P(x) = {eq} gives a company's daily profit, in dollars, when it charges x dollars for its "
         "product.", var="x", fn="P", up=False,
         top="the greatest daily profit, ${q}, which the company makes when it charges ${p}",
         top_noun="The greatest daily profit the company can make", top_x="The price that gives the greatest daily profit",
         y_int="The daily profit when the price is $0", x_int="A price at which the company makes no profit"),
    dict(setup="The function T(h) = {eq} gives the temperature, in degrees Fahrenheit, in a town h hours after midnight.",
         var="h", fn="T", up=True,
         top="the lowest temperature, {q} degrees Fahrenheit, {p} hours after midnight",
         top_noun="The lowest temperature in the town", top_x="The number of hours after midnight when it is coldest",
         y_int="The temperature at midnight", x_int=None),
    dict(setup="The function E(s) = {eq} gives the fuel economy, in miles per gallon, of a car driven at a constant "
         "speed of s miles per hour.", var="s", fn="E", up=False,
         top="the best fuel economy, {q} miles per gallon, which happens at {p} miles per hour",
         top_noun="The best fuel economy of the car", top_x="The speed that gives the best fuel economy",
         y_int="The fuel economy at 0 miles per hour", x_int=None),
]


def _model_numbers(rng: random.Random, M: dict):
    """Vertex (p, q) and leading coefficient a with clean numbers for each context."""
    if M["fn"] == "h":
        p, z = rng.randint(1, 3), None
        z = p + rng.randint(p + 1, p + 2)
        a = -16
        q = 16 * (z - p) ** 2
    elif M["fn"] == "P":
        p, a = rng.choice([10, 12, 15, 20, 25, 30]), -rng.choice([2, 4, 5, 10])
        q = rng.choice([500, 800, 1000, 1200, 1500, 2000])
        z = None
    elif M["fn"] == "T":
        p, a, q, z = rng.randint(3, 8), Fraction(rng.choice([1, 2])), rng.randint(28, 48), None
    else:
        p, a, q, z = rng.choice([45, 50, 55, 60]), Fraction(-1, rng.choice([50, 100])), rng.randint(28, 40), None
    return Fraction(p), Fraction(a), Fraction(q), z


def model_feature_meaning(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a model (exponential or quadratic); what does the y-intercept, the maximum, or the minimum represent?
    Easy: an exponential model's y-intercept (V(t) = 18,000(0.85)^t). Medium: a quadratic model's y-intercept or
    x-intercept. Hard: what the maximum (or minimum) VALUE of the function represents, and what the x-value of the
    vertex represents; no numbers to lean on."""
    if level == "easy":
        f = rng.choice(EXP_SETTINGS)
        r = rng.choice([4, 5, 8, 10, 12, 15, 20])
        b = 1 + (1 if f["grow"] else -1) * Fraction(r, 100)
        P = rng.choice([500, 1200, 2500, 8000, 18000, 24000, 40000])
        eq = f"y = {num(P)}({mm.dec(b)})^x"
        quantity = f["y"]
        stem = (f"The equation {eq} models {quantity}, x {f['unit'][1]} {f['after']}. What is the best interpretation "
                "of the y-intercept of the graph of this equation in the xy-plane?")
        amt = _amount(P, f["money"])
        key = f"{quantity[0].upper() + quantity[1:]} at the start (x = 0) was {amt}."
        pool = [
            (f"{quantity[0].upper() + quantity[1:]} {'increases' if f['grow'] else 'decreases'} by {amt} each "
             f"{f['unit'][0]}.", "the y-intercept is the starting amount, not a change"),
            (f"{quantity[0].upper() + quantity[1:]} {'increases' if f['grow'] else 'decreases'} by {r}% each "
             f"{f['unit'][0]}.", f"that comes from the base, {mm.dec(b)}, not from the y-intercept"),
            (f"{quantity[0].upper() + quantity[1:]} after 1 {f['unit'][0]} was {amt}.", "the y-intercept is where x = 0, "
             "not x = 1"),
        ]
        steps = [f"The y-intercept is where x = 0: y = {num(P)}({mm.dec(b)})^0 = {num(P)}.",
                 "x = 0 is the start, so the y-intercept is the starting amount."]
        item = _text_item("model_feature_meaning", NONLIN_FN, level, stem, key, steps, pool)
        item.truth = {"P": P}
        return item
    M = rng.choice([m_ for m_ in MODELS if level == "hard" or m_["x_int"] or True])
    p, a, q, z = _model_numbers(rng, M)
    v, fn = M["var"], M["fn"]
    eq = poly([a, -2 * a * p, a * p * p + q], v)
    setup = M["setup"].format(eq=eq)
    if level == "medium":
        ask = "y" if not M["x_int"] or rng.random() < 0.5 else "x"
        if ask == "y":
            stem = f"{setup} What is the best interpretation of the y-intercept of the graph of y = {fn}({v}) in this context?"
            key = M["y_int"] + "."
            others = [M["top_noun"], M["top_x"]] + ([M["x_int"]] if M["x_int"] else [])
            steps = [f"The y-intercept is where {v} = 0, so it is {fn}(0).", f"So it is {key[0].lower() + key[1:]}"]
        else:
            stem = (f"{setup} What is the best interpretation of the positive x-intercept of the graph of y = {fn}({v}) in "
                    "this context?")
            key = M["x_int"] + "."
            others = [M["top_noun"], M["top_x"], M["y_int"]]
            steps = [f"An x-intercept is where {fn}({v}) = 0.", f"So it is {key[0].lower() + key[1:]}"]
    else:
        ask = rng.choice(["value", "x"])
        word = "minimum" if M["up"] else "maximum"
        if ask == "value":
            stem = f"{setup} What does the {word} value of {fn}({v}) represent in this context?"
            key = M["top_noun"] + "."
            others = [M["top_x"], M["y_int"]] + ([M["x_int"]] if M["x_int"] else [])
            steps = [f"The {word} value of {fn}({v}) is the output at the vertex.",
                     f"The output is what {fn} measures, so it is {key[0].lower() + key[1:]}"]
        else:
            stem = (f"{setup} What does the value of {v} at which {fn}({v}) reaches its {word} represent in this "
                    "context?")
            key = M["top_x"] + "."
            others = [M["top_noun"], M["y_int"]] + ([M["x_int"]] if M["x_int"] else [])
            steps = [f"The value of {v} at the vertex is an input, so it is measured in {v}'s units.",
                     f"So it is {key[0].lower() + key[1:]}"]
    why = {M["top_noun"]: "that is the output at the vertex (the extreme value itself)",
           M["top_x"]: "that is the input at the vertex, where the extreme happens",
           M["y_int"]: f"that is the y-intercept, {fn}(0)"}
    if M["x_int"]:
        why[M["x_int"]] = f"that is where {fn}({v}) = 0, an x-intercept"
    pool = [(o + ".", why[o]) for o in others]
    if len(pool) < 3:
        pool.append((f"The rate at which {fn}({v}) changes", "a quadratic does not change at a constant rate"))
    item = _text_item("model_feature_meaning", NONLIN_FN, level, stem, key, steps, pool)
    item.truth = {"fn": fn}
    return item


def vertex_meaning(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: an equation for a real situation (it can be complicated); what is the best interpretation of the
    vertex? Students find the vertex, then say what it means. Easy: vertex form. Medium: factored form (halfway between
    the zeros). Hard: standard form (−b/2a, then plug in)."""
    M = rng.choice([m_ for m_ in MODELS if level != "medium" or m_["fn"] in ("h", "P")])
    p, a, q, z = _model_numbers(rng, M)
    if level == "medium" and M["fn"] == "P":  # zeros a whole number of dollars from the best price
        q = -a * rng.choice([5, 6, 8, 10]) ** 2
    v, fn = M["var"], M["fn"]
    if level == "easy":
        eq = f"{lead(a) if a.denominator == 1 else '(' + num(a) + ')'}({v} {MINUS} {mm.dec(p)})² + {num(q)}"
        how = f"In vertex form a({v} {MINUS} h)² + k, the vertex is (h, k) = ({mm.dec(p)}, {num(q)})."
    elif level == "medium" and (q / -a) > 0 and math.isqrt(int(q / -a)) ** 2 == q / -a and (q / -a).denominator == 1:
        d = math.isqrt(int(q / -a))
        eq = f"{lead(a)}({v} {MINUS} {mm.dec(p - d)})({v} {MINUS} {mm.dec(p + d)})".replace(f"{MINUS} {MINUS}", "+ ")
        how = (f"The zeros are {v} = {mm.dec(p - d)} and {v} = {mm.dec(p + d)}; the vertex is halfway, at {v} = "
               f"{mm.dec(p)}, and {fn}({mm.dec(p)}) = {num(q)}.")
    else:
        eq = poly([a, -2 * a * p, a * p * p + q], v)
        how = (f"The vertex is at {v} = {MINUS}b/(2a) = {mm.dec(p)}, and {fn}({mm.dec(p)}) = {num(q)}.")
    setup = M["setup"].format(eq=eq)
    stem = (f"{setup} The graph of y = {fn}({v}) in the xy-plane has its vertex at ({mm.dec(p)}, {num(q)}). What is the "
            "best interpretation of the vertex in this context?") if level == "easy" else (
           f"{setup} What is the best interpretation of the vertex of the graph of y = {fn}({v}) in this context?")
    fill = dict(p=mm.dec(p), q=num(q))
    key = M["top"].format(**fill)
    swapped = M["top"].format(p=num(q), q=mm.dec(p))
    word = "lowest" if M["up"] else "greatest"
    key = key[0].upper() + key[1:] + "."
    pool = [
        (swapped[0].upper() + swapped[1:] + ".", "this swaps the two coordinates: the first is the input, the second "
         "the output"),
        (f"{M['y_int']} is {num(q)}.", f"that would be the y-intercept, {fn}(0); the vertex is at {v} = {mm.dec(p)}"),
        (f"{M['top_noun']} is {mm.dec(p)}.", f"{mm.dec(p)} is the input at the vertex; the {word} value is {num(q)}"),
    ]
    steps = [how, f"The first coordinate is {v} (the input) and the second is {fn}({v}) (the output), and the vertex is "
             f"the {word} point, so: {key[0].lower() + key[1:]}"]
    item = _text_item("vertex_meaning", NONLIN_FN, level, stem, key, steps, pool)
    item.truth = {"p": p, "q": q, "a": a, "fn": fn, "var": v}
    return item


def sequence_nth(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: the first term of a sequence, and each term after it is 2 times, 2 more, 2 less, or half of the one
    before; which function gives the nth term? Easy: times k or plus d. Medium: minus d or divided by k. Hard: a later
    term is given instead of the first, so students work back to the first term."""
    kind = {"easy": rng.choice(["times", "plus"]), "medium": rng.choice(["minus", "divide"]),
            "hard": rng.choice(["times", "plus", "divide"])}[level]
    k = rng.choice([2, 3, 4]) if kind in ("times", "divide") else rng.randint(2, 9)
    if kind == "divide":
        a = k ** rng.randint(3, 4) * rng.choice([1, 2, 3])
    elif kind == "times":
        a = rng.randint(2, 9)
    else:
        a = rng.randint(3, 40)
    ratio = {"times": Fraction(k), "divide": Fraction(1, k)}.get(kind)
    step = {"plus": k, "minus": -k}.get(kind)
    later = rng.randint(3, 5) if level == "hard" else 1

    def term(n):
        return a * ratio ** (n - 1) if ratio is not None else a + step * (n - 1)

    def exp_f(start, base, shift="n − 1"):
        return f"f(n) = {num(start)}({num(base)})^({shift})" if shift != "n" else f"f(n) = {num(start)}({num(base)})^n"

    def lin_f(start, d, shift=True):
        return (f"f(n) = {num(start)} {'+' if d > 0 else MINUS} {abs(d)}(n {MINUS} 1)" if shift else
                f"f(n) = {num(start)} {'+' if d > 0 else MINUS} {abs(d)}n")

    if ratio is not None:
        key = exp_f(a, ratio)
        pool = [(exp_f(a, ratio, "n"), "this starts one step too far: f(1) should be the first term, so the exponent is "
                 "n − 1"),
                (lin_f(a, k if kind == "times" else -k), f"this {'adds' if kind == 'times' else 'subtracts'} {k} each "
                 f"time instead of {'multiplying' if kind == 'times' else 'dividing'}"),
                (exp_f(a, 1 / ratio), f"this {'divides' if kind == 'times' else 'multiplies'} by {k} instead")]
        if kind == "times":
            pool.append((f"f(n) = {k}({a})^(n {MINUS} 1)", "this swaps the first term and the ratio"))
    else:
        key = lin_f(a, step)
        pool = [(lin_f(a, step, False), "this starts one step too far: f(1) should be the first term, so use n − 1"),
                (exp_f(a, k), f"this multiplies by {k} each time instead of {'adding' if step > 0 else 'subtracting'}"),
                (lin_f(a, -step), f"this {'subtracts' if step > 0 else 'adds'} {k} instead")]
    if later > 1:
        shown = term(later)
        rule = {"times": f"is {k} times the preceding term", "divide": f"is 1/{k} of the preceding term",
                "plus": f"is {k} more than the preceding term", "minus": f"is {k} less than the preceding term"}[kind]
        stem = (f"In a sequence, each term after the first {rule}. The {_ordinal(later)} term of the sequence is "
                f"{num(shown)}. Which function gives the nth term of the sequence?")
        pool.insert(0, ((exp_f(shown, ratio) if ratio is not None else lin_f(shown, step)),
                        f"this uses the {_ordinal(later)} term as the first term"))
        steps = [f"Work back from the {_ordinal(later)} term: {later - 1} steps back to the first term gives "
                 f"{num(a)}.", f"So {key}."]
    else:
        rule = {"times": f"is {k} times the preceding term", "divide": f"is half of the preceding term" if k == 2 else
                f"is 1/{k} of the preceding term", "plus": f"is {k} more than the preceding term",
                "minus": f"is {k} less than the preceding term"}[kind]
        stem = (f"The first term of a sequence is {num(a)}. Each term after the first {rule}. Which function gives the "
                "nth term of the sequence, where n is a positive integer?")
        steps = [f"The first term is f(1) = {num(a)}; each later term "
                 + (f"is multiplied by {num(ratio)}, so the nth term is multiplied n − 1 times." if ratio is not None
                    else f"{'adds' if step > 0 else 'subtracts'} {k}, so the nth term has n − 1 of those changes."),
                 f"So {key}."]
    # keep only wrong choices that really differ from the key
    def value_of(text, n):
        e = text.split("= ", 1)[1].replace(MINUS, "-").replace("^", "**").replace(",", "")
        e = re.sub(r"(\d)\(", r"\1*(", e)
        e = re.sub(r"(\d)n", r"\1*n", e)
        e = re.sub(r"\)\(", ")*(", e)
        return eval(e, {"__builtins__": {}}, {"n": Fraction(n)})  # noqa: S307 (our own text)

    pool = [(t, w) for t, w in pool if any(value_of(t, n) != value_of(key, n) for n in (1, 2, 3, 4))]
    seen, kept = {key}, []
    for t, w in pool:
        if t not in seen:
            seen.add(t)
            kept.append((t, w))
    item = _text_item("sequence_nth", NONLIN_FN, level, stem, key, steps, kept)
    item.truth = {"a": a, "ratio": ratio, "step": step}
    return item


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def rectangle_area_solve(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian (harder rectangle): sides given in terms of each other ('k times', 'd less than k times'), or a square
    and a rectangle tied together; the area of one is given, and students write one in terms of the other to solve.
    Easy: length = k × width, area given, find the width. Medium: length = k × width ± d. Hard: a square and a
    rectangle built from its side; the rectangle's area gives the side; asks for the square's area."""
    u = rng.choice(["inches", "centimeters", "feet", "meters"])
    if level == "easy":
        k, w = rng.randint(2, 6), rng.randint(2, 12)
        A = k * w * w
        ask = rng.choice(["width", "length"])
        ans = w if ask == "width" else k * w
        stem = (f"A rectangle's length is {k} times its width. The area of the rectangle is {A:,} square {u}. What is "
                f"the {ask} of the rectangle, in {u}?")
        mistakes = [(Fraction(k * w if ask == "width" else w), f"this is the {'length' if ask == 'width' else 'width'}"),
                    (Fraction(A, k), f"this is the width squared; take the square root"),
                    (Fraction(A, 2 * k), "this divides by 2 instead of taking a square root"),
                    (Fraction(A // (k + 1)) if A % (k + 1) == 0 else Fraction(2 * w), "this treats the sides as adding up "
                     "to the area")]
        steps = [f"Let w be the width; the length is {k}w, so w({k}w) = {A:,}.",
                 f"{k}w² = {A:,}, so w² = {A // k} and w = {w}.",
                 f"The {ask} is {ans}."]
    elif level == "medium":
        while True:
            k, w, d = rng.randint(2, 5), rng.randint(3, 15), rng.choice(nz(-9, 9))
            L = k * w + d
            if L > 0 and L != w:
                break
        A = L * w
        ask = rng.choice(["width", "length"])
        ans = w if ask == "width" else L
        rel = f"{abs(d)} {u} {'more' if d > 0 else 'less'} than {k} times its width"
        stem = (f"A rectangle's length is {rel}. The area of the rectangle is {A:,} square {u}. What is the {ask} of the "
                f"rectangle, in {u}?")
        mistakes = [(Fraction(L if ask == "width" else w), f"this is the {'length' if ask == 'width' else 'width'}"),
                    (Fraction(k * w), f"this is {k} times the width, without the {'+' if d > 0 else MINUS} {abs(d)}"),
                    (Fraction(k * w - d) if k * w - d > 0 else Fraction(L + w), f"this {'subtracts' if d > 0 else 'adds'} "
                     f"{abs(d)} instead"),
                    (Fraction(L + w), "this is half the perimeter")]
        steps = [f"Let w be the width; the length is {mm.lin(k, d, 'w')}, so w({mm.lin(k, d, 'w')}) = {A:,}.",
                 f"{poly([k, d, -A], 'w')} = 0. Solve (Desmos or factor): the positive solution is w = {w}.",
                 f"The {ask} is {ans}."]
    else:
        while True:
            s_, k, d = rng.randint(4, 15), rng.randint(2, 4), rng.choice(nz(-6, 6))
            W = s_ + d
            if W > 0 and W != s_:
                break
        A = k * s_ * W
        stem = (f"A square has side length s {u}. A rectangle has a length of {k}s {u} and a width that is {abs(d)} {u} "
                f"{'more' if d > 0 else 'less'} than s. The area of the rectangle is {A:,} square {u}. What is the area of "
                f"the square, in square {u}?")
        ans = s_ * s_
        mistakes = [(Fraction(s_), "this is the side length s; the question asks for the area of the square"),
                    (Fraction(A, k), f"this divides the rectangle's area by {k} but doesn't solve for s"),
                    (Fraction(W * W), "this squares the rectangle's width instead of the square's side"),
                    (Fraction(4 * s_), "this is the perimeter of the square")]
        steps = [f"The rectangle's area is ({k}s)(s {'+' if d > 0 else MINUS} {abs(d)}) = {A:,}.",
                 f"{poly([k, k * d, -A], 's')} = 0. The positive solution is s = {s_}.",
                 f"The square's area is s² = {ans}."]
    mistakes = [(v, w_) for v, w_ in mistakes if v != ans and v > 0]
    item = _item("rectangle_area_solve", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes)
    item.truth = {}
    return item


def exp_letter(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: an exponential situation set up with a letter in it, explained in words; what is the letter? Easy:
    'decreases by 15% each year; V(t) = 24,000(b)^t; what is b?'. Medium: 'doubles every 6 hours; N(t) = 500(2)^(t/k);
    what is k?'. Hard: 'P(t) = a(1.05)^t and the amount after 2 years is 4,410; what is a?'."""
    if level == "easy":
        f = rng.choice(EXP_SETTINGS)
        r = rng.choice([3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30])
        grow = f["grow"]
        b = 1 + (1 if grow else -1) * Fraction(r, 100)
        P = rng.choice([500, 1200, 2500, 8000, 18000, 24000])
        L = rng.choice(["b", "k", "m"])
        stem = (f"{f['setup'].format(name=rng.choice(NAMES), P=_amount(P, f['money']), r=r, k=f['unit'][0])} The "
                f"function y = {num(P)}({L})^x gives {f['y']}, x {f['unit'][1]} {f['after']}. What is the value of {L}?")
        ans = b
        mistakes = [(Fraction(r, 100), "this is the rate as a decimal; the base is 1 " + ("+" if grow else MINUS) +
                     " the rate"),
                    (1 - (1 if grow else -1) * Fraction(r, 100), f"this is the base for a {'decrease' if grow else 'increase'}"),
                    (Fraction(100 + (1 if grow else -1) * r), "this writes the base as a percent; it must be a decimal"),
                    (Fraction(r), "this is the percent itself")]
        steps = [f"A {r}% {'increase' if grow else 'decrease'} multiplies the amount by 1 {'+' if grow else MINUS} "
                 f"{mm.dec(Fraction(r, 100))} each time.", f"So {L} = {mm.dec(b)}."]
    elif level == "medium":
        word, base = rng.choice([("doubles", 2), ("triples", 3), ("is cut in half", Fraction(1, 2))])
        k = rng.choice([2, 3, 4, 5, 6, 8, 10, 12])
        thing, unit = rng.choice([("The number of bacteria in a sample", "hours"), ("The number of users of an app",
                                  "months"), ("The amount of a substance in a lab sample", "days"),
                                  ("The value of a rare coin", "years")])
        P = rng.choice([200, 300, 500, 800, 1000, 1600])
        L = rng.choice(["k", "m", "c"])
        stem = (f"{thing} {word} every {k} {unit}. The function y = {num(P)}({num(base)})^(t/{L}) gives the amount t "
                f"{unit} after it was first measured. What is the value of {L}?")
        ans = Fraction(k)
        mistakes = [(Fraction(1, k), f"this flips it: t/{L} must go up by 1 every {k} {unit}, so {L} = {k}"),
                    (Fraction(2 * k), f"this doubles the {k}"),
                    (Fraction(P), "this is the starting amount"),
                    (Fraction(k, 2), f"this halves the {k}")]
        steps = [f"The amount is multiplied by {num(base)} once every {k} {unit}.",
                 f"So the exponent must go up by 1 when t goes up by {k}: t/{L} with {L} = {k}."]
    else:
        f = rng.choice([e for e in EXP_SETTINGS if not e["period"]])
        r = rng.choice([5, 10, 20, 25])
        grow = f["grow"]
        b = 1 + (1 if grow else -1) * Fraction(r, 100)
        n = rng.choice([2, 3])
        a = b.denominator**n * rng.choice([20, 40, 50, 80, 100, 200, 400])
        y = a * b**n
        L = rng.choice(["a", "P", "c"])
        stem = (f"The function y = {L}({mm.dec(b)})^x gives {f['y']}, x {f['unit'][1]} {f['after']}, where {L} is a "
                f"constant. After {n} {f['unit'][1]}, the amount is {mm.dec(y)}. What is the value of {L}?")
        ans = Fraction(a)
        mistakes = [(y, f"this is the amount after {n} {f['unit'][1]}; {L} is the starting amount"),
                    (y * b**n, f"this multiplies by {mm.dec(b)}^{n} instead of dividing"),
                    (y / b, f"this divides by {mm.dec(b)} only once"),
                    (y / (1 + (1 if grow else -1) * Fraction(r * n, 100)), f"this divides by 1 {'+' if grow else MINUS} "
                     f"{n} × {mm.dec(Fraction(r, 100))}, as if the change were added, not multiplied")]
        steps = [f"Put in x = {n}: {L}({mm.dec(b)})^{n} = {mm.dec(y)}, and ({mm.dec(b)})^{n} = {mm.dec(b ** n)}.",
                 f"So {L} = {mm.dec(y)} ÷ {mm.dec(b ** n)} = {mm.dec(a)}."]
    mistakes = [(v, w) for v, w in mistakes if v != ans and v > 0 and mm.terminating(v)]
    item = _item("exp_letter", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True, decimals=True,
                 spr_decimal=True)
    item.truth = {}
    return item


TABLE_STORIES = [
    dict(intro="The table shows the number of followers, y, of a new social media account x weeks after it was "
         "created.", unit="weeks"),
    dict(intro="The table shows the number of bacteria, y, in a sample x hours after a biologist started observing "
         "it.", unit="hours"),
    dict(intro="The table shows the number of people, y, who had heard a rumor at a school x days after it started.",
         unit="days"),
]
QUAD_STORIES = [
    dict(intro="The table shows the height y, in feet, of a ball x seconds after it was thrown upward.", unit="seconds"),
    dict(intro="The table shows the height y, in meters, of a water stream x meters from a fountain's nozzle.",
         unit="meters"),
]


def table_to_function(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a table of x and y with a short story; which function fits? (Desmos regression works.) Easy:
    exponential, the table starts at x = 0. Medium: exponential starting at x = 1 (the start must be worked back), or
    linear vs exponential. Hard: quadratic (a thrown ball, a fountain)."""
    if level in ("easy", "medium"):
        f = rng.choice(TABLE_STORIES)
        a, b = rng.choice([5, 10, 20, 40, 50, 100, 200]), rng.choice([2, 3, 4])
        x0 = 0 if level == "easy" else rng.choice([1, 2])
        xs = list(range(x0, x0 + 4))
        rows = [(x, a * b**x) for x in xs]
        key = f"y = {num(a)}({b})^x"
        y0, y1 = rows[0][1], rows[1][1]
        pool = [
            (f"y = {num(b)}({num(a)})^x", "this swaps the starting amount and the growth factor"),
            (f"y = {mm.lin(y1 - y0, y0 - (y1 - y0) * x0)}", "this line fits the first two rows only; the y-values are "
             "multiplied by the same number each step, not increased by the same amount"),
            (f"y = {num(a)}({b + 1})^x", f"this uses {b + 1} as the growth factor; each y-value is {b} times the one "
             "before"),
        ]
        if x0:
            pool.insert(0, (f"y = {num(y0)}({b})^x", f"this uses {num(y0)}, the y-value at x = {x0}, as the starting "
                            "amount; the start is the y-value at x = 0"))
        steps = [f"Each y-value is {b} times the one before, so the function is exponential with growth factor {b}.",
                 (f"At x = 0, y = {num(a)}, the starting amount." if not x0 else
                  f"Work back to x = 0: {num(y0)} ÷ {b}" + (f" ÷ {b}" if x0 == 2 else "") + f" = {num(a)}."),
                 f"So {key}. (Desmos: an exponential regression y₁ ~ ab^x₁ gives a = {num(a)}, b = {b}.)"]
        stem = f"{f['intro']} Which equation best models the relationship between x and y?"
    else:
        f = rng.choice(QUAD_STORIES)
        while True:
            p, A = rng.randint(1, 3), rng.choice([-16, -5, -4, -2]) if f["unit"] == "seconds" else rng.choice([-1, -2])
            q = rng.randint(20, 120) if A != -16 else 16 * rng.randint(2, 6) ** 2
            rows = [(x, A * (x - p) ** 2 + q) for x in range(0, 4)]
            if all(y >= 0 for _, y in rows):
                break
        cs = [A, -2 * A * p, A * p * p + q]
        key = f"y = {poly(cs)}"
        y0, y1 = rows[0][1], rows[1][1]
        pool = [
            (f"y = {poly([A, 2 * A * p, A * p * p + q])}", "this gives the x-term the wrong sign; its vertex is on the "
             "wrong side of the y-axis"),
            (f"y = {mm.lin(y1 - y0, y0)}", "this line fits the first two rows only; a thrown object goes up and comes "
             "back down"),
            (f"y = {poly([-A, -2 * A * p, A * p * p + q])}", "this opens upward; the heights rise and then fall"),
            (f"y = {poly([A, -2 * A * p, q])}", "this uses the greatest height as the constant term; the constant term "
             f"is the y-value at x = 0, {num(y0)}"),
        ]
        steps = [f"The y-values go up and then come back down, so the model is quadratic and opens down.",
                 f"At x = 0, y = {num(y0)}, so the constant term is {num(y0)}; the values are symmetric about x = {p}.",
                 f"So {key}. (Desmos: a quadratic regression y₁ ~ ax₁² + bx₁ + c gives a = {num(A)}, b = "
                 f"{num(cs[1])}, c = {num(cs[2])}.)"]
        stem = f"{f['intro']} Which equation best models the relationship between x and y?"

    def fits(eq):
        e = eq.split("= ", 1)[1].replace(MINUS, "-").replace(",", "").replace("²", "**2").replace("^", "**")
        e = re.sub(r"(\d)x", r"\1*x", e)
        e = re.sub(r"(\d)\(", r"\1*(", e)
        return all(eval(e, {"__builtins__": {}}, {"x": Fraction(x)}) == y for x, y in rows)  # noqa: S307

    pool = [(t, w) for t, w in pool if not fits(t)]
    seen, kept = {key}, []
    for t, w in pool:
        if t not in seen:
            seen.add(t)
            kept.append((t, w))
    item = _text_item("table_to_function", NONLIN_FN, level, stem, key, steps, kept, passage=mm.xy_table(rows))
    item.truth = {"rows": rows}
    return item


def two_letter_exp(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a function with two letters, one of them raised to the x; the graph's y-intercept is given (x = 0
    makes that power 1), and the product, quotient, or sum of the two letters is given; find one letter. Easy:
    f(x) = a(b)^x, ab = 48. Medium: f(x) = a(b)^x − 7, with a + b or a/b. Hard: f(x) = a(b)^(x + 1) + c, so the
    y-intercept gives ab, plus a/b, so a² = (ab)(a/b)."""
    A, B = rng.choice([("a", "b"), ("k", "m"), ("p", "q"), ("c", "d")])
    fn = rng.choice(["f", "g", "h"])
    if level == "easy":
        a, b = rng.randint(2, 12), rng.randint(2, 6)
        rel = rng.choice(["product", "quotient"])
        given = a * b if rel == "product" else Fraction(a, b)
        func, Y = f"{fn}(x) = {A}({B})^x", a
        clause = f"the product of {A} and {B} is {num(given)}" if rel == "product" else f"{A}/{B} = {num(given)}"
        ask = B
        ans = b
        mistakes = [(Fraction(a), f"this is {A}, from the y-intercept"), (Fraction(given), "this is the given "
                    f"{'product' if rel == 'product' else 'quotient'} itself"),
                    (Fraction(a * given) if rel == "product" else Fraction(given, a), f"this {'multiplies' if rel == 'product' else 'divides'} instead of "
                     f"{'dividing' if rel == 'product' else 'solving for ' + B}"),
                    (Fraction(a, given) if rel == "product" else a * given, "this solves for the wrong letter")]
        steps = [f"At x = 0, {B}^0 = 1, so {fn}(0) = {A}. The y-intercept is (0, {Y}), so {A} = {a}.",
                 (f"{A}{B} = {num(given)}, so {B} = {num(given)} ÷ {a} = {b}." if rel == "product" else
                  f"{A}/{B} = {num(given)}, so {B} = {a} ÷ {num(given)} = {b}.")]
    elif level == "medium":
        a, b, c = rng.randint(2, 15), rng.randint(2, 6), rng.choice(nz(-12, 12))
        rel = rng.choice(["sum", "product"])
        given = a + b if rel == "sum" else a * b
        func, Y = f"{fn}(x) = {A}({B})^x{signed(c)}", a + c
        clause = f"the sum of {A} and {B} is {given}" if rel == "sum" else f"the product of {A} and {B} is {given}"
        ask = rng.choice([A, B])
        ans = a if ask == A else b
        other = b if ask == A else a
        wrong_a = Y  # forgot the c
        mistakes = [(Fraction(other), f"this is {B if ask == A else A}, the other letter"),
                    (Fraction(wrong_a) if ask == A else (Fraction(given - wrong_a) if rel == "sum" else
                     (Fraction(given, wrong_a) if wrong_a else Fraction(given))),
                     f"this uses the y-value {Y} as {A}; at x = 0 the function is {A} {signed(c).strip()}, so {A} = "
                     f"{Y} {MINUS if c > 0 else '+'} {abs(c)}"),
                    (Fraction(a - 2 * c) if ask == A else (Fraction(given - (a - 2 * c)) if rel == "sum" else
                     Fraction(1)), f"this {'adds' if c < 0 else 'subtracts'} {abs(c)} the wrong way"),
                    (Fraction(given), f"this is the {rel} itself")]
        steps = [f"At x = 0, {B}^0 = 1, so {fn}(0) = {A}{signed(c)} = {Y}. So {A} = {a}.",
                 (f"{A} + {B} = {given}, so {B} = {b}." if rel == "sum" else f"{A}{B} = {given}, so {B} = {b}.")]
        if ask == A:
            steps[-1] = steps[-1].replace(f", so {B} = {b}.", f" (and {B} = {b}).")
    else:
        while True:
            a, b, c = rng.randint(2, 12), rng.randint(2, 6), rng.choice(nz(-10, 10))
            if a % b == 0 and a // b > 1 and a != b:
                break
        func, Y = f"{fn}(x) = {A}({B})^(x + 1){signed(c)}", a * b + c
        clause = f"{A}/{B} = {a // b}"
        ask = A
        ans = a
        mistakes = [(Fraction(b), f"this is {B}"),
                    (Fraction(Y - c), f"this is {A}{B}, the product; {A}² = ({A}{B})({A}/{B})"),
                    (Fraction(Y), f"this treats the y-intercept as {A}; at x = 0, {B}^(0 + 1) = {B}, not 1"),
                    (Fraction(a // b), f"this is {A}/{B}")]
        steps = [f"At x = 0: {fn}(0) = {A}({B})^1{signed(c)} = {Y}, so {A}{B} = {a * b}.",
                 f"Multiply: ({A}{B})({A}/{B}) = {A}² = {a * b} × {a // b} = {a * a}, so {A} = {a} (positive, since the "
                 f"other equations give a positive {B}).",
                 f"Check: {B} = {a} ÷ {a // b} = {b}."]
    stem = (f"The function {fn} is defined by {func}, where {A} and {B} are positive constants. The graph of y = "
            f"{fn}(x) in the xy-plane has a y-intercept at (0, {num(Y)}), and {clause}. What is the value of {ask}?")
    mistakes = [(v, w) for v, w in mistakes if v != ans and v > 0]
    item = _item("two_letter_exp", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True)
    item.truth = {"a": a, "b": b}
    return item


def extreme_x_domain(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: for what value of x does f(x) reach its maximum (or minimum)? Sometimes x is limited ('for
    4 ≤ x ≤ 10'). Easy: vertex form. Medium: standard or factored form. Hard: a limited domain where the vertex is
    outside the interval (so the answer is an endpoint), or the maximum of an upward parabola on an interval (the
    farther endpoint)."""
    fn = rng.choice(["f", "g", "h", "p"])
    while True:
        a, h, k = rng.choice(nz(-4, 4)), rng.choice(nz(-9, 9)), rng.choice(nz(-20, 20))
        if abs(h) != abs(k):
            break
    word = "minimum" if a > 0 else "maximum"
    domain = ""
    if level == "easy":
        shown = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        ans = h
        mistakes = [(Fraction(-h), f"this misses the sign flip: {factor(1, -h)} is 0 at x = {num(h)}"),
                    (Fraction(k), f"this is the {word} value itself; the question asks for x"),
                    (Fraction(-k), "this is the value with the wrong sign"), (Fraction(a), "this is the leading number")]
        steps = [f"{factor(1, -h)}² is 0 at x = {num(h)}, where {fn}(x) reaches its {word}."]
    elif level == "medium":
        if rng.random() < 0.5:
            shown = poly([a, -2 * a * h, a * h * h + k])
            mistakes = [(Fraction(-h), f"this forgets the minus sign in {MINUS}b/(2a)"),
                        (Fraction(2 * h), "this divides by a instead of 2a"),
                        (Fraction(k), f"this is the {word} value, not x"),
                        (Fraction(a * h * h + k), f"this is {fn}(0)")]
            steps = [f"The vertex is at x = {MINUS}b/(2a) = {num(2 * a * h)}/(2 · {par(a)}) = {num(h)}."]
        else:
            d = rng.randint(1, 6)
            shown = f"{lead(a)}{factor(1, -(h - d))}{factor(1, -(h + d))}"
            mistakes = [(Fraction(-h), "this halfway point has the wrong sign"),
                        (Fraction(h - d), "this is a zero of the function, not the vertex"),
                        (Fraction(h + d), "this is a zero of the function, not the vertex"),
                        (Fraction(-a * d * d), f"this is the {word} value, not x")]
            steps = [f"The zeros are x = {num(h - d)} and x = {num(h + d)}; the vertex is halfway: x = {num(h)}."]
        ans = h
    else:
        shown = f"{lead(a)}{factor(1, -h)}²{signed(k)}"
        far_case = rng.random() < 0.4
        if far_case:  # the opposite extreme of the parabola's natural one: the farther endpoint
            L = h - rng.randint(1, 4)
            R = h + rng.randint(1, 5)
            if R - h == h - L:
                R += 1
            ans = R if R - h > h - L else L
            near = L if ans == R else R
            word = "maximum" if a > 0 else "minimum"
            mistakes = [(Fraction(h), f"this is the vertex, where {fn} reaches its {'minimum' if a > 0 else 'maximum'}, "
                         f"the opposite of what is asked"),
                        (Fraction(near), "this endpoint is closer to the vertex, so its value is less extreme"),
                        (Fraction(a * (ans - h) ** 2 + k), f"this is the {word} value, not x")]
            steps = [f"{fn} opens {'up' if a > 0 else 'down'}, so its vertex x = {num(h)} gives the "
                     f"{'minimum' if a > 0 else 'maximum'}, not the {word}.",
                     f"On {num(L)} ≤ x ≤ {num(R)}, the {word} is at the endpoint farther from {num(h)}: x = {num(ans)}."]
        else:
            if rng.random() < 0.5:
                L = h + rng.randint(1, 4)
                R = L + rng.randint(3, 8)
                ans = L
            else:
                R = h - rng.randint(1, 4)
                L = R - rng.randint(3, 8)
                ans = R
            other = R if ans == L else L
            mistakes = [(Fraction(h), f"this is the vertex, but x = {num(h)} is outside the allowed values"),
                        (Fraction(other), "this endpoint is farther from the vertex"),
                        (Fraction(a * (ans - h) ** 2 + k), f"this is the {word} value, not x")]
            steps = [f"The vertex is at x = {num(h)}, which is outside {num(L)} ≤ x ≤ {num(R)}.",
                     f"Moving toward the vertex makes {fn}(x) more {'small' if a > 0 else 'large'}, so the {word} on the "
                     f"interval is at the endpoint nearest the vertex: x = {num(ans)}."]
        domain = f" for {num(L)} ≤ x ≤ {num(R)}"
    stem = f"The function {fn} is defined by {fn}(x) = {shown}{domain}. For what value of x does {fn}(x) reach its {word}?"
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("extreme_x_domain", NONLIN_FN, level, fmt, stem, Fraction(ans), steps, mistakes, positive_only=False)
    item.truth = {"shown": shown, "domain": domain, "word": word}
    return item


def graph_to_table(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a graph is shown; the choices are tables of x and y; which table matches the graph? Every wrong table
    is a near miss (one row wrong): a sign flipped, the graph moved the wrong way, x and y swapped. Easy: a parabola
    with a = ±1. Medium: an exponential. Hard: a parabola with a different shape (a = ±2, shifted)."""
    if level == "medium":
        a, b = rng.choice([1, 2, 3, 4]), 2
        if rng.random() < 0.5:
            def fx(x):
                return a * Fraction(b) ** x
            xs = [-1, 0, 1, 2] if a % 2 == 0 else [0, 1, 2]
            name = f"y = {a if a > 1 else ''}(2)^x"
        else:
            def fx(x):
                return a * Fraction(1, 2) ** x
            xs = [-2, -1, 0, 1] if a % 2 == 0 else [-2, -1, 0]
            name = f"y = {a if a > 1 else ''}(1/2)^x"
        y_hi = 8
    else:
        a = rng.choice([1, -1]) if level == "easy" else rng.choice([2, -2])
        h, k = rng.choice(nz(-3, 3)), rng.choice(nz(-4, 4))

        def fx(x):
            return a * Fraction(x - h) ** 2 + k
        xs = [h - 1, h, h + 1]
        name = f"y = {lead(a)}{factor(1, -h)}²{signed(k)}"
        y_hi = 8
    rows = [(Fraction(x), fx(x)) for x in xs]
    rows = [(x, y) for x, y in rows if abs(y) <= y_hi]
    key = mm.xy_table(rows)
    i = rng.randrange(len(rows))
    flip = [(x, -y if j == i else y) for j, (x, y) in enumerate(rows)]
    mirror = [(-x, y) for x, y in rows]
    swap = [(y, x) if j == i else (x, y) for j, (x, y) in enumerate(rows)]
    off = [(x, y + 1 if j == i else y) for j, (x, y) in enumerate(rows)]
    pool = [(mm.xy_table(flip), f"one row has the wrong sign: at x = {num(rows[i][0])}, y = {num(rows[i][1])}"),
            (mm.xy_table(mirror), "these points are on the mirror image of the graph across the y-axis"),
            (mm.xy_table(swap), f"one row swaps x and y; at x = {num(rows[i][0])} the graph is at y = "
             f"{num(rows[i][1])}"),
            (mm.xy_table(off), f"one row is off by 1: at x = {num(rows[i][0])}, y = {num(rows[i][1])}")]
    pool = [(t, w) for t, w in pool if t != key and not all(fx(x) == y for x, y in
                                                             ([tuple(Fraction(v.replace(MINUS, "-").replace(",", "")) for v in r.strip("|").split("|")) for r in t.splitlines()[2:]]))]
    seen, kept = {key}, []
    for t, w in pool:
        if t not in seen:
            seen.add(t)
            kept.append((t, w))
    if len(kept) < 3:
        return graph_to_table(rng, level, fmt)
    fig = mm.graph_svg("x", "y", 1, 8, 1, 8, x_lo=8, y_lo=8, plane=True, curves=[lambda x: float(fx(Fraction(x)))])
    stem = "The graph of y = f(x) is shown. Which table gives three values of x and their corresponding values of f(x)?" \
        if len(rows) == 3 else (f"The graph of y = f(x) is shown. Which table gives {['two', 'three', 'four'][len(rows) - 2]} values of x and their "
                                "corresponding values of f(x)?")
    steps = [f"Read points where the graph crosses grid intersections: " + ", ".join(point(x, y) for x, y in rows) + ".",
             f"(The graph is {name}.) Only one table has every row on the graph."]
    item = _text_item("graph_to_table", NONLIN_FN, level, stem, key, steps, kept, figure=fig)
    item.truth = {"rows": rows}
    return item


MONTHLY = [
    dict(setup="{name} opens a savings account with {P}. The balance increases by {r}% each month.",
         y="the balance", money=True),
    dict(setup="A gym has {P} members. The number of members increases by {r}% each month.", y="the number of members",
         money=False),
    dict(setup="A new app has {P} subscribers. The number of subscribers increases by {r}% each month.",
         y="the number of subscribers", money=False),
    dict(setup="A small business makes {P} in sales in its first month. Its monthly sales increase by {r}% each month.",
         y="the monthly sales", money=True),
]


def monthly_growth(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: exponential growth month to month in a word problem; after some months, how much was the increase
    (subtract the start), or what is the amount at the end, or which function gives it. Easy: the amount after 2 or 3
    months. Medium: the total increase. Hard: which expression gives the increase after t months."""
    f = rng.choice(MONTHLY)
    r = rng.choice([10, 20, 25, 50]) if level != "hard" else rng.choice([2, 3, 4, 5, 6, 8])
    b = 1 + Fraction(r, 100)
    n = rng.choice([2, 3])
    P = b.denominator**n * rng.choice([10, 20, 25, 40, 50, 100]) if level != "hard" else rng.choice([800, 1200, 2500, 5000])
    setup = f["setup"].format(name=rng.choice(NAMES), P=_amount(P, f["money"]), r=r)
    if level == "hard":
        stem = f"{setup} Which expression gives the total increase in {f['y']} after t months?"
        key = f"{num(P)}({mm.dec(b)})^t {MINUS} {num(P)}"
        pool = [(f"{num(P)}({mm.dec(b)})^t", f"this is {f['y']} after t months, not the increase; subtract the starting "
                 f"{num(P)}"),
                (f"{mm.dec(Fraction(r, 100))}({num(P)})t", f"this adds {r}% of the starting amount each month; the "
                 "increase compounds"),
                (f"{num(P)}({mm.dec(Fraction(r, 100))})^t", f"this uses {mm.dec(Fraction(r, 100))} as the base; the base "
                 f"is 1 + {mm.dec(Fraction(r, 100))}"),
                (f"{num(P)}({mm.dec(b)})^t {MINUS} 1", f"this subtracts 1 instead of the starting {num(P)}")]
        steps = [f"After t months the amount is {num(P)}({mm.dec(b)})^t.",
                 f"The increase is the amount minus the start: {key}."]
        item = _text_item("monthly_growth", NONLIN_FN, level, stem, key, steps, pool)
        item.truth = {"P": P, "b": b}
        return item
    end = P * b**n
    if level == "easy":
        stem = f"{setup} What will {f['y']} be after {n} months?"
        ans = end
        mistakes = [(P * (1 + Fraction(r * n, 100)), f"this adds {r}% of the starting amount {n} times; each month's "
                     "increase is figured on the new amount"),
                    (end - P, "this is only the increase, not the total"),
                    (P * b ** (n + 1), f"this multiplies by {mm.dec(b)} {n + 1} times"),
                    (P * b ** (n - 1), f"this multiplies by {mm.dec(b)} only {n - 1} time{'s' if n > 2 else ''}")]
    else:
        stem = f"{setup} By how much will {f['y']} have increased after {n} months?"
        ans = end - P
        mistakes = [(end, f"this is {f['y']} after {n} months; subtract the starting amount to get the increase"),
                    (P * Fraction(r * n, 100), f"this adds {r}% of the starting amount {n} times; the increase "
                     "compounds"),
                    (P * Fraction(r, 100), "this is only the first month's increase"),
                    (P * b ** (n - 1) * Fraction(r, 100), "this is only the last month's increase")]
    steps = [f"Each month the amount is multiplied by 1 + {mm.dec(Fraction(r, 100))} = {mm.dec(b)}.",
             f"After {n} months: {_amount(P, f['money'])}({mm.dec(b)})^{n} = {mm.dec(end)}."]
    if level == "medium":
        steps.append(f"The increase is {mm.dec(end)} {MINUS} {num(P)} = {mm.dec(ans)}.")
    mistakes = [(v, w) for v, w in mistakes if v != ans and v > 0 and mm.terminating(v)]
    item = _item("monthly_growth", NONLIN_FN, level, fmt, stem, ans, steps, mistakes, fractions_ok=True, decimals=True,
                 spr_decimal=True)
    item.truth = {"P": P, "b": b, "n": n}
    return item


def shift_through_point(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a function is shifted up, down, left, or right, and the new graph passes through a given point; use
    that to solve for the unknown shift. Easy: f(x) = x² − 3 moved k units up, through (2, 9). Medium: moved 3 units
    right and k units up. Hard: f(x) = 3(2)^x moved h units left through (1, 48), so 2^(1 + h) = 16."""
    fn, gn = "f", "g"
    if level in ("easy", "medium"):
        A, c = rng.choice([1, 1, 2, -1]), rng.choice(nz(-9, 9))
        base = f"{lead(A)}x²{signed(c)}"

        def f(x):
            return A * x * x + c

        dx = 0 if level == "easy" else rng.choice(nz(-4, 4))
        k = rng.randint(2, 15)
        x0 = rng.choice(nz(-4, 5))
        y0 = f(x0 - dx) + k
        L = rng.choice(["k", "c", "m"]) if c else "k"
        L = "k" if L == "c" else L
        moved = (f"{abs(dx)} units {'right' if dx > 0 else 'left'} and {L} units up" if dx else f"{L} units up")
        stem = (f"The function {fn} is defined by {fn}(x) = {base}. The graph of y = {gn}(x) is the graph of y = {fn}(x) "
                f"translated {moved}, where {L} is a constant. If the graph of y = {gn}(x) passes through the point "
                f"{point(x0, y0)}, what is the value of {L}?")
        ans = k
        mistakes = [(Fraction(y0 - f(x0 + dx)) if dx else Fraction(y0), "this moves the graph the wrong way sideways: "
                     f"{'right' if dx > 0 else 'left'} means {gn}(x) = {fn}(x {MINUS if dx > 0 else '+'} {abs(dx)})"
                     if dx else f"this is the y-value of the point; {L} is how far the graph moved"),
                    (Fraction(f(x0 - dx) - y0), "this has the wrong sign: subtract the original value from the new one"),
                    (Fraction(y0 - f(x0)), f"this leaves out the sideways move") if dx else
                    (Fraction(y0 - x0 * x0), f"this leaves out the {num(c)} (and the {num(A)})" if A != 1 else
                     f"this leaves out the {num(c)}"),
                    (Fraction(f(x0 - dx)), f"this is the value of {fn} before the move")]
        inner = f"x {MINUS if dx > 0 else '+'} {abs(dx)}" if dx else "x"
        steps = [f"{gn}(x) = {fn}({inner}) + {L}.",
                 f"Put in the point: {num(y0)} = {fn}({num(x0 - dx)}) + {L} = {num(f(x0 - dx))} + {L}.",
                 f"So {L} = {num(y0)} {MINUS} {par(f(x0 - dx))} = {num(k)}."]
    else:
        a, b = rng.choice([1, 2, 3, 5]), rng.choice([2, 3])
        h = rng.randint(1, 4)
        x0 = rng.randint(0, 2)
        y0 = a * b ** (x0 + h)
        L = rng.choice(["h", "k"])
        stem = (f"The function {fn} is defined by {fn}(x) = {a if a > 1 else ''}({b})^x. The graph of y = {gn}(x) is the "
                f"graph of y = {fn}(x) translated {L} units to the left, where {L} is a positive constant. If the graph "
                f"of y = {gn}(x) passes through the point {point(x0, y0)}, what is the value of {L}?")
        ans = h
        mistakes = [(Fraction(h + 2 * x0) if x0 else Fraction(h + 1), "this moves the graph right instead of left"
                     if x0 else f"this counts the power of {b} instead of the shift"),
                    (Fraction(y0, a) if Fraction(y0, a) != h else Fraction(y0), f"this is {b}^(x + {L}) itself, not the "
                     "exponent"),
                    (Fraction(x0 + h), f"this is the whole exponent, x + {L}, not {L}"),
                    (Fraction(h * b), "this multiplies instead of counting powers")]
        steps = [f"Left {L} units: {gn}(x) = {fn}(x + {L}) = {a if a > 1 else ''}({b})^(x + {L}).",
                 f"Put in the point: {num(y0)} = {a if a > 1 else ''}({b})^({x0} + {L}), so ({b})^({x0} + {L}) = "
                 f"{num(y0 // a)} = {b}^{x0 + h}.",
                 f"So {x0} + {L} = {x0 + h}, and {L} = {h}."]
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("shift_through_point", NONLIN_FN, level, fmt, stem, Fraction(ans), steps, mistakes,
                 positive_only=False)
    item.truth = {}
    return item


# ============================================================================= Nonlinear equations (Sebastian, Dec 2)


def _disc_word(D) -> str:
    return "two real solutions" if D > 0 else "exactly one real solution" if D == 0 else "no real solutions"


def quad_no_solution_letter(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a quadratic with a letter for the constant or the x-coefficient; the letter is a positive integer and
    the equation has no real solution; what is the least (or greatest) possible value? Easy: x² − 8x + c = 0, least c.
    Medium: x² + kx + 10 = 0, greatest k. Hard: kx² − 6x + 2 = 0 (the letter in front), least k."""
    if level == "easy":
        m = rng.randint(2, 9)
        b = rng.choice([2 * m, -2 * m])
        eq = f"x²{' + ' if b > 0 else f' {MINUS} '}{abs(b)}x + c = 0"
        L, ans = "c", m * m + 1
        stem = (f"In the given equation, c is a positive integer. The equation has no real solution. What is the least "
                "possible value of c?")
        mistakes = [(Fraction(m * m), f"this gives b² {MINUS} 4ac = 0, exactly one solution; c must be greater than "
                     f"{m * m}"),
                    (Fraction(m * m - 1), "this makes b² − 4ac positive, so there are two solutions"),
                    (Fraction(b * b + 1), "this forgets the 4 in 4ac"),
                    (Fraction(abs(b) + 1), "this uses b instead of b²")]
        steps = [f"No real solution means b² {MINUS} 4ac < 0: ({num(b)})² {MINUS} 4(1)(c) < 0.",
                 f"{b * b} < 4c, so c > {m * m}. The least integer greater than {m * m} is {ans}."]
    elif level == "medium":
        c = rng.choice([v for v in range(3, 40) if math.isqrt(4 * v) ** 2 != 4 * v] + [4, 9, 16, 25])
        L = "k"
        bound = math.isqrt(4 * c)
        ans = bound if bound * bound < 4 * c else bound - 1
        eq = f"x² + kx + {c} = 0"
        stem = ("In the given equation, k is a positive integer. The equation has no real solution. What is the greatest "
                "possible value of k?")
        mistakes = [(Fraction(ans + 1), f"with k = {ans + 1}, k² = {(ans + 1) ** 2} is not less than {4 * c}, so there "
                     "is at least one solution"),
                    (Fraction(4 * c), f"this is 4ac; k² must be less than {4 * c}, so k is less than its square root"),
                    (Fraction(c), f"this is the constant term"),
                    (Fraction(math.isqrt(c)), f"this forgets the 4 in 4ac")]
        steps = [f"No real solution means k² {MINUS} 4(1)({c}) < 0, so k² < {4 * c}.",
                 f"The greatest positive integer whose square is less than {4 * c} is {ans} ({ans}² = {ans * ans})."]
    else:
        b, c = rng.choice([4, 6, 8, 10]), rng.choice([2, 3, 5, 7])
        sgn = rng.choice([1, -1])
        L = "k"
        q = Fraction(b * b, 4 * c)  # k must be greater than this
        ans = math.floor(q) + 1
        eq = f"kx²{' + ' if sgn > 0 else f' {MINUS} '}{b}x + {c} = 0"
        stem = ("In the given equation, k is an integer. The equation has no real solution. What is the least possible "
                "value of k?")
        mistakes = [(Fraction(math.floor(q)) if math.floor(q) != ans else Fraction(ans - 1),
                     f"this is not greater than {num(q)}, so the equation has real solutions"),
                    (Fraction(b * b, c), "this forgets the 4 in 4ac"),
                    (Fraction(b * b), "this is b², not the bound for k"),
                    (Fraction(math.floor(Fraction(b * b, 2 * c))) + 1, "this uses 2c instead of 4c")]
        steps = [f"No real solution means b² {MINUS} 4ac < 0: {b * b} {MINUS} 4(k)({c}) < 0.",
                 f"{b * b} < {4 * c}k, so k > {num(q)}. The least integer greater than {num(q)} is {ans}."]
    mistakes = [(v, w) for v, w in mistakes if v != ans and v > 0]
    item = _item("quad_no_solution_letter", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq)
    item.truth = {"eq": eq, "L": L}
    return item


def solve_in_terms(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a complicated equation with letters on both sides; express one variable in terms of the other.
    Easy: 3(x + 2n) = 5x − 4n. Medium: fractions, (x + 4n)/3 = (2x − n)/5. Hard: a quadratic, x² − 5nx + 6n² = 0 with
    x > 2n and n > 0, so x = 3n."""
    n = rng.choice(["n", "k", "a", "t"])
    if level == "easy":
        while True:
            a, b, c, d = rng.randint(2, 5), rng.choice(nz(-6, 6)), rng.randint(2, 9), rng.choice(nz(-9, 9))
            if c != a and (a * b - d) % (c - a) == 0 and (a * b - d) // (c - a) not in (0, 1, -1):
                break
        k = (a * b - d) // (c - a)  # a(x + bn) = cx + dn  ->  (c − a)x = (ab − d)n
        eq = f"{a}(x{signed(b)}{n}) = {c}x{signed(d)}{n}"
        alt = [((a * b + d), (c - a)), ((a * b - d), (c + a)), (-(a * b - d), (c - a)), ((b - d), (c - a))]
        steps = [f"Distribute: {a}x{signed(a * b)}{n} = {c}x{signed(d)}{n}.",
                 f"Collect x on one side and {n} on the other: {num(a * b - d)}{n} = {c - a}x.",
                 f"So x = {mono(k, 1, n) if k not in (1, -1) else (n if k == 1 else MINUS + n)}."]
        whys = ["this adds the " + n + "-terms instead of subtracting", "this adds the x-terms instead of subtracting",
                "this has the wrong sign", f"this forgets to multiply {num(b)}{n} by {a}"]
    elif level == "medium":
        while True:
            p, q, r, s_, t = rng.choice(nz(-6, 6)), rng.choice([2, 3, 4]), rng.randint(2, 4), rng.choice(nz(-6, 6)), rng.choice([3, 5, 7])
            den = q * r - t
            num_ = q * s_ + t * p  # t(x + pn) = q(rx − sn)  ->  (qr − t)x = (qs + tp)n
            if den and num_ % den == 0 and num_ // den not in (0, 1, -1) and q != t:
                break
        k = num_ // den
        eq = f"(x{signed(p)}{n})/{q} = ({r}x{signed(-s_)}{n})/{t}"
        alt = [(q * s_ - t * p, den), (num_, q * r + t), (-num_, den), (s_ + p, r - 1)]
        steps = [f"Cross multiply: {t}(x{signed(p)}{n}) = {q}({r}x{signed(-s_)}{n}).",
                 f"{t}x{signed(t * p)}{n} = {q * r}x{signed(-q * s_)}{n}, so {num(num_)}{n} = {num(den)}x.",
                 f"So x = {mono(k, 1, n)}."]
        whys = ["this gets the sign of one " + n + "-term wrong when moving it", "this adds the x-terms instead of "
                "subtracting", "this has the wrong sign", "this forgets to cross multiply (ignores the denominators)"]
    else:
        while True:
            r1, r2 = rng.sample(range(1, 7), 2)
            if r1 < r2:
                break
        eq = f"x² {MINUS} {r1 + r2}{n}x + {r1 * r2}{n}² = 0".replace(f" 1{n}", f" {n}")
        k = r2
        alt = [(r1, 1), (-r2, 1), (r1 * r2, 1), (r1 + r2, 1)]
        steps = [f"Factor: (x {MINUS} {mono(r1, 1, n)})(x {MINUS} {r2}{n}) = 0, so x = {mono(r1, 1, n)} or x = {r2}{n}.",
                 f"x > {mono(r1, 1, n)} (and {n} > 0) rules out {mono(r1, 1, n)}, so x = {r2}{n}."]
        whys = [f"this solution is not greater than {mono(r1, 1, n)}", "this has the wrong sign", "this is the constant's "
                "coefficient, the product of the solutions", "this is the sum of the solutions"]
    key = f"x = {mono(k, 1, n)}"
    pool = []
    for (u, v), w in zip(alt, whys, strict=True):
        if v and Fraction(u, v) != k and Fraction(u, v).denominator == 1 and u:
            pool.append((f"x = {mono(Fraction(u, v), 1, n)}", w))
    if level == "hard":
        cond = f", where x > {mono(r1, 1, n)} and {n} > 0"
    else:
        cond = f", where {n} is a constant"
    stem = f"The given equation relates the variables x and {n}{cond}. Which equation correctly expresses x in terms of {n}?"
    seen, kept = {key}, []
    for t_, w in pool:
        if t_ not in seen and "x = 0" not in t_:
            seen.add(t_)
            kept.append((t_, w))
    if len(kept) < 3:
        return solve_in_terms(rng, level, fmt)
    item = _text_item("solve_in_terms", NONLIN_EQ, level, stem, key, steps, kept, passage=eq)
    item.truth = {"eq": eq, "n": n, "k": k}
    return item


def quad_expression_value(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: if this quadratic equals 0, what is the value of x² + 5 (or another expression)? Find what the
    question asks for, often without solving for x. Easy: x² − 16 = 0; what is x² + 5? Medium: 2x² + 3x − 7 = 0; what
    is 6x² + 9x + 4? Hard: (x − 3)² = 25 with x < 0; what is x² + 4x?"""
    if level == "easy":
        k, m = rng.choice([4, 9, 16, 25, 36, 49, 64]), rng.choice(nz(-9, 12))
        eq = f"x² {MINUS} {k} = 0"
        target = f"x²{signed(m)}"
        ans = k + m
        mistakes = [(Fraction(math.isqrt(k) + m), f"this uses x = {math.isqrt(k)} instead of x² = {k}"),
                    (Fraction(-k + m), f"this uses x² = {MINUS}{k}"), (Fraction(k), "this is x², not the expression"),
                    (Fraction(math.isqrt(k)), "this is x")]
        steps = [f"x² {MINUS} {k} = 0 means x² = {k}.", f"So {target} = {k}{signed(m)} = {ans}."]
    elif level == "medium":
        while True:
            a, b, c = rng.randint(2, 5), rng.choice(nz(-9, 9)), rng.choice(nz(-12, 12))
            if b * b - 4 * a * c >= 0:
                break
        k, m = rng.randint(2, 4), rng.choice(nz(-9, 9))
        eq = f"{poly([a, b, c])} = 0"
        target = poly([k * a, k * b, m])
        ans = -k * c + m
        mistakes = [(Fraction(-c + m), f"this forgets that the expression is {k} times {poly([a, b, 0])}"),
                    (Fraction(-k * c), f"this leaves out the {num(m)}"),
                    (Fraction(k * c + m), f"this uses {poly([a, b, 0])} = {num(c)}; moving {num(c)} across changes its "
                     "sign"),
                    (Fraction(-c), f"this is the value of {poly([a, b, 0])}")]
        steps = [f"From the equation, {poly([a, b, 0])} = {num(-c)}.",
                 f"{target} = {k}({poly([a, b, 0])}){signed(m)} = {k}({num(-c)}){signed(m)} = {num(ans)}."]
    else:
        while True:
            p, r = rng.choice(nz(-6, 6)), rng.randint(2, 8)
            neg = rng.random() < 0.5
            x = (p - r) if neg else (p + r)
            other = (p + r) if neg else (p - r)
            if (x < 0) == neg and (other < 0) != neg and x and other:
                break
        m = rng.choice(nz(-6, 6))
        eq = f"{factor(1, -p)}² = {r * r}"
        target = poly([1, m, 0])
        ans = x * x + m * x
        stem_cond = "x < 0" if neg else "x > 0"
        mistakes = [(Fraction(other * other + m * other), f"this uses the other solution, x = {num(other)}, which "
                     f"doesn't satisfy {stem_cond}"),
                    (Fraction(x), "this is x, not the expression"),
                    (Fraction(r * r), f"this is {factor(1, -p)}², not the expression"),
                    (Fraction(x * x - m * x), f"this uses the wrong sign on {mono(m, 1)}")]
        steps = [f"Take square roots: x {MINUS if p > 0 else '+'} {abs(p)} = ±{r}, so x = {num(p + r)} or x = "
                 f"{num(p - r)}.", f"Since {stem_cond}, x = {num(x)}.",
                 f"{target} = ({num(x)})²{signed(m)}({num(x)}) = {num(ans)}."]
    if level == "hard":
        stem = f"If {stem_cond}, what is the value of {target} for the solution to the given equation?"
    else:
        stem = f"If x is a solution to the given equation, what is the value of {target}?"
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("quad_expression_value", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq,
                 positive_only=False)
    item.truth = {"eq": eq, "target": target}
    return item


def _root_text(p: int, D: int, den: int, sign: int) -> str:
    """One root (p + √D)/den or (p − √D)/den, simplified: _root_text(−6, 20, 2, 1) -> '−3 + √5'."""
    s_, d = surd(D)
    g = math.gcd(math.gcd(abs(p), s_), abs(den))
    p, s_, den = p // g, s_ // g, den // g
    rad = (str(s_) if s_ != 1 else "") + f"√{d}"
    top = (f"{num(p)} {'+' if sign > 0 else MINUS} {rad}" if p else (rad if sign > 0 else MINUS + rad))
    return top if den == 1 else f"({top})/{den}"


def quad_formula_root(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: what is the greatest (or least) solution to the given equation, built so the quadratic formula is
    needed (irrational answers). Easy: x² + 6x + 4 = 0 (even b: −3 ± √5). Medium: x² − 5x + 3 = 0 (odd b). Hard: a ≠ 1
    and terms on both sides, 3x² + 2x = x² + 7."""
    while True:
        if level == "easy":
            a, b, c = 1, 2 * rng.choice(nz(-6, 6)), rng.choice(nz(-12, 12))
        elif level == "medium":
            a, b, c = 1, rng.choice([v for v in nz(-9, 9) if v % 2]), rng.choice(nz(-12, 12))
        else:
            a, b, c = rng.randint(2, 4), rng.choice(nz(-8, 8)), rng.choice(nz(-9, 9))
        D = b * b - 4 * a * c
        if D > 0 and math.isqrt(D) ** 2 != D:
            break
    want = rng.choice(["greatest", "least"])
    sign = 1 if want == "greatest" else -1
    key = _root_text(-b, D, 2 * a, sign)
    pool = [(_root_text(-b, D, 2 * a, -sign), f"this is the {'least' if sign > 0 else 'greatest'} solution"),
            (_root_text(b, D, 2 * a, sign), "this uses b instead of −b")]
    D2 = b * b - a * c
    if D2 > 0 and math.isqrt(D2) ** 2 != D2:
        pool.append((_root_text(-b, D2, 2 * a, sign), "this forgets the 4 in b² − 4ac"))
    pool.append((_root_text(-b, D, 2 if a > 1 else 1, sign), f"this divides by {2 if a > 1 else 1} instead of 2a = "
                 f"{2 * a}"))
    if level == "hard":  # shown with terms on both sides
        e, f_ = rng.randint(1, 3), rng.choice(nz(-6, 6))
        eq = f"{poly([a + e, b, 0])} = {poly([e, 0, -c + f_ * 0])}".replace(" + 0", "")
        eq = f"{poly([a + e, b])}x".replace("xx", "x") if False else f"{poly([a + e, b, 0])} = {poly([e, 0, -c])}"
        steps0 = [f"Move everything to one side: {poly([a, b, c])} = 0."]
    else:
        eq = f"{poly([a, b, c])} = 0"
        steps0 = []
    stem = f"What is the {want} solution to the given equation?"
    s_, d = surd(D)
    steps = steps0 + [
        f"a = {a}, b = {num(b)}, c = {num(c)}; b² {MINUS} 4ac = {D}, not a perfect square, so use the formula.",
        f"x = ({num(-b)} ± √{D})/{2 * a}" + (f"; √{D} = {s_}√{d}" if s_ > 1 else "") + ", simplified: "
        f"{_root_text(-b, D, 2 * a, 1)} or {_root_text(-b, D, 2 * a, -1)}.",
        f"The {want} one uses the {'+' if sign > 0 else MINUS} sign: {key}."]
    seen, kept = {key}, []
    for t_, w in pool:
        if t_ not in seen:
            seen.add(t_)
            kept.append((t_, w))
    if len(kept) < 3:
        return quad_formula_root(rng, level, fmt)
    item = _text_item("quad_formula_root", NONLIN_EQ, level, stem, key, steps, kept, passage=eq)
    item.truth = {"cs": [a, b, c], "want": want}
    return item


def curve_intersection(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: two functions; what is the x- or y-coordinate of a point where their graphs intersect? Easy: a
    parabola and a line meeting at whole-number points, the greater (or lesser) x-coordinate. Medium: the y-coordinate
    of one intersection point (x is the trap). Hard: the intersection needs the quadratic formula."""
    fn, gn = "f", "g"
    if level in ("easy", "medium"):
        while True:
            r1, r2 = rng.sample(range(-6, 8), 2)
            m, d = rng.choice(nz(-4, 4)), rng.choice(nz(-9, 9))
            # f(x) − g(x) = (x − r1)(x − r2) with f = x² + bx + c
            b, c = -(r1 + r2) + m, r1 * r2 + d
            if r1 != r2 and b and c:
                break
        f_txt, g_txt = poly([1, b, c]), mm.lin(m, d)
        hi, lo = max(r1, r2), min(r1, r2)
        want = rng.choice(["greater", "lesser"])
        xv = hi if want == "greater" else lo
        if level == "easy":
            stem = (f"The functions {fn} and {gn} are defined by {fn}(x) = {f_txt} and {gn}(x) = {g_txt}. The graphs of "
                    f"y = {fn}(x) and y = {gn}(x) intersect at two points. What is the {want} of the x-coordinates of "
                    "these points?")
            ans = xv
            other = lo if xv == hi else hi
            mistakes = [(Fraction(other), f"this is the {'lesser' if want == 'greater' else 'greater'} x-coordinate"),
                        (Fraction(m * xv + d), "this is the y-coordinate of that point"),
                        (Fraction(-xv), "this has the wrong sign"),
                        (Fraction(-other), "this reads the other factor's number with the wrong sign")]
        else:
            stem = (f"The functions {fn} and {gn} are defined by {fn}(x) = {f_txt} and {gn}(x) = {g_txt}. The graphs of "
                    f"y = {fn}(x) and y = {gn}(x) intersect at two points. What is the y-coordinate of the intersection "
                    f"point with the {want} x-coordinate?")
            ans = m * xv + d
            other = lo if xv == hi else hi
            mistakes = [(Fraction(xv), "this is the x-coordinate of the point; the question asks for y"),
                        (Fraction(m * other + d), f"this is the y-coordinate of the other point"),
                        (Fraction(xv * xv + c), f"this leaves out the {mono(b, 1)} when finding f(x)"),
                        (Fraction(-ans), "this has the wrong sign")]
        steps = [f"Set them equal: {f_txt} = {g_txt}, so {poly([1, b - m, c - d])} = 0.",
                 f"Factor: {factor(1, -r1)}{factor(1, -r2)} = 0, so x = {num(r1)} or x = {num(r2)}."]
        if level == "medium":
            steps.append(f"At x = {num(xv)}: y = {gn}({num(xv)}) = {num(ans)}.")
        else:
            steps.append(f"The {want} x-coordinate is {num(xv)}.")
        mistakes = [(v, w) for v, w in mistakes if v != ans]
        item = _item("curve_intersection", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, positive_only=False)
        item.truth = {"f": f_txt, "g": g_txt}
        return item
    while True:
        b, c = rng.choice(nz(-8, 8)), rng.choice(nz(-9, 9))
        m, d = rng.choice(nz(-4, 4)), rng.choice(nz(-9, 9))
        B, C = b - m, c - d
        D = B * B - 4 * C
        if D > 0 and math.isqrt(D) ** 2 != D and B:
            break
    f_txt, g_txt = poly([1, b, c]), mm.lin(m, d)
    want = rng.choice(["greater", "lesser"])
    sign = 1 if want == "greater" else -1
    key = _root_text(-B, D, 2, sign)
    pool = [(_root_text(-B, D, 2, -sign), f"this is the {'lesser' if sign > 0 else 'greater'} x-coordinate"),
            (_root_text(B, D, 2, sign), "this uses b instead of −b"),
            (_root_text(-b, b * b - 4 * c, 2, sign) if b * b - 4 * c > 0 and math.isqrt(b * b - 4 * c) ** 2 != b * b - 4 * c
             else _root_text(-B, D, 1, sign), "this solves f(x) = 0, not f(x) = g(x)" if b * b - 4 * c > 0 and
             math.isqrt(b * b - 4 * c) ** 2 != b * b - 4 * c else "this forgets to divide by 2a = 2")]
    stem = (f"The functions {fn} and {gn} are defined by {fn}(x) = {f_txt} and {gn}(x) = {g_txt}. The graphs of y = "
            f"{fn}(x) and y = {gn}(x) intersect at two points. What is the x-coordinate of the intersection point with "
            f"the {want} x-coordinate?")
    steps = [f"Set them equal: {f_txt} = {g_txt}, so {poly([1, B, C])} = 0.",
             f"b² {MINUS} 4ac = {D}, not a perfect square, so use the quadratic formula: x = ({num(-B)} ± √{D})/2.",
             f"The {want} one: {key}."]
    seen, kept = {key}, []
    for t_, w in pool:
        if t_ not in seen:
            seen.add(t_)
            kept.append((t_, w))
    if len(kept) < 3:
        return curve_intersection(rng, level, fmt)
    item = _text_item("curve_intersection", NONLIN_EQ, level, stem, key, steps, kept)
    item.truth = {"f": f_txt, "g": g_txt, "want": want}
    return item


def system_letter_solution(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a system of equations with a letter; the system has exactly one real solution (or no solution); what
    is the letter? Easy: y = (x − 3)² + 5 and y = c, exactly one solution: c = 5. Medium: y = x² − 6x + 11 and y = c,
    or the greatest integer c with no solution. Hard: y = 3x + c and y = x² + 5x + 7, exactly one solution (the
    discriminant is 0)."""
    L = rng.choice(["c", "k", "p"])
    a = rng.choice([1, 1, 2]) if level != "hard" else 1
    up = rng.random() < 0.6 or level == "hard"
    a = a if up else -a
    if level == "easy":
        h, k = rng.choice(nz(-6, 6)), rng.choice(nz(-12, 12))
        eqs = f"y = {lead(a)}{factor(1, -h)}²{signed(k)}\ny = {L}"
        ask_none = False
        ans = k
        mistakes = [(Fraction(h), "this is the x-coordinate of the vertex"), (Fraction(-k), "this has the wrong sign"),
                    (Fraction(a * h * h + k), "this is the y-intercept of the parabola"),
                    (Fraction(-h), "this is the x-coordinate of the vertex with the wrong sign")]
        steps = [f"y = {L} is a horizontal line. It touches the parabola exactly once when it passes through the vertex, "
                 f"({num(h)}, {num(k)}).", f"So {L} = {num(k)}."]
    elif level == "medium":
        h, k = rng.choice(nz(-6, 6)), rng.choice(nz(-12, 12))
        cs = [a, -2 * a * h, a * h * h + k]
        eqs = f"y = {poly(cs)}\ny = {L}"
        ask_none = rng.random() < 0.5
        if ask_none:
            ans = k - 1 if a > 0 else k + 1
        else:
            ans = k
        mistakes = [(Fraction(cs[2]), "this is the y-intercept of the parabola, not the vertex"),
                    (Fraction(h), "this is the x-coordinate of the vertex"),
                    (Fraction(k), f"with {L} = {num(k)}, the line touches the vertex: exactly one solution") if ask_none
                    else (Fraction(-k), "this has the wrong sign"),
                    (Fraction(k + 1 if a > 0 else k - 1) if ask_none else Fraction(k - 1),
                     "this line crosses the parabola twice" if ask_none else "this line misses or crosses the parabola")]
        steps = [f"The vertex is at x = {MINUS}b/(2a) = {num(h)}, and y = {num(k)} there.",
                 (f"The parabola opens {'up' if a > 0 else 'down'}, so a horizontal line {'below' if a > 0 else 'above'} "
                  f"y = {num(k)} never meets it. The greatest such integer is {num(ans)}." if ask_none and a > 0 else
                  f"The parabola opens down, so a horizontal line above y = {num(k)} never meets it. The least such "
                  f"integer is {num(ans)}." if ask_none else
                  f"y = {L} meets the parabola exactly once at its vertex, so {L} = {num(k)}.")]
    else:
        while True:
            b, d, m = rng.choice(nz(-8, 8)), rng.choice(nz(-12, 12)), rng.choice(nz(-6, 6))
            if (b - m) % 2 == 0 and b != m:
                break
        eqs = f"y = {mm.lin(m, 0)} + {L}\ny = {poly([1, b, d])}"
        ask_none = False
        ans = d - ((b - m) // 2) ** 2
        mistakes = [(Fraction(d), "this is the parabola's constant term"),
                    (Fraction(d + ((b - m) // 2) ** 2), "this has the wrong sign on (b/2)²"),
                    (Fraction(d - (b - m) ** 2), "this forgets to halve before squaring"),
                    (Fraction(d - ((b + m) // 2) ** 2) if (b + m) % 2 == 0 else Fraction(-ans),
                     "this adds the x-coefficients instead of subtracting" if (b + m) % 2 == 0 else "this has the wrong sign")]
        steps = [f"Set the equations equal: {poly([1, b, d])} = {mm.lin(m, 0)} + {L}, so "
                 f"x² + {num(b - m)}x + ({num(d)} {MINUS} {L}) = 0.".replace("+ −", MINUS + " "),
                 f"Exactly one solution means the discriminant is 0: ({num(b - m)})² {MINUS} 4({num(d)} {MINUS} {L}) = 0.",
                 f"{(b - m) ** 2} = 4({num(d)} {MINUS} {L}), so {L} = {num(d)} {MINUS} {((b - m) // 2) ** 2} = {num(ans)}."]
    word = ("If the system has no real solutions and " + L + f" is an integer, what is the {'greatest' if a > 0 else 'least'} "
            f"possible value of {L}?") if ask_none else f"If the system has exactly one real solution, what is the value of {L}?"
    stem = f"In the given system of equations, {L} is a constant. {word}"
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("system_letter_solution", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eqs,
                 positive_only=False)
    item.truth = {"eqs": eqs, "L": L, "none": ask_none}
    return item


def which_quad_property(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a set of quadratics; which one has no real solutions (or exactly one distinct solution)? The four
    choices share the leading and constant terms, so only b² − 4ac separates them (near misses). Easy: x² + bx + 9,
    exactly one. Medium: no real solutions. Hard: a ≠ 1 and either property."""
    while True:
        a = 1 if level != "hard" else rng.randint(2, 4)
        m = rng.randint(2, 6)
        c = m * m if a == 1 else rng.choice([v for v in range(2, 13) if math.isqrt(4 * a * v) ** 2 == 4 * a * v] or [a])
        prop = "one" if level == "easy" else "none" if level == "medium" else rng.choice(["one", "none"])
        root = math.isqrt(4 * a * c)
        if root * root != 4 * a * c:
            continue
        cands = sorted({root, root - 1, root + 1, root + 2, max(1, root // 2), 2 * root} - {0})
        sgn = rng.choice([1, -1])
        bs = [sgn * v for v in cands]
        disc = {b_: b_ * b_ - 4 * a * c for b_ in bs}
        good = [b_ for b_ in bs if (disc[b_] == 0 if prop == "one" else disc[b_] < 0)]
        bad = [b_ for b_ in bs if b_ not in good]
        if good and len(bad) >= 3:
            break
    kb = rng.choice(good)
    wrong = rng.sample(bad, 3)

    def eq(b_):
        return f"{poly([a, b_, c])} = 0"

    key = eq(kb)
    pool = [(eq(b_), f"b² {MINUS} 4ac = {disc[b_]}, which is {'positive' if disc[b_] > 0 else 'zero' if disc[b_] == 0 else 'negative'}"
             f", so it has {_disc_word(disc[b_])}") for b_ in wrong]
    want = "exactly one distinct real solution" if prop == "one" else "no real solutions"
    stem = f"Which of the following equations has {want}?"
    steps = [f"The number of real solutions depends on b² {MINUS} 4ac: positive means two, zero means exactly one, "
             "negative means none.",
             f"For {key}: ({num(kb)})² {MINUS} 4({a})({c}) = {disc[kb]}, so it has {_disc_word(disc[kb])}."]
    item = _text_item("which_quad_property", NONLIN_EQ, level, stem, key, steps, pool)
    item.truth = {"a": a, "c": c, "prop": prop}
    return item


def factored_solution(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian (write-in): a product of factors equals 0; what is a positive (or negative) solution? Built so exactly
    one solution has that sign. Easy: (x + 3)(x − 7) = 0. Medium: three factors, one with a coefficient: (x + 3)(2x − 5)
    (x + 8) = 0. Hard: a factor with no real solutions mixed in, (x² + 4)(3x − 7)(x + 2) = 0, or a squared factor."""
    want = rng.choice(["positive", "negative"])
    sgn = 1 if want == "positive" else -1
    while True:
        if level == "easy":
            r_good, r_bad = sgn * rng.randint(1, 12), -sgn * rng.randint(1, 12)
            facs = [(1, -r_good), (1, -r_bad)]
            ans = Fraction(r_good)
        elif level == "medium":
            p = rng.randint(2, 5)
            q = rng.choice([v for v in range(1, 15) if v % p])
            ans = Fraction(sgn * q, p)
            facs = [(p, -sgn * q), (1, sgn * rng.randint(1, 9)), (1, sgn * rng.randint(1, 9))]
        else:
            p = rng.randint(2, 5)
            q = rng.choice([v for v in range(1, 15) if v % p])
            ans = Fraction(sgn * q, p)
            facs = [(p, -sgn * q), (1, sgn * rng.randint(1, 9))]
        if len({f_[1] for f_ in facs}) == len(facs):
            break
    text = "".join(factor(a_, b_) for a_, b_ in facs)
    extra = ""
    if level == "hard":
        k = rng.choice([1, 4, 9, 16, 25])
        extra = f"(x² + {k})"
        text = extra + text
    eq = f"{text} = 0"
    stem = f"What is the {want} solution to the given equation?"
    lead_p, lead_q = facs[0]
    mistakes = [(Fraction(-lead_q), f"this forgets to divide by {lead_p}") if lead_p > 1 else
                (Fraction(-ans), "this has the wrong sign"),
                (-ans, "this has the wrong sign: set the factor equal to 0 and solve"),
                (Fraction(facs[1][1]), f"this reads the number in {factor(*facs[1])} without changing its sign"),
                (Fraction(lead_p, -lead_q) if lead_q else Fraction(1), "this flips the fraction")]
    if extra:
        mistakes.insert(0, (Fraction(sgn * math.isqrt(k)), f"x² + {k} = 0 has no real solution (x² can't be negative), "
                            f"so ±{math.isqrt(k)} is not a solution"))
    mistakes = [(v, w) for v, w in mistakes if v != ans and v != 0]
    steps = [f"A product is 0 when one of its factors is 0. Set each factor equal to 0."]
    for a_, b_ in facs:
        steps.append(f"{mm.lin(a_, b_)} = 0 gives x = {num(Fraction(-b_, a_))}.")
    if extra:
        steps.append(f"x² + {k} = 0 has no real solution.")
    steps.append(f"The only {want} solution is {num(ans)}.")
    item = _item("factored_solution", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq,
                 positive_only=False, fractions_ok=True)
    item.truth = {"facs": facs, "extra": extra}
    return item


def abs_equation(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: an absolute value equation; what is a positive solution? Built so exactly one solution is positive.
    Easy: |x − 3| = 8. Medium: 3|x + 4| − 2 = 13. Hard: |x² − 20| = 16 (four solutions; the greatest or the least
    positive one)."""
    if level in ("easy", "medium"):
        while True:
            a, b = rng.choice(nz(-9, 9)), rng.randint(2, 15)
            r1, r2 = a + b, a - b
            if (r1 > 0) != (r2 > 0) and r1 and r2:
                break
        want = "positive" if r1 > 0 else "negative"
        ans = r1 if r1 > 0 else r2
        if want == "negative":
            ans = r2 if r2 < 0 else r1
        if level == "easy":
            eq = f"|{mm.lin(1, -a)}| = {b}"
            steps = [f"|{mm.lin(1, -a)}| = {b} means {mm.lin(1, -a)} = {b} or {mm.lin(1, -a)} = {MINUS}{b}."]
        else:
            m, d = rng.randint(2, 5), rng.choice(nz(-9, 9))
            eq = f"{m}|{mm.lin(1, -a)}|{signed(d)} = {m * b + d}"
            steps = [f"Undo the {num(d)} and the {m}: |{mm.lin(1, -a)}| = ({m * b + d} {MINUS} {par(d)})/{m} = {b}.",
                     f"So {mm.lin(1, -a)} = {b} or {mm.lin(1, -a)} = {MINUS}{b}."]
        steps.append(f"x = {num(r1)} or x = {num(r2)}. The {want} solution is {num(ans)}.")
        other = r1 + r2 - ans
        mistakes = [(Fraction(other), f"this is the {'negative' if want == 'positive' else 'positive'} solution"),
                    (Fraction(-other), "this flips the sign of the other solution"),
                    (Fraction(b), f"this is the value of the absolute value, not x"),
                    (Fraction(-ans), "this has the wrong sign")]
        if level == "medium":
            mistakes.append((Fraction(m * b + d - d) + a if ans > 0 else -(m * b) + a,
                             f"this forgets to divide by {m}"))
        stem = f"What is the {want} solution to the given equation?"
    else:
        while True:
            u, v = rng.sample(range(1, 10), 2)  # x² = k + m = u², x² = k − m = v²
            k2, m2 = (u * u + v * v), (u * u - v * v)
            if m2 > 0 and k2 % 2 == 0 and m2 % 2 == 0:
                break
        k, m = k2 // 2, m2 // 2
        eq = f"|x² {MINUS} {k}| = {m}"
        want = rng.choice(["greatest", "least positive"])
        ans = u if want == "greatest" else v
        stem = f"What is the {want} solution to the given equation?"
        mistakes = [(Fraction(v if ans == u else u), f"this is the {'least positive' if want == 'greatest' else 'greatest'}"
                     " solution"),
                    (Fraction(u * u), "this is x², not x"),
                    (Fraction(m), "this is the value of the absolute value"),
                    (Fraction(k), f"this is the {k} inside")]
        steps = [f"|x² {MINUS} {k}| = {m} means x² {MINUS} {k} = {m} or x² {MINUS} {k} = {MINUS}{m}.",
                 f"So x² = {k + m} or x² = {k - m}: x = ±{u} or x = ±{v}.",
                 f"The {want} solution is {ans}."]
    mistakes = [(v_, w) for v_, w in mistakes if v_ != ans]
    item = _item("abs_equation", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq, positive_only=False)
    item.truth = {"eq": eq}
    return item


def sum_product_solutions(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a complicated equation with terms on both sides; what is the sum (or product) of the solutions? Move
    everything to one side first. Easy: 3x² − 5x + 2 = 2x² + 7x − 8. Medium: the leading coefficient isn't 1 after
    moving. Hard: x + 6/x = 5 or (x − 2)(x + 4) = 3x + 1 (it must be rebuilt into a quadratic)."""
    ask = rng.choice(["sum", "product"])
    while True:
        if level in ("easy", "medium"):
            A = 1 if level == "easy" else rng.randint(2, 5)
            B, C = rng.choice(nz(-12, 12)), rng.choice(nz(-15, 15))
            e, f_, g = rng.randint(1, 4), rng.choice(nz(-9, 9)), rng.choice(nz(-12, 12))
            left, right = poly([A + e, B + f_, C + g]), poly([e, f_, g])
            eq = f"{left} = {right}"
            fold = [f"Move everything to one side: {poly([A, B, C])} = 0."]
        else:
            if rng.random() < 0.5:
                A, B, C = 1, -rng.randint(3, 12), rng.choice(nz(-12, 15))
                eq = f"x + {C}/x = {-B}".replace("+ −", MINUS + " ")
                fold = [f"Multiply every term by x (x ≠ 0): x² + {C} = {-B}x, so {poly([1, B, C])} = 0.".replace("+ −", MINUS + " ")]
            else:
                p, q = rng.choice(nz(-6, 6)), rng.choice(nz(-6, 6))
                m, d = rng.choice(nz(-5, 5)), rng.choice(nz(-9, 9))
                A, B, C = 1, p + q - m, p * q - d
                eq = f"{factor(1, p)}{factor(1, q)} = {mm.lin(m, d)}"
                fold = [f"Multiply out: {poly([1, p + q, p * q])} = {mm.lin(m, d)}, so {poly([A, B, C])} = 0."]
        D = B * B - 4 * A * C
        if D > 0 and B and C:
            break
    ans = Fraction(-B, A) if ask == "sum" else Fraction(C, A)
    other = Fraction(C, A) if ask == "sum" else Fraction(-B, A)
    mistakes = [(Fraction(B, A) if ask == "sum" else Fraction(-C, A), "this has the wrong sign"),
                (other, f"this is the {'product' if ask == 'sum' else 'sum'} of the solutions"),
                (Fraction(-B) if ask == "sum" else Fraction(C), f"this forgets to divide by a = {A}") if A != 1 else
                (Fraction(-B + 1) if ask == "sum" else Fraction(C + 1), "this is off by one from moving a term"),
                ]
    if level in ("easy", "medium"):
        lc = [A + e, B + f_, C + g]
        mistakes.append((Fraction(-lc[1], lc[0]) if ask == "sum" else Fraction(lc[2], lc[0]),
                         "this uses only the left side; move every term to one side first"))
    else:
        mistakes.append((Fraction(-B, A) * 2 if ask == "sum" else Fraction(C * 2, A), "this doubles the value"))
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    stem = f"What is the {ask} of the solutions to the given equation?"
    steps = fold + [f"For ax² + bx + c = 0, the solutions add to {MINUS}b/a and multiply to c/a.",
                    f"Here a = {A}, b = {num(B)}, c = {num(C)}, so the {ask} is {num(ans)}."]
    item = _item("sum_product_solutions", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq,
                 positive_only=False, fractions_ok=True)
    item.truth = {"cs": [A, B, C], "ask": ask}
    return item


def quad_rearrange_solution(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: parentheses on both sides, with x² in there; rearrange into a quadratic (or use Desmos); which of the
    following is a solution? Easy: (x + 3)(x − 2) = 2x + 18. Medium: the leading coefficient isn't 1 after moving.
    Hard: the solutions have square roots."""
    while True:
        if level == "hard":
            A = rng.choice([1, 1, 2])
            B, C = rng.choice(nz(-8, 8)), rng.choice(nz(-9, 9))
            D = B * B - 4 * A * C
            if D <= 0 or math.isqrt(D) ** 2 == D:
                continue
            roots = None
        else:
            A = 1 if level == "easy" else rng.randint(2, 3)
            r1 = rng.choice(nz(-9, 9))
            r2 = Fraction(rng.choice(nz(-9, 9)), A) if level == "medium" else Fraction(rng.choice(nz(-9, 9)))
            if r2 == r1 or (r1 > 0) == (r2 > 0):
                continue
            B, C = -A * (r1 + r2), A * r1 * r2
            if B.denominator != 1 or C.denominator != 1:
                continue
            B, C = int(B), int(C)
            roots = (Fraction(r1), r2)
        p, q = rng.choice(nz(-6, 6)), rng.choice(nz(-6, 6))
        e = A - 1  # left side (x + p)(x + q) has x² once; move the rest of A·x² to the other side as e·x²
        lin, con = (p + q) - B, p * q - C  # right side: −e x² + lin x + con
        if p != -q and p != q and lin and con:
            break
    left = f"{factor(1, p)}{factor(1, q)}"
    right = (f"{MINUS}{mono(e, 2)} " if e else "") + (mm.lin(lin, con) if not e else
                                                      mm.lin(lin, con).replace(MINUS, MINUS, 1))
    if e:
        right = f"{mm.lin(lin, con)} {MINUS} {mono(e, 2)}"
    eq = f"{left} = {right}"
    fold = f"Multiply out and move everything to one side: {poly([A, B, C])} = 0."
    if roots:
        want = rng.choice(["positive", "negative"]) if fmt == "spr" else None
        r1, r2 = roots
        if fmt == "spr":
            ans = r1 if (r1 > 0) == (want == "positive") else r2
            stem = f"What is the {want} solution to the given equation?"
        else:
            ans = rng.choice([r1, r2])
            stem = "Which of the following is a solution to the given equation?"
        other = r1 + r2 - ans
        mistakes = [(-ans, "this has the wrong sign: set each factor equal to 0 and solve"),
                    (Fraction(-p), f"this solves only the left side, {left} = 0"),
                    (Fraction(-q), f"this solves only the left side, {left} = 0"),
                    (-other, "this is the other solution with the wrong sign")]
        if fmt == "spr":
            mistakes.insert(0, (other, f"this is the {'negative' if want == 'positive' else 'positive'} solution"))
        mistakes = [(v, w) for v, w in mistakes if v not in (ans, other)]
        steps = [fold, f"Factor (or use Desmos): the solutions are x = {num(r1)} and x = {num(r2)}."]
        item = _item("quad_rearrange_solution", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, passage=eq,
                     positive_only=False, fractions_ok=level == "medium")
    else:
        sign = rng.choice([1, -1])
        key = _root_text(-B, D, 2 * A, sign)
        pool = [(_root_text(B, D, 2 * A, sign), "this uses b instead of −b in the formula"),
                (_root_text(-B, D, 2 * A if A == 1 else 2, sign) if A > 1 else _root_text(-B, D, 1, sign),
                 "this divides by the wrong number; divide by 2a"),
                (_root_text(-(p + q), (p + q) ** 2 - 4 * p * q + 1, 2, sign) if (p + q) ** 2 - 4 * p * q + 1 > 0 and
                 math.isqrt((p + q) ** 2 - 4 * p * q + 1) ** 2 != (p + q) ** 2 - 4 * p * q + 1 else
                 _root_text(B, D, 1, sign), "this doesn't move every term to one side first")]
        D2 = B * B - A * C
        if D2 > 0 and math.isqrt(D2) ** 2 != D2:
            pool.append((_root_text(-B, D2, 2 * A, sign), "this forgets the 4 in b² − 4ac"))
        seen, kept = {key, _root_text(-B, D, 2 * A, -sign)}, []
        for t_, w in pool:
            if t_ not in seen:
                seen.add(t_)
                kept.append((t_, w))
        if len(kept) < 3:
            return quad_rearrange_solution(rng, level, fmt)
        stem = "Which of the following is a solution to the given equation?"
        steps = [fold, f"b² {MINUS} 4ac = {D} is not a perfect square, so use the quadratic formula: "
                 f"x = ({num(-B)} ± √{D})/{2 * A}.",
                 f"Simplified, the solutions are {_root_text(-B, D, 2 * A, 1)} and {_root_text(-B, D, 2 * A, -1)}; "
                 f"{key} is the one among the choices."]
        item = _text_item("quad_rearrange_solution", NONLIN_EQ, level, stem, key, steps, kept, passage=eq)
    item.truth = {"cs": [A, B, C], "eq": eq}
    return item


def _panel_grid(panels: list[str]) -> str:
    """Four SAT-style graphs side by side, labeled A to D (graph choices)."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 900" width="620" height="606" '
           'font-family="Georgia, serif" role="img" aria-label="Four graphs labeled A to D">',
           '<rect width="100%" height="100%" fill="white"/>']
    for i, svg in enumerate(panels):
        x, y = (i % 2) * 460, (i // 2) * 450
        inner = re.sub(r'^<svg xmlns="http://www.w3.org/2000/svg" viewBox="([^"]+)" width="\d+" height="\d+"',
                       rf'<svg x="{x}" y="{y + 30}" width="460" height="420" viewBox="\1"', svg, count=1)
        out.append(f'<text x="{x + 20}" y="{y + 24}" font-size="22" font-weight="bold">{"ABCD"[i]}</text>')
        out.append(inner)
    out.append("</svg>")
    return "".join(out)


def system_graph_choice(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: a system of equations and four graphs; which graph shows the system? Every wrong graph is a near miss:
    the parabola flipped, the parabola moved the wrong way (H lies), or the line's slope or intercept with the wrong
    sign. Easy: misses are far apart. Medium/hard: closer misses (only one sign changes, smaller shifts)."""
    while True:
        a = rng.choice([1, -1]) if level != "hard" else rng.choice([1, -1, 2, -2])
        h, k = rng.choice(nz(-3, 3)), rng.choice(nz(-4, 4))
        m, b = rng.choice(nz(-3, 3)), rng.choice(nz(-4, 4))
        if abs(h) != abs(k) and b != k:
            break
    variants = {
        "key": (a, h, k, m, b),
        "flip": (-a, h, k, m, b),
        "shift": (a, -h, k, m, b),
        "slope": (a, h, k, -m, b),
        "icpt": (a, h, k, m, -b),
    }
    whys = {"flip": "the parabola opens the wrong way", "shift": f"the parabola's vertex is at x = {num(-h)}; "
            f"{factor(1, -h)} means the vertex is at x = {num(h)} (H lies)",
            "slope": "the line slants the wrong way: its slope has the wrong sign",
            "icpt": f"the line crosses the y-axis at {num(-b)}, not {num(b)}"}
    wrong = rng.sample(["flip", "shift", "slope", "icpt"], 3)
    order = ["key"] + wrong
    rng.shuffle(order)

    def panel(v):
        a_, h_, k_, m_, b_ = v
        return mm.graph_svg("x", "y", 1, 7, 1, 7, x_lo=7, y_lo=7, plane=True,
                            curves=[lambda x, a_=a_, h_=h_, k_=k_: a_ * (x - h_) ** 2 + k_], lines=[(m_, b_)])

    fig = _panel_grid([panel(variants[o]) for o in order])
    letters = ["Graph A", "Graph B", "Graph C", "Graph D"]
    key = letters[order.index("key")]
    mistakes = [(letters[i], whys[o]) for i, o in enumerate(order) if o != "key"]
    eqs = f"y = {lead(a)}{factor(1, -h)}²{signed(k)}\ny = {mm.lin(m, b)}"
    stem = "Which of the graphs above shows the given system of equations in the xy-plane?"
    steps = [f"The parabola y = {lead(a)}{factor(1, -h)}²{signed(k)} opens {'up' if a > 0 else 'down'} with vertex "
             f"{point(h, k)}.",
             f"The line y = {mm.lin(m, b)} crosses the y-axis at {point(0, b)} and {'rises' if m > 0 else 'falls'} "
             "from left to right.",
             f"Only {key} shows both."]
    item = _text_item("system_graph_choice", NONLIN_EQ, level, stem, key, steps, mistakes, passage=eqs, figure=fig,
                      fixed_choices=letters)
    item.truth = {"order": order}
    return item


def graph_f_equals_g(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: the graph of f is shown (and its equation given), and another function g is not graphed; what is one
    possible value of a for which f(a) = g(a)? It is a disguised 'where do they intersect?'. Easy: asked plainly (the
    x-coordinate of an intersection). Medium/hard: the f(a) = g(a) wording; hard uses a downward parabola and a line
    with a fraction slope."""
    while True:
        r1, r2 = rng.choice(range(-6, 0)), rng.choice(range(1, 7))
        A = 1 if level != "hard" else -1
        m = rng.choice(nz(-3, 3)) if level != "hard" else Fraction(rng.choice(nz(-3, 3)), 2)
        d = rng.choice(nz(-4, 4))
        # f(x) − g(x) = A(x − r1)(x − r2); f(x) = A x² + bx + c with g(x) = mx + d
        b, c = -A * (r1 + r2) + m, A * r1 * r2 + d
        if Fraction(b).denominator == 1 and abs(A * (r2 - r1) ** 2 / 4) < 30:
            break
    cs = [A, b, c]
    f_txt = poly(cs)
    g_txt = mm.lin(m, d) if Fraction(m).denominator == 1 else f"({num(m)})x{signed(d)}"
    fig = mm.graph_svg("x", "y", 1, 8, 2, 8, x_lo=8, y_lo=8, plane=True,
                       curves=[lambda x: float(A) * x * x + float(b) * x + float(c)])
    if level == "easy":
        stem = (f"The graph of y = f(x) is shown, where f(x) = {f_txt}. The function g is defined by g(x) = {g_txt}. The "
                "graphs of y = f(x) and y = g(x) intersect at a point with a positive x-coordinate. What is that "
                "x-coordinate?")
    else:
        stem = (f"The graph of y = f(x) is shown, where f(x) = {f_txt}. The function g is defined by g(x) = {g_txt}. What "
                "is a positive value of a for which f(a) = g(a)?")
    ans = Fraction(r2)
    mistakes = [(Fraction(r1), "this is the other value where they meet, but it is negative"),
                (m * r2 + d, "this is the y-coordinate where they meet, not a"),
                (-ans, "this has the wrong sign"),
                (Fraction(-r1), f"this flips the sign of the other meeting point, x = {r1}"),
                (Fraction(r2 - r1), "this is the distance between the two meeting points")]
    roots_f = [x for x in range(-12, 13) if A * x * x + b * x + c == 0]
    for rf in roots_f:
        if rf != r2:
            mistakes.append((Fraction(rf), "this is where f(x) = 0 (an x-intercept of the graph), not where f(x) = g(x)"))
    mistakes.append((Fraction(c), "this is the y-intercept of f"))
    mistakes = [(v, w) for v, w in mistakes if v != ans and v.denominator == 1]
    steps = [f"f(a) = g(a) means the graphs meet at x = a: {f_txt} = {g_txt}.",
             f"Move everything to one side: {lead(A)}(x {MINUS} {par(r1)})(x {MINUS} {par(r2)}) = 0, so x = {r1} or "
             f"x = {r2}.",
             f"The positive value is {r2}."]
    item = _item("graph_f_equals_g", NONLIN_EQ, level, fmt, stem, ans, steps, mistakes, figure=fig, positive_only=False)
    item.truth = {"cs": cs, "m": m, "d": d}
    return item


def factor_out_letter(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: an equation with several letters (fractions too); express one letter in terms of the others. Get every
    term with that letter on one side, factor the letter out, and divide, so the answer choices are fractions of
    expressions. Easy: 3x + kx = 5 + 2k (x in terms of k). Medium: xy + 4 = 3x − y (x in terms of y). Hard:
    ax/(x + b) = c (x in terms of a, b, and c)."""
    if level == "easy":
        a, b, c = rng.randint(2, 9), rng.randint(2, 12), rng.randint(2, 6)
        k = rng.choice(["k", "m", "n"])
        eq = f"{a}x + {k}x = {b} + {c}{k}"
        key = f"x = ({b} + {c}{k})/({a} + {k})"
        pool = [(f"x = ({b} + {c}{k})/{a} {MINUS} {k}", f"this subtracts {k} instead of factoring x out of {a}x + {k}x"),
                (f"x = ({b} + {c})/({a} + 1)", f"this drops every {k}; {k} is a letter, not 1"),
                (f"x = ({b} {MINUS} {c}{k})/({a} + {k})", f"this changes the sign of {c}{k}"),
                (f"x = ({b} + {c}{k})/({a} {MINUS} {k})", f"this changes the sign of {k} when factoring")]
        steps = [f"Factor x out of the left side: x({a} + {k}) = {b} + {c}{k}.", f"Divide by ({a} + {k}): {key}."]
    elif level == "medium":
        p, q = rng.randint(2, 9), rng.randint(2, 9)
        eq = f"xy + {p} = {q}x {MINUS} y"
        key = f"x = (y + {p})/({q} {MINUS} y)"
        pool = [(f"x = (y + {p})/(y {MINUS} {q})", "this gets the sign of the denominator wrong when moving the x-terms"),
                (f"x = (y {MINUS} {p})/({q} {MINUS} y)", f"this moves {p} across without changing its sign"),
                (f"x = ({p} {MINUS} y)/({q} + y)", "this moves the y-term and the x-term with the wrong signs"),
                (f"x = ({q} {MINUS} y)/(y + {p})", "this flips the fraction")]
        steps = [f"Get the x-terms on one side and the rest on the other: xy {MINUS} {q}x = {MINUS}y {MINUS} {p}.",
                 f"Factor out x: x(y {MINUS} {q}) = {MINUS}(y + {p}).",
                 f"Divide: x = {MINUS}(y + {p})/(y {MINUS} {q}) = (y + {p})/({q} {MINUS} y)."]
    else:
        L = rng.choice([("a", "b", "c"), ("p", "q", "r"), ("m", "n", "k")])
        A_, B_, C_ = L
        eq = f"{A_}x/(x + {B_}) = {C_}"
        key = f"x = {B_}{C_}/({A_} {MINUS} {C_})"
        pool = [(f"x = {B_}{C_}/({C_} {MINUS} {A_})", "this subtracts in the wrong order"),
                (f"x = {B_}/({A_} {MINUS} {C_})", f"this forgets to multiply {B_} by {C_} when clearing the fraction"),
                (f"x = ({A_} {MINUS} {C_})/({B_}{C_})", "this flips the fraction"),
                (f"x = {B_}{C_}/{A_} {MINUS} {C_}", "this divides before factoring out x")]
        steps = [f"Multiply both sides by (x + {B_}): {A_}x = {C_}x + {B_}{C_}.",
                 f"Get the x-terms together and factor out x: x({A_} {MINUS} {C_}) = {B_}{C_}.",
                 f"Divide: {key}."]
    if level == "easy":
        stem = f"The given equation relates the variables x and {k}. Which equation correctly expresses x in terms of {k}?"
    elif level == "medium":
        stem = "The given equation relates the variables x and y. Which equation correctly expresses x in terms of y?"
    else:
        stem = (f"The given equation relates the positive variables {A_}, {B_}, {C_}, and x, where {A_} ≠ {C_}. Which "
                f"equation correctly expresses x in terms of {A_}, {B_}, and {C_}?")
    item = _text_item("factor_out_letter", NONLIN_EQ, level, stem, key, steps, pool, passage=eq)
    item.truth = {"eq": eq, "key": key}
    return item


# ============================================================================= Equivalent expressions (Sebastian, Dec 2)

_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def powr(var: str, e) -> str:
    """powr('x', 5) -> 'x⁵'; powr('x', 1) -> 'x'; powr('x', 0) -> ''; powr('x', Fraction(3, 2)) -> 'x^(3/2)'."""
    e = Fraction(e)
    if e == 0:
        return ""
    if e == 1:
        return var
    if e.denominator == 1:
        return var + str(int(e)).translate(_SUP)
    return f"{var}^({num(e).replace(MINUS, '-')})".replace("-", MINUS)


def mono2(c, ea, eb, a="a", b="b") -> str:
    """A monomial in two letters: mono2(6, 1, 2) -> '6ab²'."""
    body = powr(a, ea) + powr(b, eb)
    if not body:
        return num(c)
    return (MINUS if c < 0 else "") + ("" if abs(c) == 1 else num(abs(c))) + body


def poly2(terms, a="a", b="b") -> str:
    """Sum of (coef, ea, eb) terms, in the given order, zeros dropped."""
    out = ""
    for c, ea, eb in terms:
        if c == 0:
            continue
        t = mono2(abs(c), ea, eb, a, b)
        out += (MINUS if c < 0 else "") + t if not out else (f" {MINUS} " if c < 0 else " + ") + t
    return out or "0"


def equiv_expression(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: 'which expression is equivalent?' with several letters, exponents, roots, and fractions. Easy:
    distribute with two letters, 3a(2b − a) − a(b − 4a). Medium: exponent rules, (x³y²)⁴/(x⁵y), including a power of a
    power. Hard: add two fractions, 2/(x − 1) + 3/(x + 2), or simplify a rational expression."""
    if level == "easy":
        a, b = rng.choice([("a", "b"), ("x", "y"), ("m", "n")])
        while True:
            p, q, r = rng.randint(2, 5), rng.randint(1, 6), rng.choice(nz(-3, 3))
            u, v, w = rng.randint(1, 4), rng.randint(1, 5), rng.choice(nz(-5, 5))
            # p·a(q·b + r·a) − u·a(v·b + w·a) = (pr − uw) a² + (pq − uv) ab
            A2, AB = p * r - u * w, p * q - u * v
            if A2 and AB and len({A2, AB}) == 2:
                break
        expr = f"{p}{a}({mono2(q, 0, 1, a, b)}{signed(r).replace(num(abs(r)), (num(abs(r)) if abs(r) != 1 else '')) }{a}) {MINUS} {u if u > 1 else ''}{a}({mono2(v, 0, 1, a, b)}{signed(w).replace(num(abs(w)), (num(abs(w)) if abs(w) != 1 else ''))}{a})"
        key = poly2([(A2, 2, 0), (AB, 1, 1)], a, b)
        pool = [(poly2([(p * r + u * w, 2, 0), (p * q + u * v, 1, 1)], a, b), "this doesn't distribute the minus sign to "
                 "both terms in the second group"),
                (poly2([(p * r - u * w, 2, 0), (p * q + u * v, 1, 1)], a, b), f"this distributes the minus sign to only the "
                 "first term in the second group"),
                (poly2([(p * r + u * w, 2, 0), (p * q - u * v, 1, 1)], a, b), "this distributes the minus sign to only the "
                 "last term in the second group"),
                (poly2([(r - w, 2, 0), (q - v, 1, 1)], a, b), "this forgets to multiply by the numbers in front")]
        steps = [f"Distribute: {p}{a}({mono2(q, 0, 1, a, b)}{signed(r)}{a}) = {poly2([(p * q, 1, 1), (p * r, 2, 0)], a, b)} and "
                 f"{MINUS}{u if u > 1 else ''}{a}({mono2(v, 0, 1, a, b)}{signed(w)}{a}) = "
                 f"{poly2([(-u * v, 1, 1), (-u * w, 2, 0)], a, b)}.",
                 f"Combine like terms: {key}."]
    elif level == "medium":
        x, y = rng.choice([("x", "y"), ("a", "b"), ("p", "q")])
        while True:
            e1, e2, k = rng.randint(1, 5), rng.randint(1, 5), rng.randint(2, 4)
            d1, d2 = rng.randint(1, 8), rng.randint(1, 6)
            X, Y = e1 * k - d1, e2 * k - d2
            if X > 0 and Y >= 0 and e1 != e2 and (X, Y) != (e1 + k - d1, e2 + k - d2):
                break
        c = rng.choice([1, 2, 3])
        num_c = c ** k
        den_c = rng.choice([v for v in (1, 2, 3, 4, 6, 9, 8, 16) if num_c % v == 0])
        top = f"({'' if c == 1 else c}{powr(x, e1)}{powr(y, e2)})" + str(k).translate(_SUP)
        bot = f"{'' if den_c == 1 else den_c}{powr(x, d1)}{powr(y, d2)}"
        expr = f"{top}/({bot})" if den_c > 1 or (d1 and d2) else f"{top}/{bot}"
        coef = Fraction(num_c, den_c)

        def m2(cf, ex, ey):
            return mono2(cf, ex, ey, x, y) if cf.denominator == 1 else f"{num(cf)}{powr(x, ex)}{powr(y, ey)}"

        key = m2(coef, X, Y)
        pool = [(m2(coef, e1 + k - d1, e2 + k - d2), f"this adds the outside exponent {k} instead of multiplying "
                 f"(a power of a power multiplies exponents)"),
                (m2(coef, e1 * k + d1, e2 * k + d2), "this adds the exponents from the bottom instead of subtracting"),
                (m2(Fraction(c * k, den_c), X, Y), f"this multiplies {c} by {k} instead of raising it to the power {k}")
                if c > 1 else (m2(coef, e1 * k - d1, e2 - d2) if e2 - d2 >= 0 else m2(coef, X, Y + 1),
                               f"this raises only {x} to the power {k}"),
                (m2(coef, Fraction(e1 * k, d1) if d1 else e1 * k, Y), f"this divides the exponents of {x} instead of "
                 "subtracting")]
        steps = [f"Power of a power: multiply exponents. {top} = {m2(Fraction(num_c), e1 * k, e2 * k)}.",
                 f"Divide: subtract exponents of the same letter and divide the numbers: "
                 f"{x}: {e1 * k} {MINUS} {d1} = {X}, {y}: {e2 * k} {MINUS} {d2} = {Y}, {num_c}/{den_c} = {num(coef)}.",
                 f"So the expression is equivalent to {key}."]
        a, b = x, y
    else:
        while True:
            A, B = rng.randint(1, 5), rng.randint(1, 5)
            P, Q = rng.choice(nz(-6, 6)), rng.choice(nz(-6, 6))
            if P != Q and (A * Q + B * P) and A + B:
                break
        expr = f"{A}/{factor(1, P)} + {B}/{factor(1, Q)}"
        den = f"{factor(1, P)}{factor(1, Q)}"
        key = f"({mm.lin(A + B, A * Q + B * P)})/({den})"
        pool = [(f"{A + B}/(2x{signed(P + Q)})", "this adds the tops and adds the bottoms; fractions need a common "
                 "denominator"),
                (f"({mm.lin(A + B, A * P + B * Q)})/({den})", "this multiplies each top by its own denominator's number "
                 "instead of the other one's"),
                (f"{A + B}/({den})", "this adds the tops without multiplying each by the other denominator"),
                (f"({mm.lin(A * B, A * Q + B * P)})/({den})", "this multiplies the x-coefficients instead of adding them")]
        steps = [f"Use the common denominator {den}.",
                 f"Rewrite: {A}{factor(1, Q)}/({den}) + {B}{factor(1, P)}/({den}).",
                 f"Add the tops: {mm.lin(A, A * Q)} + {mm.lin(B, B * P)} = {mm.lin(A + B, A * Q + B * P)}. So {key}."]
        a = b = "x"
    seen, kept = {key}, []
    for t_, w in pool:
        if t_ not in seen:
            seen.add(t_)
            kept.append((t_, w))
    if len(kept) < 3:
        return equiv_expression(rng, level, fmt)
    stem = "Which expression is equivalent to the given expression" + (
        f", where {a} and {b} are positive?" if level == "medium" else
        f", where x ≠ {num(-P)} and x ≠ {num(-Q)}?" if level == "hard" else "?")
    item = _text_item("equiv_expression", EQUIV, level, stem, key, steps, kept, passage=expr)
    item.truth = {"expr": expr, "key": key, "letters": (a, b)}
    return item


def factor_letter(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: one of the factors of this quadratic is x + k (or a similar factor with a letter); what is k, or the
    greatest possible value of a letter? Easy: x² + 2x − 48 has a factor x + k; the greatest possible k. Medium: a ≠ 1,
    3x² + 10x − 8 has a factor 3x − k; what is k? Hard: x² + kx − 24 factors into (x + p)(x + q) with integers p and q;
    the greatest possible value of k."""
    if level == "easy":
        while True:
            p, q = rng.choice(nz(-12, 12)), rng.choice(nz(-12, 12))
            if p != q and p != -q and p + q:
                break
        cs = [1, p + q, p * q]
        want = rng.choice(["greatest", "least"])
        ans = max(p, q) if want == "greatest" else min(p, q)
        expr = poly(cs)
        stem = (f"One of the factors of the given expression is x + k, where k is a constant. What is the {want} possible "
                "value of k?")
        other = p + q - ans
        mistakes = [(Fraction(other), f"x + {par(other)} is a factor too, but {num(other)} is not the {want} value"),
                    (Fraction(-ans), "this is the solution of x + k = 0 (the zero), not k"),
                    (Fraction(-other), "this flips the sign of the other factor's number"),
                    (Fraction(cs[1]), "this is the x-coefficient"),
                    (Fraction(cs[2]), "this is the constant term")]
        steps = [f"Find two numbers that multiply to {num(p * q)} and add to {num(p + q)}: {num(p)} and {num(q)}.",
                 f"So {expr} = {factor(1, p)}{factor(1, q)}: k = {num(p)} or k = {num(q)}. The {want} is {num(ans)}."]
    elif level == "medium":
        while True:
            a, r = rng.randint(2, 5), rng.choice(nz(-9, 9))
            s_ = rng.choice(nz(-9, 9))
            if math.gcd(a, abs(s_)) == 1 and r:
                break
        cs = [a, a * r - s_, -s_ * r]  # (ax − s)(x + r)
        expr = poly(cs)
        ans = s_
        stem = f"One of the factors of the given expression is {a}x {MINUS} k, where k is a constant. What is the value of k?"
        mistakes = [(Fraction(-s_), f"this has the wrong sign: the factor is {mm.lin(a, -s_)}, so k = {num(s_)}"),
                    (Fraction(-r), f"this comes from the other factor, {factor(1, r)}"),
                    (Fraction(s_, a), "this is the zero of the factor (k/a), not k"),
                    (Fraction(cs[2]), "this is the constant term")]
        steps = [f"Factor: {expr} = {factor(a, -s_)}{factor(1, r)} (multiply it back out to check).",
                 f"Match {a}x {MINUS} k with {mm.lin(a, -s_)}: k = {num(s_)}."]
    else:
        c = rng.choice([-24, -30, -36, -18, 24, 36, 30, 20, -20, 40])
        pairs = [(d, c // d) for d in range(-abs(c), abs(c) + 1) if d and c % d == 0]
        sums = sorted({p + q for p, q in pairs})
        want = rng.choice(["greatest", "least"])
        ans = sums[-1] if want == "greatest" else sums[0]
        expr = f"x² + kx {'+' if c > 0 else MINUS} {abs(c)}"
        stem = (f"The given expression can be written as (x + p)(x + q), where p and q are integers and k is a constant. "
                f"What is the {want} possible value of k?")
        mistakes = [(Fraction(c), "this is the constant term, pq; k is p + q"),
                    (Fraction(-ans), "this has the wrong sign"),
                    (Fraction(sums[-2] if want == "greatest" else sums[1]), "this comes from a factor pair, but not the "
                     f"one that gives the {want} sum"),
                    (Fraction(abs(c) // 2), f"this halves {abs(c)}")]
        best = next(pq for pq in pairs if sum(pq) == ans)
        steps = [f"(x + p)(x + q) = x² + (p + q)x + pq, so pq = {num(c)} and k = p + q.",
                 f"Try the integer pairs that multiply to {num(c)}; the {want} sum comes from {num(best[0])} and "
                 f"{num(best[1])}: k = {num(ans)}."]
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("factor_letter", EQUIV, level, fmt, stem, ans, steps, mistakes, passage=expr, positive_only=False,
                 fractions_ok=True)
    item.truth = {"expr": expr}
    return item


def identity_constants(rng: random.Random, level: str, fmt: str) -> MathItem:
    """Sebastian: two expressions are set equal for all values of x; solve for one or two letters; what is their sum or
    product? Easy: (x − 3)(2x + 5) = ax² + bx + c; what is b (or a + b + c)? Medium: (2x + a)(3x + b) = 6x² + 19x + 10
    with a and b positive integers; a + b or ab. Hard: a(x + 2)² + b = 3x² + 12x + 20; a + b or ab."""
    ask = rng.choice(["sum", "product"])
    if level == "easy":
        p, q, r, s_ = rng.choice([1, 1, 2, 3]), rng.choice(nz(-9, 9)), rng.randint(1, 4), rng.choice(nz(-9, 9))
        cs = expand([p, q], [r, s_])
        target = rng.choice(["b", "abc"])
        eq = f"{factor(p, q)}{factor(r, s_)} = ax² + bx + c"
        if target == "b":
            ans = cs[1]
            stem = f"The given equation is true for all values of x, where a, b, and c are constants. What is the value of b?"
            mistakes = [(Fraction(p * s_), "this is only one of the two x-terms"), (Fraction(q * r), "this is only one "
                        "of the two x-terms"), (Fraction(cs[2]), "this is c, the constant"), (Fraction(-ans), "this has "
                        "the wrong sign")]
        else:
            ans = sum(cs)
            stem = ("The given equation is true for all values of x, where a, b, and c are constants. What is the value "
                    "of a + b + c?")
            mistakes = [(Fraction(cs[0] + cs[2]), "this leaves out b"), (Fraction(p * r + q * s_ + 1), "this skips the "
                        "middle terms"), (Fraction(cs[0] + cs[1] - cs[2]), "this subtracts c"),
                        (Fraction(cs[0] * cs[1] * cs[2]) if abs(cs[0] * cs[1] * cs[2]) < 2000 else Fraction(-ans),
                         "this multiplies the constants instead of adding")]
        steps = [f"Multiply out: {factor(p, q)}{factor(r, s_)} = {poly(cs)}.",
                 f"So a = {cs[0]}, b = {num(cs[1])}, c = {num(cs[2])}." + (f" a + b + c = {num(ans)} (the same as plugging "
                                                                             "in x = 1)." if target != "b" else "")]
        ask = target
    elif level == "medium":
        while True:
            m, n = rng.randint(2, 4), rng.randint(2, 5)
            a_, b_ = rng.randint(1, 9), rng.randint(1, 9)
            mid = m * b_ + n * a_
            # unique positive integer pair (a, b) with ab = a_b_ and m·b + n·a = mid
            sols = [(u, (a_ * b_) // u) for u in range(1, a_ * b_ + 1) if (a_ * b_) % u == 0
                    and m * ((a_ * b_) // u) + n * u == mid]
            if len(sols) == 1 and m != n and a_ != b_:
                break
        eq = f"({m}x + a)({n}x + b) = {poly([m * n, mid, a_ * b_])}"
        ask = "sum"  # ab is the constant term itself, so only a + b takes work
        ans = a_ + b_
        stem = (f"The given equation is true for all values of x, where a and b are positive integer constants. What is "
                f"the value of {'a + b' if ask == 'sum' else 'ab'}?")
        mistakes = [(Fraction(a_ * b_ if ask == "sum" else a_ + b_), f"this is {'ab' if ask == 'sum' else 'a + b'}"),
                    (Fraction(mid), "this is the x-coefficient"),
                    (Fraction(b_ + a_ + 1) if ask == "sum" else Fraction(a_ * b_ + m * n), "this mixes in another term"),
                    (Fraction(m + n), f"this adds {m} and {n}")]
        steps = [f"Multiply out the left side: {m * n}x² + ({m}b + {n}a)x + ab.",
                 f"Match: ab = {a_ * b_} and {m}b + {n}a = {mid}. Try factor pairs of {a_ * b_}: a = {a_}, b = {b_} works.",
                 f"So {'a + b' if ask == 'sum' else 'ab'} = {ans}."]
    else:
        a_, h, b_ = rng.randint(2, 5), rng.choice(nz(-4, 4)), rng.choice(nz(-12, 12))
        cs = [a_, 2 * a_ * h, a_ * h * h + b_]
        eq = f"a{factor(1, h)}² + b = {poly(cs)}"
        ans = a_ + b_ if ask == "sum" else a_ * b_
        stem = (f"The given equation is true for all values of x, where a and b are constants. What is the value of "
                f"{'a + b' if ask == 'sum' else 'ab'}?")
        mistakes = [(Fraction(a_ + cs[2]) if ask == "sum" else Fraction(a_ * cs[2]), f"this uses the constant {num(cs[2])}"
                     f" as b, but a{factor(1, h)}² adds {a_ * h * h} to the constant"),
                    (Fraction(a_ * b_ if ask == "sum" else a_ + b_), f"this is {'ab' if ask == 'sum' else 'a + b'}"),
                    (Fraction(a_ + b_ + 2 * a_ * h * 0 + a_ * h * h) if ask == "sum" else Fraction(-ans),
                     "this adds the h² term to b instead of subtracting" if ask == "sum" else "this has the wrong sign"),
                    (Fraction(cs[1] + b_), "this uses the x-coefficient as a")]
        steps = [f"Multiply out: a{factor(1, h)}² + b = ax² + {num(2 * h)}ax + {num(h * h)}a + b.",
                 f"Match x²: a = {a_}. Match the constants: {h * h}({a_}) + b = {num(cs[2])}, so b = {num(b_)}.",
                 f"So {'a + b' if ask == 'sum' else 'ab'} = {num(ans)}."]
    mistakes = [(v, w) for v, w in mistakes if v != ans]
    item = _item("identity_constants", EQUIV, level, fmt, stem, ans, steps, mistakes, passage=eq, positive_only=False)
    item.truth = {"eq": eq, "ask": ask}
    return item


# ----------------------------------------------------------------------------- registry

# Sebastian's own types (Dec 2) are live; the deck drafts above are built but wait for his review (not registered).
FAMILY_LEVELS = {
    "rectangle_model": LEVELS,
    "exp_percent": LEVELS,
    "exp_crossings": LEVELS,
    "integer_pair": LEVELS,
    "scaled_input": LEVELS,
    "exp_word_model": LEVELS,
    "graph_intercept_meaning": LEVELS,
    "graph_point_meaning": LEVELS,
    "table_combo": LEVELS,
    "quad_letter_intercept": LEVELS,
    "translate_function": LEVELS,
    "func_extreme": LEVELS,
    "func_y_intercept": LEVELS,
    "revenue_max": LEVELS,
    "func_in_equation": LEVELS,
    "model_feature_meaning": LEVELS,
    "vertex_meaning": LEVELS,
    "sequence_nth": LEVELS,
    "rectangle_area_solve": LEVELS,
    "exp_letter": LEVELS,
    "table_to_function": LEVELS,
    "two_letter_exp": LEVELS,
    "extreme_x_domain": LEVELS,
    "graph_to_table": LEVELS,
    "monthly_growth": LEVELS,
    "shift_through_point": LEVELS,
    "quad_no_solution_letter": LEVELS,
    "solve_in_terms": LEVELS,
    "quad_expression_value": LEVELS,
    "quad_formula_root": LEVELS,
    "curve_intersection": LEVELS,
    "system_letter_solution": LEVELS,
    "which_quad_property": LEVELS,
    "factored_solution": LEVELS,
    "abs_equation": LEVELS,
    "sum_product_solutions": LEVELS,
    "quad_rearrange_solution": LEVELS,
    "system_graph_choice": LEVELS,
    "graph_f_equals_g": LEVELS,
    "factor_out_letter": LEVELS,
    "equiv_expression": LEVELS,
    "factor_letter": LEVELS,
    "identity_constants": LEVELS,
    "poly_subtract": LEVELS,
    "factor_patterns": LEVELS,
    "solve_formula": LEVELS,
    "poly_division": LEVELS,
}

FAMILIES = {
    "rectangle_model": rectangle_model,
    "exp_percent": exp_percent,
    "exp_crossings": exp_crossings,
    "integer_pair": integer_pair,
    "scaled_input": scaled_input,
    "exp_word_model": exp_word_model,
    "graph_intercept_meaning": graph_intercept_meaning,
    "graph_point_meaning": graph_point_meaning,
    "table_combo": table_combo,
    "quad_letter_intercept": quad_letter_intercept,
    "translate_function": translate_function,
    "func_extreme": func_extreme,
    "func_y_intercept": func_y_intercept,
    "revenue_max": revenue_max,
    "func_in_equation": func_in_equation,
    "model_feature_meaning": model_feature_meaning,
    "vertex_meaning": vertex_meaning,
    "sequence_nth": sequence_nth,
    "rectangle_area_solve": rectangle_area_solve,
    "exp_letter": exp_letter,
    "table_to_function": table_to_function,
    "two_letter_exp": two_letter_exp,
    "extreme_x_domain": extreme_x_domain,
    "graph_to_table": graph_to_table,
    "monthly_growth": monthly_growth,
    "shift_through_point": shift_through_point,
    "quad_no_solution_letter": quad_no_solution_letter,
    "solve_in_terms": solve_in_terms,
    "quad_expression_value": quad_expression_value,
    "quad_formula_root": quad_formula_root,
    "curve_intersection": curve_intersection,
    "system_letter_solution": system_letter_solution,
    "which_quad_property": which_quad_property,
    "factored_solution": factored_solution,
    "abs_equation": abs_equation,
    "sum_product_solutions": sum_product_solutions,
    "quad_rearrange_solution": quad_rearrange_solution,
    "system_graph_choice": system_graph_choice,
    "graph_f_equals_g": graph_f_equals_g,
    "factor_out_letter": factor_out_letter,
    "equiv_expression": equiv_expression,
    "factor_letter": factor_letter,
    "identity_constants": identity_constants,
    "poly_subtract": poly_subtract,
    "factor_patterns": factor_patterns,
    "solve_formula": solve_formula,
    "poly_division": poly_division,
}

DRAFT_FAMILIES = {  # built from the deck, not registered: Sebastian's own types cover these topics
    "quadratic_solve": quadratic_solve,
    "extraneous": extraneous,
    "undefined_value": undefined_value,
    "poly_zeros": poly_zeros,
    "parabola_vertex": parabola_vertex,
    "graph_shift": graph_shift,
}

mm.FAMILIES.update(FAMILIES)
mm.FAMILY_LEVELS.update(FAMILY_LEVELS)
mm.DOMAIN_OF.update({s: DOMAIN for s in SKILLS})
