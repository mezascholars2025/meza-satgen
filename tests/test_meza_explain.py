"""Explanations built by code from templates (meza_explain.py): every type, every level, no AI needed."""

import random

import pytest

import meza_explain as me
import meza_math as mm

CASES = [(f, lv) for f in mm.FAMILIES for lv in mm.FAMILY_LEVELS.get(f, mm.LEVELS)]


def make(f, lv, fmt, seed):
    rng = random.Random(seed)
    item = mm.FAMILIES[f](rng, lv, fmt)
    item.build_choices(rng, {})
    return item.to_record()


@pytest.mark.parametrize("family,level", CASES)
def test_every_type_and_level_has_a_template(family, level):
    assert me._pick(me.IDEAS, family, level) and me._pick(me.TIPS, family, level)


@pytest.mark.parametrize("family,level", CASES)
def test_explanation_sections(family, level):
    for seed in range(4):
        for fmt in ("mcq", "spr"):
            r = make(family, level, fmt, seed)
            lines = r["explanation"].split("\n")
            assert lines[0].startswith(
                f"[Domain: {mm.DOMAIN_OF[mm.FAMILIES[family](random.Random(0), level, 'mcq').skill]}]"
            )
            for head in ("Goal: ", "Key idea: ", "Step 1: ", "Answer: ", "Tip: "):
                assert any(line.startswith(head) for line in lines), (family, level, fmt, head)
            if r["format"] == "mcq":
                assert "Why the other choices are wrong:" in lines
                reasons = [line for line in lines if line.startswith("Choice ")]
                assert len(reasons) == 3 and not any("doesn't match the work above" in x for x in reasons)
                assert all(f"Choice {r['answer']}" not in x for x in reasons)  # the key is never called wrong
            else:
                assert "Common wrong answers:" in lines
                answer_line = next(line for line in lines if line.startswith("Answer: "))
                assert answer_line == f"Answer: {r['answer']}"


def test_goal_follows_the_golden_rule():
    assert me.goal("If 4x + 5 = 29, what is the value of 9x − 7?") == "Find the value of 9x − 7 (not just x)."
    assert me.goal("What is the value of k?") == "Find the value of k."
    assert (
        me.goal("For what value of r does the system have no solution?")
        == "Find the value of r for which the system has no solution."
    )
    assert me.goal("How many hours after starting will Sofia have exactly 600 boxes left to pack?") == (
        "Find how many hours after starting Sofia will have exactly 600 boxes left to pack."
    )
    assert me.goal("If the equation has exactly one solution, which of the following CANNOT be the value of r?") == (
        "Find which of the following CANNOT be the value of r."
    )


def test_explanations_use_no_randomness():
    # The bank is rebuilt with the same seed to update explanations in place, so explanations must not draw from rng.
    mm._FRAME_DECK.clear()  # story settings rotate across a batch; meza_bank.build resets them the same way
    a = [make(f, lv, "mcq", 5) for f, lv in CASES]
    mm._FRAME_DECK.clear()
    b = [make(f, lv, "mcq", 5) for f, lv in CASES]
    assert a == b
