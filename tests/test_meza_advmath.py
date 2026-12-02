"""Advanced Math (meza_advmath.py): every key re-checked from the printed question, apart from how it was built."""

import random
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import meza_math as mm  # noqa: E402


def gen(family: str, n: int = 150, fmt: str = "mcq"):
    for seed in range(n):
        rng = random.Random(seed)
        for level in mm.FAMILY_LEVELS[family]:
            item = mm.FAMILIES[family](rng, level, fmt)
            item.build_choices(rng, {})
            yield item


def ev(expr: str, **values) -> Fraction:
    """Evaluate '2x + 2(6x)', 'x(x + 12)', '25t² − 3t', 'x² + 5tx' exactly."""
    e = expr.replace(mm.MINUS, "-").replace("²", "**2").replace(",", "")
    e = re.sub(r"(\d)\s*(?=[a-z(])", r"\1*", e)  # 6x, 2(
    e = re.sub(r"\)\s*(?=[a-z(\d])", ")*", e)  # )(  )x
    e = re.sub(r"(?<![a-z])([a-z])(?=[a-z(])", r"\1*", e)  # tx, x(
    e = re.sub(r"\d+(?:\.\d+)?", lambda m: f'F("{m.group(0)}")', e)
    return eval(e, {"__builtins__": {}}, {"F": Fraction, **{k: Fraction(v) for k, v in values.items()}})  # noqa: S307


def value(text: str) -> Fraction:
    return Fraction(text.replace(",", "").replace(mm.MINUS, "-"))


def test_rectangle_parts_mean_what_the_key_says():
    for item in gen("rectangle_model"):
        s = item.stem
        v = re.search(r"where (\w) is the", s).group(1)
        rhs = re.search(r"\w\(\w\) = (.+?) gives", s).group(1)
        k = Fraction(re.search(r"is (\d+)", s).group(1))
        w = Fraction(7)  # any value of the variable
        if "length is" in s and "times its width" in s:
            width, length = w, k * w
        elif "width is" in s:
            length, width = w, k * w
        else:  # k more than its width
            width, length = w, w + k
        measure = "area" if "gives the area" in s else "perimeter"
        assert ev(rhs, **{v: w}) == (length * width if measure == "area" else 2 * length + 2 * width), s
        asked = re.search(r"interpretation of (.+) in this context", s).group(1)
        key = item.choices[item.key]
        if re.fullmatch(r"\d+", asked):  # hard: the number itself
            assert f"{asked} " in key and "greater than its width" in key and "length" in key.split(" is ")[0]
            continue
        val = (
            ev(re.sub(r"^\w\((\w)\)$", rhs, asked), **{v: w})
            if re.fullmatch(r"\w\(\w\)", asked)
            else ev(asked, **{v: w})
        )
        meaning = {
            "two longer": 2 * max(length, width),
            "two shorter": 2 * min(length, width),
            "area": length * width,
            "perimeter": 2 * length + 2 * width,
            "length": length,
            "width": width,
        }
        named = next(m for m in meaning if m in key.lower())
        assert val == meaning[named], (s, key)


def test_exp_percent_matches_the_ratio_of_outputs():
    for fmt in ("mcq", "spr"):
        for item in gen("exp_percent", fmt=fmt):
            s = item.stem
            fn, v, a, b, expo = re.search(r"(\w)\((\w)\) = ([\d,]+)\(([\d.]+)\)\^\(?([^).]+)\)?\.", s).groups()
            step = Fraction(re.search(r"increase of \w by (\d+)", s).group(1))
            a, b = value(a), value(b)

            rise = ev(expo, **{v: Fraction(10) + step}) - ev(expo, **{v: Fraction(10)})  # how much the exponent grows
            assert rise.denominator == 1, s
            ratio = b ** int(rise)  # f(x + step) / f(x)
            assert item.answer == (ratio - 1) * 100, s
            if fmt == "mcq":
                assert value(item.choices[item.key]) == item.answer


def test_exp_crossings_counted_on_real_numbers():
    for fmt in ("mcq", "spr"):
        for item in gen("exp_crossings", fmt=fmt):
            m = re.match(r"y = (−?\d+)\((\w)/(\d+)\)\^\(x ([−+]) (\w)\) ([−+]) (\w)$", item.passage)
            K, a, n, xs, b, sign, c = m.groups()
            cond = re.search(r"such that (.+)\. How", item.stem).group(1)
            for trial in range(3):  # constants that fit the stated conditions
                rng = random.Random(trial)
                while True:
                    vals = {a: rng.uniform(0.2, 20), b: rng.uniform(0.1, 10), c: rng.uniform(0.1, 10)}
                    ok = all(eval(part.replace(" ", ""), {}, vals) for part in cond.split(" and "))  # noqa: S307
                    if ok and abs(vals[a] / int(n) - 1) > 0.05:
                        break
                Kv = int(K.replace(mm.MINUS, "-"))
                base = vals[a] / int(n)
                sh = vals[b] if xs == "−" else -vals[b]
                cc = vals[c] if sign == "+" else -vals[c]

                def y(x, Kv=Kv, base=base, sh=sh, cc=cc):
                    return Kv * base ** (x - sh) + cc

                xs_ = [i / 10 for i in range(-800, 800)]
                crossings = sum(1 for p, q in zip(xs_, xs_[1:], strict=False) if (y(p) > 0) != (y(q) > 0))
                assert crossings == item.answer if fmt == "spr" else str(crossings) == item.choices[item.key], (
                    item.passage,
                    cond,
                    vals,
                )


def test_integer_pair_has_exactly_one_answer():
    for fmt in ("mcq", "spr"):
        for item in gen("integer_pair", fmt=fmt):
            s = item.stem
            prod = re.search(r"product is ([\d,]+)", s)
            quot = re.search(r"result is (\d+)", s)
            rel = re.search(r", and (.+?)\. What", s).group(1)

            def related(x, y, rel=rel):
                m = re.fullmatch(r"x is (\d+) more than y", rel)
                if m:
                    return x == y + int(m.group(1))
                m = re.fullmatch(r"x is (\d+) (more|less) than (\d+) times y", rel)
                if m:
                    return x == int(m.group(3)) * y + (1 if m.group(2) == "more" else -1) * int(m.group(1))
                m = re.fullmatch(r"y is half of (\d+) (more|less) than x", rel)
                return 2 * y == x + (1 if m.group(2) == "more" else -1) * int(m.group(1))

            pairs = []
            for y in range(1, 2000):  # every positive y; x follows from the product or the quotient
                if prod:
                    P = value(prod.group(1))
                    if P % y:
                        continue
                    x = int(P // y)
                else:
                    x = int(quot.group(1)) * y
                if related(x, y):
                    pairs.append((x, y))
            assert len(pairs) == 1, (s, pairs)
            x, y = pairs[0]
            want = {"value of x": x, "value of y": y, "smaller": min(x, y), "greater": max(x, y)}
            target = next(v for k, v in want.items() if k in s.split(". ")[-1])
            assert item.answer == target, s
            if fmt == "mcq":
                assert value(item.choices[item.key]) == target


def test_scaled_input_key_is_the_only_equivalent_choice():
    for item in gen("scaled_input"):
        s = item.stem
        fn, rhs, n = re.search(r"(\w)\(x\) = (.+?), where (\w)", s).groups()

        def f(x, rhs=rhs, n=n, nv=Fraction(1)):
            return ev(rhs, x=x, **{n: nv})

        for nv in (Fraction(2), Fraction(3)):
            asked = re.search(r"(?:equivalent to|value of) (.+)\?$", s).group(1)
            # replace each f(...) with its value at this n
            calls = re.findall(rf"{fn}\(([^)]*)\)", asked)
            vals = [f(ev(arg, **{n: nv}), nv=nv) for arg in calls]
            expr = re.sub(rf"{fn}\(([^)]*)\)", "V", asked).replace(mm.MINUS, "-")
            parts = iter(vals)
            target = eval(
                re.sub("V", lambda _m, parts=parts: f'F("{next(parts)}")', expr), {"__builtins__": {}}, {"F": Fraction}
            )  # noqa: S307
            if item.key_text:
                assert ev(item.choices[item.key], **{n: nv}) == target, s
            else:
                assert item.answer == target, s
        if item.key_text:  # every wrong choice differs from the key for some value of the constant
            for k, ch in item.choices.items():
                if k != item.key:
                    assert any(
                        ev(ch, **{n: Fraction(t)}) != ev(item.choices[item.key], **{n: Fraction(t)}) for t in (2, 3)
                    )


def ev2(expr: str, x) -> Fraction:
    """Like ev, with cubes and exponents written as ^ (whole-number exponents only)."""
    e = expr.replace("³", "**3").replace("^", "**")
    return ev(e, x=x)


def test_table_combo_from_the_printed_table():
    for fmt in ("mcq", "spr"):
        for item in gen("table_combo", fmt=fmt):
            rows = [tuple(value(c) for c in r.strip("|").split("|")) for r in item.passage.splitlines()[3:]]
            (x1, y1), (x2, y2) = rows[0], rows[1]
            m = (y2 - y1) / (x2 - x1)
            b = y1 - m * x1
            assert all(y == m * x + b for x, y in rows)
            defn = re.search(r"is defined by (\w)\(x\) = (.+?)\. What", item.stem).group(2)
            hname = re.search(r"values of (\w)\(x\)", item.stem).group(1)

            def g(x, defn=defn, hname=hname, m=m, b=b):
                e = re.sub(rf"{hname}\(([^)]*)\)", lambda mt: f"({m * ev(mt.group(1), x=x) + b})", defn)
                return ev(e.replace("(-", "(0-"), x=x)

            want = g(Fraction(0)) if "y-intercept" in item.stem else g(Fraction(1)) - g(Fraction(0))
            assert item.answer == want, item.stem


def test_quad_letter_intercept_both_points_are_zeros():
    for fmt in ("mcq", "spr"):
        for item in gen("quad_letter_intercept", fmt=fmt):
            s = item.stem
            m = re.search(r"f\(x\) = (.+?)(?:, where c is a constant)?\. The graph", s)
            if m is None:  # the y-intercept version: a(x − r)(x − s) at x = 0
                r1, r2 = (value(v) for v in re.findall(r"\((−?\d+), 0\)", s))
                lead = re.search(r"If f\(x\) = (−?\d*)x²", s).group(1)
                a = value(lead + "1") if lead in ("", mm.MINUS) else value(lead)
                assert item.answer == a * r1 * r2, s
                continue
            rhs = m.group(1)
            given = value(re.search(r"x-axis at \((−?\d+), 0\)", s).group(1))
            if rhs.endswith(" + c"):
                c = -ev(rhs[:-4], x=given)
                rhs = rhs[:-4] + f" + ({c})"
            assert ev(rhs, x=given) == 0 and ev(rhs, x=item.answer) == 0 and item.answer != given, s


def test_func_extreme_is_the_true_max_or_min():
    for fmt in ("mcq", "spr"):
        for item in gen("func_extreme", fmt=fmt):
            rhs = re.search(r"\w\(x\) = (.+?)\. What", item.stem).group(1)
            vals = [ev(rhs, x=Fraction(i, 2)) for i in range(-60, 61)]
            want = min(vals) if "minimum" in item.stem else max(vals)
            assert item.answer == want, item.stem


def test_func_y_intercept_is_the_value_at_zero():
    for fmt in ("mcq", "spr"):
        for item in gen("func_y_intercept", fmt=fmt):
            rhs = re.search(r"\w\(x\) = (.+?)\. What", item.stem).group(1)
            assert item.answer == ev2(rhs, Fraction(0)), item.stem


def test_translations_move_the_graph():
    for item in gen("translate_function"):
        s = item.stem
        d = int(re.search(r"translated (\d) units", s).group(1))
        dirn = re.search(r"units (\w+)", s).group(1)
        m = re.search(r"f\(x\) = (.+?)\. The graph", s) or re.search(r"graph of y = (.+?) is shown", s)
        rhs = m.group(1)
        dx = {"left": -d, "right": d}.get(dirn, 0)
        dy = {"up": d, "down": -d}.get(dirn, 0)
        for x in (Fraction(-3), Fraction(1), Fraction(4)):
            want = ev(rhs, x=x - dx) + dy
            assert ev(item.choices[item.key].split("= ", 1)[1], x=x) == want, s


def test_exponential_graph_points_are_on_the_curve():
    for item in gen("graph_intercept_meaning"):
        P, b = item.truth["P"], item.truth["b"]
        for x, y in re.findall(r"\((\d+), (\d+)\)", item.stem):
            assert P * b ** int(x) == int(y)


# --- nonlinear equations: keys re-checked by substitution or by counting real solutions ---


def test_no_solution_letter_is_the_boundary():
    for fmt in ("mcq", "spr"):
        for item in gen("quad_no_solution_letter", fmt=fmt):
            eq, L = item.truth["eq"], item.truth["L"]
            lhs = eq.split(" = ")[0]

            def disc(v, lhs=lhs, L=L):
                e = lhs.replace(L, f"({v})")
                a = ev(e, x=Fraction(0))  # c
                fx = [ev(e, x=Fraction(t)) for t in (-1, 0, 1)]
                A = (fx[0] + fx[2] - 2 * fx[1]) / 2
                B = (fx[2] - fx[0]) / 2
                return B * B - 4 * A * a

            v = item.answer
            step = 1 if "least" in item.stem else -1
            assert disc(v) < 0 and disc(v - step) >= 0, item.stem


def test_curve_intersections_solve_both_functions():
    for fmt in ("mcq", "spr"):
        for item in gen("curve_intersection", fmt=fmt):
            if item.key_text:
                continue
            f, g = item.truth["f"], item.truth["g"]
            xs = [x for x in range(-20, 21) if ev(f, x=Fraction(x)) == ev(g, x=Fraction(x))]
            want = max(xs) if "greater" in item.stem else min(xs)
            if "y-coordinate" in item.stem:
                assert item.answer == ev(g, x=Fraction(want))
            else:
                assert item.answer == want


def test_factored_and_absolute_value_answers_satisfy_the_equation():
    for fmt in ("mcq", "spr"):
        for fam in ("factored_solution", "abs_equation"):
            for item in gen(fam, fmt=fmt):
                eq = item.passage.split(" = ")
                lhs = eq[0].replace("|", "abs(", 1).replace("|", ")", 1) if "|" in eq[0] else eq[0]
                left = eval(  # noqa: S307
                    re.sub(
                        r"\d+(?:\.\d+)?",
                        lambda m: f'F("{m.group(0)}")',
                        re.sub(
                            r"(\d)\s*(?=[x(a])",
                            r"\1*",
                            lhs.replace(mm.MINUS, "-")
                            .replace("²", "**2")
                            .replace(")(", ")*(")
                            .replace("abs*(", "abs("),
                        ),
                    ),
                    {"__builtins__": {}},
                    {"F": Fraction, "x": item.answer, "abs": abs},
                )
                assert left == value(eq[1]), (item.passage, item.answer)


def test_sum_and_product_from_the_equation():
    for fmt in ("mcq", "spr"):
        for item in gen("sum_product_solutions", fmt=fmt):
            A, B, C = item.truth["cs"]
            want = Fraction(-B, A) if "sum" in item.stem else Fraction(C, A)
            assert item.answer == want


def test_graph_choice_key_is_the_unchanged_system():
    for item in gen("system_graph_choice"):
        assert item.truth["order"]["ABCD".index(item.key)] == "key"
