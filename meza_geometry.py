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
        f"The length of a rectangle is {c} {u} longer than its width. The area of the rectangle is {A} square {u}. "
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
    stem = (
        f"A {shape} piece of cardboard is {W} {u} by {H} {u}. A square that is {s_} {u} on each side is cut from each "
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
FAMILIES = dict(AREA_FAMILIES)
FAMILY_LEVELS = {name: mm.LEVELS for name in FAMILIES}

mm.FAMILIES.update(FAMILIES)
mm.FAMILY_LEVELS.update(FAMILY_LEVELS)
mm.DOMAIN_OF.update({s: DOMAIN for s in SKILLS})
mm.GRID_IN_WEIGHT.update({(f, lv): grid_weight(f, lv) for f in FAMILIES for lv in mm.LEVELS})
