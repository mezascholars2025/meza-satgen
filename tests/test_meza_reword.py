"""AI rewording of word problems (meza_reword.py), tested with fake writers: the math must never change."""

import json
import random
import re

import pytest

import meza_bank as mb
import meza_math as mm
import meza_reword as rw

CASES = [(f, lv) for f in sorted(rw.REWORD_FAMILIES) for lv in mm.FAMILY_LEVELS.get(f, mm.LEVELS)]


def make(f, lv, seed=0, fmt="mcq"):
    rng = random.Random(seed)
    item = mm.FAMILIES[f](rng, lv, fmt)
    item.build_choices(rng, {})
    return item


def masked_setup(prompt):
    return re.search(r"Plain setup: (.*)\nThis exact question", prompt).group(1)


def good_writer(prompt):  # rewords without touching numbers or markers
    return json.dumps({"setup": "Here is the situation. " + masked_setup(prompt)})


def drop_number(prompt):
    return json.dumps({"setup": re.sub(r"\d[\d,]*(?:\.\d+)?", "", masked_setup(prompt), count=1)})


def swap_markers(prompt):
    return json.dumps({"setup": masked_setup(prompt).replace("⟦1⟧", "⟦9⟧")})


@pytest.mark.parametrize("family,level", CASES)
def test_protect_round_trip(family, level):
    for seed in range(10):
        setup, _ = rw.split_question(make(family, level, seed).stem)
        masked, spans = rw.protect(setup)
        assert rw.restore(masked, spans) == setup
        # no equation survives unmasked
        assert not re.search(r"[=≤≥<>]", masked)


def test_good_rewording_is_kept_and_math_untouched():
    changed = 0
    for family, level in CASES:
        item = make(family, level, 3)
        if not rw.Reworder(None).wants(item):
            continue
        before = item.to_record()
        assert rw.Reworder(good_writer).tell(item)
        after = item.to_record()
        assert after["stem"].startswith("Here is the situation.")
        assert rw.split_question(after["stem"])[1] == rw.split_question(before["stem"])[1]  # same question
        for k in ("passage", "figure", "choices", "answer", "format"):
            assert after[k] == before[k]
        changed += 1
    assert changed >= 15


@pytest.mark.parametrize("bad", [drop_number, swap_markers, lambda p: "not json"])
def test_bad_rewording_keeps_the_template(bad):
    for family, level in CASES:
        item = make(family, level, 4)
        stem = item.stem
        r = rw.Reworder(bad)
        if not r.wants(item):
            continue
        has_numbers_or_math = bool(re.search(r"\d|⟦", rw.protect(rw.split_question(stem)[0])[0]))
        if bad is drop_number and not has_numbers_or_math:
            continue
        if bad is swap_markers and "⟦1⟧" not in rw.protect(rw.split_question(stem)[0])[0]:
            continue
        assert not r.tell(item) and item.stem == stem, family


def test_blind_solver_must_agree():
    item = next(make(f, lv, 5) for f, lv in CASES if make(f, lv, 5).fmt == "mcq" and rw.Reworder(None).wants(make(f, lv, 5)))
    wrong = "A" if item.key != "A" else "B"
    stem = item.stem
    assert not rw.Reworder(good_writer, solver=lambda p: json.dumps({"answer": wrong})).tell(item)
    assert item.stem == stem
    assert rw.Reworder(good_writer, solver=lambda p: json.dumps({"answer": item.key})).tell(item)


def test_bank_extends_without_touching_existing_questions():
    base = mb.build(60, seed=1)
    new = mb.build(40, seed=2, existing=base, reworder=rw.Reworder(good_writer))
    assert [r["id"] for r in new][:1] == ["alg-061"] and new[-1]["id"] == "alg-100"
    assert len({mb.fingerprint(r) for r in base} & {mb.fingerprint(r) for r in new}) <= sum(
        1 for r in new if r["stem"].startswith("Here is the situation.")
    )  # only reworded stems differ from the template fingerprint; the math never repeats
    assert any(r["stem"].startswith("Here is the situation.") for r in new)


def test_rewording_cannot_add_a_limit():
    assert rw.added_limit("A caterer has a budget of $480 for meat.", "A caterer can spend at most $480 on meat.")
    assert not rw.added_limit("An elevator can carry at most 1,120 pounds.", "An elevator is rated for no more than 1,120 pounds.")
    item = next(make(f, lv, 2) for f, lv in CASES if f == "tradeoff")
    stem = item.stem
    sneaky = lambda p: json.dumps({"setup": masked_setup(p).replace("has a budget of", "can spend at most")})
    assert "has a budget of" in stem and not rw.Reworder(sneaky).tell(item) and item.stem == stem
