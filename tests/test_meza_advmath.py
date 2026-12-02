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
