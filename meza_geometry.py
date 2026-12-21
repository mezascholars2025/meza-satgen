"""Meza Geometry and Trigonometry: SAT geometry questions built in code, so every answer is computed (Dec 20).

Same approach as Algebra (meza_math.py), Advanced Math (meza_advmath.py), and Problem-Solving and Data Analysis
(meza_psda.py): each family picks numbers that come out clean, computes the answer exactly, and builds every wrong
choice from a named student mistake; tests/test_meza_geometry.py re-solves every question from its given numbers.
Source: Sebastian's own descriptions of each question type (Dec 20, from Meza's own questions and from memory; source
rule). Figures (rectangles, triangles, boxes, cylinders, cones, spheres, a circle in the xy-plane) are drawn in code as
plain SVG.

Skill 1, Area and volume (19 families). Sebastian's rule for most of them: "they give you two, figure out the odd one
out", so a family rotates which measures are given and which one is asked for.
    rect_measures, triangle_area, triangle_perimeter, two_rectangles, scale_factor, similar_perimeter,
    area_perimeter_expression, circle_measures, circle_three_points, cylinder_measures, cone_volume, sphere_volume,
    percent_radius_volume, prism_measures, cube_measures, dimension_expression, removed_area, similar_area,
    rect_percent_area

Answers with π: multiple-choice choices print as 36π (the coefficient is the number behind the choice); a grid-in asks
"The volume is kπ cubic centimeters. What is the value of k?", as the SAT does, so no one types π.

    python meza_math.py run --domain geometry --count 45     # free: no API calls
"""

from __future__ import annotations

import html
import math
import random
from fractions import Fraction

import meza_math as mm
from meza_math import MINUS, MathItem, num

DOMAIN = "Geometry and Trigonometry"
AREA = "Area and volume"
SKILLS = (AREA, "Lines, angles, and triangles", "Right triangles and trigonometry", "Circles")  # portal order
PI = "π"

# ----------------------------------------------------------------------------- variants and grid-ins

# family -> level -> [(variant, weight, chance it is a grid-in)]
VARIANTS: dict[str, dict[str, list[tuple[str, float, float]]]] = {}


def pick(rng: random.Random, family: str, level: str, fmt: str) -> tuple[str, str]:
    """Choose a variant for this slot, weighted by how often each comes in this format; a grid-in slot where no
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


def retry(make, rng: random.Random, *args):
    """Call make(rng, *args) until it returns a question (it returns None when its numbers don't work out)."""
    for _ in range(400):
        item = make(rng, *args)
        if item is not None:
            return item
    raise RuntimeError(f"{make.__name__}: no workable numbers in 400 tries")


# ----------------------------------------------------------------------------- items

UNITS = ["centimeters", "inches", "feet", "meters"]
SINGULAR = {"centimeters": "centimeter", "inches": "inch", "feet": "foot", "meters": "meter"}


def pi_text(k) -> str:
    """36 -> '36π'; 1 -> 'π' (a value inside a worked step)."""
    k = Fraction(k)
    return PI if k == 1 else f"{num(k)}{PI}"


def sq(fs: str) -> str:
    """'5' -> '5²', '1/5' -> '(1/5)²' (a factor inside a worked step)."""
    return f"({fs})²" if "/" in fs else f"{fs}²"


def cube(fs: str) -> str:
    return f"({fs})³" if "/" in fs else f"{fs}³"


def pn(v) -> str:
    """A coordinate inside arithmetic: 3 -> '3', -3 -> '(−3)'."""
    return num(v) if v >= 0 else f"({num(v)})"


def ask(fmt: str, what: str, units: str, pi: bool = False) -> str:
    """The question sentence: 'What is the volume of the cone, in cubic inches?' or, for a grid-in whose answer has π,
    'The volume of the cone is kπ cubic inches. What is the value of k?'"""
    if pi and fmt == "spr":
        return f"The {what} is k{PI} {units}. What is the value of k?"
    return f"What is the {what}, in {units}?"


def item(
    fam: str,
    level: str,
    fmt: str,
    variant: str,
    stem: str,
    answer,
    steps: list[str],
    mistakes,
    truth: dict,
    *,
    pi: bool = False,
    figure: str = "",
    fractions: bool = False,
    skill: str = AREA,
) -> MathItem | None:
    """A numeric question, or None when the numbers don't make a fair one: a positive answer, a grid-in that fits the
    SAT's 5 characters, and three real wrong answers for multiple choice (two for a grid-in's common wrong answers).
    Wrong answers are kept only when positive, new, whole beside a whole answer, and within a factor of 40 of it. With
    pi=True the numbers are coefficients of π (choices print as 36π)."""
    answer = Fraction(answer)
    if answer <= 0 or (fmt == "spr" and len(mm.spr_answer(answer)) > 5):
        return None
    whole = answer.denominator == 1 and not fractions
    seen, kept = {answer}, []
    for v, why in mistakes:
        v = Fraction(v)
        if v <= 0 or v in seen or (whole and v.denominator != 1) or not answer / 40 <= v <= answer * 40:
            continue
        seen.add(v)
        kept.append((v, why))
    if len(kept) < (3 if fmt == "mcq" else 2):
        return None
    it = MathItem(fam, skill, level, fmt, stem, answer, steps, kept, figure=figure, truth=truth, variant=variant)
    if pi:
        it.style = "pi"
    if not whole:
        it.fractions_ok = True
    return it


def text_item(fam, level, variant, stem, key, steps, wrong, truth, figure="", skill=AREA) -> MathItem | None:
    """Multiple choice whose choices are expressions."""
    seen, kept = {key}, []
    for text, why in wrong:
        if text not in seen:
            seen.add(text)
            kept.append((text, why))
    if len(kept) < 3:
        return None
    return MathItem(
        fam, skill, level, "mcq", stem, Fraction(0), steps, kept, key_text=key, figure=figure, truth=truth,
        variant=variant,
    )


# ----------------------------------------------------------------------------- figures (plain SVG)

INK = "#1f1f1f"


def _t(x, y, s, anchor="middle", size=14, italic=False) -> str:
    style = ' font-style="italic"' if italic else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}"{style} fill="{INK}">'
        f"{html.escape(str(s))}</text>"
    )


def _l(x1, y1, x2, y2, dash=False, w=1.6) -> str:
    d = ' stroke-dasharray="5 4"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-width="{w}"{d}/>'


def _right(x, y, ux, uy, vx, vy, s=10) -> str:
    """A right-angle mark at corner (x, y) between unit directions u and v."""
    p1 = (x + ux * s, y + uy * s)
    p2 = (x + ux * s + vx * s, y + uy * s + vy * s)
    p3 = (x + vx * s, y + vy * s)
    return (
        f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="none" '
        f'stroke="{INK}" stroke-width="1.2"/>'
    )


def _svg(w: int, h: int, body: list[str], label: str, note: bool = False) -> str:
    """Wrap a drawing; note=True adds the SAT's 'Note: Figure not drawn to scale.' under it."""
    hh = h + (24 if note else 0)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {hh}" width="{w}" height="{hh}" '
        f'font-family="Georgia, serif" font-size="14" role="img" aria-label="{html.escape(label)}">',
        '<rect width="100%" height="100%" fill="white"/>',
        *body,
    ]
    if note:
        out.append(_t(w / 2, hh - 8, "Note: Figure not drawn to scale.", size=12, italic=True))
    out.append("</svg>")
    return "".join(out)


def rect_fig(top: str, side: str, ratio: float = 1.6, inside: str = "") -> str:
    """A rectangle with its top side and right side labeled (either label may be empty)."""
    ratio = min(max(ratio, 1.0), 2.6)
    h = 110
    w = h * ratio
    x0, y0 = 40, 34
    body = [f'<rect x="{x0}" y="{y0}" width="{w:.1f}" height="{h}" fill="none" stroke="{INK}" stroke-width="1.8"/>']
    if top:
        body.append(_t(x0 + w / 2, y0 - 10, top))
    if side:
        body.append(_t(x0 + w + 10, y0 + h / 2 + 5, side, anchor="start"))
    if inside:
        body.append(_t(x0 + w / 2, y0 + h / 2 + 5, inside))
    return _svg(int(x0 + w + 110), int(y0 + h + 24), body, "A rectangle")


def two_rect_fig(left_area: str, right_area: str, left_bottom: str) -> str:
    """Rectangles A and B side by side, sharing their vertical side (the same width)."""
    x0, y0, h, wa, wb = 30, 30, 100, 150, 200
    body = [
        f'<rect x="{x0}" y="{y0}" width="{wa}" height="{h}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        f'<rect x="{x0 + wa}" y="{y0}" width="{wb}" height="{h}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        _t(x0 + wa / 2, y0 + 24, "A", italic=True),
        _t(x0 + wa + wb / 2, y0 + 24, "B", italic=True),
        _t(x0 + wa / 2, y0 + h / 2 + 14, left_area),
        _t(x0 + wa + wb / 2, y0 + h / 2 + 14, right_area),
        _t(x0 + wa / 2, y0 + h + 20, left_bottom),
    ]
    return _svg(x0 + wa + wb + 30, y0 + h + 30, body, "Two rectangles side by side", note=True)


def tri_fig(base: str, height: str) -> str:
    """A triangle with a dashed height from the top vertex to the base (right-angle mark), both labeled."""
    ax, bx, by, cx, cy = 20, 330, 170, 250, 40
    body = [
        f'<polygon points="{ax},{by} {bx},{by} {cx},{cy}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        _l(cx, cy, cx, by, dash=True, w=1.3),
        _right(cx, by, 1, 0, 0, -1),
        _t((ax + bx) / 2, by + 22, base),
        _t(cx - 6, (cy + by) / 2 + 22, height, anchor="end", size=13),
    ]
    return _svg(350, 200, body, "A triangle with its height", note=True)


def right_tri_fig(leg1: str, leg2: str, hyp: str) -> str:
    """A right triangle: bottom leg, left leg, and hypotenuse labeled."""
    x0, y0, x1, y1 = 50, 170, 280, 40  # right angle at (x0, y0); top at (x0, y1); right end at (x1, y0)
    body = [
        f'<polygon points="{x0},{y0} {x1},{y0} {x0},{y1}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        _right(x0, y0, 1, 0, 0, -1),
        _t((x0 + x1) / 2, y0 + 22, leg1),
        _t(x0 - 8, (y0 + y1) / 2 + 5, leg2, anchor="end"),
        _t((x0 + x1) / 2 + 14, (y0 + y1) / 2 - 6, hyp, anchor="start"),
    ]
    return _svg(330, 200, body, "A right triangle", note=True)


def box_fig(length: str, width: str, height: str) -> str:
    """A right rectangular prism drawn in perspective; hidden edges dashed."""
    x0, y0, a, b, d = 110, 70, 190, 110, 55  # front face (x0, y0) a wide, b tall; depth offset d up and right
    fx, fy = x0 + a, y0 + b
    body = [
        f'<rect x="{x0}" y="{y0}" width="{a}" height="{b}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        _l(x0, y0, x0 + d, y0 - d),
        _l(fx, y0, fx + d, y0 - d),
        _l(fx, fy, fx + d, fy - d),
        _l(x0 + d, y0 - d, fx + d, y0 - d),
        _l(fx + d, y0 - d, fx + d, fy - d),
        _l(x0, fy, x0 + d, fy - d, dash=True, w=1.1),
        _l(x0 + d, fy - d, fx + d, fy - d, dash=True, w=1.1),
        _l(x0 + d, y0 - d, x0 + d, fy - d, dash=True, w=1.1),
    ]
    if length:
        body.append(_t(x0 + a / 2, fy + 22, length))
    if height:
        body.append(_t(x0 - 8, y0 + b / 2 + 5, height, anchor="end"))
    if width:
        body.append(_t(fx + d / 2 + 10, fy - d / 2 + 14, width, anchor="start"))
    return _svg(int(fx + d + 90), int(fy + 34), body, "A right rectangular prism", note=True)


def _ellipse(cx, cy, rx, ry, front_only=False) -> str:
    """An ellipse; front_only draws the back half dashed (a hidden edge)."""
    if not front_only:
        return (
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
        )
    return (
        f'<path d="M {cx - rx} {cy} A {rx} {ry} 0 0 0 {cx + rx} {cy}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
        f'<path d="M {cx - rx} {cy} A {rx} {ry} 0 0 1 {cx + rx} {cy}" fill="none" stroke="{INK}" stroke-width="1.1" '
        'stroke-dasharray="5 4"/>'
    )


def cyl_fig(across: str, height: str, diameter: bool = False) -> str:
    """A right circular cylinder: the radius (or diameter) drawn on the top face and the height on the right."""
    cx, top, bot, rx, ry = 120, 56, 206, 80, 20
    body = [
        _ellipse(cx, top, rx, ry),
        _ellipse(cx, bot, rx, ry, front_only=True),
        _l(cx - rx, top, cx - rx, bot),
        _l(cx + rx, top, cx + rx, bot),
        f'<circle cx="{cx}" cy="{top}" r="2.5" fill="{INK}"/>',
    ]
    if diameter:
        body += [_l(cx - rx, top, cx + rx, top, w=1.3), _t(cx, top - ry - 6, across)]
    else:
        body += [_l(cx, top, cx + rx, top, w=1.3), _t(cx + rx / 2, top - ry - 6, across)]
    body.append(_t(cx + rx + 10, (top + bot) / 2 + 5, height, anchor="start"))
    return _svg(320, 236, body, "A right circular cylinder", note=True)


def cone_fig(across: str, height: str, diameter: bool = False) -> str:
    """A right circular cone with its dashed height and the base's radius (or diameter) labeled."""
    cx, apex, base, rx, ry = 170, 30, 200, 90, 22
    body = [
        _ellipse(cx, base, rx, ry, front_only=True),
        _l(cx - rx, base, cx, apex),
        _l(cx + rx, base, cx, apex),
        _l(cx, apex, cx, base, dash=True, w=1.2),
        _right(cx, base, 1, 0, 0, -1, s=9),
        f'<circle cx="{cx}" cy="{base}" r="2.5" fill="{INK}"/>',
        _t(cx - rx / 2 - 10, (apex + base) / 2 + 5, height, anchor="end"),
    ]
    if diameter:
        body += [_l(cx - rx, base, cx + rx, base, w=1.3), _t(cx + rx / 2, base + ry + 18, across)]
    else:
        body += [_l(cx, base, cx + rx, base, w=1.3), _t(cx + rx / 2 + 6, base + ry + 18, across)]
    return _svg(340, 250, body, "A right circular cone", note=True)


def sphere_fig(across: str, diameter: bool = False) -> str:
    """A sphere: its outline, a dashed equator, the center, and a labeled radius (or diameter)."""
    cx, cy, r = 130, 120, 90
    body = [
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
        _ellipse(cx, cy, r, 24, front_only=True),
        f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="{INK}"/>',
    ]
    if diameter:
        body += [_l(cx - r, cy, cx + r, cy, w=1.3), _t(cx, cy - 8, across)]
    else:
        body += [_l(cx, cy, cx + r, cy, w=1.3), _t(cx + r / 2, cy + 40, across)]
    return _svg(270, 240, body, "A sphere", note=True)


def circle_plane_fig(center: tuple[int, int], r: int, points: dict[str, tuple[int, int]]) -> str:
    """A circle in the xy-plane through labeled points, on a grid with square cells (so the circle looks round),
    numbered axes through the origin, and O at the origin."""
    h0, k0 = center
    x_min, x_max = min(-1, h0 - r - 2), max(1, h0 + r + 2)
    y_min, y_max = min(-1, k0 - r - 2), max(1, k0 + r + 2)
    cell = min(400 / (x_max - x_min), 400 / (y_max - y_min))
    L, T = 34, 24
    W, H = L + (x_max - x_min) * cell + 34, T + (y_max - y_min) * cell + 24

    def X(v):
        return L + (v - x_min) * cell

    def Y(v):
        return T + (y_max - v) * cell

    every = 1 if x_max - x_min <= 16 and y_max - y_min <= 16 else 2
    body = []
    for v in range(x_min, x_max + 1):
        body.append(f'<line x1="{X(v):.1f}" y1="{Y(y_min):.1f}" x2="{X(v):.1f}" y2="{Y(y_max):.1f}" stroke="#d4d4d4" stroke-width="1"/>')
    for v in range(y_min, y_max + 1):
        body.append(f'<line x1="{X(x_min):.1f}" y1="{Y(v):.1f}" x2="{X(x_max):.1f}" y2="{Y(v):.1f}" stroke="#d4d4d4" stroke-width="1"/>')
    body += [_l(X(x_min), Y(0), X(x_max), Y(0), w=1.5), _l(X(0), Y(y_min), X(0), Y(y_max), w=1.5)]
    for v in range(x_min + 1, x_max):
        if v and v % every == 0:
            body.append(_t(X(v), Y(0) + 15, num(v), size=11))
    for v in range(y_min + 1, y_max):
        if v and v % every == 0:
            body.append(_t(X(0) - 5, Y(v) + 4, num(v), anchor="end", size=11))
    body += [
        _t(X(x_max) - 4, Y(0) - 7, "x", anchor="end", italic=True),
        _t(X(0) + 7, Y(y_max) + 13, "y", anchor="start", italic=True),
        _t(X(0) - 5, Y(0) + 15, "O", anchor="end", size=12, italic=True),
        f'<circle cx="{X(h0):.1f}" cy="{Y(k0):.1f}" r="{r * cell:.1f}" fill="none" stroke="{INK}" stroke-width="1.8"/>',
    ]
    for name, (x, y) in points.items():
        dx, dy = x - h0, y - k0
        norm = math.hypot(dx, dy) or 1
        lx, ly = X(x) + dx / norm * 14, Y(y) - dy / norm * 14 + 5
        anchor = "start" if dx > 0.3 * norm else "end" if dx < -0.3 * norm else "middle"
        label = f"{name}({num(x)}, {num(y)})"
        wd = 8 * len(label)
        left = lx if anchor == "start" else lx - wd if anchor == "end" else lx - wd / 2
        body += [
            f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3.5" fill="{INK}"/>',
            f'<rect x="{left - 2:.1f}" y="{ly - 13:.1f}" width="{wd + 4}" height="17" fill="white" opacity="0.9"/>',
            _t(lx, ly, label, anchor=anchor, size=13),
        ]
    return _svg(int(W + 40), int(H), body, "A circle in the xy-plane through points A, B, and C")


# ----------------------------------------------------------------------------- 1. rectangles: the odd one out


def rect_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "rect_measures", level, fmt)
    return retry(_rect, rng, level, fmt, kind)


def _rect(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'it says the area, it says the perimeter, it says the length or the width, and you figure out the
    odd one out.' Easy: two sides -> area or perimeter, or area and length -> width. Medium: perimeter and one side ->
    the other side or the area; area and length -> perimeter. Hard: area and perimeter -> a side; or the length is
    c more than the width and the area is given -> the perimeter."""
    fam = "rect_measures"
    u = rng.choice(UNITS)
    L = rng.randint(5, 18)
    W = rng.randint(3, L - 1)
    A, P = L * W, 2 * (L + W)
    truth = {"kind": kind, "L": L, "W": W, "A": A, "P": P}
    if kind == "LW_A":
        stem = f"The rectangle shown has a length of {L} {u} and a width of {W} {u}. " + ask(
            fmt, "area of the rectangle", f"square {u}"
        )
        steps = [f"Area = length × width = {L} × {W} = {A} square {u}."]
        wrong = [
            (P, "this is the perimeter, 2(length + width), not the area"),
            (L + W, "this adds the length and the width"),
            (Fraction(A, 2), "this takes half of length × width, the area formula for a triangle"),
            (2 * A, "this doubles length × width"),
        ]
        fig = rect_fig(f"{L} {u}", f"{W} {u}", L / W)
        return item(fam, level, fmt, kind, stem, A, steps, wrong, truth, figure=fig)
    if kind == "LW_P":
        stem = f"The rectangle shown has a length of {L} {u} and a width of {W} {u}. " + ask(
            fmt, "perimeter of the rectangle", u
        )
        steps = [f"Perimeter = 2(length + width) = 2({L} + {W}) = {P} {u}."]
        wrong = [
            (A, "this is the area, length × width, not the perimeter"),
            (L + W, "this counts each side once: a rectangle has two lengths and two widths"),
            (2 * L + W, "this counts the width only once"),
            (L + 2 * W, "this counts the length only once"),
        ]
        fig = rect_fig(f"{L} {u}", f"{W} {u}", L / W)
        return item(fam, level, fmt, kind, stem, P, steps, wrong, truth, figure=fig)
    if kind == "AL_W":
        stem = f"A rectangle has an area of {A} square {u} and a length of {L} {u}. " + ask(
            fmt, "width of the rectangle", u
        )
        steps = [f"Area = length × width, so {A} = {L} × width.", f"Width = {A} ÷ {L} = {W} {u}."]
        wrong = [
            (A - L, f"this subtracts the length from the area instead of dividing ({A} {MINUS} {L})"),
            (Fraction(A, 2) - L, "this treats the area as a perimeter: half of it minus the length"),
            (2 * W, "this doubles the width, as if the area were half of length × width"),
            (L, "this is the length, the side that was given"),
        ]
        return item(fam, level, fmt, kind, stem, W, steps, wrong, truth)
    if kind == "PL_W":
        stem = f"A rectangle has a perimeter of {P} {u} and a length of {L} {u}. " + ask(
            fmt, "width of the rectangle", u
        )
        steps = [
            f"Perimeter = 2(length + width), so length + width = {P} ÷ 2 = {P // 2}.",
            f"Width = {P // 2} {MINUS} {L} = {W} {u}.",
        ]
        wrong = [
            (P - 2 * L, f"this subtracts both lengths but doesn't divide the {P - 2 * L} between the two widths"),
            (P - L, "this subtracts the length only once and doesn't halve"),
            (Fraction(P - L, 2), "this subtracts one length, then halves, but there are two lengths"),
            (Fraction(P, L), "this divides the perimeter by the length, as if the perimeter were an area"),
        ]
        return item(fam, level, fmt, kind, stem, W, steps, wrong, truth)
    if kind == "PW_A":
        stem = f"A rectangle has a perimeter of {P} {u} and a width of {W} {u}. " + ask(
            fmt, "area of the rectangle", f"square {u}"
        )
        steps = [
            f"Length + width = {P} ÷ 2 = {P // 2}, so the length is {P // 2} {MINUS} {W} = {L} {u}.",
            f"Area = {L} × {W} = {A} square {u}.",
        ]
        wrong = [
            (L, "this is the length; the question asks for the area"),
            ((P - 2 * W) * W, "this uses perimeter minus two widths as the length, without halving"),
            (Fraction(P, 2) * W, "this uses half the perimeter as the length"),
            ((P - W) * W, "this subtracts one width from the perimeter and uses that as the length"),
        ]
        return item(fam, level, fmt, kind, stem, A, steps, wrong, truth)
    if kind == "AL_P":
        stem = f"A rectangle has an area of {A} square {u} and a length of {L} {u}. " + ask(
            fmt, "perimeter of the rectangle", u
        )
        steps = [f"Width = {A} ÷ {L} = {W} {u}.", f"Perimeter = 2({L} + {W}) = {P} {u}."]
        wrong = [
            (L + W, "this is length + width, only half the perimeter"),
            (W, "this is the width; the question asks for the perimeter"),
            (2 * L + W, "this counts the width only once"),
            (2 * (A + L), "this adds the area and the length instead of the two sides"),
        ]
        return item(fam, level, fmt, kind, stem, P, steps, wrong, truth)
    if kind == "AP_side":
        longer = rng.random() < 0.5
        side, other = (L, W) if longer else (W, L)
        which = "longer" if longer else "shorter"
        stem = (
            f"A rectangle has an area of {A} square {u} and a perimeter of {P} {u}. "
            + ask(fmt, f"length of the {which} side of the rectangle", u)
        )
        steps = [
            f"Length + width = {P} ÷ 2 = {P // 2}, and length × width = {A}.",
            f"Find two numbers that add to {P // 2} and multiply to {A}: {L} and {W}.",
            f"The {which} side is {side} {u}.",
        ]
        wrong = [
            (other, f"this is the {'shorter' if longer else 'longer'} side"),
            (Fraction(P, 2), "this is length + width, half the perimeter"),
            (Fraction(P, 4), "this treats the rectangle as a square (perimeter ÷ 4)"),
            (Fraction(A, Fraction(P, 2)), "this divides the area by half the perimeter"),
            (A - P, "this subtracts the perimeter from the area"),
        ]
        truth["ask"] = which
        return item(fam, level, fmt, kind, stem, side, steps, wrong, truth)
    # rel_A_P: the length is c more than the width; the area is given; the perimeter is asked for
    c = L - W
    stem = (
        f"The length of a rectangle is {c} {SINGULAR[u] if c == 1 else u} longer than its width. The area of the rectangle is {A} square {u}. "
        + ask(fmt, "perimeter of the rectangle", u)
    )
    steps = [
        f"Let the width be w. Then w(w + {c}) = {A}.",
        f"Try whole numbers (or factor): {W} × {L} = {A}, so the width is {W} {u} and the length is {L} {u}.",
        f"Perimeter = 2({L} + {W}) = {P} {u}.",
    ]
    wrong = [
        (L + W, "this is length + width, only half the perimeter"),
        (L, "this is the length"),
        (W, "this is the width"),
        (2 * (W + c), "this doubles the length and forgets the widths"),
        (4 * W + c, "this adds the extra length only once"),
    ]
    return item(fam, level, fmt, kind, stem, P, steps, wrong, truth)


VARIANTS["rect_measures"] = {
    "easy": [("LW_A", 1, 0.25), ("LW_P", 1, 0.25), ("AL_W", 1, 0.25)],
    "medium": [("PL_W", 1, 0.3), ("PW_A", 1, 0.3), ("AL_P", 1, 0.3)],
    "hard": [("AP_side", 1, 0.3), ("rel_A_P", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 2. area of a triangle


def triangle_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "triangle_area", level, fmt)
    return retry(_tri_area, rng, level, fmt, kind)


def _tri_area(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Easy: base and height -> area. Medium: area and base -> height; or a right triangle with its hypotenuse
    labeled too (the legs are the base and height). Hard: the base is k times the height and the area is given ->
    the base."""
    fam = "triangle_area"
    u = rng.choice(UNITS)
    if kind == "bh_A":
        b, h = rng.randint(4, 20), rng.randint(3, 16)
        if b * h % 2 or b == h:
            return None
        A = Fraction(b * h, 2)
        stem = f"In the triangle shown, the base is {b} {u} and the height is {h} {u}. " + ask(
            fmt, "area of the triangle", f"square {u}"
        )
        steps = [f"Area = ½ × base × height = ½ × {b} × {h} = {num(A)} square {u}."]
        wrong = [
            (b * h, "this forgets the ½ in the formula"),
            (b + h, "this adds the base and the height"),
            (Fraction(b * h, 4), "this halves twice"),
            (2 * (b + h), "this treats the triangle as a rectangle and finds a perimeter"),
        ]
        truth = {"kind": kind, "b": b, "h": h}
        return item(fam, level, fmt, kind, stem, A, steps, wrong, truth, figure=tri_fig(f"{b} {u}", f"{h} {u}"))
    if kind == "Ab_h":
        b, h = rng.randint(4, 20), rng.randint(3, 18)
        if b * h % 2 or b == h:
            return None
        A = b * h // 2
        stem = f"A triangle has an area of {A} square {u} and a base of {b} {u}. " + ask(
            fmt, "height of the triangle", u
        )
        steps = [f"Area = ½ × base × height, so {A} = ½ × {b} × height.", f"Height = 2 × {A} ÷ {b} = {h} {u}."]
        wrong = [
            (Fraction(A, b), "this forgets the ½: it divides the area by the base without doubling"),
            (2 * A - b, "this doubles the area, then subtracts the base instead of dividing"),
            (A - b, "this subtracts the base from the area"),
            (Fraction(4 * A, b), "this doubles twice"),
        ]
        truth = {"kind": kind, "A": A, "b": b, "h": h}
        return item(fam, level, fmt, kind, stem, h, steps, wrong, truth)
    if kind == "right_legs":
        a, b, c = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17), (12, 16, 20), (7, 24, 25)])
        if rng.random() < 0.5:
            a, b = b, a
        A = Fraction(a * b, 2)
        stem = "The right triangle shown has side lengths in " + u + ". " + ask(fmt, "area of the triangle", f"square {u}")
        steps = [
            "In a right triangle, the two legs (the sides that meet at the right angle) are a base and a height.",
            f"Area = ½ × {a} × {b} = {num(A)} square {u}.",
        ]
        wrong = [
            (a * b, "this forgets the ½"),
            (Fraction(a * c, 2), f"this uses the hypotenuse ({c}) as the height"),
            (Fraction(b * c, 2), f"this uses the hypotenuse ({c}) as the base"),
            (a + b + c, "this is the perimeter"),
        ]
        truth = {"kind": kind, "a": a, "b": b, "c": c}
        fig = right_tri_fig(str(a), str(b), str(c))
        return item(fam, level, fmt, kind, stem, A, steps, wrong, truth, figure=fig)
    # rel: base = k × height, area given -> base
    k, h = rng.choice([2, 3, 4]), rng.randint(3, 12)
    b = k * h
    A = Fraction(b * h, 2)
    if A.denominator != 1:
        return None
    stem = (
        f"The base of a triangle is {k} times its height. The area of the triangle is {num(A)} square {u}. "
        + ask(fmt, "length of the base of the triangle", u)
    )
    steps = [
        f"Let the height be h. Then the base is {k}h, and ½ × {k}h × h = {num(A)}.",
        f"So {num(Fraction(k, 2))}h² = {num(A)}, h² = {h * h}, and h = {h}.",
        f"The base is {k} × {h} = {b} {u}.",
    ]
    wrong = [
        (h, "this is the height; the question asks for the base"),
        (Fraction(2 * A, k), "this finds h² and stops before taking the square root"),
        (2 * A, "this doubles the area and stops"),
        (k * Fraction(int(math.isqrt(int(A // k))) if (A / k).denominator == 1 and math.isqrt(int(A / k)) ** 2 == A / k else 0),
         "this forgets the ½ in the area formula"),
    ]
    truth = {"kind": kind, "k": k, "A": A, "b": b, "h": h}
    return item(fam, level, fmt, kind, stem, b, steps, wrong, truth)


VARIANTS["triangle_area"] = {
    "easy": [("bh_A", 1, 0.3)],
    "medium": [("Ab_h", 1, 0.3), ("right_legs", 1, 0.2)],
    "hard": [("rel", 1, 0.4)],
}


# ----------------------------------------------------------------------------- 3. perimeter of a triangle


def triangle_perimeter(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "triangle_perimeter", level, fmt)
    return retry(_tri_per, rng, level, fmt, kind)


def _tri_per(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'perimeter of the triangle, they give you two sides, you've got to figure out the last one.' Easy:
    three sides from the perimeter and two sides. Medium: an isosceles triangle, the perimeter and the base -> each
    equal side (or a leg -> the base). Hard: sides written with x and the perimeter -> the longest side."""
    fam = "triangle_perimeter"
    u = rng.choice(UNITS)
    if kind == "two_sides":
        a, b = rng.randint(5, 20), rng.randint(5, 20)
        c = rng.randint(abs(a - b) + 2, a + b - 2)
        if len({a, b, c}) < 3:
            return None
        P = a + b + c
        stem = f"A triangle has a perimeter of {P} {u}. Two of its sides are {a} {u} and {b} {u} long. " + ask(
            fmt, "length of the third side", u
        )
        steps = [f"The perimeter is the sum of the three sides: {a} + {b} + third side = {P}.", f"Third side = {P} {MINUS} {a} {MINUS} {b} = {c} {u}."]
        wrong = [
            (P - a, f"this subtracts only {a}"),
            (P - b, f"this subtracts only {b}"),
            (a + b, "this adds the two given sides"),
            (Fraction(P, 3), "this divides the perimeter by 3, as if all sides were equal"),
        ]
        truth = {"kind": kind, "P": P, "a": a, "b": b}
        return item(fam, level, fmt, kind, stem, c, steps, wrong, truth)
    if kind == "isosceles":
        leg, base = rng.randint(6, 22), rng.randint(4, 20)
        if base >= 2 * leg or base == leg:
            return None
        P = 2 * leg + base
        if rng.random() < 0.5:
            stem = (
                f"An isosceles triangle has two sides of equal length and a third side, its base, that is {base} {u} "
                f"long. The perimeter of the triangle is {P} {u}. " + ask(fmt, "length of each of the equal sides", u)
            )
            steps = [f"The two equal sides add to {P} {MINUS} {base} = {P - base}.", f"Each is {P - base} ÷ 2 = {leg} {u}."]
            wrong = [
                (P - base, "this is both equal sides together; it still needs halving"),
                (Fraction(P, 3), "this divides the perimeter by 3, as if all sides were equal"),
                (Fraction(P - base, 3), "this divides the two equal sides by 3"),
                (P - 2 * base, "this subtracts the base twice"),
            ]
            truth = {"kind": kind, "ask": "leg", "P": P, "base": base, "leg": leg}
            return item(fam, level, fmt, kind, stem, leg, steps, wrong, truth)
        stem = (
            f"An isosceles triangle has two sides that are each {leg} {u} long. The perimeter of the triangle is {P} "
            f"{u}. " + ask(fmt, "length of the third side", u)
        )
        steps = [f"The two equal sides add to 2 × {leg} = {2 * leg}.", f"The third side is {P} {MINUS} {2 * leg} = {base} {u}."]
        wrong = [
            (P - leg, "this subtracts only one of the equal sides"),
            (Fraction(P - leg, 2), "this subtracts one side and halves, as if the third side came twice"),
            (Fraction(P, 3), "this divides the perimeter by 3, as if all sides were equal"),
            (2 * leg, "this is the two equal sides together"),
        ]
        truth = {"kind": kind, "ask": "base", "P": P, "base": base, "leg": leg}
        return item(fam, level, fmt, kind, stem, base, steps, wrong, truth)
    # expressions: sides x, x + p, qx - r (in some order); perimeter -> the longest side
    x = rng.randint(4, 14)
    p, q, r = rng.randint(2, 9), rng.choice([2, 3]), rng.randint(1, 6)
    sides = [x, x + p, q * x - r]
    if len(set(sides)) < 3 or min(sides) <= 0 or max(sides) * 2 >= sum(sides):
        return None
    P = sum(sides)
    texts = ["x", f"x + {p}", f"{q}x {MINUS} {r}"]
    order = list(range(3))
    rng.shuffle(order)
    longest = max(sides)
    stem = (
        f"The lengths of the sides of a triangle, in {u}, are {texts[order[0]]}, {texts[order[1]]}, and "
        f"{texts[order[2]]}. The perimeter of the triangle is {P} {u}. " + ask(fmt, "length of the longest side", u)
    )
    steps = [
        f"Add the sides: x + (x + {p}) + ({q}x {MINUS} {r}) = {q + 2}x + {p - r} = {P}.".replace("+ -", f"{MINUS} "),
        f"So {q + 2}x = {P - (p - r)} and x = {x}.",
        f"The sides are {x}, {x + p}, and {q * x - r}; the longest is {longest} {u}.",
    ]
    others = sorted(set(sides) - {longest})
    wrong = [
        (x, "this is the value of x, not a side"),
        (others[-1], "this is another side, not the longest"),
        (others[0], "this is the shortest side"),
        (Fraction(P, 3), "this divides the perimeter by 3"),
    ]
    truth = {"kind": kind, "x": x, "p": p, "q": q, "r": r, "P": P}
    return item(fam, level, fmt, kind, stem, longest, steps, wrong, truth)


VARIANTS["triangle_perimeter"] = {
    "easy": [("two_sides", 1, 0.3)],
    "medium": [("isosceles", 1, 0.3)],
    "hard": [("expressions", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 4. two rectangles


def two_rectangles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "two_rectangles", level, fmt)
    return retry(_two_rect, rng, level, fmt, kind)


def _two_rect(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'gives the areas of two rectangles, then the length of one of the sides of one of the rectangles,
    and you figure out the longer or the shorter side of the other one.' Easy (drawn) and medium (words): the two
    rectangles share a width. Hard: the length of one is the width of the other."""
    fam = "two_rectangles"
    u = rng.choice(UNITS)
    if kind == "same_width":
        w = rng.randint(3, 9)
        la, lb = rng.randint(w + 1, 16), rng.randint(w + 1, 20)
        if la == lb:
            return None
        aa, ab = la * w, lb * w
        if level == "easy":
            stem = (
                f"Rectangles A and B shown have the same width. The area of rectangle A is {aa} square {u}, and the "
                f"area of rectangle B is {ab} square {u}. Rectangle A has a length of {la} {u}. "
                + ask(fmt, "length of rectangle B", u)
            )
            fig = two_rect_fig(f"Area = {aa}", f"Area = {ab}", f"{la} {u}")
        else:  # medium: one more step, B's perimeter
            stem = (
                f"Rectangles A and B have the same width. Rectangle A has an area of {aa} square {u} and a length of "
                f"{la} {u}. Rectangle B has an area of {ab} square {u}. " + ask(fmt, "perimeter of rectangle B", u)
            )
            pb = 2 * (lb + w)
            steps = [
                f"The shared width is {aa} ÷ {la} = {w} {u}.",
                f"Rectangle B's length is {ab} ÷ {w} = {lb} {u}.",
                f"Perimeter of B = 2({lb} + {w}) = {pb} {u}.",
            ]
            wrong = [
                (lb, "this is B's length; the question asks for its perimeter"),
                (lb + w, "this is length + width, only half the perimeter"),
                (2 * (la + w), "this is the perimeter of rectangle A"),
                (2 * lb + w, "this counts the width only once"),
                (ab, "this is B's area"),
            ]
            truth = {"kind": kind, "aa": aa, "ab": ab, "la": la, "w": w, "lb": lb, "ask": "perimeter"}
            return item(fam, level, fmt, kind, stem, pb, steps, wrong, truth)
        steps = [f"The shared width is {aa} ÷ {la} = {w} {u}.", f"Rectangle B's length is {ab} ÷ {w} = {lb} {u}."]
        wrong = [
            (w, "this is the shared width"),
            (abs(ab - aa), "this is the difference of the two areas"),
            (Fraction(abs(ab - aa), w), "this is how much longer or shorter B is than A, not B's length"),
            (Fraction(ab, la), f"this divides B's area by A's length ({la}) instead of by the shared width"),
            (ab - la, "this subtracts A's length from B's area"),
        ]
        truth = {"kind": kind, "aa": aa, "ab": ab, "la": la, "w": w, "lb": lb}
        return item(fam, level, fmt, kind, stem, lb, steps, wrong, truth, figure=fig)
    # chain: P's length is Q's width
    wp = rng.randint(2, 8)
    lp = rng.randint(wp + 1, 12)
    other = rng.randint(2, 18)
    if other == lp:
        return None
    ap, aq = lp * wp, lp * other
    longer = other > lp
    stem = (
        f"Rectangle P has an area of {ap} square {u} and a width of {wp} {u}. The length of rectangle P is equal to "
        f"one side of rectangle Q, and the area of rectangle Q is {aq} square {u}. "
        + ask(fmt, f"length of the {'longer' if longer else 'shorter'} side of rectangle Q", u)
    )
    steps = [
        f"Rectangle P's length is {ap} ÷ {wp} = {lp} {u}, so one side of Q is {lp} {u}.",
        f"Q's other side is {aq} ÷ {lp} = {other} {u}.",
        f"The {'longer' if longer else 'shorter'} side of Q is {other} {u}.",
    ]
    wrong = [
        (lp, f"this is the side Q shares with P, which is the {'shorter' if longer else 'longer'} side of Q"),
        (Fraction(aq, wp), "this divides Q's area by P's width instead of by P's length"),
        (abs(aq - ap), "this is the difference of the two areas"),
        (wp, "this is P's width"),
        (lp + other, "this adds Q's two sides"),
    ]
    truth = {"kind": kind, "ap": ap, "wp": wp, "aq": aq, "lp": lp, "other": other}
    return item(fam, level, fmt, kind, stem, other, steps, wrong, truth)


VARIANTS["two_rectangles"] = {
    "easy": [("same_width", 1, 0.25)],
    "medium": [("same_width", 1, 0.3)],
    "hard": [("chain", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 5. scale factor: n times bigger


def scale_factor(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "scale_factor", level, fmt)
    return retry(_scale, rng, level, fmt, kind)


SHAPES_2D = ["triangle", "rectangle", "parallelogram", "trapezoid", "rhombus", "pentagon", "hexagon", "square"]


def _scale(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'the side lengths are a multiple, 5 times bigger or 1/5 the size of the other side lengths; the
    perimeter or area is n times bigger or smaller than the other one. What's the value of n?' Easy: perimeter (n = k).
    Medium: area (n = k²). Hard: volume (k³), sides 1/k with area 1/k², or the reverse (area n times -> sides)."""
    fam = "scale_factor"
    shape = rng.choice(SHAPES_2D)
    k = rng.choice([2, 3, 4, 5, 6, 10])
    small = kind in ("perimeter_small", "area_small")
    f = Fraction(1, k) if small else Fraction(k)
    fs = f"1/{k}" if small else str(k)
    if kind.startswith("perimeter"):
        stem = (
            f"Each side of {shape} B is {fs} {'the length of' if small else 'times the length of'} the corresponding "
            f"side of {shape} A. The perimeter of {shape} B is n times the perimeter of {shape} A. What is the value "
            "of n?"
        )
        ans = f
        steps = [
            f"Every side is multiplied by {fs}, so the sum of the sides (the perimeter) is multiplied by {fs} too.",
            f"n = {fs}.",
        ]
        wrong = [
            (f * f, f"this is {sq(fs)}, the factor for area"),
            (f * 4, "this multiplies by the number of sides of a square"),
            (f * 2, "this doubles the factor"),
            (1 / f, "this is the factor the other way round"),
        ]
        truth = {"kind": kind, "f": f, "power": 1}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=small)
    if kind.startswith("area"):
        stem = (
            f"Each side of {shape} B is {fs} {'the length of' if small else 'times the length of'} the corresponding "
            f"side of {shape} A. The area of {shape} B is n times the area of {shape} A. What is the value of n?"
        )
        ans = f * f
        steps = [
            f"Area uses two lengths multiplied together, so each length's factor of {fs} counts twice.",
            f"n = {sq(fs)} = {num(ans)}.",
        ]
        wrong = [
            (f, f"this is the factor for the sides (and perimeter), not the area"),
            (2 * f, f"this doubles {fs} instead of squaring it"),
            (f * f * f, f"this is {cube(fs)}, the factor for volume"),
            (1 / (f * f), "this is the factor the other way round"),
        ]
        truth = {"kind": kind, "f": f, "power": 2}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=small)
    if kind == "cube_sa":  # Sebastian: one cube's edge is 4 times (or 1/4) the other's; surface area is n times
        k = rng.choice([2, 3, 4, 5, 6])
        tiny = rng.random() < 0.4
        f = Fraction(1, k) if tiny else Fraction(k)
        fs = f"1/{k}" if tiny else str(k)
        stem = (
            f"The edge length of cube B is {fs} {'the edge length' if tiny else 'times the edge length'} of cube A. "
            "The surface area of cube B is n times the surface area of cube A. What is the value of n?"
        )
        steps = [
            "Surface area is 6 × edge², so it changes by the square of the edge's factor.",
            f"n = {sq(fs)} = {num(f * f)}.",
        ]
        wrong = [
            (f, f"this is the factor for the edge length, not the surface area"),
            (6 * f, "this multiplies the factor by the 6 faces"),
            (f**3, f"this is {cube(fs)}, the factor for volume"),
            (6 * f * f, "this multiplies by 6 again; both cubes have 6 faces, so the 6 cancels"),
            (2 * f, f"this doubles {fs} instead of squaring it"),
        ]
        truth = {"kind": kind, "f": f, "power": 2}
        return item(fam, level, fmt, kind, stem, f * f, steps, wrong, truth, fractions=tiny)
    if kind == "volume":
        k = rng.choice([2, 3, 4, 5])
        solid = rng.choice(["cube", "right rectangular prism", "right circular cylinder", "sphere"])
        what = "Each dimension" if solid != "sphere" else "The radius"
        stem = (
            f"{what} of {solid} B is {k} times {'the corresponding dimension' if solid != 'sphere' else 'the radius'} "
            f"of {solid} A. The volume of {solid} B is n times the volume of {solid} A. What is the value of n?"
        )
        ans = Fraction(k**3)
        steps = [
            "Volume multiplies three lengths together, so the factor counts three times.",
            f"n = {k}³ = {k**3}.",
        ]
        wrong = [
            (k * k, f"this is {k}², the factor for area"),
            (3 * k, f"this multiplies {k} by 3 instead of cubing it"),
            (k, f"this is the factor for the lengths only"),
            (k**4, "this uses one power too many"),
        ]
        truth = {"kind": kind, "f": Fraction(k), "power": 3}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    # reverse: area is m² times -> sides m times
    m = rng.choice([2, 3, 4, 5, 6, 7, 8])
    stem = (
        f"{shape.capitalize()}s A and B are similar. The area of {shape} B is {m * m} times the area of {shape} A. "
        f"Each side of {shape} B is n times the length of the corresponding side of {shape} A. What is the value of n?"
    )
    steps = [f"The area factor is the side factor squared: n² = {m * m}.", f"n = √{m * m} = {m}."]
    wrong = [
        (m * m, "this is the area factor; the sides grow by its square root"),
        (Fraction(m * m, 2), "this halves the area factor instead of taking the square root"),
        (Fraction(m * m, 4), "this divides by 4, as if each of a square's four sides took a share"),
        (m * m * m, "this cubes the side factor"),
    ]
    truth = {"kind": kind, "area_factor": m * m}
    return item(fam, level, fmt, kind, stem, m, steps, wrong, truth)


VARIANTS["scale_factor"] = {
    "easy": [("perimeter_big", 1, 0.3), ("perimeter_small", 0.6, 0.3)],
    "medium": [("area_big", 1, 0.3), ("area_small", 0.6, 0.3), ("cube_sa", 0.8, 0.3)],
    "hard": [("volume", 1, 0.3), ("reverse", 1, 0.3), ("area_small", 0.5, 0.3), ("cube_sa", 0.5, 0.3)],
}


# ----------------------------------------------------------------------------- 6. similar triangles and perimeter


def similar_perimeter(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "similar_perimeter", level, fmt)
    return retry(_sim_per, rng, level, fmt, kind)


def _sim_per(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give the perimeter of two triangles and a corresponding side ... you have to figure out the
    corresponding side for the similar triangle.' Easy: the larger triangle's side from a whole-number scale. Medium:
    the scale is a fraction (3/2, 5/3), or the side asked for is on the smaller triangle. Hard: one triangle's three
    sides are given instead of its perimeter, so the student adds them first."""
    fam = "similar_perimeter"
    base = rng.choice([(3, 4, 5), (4, 5, 6), (5, 6, 7), (2, 3, 4), (5, 7, 8), (6, 7, 9)])
    if kind == "whole":
        k, s = rng.choice([2, 3, 4]), rng.randint(1, 3)
        abc = [x * s for x in base]
        r = Fraction(k)
    else:
        num_, den = rng.choice([(3, 2), (5, 2), (5, 3), (4, 3), (7, 4)])
        s = den * rng.randint(1, 2)
        abc = [x * s for x in base]
        r = Fraction(num_, den)
    rng.shuffle(abc)
    def_ = [x * r for x in abc]
    if any(v.denominator != 1 for v in def_):
        return None
    p1, p2 = sum(abc), sum(def_)
    names = [("AB", "DE"), ("BC", "EF"), ("AC", "DF")]
    i = rng.randrange(3)
    small_to_big = kind != "to_small"
    given_side, ans_side = (abc[i], def_[i]) if small_to_big else (def_[i], abc[i])
    g_name, a_name = (names[i][0], names[i][1]) if small_to_big else (names[i][1], names[i][0])
    if kind == "sides":
        d_txt = ", ".join(f"{n2} = {num(v)}" for (_, n2), v in zip(names, def_, strict=True))
        stem = (
            f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. "
            f"The perimeter of triangle ABC is {num(p1)}. In triangle DEF, {d_txt}. "
            f"What is the length of {names[i][0]}?"
        )
        ans = abc[i]
        steps = [
            f"The perimeter of DEF is {' + '.join(num(v) for v in def_)} = {num(p2)}.",
            f"The scale from DEF to ABC is {num(p1)}/{num(p2)} = {num(Fraction(p1, p2))}.",
            f"{names[i][0]} corresponds to {names[i][1]}: {num(def_[i])} × {num(Fraction(p1, p2))} = {num(ans)}.",
        ]
        wrong = [
            (def_[i] * Fraction(p2, p1), "this uses the scale the wrong way round"),
            (def_[i], f"this is the length of {names[i][1]}, the matching side in the other triangle"),
            (Fraction(p1, 3), "this divides ABC's perimeter by 3, as if all sides were equal"),
            (def_[i] - (p2 - p1) if p2 > p1 else def_[i] + (p1 - p2), "this adds or subtracts the difference of the "
             "perimeters instead of scaling"),
        ]
        truth = {"kind": kind, "p1": p1, "def": def_, "i": i}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=ans.denominator != 1)
    pa, pb = (p1, p2) if small_to_big else (p2, p1)
    stem = (
        f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. The "
        f"perimeter of triangle ABC is {num(p1)}, and the perimeter of triangle DEF is {num(p2)}. "
        f"If {g_name} = {num(given_side)}, what is the length of {a_name}?"
    )
    factor = Fraction(pb, pa)
    steps = [
        f"Corresponding sides grow by the same factor as the perimeters: {num(pb)}/{num(pa)} = {num(factor)}.",
        f"{a_name} = {num(given_side)} × {num(factor)} = {num(ans_side)}.",
    ]
    wrong = [
        (given_side / factor, "this uses the scale factor the wrong way round"),
        (given_side + (pb - pa), "this adds the difference of the perimeters instead of scaling"),
        (factor, "this is the scale factor itself"),
        (given_side * factor * factor, "this squares the scale factor, as for areas"),
        (given_side, f"this is the length of {g_name}, the matching side in the other triangle"),
        (given_side - (pb - pa) if pb > pa else given_side + (pa - pb), "this moves the side by the difference of "
         "the perimeters in the wrong direction"),
        (Fraction(pb, 3), "this divides the other perimeter by 3, as if all three sides were equal"),
    ]
    truth = {"kind": kind, "p_from": pa, "p_to": pb, "side": given_side}
    return item(fam, level, fmt, kind, stem, ans_side, steps, wrong, truth, fractions=ans_side.denominator != 1)


VARIANTS["similar_perimeter"] = {
    "easy": [("whole", 1, 0.3)],
    "medium": [("fraction", 1, 0.3), ("to_small", 1, 0.3)],
    "hard": [("sides", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 7. which expression is the area?


def area_perimeter_expression(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "area_perimeter_expression", level, "mcq")
    return retry(_expr, rng, level, kind)


def _poly(a: int, b: int, c: int, v: str = "x") -> str:
    """a v² + b v + c, SAT style ('2x² + 7x + 3', 'x² − 9')."""
    parts = []
    for coef, power in ((a, 2), (b, 1), (c, 0)):
        if coef == 0:
            continue
        mag = abs(coef)
        body = (
            (f"{'' if mag == 1 else mag}{v}²" if power == 2 else f"{'' if mag == 1 else mag}{v}" if power == 1 else str(mag))
        )
        if not parts:
            parts.append(("-" if coef < 0 else "") + body)
        else:
            parts.append((f" {MINUS} " if coef < 0 else " + ") + body)
    return "".join(parts).replace("-", MINUS) if parts else "0"


def _expr(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """'Which expression represents the area (or the perimeter)?' Easy: a rectangle x by x + c. Medium: the length
    is m more than k times the width w (perimeter), or a square with side s + c (area). Hard: a triangle with base kx
    and height x + c (area), or a rectangle with both sides in terms of x."""
    fam = "area_perimeter_expression"
    c = rng.randint(2, 9)
    if kind == "rect_area":
        stem = f"A rectangle has a width of x inches and a length of (x + {c}) inches. Which expression represents the area of the rectangle, in square inches?"
        key = _poly(1, c, 0)
        wrong = [
            (_poly(0, 4, 2 * c), "this is the perimeter, 2(x + x + " + str(c) + ")"),
            (_poly(0, 2, c), "this adds the width and the length instead of multiplying"),
            (_poly(1, 0, c), "this multiplies x by x but adds " + str(c) + " instead of multiplying it by x"),
            (_poly(1, 0, c * c), "this squares both parts separately"),
        ]
        steps = [f"Area = width × length = x(x + {c}) = {key}."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": c})
    if kind == "rect_perimeter":
        k = rng.choice([2, 3, 4])
        stem = (
            f"The length of a rectangle is {c} meters more than {k} times its width, w meters. Which expression "
            "represents the perimeter of the rectangle, in meters?"
        )
        key = _poly(0, 2 * k + 2, 2 * c, "w")
        wrong = [
            (_poly(0, k + 1, c, "w"), "this is length + width, only half the perimeter"),
            (_poly(k, c, 0, "w"), "this is the area, w(" + f"{k}w + {c})"),
            (_poly(0, 2 * k + 2, c, "w"), f"this doubles the w terms but adds {c} only once"),
            (_poly(0, 2 * k + 1, 2 * c, "w"), "this counts the width only once"),
        ]
        steps = [
            f"The length is {k}w + {c}.",
            f"Perimeter = 2(length + width) = 2({k}w + {c} + w) = 2({k + 1}w + {c}) = {key}.",
        ]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "k": k, "c": c})
    if kind == "square_area":
        stem = f"Each side of a square is (s + {c}) centimeters long. Which expression represents the area of the square, in square centimeters?"
        key = _poly(1, 2 * c, c * c, "s")
        wrong = [
            (_poly(1, 0, c * c, "s"), "this squares s and " + str(c) + " but leaves out the middle term, 2 × " + str(c) + "s"),
            (_poly(0, 4, 4 * c, "s"), "this is the perimeter, 4(s + " + str(c) + ")"),
            (_poly(1, c, c * c, "s"), f"this has only one middle term: (s + {c})(s + {c}) has two, {c}s + {c}s"),
            (_poly(1, 2 * c, 2 * c, "s"), f"this doubles {c} instead of squaring it"),
        ]
        steps = [f"Area = side × side = (s + {c})(s + {c}) = s² + {c}s + {c}s + {c * c} = {key}."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": c})
    if kind == "triangle_area":
        k = rng.choice([2, 4, 6])
        stem = (
            f"A triangle has a base of {k}x feet and a height of (x + {c}) feet. Which expression represents the area "
            "of the triangle, in square feet?"
        )
        h = k // 2
        key = _poly(h, h * c, 0)
        wrong = [
            (_poly(k, k * c, 0), "this forgets the ½ in the area formula"),
            (_poly(h, c, 0), f"this halves {k}x but multiplies only the x by it, not the {c}"),
            (_poly(0, k + 1, c), "this adds the base and the height"),
            (_poly(h, 0, h * c), "this multiplies the x terms but adds the constant"),
        ]
        steps = [f"Area = ½ × base × height = ½ × {k}x × (x + {c}) = {h if h > 1 else ''}x(x + {c}) = {key}."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "k": k, "c": c})
    # both sides: (x + a) by (x + b) -> area
    a, b = rng.sample(range(1, 9), 2)
    stem = (
        f"A rectangle has side lengths of (x + {a}) units and (x + {b}) units. Which expression represents the area "
        "of the rectangle, in square units?"
    )
    key = _poly(1, a + b, a * b)
    wrong = [
        (_poly(1, 0, a * b), "this multiplies the first terms and the last terms but leaves out the middle terms"),
        (_poly(0, 4, 2 * (a + b)), "this is the perimeter"),
        (_poly(1, a * b, a + b), "this swaps the sum and the product of " + f"{a} and {b}"),
        (_poly(0, 2, a + b), "this adds the two sides"),
    ]
    steps = [f"Area = (x + {a})(x + {b}) = x² + {a}x + {b}x + {a * b} = {key}."]
    return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "a": a, "b": b})


VARIANTS["area_perimeter_expression"] = {
    "easy": [("rect_area", 1, 0.0)],
    "medium": [("rect_perimeter", 1, 0.0), ("square_area", 1, 0.0)],
    "hard": [("triangle_area", 1, 0.0), ("binomials", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 8. circle: circumference, radius, area


def circle_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "circle_measures", level, fmt)
    return retry(_circle, rng, level, fmt, kind)


def _circle(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a circle has a certain circumference; what's the diameter or what's the radius?' Easy: the
    circumference (as kπ) -> the diameter or the radius. Medium: the circumference -> the area. Hard: the area ->
    the circumference."""
    fam = "circle_measures"
    u = rng.choice(UNITS)
    r = rng.randint(2, 15)
    d = 2 * r
    if kind == "C_to_rd":
        want = rng.choice(["radius", "diameter"])
        stem = f"A circle has a circumference of {pi_text(d)} {u}. " + ask(fmt, f"{want} of the circle", u)
        ans = r if want == "radius" else d
        steps = [f"Circumference = 2πr = πd, so πd = {pi_text(d)} and d = {d}.", f"The radius is half: {r}."]
        if want == "diameter":
            steps = [f"Circumference = πd, so πd = {pi_text(d)}: the diameter is {d} {u}."]
        wrong = [
            (d if want == "radius" else r, f"this is the {'diameter' if want == 'radius' else 'radius'}"),
            (2 * d, "this doubles the number in front of π"),
            (Fraction(r, 2), "this halves the radius again"),
            (d * d, "this squares the number, as if circumference were πr²"),
        ]
        truth = {"kind": kind, "C": d, "ask": want}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    if kind == "C_to_A":
        stem = f"A circle has a circumference of {pi_text(d)} {u}. " + ask(fmt, "area of the circle", f"square {u}", pi=True)
        ans = r * r
        steps = [f"Circumference = 2πr = {pi_text(d)}, so r = {r}.", f"Area = πr² = π × {r}² = {pi_text(ans)} square {u}."]
        wrong = [
            (d * d, "this squares the diameter instead of the radius"),
            (d, "this is the circumference again"),
            (2 * r * r, "this doubles r²"),
            (r, "this stops at the radius"),
        ]
        truth = {"kind": kind, "C": d}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth, pi=True)
    stem = f"A circle has an area of {pi_text(r * r)} square {u}. " + ask(fmt, "circumference of the circle", u, pi=True)
    steps = [f"Area = πr² = {pi_text(r * r)}, so r² = {r * r} and r = {r}.", f"Circumference = 2πr = 2π × {r} = {pi_text(d)} {u}."]
    wrong = [
        (r, "this is πr: it forgets the 2 in 2πr"),
        (2 * r * r, "this doubles r² instead of taking its square root"),
        (r * r, "this is the area again"),
        (4 * r, "this doubles the diameter"),
    ]
    truth = {"kind": kind, "A": r * r}
    return item(fam, level, fmt, kind, stem, d, steps, wrong, truth, pi=True)


VARIANTS["circle_measures"] = {
    "easy": [("C_to_rd", 1, 0.3)],
    "medium": [("C_to_A", 1, 0.3)],
    "hard": [("A_to_C", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 9. a circle through three points


def circle_three_points(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "circle_three_points", level, fmt)
    return retry(_three, rng, level, fmt, kind)


# integer points on a circle of radius r around the origin: (dx, dy) with dx² + dy² = r²
LATTICE = {
    5: [(5, 0), (4, 3), (3, 4), (0, 5)],
    10: [(10, 0), (8, 6), (6, 8), (0, 10)],
    13: [(13, 0), (12, 5), (5, 12), (0, 13)],
}


def _three(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'put 3 points in a graph, and then you have to figure out what the circumference of the circle is.'
    Easy: two of the points are the ends of a horizontal or vertical diameter. Medium: the diameter's ends are on a
    slant (distance formula). Hard: angle ABC is a right angle, so AC is a diameter (an angle inscribed in a
    semicircle) and the student has to see it."""
    fam = "circle_three_points"
    if kind == "straight":
        r = rng.randint(3, 6)
        h0, k0 = rng.randint(-2, 3), rng.randint(-2, 3)
        if rng.random() < 0.5:
            a, c = (h0 - r, k0), (h0 + r, k0)
            b = (h0, k0 + r) if rng.random() < 0.5 else (h0, k0 - r)
        else:
            a, c = (h0, k0 + r), (h0, k0 - r)
            b = (h0 + r, k0) if rng.random() < 0.5 else (h0 - r, k0)
        intro = "Segment AC is a diameter of the circle shown."
    else:
        r = 5
        h0, k0 = rng.randint(-1, 2), rng.randint(-1, 2)
        dx, dy = rng.choice([(3, 4), (4, 3)])
        sx, sy = rng.choice([1, -1]), rng.choice([1, -1])
        a, c = (h0 - sx * dx, k0 - sy * dy), (h0 + sx * dx, k0 + sy * dy)
        cands = [(h0 + px, k0 + py) for px, py in [(5, 0), (-5, 0), (0, 5), (0, -5), (dy, -dx), (-dy, dx)]]
        b = rng.choice([p for p in cands if p not in (a, c)])
        intro = (
            "Segment AC is a diameter of the circle shown." if kind == "slant" else "In the figure shown, points A, B, "
            "and C lie on the circle, and angle ABC is a right angle."
        )
    d = 2 * r
    fig = circle_plane_fig((h0, k0), r, {"A": a, "B": b, "C": c})
    stem = intro + " " + ask(fmt, "circumference of the circle", "units", pi=True)
    ab = math.dist(a, b)
    steps = (
        [f"A and C are {d} units apart, so the diameter is {d}."]
        if kind == "straight"
        else [
            *(
                ["An angle inscribed in a circle is a right angle exactly when its sides end at the two ends of a "
                 "diameter, so AC is a diameter."]
                if kind == "right"
                else []
            ),
            f"AC = √(({num(c[0])} {MINUS} {pn(a[0])})² + ({num(c[1])} {MINUS} {pn(a[1])})²) = "
            f"√({(c[0] - a[0]) ** 2} + {(c[1] - a[1]) ** 2}) = {d}.",
        ]
    )
    steps.append(f"Circumference = π × diameter = {pi_text(d)} units.")
    wrong = [
        (r, "this uses the radius in place of the diameter (πr)"),
        (r * r, "this is the area, πr²"),
        (2 * d, "this doubles the diameter (2πd)"),
        (abs(c[0] - a[0]) + abs(c[1] - a[1]), "this adds the horizontal and vertical distances instead of using the "
         "distance formula"),
    ]
    if kind != "straight":
        wrong += [
            (abs(c[0] - a[0]), "this uses only the horizontal change between A and C as the diameter"),
            (abs(c[1] - a[1]), "this uses only the vertical change between A and C as the diameter"),
        ]
    if ab.is_integer() and int(ab) != d:
        wrong.append((int(ab), "this uses AB as the diameter"))
    truth = {"kind": kind, "A": a, "B": b, "C": c}
    return item(fam, level, fmt, kind, stem, d, steps, wrong, truth, pi=True, figure=fig)


VARIANTS["circle_three_points"] = {
    "easy": [("straight", 1, 0.3)],
    "medium": [("slant", 1, 0.3)],
    "hard": [("right", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 10. cylinders


def cylinder_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "cylinder_measures", level, fmt)
    return retry(_cyl, rng, level, fmt, kind)


def _cyl(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a cylinder with a certain height and a certain radius', and 'it gives the height and the volume of
    a circular cylinder; what's the radius?' Easy: radius and height -> volume. Medium: diameter and height -> volume,
    or volume and height -> radius. Hard: volume and radius -> height, or volume and height -> diameter."""
    fam = "cylinder_measures"
    u = rng.choice(UNITS)
    r, h = rng.randint(2, 10), rng.randint(3, 15)
    d, V = 2 * r, r * r * h
    truth = {"kind": kind, "r": r, "h": h}
    if kind in ("rh_V", "dh_V"):
        dia = kind == "dh_V"
        given = f"a {'diameter' if dia else 'radius'} of {d if dia else r} {u}"
        stem = f"The right circular cylinder shown has {given} and a height of {h} {u}. " + ask(
            fmt, "volume of the cylinder", f"cubic {u}", pi=True
        )
        steps = ([f"The radius is half the diameter: {d} ÷ 2 = {r}."] if dia else []) + [
            f"Volume = πr²h = π × {r}² × {h} = {pi_text(V)} cubic {u}."
        ]
        wrong = [
            (d * d * h, "this uses the diameter in place of the radius"),
            (r * h, "this forgets to square the radius"),
            (2 * r * h, "this uses 2rh (part of the surface area), not r²h"),
            (r * r * h * 2, "this doubles the volume"),
            (Fraction(r * r * h, 3), "this uses the cone formula, ⅓πr²h"),
        ]
        fig = cyl_fig(f"{d if dia else r} {u}", f"{h} {u}", diameter=dia)
        return item(fam, level, fmt, kind, stem, V, steps, wrong, truth, pi=True, figure=fig)
    if kind in ("Vh_r", "Vh_d"):
        want = "diameter" if kind == "Vh_d" else "radius"
        stem = (
            f"A right circular cylinder has a volume of {pi_text(V)} cubic {u} and a height of {h} {u}. "
            + ask(fmt, f"{want} of the base of the cylinder", u)
        )
        ans = d if want == "diameter" else r
        steps = [f"Volume = πr²h, so {pi_text(V)} = π × r² × {h}.", f"r² = {V} ÷ {h} = {r * r}, so r = {r}."]
        if want == "diameter":
            steps.append(f"The diameter is 2 × {r} = {d} {u}.")
        wrong = [
            (r * r, "this is r²; it still needs a square root"),
            (r if want == "diameter" else d, f"this is the {'radius' if want == 'diameter' else 'diameter'}"),
            (Fraction(V, 2 * h), "this divides by 2h, as in 2πrh, instead of finding r²"),
            (Fraction(r, 2) if want == "radius" else 4 * r, "this halves (or doubles) one time too many"),
        ]
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    # Vr_h
    stem = f"A right circular cylinder has a volume of {pi_text(V)} cubic {u} and a radius of {r} {u}. " + ask(
        fmt, "height of the cylinder", u
    )
    steps = [f"Volume = πr²h, so {pi_text(V)} = π × {r}² × h = {pi_text(r * r)}h.", f"h = {V} ÷ {r * r} = {h} {u}."]
    wrong = [
        (Fraction(V, r), "this divides by r instead of r²"),
        (Fraction(V, d * d), "this divides by the diameter squared"),
        (Fraction(V, 2 * r), "this divides by 2r"),
        (V - r * r, "this subtracts r² instead of dividing"),
    ]
    return item(fam, level, fmt, kind, stem, h, steps, wrong, truth)


VARIANTS["cylinder_measures"] = {
    "easy": [("rh_V", 1, 0.3)],
    "medium": [("dh_V", 1, 0.3), ("Vh_r", 1, 0.3)],
    "hard": [("Vr_h", 1, 0.3), ("Vh_d", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 11. cones


def cone_volume(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "cone_volume", level, fmt)
    return retry(_cone, rng, level, fmt, kind)


def _cone(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'find the volume of a right circular cone, in the format of a letter π and whatever units cubed.
    They give you the height and the diameter.' Easy: radius and height. Medium: diameter and height (his version).
    Hard: the volume and the height -> the diameter."""
    fam = "cone_volume"
    u = rng.choice(UNITS)
    r, h = rng.randint(2, 12), rng.randint(3, 18)
    if (r * r * h) % 3:
        return None
    d, V = 2 * r, Fraction(r * r * h, 3)
    truth = {"kind": kind, "r": r, "h": h}
    if kind in ("rh", "dh"):
        dia = kind == "dh"
        stem = (
            f"The right circular cone shown has a height of {h} {u} and a base with a "
            f"{'diameter' if dia else 'radius'} of {d if dia else r} {u}. "
            + ask(fmt, "volume of the cone", f"cubic {u}", pi=True)
        )
        steps = ([f"The radius is half the diameter: {d} ÷ 2 = {r}."] if dia else []) + [
            f"Volume = ⅓πr²h = ⅓ × π × {r}² × {h} = {pi_text(V)} cubic {u}."
        ]
        wrong = [
            (r * r * h, "this forgets the ⅓ (that is a cylinder's volume)"),
            (Fraction(d * d * h, 3), "this uses the diameter in place of the radius"),
            (Fraction(r * h, 3), "this forgets to square the radius"),
            (Fraction(2 * r * r * h, 3), "this doubles the volume"),
            (Fraction(2 * r * h, 3), "this uses 2r in place of r²"),
            (Fraction(r * r * h, 9), "this divides by 3 twice"),
            (Fraction(r * r * h, 6), "this uses ½ × ⅓, dividing by 6 instead of 3"),
        ]
        fig = cone_fig(f"{d if dia else r} {u}", f"{h} {u}", diameter=dia)
        return item(fam, level, fmt, kind, stem, V, steps, wrong, truth, pi=True, figure=fig)
    # Vh_d
    if V.denominator != 1:
        return None
    stem = f"A right circular cone has a volume of {pi_text(V)} cubic {u} and a height of {h} {u}. " + ask(
        fmt, "diameter of the base of the cone", u
    )
    steps = [
        f"Volume = ⅓πr²h, so {pi_text(V)} = ⅓π × r² × {h}.",
        f"r² = 3 × {num(V)} ÷ {h} = {r * r}, so r = {r}.",
        f"The diameter is 2 × {r} = {d} {u}.",
    ]
    wrong = [
        (r, "this is the radius"),
        (r * r, "this is r²; it still needs a square root"),
        (2 * math.isqrt(int(V // h)) if (V / h).denominator == 1 and math.isqrt(int(V / h)) ** 2 == V / h else 0,
         "this forgets the ⅓, so r² comes out 3 times too small"),
        (Fraction(V, h), "this divides by the height and stops, forgetting the ⅓ and the square root"),
        (4 * r, "this doubles the diameter"),
    ]
    return item(fam, level, fmt, kind, stem, d, steps, wrong, truth)


VARIANTS["cone_volume"] = {
    "easy": [("rh", 1, 0.3)],
    "medium": [("dh", 1, 0.3)],
    "hard": [("Vh_d", 1, 0.35)],
}


# ----------------------------------------------------------------------------- 12. spheres


def sphere_volume(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "sphere_volume", level, fmt)
    return retry(_sphere, rng, level, fmt, kind)


def _sphere(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a sphere has a certain radius; what's the volume of it?' Easy: the radius. Medium: the diameter.
    Hard: the volume -> the radius."""
    fam = "sphere_volume"
    u = rng.choice(UNITS)
    r = rng.choice([3, 6, 9, 12])
    d, V = 2 * r, Fraction(4 * r**3, 3)
    truth = {"kind": kind, "r": r}
    if kind in ("r", "d"):
        dia = kind == "d"
        stem = f"The sphere shown has a {'diameter' if dia else 'radius'} of {d if dia else r} {u}. " + ask(
            fmt, "volume of the sphere", f"cubic {u}", pi=True
        )
        steps = ([f"The radius is half the diameter: {d} ÷ 2 = {r}."] if dia else []) + [
            f"Volume = (4/3)πr³ = (4/3) × π × {r}³ = (4/3) × {pi_text(r**3)} = {pi_text(V)} cubic {u}."
        ]
        wrong = [
            (r**3, "this forgets the 4/3"),
            (4 * r * r, "this is the surface area, 4πr²"),
            (Fraction(4 * d**3, 3), "this uses the diameter in place of the radius"),
            (Fraction(4 * r * r, 3), "this squares the radius instead of cubing it"),
        ]
        fig = sphere_fig(f"{d if dia else r} {u}", diameter=dia)
        return item(fam, level, fmt, kind, stem, V, steps, wrong, truth, pi=True, figure=fig)
    stem = f"A sphere has a volume of {pi_text(V)} cubic {u}. " + ask(fmt, "radius of the sphere", u)
    steps = [
        f"Volume = (4/3)πr³, so (4/3)r³ = {num(V)}.",
        f"r³ = {num(V)} × 3/4 = {r**3}, so r = ∛{r**3} = {r} {u}.",
    ]
    wrong = [
        (d, "this is the diameter"),
        (r**3, "this is r³; it still needs a cube root"),
        (Fraction(V, 4), "this divides by 4 and stops"),
        (int(round(float(V) ** (1 / 3))) if round(float(V) ** (1 / 3)) ** 3 == V else 0, "this forgets the 4/3"),
        (Fraction(r * 4, 3), "this takes the cube root but forgets to undo the 4/3"),
    ]
    return item(fam, level, fmt, kind, stem, r, steps, wrong, truth)


VARIANTS["sphere_volume"] = {
    "easy": [("r", 1, 0.3)],
    "medium": [("d", 1, 0.3)],
    "hard": [("V_r", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 13. word problems: percent more radius

# (what it is, short name, solid, unit, radii that work with the percents, height range)
OBJECTS = [
    ("can of soup", "can", "cylinder", "centimeters", [4, 5, 6, 8], (8, 14)),
    ("candle", "candle", "cylinder", "centimeters", [4, 5, 6, 8], (6, 20)),
    ("water tank", "tank", "cylinder", "feet", [4, 5, 6, 8, 10], (6, 16)),
    ("grain silo", "silo", "cylinder", "feet", [8, 10, 20], (30, 60)),
    ("paper cup", "cup", "cone", "centimeters", [4, 5, 6], (8, 12)),
    ("traffic cone", "cone", "cone", "centimeters", [10, 20], (45, 75)),
    ("funnel", "funnel", "cone", "centimeters", [5, 6, 8, 10], (8, 15)),
    ("pile of sand", "pile", "cone", "feet", [4, 5, 6, 8, 10], (3, 9)),
]


def percent_radius_volume(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "percent_radius_volume", level, fmt)
    return retry(_pct, rng, level, fmt, kind)


PERCENTS = {"easy": [50], "medium": [10, 20, 25, 50], "hard": [10, 15, 20, 25, 30, 40, 50]}


def _pct(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a real-life situation, a certain shape with a certain height, a certain radius; the radius of one
    is this percent more than the other one, or this percent less, and you have to find the volume of the other
    shape.' Medium: a cylinder, the radius p% more (same height). Hard: a cone, the radius p% more or less (same
    height), or a cylinder whose radius and height both change."""
    fam = "percent_radius_volume"
    shapes = [o for o in OBJECTS if o[2] == ("cone" if kind.startswith("cone") else "cylinder")]
    thing, short, solid, u, radii, (h_lo, h_hi) = rng.choice(shapes)
    r, p = rng.choice(radii), rng.choice(PERCENTS[level])
    more = kind != "cone_less" and rng.random() < 0.6 or kind == "both"
    r2 = Fraction(r * (100 + p), 100) if more else Fraction(r * (100 - p), 100)
    if r2.denominator != 1 or r2 <= 0:
        return None
    r2 = int(r2)
    h = rng.randint(h_lo, h_hi)
    third = Fraction(1, 3) if solid == "cone" else Fraction(1)
    word = "more" if more else "less"
    if kind == "both":
        q = rng.choice([10, 20, 25, 50])
        h2 = Fraction(h * (100 - q), 100)
        if h2.denominator != 1:
            return None
        h2 = int(h2)
        setup = (
            f"A {thing} is shaped like a right circular cylinder with a radius of {r} {u} and a height of {h} {u}. A second "
            f"{short} has a radius that is {p}% more than the radius of the first {short} and a height that is {q}% "
            f"less than the height of the first {short}."
        )
    else:
        h2 = h
        setup = (
            f"A {thing} is shaped like a right circular {solid} with a radius of {r} {u} and a height of {h} {u}. A second "
            f"{short} has the same height, and its radius is {p}% {word} than the radius of the first {short}."
        )
    V1, V2 = third * r * r * h, third * r2 * r2 * h2
    if V2.denominator != 1 or V1.denominator != 1:
        return None
    stem = setup + " " + ask(fmt, f"volume of the second {short}", f"cubic {u}", pi=True)
    form = "⅓πr²h" if solid == "cone" else "πr²h"
    steps = [
        f"The second radius is {r} {'+' if more else MINUS} {p}% of {r} = {r} {'+' if more else MINUS} "
        f"{num(Fraction(r * p, 100))} = {r2} {u}.",
    ]
    if kind == "both":
        steps.append(f"The second height is {h} {MINUS} {q}% of {h} = {h2} {u}.")
    steps.append(
        f"Volume = {form} = {'⅓ × ' if solid == 'cone' else ''}π × {r2}² × {h2} = {pi_text(V2)} cubic {u}."
    )
    pct_vol = V1 * Fraction(100 + p, 100) if more else V1 * Fraction(100 - p, 100)
    wrong = [
        (pct_vol, f"this changes the first volume ({pi_text(V1)}) by {p}%, but the radius is squared, so the volume "
         f"changes by more than {p}%"),
        (V1, f"this is the volume of the first {short}"),
        (third * r2 * h2, "this forgets to square the new radius"),
        (third * 4 * r2 * r2 * h2, "this uses the new diameter in place of the radius"),
        (r2 * r2 * h2 if solid == "cone" else Fraction(r2 * r2 * h2, 3), "this uses the wrong formula ("
         + ("forgets the ⅓" if solid == "cone" else "a cone's ⅓πr²h") + ")"),
    ]
    truth = {"kind": kind, "solid": solid, "r": r, "p": p, "more": more, "h": h, "h2": h2}
    return item(fam, level, fmt, kind, stem, V2, steps, wrong, truth, pi=True)


VARIANTS["percent_radius_volume"] = {
    "easy": [("cylinder", 1, 0.25)],
    "medium": [("cylinder", 1, 0.3), ("cone", 1, 0.3)],
    "hard": [("cone_less", 1, 0.3), ("both", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 14. right rectangular prisms


def prism_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "prism_measures", level, fmt)
    return retry(_prism, rng, level, fmt, kind)


def _sa(a, b, c) -> int:
    return 2 * (a * b + a * c + b * c)


def _prism(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'right rectangular prisms: the surface area of one, comparing it to the surface area of the other;
    what's the volume; what's the sum of the volumes of both of them?' Easy: three dimensions -> volume or surface
    area. Medium: two prisms -> the sum of their volumes; or prism B is k times A in every dimension -> B's surface
    area from A's. Hard: the surface area and two dimensions -> the volume."""
    fam = "prism_measures"
    u = rng.choice(UNITS)
    l, w, h = rng.randint(3, 12), rng.randint(2, 9), rng.randint(2, 10)
    if len({l, w, h}) < 3:
        return None
    V, S = l * w * h, _sa(l, w, h)
    truth = {"kind": kind, "l": l, "w": w, "h": h}
    fig = box_fig(f"{l} {u}", f"{w} {u}", f"{h} {u}")
    lead = f"The right rectangular prism shown has a length of {l} {u}, a width of {w} {u}, and a height of {h} {u}. "
    if kind == "V":
        stem = lead + ask(fmt, "volume of the prism", f"cubic {u}")
        steps = [f"Volume = length × width × height = {l} × {w} × {h} = {V} cubic {u}."]
        wrong = [
            (S, "this is the surface area"),
            (l + w + h, "this adds the three dimensions"),
            (l * w, "this is the area of the base only"),
            (2 * V, "this doubles the volume"),
        ]
        return item(fam, level, fmt, kind, stem, V, steps, wrong, truth, figure=fig)
    if kind == "SA":
        stem = lead + ask(fmt, "surface area of the prism", f"square {u}")
        steps = [
            f"The prism has three pairs of matching faces: {l} × {w} = {l * w}, {l} × {h} = {l * h}, and {w} × {h} = {w * h}.",
            f"Surface area = 2({l * w} + {l * h} + {w * h}) = {S} square {u}.",
        ]
        wrong = [
            (S // 2, "this counts each face once; there are two of each"),
            (V, "this is the volume"),
            (2 * l * w + l * h + w * h, "this counts only the top and bottom twice"),
            (4 * (l + w + h), "this adds the lengths of all 12 edges"),
        ]
        return item(fam, level, fmt, kind, stem, S, steps, wrong, truth, figure=fig)
    if kind == "sum_V":
        l2, w2, h2 = rng.randint(2, 10), rng.randint(2, 8), rng.randint(2, 9)
        V2 = l2 * w2 * h2
        stem = (
            f"Right rectangular prism A has dimensions {l} {u} by {w} {u} by {h} {u}. Right rectangular prism B has "
            f"dimensions {l2} {u} by {w2} {u} by {h2} {u}. " + ask(fmt, "sum of the volumes of the two prisms", f"cubic {u}")
        )
        steps = [f"Volume of A = {l} × {w} × {h} = {V}.", f"Volume of B = {l2} × {w2} × {h2} = {V2}.", f"Sum = {V} + {V2} = {V + V2} cubic {u}."]
        wrong = [
            ((l + l2) * (w + w2) * (h + h2), "this adds the matching dimensions first, then multiplies"),
            (abs(V - V2), "this is the difference of the volumes"),
            (max(V, V2), "this is the volume of the larger prism only"),
            (S + _sa(l2, w2, h2), "this adds the surface areas"),
        ]
        truth.update({"l2": l2, "w2": w2, "h2": h2})
        return item(fam, level, fmt, kind, stem, V + V2, steps, wrong, truth)
    if kind == "SA_scale":
        k = rng.choice([2, 3])
        stem = (
            lead.replace("The right rectangular prism shown", "Right rectangular prism A")
            + f"Each dimension of right rectangular prism B is {k} times the corresponding dimension of prism A. "
            + ask(fmt, "surface area of prism B", f"square {u}")
        )
        ans = S * k * k
        steps = [
            f"Surface area of A = 2({l * w} + {l * h} + {w * h}) = {S}.",
            f"Every face of B is {k} × {k} = {k * k} times as large, so B's surface area is {S} × {k * k} = {ans} square {u}.",
        ]
        wrong = [
            (S * k, f"this multiplies by {k}; areas grow by {k}²"),
            (S * k**3, f"this multiplies by {k}³, the factor for volume"),
            (V * k**3, "this is the volume of prism B"),
            (S, "this is the surface area of prism A"),
        ]
        truth["k"] = k
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    # SA_to_V: surface area plus length and width -> height -> volume
    stem = (
        f"A right rectangular prism has a surface area of {S} square {u}. Its length is {l} {u} and its width is {w} "
        f"{u}. " + ask(fmt, "volume of the prism", f"cubic {u}")
    )
    steps = [
        f"Surface area = 2(lw + lh + wh): {S} = 2({l * w} + {l}h + {w}h).",
        f"Divide by 2: {S // 2} = {l * w} + {l + w}h, so {l + w}h = {S // 2 - l * w} and h = {h}.",
        f"Volume = {l} × {w} × {h} = {V} cubic {u}.",
    ]
    wrong = [
        (h, "this is the height; the question asks for the volume"),
        (l * w * Fraction(S - l * w, l + w), "this forgets to halve the surface area and to count the top and bottom "
         "twice"),
        (l * w * Fraction(S // 2, l + w), "this halves the surface area but forgets to take away the top face"),
        (S, "this is the surface area"),
        (l * w * Fraction(S - 2 * l * w, l + w), "this forgets to divide the surface area by 2"),
    ]
    return item(fam, level, fmt, kind, stem, V, steps, wrong, truth)


VARIANTS["prism_measures"] = {
    "easy": [("V", 1, 0.3), ("SA", 1, 0.3)],
    "medium": [("sum_V", 1, 0.3), ("SA_scale", 1, 0.3)],
    "hard": [("SA_to_V", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 15. cubes


def cube_measures(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "cube_measures", level, fmt)
    return retry(_cube, rng, level, fmt, kind)


def _cube(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a cube has a volume of something; what's the surface area of the cube?' Easy: the edge -> volume
    or surface area. Medium: the volume -> the surface area. Hard: the surface area -> the volume."""
    fam = "cube_measures"
    u = rng.choice(UNITS)
    s = rng.randint(2, 12)
    V, S = s**3, 6 * s * s
    truth = {"kind": kind, "s": s}
    if kind == "edge":
        want = rng.choice(["volume", "surface area"])
        stem = f"A cube has an edge length of {s} {u}. " + ask(
            fmt, f"{want} of the cube", f"{'cubic' if want == 'volume' else 'square'} {u}"
        )
        if want == "volume":
            ans, steps = V, [f"Volume = s³ = {s}³ = {V} cubic {u}."]
            wrong = [
                (S, "this is the surface area"),
                (3 * s, "this multiplies by 3 instead of cubing"),
                (s * s, "this is the area of one face"),
                (12 * s, "this adds all 12 edges"),
                (6 * V, "this multiplies by the 6 faces; volume has no 6 in it"),
                (2 * V, "this doubles s³"),
            ]
        else:
            ans, steps = S, [f"A cube has 6 square faces, each {s} × {s} = {s * s}.", f"Surface area = 6 × {s * s} = {S} square {u}."]
            wrong = [
                (V, "this is the volume"),
                (s * s, "this is one face only"),
                (4 * s * s, "this counts only four faces"),
                (6 * s, "this multiplies the edge by 6 without squaring"),
                (12 * s * s, "this counts each face twice"),
                (6 * s * s * 4, "this squares 2s instead of s"),
            ]
        truth["ask"] = want
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    if kind == "V_SA":
        stem = f"A cube has a volume of {V} cubic {u}. " + ask(fmt, "surface area of the cube", f"square {u}")
        steps = [f"Edge = ∛{V} = {s} {u}.", f"Surface area = 6 × {s}² = 6 × {s * s} = {S} square {u}."]
        wrong = [
            (s * s, "this is the area of one face"),
            (4 * s * s, "this counts only four faces"),
            (6 * s, "this multiplies the edge by 6 without squaring"),
            (Fraction(V, 6) if V % 6 == 0 else 0, "this divides the volume by 6"),
            (s, "this is the edge length"),
            (6 * V, "this multiplies the volume by 6 instead of using the edge"),
            (12 * s * s, "this counts each face twice"),
        ]
        return item(fam, level, fmt, kind, stem, S, steps, wrong, truth)
    stem = f"A cube has a surface area of {S} square {u}. " + ask(fmt, "volume of the cube", f"cubic {u}")
    steps = [f"Each of the 6 faces has area {S} ÷ 6 = {s * s}, so the edge is √{s * s} = {s}.", f"Volume = {s}³ = {V} cubic {u}."]
    wrong = [
        (s * s, "this is the area of one face"),
        (s, "this is the edge length"),
        ((S // 4) * s if S % 4 == 0 else 0, "this splits the surface area into 4 faces instead of 6"),
        (Fraction(S, 6) * 6, "this is the surface area again"),
        (3 * s, "this multiplies the edge by 3 instead of cubing it"),
        (6 * V, "this multiplies the volume by 6, as if it had faces to count"),
        (S * s, "this multiplies the surface area by the edge"),
    ]
    return item(fam, level, fmt, kind, stem, V, steps, wrong, truth)


VARIANTS["cube_measures"] = {
    "easy": [("edge", 1, 0.3)],
    "medium": [("V_SA", 1, 0.3)],
    "hard": [("SA_V", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 16. one dimension in terms of another


def dimension_expression(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "dimension_expression", level, "mcq")
    return retry(_dim_expr, rng, level, kind)


def _dim_expr(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'the height is X inches more than the radius, or X inches less ... which equation represents the
    volume or the area? Plug things in terms of each other: one thing is the radius, the other is r + 4.' Easy: a
    rectangle whose length is c more than its width (area). Medium: a cylinder whose height is c more or less than
    its radius (volume). Hard: a cone (the ⅓), or a triangle whose base is c less than twice its height."""
    fam = "dimension_expression"
    c = rng.randint(2, 9)
    more = rng.random() < 0.6
    sign, word = ("+", "more") if more else (MINUS, "less")
    signed = c if more else -c
    if kind == "rectangle":
        stem = (
            f"The length of a rectangle is {c} inches {'longer' if more else 'shorter'} than its width, w inches. "
            "Which equation gives the area A, in square inches, of the rectangle?"
        )
        key = f"A = w(w {sign} {c})"
        wrong = [
            (f"A = 2w {sign} {c}", "this adds the width and the length instead of multiplying"),
            (f"A = w² {sign} {c}", f"this multiplies w by w and then {'adds' if more else 'subtracts'} {c} instead of "
             f"multiplying it by w"),
            (f"A = 2(2w {sign} {c})", "this is the perimeter"),
            (f"A = {c}w(w {sign} {c})" if c > 1 else f"A = (w {sign} {c})²", f"this multiplies by {c} again"),
        ]
        steps = [f"The length is w {sign} {c}.", f"Area = width × length = w(w {sign} {c})."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": signed})
    if kind == "cylinder":
        stem = (
            f"The height of a right circular cylinder is {c} centimeters {word} than its radius, r centimeters. Which "
            "equation gives the volume V, in cubic centimeters, of the cylinder?"
        )
        key = f"V = πr²(r {sign} {c})"
        wrong = [
            (f"V = πr(r {sign} {c})", "this forgets to square the radius"),
            (f"V = π(r {sign} {c})²r", "this squares the height instead of the radius"),
            (f"V = ⅓πr²(r {sign} {c})", "this is the formula for a cone"),
            (f"V = πr² {sign} {c}", f"this {'adds' if more else 'subtracts'} {c} instead of multiplying by the height"),
            (f"V = 2πr(r {sign} {c})", "this is the area of the curved side, not the volume"),
        ]
        steps = [f"The height is r {sign} {c}.", f"Volume = πr²h = πr²(r {sign} {c})."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": signed})
    if kind == "cone":
        stem = (
            f"The height of a right circular cone is {c} inches {word} than the radius of its base, r inches. Which "
            "equation gives the volume V, in cubic inches, of the cone?"
        )
        key = f"V = ⅓πr²(r {sign} {c})"
        wrong = [
            (f"V = πr²(r {sign} {c})", "this forgets the ⅓; that is a cylinder's volume"),
            (f"V = ⅓πr(r {sign} {c})", "this forgets to square the radius"),
            (f"V = ⅓π(r {sign} {c})²r", "this squares the height instead of the radius"),
            (f"V = ⅓πr² {sign} {c}", f"this {'adds' if more else 'subtracts'} {c} instead of multiplying by the height"),
        ]
        steps = [f"The height is r {sign} {c}.", f"Volume = ⅓πr²h = ⅓πr²(r {sign} {c})."]
        return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": signed})
    # triangle: base is c less than twice the height
    stem = (
        f"The base of a triangle is {c} feet less than twice its height, h feet. Which equation gives the area A, in "
        "square feet, of the triangle?"
    )
    key = f"A = ½h(2h {MINUS} {c})"
    wrong = [
        (f"A = h(2h {MINUS} {c})", "this forgets the ½ in the area formula"),
        (f"A = ½h(2 {MINUS} {c}h)", "this writes 'twice the height' and the subtraction the wrong way round"),
        (f"A = ½h(h {MINUS} {c})", "this leaves out 'twice'"),
        (f"A = ½h(2h + {c})", f"this adds {c} instead of subtracting it"),
    ]
    steps = [f"Twice the height is 2h; {c} less than that is 2h {MINUS} {c}.", f"Area = ½ × base × height = ½h(2h {MINUS} {c})."]
    return text_item(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": c})


VARIANTS["dimension_expression"] = {
    "easy": [("rectangle", 1, 0.0)],
    "medium": [("cylinder", 1, 0.0)],
    "hard": [("cone", 1, 0.0), ("triangle", 1, 0.0)],
}


# ----------------------------------------------------------------------------- 17. area left after a piece is removed


def cutout_fig(W: str, H: str, w: str, h: str, corner: bool) -> str:
    """A large rectangle with a smaller rectangle removed (shaded white inside, or cut from a corner)."""
    x0, y0, a, b = 110, 34, 260, 150
    ca, cb = 90, 60
    if corner:  # an L shape: the top right corner removed
        pts = f"{x0},{y0} {x0 + a - ca},{y0} {x0 + a - ca},{y0 + cb} {x0 + a},{y0 + cb} {x0 + a},{y0 + b} {x0},{y0 + b}"
        body = [
            f'<polygon points="{pts}" fill="#e6e6e6" stroke="{INK}" stroke-width="1.8"/>',
            _l(x0 + a - ca, y0, x0 + a, y0, dash=True, w=1.1),
            _l(x0 + a, y0, x0 + a, y0 + cb, dash=True, w=1.1),
            _t(x0 + a - ca / 2, y0 - 8, w),
            _t(x0 + a + 8, y0 + cb / 2 + 5, h, anchor="start"),
        ]
    else:
        ix, iy = x0 + (a - ca) / 2, y0 + (b - cb) / 2
        body = [
            f'<rect x="{x0}" y="{y0}" width="{a}" height="{b}" fill="#e6e6e6" stroke="{INK}" stroke-width="1.8"/>',
            f'<rect x="{ix}" y="{iy}" width="{ca}" height="{cb}" fill="white" stroke="{INK}" stroke-width="1.4"/>',
            _t(ix + ca / 2, iy - 6, w, size=12),
            _t(ix + ca + 6, iy + cb / 2 + 5, h, anchor="start", size=12),
        ]
    body += [_t(x0 + a / 2, y0 + b + 20, W), _t(x0 - 8, y0 + b / 2 + 5, H, anchor="end")]
    return _svg(x0 + a + 90, y0 + b + 30, body, "A rectangle with a smaller rectangle removed", note=True)


def removed_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "removed_area", level, fmt)
    return retry(_removed, rng, level, fmt, kind)


def _removed(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a rectangle or a square of a certain area is removed from the larger one; what is the resulting
    area? There you just subtract.' Easy: the two areas are given. Medium: the dimensions of both are given (a hole
    in the middle, shaded region drawn). Hard: a square is cut from each of the four corners of a rectangle."""
    fam = "removed_area"
    u = rng.choice(UNITS)
    W, H = rng.randint(8, 24), rng.randint(6, 18)
    big = W * H
    square = W == H or rng.random() < 0.3
    if square:
        H = W
        big = W * W
    shape = "square" if square else "rectangle"
    if kind == "areas":
        what = rng.choice(["square", "rectangle"])
        small = rng.randint(2, int(math.isqrt(big // 2))) ** 2 if what == "square" else rng.randint(4, big // 2)
        stem = (
            f"A {what} with an area of {small} square {u} is removed from a larger {shape} with an area of {big} square "
            f"{u}. " + ask(fmt, "area of the remaining region", f"square {u}")
        )
        ans = big - small
        steps = [f"Remaining area = larger area {MINUS} removed area = {big} {MINUS} {small} = {ans} square {u}."]
        wrong = [
            (big + small, "this adds the areas instead of subtracting"),
            (small, "this is the area that was removed"),
            (big, "this is the larger area before anything is removed"),
            (big - 2 * small, "this subtracts the removed area twice"),
            (Fraction(big - small, 2), "this halves the remaining area"),
        ]
        truth = {"kind": kind, "big": big, "small": small}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    if kind == "dims":
        w, h = rng.randint(2, W - 2), rng.randint(2, H - 2)
        corner = rng.random() < 0.5
        place = "from a corner of" if corner else "from the inside of"
        stem = (
            f"A rectangle that is {w} {u} by {h} {u} is cut {place} a {shape} that is {W} {u} by {H} {u}, as shown. "
            + ask(fmt, "area of the shaded region", f"square {u}")
        )
        ans = big - w * h
        steps = [f"The larger {shape}: {W} × {H} = {big}.", f"The piece removed: {w} × {h} = {w * h}.", f"Shaded area = {big} {MINUS} {w * h} = {ans} square {u}."]
        wrong = [
            (big + w * h, "this adds the two areas instead of subtracting"),
            ((W - w) * (H - h), "this subtracts the sides first, then multiplies"),
            (big, "this is the whole shape before the piece is removed"),
            (2 * (W + H) - 2 * (w + h), "this subtracts perimeters, not areas"),
            (big - 2 * w * h, "this subtracts the removed piece twice"),
            (w * h, "this is the area of the piece removed"),
        ]
        truth = {"kind": kind, "W": W, "H": H, "w": w, "h": h}
        fig = cutout_fig(f"{W} {u}", f"{H} {u}", f"{w} {u}", f"{h} {u}", corner)
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth, figure=fig)
    # corners: a square of side s is cut from each corner
    s_ = rng.randint(1, min(W, H) // 3)
    kind_word = "rectangular" if shape == "rectangle" else shape
    stem = (
        f"A {kind_word} piece of cardboard is {W} {u} by {H} {u}. A square that is {s_} {SINGULAR[u] if s_ == 1 else u} on each side is cut from each "
        f"of its four corners. " + ask(fmt, "area of the cardboard that is left", f"square {u}")
    )
    ans = big - 4 * s_ * s_
    steps = [f"The whole piece: {W} × {H} = {big}.", f"Four squares: 4 × {s_}² = {4 * s_ * s_}.", f"Left: {big} {MINUS} {4 * s_ * s_} = {ans} square {u}."]
    wrong = [
        (big - s_ * s_, "this removes only one corner square"),
        (big - 4 * s_, "this subtracts 4 × the side instead of 4 × the area of each square"),
        ((W - 2 * s_) * (H - 2 * s_), "this is the middle rectangle only; the four flaps between the corners are "
         "still there"),
        (big - 2 * s_ * s_, "this removes only two of the four squares"),
        (big - 8 * s_ * s_, "this counts each corner square twice"),
        (4 * s_ * s_, "this is the area cut away, not the area left"),
    ]
    truth = {"kind": kind, "W": W, "H": H, "s": s_}
    return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)


VARIANTS["removed_area"] = {
    "easy": [("areas", 1, 0.3)],
    "medium": [("dims", 1, 0.3)],
    "hard": [("corners", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 18. similar shapes: area of the other


def similar_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "similar_area", level, fmt)
    return retry(_sim_area, rng, level, fmt, kind)


def _sim_area(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'similar parallelograms or whatever it is: the side lengths of one are however many times longer
    than the other; the area of one is X square units; what's the area of the other one? Use any kind of shape, as
    long as it makes sense' (not a circle). Easy: the larger one's area, whole factor. Medium: the smaller one's area
    (divide by k²). Hard: the factor is a fraction (3/2, 5/2) or comes from one pair of matching sides."""
    fam = "similar_area"
    shape = rng.choice(["parallelogram", "rectangle", "triangle", "trapezoid", "rhombus", "hexagon", "pentagon"])
    u = rng.choice(UNITS)
    if kind == "sides":
        a = rng.randint(3, 12)
        num_, den = rng.choice([(3, 2), (5, 2), (4, 3), (5, 3), (2, 1), (3, 1)])
        if a % den:
            return None
        b = a * num_ // den
        k = Fraction(num_, den)
        A1 = rng.randint(4, 60)
        A2 = A1 * k * k
        if A2.denominator != 1:
            return None
        stem = (
            f"{shape.capitalize()}s P and Q are similar. A side of {shape} P is {a} {u} long, and the corresponding "
            f"side of {shape} Q is {b} {u} long. The area of {shape} P is {A1} square {u}. "
            + ask(fmt, f"area of {shape} Q", f"square {u}")
        )
        steps = [
            f"The scale factor from P to Q is {b}/{a} = {num(k)}.",
            f"Areas change by the square of the scale factor: {sq(num(k))} = {num(k * k)}.",
            f"Area of Q = {A1} × {num(k * k)} = {num(A2)} square {u}.",
        ]
        wrong = [
            (A1 * k, f"this multiplies by {num(k)}; areas grow by its square"),
            (A1 / (k * k), "this uses the scale factor the wrong way round"),
            (A1 + (b - a), "this adds the difference of the sides"),
            (A1 * k * k * k, "this cubes the factor, as for volume"),
        ]
        truth = {"kind": kind, "a": a, "b": b, "A1": A1}
        return item(fam, level, fmt, kind, stem, A2, steps, wrong, truth, fractions=A2.denominator != 1)
    k = rng.choice([2, 3, 4, 5])
    small_area = rng.randint(3, 30)
    big_area = small_area * k * k
    if kind == "bigger":
        stem = (
            f"{shape.capitalize()}s A and B are similar. Each side of {shape} B is {k} times as long as the "
            f"corresponding side of {shape} A. The area of {shape} A is {small_area} square {u}. "
            + ask(fmt, f"area of {shape} B", f"square {u}")
        )
        ans = big_area
        steps = [f"Areas change by the square of the side factor: {k}² = {k * k}.", f"Area of B = {small_area} × {k * k} = {ans} square {u}."]
        wrong = [
            (small_area * k, f"this multiplies by {k}; areas grow by {k}²"),
            (small_area * 2 * k, f"this multiplies by 2 × {k} instead of {k}²"),
            (small_area * k**3, f"this multiplies by {k}³, the factor for volume"),
            (small_area + k, f"this adds {k}"),
        ]
        truth = {"kind": kind, "k": k, "A": small_area}
        return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)
    stem = (
        f"{shape.capitalize()}s A and B are similar. Each side of {shape} A is {k} times as long as the corresponding "
        f"side of {shape} B. The area of {shape} A is {big_area} square {u}. " + ask(fmt, f"area of {shape} B", f"square {u}")
    )
    ans = small_area
    steps = [f"B is the smaller one: its area is the area of A divided by {k}² = {k * k}.", f"Area of B = {big_area} ÷ {k * k} = {ans} square {u}."]
    wrong = [
        (Fraction(big_area, k), f"this divides by {k}; areas shrink by {k}²"),
        (big_area * k * k, "this multiplies instead of dividing"),
        (Fraction(big_area, 2 * k), f"this divides by 2 × {k} instead of {k}²"),
        (big_area - k * k, f"this subtracts {k}² instead of dividing"),
        (Fraction(big_area, k**3), f"this divides by {k}³, the factor for volume"),
    ]
    truth = {"kind": kind, "k": k, "A": big_area}
    return item(fam, level, fmt, kind, stem, ans, steps, wrong, truth)


VARIANTS["similar_area"] = {
    "easy": [("bigger", 1, 0.3)],
    "medium": [("smaller", 1, 0.3)],
    "hard": [("sides", 1, 0.3)],
}


# ----------------------------------------------------------------------------- 19. percent change of both sides


def rect_percent_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "rect_percent_area", level, fmt)
    return retry(_rect_pct, rng, level, fmt, kind)


def _rect_pct(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a rectangle with a certain area; each of the length and the width are increased by a certain
    percent; what's the area of the new version?' Easy: only the length changes. Medium: both increase by the same
    percent. Hard: one increases and the other decreases, by different percents."""
    fam = "rect_percent_area"
    u = rng.choice(UNITS)
    A = rng.choice([40, 50, 60, 80, 100, 120, 150, 200, 240, 300, 400])
    if kind == "one":
        p = rng.choice([10, 20, 25, 30, 50])
        f1, f2 = Fraction(100 + p, 100), Fraction(1)
        change = f"The length of the rectangle is increased by {p}%, and the width stays the same."
    elif kind == "same":
        p = rng.choice([10, 20, 25, 30, 50])
        f1 = f2 = Fraction(100 + p, 100)
        change = f"Both the length and the width of the rectangle are increased by {p}%."
    else:
        p, q = rng.choice([10, 20, 25, 30, 50]), rng.choice([10, 20, 25, 40])
        f1, f2 = Fraction(100 + p, 100), Fraction(100 - q, 100)
        change = f"The length of the rectangle is increased by {p}%, and the width is decreased by {q}%."
    new = A * f1 * f2
    if (new * 10).denominator != 1:
        return None
    stem = f"A rectangle has an area of {A} square {u}. {change} " + ask(fmt, "area of the new rectangle", f"square {u}")
    pf = lambda f: num(f) if f.denominator == 1 else mm.dec(f)  # noqa: E731
    steps = [
        f"Increasing by p% multiplies by 1 + p/100; decreasing multiplies by 1 {MINUS} p/100.",
        f"New area = {A} × {pf(f1)}" + (f" × {pf(f2)}" if f2 != 1 else "") + f" = {mm.dec(new)} square {u}.",
    ]
    pct = (f1 - 1) * 100
    if kind == "one":
        wrong = [
            (A * f1 * f1, "this increases the width too, but only the length changed"),
            (A + pct, f"this adds {num(pct)} to the area instead of increasing it by {num(pct)}%"),
            (A, "this is the original area"),
            (A * (f1 - 1), "this is only the increase, not the new area"),
        ]
    elif kind == "same":
        wrong = [
            (A * (2 * f1 - 1), f"this adds the two {num(pct)}% increases ({num(2 * pct)}% in all) instead of "
             "multiplying the factors"),
            (A * f1, "this increases the area by the percent only once"),
            (A, "this is the original area"),
            (A + 2 * pct, "this adds the percents to the area as numbers"),
        ]
    else:
        wrong = [
            (A * (f1 + f2 - 1), "this adds and subtracts the percents instead of multiplying the factors"),
            (A * f1, "this applies only the length's change"),
            (A * f2, "this applies only the width's change"),
            (A, "this is the original area"),
            (A * f1 * (2 - f2), "this increases the width instead of decreasing it"),
        ]
    truth = {"kind": kind, "A": A, "f1": f1, "f2": f2}
    it = item(fam, level, fmt, kind, stem, new, steps, wrong, truth, fractions=new.denominator != 1)
    if it is not None and new.denominator != 1:
        it.decimals = it.spr_decimal = True
    return it


VARIANTS["rect_percent_area"] = {
    "easy": [("one", 1, 0.3)],
    "medium": [("same", 1, 0.3)],
    "hard": [("mixed", 1, 0.3)],
}


# ============================================================================= 2. Lines, angles, and triangles

LINES = SKILLS[1]


class Fig:
    """A figure drawn from named points: segments, full lines, angle labels, side labels, right-angle marks, and
    parallel arrows. The canvas fits whatever was drawn (plus a margin)."""

    def __init__(self):
        self.body: list[str] = []
        self.pts: dict[str, tuple[float, float]] = {}
        self.xs: list[float] = []
        self.ys: list[float] = []

    def _see(self, x, y, pad=0):
        self.xs += [x - pad, x + pad]
        self.ys += [y - pad, y + pad]

    def pt(self, name, x, y, label=True, away=None, dot=False):
        """A point; its letter is placed away from `away` (a point) or below-left by default."""
        self.pts[name] = (x, y)
        self._see(x, y)
        if dot:
            self.body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{INK}"/>')
        if label:
            ax, ay = away if away else (x + 1, y - 1)
            dx, dy = x - ax, y - ay
            n = math.hypot(dx, dy) or 1
            lx, ly = x + dx / n * 15, y + dy / n * 15 + 5
            self.body.append(_t(lx, ly, name, italic=False))
            self._see(lx, ly, 10)
        return self

    def seg(self, a, b, dash=False, ext=0.0):
        (x1, y1), (x2, y2) = self.pts[a], self.pts[b]
        if ext:
            dx, dy = x2 - x1, y2 - y1
            n = math.hypot(dx, dy)
            x1, y1, x2, y2 = x1 - dx / n * ext, y1 - dy / n * ext, x2 + dx / n * ext, y2 + dy / n * ext
            self._see(x1, y1)
            self._see(x2, y2)
        self.body.append(_l(x1, y1, x2, y2, dash=dash, w=1.6))
        return self

    def angle(self, v, a, b, text, r=30, size=13):
        """Label the angle a-v-b (the smaller one) on its bisector."""
        (vx, vy), (ax, ay), (bx, by) = self.pts[v], self.pts[a], self.pts[b]
        ua = ((ax - vx), (ay - vy))
        ub = ((bx - vx), (by - vy))
        na, nb = math.hypot(*ua), math.hypot(*ub)
        mx, my = ua[0] / na + ub[0] / nb, ua[1] / na + ub[1] / nb
        nm = math.hypot(mx, my) or 1
        r = r + max(0, len(text) - 3) * 3.2  # longer labels ("(2x + 20)°") sit further out
        # in a narrow angle, move the label out until it fits between the two sides
        turn = math.acos(max(-1.0, min(1.0, (ua[0] * ub[0] + ua[1] * ub[1]) / (na * nb))))
        r = max(r, min((len(text) * size * 0.26 + 5) / math.sin(turn / 2), 0.62 * min(na, nb)))
        lx, ly = vx + mx / nm * r, vy + my / nm * r + 5
        self.body.append(_t(lx, ly, text, size=size))
        self._see(lx, ly, 18)
        return self

    def side(self, a, b, text, flip=False, off=14, size=13):
        """Label the segment a-b beside its midpoint (on the left of a->b, or the right with flip)."""
        (x1, y1), (x2, y2) = self.pts[a], self.pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        nx, ny = (dy / n, -dx / n) if not flip else (-dy / n, dx / n)
        lx, ly = (x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off + 5
        self.body.append(_t(lx, ly, text, size=size))
        self._see(lx, ly, 20)
        return self

    def right(self, v, a, b, s=10):
        (vx, vy), (ax, ay), (bx, by) = self.pts[v], self.pts[a], self.pts[b]
        na, nb = math.hypot(ax - vx, ay - vy), math.hypot(bx - vx, by - vy)
        self.body.append(_right(vx, vy, (ax - vx) / na, (ay - vy) / na, (bx - vx) / nb, (by - vy) / nb, s))
        return self

    def arrows(self, a, b, n=1):
        """Parallel marks (small chevrons) at the middle of a-b."""
        (x1, y1), (x2, y2) = self.pts[a], self.pts[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        for i in range(n):
            cx, cy = (x1 + x2) / 2 + ux * (i * 7), (y1 + y2) / 2 + uy * (i * 7)
            p1 = (cx - ux * 6 + uy * 5, cy - uy * 6 - ux * 5)
            p2 = (cx - ux * 6 - uy * 5, cy - uy * 6 + ux * 5)
            self.body.append(
                f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {cx:.1f},{cy:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="none" '
                f'stroke="{INK}" stroke-width="1.4"/>'
            )
        return self

    def text(self, x, y, s, size=13, anchor="middle", italic=False):
        self.body.append(_t(x, y, s, anchor=anchor, size=size, italic=italic))
        self._see(x, y, 14)
        return self

    def svg(self, label: str, note: bool = True) -> str:
        pad = 22
        x0, y0 = min(self.xs) - pad, min(self.ys) - pad
        w, h = max(self.xs) - x0 + pad, max(self.ys) - y0 + pad
        if w < 300:  # room for "Note: Figure not drawn to scale."
            x0 -= (300 - w) / 2
            w = 300
        inner = "".join(self.body)
        body = [f'<g transform="translate({-x0:.1f},{-y0:.1f})">{inner}</g>']
        return _svg(int(w), int(h), body, label, note=note)


def _dir(x, y, deg, d):
    """The point d away from (x, y) in direction deg (degrees, counterclockwise from the right; screen y is down)."""
    return x + d * math.cos(math.radians(deg)), y - d * math.sin(math.radians(deg))


def deg(v) -> str:
    return f"{num(v)}°"


def ltext(fam, level, variant, stem, key, steps, wrong, truth, figure="", fixed=None) -> MathItem | None:
    """Multiple choice with text choices, Lines skill (fixed=a set order, like I only / II only / ...)."""
    if fixed:
        return MathItem(
            fam, LINES, level, "mcq", stem, Fraction(0), steps, wrong, key_text=key, figure=figure, truth=truth,
            variant=variant, fixed_choices=list(fixed),
        )
    return text_item(fam, level, variant, stem, key, steps, wrong, truth, figure=figure, skill=LINES)


def litem(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure="") -> MathItem | None:
    """A numeric question in the Lines skill; angle answers are whole degrees, wrong ones must be 1-179."""
    return item(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure=figure, skill=LINES)


# ----------------------------------------------------------------------------- figures for angles


def lines_fig(dirs: list[float], labels: dict[int, str], center="O") -> str:
    """Lines through one point. dirs are the directions of the lines (0-180); sector i runs between consecutive
    rays counterclockwise from the first. labels maps a sector number to its text."""
    f = Fig()
    cx, cy, R = 0.0, 0.0, 140
    rays = sorted([d % 360 for d in dirs] + [(d + 180) % 360 for d in dirs])
    f.pts["O"] = (cx, cy)
    f._see(cx, cy)
    for i, d in enumerate(rays):
        f.pts[f"r{i}"] = _dir(cx, cy, d, R)
        f._see(*f.pts[f"r{i}"])
    for i in range(len(dirs)):
        f.seg(f"r{i}", f"r{i + len(dirs)}")
    for i, text in labels.items():
        f.angle("O", f"r{i}", f"r{(i + 1) % len(rays)}", text, r=40)
    return f.svg("Lines that meet at one point")


POS = ["UR", "UL", "LL", "LR"]  # the four angles at a crossing: upper right, upper left, lower left, lower right


def parallel_fig(theta: float, labels: dict[tuple[str, str], str], names=("ℓ", "m", "t"), marked=True) -> str:
    """Two parallel lines (ℓ above m) cut by transversal t at angle theta. labels maps (line, position) to text,
    line 'top' or 'bot', position one of POS. marked=False leaves out the parallel arrows, for questions that ask what
    would prove the lines parallel."""
    f = Fig()
    gap = 130
    tx, ty = 0.0, 0.0
    bx = tx - gap / math.tan(math.radians(theta))
    by = gap
    f.pts["T"], f.pts["B"] = (tx, ty), (bx, by)
    f.pts["tl"], f.pts["tr"] = (min(tx, bx) - 150, ty), (max(tx, bx) + 150, ty)
    f.pts["bl"], f.pts["br"] = (min(tx, bx) - 150, by), (max(tx, bx) + 150, by)
    f.pts["t1"], f.pts["t2"] = _dir(tx, ty, theta, 80), _dir(bx, by, theta + 180, 80)
    for k in ("tl", "tr", "bl", "br", "t1", "t2"):
        f._see(*f.pts[k])
    f.seg("tl", "tr").seg("bl", "br").seg("t1", "t2")
    f.pts["ta"], f.pts["tb"] = (f.pts["tl"][0] + 30, ty), (f.pts["tl"][0] + 70, ty)
    f.pts["ba"], f.pts["bb"] = (f.pts["bl"][0] + 30, by), (f.pts["bl"][0] + 70, by)
    if marked:
        f.arrows("ta", "tb").arrows("ba", "bb")
    f.text(f.pts["tr"][0] + 12, ty + 5, names[0], italic=True, anchor="start")
    f.text(f.pts["br"][0] + 12, by + 5, names[1], italic=True, anchor="start")
    f.text(f.pts["t1"][0] + 6, f.pts["t1"][1] - 6, names[2], italic=True, anchor="start")
    for (line, pos), text in labels.items():
        v = "T" if line == "top" else "B"
        vx, vy = f.pts[v]
        right, up = (vx + 100, vy), _dir(vx, vy, theta, 100)
        left, down = (vx - 100, vy), _dir(vx, vy, theta + 180, 100)
        f.pts["_r"], f.pts["_u"], f.pts["_l"], f.pts["_d"] = right, up, left, down
        a, b = {"UR": ("_r", "_u"), "UL": ("_u", "_l"), "LL": ("_l", "_d"), "LR": ("_d", "_r")}[pos]
        f.angle(v, a, b, text, r=26)
    return f.svg("Two parallel lines cut by a transversal" if marked else "Lines ℓ and m cut by line t")


def pos_measure(pos: str, a: int) -> int:
    """At each crossing, upper right and lower left measure a; upper left and lower right measure 180 - a."""
    return a if pos in ("UR", "LL") else 180 - a


def relation(p1: str, p2: str) -> str:
    """How angle p1 at the top crossing relates to angle p2 at the bottom crossing."""
    if p1 == p2:
        return "corresponding angles"
    pairs = {
        ("LL", "UR"): "alternate interior angles", ("LR", "UL"): "alternate interior angles",
        ("UL", "LR"): "alternate exterior angles", ("UR", "LL"): "alternate exterior angles",
        ("LL", "UL"): "same-side interior angles", ("LR", "UR"): "same-side interior angles",
        ("UL", "LL"): "same-side exterior angles", ("UR", "LR"): "same-side exterior angles",
    }
    if (p1, p2) in pairs:
        return pairs[(p1, p2)]
    near = {"UR": "upper right", "UL": "upper left", "LL": "lower left", "LR": "lower right"}
    link = "vertical to" if pos_measure(p1, 45) == pos_measure(p2, 45) else "next to"
    return (f"linked through the {near[p2]} angle at the top crossing: it matches x (corresponding angles) and is "
            f"{link} the given angle")


# ----------------------------------------------------------------------------- L1. what proves similarity?


def tri_pair_fig(k: float = 1.4, labels_1: dict | None = None, labels_2: dict | None = None) -> str:
    """Triangles ABC and DEF (DEF a scaled copy, placed to the right), with optional side and angle labels:
    labels_x maps ('side', 'AB') or ('angle', 'B') to text."""
    f = Fig()
    k = min(max(k, 1.15), 1.6)  # not to scale: keep both triangles a readable size
    A, B, C = (0, 120), (30, 0), (130, 120)
    f.pt("A", *A, away=(55, 70)).pt("B", *B, away=(55, 70)).pt("C", *C, away=(55, 70))
    ox = 200
    D, E, Fp = (ox, 120 + 0), (ox + 30 * k, 120 - 120 * k), (ox + 130 * k, 120)
    cen2 = (ox + 55 * k, 120 - 50 * k)
    f.pt("D", *D, away=cen2).pt("E", *E, away=cen2).pt("F", *Fp, away=cen2)
    for p, q in (("A", "B"), ("B", "C"), ("C", "A"), ("D", "E"), ("E", "F"), ("F", "D")):
        f.seg(p, q)
    for labels in (labels_1 or {}, labels_2 or {}):
        for (kind, name), text in labels.items():
            if kind == "side":
                a, b = name[0], name[1]
                order = "ABCDEF"
                flip = order.index(a) > order.index(b)
                f.side(a, b, text, flip=not flip if a in "AD" or b in "AD" else flip)
            else:
                v = name
                others = [p for p in ("ABC" if v in "ABC" else "DEF") if p != v]
                f.angle(v, others[0], others[1], text, r=28)
    return f.svg("Triangles ABC and DEF")


def similarity_condition(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "similarity_condition", level, "mcq")
    return retry(_sim_cond, rng, level, kind)


def _sim_cond(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: two triangles; matching angles are equal (the same letter position) and a pair of matching sides
    is given; 'what additional piece of information is needed to prove that they are similar?' Easy: angle-angle
    (one more pair of matching angles). Medium: side-angle-side (the other pair of sides next to the equal angle, in
    the same ratio). Hard: side-angle-side with a fraction ratio; the tempting wrong answers use the side opposite
    the angle (side-side-angle, which proves nothing) or the right sides in the wrong ratio."""
    fam = "similarity_condition"
    ang = rng.randint(35, 75)
    if kind == "AA":
        c = rng.randint(30, 70)
        stem = (
            f"In triangles ABC and DEF, angle B and angle E each measure {ang}°. Which of the following additional "
            "pieces of information is sufficient to prove that triangle ABC is similar to triangle DEF?"
        )
        key = f"The measures of angle C and angle F are each {c}°."
        wrong = [
            (f"The measures of angle C and angle D are each {c}°.", "angle D matches angle A, not angle C, so these "
             "angles are not a matching pair"),
            ("AB = DE", "one pair of equal sides with one pair of equal angles is not enough"),
            (f"The measure of angle A is {c}° and the measure of angle F is {180 - ang - c}°.", "these give angle C "
             f"= {180 - ang - c}° and angle D = {c}°... no: they don't show a second matching pair is equal"),
            (f"The measure of angle C is {c}° and the measure of angle F is {c + 5}°.", "these angles are not equal"),
        ]
        wrong[2] = (
            f"The measure of angle A is {c}° and the measure of angle F is {c}°.",
            "angle A matches angle D, not angle F, so these equal angles are not a matching pair",
        )
        steps = [
            "Two triangles are similar if two pairs of matching angles are equal (angle-angle).",
            f"Angle B = angle E is one pair. Angle C and angle F are the next matching pair, so C = F = {c}° is enough.",
        ]
        fig = tri_pair_fig(1.4, {("angle", "B"): f"{ang}°"}, {("angle", "E"): f"{ang}°"})
        return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind}, figure=fig)
    # SAS: AB and DE given in ratio r; the other sides next to angle B are BC and EF
    num_, den = (rng.choice([2, 3]), 1) if kind == "SAS" else rng.choice([(3, 2), (5, 2), (4, 3), (5, 3)])
    r = Fraction(num_, den)
    ab = den * rng.randint(2, 6)
    de = ab * r
    bc = den * rng.randint(2, 7)
    if bc == ab:
        return None
    ef = bc * r
    ac = den * rng.randint(2, 7)
    df = ac * r
    stem = (
        f"In triangles ABC and DEF, angle B and angle E each measure {ang}°, AB = {num(ab)}, and DE = {num(de)}. "
        "Which of the following additional pieces of information is sufficient to prove that triangle ABC is similar "
        "to triangle DEF?"
    )
    key = f"BC = {num(bc)} and EF = {num(ef)}"
    wrong = [
        (f"AC = {num(ac)} and DF = {num(df)}", "AC and DF are not next to the equal angles (side-side-angle), so "
         "this does not prove similarity"),
        (f"BC = {num(bc)} and EF = {num(bc + de - ab)}", f"EF would need to be {num(r)} times BC; this adds "
         f"{num(de - ab)} instead"),
        (f"BC = {num(bc)} and EF = {num(bc)}", f"EF would need to be {num(r)} times BC, like DE is {num(r)} times AB"),
        (f"AC = {num(ac)} and EF = {num(ac * r)}", "AC and EF are not matching sides"),
    ]
    steps = [
        "Side-angle-side similarity: the angles are equal, and the two pairs of sides that form them are in the same "
        "ratio.",
        f"The sides forming angle B are AB and BC; for angle E, DE and EF. DE ÷ AB = {num(de)} ÷ {num(ab)} = "
        f"{num(r)}.",
        f"So EF must be {num(r)} × BC: BC = {num(bc)} and EF = {num(ef)} works.",
    ]
    if wrong[1][0] == key or wrong[1][0] == wrong[2][0]:
        return None
    fig = tri_pair_fig(float(r), {("angle", "B"): f"{ang}°", ("side", "AB"): num(ab)},
                       {("angle", "E"): f"{ang}°", ("side", "DE"): num(de)})
    return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind}, figure=fig)


VARIANTS["similarity_condition"] = {
    "easy": [("AA", 1, 0.0)],
    "medium": [("SAS", 1, 0.0)],
    "hard": [("SAS_frac", 1, 0.0)],
}


# ----------------------------------------------------------------------------- L2. vertical and supplementary angles


def intersecting_lines(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "intersecting_lines", level, fmt)
    return retry(_inter, rng, level, fmt, kind)


def _inter(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a bunch of different lines, and you have to figure out, based on supplementary angles and
    vertical angles, what the equivalent angle is.' Easy: two lines, one angle given, x is the vertical angle or
    the one next to it. Medium: vertical angles written with x ((3x + 10)° and (5x − 30)°): find x or the angle
    next to them. Hard: three lines through one point; two angles given, one of them across from where it is
    needed."""
    fam = "intersecting_lines"
    if kind == "two":
        a = rng.randint(25, 155)
        if a == 90:
            return None
        across = rng.random() < 0.5
        lab = {0: f"{a}°", (2 if across else 1): "x°"}
        fig = lines_fig([0, a], lab)
        ans = a if across else 180 - a
        stem = "In the figure, two lines intersect. What is the value of x?"
        steps = (
            ["Vertical angles (across from each other) are equal.", f"x = {a}."]
            if across
            else ["Angles next to each other along a line add to 180°.", f"x = 180 {MINUS} {a} = {ans}."]
        )
        wrong = [
            (180 - ans, "this is the angle next to x, not x" if across else "this uses the vertical angle; x is next "
             "to the given angle, not across from it"),
            (90 - a if a < 90 else a - 90, "this treats the angles as adding to 90°"),
            (360 - a, "this subtracts from 360°"),
            (2 * a, "this doubles the given angle") if 2 * a < 180 else (Fraction(a, 2), "this halves the given angle"),
        ]
        return litem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "a": a, "across": across}, fig)
    if kind == "expr":
        x = rng.randint(8, 30)
        p, q = rng.randint(2, 4), 0
        q = p + rng.randint(1, 3)
        c1 = rng.randint(-10, 30)
        c2 = p * x + c1 - q * x
        v = p * x + c1
        if not 20 < v < 160 or v == 90 or c2 == 0:
            return None
        e1 = f"({p}x + {c1})°" if c1 >= 0 else f"({p}x {MINUS} {-c1})°"
        e2 = f"({q}x + {c2})°" if c2 >= 0 else f"({q}x {MINUS} {-c2})°"
        want_adj = rng.random() < 0.5
        lab = {0: e1, 2: e2}
        if want_adj:
            lab[1] = "y°"
        fig = lines_fig([0, v], lab)
        if want_adj:
            stem = "In the figure, two lines intersect. What is the value of y?"
            ans = 180 - v
        else:
            stem = "In the figure, two lines intersect. What is the value of x?"
            ans = x
        steps = [
            f"The two labeled angles are vertical angles, so they are equal: {e1[1:-2]} = {e2[1:-2]}.",
            f"Solve: x = {x}, so each of those angles is {v}°.",
        ]
        if want_adj:
            steps.append(f"y is next to them along a line: y = 180 {MINUS} {v} = {ans}.")
        wrong = (
            [
                (v, "this is the measure of the labeled angles, not y"),
                (x, "this is the value of x, not y"),
                (90 - v if v < 90 else v - 90, "this treats the angles as adding to 90°"),
                (360 - 2 * v, "this subtracts both labeled angles from 360° (that is 2y)"),
            ]
            if want_adj
            else [
                (v, "this is the measure of the angle, not x"),
                (Fraction(180 - c1 - c2, p + q), "this sets the angles adding to 180°, as if they were next to each other"),
                (Fraction(c1 + c2, q - p) if q != p else 0, "this moves a constant with the wrong sign"),
                (Fraction(abs(c2 - c1), p + q), "this adds the x-terms instead of subtracting them"),
            ]
        )
        return litem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "x": x, "v": v, "adj": want_adj}, fig)
    # three lines: sectors 0,1,2 make a straight angle; label sector 0 = a, sector 4 (vertical to 1) = b, sector 2 = x
    a, b = rng.randint(30, 80), rng.randint(30, 80)
    x = 180 - a - b
    if x < 20:
        return None
    fig = lines_fig([0, a, a + b], {0: f"{a}°", 4: f"{b}°", 2: "x°"})
    stem = "In the figure, three lines intersect at one point. What is the value of x?"
    steps = [
        f"The {b}° angle is vertical to the angle between the {a}° angle and x, so that angle is also {b}°.",
        f"The {a}° angle, the {b}° angle, and x lie along one line: x = 180 {MINUS} {a} {MINUS} {b} = {x}.",
    ]
    wrong = [
        (180 - a, f"this leaves out the {b}° angle"),
        (180 - b, f"this leaves out the {a}° angle"),
        (360 - a - b, "this subtracts from 360° instead of 180°"),
        (abs(a - b) if a != b else 0, "this subtracts the two given angles"),
        (a + b, "this adds the given angles"),
    ]
    return litem(fam, level, fmt, kind, stem, x, steps, wrong, {"kind": kind, "a": a, "b": b}, fig)


VARIANTS["intersecting_lines"] = {
    "easy": [("two", 1, 0.3)],
    "medium": [("expr", 1, 0.4)],
    "hard": [("three", 1, 0.4)],
}


# ----------------------------------------------------------------------------- L3. parallel lines


def parallel_angles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "parallel_angles", level, fmt)
    return retry(_par, rng, level, fmt, kind)


def tri_between_fig(alpha: int, beta: int) -> str:
    """Parallel lines ℓ (top, through A and B) and m (bottom, through C); segments CA and CB. Labeled: the angle
    outside the triangle at A (between ℓ to the left and AC), the angle at C between m to the right and CB, and x
    at C inside the triangle."""
    f = Fig()
    h = 130
    A = (0.0, 0.0)
    C = (h / math.tan(math.radians(alpha)), h)
    B = (C[0] + h / math.tan(math.radians(beta)), 0.0)
    f.pt("A", *A, away=(A[0] + 20, A[1] + 40)).pt("B", *B, away=(B[0] - 20, B[1] + 40)).pt("C", *C, away=(C[0], C[1] - 40))
    f.pts["l1"], f.pts["l2"] = (A[0] - 120, 0), (B[0] + 80, 0)
    f.pts["m1"], f.pts["m2"] = (A[0] - 120, h), (B[0] + 80, h)
    for k in ("l1", "l2", "m1", "m2"):
        f._see(*f.pts[k])
    f.seg("l1", "l2").seg("m1", "m2").seg("A", "C").seg("B", "C")
    f.pts["a1"], f.pts["a2"] = (A[0] - 100, 0), (A[0] - 70, 0)
    f.pts["b1"], f.pts["b2"] = (A[0] - 100, h), (A[0] - 70, h)
    f.arrows("a1", "a2").arrows("b1", "b2")
    f.text(f.pts["l2"][0] + 10, 5, "ℓ", italic=True, anchor="start").text(f.pts["m2"][0] + 10, h + 5, "m", italic=True, anchor="start")
    f.pts["Lft"], f.pts["Rgt"] = (A[0] - 60, 0), (C[0] + 60, h)
    f.angle("A", "Lft", "C", f"{180 - alpha}°", r=26)
    f.angle("C", "Rgt", "B", f"{beta}°", r=30)
    f.angle("C", "A", "B", "x°", r=30)
    return f.svg("Parallel lines with a triangle between them")


def _par(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: parallel lines and corresponding angles, 'you can make it multi-step, you can make it kind of
    direct, depends on the difficulty'; and 'a lot of parallel lines and lines crossing through, and you have to use
    your angles' (his example: 122° outside gives 58° inside, 58 + 43 = 101, so the third angle is 79°). Easy: one
    angle at the top crossing, x at the bottom crossing. Medium: the two angles are written with x. Hard: a triangle
    between the two parallel lines."""
    fam = "parallel_angles"
    if kind in ("direct", "expr"):
        a = rng.randint(35, 145)
        if a == 90:
            return None
        p1, p2 = rng.choice(POS), rng.choice(POS)
        m1, m2 = pos_measure(p1, a), pos_measure(p2, a)
        rel = relation(p1, p2)
        if kind == "direct":
            fig = parallel_fig(a, {("top", p1): f"{m1}°", ("bot", p2): "x°"})
            stem = "In the figure, line ℓ is parallel to line m, and line t intersects both. What is the value of x?"
            steps = [
                f"Where t crosses ℓ and m, the angles at matching places are equal; angles next to each other add to "
                f"180°. The {m1}° angle and x are {rel}.",
                f"x = {m2}." if m1 == m2 else f"So x = 180 {MINUS} {m1} = {m2}.",
            ]
            wrong = [
                (180 - m2, "this is the angle next to x" if m1 == m2 else "this treats the angles as equal; they add "
                 "to 180°"),
                (90 - m1 if m1 < 90 else m1 - 90, "this treats the angles as adding to 90°"),
                (360 - m1, "this subtracts from 360°"),
                (Fraction(m1, 2), "this halves the given angle"),
            ]
            return litem(fam, level, fmt, kind, stem, m2, steps, wrong, {"kind": kind, "a": a, "p1": p1, "p2": p2}, fig)
        x = rng.randint(6, 30)
        c1 = m1 - 3 * x if m1 - 3 * x > 0 else None
        p, q = rng.choice([(2, 3), (3, 4), (2, 5), (3, 5), (4, 5)])
        c1, c2 = m1 - p * x, m2 - q * x
        if c1 == 0 or c2 == 0 or abs(c1) > 60 or abs(c2) > 60:
            return None
        e1 = f"({p}x + {c1})°" if c1 > 0 else f"({p}x {MINUS} {-c1})°"
        e2 = f"({q}x + {c2})°" if c2 > 0 else f"({q}x {MINUS} {-c2})°"
        fig = parallel_fig(a, {("top", p1): e1, ("bot", p2): e2})
        stem = "In the figure, line ℓ is parallel to line m, and line t intersects both. What is the value of x?"
        same = m1 == m2
        steps = [
            f"The labeled angles are {rel}, so they are {'equal' if same else 'supplementary (they add to 180°)'}."
            if "linked" not in rel else f"The labeled angles are {rel}; so they are "
            f"{'equal' if same else 'supplementary (they add to 180°)'}.",
            (f"{e1[1:-2]} = {e2[1:-2]}" if same else f"{e1[1:-2]} + {e2[1:-2]} = 180") + f", so x = {x}.",
        ]
        wrong = [
            (Fraction(180 - c1 - c2, p + q) if same else Fraction(c2 - c1, p - q), "this uses the wrong relationship: "
             + ("these angles are equal, not supplementary" if same else "these angles add to 180°; they are not "
                "equal")),
            (m1, "this is the measure of an angle, not x"),
            (Fraction(abs(c1 - c2), p + q), "this adds the x-terms but subtracts the constants"),
            (m2, "this is the measure of the other angle, not x"),
        ]
        return litem(fam, level, fmt, kind, stem, x, steps, wrong, {"kind": kind, "a": a, "p1": p1, "p2": p2, "x": x}, fig)
    # triangle between parallel lines
    alpha, beta = rng.randint(40, 80), rng.randint(35, 80)
    x = 180 - alpha - beta
    if x < 25:
        return None
    fig = tri_between_fig(alpha, beta)
    stem = "In the figure, line ℓ is parallel to line m. Points A and B lie on line ℓ, and point C lies on line m. What is the value of x?"
    steps = [
        f"At A, the {180 - alpha}° angle and angle CAB lie along line ℓ, so angle CAB = 180 {MINUS} {180 - alpha} = "
        f"{alpha}°.",
        f"The {beta}° angle at C and angle CBA are alternate interior angles (ℓ ∥ m), so angle CBA = {beta}°.",
        f"The angles of triangle ABC add to 180°: x = 180 {MINUS} {alpha} {MINUS} {beta} = {x}.",
    ]
    wrong = [
        (180 - (180 - alpha) - beta if 180 - (180 - alpha) - beta > 0 else 0, "this is the same as the answer"),
        (180 - beta - (180 - alpha) + 0 if False else 360 - (180 - alpha) - beta - 0, "this uses the outside angle at "
         "A as if it were inside the triangle, then subtracts from 360°"),
        (180 - beta, f"this leaves out angle CAB"),
        (alpha, "this is angle CAB"),
        (abs(180 - alpha - beta - 0) + 0 if False else (180 - alpha) - beta if (180 - alpha) > beta else 0,
         f"this subtracts {beta} from the outside angle at A"),
    ]
    wrong = [w for w in wrong if w[0] != x]
    return litem(fam, level, fmt, kind, stem, x, steps, wrong, {"kind": kind, "alpha": alpha, "beta": beta}, fig)


VARIANTS["parallel_angles"] = {
    "easy": [("direct", 1, 0.3)],
    "medium": [("expr", 1, 0.4)],
    "hard": [("between", 1, 0.4)],
}


# ----------------------------------------------------------------------------- L4. the angles of a triangle


def triangle_angles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "triangle_angles", level, fmt)
    return retry(_tri_ang, rng, level, fmt, kind)


def _tri_ang(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'in a triangle, they give you two angles, find the third one'; and 'a triangle gives the measure of
    one angle; what could be the measure of the other angle? The triangle can't go over 180 degrees.' Easy: two
    angles -> the third. Medium: which could be the measure of another angle (only one choice leaves room). Hard:
    the angles are x°, (2x + c)°, and (3x − d)°; find the largest angle."""
    fam = "triangle_angles"
    if kind == "two":
        a, b = rng.randint(25, 100), rng.randint(20, 80)
        c = 180 - a - b
        if c < 10 or len({a, b, c}) < 3:
            return None
        stem = f"In triangle PQR, the measure of angle P is {a}° and the measure of angle Q is {b}°. What is the measure, in degrees, of angle R?"
        steps = [f"The angles of a triangle add to 180°: {a} + {b} + R = 180.", f"R = 180 {MINUS} {a} {MINUS} {b} = {c}."]
        wrong = [
            (a + b, "this adds the two given angles"),
            (360 - a - b, "this subtracts from 360°"),
            (180 - a, f"this subtracts only {a}"),
            (180 - b, f"this subtracts only {b}"),
            (90 - b if 90 > b and 90 - b != c else 0, "this treats the angles as adding to 90°"),
        ]
        return litem(fam, level, fmt, kind, stem, c, steps, wrong, {"kind": kind, "a": a, "b": b})
    if kind == "could":
        a = rng.randint(50, 130)
        room = 180 - a
        ok = rng.randint(5, room - 3)
        bad = sorted(rng.sample(range(room + 1, min(179, room + 90)), 3))
        stem = f"In a triangle, one angle measures {a}°. Which of the following could be the measure of another angle of the triangle?"
        steps = [
            f"The other two angles add to 180 {MINUS} {a} = {room}°, so each is less than {room}°.",
            f"Only {ok}° is less than {room}°.",
        ]
        wrong = [(v, f"{v}° plus {a}° is already {v + a}°, more than the 180° in a triangle" if v + a > 180 else
                  f"{v}° leaves no room for the third angle") for v in bad]
        return litem(fam, level, "mcq", kind, stem, ok, steps, wrong, {"kind": kind, "a": a})
    # expressions
    x = rng.randint(15, 30)
    c, d = rng.randint(1, 20), rng.randint(1, 20)
    angles = [x, 2 * x + c, 3 * x - d]
    if sum(angles) != 180:
        d = 6 * x + c - 180
        angles = [x, 2 * x + c, 3 * x - d]
        if d <= 0 or d > 40 or min(angles) <= 5 or len(set(angles)) < 3:
            return None
    big = max(angles)
    stem = (
        f"The measures of the angles of a triangle are x°, (2x + {c})°, and (3x {MINUS} {d})°. What is the measure, in "
        "degrees, of the largest angle of the triangle?"
    )
    steps = [
        f"The angles add to 180°: x + (2x + {c}) + (3x {MINUS} {d}) = 6x + {c - d} = 180." if c > d else
        f"The angles add to 180°: x + (2x + {c}) + (3x {MINUS} {d}) = 6x {MINUS} {d - c} = 180.",
        f"So x = {x}, and the angles are {x}°, {2 * x + c}°, and {3 * x - d}°.",
        f"The largest is {big}°.",
    ]
    others = sorted(set(angles) - {big})
    wrong = [
        (x, "this is the value of x, not an angle"),
        (others[-1], "this is another angle, not the largest"),
        (others[0], "this is the smallest angle"),
        (60, "this divides 180° by 3, as if all three angles were equal"),
    ]
    return litem(fam, level, fmt, kind, stem, big, steps, wrong, {"kind": kind, "x": x, "c": c, "d": d})


VARIANTS["triangle_angles"] = {
    "easy": [("two", 1, 0.35)],
    "medium": [("could", 1, 0.0)],
    "hard": [("expr", 1, 0.4)],
}


# ----------------------------------------------------------------------------- L5. similar triangles: an angle or a side


def similar_parts(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "similar_parts", level, fmt)
    return retry(_sim_parts, rng, level, fmt, kind)


def _sim_parts(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'similar triangles, and then you have to find a certain angle or a certain side length'; and the
    coordinate pair: 'one has three vertices given as numbers; the other has the same vertices but you add a letter
    for the y of the second and the x of the third, the same positive constant. If one angle measures a letter, what
    is the measure of the other angle?' Easy: a side from a matching pair. Medium: an angle (A matches D, so angle
    F = 180 − A − E). Hard: triangle ABC with A(0, 0), B(0, b), C(c, 0) and triangle DEF with D(0, 0), E(0, bk),
    F(ck, 0): the same shape (k times), so angles match."""
    fam = "similar_parts"
    if kind == "side":
        k = rng.choice([2, 3, Fraction(3, 2), Fraction(5, 2)])
        ab, bc = 2 * rng.randint(2, 8), 2 * rng.randint(2, 8)
        if ab == bc:
            return None
        de, ef = ab * k, bc * k
        stem = (
            f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. "
            f"AB = {ab}, BC = {bc}, and DE = {num(de)}. What is the length of EF?"
        )
        steps = [f"The scale factor is DE ÷ AB = {num(de)} ÷ {ab} = {num(k)}.", f"EF = {bc} × {num(k)} = {num(ef)}."]
        wrong = [
            (bc / k, "this uses the scale factor the wrong way round"),
            (bc + de - ab, "this adds the difference DE − AB instead of multiplying"),
            (de, "this is the length of DE"),
            (bc * k * k, "this squares the scale factor"),
        ]
        fig = tri_pair_fig(float(k), {("side", "AB"): str(ab), ("side", "BC"): str(bc)}, {("side", "DE"): num(de), ("side", "EF"): "?"})
        return litem(fam, level, fmt, kind, stem, ef, steps, wrong, {"kind": kind, "ab": ab, "bc": bc, "de": de}, fig)
    if kind == "angle":
        a, e = rng.randint(30, 80), rng.randint(30, 80)
        f_ = 180 - a - e
        if f_ < 15 or len({a, e, f_}) < 3:
            return None
        stem = (
            f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. The "
            f"measure of angle A is {a}°, and the measure of angle E is {e}°. What is the measure, in degrees, of angle F?"
        )
        steps = [
            f"Matching angles of similar triangles are equal: angle D = angle A = {a}°.",
            f"In triangle DEF, angle F = 180 {MINUS} {a} {MINUS} {e} = {f_}°.",
        ]
        wrong = [
            (a, "this is angle D (it matches angle A)"),
            (e, "this is angle E"),
            (180 - e, "this leaves out angle D"),
            (a + e, "this adds the two given angles"),
        ]
        return litem(fam, level, fmt, kind, stem, f_, steps, wrong, {"kind": kind, "a": a, "e": e})
    b, c = rng.randint(2, 9), rng.randint(2, 9)
    if b == c:
        return None
    ask_e = rng.random() < 0.5
    stem = (
        f"In the xy-plane, triangle ABC has vertices A(0, 0), B(0, {b}), and C({c}, 0). Triangle DEF has vertices "
        f"D(0, 0), E(0, {b}k), and F({c}k, 0), where k is a positive constant. If the measure of angle ABC is t°, what "
        f"is the measure of angle {'DEF' if ask_e else 'DFE'}?"
    )
    key = "t°" if ask_e else f"(90 {MINUS} t)°"
    steps = [
        f"Every coordinate of DEF is k times the matching coordinate of ABC, so DEF is ABC scaled by k: the triangles "
        "are similar, and matching angles are equal.",
        "Angle A and angle D are right angles (the sides lie on the axes).",
        "Angle DEF matches angle ABC, so it is t°." if ask_e else
        f"Angle DEF matches angle ABC (t°), so angle DFE = 180 {MINUS} 90 {MINUS} t = (90 {MINUS} t)°.",
    ]
    wrong = [
        (f"(90 {MINUS} t)°" if ask_e else "t°", "this is the other acute angle" if ask_e else "this is angle DEF, "
         "which matches angle ABC"),
        ("(kt)°", "scaling a triangle changes its sides, not its angles"),
        (f"(180 {MINUS} t)°", "this leaves out the right angle"),
        (f"(90 + t)°", "this adds t to the right angle"),
    ]
    return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "b": b, "c": c, "ask_e": ask_e})


VARIANTS["similar_parts"] = {
    "easy": [("side", 1, 0.35)],
    "medium": [("angle", 1, 0.35)],
    "hard": [("coords", 1, 0.0)],
}


# ----------------------------------------------------------------------------- L6. congruent triangles: the unmentioned angle


def congruent_angle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "congruent_angle", level, fmt)
    return retry(_cong, rng, level, fmt, kind)


def _cong(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'two triangles that are congruent; it defines the right angles and which angle corresponds to
    which; it gives one angle, and you have to find the angle it doesn't even mention. Set it up and subtract.'
    Easy: a right angle and one acute angle. Medium: no right angle; one angle in each triangle. Hard: the
    correspondence is listed out of alphabetical order (triangle ABC is congruent to triangle FDE)."""
    fam = "congruent_angle"
    if kind == "right":
        p = rng.randint(20, 70)
        if p == 45:
            return None
        stem = (
            f"Triangles ABC and DEF are congruent, where A, B, and C correspond to D, E, and F, respectively. Angle B is "
            f"a right angle, and the measure of angle A is {p}°. What is the measure, in degrees, of angle F?"
        )
        ans = 90 - p
        steps = [f"Angle F matches angle C. In triangle ABC, C = 180 {MINUS} 90 {MINUS} {p} = {ans}°.", f"So angle F = {ans}°."]
        wrong = [(p, "this is angle D, which matches angle A"), (180 - p, "this leaves out the right angle"),
                 (90 + p, "this adds instead of subtracting"), (90, "this is angle E, the right angle")]
        return litem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "p": p})
    a, e = rng.randint(30, 80), rng.randint(30, 80)
    third = 180 - a - e
    if third < 15 or len({a, e, third}) < 3:
        return None
    if kind == "two":
        stem = (
            f"Triangles ABC and DEF are congruent, where A, B, and C correspond to D, E, and F, respectively. The "
            f"measure of angle A is {a}°, and the measure of angle E is {e}°. What is the measure, in degrees, of angle C?"
        )
        steps = [f"Angle B matches angle E, so B = {e}°.", f"Angle C = 180 {MINUS} {a} {MINUS} {e} = {third}°."]
    else:
        stem = (
            f"Triangle ABC is congruent to triangle FDE, where A, B, and C correspond to F, D, and E, respectively. The "
            f"measure of angle A is {a}°, and the measure of angle D is {e}°. What is the measure, in degrees, of angle E?"
        )
        steps = [
            "Follow the order: A matches F, B matches D, and C matches E.",
            f"So angle B = angle D = {e}°, and angle C = 180 {MINUS} {a} {MINUS} {e} = {third}°.",
            f"Angle E matches angle C: {third}°.",
        ]
    wrong = [(a, "this is the angle that matches angle A"), (e, "this is the given angle in the other triangle"),
             (180 - a, f"this subtracts only {a}"), (a + e, "this adds the two given angles")]
    return litem(fam, level, fmt, kind, stem, third, steps, wrong, {"kind": kind, "a": a, "e": e})


VARIANTS["congruent_angle"] = {
    "easy": [("right", 1, 0.35)],
    "medium": [("two", 1, 0.35)],
    "hard": [("shuffled", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L7. a right triangle with points on its sides


def right_points_fig(b: int, labels: dict[str, str]) -> str:
    """Right triangle ABC (right angle at C, B at the top), D on AB, E on AC, segment DE; labels keyed by angle
    name ('B', 'AED', 'ADE', 'CED', 'BDE')."""
    f = Fig()
    C = (0.0, 0.0)
    A = (240.0, 0.0)
    B = (0.0, -240.0 * math.tan(math.radians(90 - b)) if b > 30 else -170.0)
    B = (0.0, -min(200.0, max(110.0, 240.0 / math.tan(math.radians(b)))))
    t = 0.45
    D = (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
    E = (D[0] + 25, 0.0)
    cen = (80, -60)
    f.pt("A", *A, away=cen).pt("B", *B, away=cen).pt("C", *C, away=cen).pt("D", *D, away=(D[0] - 30, D[1] + 30))
    f.pt("E", *E, away=(E[0], E[1] - 30))
    f.seg("A", "B").seg("B", "C").seg("C", "A").seg("D", "E")
    f.right("C", "A", "B")
    where = {"B": ("B", "A", "C"), "AED": ("E", "A", "D"), "ADE": ("D", "A", "E"), "CED": ("E", "C", "D"),
             "BDE": ("D", "B", "E")}
    for name, text in labels.items():
        v, p, q = where[name]
        f.angle(v, p, q, text, r=24)
    return f.svg("A right triangle with points D and E on its sides")


def right_triangle_points(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "right_triangle_points", level, fmt)
    return retry(_rtp, rng, level, fmt, kind)


def _rtp(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a right triangle with a point on the hypotenuse and a point on one of the legs; it makes an angle
    with the first point; what's the other angle? Complementary and supplementary angles. A little complicated, but
    not crazy.' Triangle ABC has its right angle at C; D is on hypotenuse AB and E is on leg AC. Easy: angle B and
    angle AED -> angle ADE. Medium: angle B and angle CED (outside triangle ADE) -> angle ADE. Hard: angle B and
    angle CED -> angle BDE (the angle on the other side of D)."""
    fam = "right_triangle_points"
    b = rng.randint(30, 65)
    a = 90 - b
    if kind == "easy":
        aed = rng.randint(70, 130)
        ade = 180 - a - aed
        if ade < 15:
            return None
        fig = right_points_fig(b, {"B": f"{b}°", "AED": f"{aed}°", "ADE": "x°"})
        stem = "In right triangle ABC shown, point D lies on AB and point E lies on AC. What is the value of x?"
        steps = [f"Angle A = 90 {MINUS} {b} = {a}° (the two acute angles of a right triangle add to 90°).",
                 f"In triangle ADE: x = 180 {MINUS} {a} {MINUS} {aed} = {ade}."]
        wrong = [(180 - b - aed if 180 - b - aed > 0 else 0, f"this uses {b}° (angle B) as angle A"),
                 (180 - aed, "this leaves out angle A"), (a, "this is angle A"), (90 - ade if ade < 90 else 0, "this "
                 "subtracts from 90° instead of 180°")]
        return litem(fam, level, fmt, kind, stem, ade, steps, wrong, {"kind": kind, "b": b, "aed": aed}, fig)
    ced = rng.randint(50, 110)
    aed = 180 - ced
    ade = 180 - a - aed
    if ade < 15:
        return None
    if kind == "medium":
        fig = right_points_fig(b, {"B": f"{b}°", "CED": f"{ced}°", "ADE": "x°"})
        ans = ade
        steps = [f"Angle A = 90 {MINUS} {b} = {a}°.", f"Angle AED = 180 {MINUS} {ced} = {aed}° (along line AC).",
                 f"x = 180 {MINUS} {a} {MINUS} {aed} = {ade}."]
        wrong = [(180 - a - ced if 180 - a - ced > 0 else 0, f"this uses {ced}° inside triangle ADE without changing it"),
                 (ced - a, f"this subtracts angle A from {ced}°" ) if ced - a != ade else (ced, "this is angle CED"),
                 (a, "this is angle A"), (180 - b - aed if 180 - b - aed > 0 else 0, "this uses angle B as angle A"),
                 (ced, "this is angle CED")]
    else:
        fig = right_points_fig(b, {"B": f"{b}°", "CED": f"{ced}°", "BDE": "x°"})
        ans = 180 - ade
        steps = [f"Angle A = 90 {MINUS} {b} = {a}°, and angle AED = 180 {MINUS} {ced} = {aed}°.",
                 f"Angle ADE = 180 {MINUS} {a} {MINUS} {aed} = {ade}°.",
                 f"Angles ADE and BDE lie along AB: x = 180 {MINUS} {ade} = {ans}."]
        wrong = [(ade, "this is angle ADE; x is next to it along AB"), (ced, "this is angle CED"),
                 (180 - ced, "this is angle AED"), (90 + a if 90 + a != ans else 0, "this adds angle A to 90°"),
                 (ced + b if ced + b < 180 and ced + b != ans else 0, "this adds angle B to angle CED")]
    return litem(fam, level, fmt, kind, stem := "In right triangle ABC shown, point D lies on AB and point E lies on AC. What is the value of x?", ans, steps, wrong, {"kind": kind, "b": b, "ced": ced}, fig)


VARIANTS["right_triangle_points"] = {
    "easy": [("easy", 1, 0.35)],
    "medium": [("medium", 1, 0.35)],
    "hard": [("hard", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L8. a segment parallel to a side


def nested_fig(labels: dict, bowtie: bool = False, right: bool = False) -> str:
    """Triangle with a segment parallel to its base (A top; D on AB; E on AC; DE ∥ BC), or a bowtie (AE and BD
    cross at C; AB ∥ DE). labels maps a segment name ('AD', 'DB', 'DE', 'BC', ...) to text."""
    f = Fig()
    if bowtie:
        A, B, C = (0.0, 0.0), (120.0, 0.0), (90.0, 90.0)
        D, E = (C[0] + (C[0] - B[0]) * 1.5, C[1] + (C[1] - B[1]) * 1.5), (C[0] + (C[0] - A[0]) * 1.5, C[1] + (C[1] - A[1]) * 1.5)
        cen = C
        for n, p in (("A", A), ("B", B), ("C", C), ("D", D), ("E", E)):
            f.pt(n, *p, away=(cen[0] + 40, cen[1]) if n == "C" else cen)
        f.seg("A", "B").seg("D", "E").seg("A", "E").seg("B", "D")
        f.arrows("A", "B").arrows("D", "E")
    else:
        A = (0.0, 0.0)
        B, C = ((0.0, 220.0), (260.0, 220.0)) if right else ((-120.0, 220.0), (150.0, 220.0))
        t = 0.45
        D = (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
        E = (A[0] + (C[0] - A[0]) * t, A[1] + (C[1] - A[1]) * t)
        cen = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3)
        for n, p in (("A", A), ("B", B), ("C", C)):
            f.pt(n, *p, away=cen)
        f.pt("D", *D, away=(D[0] + 30 if not right else D[0] + 30, D[1])).pt("E", *E, away=(E[0] - 30, E[1]))
        f.seg("A", "B").seg("B", "C").seg("C", "A").seg("D", "E")
        f.arrows("D", "E").arrows("B", "C")
        if right:
            f.right("B", "A", "C")
    for name, text in labels.items():
        a, b = name[0], name[1]
        flip = name in ("DE", "BC", "AE", "EC", "CE", "AC") if not bowtie else name in ("CE", "DE", "AC")
        f.side(a, b, text, flip=flip)
    return f.svg("Triangles with parallel segments")


def parallel_triangles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "parallel_triangles", level, fmt)
    return retry(_par_tri, rng, level, fmt, kind)


def _par_tri(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'two triangles intersecting each other at a point, two diagonal lines and two lines connecting
    their endpoints; label the sides; they have an angle in common; use the fact that they're similar to figure out
    a side' (3 to 10), and 'TU parallel to VX; given lengths, the area of a triangle; make it complicated but not
    too tricky.' Easy: DE ∥ BC inside triangle ABC; AD, DB, and DE -> BC. Medium: the bowtie (AE and BD cross at C,
    AB ∥ DE): AC, CE, AB -> DE. Hard: right triangle ABC (right angle at B), DE ∥ BC; AD, DB, BC -> the area of
    triangle ADE."""
    fam = "parallel_triangles"
    if kind == "nested":
        ad, db = rng.randint(2, 9), rng.randint(2, 9)
        ab = ad + db
        de = ad * rng.randint(1, 3)
        bc = Fraction(de * ab, ad)
        if bc.denominator != 1 or ad == db:
            return None
        fig = nested_fig({"AD": str(ad), "DB": str(db), "DE": str(de), "BC": "x"})
        stem = "In the figure, DE is parallel to BC. What is the value of x?"
        steps = [
            "DE ∥ BC, so triangle ADE is similar to triangle ABC (they share angle A, and the angles at D and B "
            "are corresponding angles).",
            f"AB = {ad} + {db} = {ab}, so the scale factor from ADE to ABC is {ab}/{ad}.",
            f"x = {de} × {ab}/{ad} = {num(bc)}.",
        ]
        wrong = [
            (Fraction(de * db, ad), f"this uses DB ({db}) in place of the whole side AB"),
            (de + db, "this adds DB to DE"),
            (Fraction(de * ad, ab), "this uses the scale factor the wrong way round"),
            (de * 2, "this doubles DE"),
        ]
        return litem(fam, level, fmt, kind, stem, bc, steps, wrong, {"kind": kind, "ad": ad, "db": db, "de": de}, fig)
    if kind == "bowtie":
        ac, ce = rng.randint(2, 8), rng.randint(3, 12)
        if ac == ce:
            return None
        ab = ac * rng.randint(1, 3) + rng.choice([0, ac])
        de = Fraction(ab * ce, ac)
        if de.denominator != 1:
            return None
        fig = nested_fig({"AC": str(ac), "CE": str(ce), "AB": str(ab), "DE": "x"}, bowtie=True)
        stem = "In the figure, AE and BD intersect at point C, and AB is parallel to DE. What is the value of x?"
        steps = [
            "Angles ACB and ECD are vertical angles, and AB ∥ DE makes angle BAC equal to angle DEC (alternate "
            "interior angles), so triangles ABC and EDC are similar.",
            f"CE matches AC: the scale factor is {ce}/{ac}.",
            f"x = {ab} × {ce}/{ac} = {num(de)}.",
        ]
        wrong = [
            (Fraction(ab * ac, ce), "this uses the scale factor the wrong way round"),
            (ab + ce - ac, f"this adds the difference CE − AC to AB"),
            (ce, "this is the length of CE"),
            (ab * ce, f"this multiplies by {ce} but forgets to divide by {ac}"),
        ]
        return litem(fam, level, fmt, kind, stem, de, steps, wrong, {"kind": kind, "ac": ac, "ce": ce, "ab": ab}, fig)
    ad, db = rng.randint(2, 8), rng.randint(2, 8)
    ab = ad + db
    bc = ab * rng.randint(1, 3)
    de = Fraction(bc * ad, ab)
    area = de * ad / 2
    if de.denominator != 1 or area.denominator != 1:
        return None
    fig = nested_fig({"AD": str(ad), "DB": str(db), "BC": str(bc)}, right=True)
    stem = (
        "In the figure, angle ABC is a right angle and DE is parallel to BC. What is the area of triangle ADE?"
    )
    steps = [
        "DE ∥ BC, so triangle ADE is similar to triangle ABC, and angle ADE is also a right angle.",
        f"AB = {ad} + {db} = {ab}, so DE = {bc} × {ad}/{ab} = {num(de)}.",
        f"Area of ADE = ½ × AD × DE = ½ × {ad} × {num(de)} = {num(area)}.",
    ]
    wrong = [
        (Fraction(ab * bc, 2), "this is the area of triangle ABC"),
        (de * ad, "this forgets the ½"),
        (Fraction(ab * bc, 2) - area, "this is the area of the trapezoid DBCE, the part outside triangle ADE"),
        (Fraction(ad * bc, 2), "this uses BC as the height of the small triangle instead of DE"),
        (Fraction(db * de, 2), f"this uses DB ({db}) in place of AD"),
    ]
    return litem(fam, level, fmt, kind, stem, area, steps, wrong, {"kind": kind, "ad": ad, "db": db, "bc": bc}, fig)


VARIANTS["parallel_triangles"] = {
    "easy": [("nested", 1, 0.35)],
    "medium": [("bowtie", 1, 0.35)],
    "hard": [("area", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L9. I, II, III: which must be true?

ROMAN2 = ["I only", "II only", "I and II", "Neither I nor II"]
ROMAN3 = ["I only", "II only", "I and II only", "I, II, and III"]

# pairs of numbered angles (1-4 at the top crossing, 5-8 at the bottom; 1 upper right, 2 upper left, 3 lower left,
# 4 lower right) and whether "equal" or "add to 180°" proves ℓ ∥ m
NUMBER = {("top", "UR"): 1, ("top", "UL"): 2, ("top", "LL"): 3, ("top", "LR"): 4,
          ("bot", "UR"): 5, ("bot", "UL"): 6, ("bot", "LL"): 7, ("bot", "LR"): 8}
PROVES = [
    ((1, 5), "equal", True, "corresponding angles are equal"),
    ((3, 7), "equal", True, "corresponding angles are equal"),
    ((3, 5), "equal", True, "alternate interior angles are equal"),
    ((4, 6), "equal", True, "alternate interior angles are equal"),
    ((2, 8), "equal", True, "alternate exterior angles are equal"),
    ((3, 6), "add to 180°", True, "same-side interior angles add to 180°"),
    ((4, 5), "add to 180°", True, "same-side interior angles add to 180°"),
    ((1, 3), "equal", False, "angles 1 and 3 are vertical angles, which are always equal, whatever the lines do"),
    ((1, 2), "add to 180°", False, "angles 1 and 2 form a straight line, so they always add to 180°"),
    ((5, 6), "add to 180°", False, "angles 5 and 6 form a straight line, so they always add to 180°"),
    ((3, 6), "equal", False, "same-side interior angles must add to 180°; being equal doesn't show that"),
    ((1, 5), "add to 180°", False, "corresponding angles must be equal; adding to 180° doesn't show that"),
    ((2, 6), "add to 180°", False, "corresponding angles must be equal; adding to 180° doesn't show that"),
]


def numbered_fig(theta=65) -> str:
    return parallel_fig(theta, {k: str(v) for k, v in NUMBER.items()}, names=("ℓ", "m", "t"))


def must_be_true(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "must_be_true", level, "mcq")
    return retry(_must, rng, level, kind)


def _roman_key(truth: list[bool], three: bool) -> str | None:
    t = tuple(truth)
    table = {(True, False): "I only", (False, True): "II only", (True, True): "I and II", (False, False): "Neither I nor II"}
    if not three:
        return table[t]
    t3 = {(True, False, False): "I only", (False, True, False): "II only", (True, True, False): "I and II only",
          (True, True, True): "I, II, and III"}
    return t3.get(t)


def _must(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'a figure with a lot going on, then I and II, or I, II, and III: which of the following must be
    true, or which proves that these are parallel or perpendicular'; and 'lines intersecting, others parallel; this
    line is 2 times or 0.5 times this other line; based on this, which has to be true?' Medium: two statements about
    numbered angles; which would prove ℓ ∥ m. Hard: in triangle ABC, D on AB and E on AC with AD = k·AB and
    AE = k·AC; three statements (DE ∥ BC, DE = k·BC, the areas, ...); which must be true."""
    fam = "must_be_true"
    if kind == "parallel":
        pool = [p for p in PROVES if p[1] == "equal"] if level == "easy" else PROVES
        s1, s2 = rng.sample(pool, 2)
        if s1[0] == s2[0]:
            return None
        truth = [s1[2], s2[2]]
        key = _roman_key(truth, False)

        def say(s):
            (p, q), rel, _, _ = s
            return f"Angle {p} and angle {q} {'are equal' if rel == 'equal' else 'add to 180°'}."

        stem = (
            "In the figure, lines ℓ and m are cut by line t. Which of the following, if true, would prove that line ℓ is "
            f"parallel to line m? I. {say(s1)} II. {say(s2)}"
        )
        steps = [f"I: {'proves it' if s1[2] else 'does not prove it'}: {s1[3]}.",
                 f"II: {'proves it' if s2[2] else 'does not prove it'}: {s2[3]}."]
        wrong = [(r, f"{'I' if r.startswith('I ') or r.startswith('I and') else 'II'} does not match the reasons above"
                  if r != "Neither I nor II" else "at least one statement proves it") for r in ROMAN2 if r != key]
        wrong = [(r, _roman_why(r, truth, "doesn't prove that ℓ ∥ m", "also proves it")) for r in ROMAN2 if r != key]
        fig = parallel_fig(rng.randint(55, 125), {k: str(v) for k, v in NUMBER.items()}, marked=False)
        return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "truth": truth}, fig, fixed=ROMAN2)
    # ratios
    target = rng.choice([(True, False, False), (False, True, False), (True, True, False), (True, True, True)])
    k = rng.choice([Fraction(1, 2), Fraction(1, 3), Fraction(2, 3), Fraction(1, 4), Fraction(3, 4)])
    ks = num(k)
    true_pool = [
        "DE is parallel to BC.",
        f"DE = {ks} × BC.",
        f"The area of triangle ADE is {num(k * k)} of the area of triangle ABC.",
        "Angle ADE has the same measure as angle ABC.",
        f"DB = {num(1 - k)} × AB.",
    ]
    false_pool = [
        f"The area of triangle ADE is {ks} of the area of triangle ABC.",
        f"DE = {num(1 - k)} × BC." if k != Fraction(1, 2) else "DE = BC.",
        f"DB = {ks} × AB." if k != Fraction(1, 2) else "DB = 2 × AB.",
        "Angle ADE has the same measure as angle ACB.",
        f"The perimeter of triangle ADE is {num(k * k)} of the perimeter of triangle ABC.",
    ]
    ts, fs = rng.sample(true_pool, 3), rng.sample(false_pool, 3)
    stmts = [ts[i] if target[i] else fs[i] for i in range(3)]
    key = _roman_key(list(target), True)
    stem = (
        f"In triangle ABC, point D lies on AB and point E lies on AC, where AD = {ks} × AB and AE = {ks} × AC. Which "
        f"of the following must be true? I. {stmts[0]} II. {stmts[1]} III. {stmts[2]}"
    )
    steps = [
        f"AD/AB = AE/AC = {ks}, and triangles ADE and ABC share angle A, so they are similar (side-angle-side) with "
        f"scale factor {ks}.",
        f"So DE ∥ BC, DE = {ks} × BC, matching angles are equal (ADE with ABC), perimeters scale by {ks}, and areas by "
        f"({ks})² = {num(k * k)}; DB = AB − AD = {num(1 - k)} × AB.",
    ] + [f"{n}: {'true' if target[i] else 'not necessarily true'}." for i, n in enumerate(["I", "II", "III"])]
    wrong = [(r, _roman_why(r, list(target))) for r in ROMAN3 if r != key]
    return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "truth": list(target), "k": k}, fixed=ROMAN3)


def _roman_why(choice: str, truth: list[bool], bad: str = "", good: str = "") -> str:
    names = ["I", "II", "III"]
    picked = {"I only": [0], "II only": [1], "I and II": [0, 1], "I and II only": [0, 1], "Neither I nor II": [],
              "I, II, and III": [0, 1, 2]}[choice]
    bad_in = [names[i] for i in picked if not truth[i]]
    missing = [names[i] for i in range(len(truth)) if truth[i] and i not in picked]
    if bad_in:
        if bad:
            return f"{' and '.join(bad_in)} {bad}"
        return f"{' and '.join(bad_in)} {'is' if len(bad_in) == 1 else 'are'} not necessarily true"
    if good:
        return f"this leaves out {' and '.join(missing)}, which {good}"
    return f"this leaves out {' and '.join(missing)}, which {'is' if len(missing) == 1 else 'are'} also true"


VARIANTS["must_be_true"] = {
    "easy": [("parallel", 1, 0.0)],
    "medium": [("parallel", 1, 0.0)],
    "hard": [("ratios", 1, 0.0)],
}


# ----------------------------------------------------------------------------- L10. a triangle inside a triangle


def inner_fig(labels: dict[str, str]) -> str:
    """Triangle ABC with D on BC and segment AD; labels keyed 'B', 'C', 'BAD', 'DAC', 'ADB', 'ADC', 'BAC'."""
    f = Fig()
    A, B, C = (110.0, 0.0), (0.0, 170.0), (300.0, 170.0)
    D = (170.0, 170.0)
    cen = (140, 110)
    f.pt("A", *A, away=cen).pt("B", *B, away=cen).pt("C", *C, away=cen).pt("D", *D, away=(D[0], D[1] - 40))
    f.seg("A", "B").seg("B", "C").seg("C", "A").seg("A", "D")
    where = {"B": ("B", "A", "C"), "C": ("C", "A", "B"), "BAD": ("A", "B", "D"), "DAC": ("A", "D", "C"),
             "ADB": ("D", "A", "B"), "ADC": ("D", "A", "C")}
    for name, text in labels.items():
        v, p, q = where[name]
        f.angle(v, p, q, text, r=30 if len(v) == 1 and name in ("B", "C") else 26)
    return f.svg("Triangle ABC with segment AD")


def inner_triangle_angle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "inner_triangle_angle", level, fmt)
    return retry(_inner, rng, level, fmt, kind)


def _inner(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a smaller triangle within the bigger triangle; it gives an angle in the smaller triangle and an
    angle in the bigger triangle, and we're supposed to figure out an angle on the bigger triangle.' Triangle ABC
    with D on BC. Easy: angle B and angle BAD -> angle ADC (the outside angle of triangle ABD). Medium: angle ADB and
    angle C -> angle DAC. Hard: angle B, angle ADC, and angle DAC -> angle BAC."""
    fam = "inner_triangle_angle"
    b, bad = rng.randint(35, 70), rng.randint(20, 50)
    adb = 180 - b - bad
    adc = 180 - adb
    c = rng.randint(25, 70)
    dac = 180 - adc - c
    if dac < 12 or adb < 30 or adc < 30:
        return None
    if kind == "exterior":
        fig = inner_fig({"B": f"{b}°", "BAD": f"{bad}°", "ADC": "x°"})
        ans = adc
        steps = [f"In triangle ABD, angle ADB = 180 {MINUS} {b} {MINUS} {bad} = {adb}°.",
                 f"Angles ADB and ADC lie along BC: x = 180 {MINUS} {adb} = {adc}. (Shortcut: an outside angle equals "
                 f"the sum of the two far inside angles, {b} + {bad}.)"]
        wrong = [(adb, "this is angle ADB, the angle next to x"), (180 - b, f"this leaves out the {bad}° angle"),
                 (abs(b - bad), "this subtracts the given angles"), (90 + bad if 90 + bad != adc else 0, "this "
                 "treats angle ADB as a right angle")]
        return litem(fam, level, fmt, kind, stem := "In triangle ABC, point D lies on BC. What is the value of x?", ans, steps, wrong, {"kind": kind, "b": b, "bad": bad}, fig)
    if kind == "inside":
        fig = inner_fig({"ADB": f"{adb}°", "C": f"{c}°", "DAC": "x°"})
        ans = dac
        steps = [f"Angle ADC = 180 {MINUS} {adb} = {adc}° (along BC).", f"In triangle ADC: x = 180 {MINUS} {adc} {MINUS} {c} = {dac}."]
        wrong = [(180 - adb - c if 180 - adb - c != dac else 0, f"this uses {adb}° inside triangle ADC"),
                 (adc, "this is angle ADC"), (180 - c, "this leaves out angle ADC"), (adb - c if adb - c != dac else 0, f"this subtracts {c} from {adb}"),
                 (adb + c - 90 if 0 < adb + c - 90 != dac else 0, "this treats the angles as adding to 90°")]
        return litem(fam, level, fmt, kind, "In triangle ABC, point D lies on BC. What is the value of x?", ans, steps, wrong, {"kind": kind, "adb": adb, "c": c}, fig)
    fig = inner_fig({"B": f"{b}°", "ADC": f"{adc}°", "DAC": f"{dac}°"})
    ans = bad + dac
    stem = "In triangle ABC, point D lies on BC. What is the measure, in degrees, of angle BAC?"
    steps = [f"Angle ADB = 180 {MINUS} {adc} = {adb}°.", f"In triangle ABD, angle BAD = 180 {MINUS} {b} {MINUS} {adb} = {bad}°.",
             f"Angle BAC = angle BAD + angle DAC = {bad} + {dac} = {ans}°."]
    wrong = [(bad, "this is angle BAD only"), (dac, "this is angle DAC only"), (180 - b - dac, "this subtracts the wrong angles"),
             (adc - b if adc - b != ans else 0, f"this subtracts angle B from angle ADC"), (180 - adc + dac, "this uses angle ADB in place of angle BAD")]
    wrong = [w for w in wrong if w[0] != ans]
    return litem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "b": b, "adc": adc, "dac": dac}, fig)


VARIANTS["inner_triangle_angle"] = {
    "easy": [("exterior", 1, 0.35)],
    "medium": [("inside", 1, 0.35)],
    "hard": [("whole", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L11. a pentagon with parallel sides


def pentagon_angles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "pentagon_angles", level, fmt)
    return retry(_pent, rng, level, fmt, kind)


def _pent(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'in a convex pentagon FGHIJ, FG is parallel to HI; they give the measure of one of the angles and
    another; find another angle.' Easy: four angles of a pentagon -> the fifth (the angles add to 540°). Medium:
    FG ∥ HI and angle G -> angle H (same-side interior angles add to 180°). Hard: FG ∥ HI, angles F and J -> angle I
    (G + H = 180, so F + I + J = 360)."""
    fam = "pentagon_angles"
    if kind == "sum":
        angs = [rng.randint(85, 130) for _ in range(4)]
        last = 540 - sum(angs)
        if not 70 <= last <= 150:
            return None
        stem = (
            f"In convex pentagon FGHIJ, the measures of angles F, G, H, and I are {angs[0]}°, {angs[1]}°, {angs[2]}°, "
            "and " + f"{angs[3]}°. What is the measure, in degrees, of angle J?"
        )
        steps = ["The angles of a pentagon add to (5 − 2) × 180 = 540°.", f"J = 540 {MINUS} {sum(angs)} = {last}."]
        wrong = [(360 - sum(angs) + 180 if False else 720 - sum(angs), "this uses 720° (a hexagon) for the angle sum"),
                 (sum(angs) - 360, "this uses 360° for the angle sum and subtracts the wrong way"),
                 (Fraction(540, 5), "this is 540 ÷ 5, the angle of a regular pentagon"),
                 (900 - sum(angs) - 180 if 0 < 900 - sum(angs) - 180 != last else 0, "this uses the wrong angle sum")]
        return litem(fam, level, fmt, kind, stem, last, steps, wrong, {"kind": kind, "angs": angs})
    if kind == "pair":
        g = rng.randint(60, 140)
        if g == 90:
            return None
        stem = (
            f"In convex pentagon FGHIJ, side FG is parallel to side HI. The measure of angle G is {g}°. What is the "
            "measure, in degrees, of angle H?"
        )
        ans = 180 - g
        steps = ["Side GH crosses the parallel sides FG and HI, so angles G and H are same-side interior angles.",
                 f"They add to 180°: H = 180 {MINUS} {g} = {ans}."]
        wrong = [(g, "this treats angles G and H as equal"), (540 - g if 540 - g < 180 else 360 - g, "this subtracts from the wrong total"),
                 (Fraction(540, 5), "this is the angle of a regular pentagon"), (90 - g if g < 90 else g - 90, "this treats the angles as adding to 90°")]
        return litem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "g": g})
    f_, j = rng.randint(95, 140), rng.randint(90, 140)
    i_ = 360 - f_ - j
    if not 60 <= i_ <= 150:
        return None
    stem = (
        f"In convex pentagon FGHIJ, side FG is parallel to side HI. The measure of angle F is {f_}°, and the measure "
        f"of angle J is {j}°. What is the measure, in degrees, of angle I?"
    )
    steps = ["The angles of a pentagon add to 540°.",
             "FG ∥ HI, so angles G and H are same-side interior angles: G + H = 180°.",
             f"So F + I + J = 540 {MINUS} 180 = 360: I = 360 {MINUS} {f_} {MINUS} {j} = {i_}."]
    wrong = [(540 - f_ - j, "this forgets that G and H take up 180° together"),
             (180 - (f_ + j - 180) if 0 < 180 - (f_ + j - 180) != i_ else 0, "this subtracts in the wrong order"),
             (Fraction(540, 5), "this is the angle of a regular pentagon"),
             (Fraction(540 - f_ - j, 3), "this splits what's left evenly among G, H, and I")]
    return litem(fam, level, fmt, kind, stem, i_, steps, wrong, {"kind": kind, "f": f_, "j": j})


VARIANTS["pentagon_angles"] = {
    "easy": [("sum", 1, 0.35)],
    "medium": [("pair", 1, 0.35)],
    "hard": [("parallel", 1, 0.4)],
}


# ----------------------------------------------------------------------------- L12. a square cut into triangles


def square_fig(labels: dict[str, str]) -> str:
    """Square ABCD (A top left, B top right, C bottom right, D bottom left), E on CD, segments AE and BE; labels keyed
    'DAE', 'BAE', 'CBE', 'ABE', 'AED', 'BEC', 'AEB'."""
    f = Fig()
    A, B, C, D = (0.0, 0.0), (220.0, 0.0), (220.0, 220.0), (0.0, 220.0)
    E = (90.0, 220.0)
    cen = (110, 110)
    f.pt("A", *A, away=cen).pt("B", *B, away=cen).pt("C", *C, away=cen).pt("D", *D, away=cen).pt("E", *E, away=(E[0], E[1] - 40))
    f.seg("A", "B").seg("B", "C").seg("C", "D").seg("D", "A").seg("A", "E").seg("B", "E")
    f.right("D", "A", "C").right("C", "B", "D")
    where = {"DAE": ("A", "D", "E"), "BAE": ("A", "B", "E"), "CBE": ("B", "C", "E"), "ABE": ("B", "A", "E"),
             "AED": ("E", "A", "D"), "BEC": ("E", "B", "C"), "AEB": ("E", "A", "B")}
    for name, text in labels.items():
        v, p, q = where[name]
        f.angle(v, p, q, text, r=34)
    return f.svg("Square ABCD with point E on side CD")


def square_triangles(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "square_triangles", level, fmt)
    return retry(_square, rng, level, fmt, kind)


def _square(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a square made up of triangles, not drawn to scale; they give some of the angles and you figure out
    another, using complementary angles in the corners, because the triangle cuts it; then add them together.'
    Square ABCD with E on side CD. Easy: angle DAE -> angle AED. Medium: angles DAE and CBE -> angle AEB. Hard: angle
    BAE (not DAE) and angle CBE -> angle AEB."""
    fam = "square_triangles"
    p, q = rng.randint(20, 60), rng.randint(20, 60)
    aed, bec = 90 - p, 90 - q
    aeb = p + q
    if 84 <= aeb <= 96 and kind != "corner":
        return None
    stem = "In the figure, ABCD is a square and point E lies on side CD. What is the value of x?"
    if kind == "corner":
        fig = square_fig({"DAE": f"{p}°", "AED": "x°"})
        steps = ["Angle D is a right angle, so the other two angles of triangle ADE add to 90°.", f"x = 90 {MINUS} {p} = {aed}."]
        wrong = [(180 - p, "this subtracts from 180° and forgets the right angle"), (p, "this is angle DAE"),
                 (90 + p, "this adds instead of subtracting"), (Fraction(180 - p, 2), "this splits the angles evenly"),
                 (Fraction(90 - p, 2), "this halves the correct angle"), (90 - 2 * p if 90 - 2 * p > 0 else 0,
                 "this subtracts the given angle twice")]
        return litem(fam, level, fmt, kind, stem, aed, steps, wrong, {"kind": kind, "p": p}, fig)
    if kind == "middle":
        fig = square_fig({"DAE": f"{p}°", "CBE": f"{q}°", "AEB": "x°"})
        steps = [f"Triangle ADE: angle AED = 90 {MINUS} {p} = {aed}°.", f"Triangle BCE: angle BEC = 90 {MINUS} {q} = {bec}°.",
                 f"The three angles at E lie along CD: x = 180 {MINUS} {aed} {MINUS} {bec} = {aeb}."]
        wrong = [(180 - p - q, "this subtracts the given angles from 180° directly"), (aed, "this is angle AED"),
                 (bec, "this is angle BEC"), (180 - aed, "this forgets angle BEC"), (180 - bec, "this forgets angle AED"),
                 (90, "this assumes angle AEB is a right angle")]
        wrong = [w for w in wrong if w[0] != aeb]
        return litem(fam, level, fmt, kind, stem, aeb, steps, wrong, {"kind": kind, "p": p, "q": q}, fig)
    bae = 90 - p
    fig = square_fig({"BAE": f"{bae}°", "CBE": f"{q}°", "AEB": "x°"})
    steps = [f"Angle A is 90°, so angle DAE = 90 {MINUS} {bae} = {p}°, and angle AED = 90 {MINUS} {p} = {aed}°.",
             f"Angle BEC = 90 {MINUS} {q} = {bec}°.", f"x = 180 {MINUS} {aed} {MINUS} {bec} = {aeb}."]
    wrong = [(180 - bae - q, "this subtracts the given angles from 180°, as if they were in triangle AEB"),
             (aed + bec, "this adds angles AED and BEC"), (bae + q, "this adds the given angles"),
             (180 - aed, "this forgets angle BEC"), (180 - bec, "this forgets angle AED"), (aed, "this is angle AED"),
             (90, "this assumes angle AEB is a right angle")]
    wrong = [w for w in wrong if w[0] != aeb]
    return litem(fam, level, fmt, kind, stem, aeb, steps, wrong, {"kind": kind, "p": p, "q": q}, fig)


VARIANTS["square_triangles"] = {
    "easy": [("corner", 1, 0.35)],
    "medium": [("middle", 1, 0.35)],
    "hard": [("indirect", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L13. a dilated triangle keeps its angles


def dilation_angle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "dilation_angle", level, fmt)
    return retry(_dilate, rng, level, fmt, kind)


def _dilate(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a triangle was dilated, made bigger or smaller by a certain amount; they give an angle and some
    other info, and ask for the angle in the dilated version. It's the same, because scaling a triangle keeps the
    angles.' Easy: the same angle after the dilation. Medium: two angles of the original -> the third angle of the
    image. Hard: an angle written with x in each triangle; solve, then find another angle."""
    fam = "dilation_angle"
    k = rng.choice([2, 3, 4, 5, Fraction(1, 2), Fraction(1, 3)])
    ks = num(k)
    side = rng.randint(3, 12) * (k.denominator if isinstance(k, Fraction) else 1)
    if kind == "same":
        b = rng.randint(25, 110)
        stem = (
            f"Triangle ABC is dilated by a scale factor of {ks} to form triangle A′B′C′, where A, B, and C correspond to "
            f"A′, B′, and C′, respectively. In triangle ABC, AB = {num(side)} and the measure of angle B is {b}°. What "
            "is the measure, in degrees, of angle B′?"
        )
        steps = ["A dilation changes the side lengths by the scale factor but keeps every angle the same.", f"Angle B′ = angle B = {b}°."]
        wrong = [(b * k, f"this multiplies the angle by the scale factor ({ks}); angles don't change"),
                 (b / k, "this divides the angle by the scale factor"), (180 - b, "this is 180° minus the angle"),
                 (side * k, "this is the length of A′B′, not an angle"), (b + (k - 1) * 10 if False else 90 - b if b < 90 else 0,
                 "this subtracts from 90°")]
        return litem(fam, level, fmt, kind, stem, b, steps, wrong, {"kind": kind, "b": b, "k": k})
    if kind == "third":
        a, b = rng.randint(30, 80), rng.randint(30, 80)
        c = 180 - a - b
        if c < 15 or len({a, b, c}) < 3:
            return None
        stem = (
            f"Triangle PQR is dilated by a scale factor of {ks} to form triangle STU, where P, Q, and R correspond to "
            f"S, T, and U, respectively. The measure of angle P is {a}°, and the measure of angle Q is {b}°. What is "
            "the measure, in degrees, of angle U?"
        )
        steps = [f"Angle U matches angle R, and a dilation keeps angles the same.", f"Angle R = 180 {MINUS} {a} {MINUS} {b} = {c}°, so angle U = {c}°."]
        wrong = [(c * k, f"this multiplies the angle by the scale factor ({ks})"), (c / k, "this divides the angle by the scale factor"),
                 (a + b, "this adds the two given angles"), (a, "this is angle S, which matches angle P"), (b, "this is angle T")]
        return litem(fam, level, fmt, kind, stem, c, steps, wrong, {"kind": kind, "a": a, "b": b, "k": k})
    x = rng.randint(10, 30)
    p, q = rng.choice([(2, 3), (2, 4), (3, 4), (3, 5)])
    c1 = rng.randint(5, 30)
    ang = p * x + c1
    c2 = ang - q * x
    if not 30 <= ang <= 100 or c2 == 0 or abs(c2) > 60:
        return None
    other = rng.randint(30, 150 - ang)
    ask = 180 - ang - other
    if ask < 15 or len({ang, other, ask}) < 3:
        return None
    e2 = f"({q}x + {c2})°" if c2 > 0 else f"({q}x {MINUS} {-c2})°"
    stem = (
        f"Triangle ABC is dilated by a scale factor of {ks} to form triangle DEF, where A, B, and C correspond to D, E, "
        f"and F, respectively. The measure of angle A is ({p}x + {c1})°, the measure of angle D is {e2}, and the "
        f"measure of angle E is {other}°. What is the measure, in degrees, of angle C?"
    )
    steps = [
        f"A dilation keeps angles, so angle A = angle D: {p}x + {c1} = {e2[1:-2]}, and x = {x}.",
        f"Angle A = {p} × {x} + {c1} = {ang}°, and angle B = angle E = {other}°.",
        f"Angle C = 180 {MINUS} {ang} {MINUS} {other} = {ask}°.",
    ]
    wrong = [(x, "this is the value of x"), (ang, "this is angle A"), (180 - other - x if 180 - other - x != ask else 0, "this subtracts x instead of angle A"),
             (other, "this is angle B (it matches angle E)"), (ask * k if ask * k < 180 else ask / k, "this scales the angle by the scale factor")]
    return litem(fam, level, fmt, kind, stem, ask, steps, wrong, {"kind": kind, "x": x, "p": p, "c1": c1, "q": q, "c2": c2, "other": other})


VARIANTS["dilation_angle"] = {
    "easy": [("same", 1, 0.35)],
    "medium": [("third", 1, 0.35)],
    "hard": [("solve", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L14. Pythagorean theorem, then an area


def leg_fig(labels: dict[str, str]) -> str:
    """Right triangle ABC (right angle at C, A at the top), D on CB, segment AD; labels keyed 'AD', 'CD', 'DB',
    'AC', 'CB'."""
    f = Fig()
    C, A, B = (0.0, 0.0), (0.0, -170.0), (300.0, 0.0)
    D = (110.0, 0.0)
    cen = (100, -60)
    f.pt("A", *A, away=cen).pt("B", *B, away=cen).pt("C", *C, away=cen).pt("D", *D, away=(D[0], D[1] - 40))
    f.seg("A", "B").seg("B", "C").seg("C", "A").seg("A", "D").right("C", "A", "B")
    flips = {"AD": False, "CD": True, "DB": True, "AC": False, "CB": True}
    for name, text in labels.items():
        f.side(name[0], name[1], text, flip=flips[name])
    return f.svg("Right triangle ABC with point D on side CB")


TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (12, 16, 20), (7, 24, 25), (20, 21, 29)]


def inner_pythagorean_area(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "inner_pythagorean_area", level, fmt)
    return retry(_inner_pyth, rng, level, fmt, kind)


def _inner_pyth(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a smaller triangle within a bigger triangle; they give you info so you can use the Pythagorean
    theorem to figure out the missing side, and then use it to find the area of the bigger triangle (or the
    smaller, either one).' Right triangle ABC (right angle at C) with D on CB and segment AD; AD and CD give AC.
    Easy: the area of the small right triangle ACD. Medium: DB is given too -> the area of ABC. Hard: the area of
    triangle ABD (its height AC is outside it)."""
    fam = "inner_pythagorean_area"
    a, b, c = rng.choice(TRIPLES)
    cd, ac = (a, b) if rng.random() < 0.5 else (b, a)
    ad = c
    db = rng.randint(3, 16)
    cb = cd + db
    if kind == "small":
        area = Fraction(ac * cd, 2)
        fig = leg_fig({"AD": str(ad), "CD": str(cd)})
        stem = "In the figure, angle ACB is a right angle and point D lies on CB. What is the area of triangle ACD?"
        steps = [f"Triangle ACD is a right triangle with hypotenuse AD: AC² + {cd}² = {ad}².",
                 f"AC² = {ad * ad} {MINUS} {cd * cd} = {ac * ac}, so AC = {ac}.", f"Area of ACD = ½ × {ac} × {cd} = {num(area)}."]
        wrong = [(ac * cd, "this forgets the ½"), (Fraction(ad * cd, 2), "this uses AD (the hypotenuse) as the height"),
                 (ac * ac, "this is AC², not an area"), (Fraction(ad * ac, 2), "this uses the hypotenuse as the base")]
        return litem(fam, level, fmt, kind, stem, area, steps, wrong, {"kind": kind, "ad": ad, "cd": cd}, fig)
    if kind == "big":
        area = Fraction(ac * cb, 2)
        fig = leg_fig({"AD": str(ad), "CD": str(cd), "DB": str(db)})
        stem = "In the figure, angle ACB is a right angle and point D lies on CB. What is the area of triangle ABC?"
        steps = [f"Right triangle ACD: AC² = {ad}² {MINUS} {cd}² = {ac * ac}, so AC = {ac}.",
                 f"CB = {cd} + {db} = {cb}.", f"Area of ABC = ½ × AC × CB = ½ × {ac} × {cb} = {num(area)}."]
        wrong = [(Fraction(ac * cd, 2), "this is the area of triangle ACD only"), (ac * cb, "this forgets the ½"),
                 (Fraction(ac * db, 2), "this is the area of triangle ABD only"), (Fraction(ad * cb, 2), "this uses AD as the height instead of AC"),
                 (Fraction(ac * (cb + ad), 2) if False else Fraction(cd * cb, 2), "this uses CD as the height")]
        return litem(fam, level, fmt, kind, stem, area, steps, wrong, {"kind": kind, "ad": ad, "cd": cd, "db": db}, fig)
    area = Fraction(ac * db, 2)
    fig = leg_fig({"AD": str(ad), "CD": str(cd), "DB": str(db)})
    stem = "In the figure, angle ACB is a right angle and point D lies on CB. What is the area of triangle ABD?"
    steps = [f"Right triangle ACD: AC² = {ad}² {MINUS} {cd}² = {ac * ac}, so AC = {ac}.",
             "Triangle ABD has base DB, and its height is AC (the distance from A to line CB, measured outside the triangle).",
             f"Area of ABD = ½ × {db} × {ac} = {num(area)}. (Or: area of ABC {MINUS} area of ACD.)"]
    wrong = [(Fraction(ad * db, 2), "this uses AD as the height; AD is not perpendicular to DB"),
             (Fraction(ac * cb, 2), "this is the area of the whole triangle ABC"), (ac * db, "this forgets the ½"),
             (Fraction(ac * cd, 2), "this is the area of triangle ACD")]
    return litem(fam, level, fmt, kind, stem, area, steps, wrong, {"kind": kind, "ad": ad, "cd": cd, "db": db}, fig)


VARIANTS["inner_pythagorean_area"] = {
    "easy": [("small", 1, 0.35)],
    "medium": [("big", 1, 0.35)],
    "hard": [("outside", 1, 0.35)],
}


# ----------------------------------------------------------------------------- L15. which statement proves it?

# valid conditions for ℓ ∥ m that use "add to 180°" (Sebastian: 'it's looking for some kind of supplementary angle rule')
SUPP_OK = [((3, 6), "same-side interior angles"), ((4, 5), "same-side interior angles"),
           ((2, 7), "same-side exterior angles"), ((1, 8), "same-side exterior angles")]
SUPP_BAD = [
    ("Angle 1 and angle 2 add to 180°.", "angles 1 and 2 form a straight line, so they always add to 180°"),
    ("Angle 5 and angle 8 add to 180°.", "angles 5 and 8 form a straight line, so they always add to 180°"),
    ("Angle 3 and angle 6 are equal.", "same-side interior angles have to add to 180°; being equal doesn't show that"),
    ("Angle 1 and angle 3 are equal.", "vertical angles are always equal"),
    ("Angle 1 and angle 5 add to 180°.", "corresponding angles have to be equal, not add to 180°"),
    ("Angle 2 and angle 4 are equal.", "vertical angles are always equal"),
]
# with ℓ ∥ m given: what proves t ⟂ m? Anything that forces a 90° angle.
PERP_OK = [
    ("Angle 1 and angle 2 are equal.", "angles 1 and 2 form a straight line, so if they are equal each is 90°"),
    ("Angle 5 and angle 6 are equal.", "angles 5 and 6 form a straight line, so if they are equal each is 90°"),
    ("Angle 2 and angle 5 are equal.", "angle 2 matches angle 6, which forms a straight line with angle 5; if 2 = 5, "
     "then 5 and 6 are equal, so each is 90°"),
    ("Angle 3 and angle 6 are equal.", "same-side interior angles add to 180° (ℓ ∥ m); if they are also equal, each is 90°"),
]
PERP_BAD = [
    ("Angle 1 and angle 3 are equal.", "vertical angles are always equal"),
    ("Angle 1 and angle 5 are equal.", "ℓ ∥ m already makes corresponding angles equal"),
    ("Angle 3 and angle 6 add to 180°.", "ℓ ∥ m already makes same-side interior angles add to 180°"),
    ("Angle 4 and angle 6 are equal.", "ℓ ∥ m already makes alternate interior angles equal"),
    ("Angle 2 and angle 8 are equal.", "ℓ ∥ m already makes alternate exterior angles equal"),
]


def proof_statement(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "proof_statement", level, "mcq")
    return retry(_proof, rng, level, kind)


def _proof(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'which statement is sufficient to prove that the triangle is equilateral? Which piece of
    information proves that these lines are parallel or perpendicular? It's looking for some kind of supplementary
    angle rule.' Easy: equilateral (an isosceles triangle with a 60° angle, or two 60° angles). Medium: which proves
    ℓ ∥ m, where the answer is a supplementary-angle rule and the traps are pairs that always add to 180°. Hard: ℓ ∥ m
    is given; which proves t ⟂ m (the traps are all true for any parallel lines)."""
    fam = "proof_statement"
    if kind == "equilateral":
        if rng.random() < 0.5:
            stem = "In triangle ABC, AB = AC. Which of the following is sufficient to prove that triangle ABC is equilateral?"
            key = "The measure of angle A is 60°."
            wrong = [
                ("The measure of angle B is equal to the measure of angle C.", "AB = AC already makes angles B and C equal"),
                ("The measure of angle A is 90°.", "then the triangle is a right triangle, not equilateral"),
                ("Angle A is acute.", "an acute angle A can be any size under 90°, so the sides need not be equal"),
                ("AB is longer than BC.", "then the sides are not all equal"),
            ]
            steps = ["AB = AC, so angles B and C are equal.", "If angle A is 60°, then B + C = 120°, so B = C = 60°.",
                     "All three angles are 60°, so all three sides are equal: the triangle is equilateral."]
        else:
            stem = "Which of the following is sufficient to prove that triangle PQR is equilateral?"
            key = "Two of its angles each measure 60°."
            wrong = [
                ("One of its angles measures 60°.", "the other two angles could be, say, 50° and 70°"),
                ("Two of its sides are equal.", "that makes it isosceles, not necessarily equilateral"),
                ("All three of its angles are acute.", "many acute triangles have unequal sides"),
                ("Its angles add to 180°.", "every triangle's angles add to 180°"),
            ]
            steps = ["If two angles are 60°, the third is 180 − 60 − 60 = 60°.", "Equal angles face equal sides, so all three sides are equal."]
        return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind})
    fig = parallel_fig(rng.randint(55, 125), {k: str(v) for k, v in NUMBER.items()}, marked=kind != "parallel")
    if kind == "parallel":
        (p, q), name = rng.choice(SUPP_OK)
        key = f"Angle {p} and angle {q} add to 180°."
        stem = "In the figure, lines ℓ and m are cut by line t. Which of the following is sufficient to prove that line ℓ is parallel to line m?"
        wrong = [(t, w) for t, w in rng.sample(SUPP_BAD, 4)]
        steps = [f"Angles {p} and {q} are {name}.", f"If {name} add to 180°, the lines are parallel."]
        return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind}, figure=fig)
    key, why = rng.choice(PERP_OK)
    stem = (
        "In the figure, line ℓ is parallel to line m, and both are cut by line t. Which of the following is sufficient "
        "to prove that line t is perpendicular to line m?"
    )
    wrong = rng.sample(PERP_BAD, 4)
    steps = ["Line t is perpendicular to m exactly when the angles where t crosses m are 90°.",
             f"{key[:-1]}: {why}.", "Every other choice is true for any line t crossing two parallel lines, so it proves nothing."]
    return ltext(fam, level, kind, stem, key, steps, wrong, {"kind": kind}, figure=fig)


VARIANTS["proof_statement"] = {
    "easy": [("equilateral", 1, 0.0)],
    "medium": [("parallel", 1, 0.0)],
    "hard": [("perpendicular", 1, 0.0)],
}


LINE_FAMILIES = {
    "similarity_condition": similarity_condition,
    "intersecting_lines": intersecting_lines,
    "parallel_angles": parallel_angles,
    "triangle_angles": triangle_angles,
    "similar_parts": similar_parts,
    "congruent_angle": congruent_angle,
    "right_triangle_points": right_triangle_points,
    "parallel_triangles": parallel_triangles,
    "must_be_true": must_be_true,
    "inner_triangle_angle": inner_triangle_angle,
    "pentagon_angles": pentagon_angles,
    "square_triangles": square_triangles,
    "dilation_angle": dilation_angle,
    "inner_pythagorean_area": inner_pythagorean_area,
    "proof_statement": proof_statement,
}


# ============================================================================= 3. Right triangles and trigonometry

TRIG = SKILLS[2]
RIGHT_TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def rt_fig(sides: dict[str, str], angles: dict[str, str] | None = None, names=("A", "B", "C"), wide=1.5,
           inner: dict[str, str] | None = None) -> str:
    """Right triangle with the right angle at names[2] (bottom left), names[0] at the bottom right, names[1] at the
    top. sides keys: 'leg_b' (bottom), 'leg_l' (left), 'hyp'. inner (optional): D on the bottom leg, E on the
    hypotenuse, DE perpendicular to the bottom leg; keys 'AD', 'DE', 'AE' label its sides."""
    f = Fig()
    a, b, c = names
    H = 170.0
    C = (0.0, 0.0)
    A = (H * wide, 0.0)
    B = (0.0, -H)
    cen = (A[0] / 3, B[1] / 3)
    f.pt(c, *C, away=cen).pt(a, *A, away=cen).pt(b, *B, away=cen)
    f.seg(a, b).seg(b, c).seg(c, a).right(c, a, b)
    if "leg_b" in sides:
        f.side(c, a, sides["leg_b"], flip=True)
    if "leg_l" in sides:
        f.side(c, b, sides["leg_l"])
    if "hyp" in sides:
        f.side(a, b, sides["hyp"], flip=True)
    if inner is not None:
        t = 0.62
        D = (A[0] * (1 - t), 0.0)
        E = (D[0], -H * t)
        f.pt("D", *D, away=(D[0] + 8, -30)).pt("E", *E, away=(E[0] + 20, E[1] + 30))
        f.seg("D", "E").right("D", a, "E")
        for key, text in inner.items():
            p, q = {"AD": (a, "D"), "DE": ("D", "E"), "AE": (a, "E")}[key]
            f.side(p, q, text, flip=key == "AD")
    for v, text in (angles or {}).items():
        others = [x for x in (a, b, c) if x != v]
        f.angle(v, others[0], others[1], text, r=34)
    return f.svg("A right triangle")


def titem(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure="", fractions=False, pi=False):
    return item(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure=figure, fractions=fractions,
                skill=TRIG, pi=pi)


def ttext(fam, level, variant, stem, key, steps, wrong, truth, figure=""):
    return text_item(fam, level, variant, stem, key, steps, wrong, truth, figure=figure, skill=TRIG)


def ratio(a, b) -> str:
    """'15/17' or '10/26 = 5/13' (the simplified form only when it differs)."""
    f = Fraction(a, b)
    return f"{a}/{b}" if (f.numerator, f.denominator) == (a, b) else f"{a}/{b} = {num(f)}"


def scaled_triple(rng: random.Random, big: bool = False) -> tuple[int, int, int]:
    """A Pythagorean triple (leg, leg, hypotenuse) scaled by 1-3 (1-2 for the bigger ones), legs in random order."""
    a, b, c = rng.choice(RIGHT_TRIPLES[:4] if not big else RIGHT_TRIPLES)
    k = rng.randint(1, 3 if c <= 13 else 2)
    a, b, c = a * k, b * k, c * k
    return (a, b, c) if rng.random() < 0.5 else (b, a, c)


# ----------------------------------------------------------------------------- T1. a sine as a fraction -> a side


def sine_side(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "sine_side", level, fmt)
    return retry(_sine_side, rng, level, fmt, kind)


def _sine_side(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give us one of the sides and the sine as a fraction, and you figure out the length of another
    side; the other side you don't know, you figure it out with the Pythagorean theorem. Or for a simpler one, you
    do know the other one.' Right triangle ABC, right angle at C. Easy: the hypotenuse and sin A -> BC (opposite A).
    Medium: the hypotenuse and sin A -> AC (opposite, then the Pythagorean theorem). Hard: a leg (BC) and sin A ->
    AC (find the hypotenuse first, then the Pythagorean theorem)."""
    fam = "sine_side"
    opp, adj, hyp = scaled_triple(rng)
    s = Fraction(opp, hyp)
    s_txt = f"{s.numerator}/{s.denominator}"
    if kind == "opp":
        stem = f"In right triangle ABC, angle C is a right angle, AB = {hyp}, and sin A = {s_txt}. What is the length of BC?"
        steps = ["sin A = opposite ÷ hypotenuse = BC ÷ AB.", f"BC = {hyp} × {s_txt} = {opp}."]
        wrong = [(adj, "this is AC, the side next to angle A"), (Fraction(hyp, s), "this divides by the sine instead of multiplying"),
                 (hyp - opp if hyp - opp != adj else hyp + opp, "this subtracts instead of using the ratio"),
                 (hyp * (1 - s) if hyp * (1 - s) not in (opp, adj) else 2 * opp, "this uses 1 − sin A")]
        truth = {"kind": kind, "hyp": hyp, "s": s}
        return titem(fam, level, fmt, kind, stem, opp, steps, wrong, truth, figure=rt_fig({"hyp": str(hyp)}))
    if kind == "adj":
        stem = f"In right triangle ABC, angle C is a right angle, AB = {hyp}, and sin A = {s_txt}. What is the length of AC?"
        steps = [f"sin A = BC ÷ AB, so BC = {hyp} × {s_txt} = {opp}.", f"Pythagorean theorem: AC² = {hyp}² {MINUS} {opp}² = {adj * adj}, so AC = {adj}."]
        wrong = [(opp, "this is BC, the side opposite angle A"), (hyp - opp, "this subtracts BC from AB instead of using the Pythagorean theorem"),
                 (adj * adj if adj * adj <= hyp * 40 else 2 * adj, "this is AC², before the square root"), (hyp + opp - adj if False else hyp, "this is the hypotenuse")]
        truth = {"kind": kind, "hyp": hyp, "s": s}
        return titem(fam, level, fmt, kind, stem, adj, steps, wrong, truth, figure=rt_fig({"hyp": str(hyp)}))
    stem = f"In right triangle ABC, angle C is a right angle, BC = {opp}, and sin A = {s_txt}. What is the length of AC?"
    steps = [f"sin A = BC ÷ AB, so AB = {opp} ÷ {s_txt} = {hyp}.", f"AC² = {hyp}² {MINUS} {opp}² = {adj * adj}, so AC = {adj}."]
    wrong = [(hyp, "this is AB, the hypotenuse"), (opp * s if (opp * s).denominator == 1 else hyp - opp, "this uses the sine the wrong way"),
             (hyp - opp, "this subtracts BC from AB instead of using the Pythagorean theorem"), (opp, "this is BC, the side given"),
             (hyp + opp - adj if hyp + opp - adj not in (hyp, opp, adj) else 0, "this adds and subtracts the sides")]
    truth = {"kind": kind, "opp": opp, "s": s}
    return titem(fam, level, fmt, kind, stem, adj, steps, wrong, truth, figure=rt_fig({"leg_l": str(opp)}))


VARIANTS["sine_side"] = {
    "easy": [("opp", 1, 0.35)],
    "medium": [("adj", 1, 0.35)],
    "hard": [("leg", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T2. two sides -> a ratio


def trig_ratio(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "trig_ratio", level, fmt)
    return retry(_ratio, rng, level, fmt, kind)


def _ratio(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give us two sides; figure out the sine of it.' Right triangle ABC, right angle at C. Easy: the
    side opposite A and the hypotenuse -> sin A. Medium: the two legs -> sin A (the hypotenuse first). Hard: the
    hypotenuse and a leg -> the tangent of the other acute angle."""
    fam = "trig_ratio"
    opp, adj, hyp = scaled_triple(rng)
    if kind == "sin":
        stem = f"In right triangle ABC, angle C is a right angle, BC = {opp}, and AB = {hyp}. What is the value of sin A?"
        ans = Fraction(opp, hyp)
        steps = ["sin A = opposite ÷ hypotenuse = BC ÷ AB.", f"sin A = {ratio(opp, hyp)}."]
        wrong = [(Fraction(adj, hyp), "this is cos A (adjacent ÷ hypotenuse)"), (Fraction(hyp, opp), "this is the ratio upside down"),
                 (Fraction(opp, adj), "this is tan A (opposite ÷ adjacent)"), (Fraction(adj, opp), "this is the tangent of angle B")]
        truth = {"kind": kind, "opp": opp, "hyp": hyp}
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=True, figure=rt_fig({"leg_l": str(opp), "hyp": str(hyp)}))
    if kind == "legs":
        stem = f"In right triangle ABC, angle C is a right angle, AC = {adj}, and BC = {opp}. What is the value of sin A?"
        ans = Fraction(opp, hyp)
        steps = [f"First the hypotenuse: AB² = {adj}² + {opp}² = {hyp * hyp}, so AB = {hyp}.", f"sin A = BC ÷ AB = {ratio(opp, hyp)}."]
        wrong = [(Fraction(opp, adj), "this is tan A: it uses the other leg instead of the hypotenuse"), (Fraction(adj, hyp), "this is cos A"),
                 (Fraction(opp, opp + adj), "this adds the legs instead of using the Pythagorean theorem"), (Fraction(adj, opp), "this is the tangent of angle B")]
        truth = {"kind": kind, "opp": opp, "adj": adj}
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=True, figure=rt_fig({"leg_l": str(opp), "leg_b": str(adj)}))
    stem = f"In right triangle ABC, angle C is a right angle, AB = {hyp}, and AC = {adj}. What is the value of tan B?"
    ans = Fraction(adj, opp)
    steps = [f"BC² = {hyp}² {MINUS} {adj}² = {opp * opp}, so BC = {opp}.", "For angle B, the opposite side is AC and the adjacent side is BC.",
             f"tan B = AC ÷ BC = {ratio(adj, opp)}."]
    wrong = [(Fraction(opp, adj), "this is tan A, for the other angle"), (Fraction(adj, hyp), "this is sin B (opposite ÷ hypotenuse)"),
             (Fraction(opp, hyp), "this is cos B"), (Fraction(adj, hyp - adj), "this subtracts the sides instead of using the Pythagorean theorem")]
    truth = {"kind": kind, "hyp": hyp, "adj": adj}
    return titem(fam, level, fmt, kind, stem, ans, steps, wrong, truth, fractions=True)


VARIANTS["trig_ratio"] = {
    "easy": [("sin", 1, 0.35)],
    "medium": [("legs", 1, 0.35)],
    "hard": [("tan_other", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T3. the Pythagorean theorem


def pythagorean_side(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "pythagorean_side", level, fmt)
    return retry(_pyth, rng, level, fmt, kind)


def _pyth(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'easy one, you just do the Pythagorean theorem.' Easy: two legs -> the hypotenuse. Medium: the
    hypotenuse and a leg -> the other leg. Hard: a word problem (a ladder against a wall, a ramp, a diagonal path)."""
    fam = "pythagorean_side"
    a, b, c = scaled_triple(rng, big=True)
    u = rng.choice(UNITS)
    if kind == "hyp":
        fig = rt_fig({"leg_l": str(a), "leg_b": str(b), "hyp": "x"})
        stem = "In the right triangle shown, what is the value of x?"
        steps = [f"x² = {a}² + {b}² = {a * a} + {b * b} = {c * c}.", f"x = √{c * c} = {c}."]
        wrong = [(a + b, "this adds the legs"), (c * c, "this is x², before the square root"), (abs(b - a) if a != b else 0, "this subtracts the legs"),
                 (Fraction(a * b, 2), "this is the area")]
        truth = {"kind": kind, "a": a, "b": b}
        return titem(fam, level, fmt, kind, stem, c, steps, wrong, truth, figure=fig)
    if kind == "leg":
        fig = rt_fig({"leg_l": str(a), "hyp": str(c), "leg_b": "x"})
        stem = "In the right triangle shown, what is the value of x?"
        steps = [f"x² + {a}² = {c}², so x² = {c * c} {MINUS} {a * a} = {b * b}.", f"x = {b}."]
        wrong = [(c - a, "this subtracts the sides instead of their squares"), (c + a, "this adds the sides"),
                 (b * b if b * b <= 40 * b else 2 * b, "this is x², before the square root"), (math.isqrt(c * c + a * a) if math.isqrt(c * c + a * a) ** 2 == c * c + a * a else a, "this adds the squares, as if x were the hypotenuse")]
        truth = {"kind": kind, "a": a, "c": c}
        return titem(fam, level, fmt, kind, stem, b, steps, wrong, truth, figure=fig)
    setting = rng.choice(["ladder", "path"])
    u = "feet" if setting == "ladder" else rng.choice(["feet", "meters", "yards"])
    if setting == "ladder" and c > 30:
        return None
    if setting == "ladder":
        stem = (f"A {c}-{SINGULAR[u]} ladder leans against a vertical wall. The bottom of the ladder is {a} {u} from the "
                f"base of the wall on level ground. How high up the wall, in {u}, does the top of the ladder reach?")
    else:
        stem = (f"A rectangular park is {a} {u} wide. A straight path runs diagonally from one corner to the opposite "
                f"corner and is {c} {u} long. How long is the park, in {u}?")
    steps = [f"The {'ground, the wall, and the ladder' if setting == 'ladder' else 'two sides of the park and the path'} form a "
             f"right triangle; the {'ladder' if setting == 'ladder' else 'path'} is the hypotenuse.",
             f"{a}² + x² = {c}², so x² = {c * c} {MINUS} {a * a} = {b * b} and x = {b}."]
    wrong = [(c - a, "this subtracts the lengths instead of their squares"), (c + a, "this adds the lengths"),
             (b * b if b * b <= 40 * b else 2 * b, "this stops before the square root"), (math.isqrt(c * c + a * a) if math.isqrt(c * c + a * a) ** 2 == c * c + a * a else c, "this treats the answer as the hypotenuse")]
    truth = {"kind": kind, "a": a, "c": c}
    return titem(fam, level, fmt, kind, stem, b, steps, wrong, truth)


VARIANTS["pythagorean_side"] = {
    "easy": [("hyp", 1, 0.35)],
    "medium": [("leg", 1, 0.35)],
    "hard": [("word", 1, 0.4)],
}


# ----------------------------------------------------------------------------- T4. isosceles right triangle, perimeter k + k√2


def rad(k, r=2) -> str:
    """6 -> '6√2'; 1 -> '√2'."""
    k = Fraction(k)
    if k == 1:
        return f"√{r}"
    if k.denominator != 1:
        return f"{num(k.numerator)}√{r}/{k.denominator}" if k.numerator != 1 else f"√{r}/{k.denominator}"
    return f"{num(k)}√{r}"


def isosceles_right(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "isosceles_right", level, "mcq")
    return retry(_iso_right, rng, level, kind)


def _iso_right(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'the perimeter of an isosceles right triangle is a number plus the same number radical 2 inches;
    what's the length of the hypotenuse? Use the formula sheet' (45°-45°-90°: legs s, hypotenuse s√2), and 'an
    isosceles right triangle has a certain hypotenuse; what is the perimeter, or the length of one of the sides?'
    Easy: a leg -> the hypotenuse, or a hypotenuse k√2 -> a leg. Medium: the perimeter k + k√2 -> the hypotenuse,
    or a whole-number hypotenuse -> a leg. Hard: the perimeter -> a leg, or the hypotenuse -> the perimeter."""
    fam = "isosceles_right"
    if kind == "leg_hyp":
        s = rng.randint(3, 15)
        stem = f"An isosceles right triangle has legs that are each {s} inches long. What is the length, in inches, of the hypotenuse?"
        key = rad(s)
        steps = ["An isosceles right triangle is a 45°-45°-90° triangle (reference sheet): the hypotenuse is a leg times √2.", f"Hypotenuse = {s}√2."]
        wrong = [(rad(2 * s), "this doubles the leg before multiplying by √2"), (str(2 * s), "this adds the legs"),
                 (rad(Fraction(s, 2)), "this divides by √2 instead of multiplying"), (str(s * s), "this multiplies the legs")]
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "s": s})
    if kind in ("hyp_leg_easy", "hyp_leg", "hyp_perimeter"):
        if kind == "hyp_leg_easy":  # hypotenuse k√2 -> leg k
            k = rng.randint(3, 15)
            stem = f"The hypotenuse of an isosceles right triangle is {rad(k)} inches long. What is the length, in inches, of each leg?"
            key = str(k)
            steps = ["In a 45°-45°-90° triangle (reference sheet), the hypotenuse is a leg × √2.", f"{rad(k)} = leg × √2, so each leg is {k}."]
            wrong = [(rad(k), "this is the hypotenuse"), (str(2 * k), "this multiplies by √2 again: (k√2) × √2 = 2k"),
                     (rad(Fraction(k, 2)), "this halves the hypotenuse"), (str(k * k), "this squares the leg")]
            return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "k": k})
        h = 2 * rng.randint(2, 12)
        leg = Fraction(h, 2)
        if kind == "hyp_leg":
            stem = f"The hypotenuse of an isosceles right triangle is {h} inches long. What is the length, in inches, of each leg?"
            key = rad(leg)
            steps = ["Each leg is the hypotenuse ÷ √2 (45°-45°-90° triangle).", f"{h} ÷ √2 = ({h}√2)/2 = {key}."]
            wrong = [(str(h // 2), "this halves the hypotenuse; legs are hypotenuse ÷ √2, not ÷ 2"), (rad(h), "this multiplies by √2 instead of dividing"),
                     (str(h), "this is the hypotenuse"), (rad(h // 4) if h % 4 == 0 and h // 4 > 1 else rad(2 * h), "this divides (or multiplies) by √2 twice")]
            wrong = [(t, w) for t, w in wrong if t != key]
            return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "h": h})
        stem = f"The hypotenuse of an isosceles right triangle is {h} inches long. What is the perimeter, in inches, of the triangle?"
        key = f"{h} + {rad(h)}"
        steps = [f"Each leg is {h} ÷ √2 = {rad(leg)}.", f"Perimeter = {rad(leg)} + {rad(leg)} + {h} = {rad(h)} + {h} = {key}."]
        wrong = [(str(3 * h), "this treats all three sides as the hypotenuse"), (f"{h} + {rad(leg)}", "this counts only one leg"),
                 (f"{h} + {h}", "this halves the hypotenuse for each leg instead of dividing by √2"), (f"{h} + {rad(2 * h)}", "this multiplies each leg by √2 instead of dividing")]
        wrong[2] = (str(2 * h), "this halves the hypotenuse for each leg instead of dividing by √2")
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "h": h})
    k = rng.choice([4, 6, 8, 10, 12, 14, 16, 18, 20])
    per = f"{k} + {k}√2"
    if kind == "perimeter":
        stem = f"The perimeter of an isosceles right triangle is {per} inches. What is the length, in inches, of the hypotenuse of this triangle?"
        key = str(k)
        steps = ["Call the hypotenuse h. In a 45°-45°-90° triangle each leg is h/√2 = (h√2)/2.",
                 "Perimeter = (h√2)/2 + (h√2)/2 + h = h + h√2.", f"Matching {per}: the hypotenuse is {k} inches."]
        wrong = [(rad(k), "this is the √2 part of the perimeter, not the hypotenuse"), (rad(Fraction(k, 2)), "this is the length of each leg"),
                 (str(Fraction(k, 2).numerator if Fraction(k, 2).denominator == 1 else k), "this halves the first number"),
                 (f"{2 * k}", "this doubles the first number")]
        wrong = [(t, w) for t, w in wrong if t != key]
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "k": k})
    stem = f"The perimeter of an isosceles right triangle is {per} inches. What is the length, in inches, of each leg of this triangle?"
    key = rad(Fraction(k, 2))
    steps = ["Call the hypotenuse h; each leg is (h√2)/2, so the perimeter is h + h√2.", f"Matching {per}: h = {k}.",
             f"Each leg is ({k}√2)/2 = {key}."]
    wrong = [(str(k), "this is the hypotenuse"), (rad(k), "this is the √2 part of the perimeter"),
             (str(k // 2), "this halves the hypotenuse without the √2"), (rad(2 * k), "this multiplies the hypotenuse by √2 instead of dividing")]
    return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "k": k})


VARIANTS["isosceles_right"] = {
    "easy": [("leg_hyp", 1, 0.0), ("hyp_leg_easy", 1, 0.0)],
    "medium": [("perimeter", 1, 0.0), ("hyp_leg", 1, 0.0)],
    "hard": [("perimeter_leg", 1, 0.0), ("hyp_perimeter", 1, 0.0)],
}


# ----------------------------------------------------------------------------- T5. special angles and the hypotenuse

SPECIAL = {  # angle -> (sin, cos, tan) as text
    30: ("1/2", "√3/2", "√3/3"),
    45: ("√2/2", "√2/2", "1"),
    60: ("√3/2", "1/2", "√3"),
}


def special_angle_trig(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "special_angle_trig", level, "mcq")
    return retry(_special, rng, level, kind)


def _special(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give us an angle and the hypotenuse, and you've got to figure out the tangent of another
    angle; or just figure out the sine.' Right triangle ABC, right angle at C. Easy: angle A is 30°, 45°, or 60° ->
    sin A. Medium: angle A and the hypotenuse -> tan B (the other angle). Hard: angle A and the hypotenuse -> the
    length of a leg (with √3 when it's the long leg)."""
    fam = "special_angle_trig"
    a = rng.choice([30, 60]) if kind != "sin" else rng.choice([30, 45, 60])
    b = 90 - a
    h = 2 * rng.randint(3, 12)
    if kind == "sin":
        stem = f"In right triangle ABC, angle C is a right angle and the measure of angle A is {a}°. What is the value of sin A?"
        key = SPECIAL[a][0]
        steps = [f"A right triangle with a {a}° angle is a {'45°-45°-90°' if a == 45 else '30°-60°-90°'} triangle (reference sheet).",
                 f"sin {a}° = {key}."]
        pool = ["1/2", "√3/2", "√3/3", "√2/2", "√3", "1"]
        why = {"1/2": "this is sin 30° (cos 60°)", "√3/2": "this is sin 60° (cos 30°)", "√3/3": "this is tan 30°",
               "√2/2": "this is sin 45°", "√3": "this is tan 60°", "1": "this is tan 45°"}
        wrong = [(t, why[t]) for t in pool if t != key]
        rng.shuffle(wrong)
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "a": a})
    fig = rt_fig({"hyp": str(h)}, {"A": f"{a}°"})
    if kind == "tan_other":
        stem = f"In right triangle ABC, angle C is a right angle, the measure of angle A is {a}°, and AB = {h}. What is the value of tan B?"
        key = SPECIAL[b][2]
        steps = [f"Angle B = 90° {MINUS} {a}° = {b}°.", f"tan {b}° = {key} (the hypotenuse's length doesn't change the ratio)."]
        wrong = [(SPECIAL[a][2], f"this is tan A (tan {a}°)"), (SPECIAL[b][0], f"this is sin B"), (SPECIAL[b][1], f"this is cos B"),
                 (str(h), "this is the hypotenuse, not a ratio")]
        wrong = [(t, w) for t, w in wrong if t != key]
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "a": a, "h": h}, figure=fig)
    short, long_ = h // 2, Fraction(h, 2)
    want = rng.choice(["BC", "AC"])
    # BC is opposite A
    opp_is_short = a == 30
    is_short = (want == "BC") == opp_is_short
    key = str(short) if is_short else rad(long_, 3)
    stem = f"In right triangle ABC, angle C is a right angle, the measure of angle A is {a}°, and AB = {h}. What is the length of {want}?"
    steps = ["This is a 30°-60°-90° triangle: the short leg (opposite 30°) is half the hypotenuse, and the long leg is the short leg times √3.",
             f"Short leg = {h} ÷ 2 = {short}; long leg = {short}√3.", f"{want} is the {'short' if is_short else 'long'} leg: {key}."]
    wrong = [(rad(long_, 3) if is_short else str(short), f"this is the {'long' if is_short else 'short'} leg"),
             (rad(h, 3), "this multiplies the hypotenuse by √3"), (rad(short, 2), "this uses √2, the 45°-45°-90° rule"),
             (str(h), "this is the hypotenuse")]
    return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "a": a, "h": h, "want": want}, figure=fig)


VARIANTS["special_angle_trig"] = {
    "easy": [("sin", 1, 0.0)],
    "medium": [("tan_other", 1, 0.0)],
    "hard": [("leg", 1, 0.0)],
}


# ----------------------------------------------------------------------------- T6. a cosine and the side across from the angle


def cosine_side(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "cosine_side", level, fmt)
    return retry(_cos_side, rng, level, fmt, kind)


def _cos_side(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'they tell us the right angle and the length of one of the sides; if the cosine of the angle that's
    not associated with that side is a fraction, what's the length of another one of the sides?' Right triangle ABC,
    right angle at C. Easy: the hypotenuse and cos A -> AC (the side next to A). Medium: AC and cos A -> the
    hypotenuse. Hard: BC (across from A, so not part of cos A) and cos A -> AC (sin A from the triple, then the
    hypotenuse, then AC)."""
    fam = "cosine_side"
    opp, adj, hyp = scaled_triple(rng)
    cfr = Fraction(adj, hyp)
    c_txt = f"{cfr.numerator}/{cfr.denominator}"
    if kind == "hyp_adj":
        stem = f"In right triangle ABC, angle C is a right angle, AB = {hyp}, and cos A = {c_txt}. What is the length of AC?"
        steps = ["cos A = adjacent ÷ hypotenuse = AC ÷ AB.", f"AC = {hyp} × {c_txt} = {adj}."]
        wrong = [(opp, "this is BC, the side across from angle A"), (Fraction(hyp, cfr), "this divides by the cosine instead of multiplying"),
                 (hyp - adj if hyp - adj != opp else hyp + adj, "this subtracts instead of using the ratio"), (hyp, "this is the hypotenuse")]
        truth = {"kind": kind, "hyp": hyp, "c": cfr}
        return titem(fam, level, fmt, kind, stem, adj, steps, wrong, truth, figure=rt_fig({"hyp": str(hyp)}))
    if kind == "adj_hyp":
        stem = f"In right triangle ABC, angle C is a right angle, AC = {adj}, and cos A = {c_txt}. What is the length of AB?"
        steps = ["cos A = AC ÷ AB.", f"AB = {adj} ÷ {c_txt} = {hyp}."]
        wrong = [(adj * cfr if (adj * cfr).denominator == 1 else opp, "this multiplies by the cosine instead of dividing"), (opp, "this is BC"),
                 (adj + opp, "this adds the legs"), (adj, "this is AC, the side given")]
        truth = {"kind": kind, "adj": adj, "c": cfr}
        return titem(fam, level, fmt, kind, stem, hyp, steps, wrong, truth, figure=rt_fig({"leg_b": str(adj)}))
    stem = f"In right triangle ABC, angle C is a right angle, BC = {opp}, and cos A = {c_txt}. What is the length of AC?"
    steps = [f"cos A = {c_txt} means AC : AB = {cfr.numerator} : {cfr.denominator}; the third side of that triangle is "
             f"√({cfr.denominator}² {MINUS} {cfr.numerator}²) = {math.isqrt(cfr.denominator ** 2 - cfr.numerator ** 2)}, so sin A = BC ÷ AB = "
             f"{num(Fraction(opp, hyp))}.",
             f"AB = {opp} ÷ {num(Fraction(opp, hyp))} = {hyp}.", f"AC = {hyp} × {c_txt} = {adj}."]
    wrong = [(opp * cfr if (opp * cfr).denominator == 1 else hyp - opp, "this uses the cosine with BC, which is across from angle A, not next to it"),
             (hyp, "this is AB, the hypotenuse"), (opp, "this is BC, the side given"), (Fraction(opp, cfr), "this divides BC by the cosine, as if BC were next to angle A")]
    truth = {"kind": kind, "opp": opp, "c": cfr}
    return titem(fam, level, fmt, kind, stem, adj, steps, wrong, truth, figure=rt_fig({"leg_l": str(opp)}))


VARIANTS["cosine_side"] = {
    "easy": [("hyp_adj", 1, 0.35)],
    "medium": [("adj_hyp", 1, 0.35)],
    "hard": [("opp", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T7. a small triangle inside a big one


def nested_right_trig(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "nested_right_trig", level, fmt)
    return retry(_nested_trig, rng, level, fmt, kind)


def _nested_trig(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a smaller triangle within a bigger triangle; they give us the big hypotenuse and the big bottom
    leg, and you figure out the tangent of one of the angles in the smaller triangle, or the cosine.' Right triangle
    ABC (right angle at C); D on AC and E on AB with DE perpendicular to AC, so triangle ADE shares angle A. Given
    AB and AC. Easy: cos of angle EAD (= cos A = AC/AB). Medium: tan of angle EAD (BC first). Hard: tan of angle AED
    (the small triangle's other acute angle, which equals angle B)."""
    fam = "nested_right_trig"
    opp, adj, hyp = scaled_triple(rng)
    fig = rt_fig({}, inner={})  # the lengths are in the question; a label on AC would look like it marks DA
    lead = (f"In the figure, angle ACB and angle ADE are right angles, AB = {hyp}, and AC = {adj}. ")
    if kind == "cos":
        ans = Fraction(adj, hyp)
        stem = lead + "What is the value of cos(∠EAD)?"
        steps = ["Angle EAD is angle A, shared by the small triangle ADE and the big triangle ABC.", f"cos A = AC ÷ AB = {ratio(adj, hyp)}."]
        wrong = [(Fraction(opp, hyp), "this is sin A"), (Fraction(hyp, adj), "this is the ratio upside down"),
                 (Fraction(opp, adj), "this is tan A"), (Fraction(adj, opp), "this is tan B")]
    elif kind == "tan":
        ans = Fraction(opp, adj)
        stem = lead + "What is the value of tan(∠EAD)?"
        steps = [f"BC² = {hyp}² {MINUS} {adj}² = {opp * opp}, so BC = {opp}.", "Angle EAD is angle A of the big triangle.",
                 f"tan A = BC ÷ AC = {ratio(opp, adj)}."]
        wrong = [(Fraction(adj, opp), "this is tan B, the ratio upside down"), (Fraction(opp, hyp), "this is sin A"),
                 (Fraction(adj, hyp), "this is cos A"), (Fraction(hyp - adj, adj), "this uses AB − AC in place of BC")]
    else:
        ans = Fraction(adj, opp)
        stem = lead + "What is the value of tan(∠AED)?"
        steps = [f"BC² = {hyp}² {MINUS} {adj}² = {opp * opp}, so BC = {opp}.",
                 "DE ∥ BC (both are perpendicular to AC), so angle AED equals angle ABC (corresponding angles).",
                 f"tan B = AC ÷ BC = {ratio(adj, opp)}."]
        wrong = [(Fraction(opp, adj), "this is tan A, the other acute angle"), (Fraction(adj, hyp), "this is sin B"),
                 (Fraction(opp, hyp), "this is cos B"), (Fraction(adj, hyp - adj), "this uses AB − AC in place of BC")]
    truth = {"kind": kind, "hyp": hyp, "adj": adj}
    return titem(fam, level, fmt, kind, stem, ans, steps, wrong, truth, figure=fig, fractions=True)


VARIANTS["nested_right_trig"] = {
    "easy": [("cos", 1, 0.35)],
    "medium": [("tan", 1, 0.35)],
    "hard": [("tan_other", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T8. an equilateral triangle's height


def equilateral_height(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "equilateral_height", level, fmt)
    return retry(_equi, rng, level, fmt, kind)


def _equi(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'the perimeter of an equilateral triangle with a certain height.' The height splits the triangle
    into two 30°-60°-90° triangles: height = (side × √3)/2. Easy: the height is k√3 -> the side (2k). Medium: the
    height is k√3 -> the perimeter (6k). Hard: the height is a whole number h -> the perimeter (2h√3)."""
    fam = "equilateral_height"
    k = rng.randint(2, 12)
    if kind in ("side", "perimeter"):
        side = 2 * k
        ans = side if kind == "side" else 3 * side
        what = "length of each side" if kind == "side" else "perimeter"
        stem = f"An equilateral triangle has a height of {rad(k, 3)} centimeters. What is the {what} of the triangle, in centimeters?"
        steps = ["The height splits the triangle into two 30°-60°-90° triangles: the height is the long leg, and half a "
                 "side is the short leg.", f"Long leg = short leg × √3, so the short leg is {k} and each side is 2 × {k} = {side}."]
        if kind == "perimeter":
            steps.append(f"Perimeter = 3 × {side} = {ans} centimeters.")
        wrong = [(k, "this is half a side (the short leg)"), (3 * k, "this triples the short leg instead of a whole side"),
                 (side if kind == "perimeter" else 3 * side, "this is one side" if kind == "perimeter" else "this is the perimeter"),
                 (3 * k * 3 if kind == "perimeter" else 4 * k, "this uses the height's number as a side" if kind == "perimeter" else "this doubles the side")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "k": k})
    h = 3 * rng.randint(2, 8)
    stem = f"An equilateral triangle has a height of {h} inches. What is the perimeter of the triangle, in inches?"
    side_k = Fraction(2 * h, 3)  # side = 2h/√3 = (2h√3)/3
    key = rad(3 * side_k, 3)
    steps = ["The height is the long leg of a 30°-60°-90° triangle whose short leg is half a side.",
             f"Short leg = {h} ÷ √3 = {rad(Fraction(h, 3), 3)}, so each side is {rad(side_k, 3)}.",
             f"Perimeter = 3 × {rad(side_k, 3)} = {key} inches."]
    wrong = [(str(3 * h), "this uses the height as the length of a side"), (rad(side_k, 3), "this is one side, not the perimeter"),
             (rad(3 * h, 3), "this multiplies by √3 instead of dividing"), (rad(Fraction(3 * h, 2), 3), "this uses the height as half a side times √3, then forgets to double")]
    return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "h": h})


VARIANTS["equilateral_height"] = {
    "easy": [("side", 1, 0.35)],
    "medium": [("perimeter", 1, 0.35)],
    "hard": [("whole_height", 1, 0.0)],
}


# ----------------------------------------------------------------------------- T9. which expression is the hypotenuse?


def hypotenuse_expression(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "hypotenuse_expression", level, "mcq")
    return retry(_hyp_expr, rng, level, kind)


def _hyp_expr(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'in a triangle of three letters, the height leg is less than the bottom leg; which expression
    represents the length of the hypotenuse?' Right triangle PQR, right angle at Q. Easy: one leg is a number, the
    other x. Medium: QR is x and PQ is c less than x, answer left as √(x² + (x − c)²). Hard: the same, multiplied out:
    √(2x² − 2cx + c²)."""
    fam = "hypotenuse_expression"
    c = rng.randint(2, 9)
    names = rng.choice([("P", "Q", "R"), ("J", "K", "L"), ("D", "E", "F"), ("X", "Y", "Z")])
    p, q, r = names
    if kind == "number":
        stem = (f"In right triangle {p}{q}{r}, angle {q} is a right angle, {p}{q} = {c}, and {q}{r} = x. Which expression "
                f"represents the length of {p}{r}?")
        key = f"√(x² + {c * c})"
        wrong = [(f"x + {c}", "this adds the legs; the Pythagorean theorem adds their squares"), (f"√(x² {MINUS} {c * c})", "this subtracts, as if PR were a leg"),
                 (f"x² + {c * c}", "this is the square of the hypotenuse, before the square root"), (f"√(x + {c * c})", "this forgets to square x")]
        steps = [f"{p}{r} is the hypotenuse: {p}{r}² = x² + {c}² = x² + {c * c}.", f"{p}{r} = √(x² + {c * c})."]
        return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": c})
    stem = (f"In right triangle {p}{q}{r}, angle {q} is a right angle. The length of {q}{r} is x units, and the length of {p}{q} "
            f"is {c} units less than the length of {q}{r}. Which expression represents the length of {p}{r}, in units?")
    if kind == "factored":
        key = f"√(x² + (x {MINUS} {c})²)"
        wrong = [(f"x + (x {MINUS} {c})", "this adds the legs instead of their squares"), (f"√(x² {MINUS} (x {MINUS} {c})²)", "this subtracts the squares"),
                 (f"√(x² + x² {MINUS} {c})", f"this writes (x {MINUS} {c})² as x² {MINUS} {c}"), (f"x² + (x {MINUS} {c})²", "this forgets the square root")]
        steps = [f"{p}{q} = x {MINUS} {c}.", f"{p}{r}² = x² + (x {MINUS} {c})², so {p}{r} = √(x² + (x {MINUS} {c})²)."]
    else:
        key = f"√(2x² {MINUS} {2 * c}x + {c * c})"
        wrong = [(f"√(2x² + {c * c})", f"this squares x {MINUS} {c} as x² + {c * c}, leaving out the middle term"),
                 (f"√(2x² {MINUS} {c * c})", f"this squares x {MINUS} {c} as x² {MINUS} {c * c}"),
                 (f"2x {MINUS} {c}", "this adds the legs instead of their squares"), (f"√(2x² {MINUS} {c}x + {c * c})", f"this has only one middle term: (x {MINUS} {c})² = x² {MINUS} {2 * c}x + {c * c}")]
        steps = [f"{p}{q} = x {MINUS} {c}, so {p}{r}² = x² + (x {MINUS} {c})².",
                 f"(x {MINUS} {c})² = x² {MINUS} {2 * c}x + {c * c}, so {p}{r}² = 2x² {MINUS} {2 * c}x + {c * c}.", f"{p}{r} = {key}."]
    return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "c": c})


VARIANTS["hypotenuse_expression"] = {
    "easy": [("number", 1, 0.0)],
    "medium": [("factored", 1, 0.0)],
    "hard": [("expanded", 1, 0.0)],
}


# ----------------------------------------------------------------------------- T10. legs with the same square root


def simplify_root(n: int) -> tuple[int, int]:
    """√n = a√b with b square-free: 60 -> (2, 15)."""
    a, b = 1, n
    for f in range(int(math.isqrt(n)), 1, -1):
        if n % (f * f) == 0:
            return f, n // (f * f)
    return a, b


def root_text(a: int, b: int) -> str:
    """a√b, written simply: (3, 1) -> '3', (1, 5) -> '√5', (2, 15) -> '2√15'."""
    if b == 1:
        return num(a)
    return f"√{b}" if a == 1 else f"{num(a)}√{b}"


def radical_legs_hyp(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "radical_legs_hyp", level, "mcq")
    return retry(_rad_legs, rng, level, kind)


def _rad_legs(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'a simple Pythagorean theorem, except the two sides are a number times a square root; the number
    inside the root is the same for both, the coefficients are different. Find the hypotenuse.' Easy: the legs are
    3√k and 4√k (a 3-4-5 triangle scaled by √k). Medium: another triple (5-12-13, 8-15-17, 7-24-25). Hard: the
    coefficients aren't a triple, so the answer is a simplified root (2√3 and 4√3 -> √60 = 2√15)."""
    fam = "radical_legs_hyp"
    k = rng.choice([2, 3, 5, 6, 7])
    if kind == "hard":
        a, b = rng.sample(range(1, 7), 2)
        s2 = (a * a + b * b) * k  # hypotenuse² = k(a² + b²)
        if math.isqrt(a * a + b * b) ** 2 == a * a + b * b:
            return None
        co, ins = simplify_root(s2)
    else:
        a, b, c = (3, 4, 5) if kind == "easy" else rng.choice(RIGHT_TRIPLES[1:4])
        if rng.random() < 0.5:
            a, b = b, a
        co, ins = c, k
    s2 = (a * a + b * b) * k
    stem = (f"The lengths of the legs of a right triangle are {root_text(a, k)} and {root_text(b, k)} units. What is the "
            "length, in units, of the hypotenuse?")
    key = root_text(co, ins)
    steps = [f"Hypotenuse² = ({root_text(a, k)})² + ({root_text(b, k)})² = {a * a * k} + {b * b * k} = {s2}.",
             f"Hypotenuse = √{s2} = {key}." if root_text(1, s2) != key else f"Hypotenuse = √{s2}."]
    wrong = [
        (root_text(a + b, k), "this adds the legs instead of their squares"),
        (root_text(*simplify_root((a * a + b * b))) if k != 1 else str(a + b), "this leaves out the √" + str(k)),
        (num(s2), "this is the hypotenuse squared, before the square root"),
        (root_text(*simplify_root((a * a + b * b) * k * k)) if (a * a + b * b) * k * k < 10**6 else str(s2 * k),
         f"this squares only the numbers in front, then multiplies by {k} instead of √{k}"),
        (root_text(*simplify_root(a * a + b * b + k)), f"this adds {k} instead of multiplying by it"),
    ]
    wrong = [(t, w) for t, w in wrong if t != key]
    return ttext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "a": a, "b": b, "k": k})


VARIANTS["radical_legs_hyp"] = {
    "easy": [("easy", 1, 0.0)],
    "medium": [("triple", 1, 0.0)],
    "hard": [("hard", 1, 0.0)],
}


# ----------------------------------------------------------------------------- T11. a rectangle inscribed in a circle


def inscribed_fig() -> str:
    """A circle with an inscribed rectangle ABCD (long side horizontal) and its diagonal AC through the center."""
    f = Fig()
    R = 110.0
    pts = {"A": _dir(0, 0, 150, R), "B": _dir(0, 0, 30, R), "C": _dir(0, 0, -30, R), "D": _dir(0, 0, 210, R)}
    for n, (x, y) in pts.items():
        f.pt(n, x, y, away=(0, 0))
    f.body.append(f'<circle cx="0" cy="0" r="{R}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    f._see(-R, -R)
    f._see(R, R)
    f.seg("A", "B").seg("B", "C").seg("C", "D").seg("D", "A").seg("A", "C")
    f.right("B", "A", "C", s=8)
    return f.svg("A rectangle inscribed in a circle")


def inscribed_rectangle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "inscribed_rectangle", level, fmt)
    return retry(_inscribed, rng, level, fmt, kind)


def _inscribed(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a rectangle is inscribed in a circle; the diagonal is twice the length of the shortest side, which
    means we can use the formula sheet; the area of the rectangle is a certain amount. What is the diameter of the
    circle?' The diagonal of an inscribed rectangle is a diameter. Diagonal = 2 × short side makes a 30°-60°-90°
    triangle: sides s and s√3, diagonal 2s, area s²√3. Easy: the short side -> the diameter. Medium (his version):
    the area s²√3 -> the diameter. Hard: the area -> the area of the circle (kπ)."""
    fam = "inscribed_rectangle"
    s = rng.randint(2, 12)
    lead = ("Rectangle ABCD is inscribed in a circle, as shown. The length of diagonal AC is twice the length of the "
            "shortest side of the rectangle. ")
    fig = inscribed_fig()
    truth = {"kind": kind, "s": s}
    if kind == "side":
        stem = lead + f"The shortest side of the rectangle is {s} units long. " + ask(fmt, "diameter of the circle", "units")
        steps = ["A diagonal of a rectangle inscribed in a circle passes through the center, so it is a diameter.",
                 f"The diagonal is twice the shortest side: 2 × {s} = {2 * s}."]
        wrong = [(s, "this is the shortest side (the radius)"), (4 * s, "this doubles the diagonal"),
                 (3 * s, "this adds the shortest side to the diagonal"), (s * s, "this squares the side")]
        return titem(fam, level, fmt, kind, stem, 2 * s, steps, wrong, truth, figure=fig)
    area_txt = rad(s * s, 3)
    if kind == "area":
        stem = lead + f"The area of the rectangle is {area_txt} square units. " + ask(fmt, "diameter of the circle", "units")
        steps = ["Diagonal = 2 × shortest side gives a 30°-60°-90° triangle (reference sheet): the sides are s and s√3, "
                 "and the diagonal is 2s.",
                 f"Area = s × s√3 = s²√3 = {area_txt}, so s² = {s * s} and s = {s}.",
                 f"The diagonal is a diameter: 2 × {s} = {2 * s}."]
        wrong = [(s, "this is the shortest side"), (s * s, "this is s², before the square root"),
                 (4 * s, "this doubles the diameter"), (2 * s * s, "this doubles s² instead of s")]
        return titem(fam, level, fmt, kind, stem, 2 * s, steps, wrong, truth, figure=fig)
    stem = lead + f"The area of the rectangle is {area_txt} square units. " + ask(fmt, "area of the circle", "square units", pi=True)
    steps = ["The sides are s and s√3, the diagonal is 2s, and the area is s²√3 (a 30°-60°-90° triangle).",
             f"s²√3 = {area_txt}, so s = {s}; the diameter is {2 * s}, and the radius is {s}.",
             f"Area of the circle = π × {s}² = {pi_text(s * s)} square units."]
    wrong = [(4 * s * s, "this uses the diameter in place of the radius"), (2 * s, "this uses 2r instead of r²"),
             (2 * s * s, "this doubles r²"), (s, "this stops at the radius")]
    return titem(fam, level, fmt, kind, stem, s * s, steps, wrong, truth, figure=fig, pi=True)


VARIANTS["inscribed_rectangle"] = {
    "easy": [("side", 1, 0.35)],
    "medium": [("area", 1, 0.35)],
    "hard": [("circle_area", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T12. ask for a², b², or c²


def pythagorean_square(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "pythagorean_square", level, fmt)
    return retry(_pyth_sq, rng, level, fmt, kind)


def _pyth_sq(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a Pythagorean theorem question that asks for a², b², or c² instead of a specific side.' A right
    triangle has legs a and b and hypotenuse c. Easy: a and b -> c². Medium: a and c -> b². Hard: one side has a
    square root (a = 2√3) and the other is a whole number -> the missing square."""
    fam = "pythagorean_square"
    a, b = rng.randint(2, 12), rng.randint(2, 12)
    if a == b:
        return None
    lead = "A right triangle has legs of lengths a and b and a hypotenuse of length c. "
    if kind == "c2":
        ans = a * a + b * b
        stem = lead + f"If a = {a} and b = {b}, what is the value of c²?"
        steps = [f"c² = a² + b² = {a * a} + {b * b} = {ans}."]
        wrong = [((a + b) ** 2, "this adds the legs and then squares"), (a + b, "this adds the legs without squaring"),
                 (abs(a * a - b * b), "this subtracts the squares"), (2 * (a + b), "this doubles the sum of the legs"),
                 (2 * ans, "this doubles a² + b²"), (a * a * b * b, "this multiplies the squares instead of adding them")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "a": a, "b": b})
    if kind == "b2":
        c = rng.randint(max(a, 3) + 1, 15)
        ans = c * c - a * a
        stem = lead + f"If a = {a} and c = {c}, what is the value of b²?"
        steps = [f"a² + b² = c², so b² = c² {MINUS} a² = {c * c} {MINUS} {a * a} = {ans}."]
        wrong = [(c * c + a * a, "this adds the squares, as if b were the hypotenuse"), ((c - a) ** 2, "this subtracts the sides, then squares"),
                 (c - a, "this subtracts the sides without squaring"), (c * c, "this is c²"), ((c + a) ** 2, "this adds the sides, then squares")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "a": a, "c": c})
    k = rng.choice([2, 3, 5])
    p = rng.randint(2, 5)
    a_sq = p * p * k
    ans = a_sq + b * b
    stem = lead + f"If a = {root_text(p, k)} and b = {b}, what is the value of c²?"
    steps = [f"a² = ({root_text(p, k)})² = {p * p} × {k} = {a_sq}.", f"c² = {a_sq} + {b * b} = {ans}."]
    wrong = [(p * p + b * b, f"this squares {p} but forgets that (√{k})² = {k}"), (p * k + b * b, f"this doesn't square {p}"),
             ((p + b) ** 2, "this adds the numbers in front, then squares"), (2 * p * k + b * b, f"this doubles instead of squaring"),
             (p * p * k * k + b * b, f"this squares {k} too, but (√{k})² is just {k}"), (2 * ans, "this doubles a² + b²")]
    return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "p": p, "k": k, "b": b})


VARIANTS["pythagorean_square"] = {
    "easy": [("c2", 1, 0.5)],
    "medium": [("b2", 1, 0.5)],
    "hard": [("root", 1, 0.5)],
}


# ----------------------------------------------------------------------------- T13. similar triangles -> a tangent


def similar_tangent(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "similar_tangent", level, fmt)
    return retry(_sim_tan, rng, level, fmt, kind)


def _sim_tan(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'give the side lengths of a certain triangle; it's similar to another triangle where certain
    things correspond; find the tangent. If it's hard, write the sides out; if simpler, draw it.' Right triangle
    ABC (right angle at C) is similar to triangle DEF (right angle at F), A, B, C matching D, E, F. Easy: ABC is
    drawn with its sides; find tan D. Medium: the sides are written out; find tan E. Hard: written out, matching
    listed out of order (ABC similar to EFD... with the right angle at C matching D), and only two sides are given."""
    fam = "similar_tangent"
    opp, adj, hyp = scaled_triple(rng)  # BC = opp (across from A), AC = adj, AB = hyp
    k = rng.choice([2, 3, 4])
    if kind == "drawn":
        fig = rt_fig({"leg_l": str(opp), "leg_b": str(adj), "hyp": str(hyp)})
        stem = ("Right triangle ABC shown is similar to triangle DEF, where A, B, and C correspond to D, E, and F, "
                "respectively. What is the value of tan D?")
        ans = Fraction(opp, adj)
        steps = ["Matching angles of similar triangles are equal, so angle D = angle A and tan D = tan A.",
                 f"tan A = opposite ÷ adjacent = BC ÷ AC = {ratio(opp, adj)}."]
        wrong = [(Fraction(adj, opp), "this is tan B (adjacent ÷ opposite)"), (Fraction(opp, hyp), "this is sin A"),
                 (Fraction(adj, hyp), "this is cos A"), (Fraction(opp * k, adj), "this multiplies by a scale factor; ratios don't change")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "opp": opp, "adj": adj, "ask": "D"}, figure=fig, fractions=True)
    if kind == "written":
        stem = (f"Triangle ABC is similar to triangle DEF, where A, B, and C correspond to D, E, and F, respectively. In "
                f"triangle ABC, angle C is a right angle, AB = {hyp}, BC = {opp}, and AC = {adj}. What is the value of tan E?")
        ans = Fraction(adj, opp)
        steps = ["Angle E matches angle B, so tan E = tan B.", f"For angle B, the opposite side is AC and the adjacent side is BC: tan B = {ratio(adj, opp)}."]
        wrong = [(Fraction(opp, adj), "this is tan A (it matches angle D)"), (Fraction(adj, hyp), "this is sin B"),
                 (Fraction(opp, hyp), "this is cos B"), (Fraction(hyp, opp), "this uses the hypotenuse")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "opp": opp, "adj": adj, "ask": "E"}, fractions=True)
    # hard: triangle ABC similar to triangle RST with A->S, B->T, C->R (right angle at C and R); only AB and AC given
    stem = (f"Triangle ABC is similar to triangle RST, where A, B, and C correspond to S, T, and R, respectively. Angle "
            f"C is a right angle, AB = {hyp}, and AC = {adj}. What is the value of tan T?")
    ans = Fraction(adj, opp)
    steps = [f"BC² = {hyp}² {MINUS} {adj}² = {opp * opp}, so BC = {opp}.",
             "Follow the order: A matches S, B matches T, C matches R. So angle T = angle B.",
             f"tan B = AC ÷ BC = {ratio(adj, opp)}."]
    wrong = [(Fraction(opp, adj), "this is tan A, which matches angle S"), (Fraction(adj, hyp), "this is sin B"),
             (Fraction(opp, hyp), "this is cos B"), (Fraction(adj, hyp - adj), "this uses AB − AC in place of BC")]
    return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "opp": opp, "adj": adj, "hyp": hyp, "ask": "T"}, fractions=True)


VARIANTS["similar_tangent"] = {
    "easy": [("drawn", 1, 0.35)],
    "medium": [("written", 1, 0.35)],
    "hard": [("shuffled", 1, 0.35)],
}


# ----------------------------------------------------------------------------- T14. the hypotenuse in the form a√k


def hypotenuse_form(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "hypotenuse_form", level, fmt)
    return retry(_hyp_form, rng, level, fmt, kind)


def _hyp_form(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'give the two legs of the right triangle; the hypotenuse can be written as a coefficient times the
    square root of a letter; figure out the letter. And switch it around, put things in different forms, because
    this comes up.' Easy: the hypotenuse is √k -> k. Medium: the hypotenuse is n√k (n given) -> k, or a√m (m given)
    -> a. Hard: the legs have square roots too, or a leg is asked for in the form n√k."""
    fam = "hypotenuse_form"
    a, b = rng.randint(2, 12), rng.randint(2, 12)
    if a == b:
        return None
    s2 = a * a + b * b
    co, ins = simplify_root(s2)
    lead = f"A right triangle has legs of lengths {a} and {b}. "
    if kind == "root_k":
        if co == 1 and ins == s2 and math.isqrt(s2) ** 2 == s2:
            return None
        stem = lead + "The length of the hypotenuse can be written as √k. What is the value of k?"
        steps = [f"Hypotenuse² = {a}² + {b}² = {s2}, so the hypotenuse is √{s2}.", f"k = {s2}."]
        wrong = [(a + b, "this adds the legs"), ((a + b) ** 2, "this adds the legs, then squares"), (a * b, "this multiplies the legs"),
                 (abs(a * a - b * b), "this subtracts the squares")]
        if co > 1:
            wrong.append((ins, "this simplifies the root and keeps only what's left inside; the form √k keeps everything"))
        if math.isqrt(s2) ** 2 == s2:
            return None
        return titem(fam, level, fmt, kind, stem, s2, steps, wrong, {"kind": kind, "a": a, "b": b})
    if co == 1 or ins == 1:
        return None  # needs a root that simplifies (√80 = 4√5)
    if kind == "inside":
        stem = lead + f"The length of the hypotenuse can be written as {co}√k, where k is an integer. What is the value of k?"
        ans = ins
        steps = [f"Hypotenuse = √({a}² + {b}²) = √{s2}.", f"√{s2} = √({co * co} × {ins}) = {co}√{ins}, so k = {ins}."]
        wrong = [(s2, "this is the number under the root before simplifying"), (co * ins, f"this pulls out {co} but multiplies it back in"),
                 (Fraction(s2, co), f"this divides by {co} instead of {co}²"), (co, f"this is the number in front"),
                 (ins * ins, "this squares the number left under the root")]
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "a": a, "b": b, "co": co})
    if kind == "front":
        stem = lead + f"The length of the hypotenuse can be written as a√{ins}, where a is an integer. What is the value of a?"
        ans = co
        steps = [f"Hypotenuse = √({a}² + {b}²) = √{s2}.", f"√{s2} = √({co * co} × {ins}) = {co}√{ins}, so a = {co}."]
        wrong = [(co * co, f"this is {co}², the perfect square pulled out, not its root"), (Fraction(s2, ins), "this divides out the root but doesn't take the square root"),
                 (s2, "this is the number under the root"), (ins, f"this is the number left under the root")]
        wrong[1] = (Fraction(s2, ins), "this divides out the root but doesn't take the square root")
        smaller = [f for f in range(2, co) if s2 % (f * f) == 0]
        if smaller:
            wrong.append((smaller[-1], f"this pulls out {smaller[-1]}², which isn't the largest perfect square in {s2}"))
        wrong.append((ins, f"this is the number left under the root"))
        return titem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "a": a, "b": b, "ins": ins})
    # hard: the legs have the same root inside; the hypotenuse as n√k -> k
    r = rng.choice([2, 3, 5])
    t2 = (a * a + b * b) * r
    co, ins = simplify_root(t2)
    if co == 1 or ins == 1:
        return None
    stem = (f"A right triangle has legs of lengths {root_text(a, r)} and {root_text(b, r)}. The length of the hypotenuse can "
            f"be written as {co}√k, where k is an integer. What is the value of k?")
    steps = [f"Hypotenuse² = {a * a * r} + {b * b * r} = {t2}.", f"√{t2} = √({co * co} × {ins}) = {co}√{ins}, so k = {ins}."]
    wrong = [(t2, "this is the number under the root before simplifying"), (a * a + b * b, f"this leaves out the factor of {r}"),
             (co * ins, f"this pulls out {co} but multiplies it back in"), (Fraction(t2, co), f"this divides by {co} instead of {co}²"),
             (co, "this is the number in front"), (ins * ins, "this squares the number left under the root")]
    return titem(fam, level, fmt, kind, stem, ins, steps, wrong, {"kind": kind, "a": a, "b": b, "r": r, "co": co})


VARIANTS["hypotenuse_form"] = {
    "easy": [("root_k", 1, 0.6)],
    "medium": [("inside", 1, 0.6), ("front", 1, 0.6)],
    "hard": [("root_legs", 1, 0.6)],
}


TRIG_FAMILIES = {
    "sine_side": sine_side,
    "trig_ratio": trig_ratio,
    "pythagorean_side": pythagorean_side,
    "isosceles_right": isosceles_right,
    "special_angle_trig": special_angle_trig,
    "cosine_side": cosine_side,
    "nested_right_trig": nested_right_trig,
    "equilateral_height": equilateral_height,
    "hypotenuse_expression": hypotenuse_expression,
    "radical_legs_hyp": radical_legs_hyp,
    "inscribed_rectangle": inscribed_rectangle,
    "pythagorean_square": pythagorean_square,
    "similar_tangent": similar_tangent,
    "hypotenuse_form": hypotenuse_form,
}


# ============================================================================= Skill 4: Circles (Sebastian, Dec 21)

CIRC = "Circles"


def citem(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure="", pi=False, passage=""):
    it = item(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, figure=figure, skill=CIRC, pi=pi)
    if it is not None:
        it.passage = passage
    return it


def ctext(fam, level, variant, stem, key, steps, wrong, truth, figure="", passage=""):
    it = text_item(fam, level, variant, stem, key, steps, wrong, truth, figure=figure, skill=CIRC)
    if it is not None:
        it.passage = passage
    return it


def signed_item(fam, level, fmt, variant, stem, answer, steps, mistakes, truth, passage="") -> MathItem | None:
    """A whole-number question whose answer (and wrong answers) can be negative."""
    if answer == 0 or (fmt == "spr" and abs(answer) > 9999):
        return None
    seen, kept = {answer}, []
    for v, why in mistakes:
        if v and v not in seen:
            seen.add(v)
            kept.append((Fraction(v), why))
    if len(kept) < 3:
        return None
    return MathItem(
        fam, CIRC, level, fmt, stem, Fraction(answer), steps, kept, truth=truth, variant=variant, positive_only=False,
        passage=passage,
    )


def shift_sq(var: str, h) -> str:
    """(x − h)² as printed: h = 3 -> '(x − 3)²', −3 -> '(x + 3)²', 0 -> 'x²'."""
    if h == 0:
        return f"{var}²"
    return f"({var} {MINUS if h > 0 else '+'} {num(abs(h))})²"


def circle_eq(h, k, r2) -> str:
    """The standard form, from the center (h, k) and the radius squared."""
    return f"{shift_sq('x', h)} + {shift_sq('y', k)} = {num(r2)}"


def signed_term(c, var: str = "") -> str:
    """' + 6x', ' − x', ' + 9', or '' for 0 (the later terms of an equation)."""
    if c == 0:
        return ""
    size = var if var and abs(c) == 1 else f"{num(abs(c))}{var}"
    return f" {MINUS if c < 0 else '+'} {size}"


def pair(x, y) -> str:
    return f"({num(x)}, {num(y)})"


def coord(rng: random.Random, lo: int = 1, hi: int = 9) -> int:
    return rng.choice([-1, 1]) * rng.randint(lo, hi)


def center_steps(h, k) -> str:
    return f"In (x {MINUS} h)² + (y {MINUS} k)² = r², the center is (h, k), so here it is {pair(h, k)}."


# ----------------------------------------------------------------------------- C1. same center, a different radius


def same_center_circle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "same_center_circle", level, "mcq")
    return retry(_same_center, rng, level, kind)


TIMES = {
    Fraction(2): "twice",
    Fraction(3): "3 times",
    Fraction(4): "4 times",
    Fraction(5): "5 times",
    Fraction(1, 2): "half",
    Fraction(1, 3): "one-third",
    Fraction(1, 4): "one-fourth",
    Fraction(3, 2): "1.5 times",
    Fraction(5, 2): "2.5 times",
}


def _same_center(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give us a circle in standard form; another circle has the same center, but the radius is 3
    times as big, or half as big. Which equation represents it? The trick is that it equals r squared: figure out r,
    double that, then square it.' Easy: 2-5 times. Medium: half, a third, a fourth. Hard: r² isn't a perfect square
    (the radius is √7), or the radius is 1.5 or 2.5 times as long."""
    fam = "same_center_circle"
    h, k = coord(rng), coord(rng)
    if kind == "root":
        r2 = rng.choice([2, 3, 5, 6, 7, 10, 11, 13])
        f = Fraction(rng.randint(2, 5))
    else:
        options = {"bigger": (2, 3, 4, 5), "smaller": (Fraction(1, 2), Fraction(1, 3), Fraction(1, 4)),
                   "mixed": (Fraction(3, 2), Fraction(5, 2))}[kind]
        f = Fraction(rng.choice(options))
        r = rng.randint(2, 9) if kind == "bigger" else f.denominator * rng.randint(2, 5)
        if r == f:
            return None
        r2 = r * r
    new = f * f * r2
    passage = circle_eq(h, k, r2)
    stem = ("The given equation represents circle A in the xy-plane. Circle B has the same center as circle A, and the "
            f"radius of circle B is {TIMES[f]} the radius of circle A. Which equation represents circle B?")
    key = circle_eq(h, k, new)
    fs = num(f)
    wrong = [(circle_eq(h, k, f * r2), f"this multiplies r² by {fs}; the radius is what gets multiplied, and then it is squared")]
    if kind == "root":
        steps = [f"r² = {r2}, so the radius of circle A is √{r2}.", f"Radius of circle B: {fs}√{r2}.",
                 f"Square it: ({fs}√{r2})² = {num(f * f)} × {r2} = {num(new)}. The center stays the same."]
        wrong += [(circle_eq(h, k, (f * r2) ** 2), f"this uses {r2} as the radius, but {r2} is r²"),
                  (circle_eq(h, k, f * f + r2), f"this adds {fs}² instead of multiplying by it")]
    else:
        steps = [f"r² = {num(r2)}, so the radius of circle A is {r}.", f"Radius of circle B: {fs} × {r} = {num(f * r)}.",
                 f"Square it: {num(f * r)}² = {num(new)}. The center stays the same."]
        wrong.append((circle_eq(h, k, f * r), "this is the new radius, but it was never squared"))
    wrong.append((circle_eq(-h, -k, new), "the radius is right, but the signs of the center are flipped, so the center moved"))
    wrong = [w for w in wrong if w[0] != passage]
    return ctext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "f": f}, passage=passage)


VARIANTS["same_center_circle"] = {
    "easy": [("bigger", 1, 0.0)],
    "medium": [("smaller", 1, 0.0)],
    "hard": [("root", 1, 0.0), ("mixed", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C2. radius and diameter


def radius_diameter(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "radius_diameter", level, fmt)
    return retry(_rad_dia, rng, level, fmt, kind)


def _rad_dia(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a circle has a certain diameter; what's the radius, or vice versa.' Easy: that. Medium: the two are
    in different units (feet and inches). Hard: both are expressions in x, and the question asks for the radius."""
    fam = "radius_diameter"
    if kind in ("d_to_r", "r_to_d"):
        u = rng.choice(UNITS)
        r = rng.randint(4, 60)
        d = 2 * r
        given, want, g, ans = ("diameter", "radius", d, r) if kind == "d_to_r" else ("radius", "diameter", r, d)
        stem = f"A circle has a {given} of {g} {u}. " + ask(fmt, f"{want} of the circle", u)
        if want == "radius":
            steps = [f"The radius is half the diameter: {d} ÷ 2 = {r}."]
            wrong = [(2 * d, "this doubles the diameter instead of halving it"), (Fraction(r, 2), "this halves twice"),
                     (d, "this is the diameter"), (4 * d, "this doubles twice instead of halving once")]
        else:
            steps = [f"The diameter is twice the radius: 2 × {r} = {d}."]
            wrong = [(Fraction(r, 2), "this halves the radius instead of doubling it"), (r, "this is the radius"),
                     (4 * r, "this doubles twice"), (r * r, "this squares the radius")]
        return citem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "given": g})
    if kind == "ft_to_in":
        d = rng.randint(3, 15)
        stem = f"A circle has a diameter of {d} feet. What is the radius of the circle, in inches? (1 foot = 12 inches)"
        steps = [f"Diameter in inches: {d} × 12 = {12 * d}.", f"Radius: {12 * d} ÷ 2 = {6 * d} inches."]
        wrong = [(12 * d, "this is the diameter in inches"), (24 * d, "this doubles the diameter instead of halving it"),
                 (Fraction(d, 2), "this is the radius in feet"), (2 * d, "this doubles the diameter and leaves it in feet"),
                 (3 * d, "this halves twice")]
        return citem(fam, level, fmt, kind, stem, 6 * d, steps, wrong, {"kind": kind, "given": d})
    if kind == "in_to_ft":
        d = rng.randint(2, 15)
        r = 6 * d
        stem = f"A circle has a radius of {r} inches. What is the diameter of the circle, in feet? (1 foot = 12 inches)"
        steps = [f"Diameter: 2 × {r} = {2 * r} inches.", f"In feet: {2 * r} ÷ 12 = {d}."]
        wrong = [(2 * r, "this is the diameter in inches"), (Fraction(d, 2), "this is the radius in feet"),
                 (2 * d, "this doubles twice"), (Fraction(r, 2), "this halves the radius and leaves it in inches"), (r, "this is the given radius")]
        return citem(fam, level, fmt, kind, stem, d, steps, wrong, {"kind": kind, "given": r})
    x, a, b = rng.randint(2, 12), rng.randint(2, 6), rng.randint(1, 12)
    c = rng.randint(2, 2 * a - 1)
    r = a * x - b
    e = 2 * r - c * x  # the diameter is cx + e
    if r < 3 or e <= 0 or r == x or c == a:
        return None
    u = rng.choice(UNITS)
    stem = (f"The radius of a circle is ({a}x {MINUS} {b}) {u}, and the diameter of the same circle is ({c}x + {e}) {u}, where x is a "
            f"constant. What is the radius of the circle, in {u}?")
    diff = 2 * a - c
    steps = [f"Diameter = 2 × radius: {c}x + {e} = 2({a}x {MINUS} {b}) = {2 * a}x {MINUS} {2 * b}.",
             f"{e + 2 * b} = {mm.term(diff)}, so x = {x}.", f"Radius = {a}({x}) {MINUS} {b} = {r}."]
    slip = Fraction(e + b, diff)
    wrong = [(x, "this is the value of x, not the radius"), (2 * r, "this is the diameter"),
             (a * slip - b, f"this doesn't distribute the 2 to the {b}"), (a * x, f"this leaves out the {MINUS} {b}"),
             (a * x + b, f"this adds {b} instead of subtracting it"), (Fraction(r, 2), "this halves the radius")]
    return citem(fam, level, fmt, kind, stem, r, steps, wrong, {"kind": kind, "a": a, "b": b, "c": c, "e": e})


VARIANTS["radius_diameter"] = {
    "easy": [("d_to_r", 1, 0.4), ("r_to_d", 1, 0.4)],
    "medium": [("ft_to_in", 1, 0.4), ("in_to_ft", 1, 0.4)],
    "hard": [("algebra", 1, 0.4)],
}


# ----------------------------------------------------------------------------- C3. an arc -> the whole circle


def arc_fig(angle: int, major: bool = False) -> str:
    """A circle with center O, radii to A and B, and the angle labeled; D is on the major arc when major=True."""
    f = Fig()
    R = 95.0
    f.body.append(f'<circle cx="0" cy="0" r="{R}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    f._see(-R, -R)
    f._see(R, R)
    mid = 90.0
    half = angle / 2
    f.pt("A", *_dir(0, 0, mid + half, R), away=(0, 0), dot=True)
    f.pt("B", *_dir(0, 0, mid - half, R), away=(0, 0), dot=True)
    f.pt("O", 0, 0, away=(0, -1), dot=True)
    if major:
        f.pt("D", *_dir(0, 0, 270, R), away=(0, 0), dot=True)
    f.seg("O", "A").seg("O", "B")
    f.text(0, -34 if angle >= 60 else -58, f"{angle}°")
    return f.svg("A circle with center O and points A and B on the circle")


def arc_circumference(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "arc_circumference", level, fmt)
    return retry(_arc_circ, rng, level, fmt, kind)


def _arc_circ(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a circle has a center and 2 points; the arc has a certain number of degrees and a certain length in
    inches. What is the circumference?' Easy: the arc is 1/n of the circle. Medium: it isn't (80°, 150°). Hard: the
    length given is the major arc's while the degrees are the minor arc's, or the length has π and the question asks
    for the radius."""
    fam = "arc_circumference"
    u = rng.choice(UNITS)
    if kind == "unit":
        a = rng.choice([120, 90, 72, 60, 45, 40, 36, 30])
    elif kind == "major":
        a = rng.choice([60, 72, 80, 90, 100, 120, 135, 140, 144, 150])
    else:
        a = rng.choice([80, 100, 108, 135, 140, 144, 150, 160])
    frac = Fraction(a, 360)
    minor = "The measure of minor arc AB is " + f"{a}°"
    lead = "Points A and B lie on the circle with center O shown. " if kind != "major" else "Points A, B, and D lie on the circle with center O shown. "
    if kind in ("unit", "part"):
        L = frac.numerator * rng.randint(2, 15 if kind == "unit" else 7)
        C = L / frac
        stem = lead + f"{minor}, and the length of minor arc AB is {L} {u}. " + ask(fmt, "circumference of the circle", u)
        steps = [f"The arc is {a}/360 = {num(frac)} of the circle.", f"{num(frac)} × C = {L}, so C = {L} × {num(1 / frac)} = {num(C)} {u}."]
        wrong = [(C / 2, "this uses 180° for the whole circle instead of 360°"), (C - L, "this is the length of the rest of the circle, without arc AB"),
                 (C + L, "this adds the arc to the whole circle"), (2 * C, "this doubles the circumference"),
                 (360, "this is the number of degrees in the circle, not its length")]
        return citem(fam, level, fmt, kind, stem, C, steps, wrong, {"kind": kind, "a": a, "L": L}, figure=arc_fig(a))
    if kind == "major":
        big = 1 - frac
        L = big.numerator * rng.randint(2, 6)
        C = L / big
        stem = lead + f"{minor}, and the length of major arc ADB is {L} {u}. " + ask(fmt, "circumference of the circle", u)
        steps = [f"Major arc ADB measures 360° {MINUS} {a}° = {360 - a}°, which is {num(big)} of the circle.",
                 f"{num(big)} × C = {L}, so C = {L} × {num(1 / big)} = {num(C)} {u}."]
        wrong = [(L / frac, f"this matches the major arc's length with the minor arc's {a}°"), (C - L, "this is the length of minor arc AB"),
                 (C + L, "this adds the arc to the whole circle"), (C / 2, "this is half the circumference"), (2 * C, "this doubles the circumference")]
        return citem(fam, level, fmt, kind, stem, C, steps, wrong, {"kind": kind, "a": a, "L": L}, figure=arc_fig(a, major=True))
    n = 2 * frac  # arc length = 2πr × a/360 = nπr
    r = n.denominator * rng.randint(1, 4)
    L = n * r
    if r < 4 or r > 40:
        return None
    stem = lead + f"{minor}, and the length of minor arc AB is {pi_text(L)} {u}. " + ask(fmt, "radius of the circle", u)
    steps = [f"The arc is {a}/360 = {num(frac)} of the circle.",
             f"Circumference = {pi_text(L)} × {num(1 / frac)} = {pi_text(2 * r)} {u}.", f"2πr = {pi_text(2 * r)}, so r = {r}."]
    wrong = [(2 * r, "this is the diameter"), (Fraction(r, 2), "this halves the radius again"), (L, "this is the arc length without the π"),
             (4 * r, "this doubles the diameter"), (2 * r - L, "this is the rest of the circumference, without the π")]
    return citem(fam, level, fmt, kind, stem, r, steps, wrong, {"kind": kind, "a": a, "L": L}, figure=arc_fig(a))


VARIANTS["arc_circumference"] = {
    "easy": [("unit", 1, 0.35)],
    "medium": [("part", 1, 0.35)],
    "hard": [("major", 1, 0.35), ("pi_radius", 1, 0.35)],
}


# ----------------------------------------------------------------------------- C4. write the equation


def circle_equation(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "circle_equation", level, "mcq")
    return retry(_circle_equation, rng, level, kind)


def _circle_equation(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'it has a radius and it has this center; write out the equation.' Easy: center and radius. Medium:
    center and diameter. Hard: center and a point on the circle, so r² comes from the distance."""
    fam = "circle_equation"
    h, k = coord(rng), coord(rng)
    c = pair(h, k)
    if kind == "point":
        p, q = coord(rng, 1, 7), coord(rng, 1, 7)
        if abs(p) == abs(q):
            return None
        r2 = p * p + q * q
        x, y = h + p, k + q
        stem = (f"In the xy-plane, a circle has its center at {c} and passes through the point {pair(x, y)}. Which equation "
                "represents the circle?")
        steps = [f"r² is the distance squared from the center to the point: ({num(x)} {MINUS} {pn(h)})² + ({num(y)} {MINUS} {pn(k)})² = "
                 f"{p * p} + {q * q} = {r2}.", f"Center {c} and r² = {r2}: {circle_eq(h, k, r2)}."]
        wrong = [(circle_eq(-h, -k, r2), "this flips the signs of the center"),
                 (circle_eq(h, k, (abs(p) + abs(q)) ** 2), "this adds the horizontal and vertical distances and then squares"),
                 (circle_eq(x, y, r2), "this uses the point on the circle as the center"),
                 (circle_eq(h, k, abs(p) + abs(q)), "this adds the horizontal and vertical distances without squaring them")]
        return ctext(fam, level, kind, stem, circle_eq(h, k, r2), steps, wrong, {"kind": kind})
    r = rng.randint(3, 12)
    if kind == "radius":
        stem = f"In the xy-plane, a circle has its center at {c} and a radius of {r}. Which equation represents the circle?"
        steps = [f"Use (x {MINUS} h)² + (y {MINUS} k)² = r² with (h, k) = {c}.", f"r² = {r}² = {r * r}: {circle_eq(h, k, r * r)}."]
        extra = [(circle_eq(h, k, 2 * r), f"this doubles {r} instead of squaring it")]
    else:
        stem = f"In the xy-plane, a circle has its center at {c} and a diameter of {2 * r}. Which equation represents the circle?"
        steps = [f"The radius is {2 * r} ÷ 2 = {r}, so r² = {r * r}.", f"With center {c}: {circle_eq(h, k, r * r)}."]
        extra = [(circle_eq(h, k, 4 * r * r), "this squares the diameter instead of the radius")]
    wrong = [(circle_eq(-h, -k, r * r), "this flips the signs of the center"), *extra,
             (circle_eq(h, k, r), "this uses r on the right side, but the equation needs r²")]
    if kind == "radius":
        wrong.append((circle_eq(-h, -k, r), "this flips the signs of the center and doesn't square the radius"))
    return ctext(fam, level, kind, stem, circle_eq(h, k, r * r), steps, wrong, {"kind": kind})


VARIANTS["circle_equation"] = {
    "easy": [("radius", 1, 0.0)],
    "medium": [("diameter", 1, 0.0)],
    "hard": [("point", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C5. a circle that touches an axis once


def tangent_axis(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "tangent_axis", level, "mcq")
    return retry(_tangent_axis, rng, level, kind)


def _meets(dist, r2) -> int:
    """How many times a circle meets a line that is dist from its center."""
    return 1 if dist * dist == r2 else 2 if dist * dist < r2 else 0


def _tangent_axis(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'which of the following equations represents a circle that intersects the y-axis at exactly 1 point?
    Or the x-axis.' The radius must equal the distance from the center to that axis. Easy: one center, four values of
    r². Medium: four different centers. Hard: exactly 1 point on one axis and exactly 2 on the other."""
    fam = "tangent_axis"
    axis = rng.choice(["x", "y"])
    other = "y" if axis == "x" else "x"

    def eq(near, far, r2) -> str:
        """near = the center's distance (with sign) from the asked axis."""
        return circle_eq(near, far, r2) if axis == "y" else circle_eq(far, near, r2)

    def cen(near, far) -> str:
        return pair(near, far) if axis == "y" else pair(far, near)

    times = {0: "0 points", 1: "exactly 1 point", 2: "2 points"}

    def why(near, far, r2) -> str:
        r = math.isqrt(r2)
        rad_txt = str(r) if r * r == r2 else f"√{r2}"
        s = (f"its center {cen(near, far)} is {abs(near)} from the {axis}-axis and its radius is {rad_txt}, so it meets the "
             f"{axis}-axis at {times[_meets(near, r2)]}")
        if kind == "both" and _meets(near, r2) == 1:
            s += f", but it meets the {other}-axis at {times[_meets(far, r2)]}"
        return s

    n, f = coord(rng, 2, 9), coord(rng, 2, 9)
    if abs(n) == abs(f):
        return None
    if kind == "same":
        cands = [(n, f, f * f), (n, f, abs(n)), (n, f, 4 * n * n), (n, f, n * n + f * f)]
    elif kind == "centers":
        pts = [(coord(rng, 2, 9), coord(rng, 2, 9)) for _ in range(3)]
        if len({(n, f), *pts}) < 4 or any(abs(a) == abs(b) for a, b in pts):
            return None
        (a, b), (c, d), (e, g) = pts
        cands = [(a, b, b * b), (c, d, abs(c)), (e, g, 4 * e * e)]
    else:
        if abs(f) > abs(n):  # the circle must reach past the other axis
            n, f = f, n
        m = coord(rng, abs(n) + 1, abs(n) + 4)
        cands = [(f, n, n * n), (n, m, n * n), (n, f, abs(n)), (n, f, n * n + f * f)]
    wrong = [(eq(*c), why(*c)) for c in cands
             if not (_meets(c[0], c[2]) == 1 and (kind != "both" or _meets(c[1], c[2]) == 2))]
    ask_txt = f"intersects the {axis}-axis at exactly 1 point"
    if kind == "both":
        ask_txt += f" and the {other}-axis at exactly 2 points"
    stem = f"Which of the following equations represents a circle in the xy-plane that {ask_txt}?"
    steps = [f"A circle meets the {axis}-axis at exactly 1 point when its radius equals the distance from its center to the {axis}-axis.",
             f"The distance to the {axis}-axis is the size of the center's {other}-coordinate.",
             f"{eq(n, f, n * n)} has center {cen(n, f)}, which is {abs(n)} from the {axis}-axis, and radius √{n * n} = {abs(n)}. They match."]
    if kind == "both":
        steps.append(f"The center is {abs(f)} from the {other}-axis, less than the radius {abs(n)}, so it crosses the {other}-axis at 2 points.")
    return ctext(fam, level, kind, stem, eq(n, f, n * n), steps, wrong, {"kind": kind, "axis": axis})


VARIANTS["tangent_axis"] = {
    "easy": [("same", 1, 0.0)],
    "medium": [("centers", 1, 0.0)],
    "hard": [("both", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C6. the other end of a diameter


def diameter_endpoint(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "diameter_endpoint", level, "mcq")
    return retry(_diam_end, rng, level, kind)


def _diam_end(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'it gives the equation of a circle and a point that lies on it; if that point and another point are
    the ends of a diameter, what are the coordinates of the other point?' The center is the midpoint. Easy: the point
    is straight across or straight up from the center. Medium: the diameter is on a slant. Hard: the equation is
    multiplied out, so the center comes from completing the square."""
    fam = "diameter_endpoint"
    h, k = coord(rng), coord(rng)
    if kind == "straight":
        r = coord(rng, 2, 9)
        p, q = (r, 0) if rng.random() < 0.5 else (0, r)
    else:
        p, q = coord(rng, 1, 8), coord(rng, 1, 8)
        if abs(p) == abs(q):
            return None
    r2 = p * p + q * q
    x, y = h + p, k + q
    ox, oy = h - p, k - q
    if (x, y) == (0, 0):
        return None
    if kind == "expanded":
        passage = f"x² + y²{signed_term(-2 * h, 'x')}{signed_term(-2 * k, 'y')} = {num(r2 - h * h - k * k)}"
        first = f"Complete the square: {circle_eq(h, k, r2)}, so the center is {pair(h, k)}."
    else:
        passage = circle_eq(h, k, r2)
        first = f"The center is {pair(h, k)}."
    stem = (f"The given equation represents a circle in the xy-plane. The point P{pair(x, y)} lies on the circle. If PQ is a diameter "
            "of the circle, what are the coordinates of point Q?")
    steps = [first + " It is the midpoint of the diameter.",
             f"From P to the center, x changes by {num(-p)} and y changes by {num(-q)}.",
             f"Make the same move again: Q = ({num(h)} {'+' if p < 0 else MINUS} {abs(p)}, {num(k)} {'+' if q < 0 else MINUS} {abs(q)}) = {pair(ox, oy)}."]
    wrong = [
        (pair(h, k), "this is the center, halfway to Q"),
        (pair(-2 * h - x, -2 * k - y), "this flips the signs of the center first"),
        (pair(-x, -y), "this flips the signs of P, which only works when the center is the origin"),
        (pair(x + p, y + q), "this moves away from the center instead of through it"),
    ]
    if p and q:
        wrong += [(pair(ox, y), "this changes only the x-coordinate"), (pair(x, oy), "this changes only the y-coordinate")]
    return ctext(fam, level, kind, stem, pair(ox, oy), steps, wrong, {"kind": kind, "P": (x, y)}, passage=passage)


VARIANTS["diameter_endpoint"] = {
    "easy": [("straight", 1, 0.0)],
    "medium": [("slant", 1, 0.0)],
    "hard": [("expanded", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C7. x² + y² + ax + by + c = 0


def general_form_constant(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "general_form_constant", level, fmt)
    return retry(_general_form, rng, level, fmt, kind)


def _general_form(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'a circle has a center at a certain point and a certain radius. If the equation is in the form
    x² + y² + ax + by + c = 0, what is the value of one of a, b, and c?' Easy: a or b. Medium: c. Hard: c, with a point
    on the circle in place of the radius."""
    fam = "general_form_constant"
    h, k = coord(rng, 2, 9), coord(rng, 2, 9)
    r = rng.randint(2, 12)
    r2 = r * r
    given = f"a radius of {r}"
    if kind == "c_point":
        p, q = coord(rng, 1, 7), coord(rng, 1, 7)
        r2 = p * p + q * q
        given = f"passes through the point {pair(h + p, k + q)}"
    want = rng.choice("ab") if kind == "ab" else "c"
    stem = (f"In the xy-plane, a circle has its center at {pair(h, k)} and {given}. The equation of the circle can be written as "
            f"x² + y² + ax + by + c = 0, where a, b, and c are constants. What is the value of {want}?")
    std = circle_eq(h, k, r2)
    c = h * h + k * k - r2
    truth = {"kind": kind, "want": want}
    if want in "ab":
        v, var = (h, "x") if want == "a" else (k, "y")
        steps = [f"Standard form: {std}.", f"{shift_sq(var, v)} = {var}²{signed_term(-2 * v, var)} + {v * v}, so {want} = {num(-2 * v)}."]
        wrong = [(2 * v, "this has the wrong sign"), (-v, "this forgets to double the middle term"),
                 (v, "this is the center's coordinate"), (v * v, f"this is the constant from the square, not the number in front of {var}")]
        return signed_item(fam, level, fmt, kind, stem, -2 * v, steps, wrong, truth)
    steps = [f"Standard form: {std}." if kind == "c" else f"r² = {pn(p)}² + {pn(q)}² = {r2}, so the standard form is {std}.",
             f"Multiply out: the constants on the left are {h * h} and {k * k}.",
             f"Move r² to the left: c = {h * h} + {k * k} {MINUS} {r2} = {num(c)}."]
    wrong = [(h * h + k * k, "this leaves out r²"), (h * h + k * k + r2, "this adds r² instead of subtracting it"), (-c, "this has the wrong sign"),
             (-r2, "this leaves out the constants that come from multiplying out the squares")]
    if kind == "c":
        wrong.insert(2, (h * h + k * k - r, "this subtracts r instead of r²"))
    return signed_item(fam, level, fmt, kind, stem, c, steps, wrong, truth)


VARIANTS["general_form_constant"] = {
    "easy": [("ab", 1, 0.35)],
    "medium": [("c", 1, 0.35)],
    "hard": [("c_point", 1, 0.35)],
}


# ----------------------------------------------------------------------------- C8. a right angle at the center


def center_right_fig() -> str:
    """A circle with center P, radii PA and PB at a right angle, and segment AB."""
    f = Fig()
    R = 100.0
    f.body.append(f'<circle cx="0" cy="0" r="{R}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    f._see(-R, -R)
    f._see(R, R)
    f.pt("A", *_dir(0, 0, 35, R), away=(0, 0), dot=True)
    f.pt("B", *_dir(0, 0, 125, R), away=(0, 0), dot=True)
    f.pt("P", 0, 0, away=(0, -1), dot=True)
    f.seg("P", "A").seg("P", "B").seg("A", "B").right("P", "A", "B")
    return f.svg("A circle with center P and a right angle APB")


def center_right_angle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "center_right_angle", level, "mcq")
    return retry(_center_right, rng, level, kind)


def _center_right(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'a circle has center (h, k). There are 2 points on the circle, and one of them is (h + whatever, k +
    whatever). They make a right angle with the center. What is the length from one point to the other? You do the
    Pythagorean theorem twice.' r² = p² + q², then AB² = r² + r². Easy: drawn, and r is whole. Medium: r isn't whole.
    Hard: the numbers added to h and k are square roots."""
    fam = "center_right_angle"
    if kind == "triple":
        a, b, _ = scaled_triple(rng)
        p2, q2, pt, qt = a * a, b * b, str(a), str(b)
    elif kind == "whole":
        a, b = rng.sample(range(1, 10), 2)
        p2, q2, pt, qt = a * a, b * b, str(a), str(b)
        if math.isqrt(p2 + q2) ** 2 == p2 + q2:
            return None
    else:
        p2, q2 = rng.sample([2, 3, 5, 6, 7, 10, 11, 13, 14, 15, 17, 19], 2)
        pt, qt = f"√{p2}", f"√{q2}"
    r2 = p2 + q2
    root = lambda n: root_text(*simplify_root(n))  # noqa: E731
    key = root(2 * r2)
    stem = ("In the xy-plane, a circle has its center at P(h, k), and points A and B lie on the circle"
            f"{', as shown' if kind == 'triple' else ''}. The coordinates of point A are (h + {pt}, k + {qt}), and angle APB is a right "
            "angle. What is the length of segment AB?")
    squares = f"{pt}² + {qt}²" if kind != "roots" else f"({pt})² + ({qt})²"
    r_txt = root(r2)
    steps = [f"PA is a radius: PA² = {squares} = {p2} + {q2} = {r2}.", f"PB is also a radius, so PB² = {r2}.",
             f"Angle APB is a right angle, so AB² = {r2} + {r2} = {2 * r2}.",
             f"AB = √{2 * r2}" + (f" = {key}." if key != f"√{2 * r2}" else ".")]
    wrong = [(r_txt, "this is the radius PA; it stops after the first Pythagorean theorem"),
             (root(4 * r2), "this is the diameter, but AB doesn't pass through the center"),
             (root(3 * r2), "this multiplies the radius by √3 instead of √2"),
             (num(2 * r2), "this is AB², before the square root")]
    return ctext(fam, level, kind, stem, key, steps, wrong, {"kind": kind, "p2": p2, "q2": q2},
                 figure=center_right_fig() if kind == "triple" else "")


VARIANTS["center_right_angle"] = {
    "easy": [("triple", 1, 0.0)],
    "medium": [("whole", 1, 0.0)],
    "hard": [("roots", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C9. the radius from the equation


def radius_from_equation(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "radius_from_equation", level, fmt)
    return retry(_radius_eq, rng, level, fmt, kind)


def _radius_eq(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'give the equation of a circle regularly and figure out the radius: square root what's on the right
    of the equals.' Easy: that. Medium: the diameter. Hard: the equation is multiplied out, so complete the squares."""
    fam = "radius_from_equation"
    h, k = coord(rng), coord(rng)
    r = rng.randint(3, 14)
    r2 = r * r
    want = "diameter" if kind == "diameter" else "radius"
    stem = f"The given equation represents a circle in the xy-plane. What is the {want} of the circle?"
    truth = {"kind": kind}
    if kind != "expanded":
        steps = [f"The right side of the equation is r², so r² = {r2} and r = {r}."]
        if kind == "radius":
            wrong = [(r2, "this is r², before the square root"), (Fraction(r2, 2), "this divides by 2 instead of taking the square root"),
                     (2 * r, "this is the diameter"), (abs(h), "this comes from the center, not the radius"), (abs(k), "this comes from the center, not the radius")]
            return citem(fam, level, fmt, kind, stem, r, steps, wrong, truth, passage=circle_eq(h, k, r2))
        steps.append(f"Diameter = 2 × {r} = {2 * r}.")
        wrong = [(r, "this is the radius"), (r2, "this is r²"), (2 * r2, "this doubles r² instead of r"), (Fraction(r2, 2), "this halves r²"),
                 (4 * r, "this doubles twice")]
        return citem(fam, level, fmt, kind, stem, 2 * r, steps, wrong, truth, passage=circle_eq(h, k, r2))
    e = r2 - h * h - k * k
    if e == 0:
        return None
    passage = f"x² + y²{signed_term(-2 * h, 'x')}{signed_term(-2 * k, 'y')} = {num(e)}"
    steps = [f"Complete the squares: half of {num(-2 * h)} is {num(-h)}, and half of {num(-2 * k)} is {num(-k)}.",
             f"Add {h * h} and {k * k} to both sides: {circle_eq(h, k, r2)}.", f"r² = {r2}, so r = {r}."]
    wrong = [(r2, "this is r², before the square root"), (2 * r, "this is the diameter"),
             (e, "this is the right side before completing the squares"), (h * h + k * k, "this is only what gets added to both sides"),
             (abs(h) + abs(k), "this adds the center's coordinates")]
    root = math.isqrt(e) if e > 0 else 0
    if root * root == e:
        wrong.insert(0, (root, f"this takes the square root of {e} without completing the squares"))
    return citem(fam, level, fmt, kind, stem, r, steps, wrong, truth, passage=passage)


VARIANTS["radius_from_equation"] = {
    "easy": [("radius", 1, 0.4)],
    "medium": [("diameter", 1, 0.4)],
    "hard": [("expanded", 1, 0.4)],
}


# ============================================================================= Circles, batch 2 (Sebastian, Dec 21)


def expanded_eq(h, k, r2) -> str:
    """x² + y² + ax + by = e, the circle's equation multiplied out."""
    return f"x² + y²{signed_term(-2 * h, 'x')}{signed_term(-2 * k, 'y')} = {num(r2 - h * h - k * k)}"


def pi_frac(v) -> str:
    """A multiple of π as printed: 3/4 -> '3π/4', 1/9 -> 'π/9', 2 -> '2π'."""
    v = Fraction(v)
    top = PI if abs(v.numerator) == 1 else f"{abs(v.numerator)}{PI}"
    return (MINUS if v < 0 else "") + (top if v.denominator == 1 else f"{top}/{v.denominator}")


def rads(d) -> str:
    """Degrees -> radians as printed: 135 -> '3π/4'."""
    return pi_frac(Fraction(d, 180))


WAYS = {"up": (0, 1), "down": (0, -1), "right": (1, 0), "left": (-1, 0)}


def shift_note(way: str, n: int) -> str:
    """Why the sign inside the parentheses looks backward."""
    var, axis = ("y", "k") if way in ("up", "down") else ("x", "h")
    change = "adds" if way in ("up", "right") else "subtracts"
    prep = "to" if change == "adds" else "from"
    return f"Shifting {way} {n} {change} {n} {prep} the center's {var}-coordinate, and the equation has {var} {MINUS} {axis}, so the sign inside is the opposite."


def _shift_words(moves) -> str:
    return " and ".join(f"{way} {n} {'unit' if n == 1 else 'units'}" for way, n in moves)


# ----------------------------------------------------------------------------- C10. shift a circle


def shift_circle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "shift_circle", level, "mcq")
    return retry(_shift_circle, rng, level, kind)


def _shift_circle(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'an equation of a circle, and the circle gets shifted up, down, left, or right. The trick: shifting up,
    you think of adding to the y, but you're actually subtracting because it's y minus k.' Easy: one direction. Medium:
    two directions. Hard: two directions, and the equation is multiplied out."""
    fam = "shift_circle"
    h, k, r2 = coord(rng), coord(rng), rng.randint(2, 12) ** 2
    moves = [(rng.choice(["up", "down"]), rng.randint(1, 9)), (rng.choice(["left", "right"]), rng.randint(1, 9))]
    rng.shuffle(moves)
    if kind == "one":
        moves = moves[:1]
    dx = sum(WAYS[w][0] * n for w, n in moves)
    dy = sum(WAYS[w][1] * n for w, n in moves)
    passage = expanded_eq(h, k, r2) if kind == "expanded" else circle_eq(h, k, r2)
    stem = (f"The given equation represents circle A in the xy-plane. Circle B is obtained by shifting circle A {_shift_words(moves)}. "
            "Which equation represents circle B?")
    H, K = h + dx, k + dy
    key = circle_eq(H, K, r2)
    steps = [f"Complete the squares: {circle_eq(h, k, r2)}."] if kind == "expanded" else []
    steps += [f"The center of circle A is {pair(h, k)}.", f"After the shift, the center is {pair(H, K)}. The radius doesn't change."]
    steps.append(shift_note(*moves[0]))
    if kind == "one":
        way, n = moves[0]
        sign = "+" if dx + dy > 0 else MINUS
        wrong = [(circle_eq(h - dx, k - dy, r2), f"this puts {sign} {n} inside the parentheses, which moves the circle the opposite way"),
                 (circle_eq(h + dy, k + dx, r2), f"this shifts in the {'x' if dy else 'y'}-direction instead"),
                 (circle_eq(h - dy, k - dx, r2), f"this changes the {'x' if dy else 'y'}-part, but shifting {way} changes the {'y' if dy else 'x'}-part"),
                 (circle_eq(h, k, r2 + n), f"this adds {n} to r², which changes the size and not the position")]
    else:
        wrong = [(circle_eq(h - dx, k - dy, r2), "this moves both directions the opposite way"),
                 (circle_eq(H, k - dy, r2), "the x-part is right, but the y-part moves the opposite way"),
                 (circle_eq(h - dx, K, r2), "the y-part is right, but the x-part moves the opposite way"),
                 (circle_eq(h + dy, k + dx, r2), "this mixes up the horizontal and vertical shifts")]
    wrong = [w for w in wrong if w[0] != passage]
    return ctext(fam, level, kind, stem, key, steps, wrong, {"kind": kind}, passage=passage)


VARIANTS["shift_circle"] = {
    "easy": [("one", 1, 0.0)],
    "medium": [("two", 1, 0.0)],
    "hard": [("expanded", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C11. shift it and change the radius


def shift_resize_circle(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "shift_resize_circle", level, "mcq")
    return retry(_shift_resize, rng, level, kind)


def _shift_resize(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'similar to before: a shift in the circle and the radius is changing. What equation defines the new
    one?' Easy: one shift, the radius 2-4 times as long. Medium: two shifts, half or a third of the radius, or some
    units longer. Hard: the same with the equation multiplied out."""
    fam = "shift_resize_circle"
    h, k = coord(rng), coord(rng)
    moves = [(rng.choice(["up", "down"]), rng.randint(1, 9)), (rng.choice(["left", "right"]), rng.randint(1, 9))]
    rng.shuffle(moves)
    if kind == "one":
        moves = moves[:1]
    dx = sum(WAYS[w][0] * n for w, n in moves)
    dy = sum(WAYS[w][1] * n for w, n in moves)
    how = "times" if kind == "one" else rng.choice(["times", "more"])
    if how == "times":
        f = Fraction(rng.choice([2, 3, 4])) if kind != "two" else Fraction(1, rng.choice([2, 3]))
        r = rng.randint(2, 7) if f > 1 else f.denominator * rng.randint(2, 5)
        new = f * r
        words = f"the radius of circle B is {TIMES[f]} the radius of circle A"
        step = f"{num(f)} × {r} = {num(new)}"
        slip = (f * r * r, f"the shift is right, but this multiplies r² by {num(f)} instead of multiplying the radius")
    else:
        r, m = rng.randint(2, 8), rng.randint(2, 5)
        new = Fraction(r + m)
        words = f"the radius of circle B is {m} units longer than the radius of circle A"
        step = f"{r} + {m} = {num(new)}"
        slip = (Fraction(r * r + m), f"the shift is right, but this adds {m} to r² instead of to the radius")
    r2, new2 = r * r, new * new
    H, K = h + dx, k + dy
    passage = expanded_eq(h, k, r2) if kind == "expanded" else circle_eq(h, k, r2)
    stem = (f"The given equation represents circle A in the xy-plane. The center of circle B is the center of circle A shifted "
            f"{_shift_words(moves)}, and {words}. Which equation represents circle B?")
    steps = [f"Complete the squares: {circle_eq(h, k, r2)}."] if kind == "expanded" else []
    steps += [f"Circle A has center {pair(h, k)} and radius {r}.", f"The new center is {pair(H, K)}.",
              f"The new radius is {step}, so r² = {num(new2)}: {circle_eq(H, K, new2)}."]
    wrong = [(circle_eq(h - dx, k - dy, new2), "the radius is right, but the center moves the opposite way"),
             (circle_eq(H, K, slip[0]), slip[1]),
             (circle_eq(H, K, new), "this uses the new radius without squaring it"),
             (circle_eq(h - dx, k - dy, slip[0]), "the center moves the opposite way, and r² is changed instead of the radius")]
    return ctext(fam, level, kind, stem, circle_eq(H, K, new2), steps, wrong, {"kind": kind}, passage=passage)


VARIANTS["shift_resize_circle"] = {
    "easy": [("one", 1, 0.0)],
    "medium": [("two", 1, 0.0)],
    "hard": [("expanded", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C12. an angle in radians


NICE_DEG = [d for d in range(10, 180, 2) if Fraction(d, 180).denominator in (3, 4, 5, 6, 9, 10, 12, 15, 18)]


def radian_wrong(d, extra=()) -> list[tuple[str, str]]:
    """Wrong radian choices for an angle of d degrees; extra = (degrees, reason) pairs that come first."""
    v = Fraction(d, 180)
    out = [(rads(e), why) for e, why in extra]
    return out + [(pi_frac(v / 2), "this divides by 360 instead of 180"), (pi_frac(2 * v), "this divides by 90 instead of 180"),
                  (pi_frac(1 / v), "this flips the fraction: 180 goes on the bottom")]


def linear_pair_fig(d: int) -> str:
    """Line AC through O with ray OB; angle AOB is labeled."""
    f = Fig()
    f.pt("O", 0, 0, away=(0, -1), dot=True)
    f.pt("A", -120, 0, away=(-119, -1)).pt("C", 120, 0, away=(119, -1))
    f.pt("B", *_dir(0, 0, 180 - d, 115), away=(0, 0))
    f.seg("A", "C").seg("O", "B").angle("O", "A", "B", f"{d}°", r=34 if d >= 60 else 62)
    return f.svg("Ray OB from point O on line segment AC")


def angle_radians(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "angle_radians", level, "mcq")
    return retry(_angle_radians, rng, level, kind)


def _angle_radians(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'a certain thing makes a certain angle, and we're trying to find the other angle, or it could be the
    same angle, but in radians, not degrees.' Easy: the same angle. Medium: the other angle on a line, or the other
    acute angle of a right triangle. Hard: the third angle of a triangle, with one angle in degrees and one in radians."""
    fam = "angle_radians"
    fig = ""
    if kind == "same":
        d = rng.choice(NICE_DEG)
        stem = f"The measure of angle A is {d}°. What is the measure of angle A, in radians?"
        steps = [f"Multiply by π/180: {d} × π/180 = {rads(d)}."]
        wrong = radian_wrong(d, [(180 - d, f"this converts 180° {MINUS} {d}°, a different angle")] if d != 90 else [])
    elif kind == "line":
        g = rng.choice([x for x in NICE_DEG if 25 <= x <= 155 and x != 90])
        d = 180 - g
        fig = linear_pair_fig(g)
        stem = f"In the figure shown, point O lies on line segment AC, and the measure of angle AOB is {g}°. What is the measure of angle BOC, in radians?"
        steps = [f"Angles on a line add to 180°: 180° {MINUS} {g}° = {d}°.", f"In radians: {d} × π/180 = {rads(d)}."]
        wrong = radian_wrong(d, [(g, "this is angle AOB in radians, not angle BOC")])
    elif kind == "right":
        g = rng.choice([x for x in range(10, 81, 2) if Fraction(90 - x, 180).denominator in (3, 5, 6, 9, 10, 12, 15, 18) and x != 45])
        d = 90 - g
        stem = f"In right triangle ABC, angle C is a right angle and the measure of angle A is {g}°. What is the measure of angle B, in radians?"
        steps = [f"The acute angles of a right triangle add to 90°: 90° {MINUS} {g}° = {d}°.", f"In radians: {d} × π/180 = {rads(d)}."]
        wrong = radian_wrong(d, [(g, "this is angle A in radians, not angle B"), (180 - g, "this subtracts from 180° instead of 90°")])
    else:
        a, b = rng.choice(range(20, 121, 5)), rng.choice([20, 30, 36, 40, 45, 60, 72, 75, 80, 90, 100])
        d = 180 - a - b
        if d < 15 or Fraction(d, 180).denominator > 36 or len({a, b, d}) < 3:
            return None
        stem = f"In triangle ABC, the measure of angle A is {a}° and the measure of angle B is {rads(b)} radians. What is the measure of angle C, in radians?"
        steps = [f"Angle B in degrees: {rads(b)} × 180/π = {b}°.", f"Angle C = 180° {MINUS} {a}° {MINUS} {b}° = {d}°.", f"In radians: {d} × π/180 = {rads(d)}."]
        wrong = radian_wrong(d, [(a + b, "this is the sum of angles A and B"), (180 - a, "this leaves out angle B"), (180 - b, "this leaves out angle A")])
    wrong = [w for w in wrong if w[0] != rads(d)]
    return ctext(fam, level, kind, stem, rads(d), steps, wrong, {"kind": kind}, figure=fig)


VARIANTS["angle_radians"] = {
    "easy": [("same", 1, 0.0)],
    "medium": [("line", 1, 0.0), ("right", 1, 0.0)],
    "hard": [("triangle", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C13. two diameters cut a circle


def two_diameters_fig(small: float) -> str:
    """Diameters AC and BD crossing at the center; arc AB (at the top) is the small one."""
    f = Fig()
    R = 100.0
    f.body.append(f'<circle cx="0" cy="0" r="{R}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    f._see(-R, -R)
    f._see(R, R)
    for name, a in (("A", 90 + small / 2), ("B", 90 - small / 2), ("C", 270 + small / 2), ("D", 270 - small / 2)):
        f.pt(name, *_dir(0, 0, a, R), away=(0, 0), dot=True)
    f.seg("A", "C").seg("B", "D")
    return f.svg("A circle with diameters AC and BD")


PART_WORDS = {
    Fraction(1, 2): "one-half", Fraction(1, 3): "one-third", Fraction(1, 4): "one-fourth", Fraction(1, 5): "one-fifth",
    Fraction(2, 3): "two-thirds", Fraction(3, 4): "three-fourths", Fraction(2, 5): "two-fifths", Fraction(3, 5): "three-fifths",
}


def two_diameters_arc(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "two_diameters_arc", level, fmt)
    return retry(_two_diameters, rng, level, fmt, kind)


def _two_diameters(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'the circle is being cut 2 ways; a small part, shaped like a pizza slice, is half the size of the bigger
    part. It tells us the circumference, and the 2 lines are diameters. Figure out one of the arc lengths, the smaller or
    the bigger.' Easy: one-half, the smaller arc. Medium: one-half to one-fifth, either arc. Hard: two-thirds, two-fifths."""
    fam = "two_diameters_arc"
    u = rng.choice(UNITS)
    options = {"half": [Fraction(1, 2)], "unit": [Fraction(1, n) for n in (2, 3, 4, 5)],
               "part": [Fraction(2, 3), Fraction(3, 4), Fraction(2, 5), Fraction(3, 5)]}[kind]
    f = rng.choice(options)
    p, q = f.numerator, f.denominator
    unit = rng.randint(2, 15 if kind == "half" else 9)
    small, big = p * unit, q * unit
    C = 2 * (small + big)
    want_small = kind == "half" or rng.random() < 0.5
    ans, other, name = (small, big, "AB") if want_small else (big, small, "BC")
    stem = (f"In the circle shown, segments AC and BD are diameters. The circumference of the circle is {C} {u}, and the length of minor arc "
            f"AB is {PART_WORDS[f]} the length of minor arc BC. " + ask(fmt, f"length of minor arc {name}", u))
    steps = ["The diameters make two pairs of equal arcs: AB = CD and BC = DA. So AB + BC is half the circumference.",
             f"AB + BC = {C} ÷ 2 = {C // 2}.",
             f"AB is {p} part{'s' if p > 1 else ''} and BC is {q} parts, so {p + q} parts = {C // 2} and 1 part = {unit}.",
             f"Arc {name} = {p if want_small else q} × {unit} = {ans} {u}."]
    wrong = [(2 * ans, "this splits the whole circumference between the two arcs, but there are four arcs"),
             (other, f"this is the length of arc {'BC' if want_small else 'AB'}"), (Fraction(C, 4), "this treats all four arcs as equal"),
             (C // 2, "this is half the circumference"), (Fraction(ans, 2), "this divides by 2 one extra time"), (unit, "this is only one part")]
    return citem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind, "f": f},
                 figure=two_diameters_fig(float(180 * f / (1 + f))))


VARIANTS["two_diameters_arc"] = {
    "easy": [("half", 1, 0.35)],
    "medium": [("unit", 1, 0.35)],
    "hard": [("part", 1, 0.35)],
}


# ----------------------------------------------------------------------------- C14. a difference between two angles


def angle_difference(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "angle_difference", level, fmt)
    return retry(_angle_difference, rng, level, fmt, kind)


def _angle_difference(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'the difference between the measure of one angle and another is a certain amount of radians; what is the
    difference in degrees? And vice versa.' Easy: radians to degrees. Medium: degrees to radians. Hard: one angle is given
    in degrees and the difference in radians -> the other angle."""
    fam = "angle_difference"
    d = rng.choice(NICE_DEG)
    a, b = rng.choice([("R", "T"), ("P", "Q"), ("A", "B"), ("J", "K")])
    if kind == "to_deg":
        stem = (f"The measure of angle {a} is {rads(d)} radians greater than the measure of angle {b}. How much greater is the measure of "
                f"angle {a} than the measure of angle {b}, in degrees?")
        steps = [f"Only the difference needs converting: {rads(d)} × 180/π = {d}.", f"Angle {a} is {d}° greater."]
        wrong = [(2 * d, "this multiplies by 360 instead of 180"), (Fraction(d, 2), "this multiplies by 90 instead of 180"),
                 (180 - d, f"this subtracts the difference from 180°"), (180 + d, "this adds 180° to the difference"),
                 (Fraction(32400, d), "this flips the fraction in front of π")]
        return citem(fam, level, fmt, kind, stem, d, steps, wrong, {"kind": kind})
    if kind == "to_rad":
        stem = (f"The measure of angle {a} is {d}° greater than the measure of angle {b}. How much greater is the measure of angle {a} than "
                f"the measure of angle {b}, in radians?")
        steps = [f"Only the difference needs converting: {d} × π/180 = {rads(d)}."]
        wrong = [w for w in radian_wrong(d, [(180 - d, "this subtracts the difference from 180° first")]) if w[0] != rads(d)]
        return ctext(fam, level, kind, stem, rads(d), steps, wrong, {"kind": kind})
    less = rng.random() < 0.5
    g = rng.choice(range(10, 171, 5))
    ans = g - d if less else g + d
    if not 5 <= ans < 180 or ans == d:
        return None
    stem = (f"The measure of angle {b} is {g}°. The measure of angle {a} is {rads(d)} radians {'less' if less else 'greater'} than the measure of "
            f"angle {b}. What is the measure of angle {a}, in degrees?")
    op = MINUS if less else "+"
    steps = [f"Convert the difference: {rads(d)} × 180/π = {d}°.", f"Angle {a} = {g}° {op} {d}° = {ans}°."]
    wrong = [(g + d if less else g - d, f"this {'adds' if less else 'subtracts'} the difference instead"), (d, "this is only the difference, in degrees"),
             (g - 2 * d if less else g + 2 * d, "this multiplies by 360 instead of 180"), (180 - ans, "this subtracts the answer from 180°"),
             (g - Fraction(d, 2) if less else g + Fraction(d, 2), "this multiplies by 90 instead of 180")]
    return citem(fam, level, fmt, kind, stem, ans, steps, wrong, {"kind": kind})


VARIANTS["angle_difference"] = {
    "easy": [("to_deg", 1, 0.4)],
    "medium": [("to_rad", 1, 0.0)],
    "hard": [("other", 1, 0.4)],
}


# ----------------------------------------------------------------------------- C15. what fraction of the circle is an arc


def arc_fraction(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "arc_fraction", level, fmt)
    return retry(_arc_fraction, rng, level, fmt, kind)


def _arc_fraction(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'an arc has a certain arc length and a certain radius. What fraction of the circumference is the length of
    the arc?' Easy: a simple fraction like 1/6. Medium: 5/24. Hard: the area of the circle is given, not the radius."""
    fam = "arc_fraction"
    u = rng.choice(UNITS)
    r = rng.randint(3, 20 if kind != "area" else 12)
    L = rng.randint(2, 2 * r - 1)
    v = Fraction(L, 2 * r)
    if (v.numerator == 1) != (kind == "simple") or v.denominator > 24 or v == Fraction(1, 2) or v > Fraction(5, 6):
        return None
    given = f"a radius of {r} {u}" if kind != "area" else f"an area of {pi_text(r * r)} square {u}"
    stem = (f"A circle has {given}, and an arc on the circle has a length of {pi_text(L)} {u}. The length of the arc is what fraction of the "
            "circumference of the circle?")
    steps = [f"Area = πr² = {pi_text(r * r)}, so r = {r}."] if kind == "area" else []
    steps += [f"Circumference = 2πr = 2π × {r} = {pi_text(2 * r)}.", f"Fraction = {pi_text(L)} ÷ {pi_text(2 * r)} = {ratio(L, 2 * r)}."]
    wrong = [(Fraction(L, r), "this divides by the radius and forgets the 2 in 2πr"), (Fraction(L, 4 * r), "this doubles the circumference"),
             (1 - v, "this is the fraction for the rest of the circle"), (Fraction(L, r * r), "this divides by the area, πr², instead of the circumference")]
    wrong = [w for w in wrong if w[0] < 1]
    it = item(fam, level, fmt, kind, stem, v, steps, wrong, {"kind": kind}, fractions=True, skill=CIRC)
    return it


VARIANTS["arc_fraction"] = {
    "easy": [("simple", 1, 0.35)],
    "medium": [("part", 1, 0.35)],
    "hard": [("area", 1, 0.35)],
}


# ----------------------------------------------------------------------------- C16. inside, on, or outside


def interior_point(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "interior_point", level, "mcq")
    return retry(_interior_point, rng, level, kind)


def _interior_point(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'give an equation of a circle. Which of the points does not lie in the interior, or which does?' A point is
    inside when its distance squared from the center is less than r². Easy: which one is inside. Medium: which one is not
    (it can be exactly on the circle, which isn't the interior). Hard: either one, with the equation multiplied out."""
    fam = "interior_point"
    h, k, r = coord(rng), coord(rng), rng.randint(3, 8)
    r2 = r * r
    want_in = kind == "inside" or (kind == "expanded" and rng.random() < 0.5)
    groups: dict[str, list] = {"in": [], "on": [], "out": []}
    for p in range(-r - 3, r + 4):
        for q in range(-r - 3, r + 4):
            d2 = p * p + q * q
            where = "on" if d2 == r2 else "in" if 0.35 * r2 <= d2 < r2 else "out" if r2 < d2 <= 1.9 * r2 else None
            if where:
                groups[where].append((p, q))

    def tell(p, q) -> str:
        d2 = p * p + q * q
        rel = "less than" if d2 < r2 else "greater than" if d2 > r2 else "equal to"
        spot = "inside the circle" if d2 < r2 else "outside the circle" if d2 > r2 else "on the circle, not in its interior"
        return f"its distance squared from the center is {p * p} + {q * q} = {d2}, {rel} r² = {r2}, so it is {spot}"

    if want_in:
        good = rng.choice(groups["in"])
        bad = [rng.choice(groups["on"])] + rng.sample(groups["out"], 2)
        ask_txt = "lies in the interior of the circle"
    else:
        good = rng.choice(groups[rng.choice(["on", "out"])])
        bad = rng.sample(groups["in"], 3)
        ask_txt = "does NOT lie in the interior of the circle"
    at = lambda pq: pair(h + pq[0], k + pq[1])  # noqa: E731
    passage = expanded_eq(h, k, r2) if kind == "expanded" else circle_eq(h, k, r2)
    steps = [f"Complete the squares: {circle_eq(h, k, r2)}."] if kind == "expanded" else []
    steps += [f"The center is {pair(h, k)} and r² = {r2}. A point is in the interior when its distance squared from the center is less than {r2}.",
              f"For {at(good)}, {tell(*good)}."]
    return ctext(fam, level, kind, f"The given equation represents a circle in the xy-plane. Which of the following points {ask_txt}?",
                 at(good), steps, [(at(b), tell(*b)) for b in bad], {"kind": kind}, passage=passage)


VARIANTS["interior_point"] = {
    "easy": [("inside", 1, 0.0)],
    "medium": [("not_inside", 1, 0.0)],
    "hard": [("expanded", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C17-C18. sine, cosine, tangent in radians

_SIN = {0: "0", 30: "1/2", 45: "√2/2", 60: "√3/2", 90: "1"}
_TAN = {0: "0", 30: "√3/3", 45: "1", 60: "√3"}
FN_WORD = {"sin": "sine", "cos": "cosine", "tan": "tangent"}


def ref_angle(d: int) -> int:
    d %= 360
    return min(d % 180, 180 - d % 180)


def trig_text(fn: str, d: int) -> str | None:
    """The exact value as printed ('−√3/2'), or None where the tangent is undefined."""
    d %= 360
    ref = ref_angle(d)
    if fn == "tan" and ref == 90:
        return None
    size = _SIN[ref] if fn == "sin" else _SIN[90 - ref] if fn == "cos" else _TAN[ref]
    neg = {"sin": d > 180, "cos": 90 < d < 270, "tan": 90 < d < 180 or 270 < d < 360}[fn]
    return (MINUS if neg and size != "0" else "") + size


def quadrant(d: int) -> int:
    return d % 360 // 90 + 1


def trig_wrong(fn: str, d: int, extra=()) -> list[tuple[str, str]]:
    """Wrong values for fn at d degrees: the wrong sign, another function, another special angle."""
    key = trig_text(fn, d)
    out = list(extra)
    if key != "0":
        flipped = key[1:] if key.startswith(MINUS) else MINUS + key
        where = f"in quadrant {quadrant(d)}" if d % 90 else "here"
        out.append((flipped, f"this has the wrong sign: the {FN_WORD[fn]} is {'negative' if key.startswith(MINUS) else 'positive'} {where}"))
    for other in ("sin", "cos", "tan"):
        v = trig_text(other, d)
        if other != fn and v is not None:
            out.append((v, f"this is the {FN_WORD[other]} of the angle"))
    for ref in (30, 60, 45):
        v = trig_text(fn, ref)
        out.append((v, f"this is the {FN_WORD[fn]} of {rads(ref)}"))
    seen, kept = {key}, []
    for v, why in out:
        if v not in seen:
            seen.add(v)
            kept.append((v, why))
    return kept[:4]


def trig_steps(fn: str, name: str, d: int) -> list[str]:
    """From the radian measure to the value: degrees, a turn if needed, reference angle, sign."""
    key = trig_text(fn, d)
    steps = [f"In degrees: {rads(d)} × 180/π = {num(d)}°."]
    e = d % 360
    if e != d:
        turns = abs(d - e) // 360
        steps.append(f"{'Subtract' if d > e else 'Add'} {turns * 360}° ({turns} full turn{'s' if turns > 1 else ''}): the angle ends in the same place as {e}°.")
    ref = ref_angle(e)
    if e % 90 == 0:
        x, y = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[e]
        steps.append(f"On the unit circle, {e}° is the point {pair(x, y)}; cosine is x, sine is y, and tangent is y/x. So {fn} {name} = {key}.")
    elif e < 90:
        steps.append(f"{fn} {e}° = {key}, a special angle.")
    else:
        sign = "negative" if key.startswith(MINUS) else "positive"
        steps.append(f"{e}° is in quadrant {quadrant(e)}, with a reference angle of {ref}°. The {FN_WORD[fn]} is {sign} there, so {fn} {name} = {key}.")
    return steps


def trig_of_radians(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "trig_of_radians", level, "mcq")
    return retry(_trig_radians, rng, level, kind)


OBLIQUE = [120, 135, 150, 210, 225, 240, 300, 315, 330]


def _trig_radians(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'straight up, what is the value of sine, cosine, tangent of a certain radians?' Easy: π/6, π/4, π/3.
    Medium: the other quadrants, and π/2, π, 3π/2. Hard: more than a full turn, or a negative angle."""
    fam = "trig_of_radians"
    fn = rng.choice(["sin", "cos", "tan"])
    if kind == "first":
        d = rng.choice([30, 45, 60])
    elif kind == "around":
        d = rng.choice(OBLIQUE * 2 + [90, 180, 270])
    else:
        d = rng.choice([30, 45, 60, *OBLIQUE]) + rng.choice([360, 360, 720, -360])
    key = trig_text(fn, d)
    if key is None:
        return None
    name = f"({rads(d)})"
    wrong = trig_wrong(fn, d)
    return ctext(fam, level, kind, f"What is the value of {fn} {name}?", key, trig_steps(fn, name, d), wrong, {"kind": kind})


VARIANTS["trig_of_radians"] = {
    "easy": [("first", 1, 0.0)],
    "medium": [("around", 1, 0.0)],
    "hard": [("turns", 1, 0.0)],
}


def angle_multiple_trig(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, _ = pick(rng, "angle_multiple_trig", level, "mcq")
    return retry(_angle_multiple, rng, level, kind)


def _angle_multiple(rng: random.Random, level: str, kind: str) -> MathItem | None:
    """Sebastian: 'one angle has a certain amount of radians. The other angle is however many times bigger or smaller. Find
    its cosine, sine, or tangent: multiply it together and then plug it in.' Easy: 2-6 times, landing on π/6, π/4, or
    π/3. Medium: landing in the other quadrants. Hard: a fraction of the angle, or past a full turn."""
    fam = "angle_multiple_trig"
    fn = rng.choice(["sin", "cos", "tan"])
    a, b = rng.choice([("A", "B"), ("P", "Q"), ("R", "S")])
    if kind == "first":
        d, m = rng.choice([30, 45, 60]), Fraction(rng.randint(2, 6))
    elif kind == "around":
        d, m = rng.choice(OBLIQUE), Fraction(rng.randint(2, 7))
    elif rng.random() < 0.5:
        d, m = rng.choice([30, 45, 60, *OBLIQUE]), Fraction(1, rng.randint(2, 4))
    else:
        d, m = rng.choice([30, 45, 60, *OBLIQUE]) + 360, Fraction(rng.randint(3, 9))
    given = d / m  # degrees of the first angle
    v = given / 180
    if v.denominator > 36 or (m > 1 and v.denominator == 1):
        return None
    words = TIMES.get(m, f"{num(m)} times")
    key = trig_text(fn, d)
    stem = (f"The measure of angle {a} is {pi_frac(v)} radians. The measure of angle {b} is {words} the measure of angle {a}. What is the value of "
            f"{fn} {b}?")
    steps = [f"Angle {b} = {num(m)} × {pi_frac(v)} = {rads(d)} radians."] + trig_steps(fn, b, d)
    extra = []
    if given.denominator == 1 and (int(given) % 30 == 0 or int(given) % 45 == 0) and trig_text(fn, int(given)) is not None:
        extra.append((trig_text(fn, int(given)), f"this is {fn} {a}; the angle was never multiplied"))
    return ctext(fam, level, kind, stem, key, steps, trig_wrong(fn, d, extra), {"kind": kind})


VARIANTS["angle_multiple_trig"] = {
    "easy": [("first", 1, 0.0)],
    "medium": [("around", 1, 0.0)],
    "hard": [("far", 1, 0.0)],
}


# ----------------------------------------------------------------------------- C19. π over a letter


def radian_letter(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "radian_letter", level, fmt)
    return retry(_radian_letter, rng, level, fmt, kind)


def _radian_letter(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'they give us the measure of an angle, and if the measure is π over a letter in radians, where that letter
    is a constant, what is the value of that letter?' Easy: that. Medium: 3π over the letter. Hard: the angle comes from
    another one first (a line or a right triangle)."""
    fam = "radian_letter"
    c = rng.choice("kntw")
    if kind == "pi":
        d = rng.choice([4, 5, 6, 9, 10, 12, 15, 18, 20, 30, 36, 45, 60])
        k = 180 // d
        stem = f"The measure of angle A is {d}°. If the measure of angle A is π/{c} radians, where {c} is a constant, what is the value of {c}?"
        steps = [f"In radians: {d} × π/180 = {d}π/180.", f"Divide the top and bottom by {d}: {rads(d)}, so {c} = {k}."]
        wrong = [(2 * k, "this uses 360 instead of 180"), (Fraction(k, 2), "this uses 90 instead of 180"), (d, "this is the angle in degrees"),
                 (180 - d, "this subtracts from 180 instead of dividing"), (3 * k, "this triples the correct value")][:4]
        return citem(fam, level, fmt, kind, stem, k, steps, wrong, {"kind": kind})
    if kind == "multiple":
        v = Fraction(rng.choice([2, 3, 4, 5, 7]), rng.choice([5, 6, 7, 8, 9, 10, 12, 15, 18, 20]))
        d = v * 180
        n, k = v.numerator, v.denominator
        if n == 1 or d.denominator != 1 or d >= 180:
            return None
        d = int(d)
        stem = f"The measure of angle A is {d}°. If the measure of angle A is {n}π/{c} radians, where {c} is a constant, what is the value of {c}?"
        g = math.gcd(d, 180)
        steps = [f"In radians: {d} × π/180 = {d}π/180.", f"Divide the top and bottom by {g}: {n}π/{k}, so {c} = {k}."]
        wrong = [(2 * k, "this uses 360 instead of 180"), (Fraction(k, 2), "this uses 90 instead of 180"), (Fraction(180, d), f"this leaves out the {n}"),
                 (n * k, f"this multiplies by {n} an extra time"), (d, "this is the angle in degrees"), (Fraction(d, n), f"this divides the degrees by {n}")]
        return citem(fam, level, fmt, kind, stem, k, steps, wrong, {"kind": kind})
    d = rng.choice([10, 12, 15, 18, 20, 30, 36, 60])
    k = 180 // d
    if rng.random() < 0.5:
        whole, g = 180, 180 - d
        lead = f"Angles A and B form a straight line, and the measure of angle A is {g}°."
        why = f"Angles that form a straight line add to 180°: angle B = 180° {MINUS} {g}° = {d}°."
    else:
        whole, g = 90, 90 - d
        lead = f"In right triangle ABC, angle C is a right angle and the measure of angle A is {g}°."
        why = f"The acute angles of a right triangle add to 90°: angle B = 90° {MINUS} {g}° = {d}°."
    stem = f"{lead} If the measure of angle B is π/{c} radians, where {c} is a constant, what is the value of {c}?"
    steps = [why, f"In radians: {d} × π/180 = {rads(d)}, so {c} = {k}."]
    wrong = [(d, "this is angle B in degrees"), (2 * k, "this uses 360 instead of 180"), (Fraction(k, 2), "this uses 90 instead of 180"),
             (g, "this is angle A in degrees"), (Fraction(180, g), "this converts angle A instead of angle B")]
    return citem(fam, level, fmt, kind, stem, k, steps, wrong, {"kind": kind, "whole": whole})


VARIANTS["radian_letter"] = {
    "easy": [("pi", 1, 0.5)],
    "medium": [("multiple", 1, 0.5)],
    "hard": [("other", 1, 0.5)],
}


# ----------------------------------------------------------------------------- C20. the letter in the last term


def circle_letter_constant(rng: random.Random, level: str, fmt: str) -> MathItem:
    kind, fmt = pick(rng, "circle_letter_constant", level, fmt)
    return retry(_circle_letter, rng, level, fmt, kind)


def _circle_letter(rng: random.Random, level: str, fmt: str, kind: str) -> MathItem | None:
    """Sebastian: 'an equation with an x squared term, a y squared term, an x term, a y term, and a last term with a
    coefficient and a letter. Another circle has a certain point on it and the same center, but twice (or whatever) the
    diameter of the first. What is the value of the letter?' Easy: the radius is given. Medium: a point on the circle is
    given. Hard (his): the second circle."""
    fam = "circle_letter_constant"
    h, k = coord(rng, 1, 8), coord(rng, 1, 8)
    m = rng.randint(2, 6)
    c = rng.choice("cdkn")
    S = h * h + k * k
    passage = f"x² + y²{signed_term(-2 * h, 'x')}{signed_term(-2 * k, 'y')} + {m}{c} = 0"
    center = f"Half of {num(-2 * h)} and {num(-2 * k)} with the signs flipped gives the center: {pair(h, k)}."
    f = 1
    if kind == "radius":
        r2 = rng.randint(2, 11) ** 2
        r = math.isqrt(r2)
        stem = f"The given equation represents a circle in the xy-plane, where {c} is a constant. If the radius of the circle is {r}, what is the value of {c}?"
        steps = [center, f"r² = {r}² = {r2}."]
        slips = [(S - r, "this subtracts r instead of r²")]
    else:
        f = rng.choice([2, 3]) if kind == "second" else 1
        p, q = f * coord(rng, 1, 5), f * coord(rng, 1, 5)
        big2 = p * p + q * q
        r2 = big2 // (f * f)
        pt = pair(h + p, k + q)
        dist = f"({num(h + p)} {MINUS} {pn(h)})² + ({num(k + q)} {MINUS} {pn(k)})² = {p * p} + {q * q} = {big2}"
        if kind == "point":
            stem = f"The given equation represents a circle in the xy-plane, where {c} is a constant. If the point {pt} lies on the circle, what is the value of {c}?"
            steps = [center, f"r² = {dist}."]
            slips = [(S - (abs(p) + abs(q)) ** 2, "this adds the two distances before squaring")]
        else:
            stem = (f"The given equation represents circle A in the xy-plane, where {c} is a constant. Circle B has the same center as circle A, and "
                    f"the diameter of circle B is {TIMES[Fraction(f)]} the diameter of circle A. If the point {pt} lies on circle B, what is the value of {c}?")
            steps = [center, f"For circle B, r² = {dist}.",
                     f"Circle B's diameter is {f} times as long, so its radius is too, and its r² is {f}² = {f * f} times as big. For circle A, r² = {big2} ÷ {f * f} = {r2}."]
            slips = [(S - big2, "this uses circle B's r² for circle A"), (S - Fraction(big2, f), f"this divides r² by {f} instead of {f}²"),
                     (S - big2 * f * f, "this makes circle A the bigger circle")]
    total = S - r2
    ans = Fraction(total, m)
    if ans.denominator != 1 or ans == 0:
        return None
    steps.append(f"The last term equals h² + k² {MINUS} r² = {h * h} + {k * k} {MINUS} {r2} = {num(total)}.")
    steps.append(f"{m}{c} = {num(total)}, so {c} = {num(ans)}.")
    wrong = [(v / m if isinstance(v, Fraction) else Fraction(v, m), why) for v, why in slips]
    wrong += [(Fraction(total), f"this is the whole last term, {m}{c}; divide by {m}"), (-ans, "this has the wrong sign"),
              (Fraction(S, m), "this leaves out r²"), (Fraction(S + r2, m), "this adds r² instead of subtracting it"),
              (Fraction(-r2, m), "this leaves out h² + k²")]
    return signed_item(fam, level, fmt, kind, stem, int(ans), steps, [w for w in wrong if w[0].denominator == 1], {"kind": kind}, passage=passage)


VARIANTS["circle_letter_constant"] = {
    "easy": [("radius", 1, 0.35)],
    "medium": [("point", 1, 0.35)],
    "hard": [("second", 1, 0.35)],
}


CIRCLE_FAMILIES = {
    "same_center_circle": same_center_circle,
    "radius_diameter": radius_diameter,
    "arc_circumference": arc_circumference,
    "circle_equation": circle_equation,
    "tangent_axis": tangent_axis,
    "diameter_endpoint": diameter_endpoint,
    "general_form_constant": general_form_constant,
    "center_right_angle": center_right_angle,
    "radius_from_equation": radius_from_equation,
    "shift_circle": shift_circle,
    "shift_resize_circle": shift_resize_circle,
    "angle_radians": angle_radians,
    "two_diameters_arc": two_diameters_arc,
    "angle_difference": angle_difference,
    "arc_fraction": arc_fraction,
    "interior_point": interior_point,
    "trig_of_radians": trig_of_radians,
    "angle_multiple_trig": angle_multiple_trig,
    "radian_letter": radian_letter,
    "circle_letter_constant": circle_letter_constant,
}


# ----------------------------------------------------------------------------- registration

AREA_FAMILIES = {
    "rect_measures": rect_measures,
    "triangle_area": triangle_area,
    "triangle_perimeter": triangle_perimeter,
    "two_rectangles": two_rectangles,
    "scale_factor": scale_factor,
    "similar_perimeter": similar_perimeter,
    "area_perimeter_expression": area_perimeter_expression,
    "circle_measures": circle_measures,
    "circle_three_points": circle_three_points,
    "cylinder_measures": cylinder_measures,
    "cone_volume": cone_volume,
    "sphere_volume": sphere_volume,
    "percent_radius_volume": percent_radius_volume,
    "prism_measures": prism_measures,
    "cube_measures": cube_measures,
    "dimension_expression": dimension_expression,
    "removed_area": removed_area,
    "similar_area": similar_area,
    "rect_percent_area": rect_percent_area,
}
FAMILIES = {**AREA_FAMILIES, **LINE_FAMILIES, **TRIG_FAMILIES, **CIRCLE_FAMILIES}
FAMILY_LEVELS = {name: mm.LEVELS for name in FAMILIES}

mm.FAMILIES.update(FAMILIES)
mm.FAMILY_LEVELS.update(FAMILY_LEVELS)
mm.DOMAIN_OF.update({s: DOMAIN for s in SKILLS})
mm.GRID_IN_WEIGHT.update({(f, lv): grid_weight(f, lv) for f in FAMILIES for lv in mm.LEVELS})
