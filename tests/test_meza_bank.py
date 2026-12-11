"""The Algebra bank (meza_bank.py): built once, uploaded to the portal, answers checked by code there."""

from collections import Counter

import meza_bank as mb
import meza_math as mm


def test_bank_is_spread_evenly():
    recs = mb.build(100, seed=1)
    assert len(recs) == 100
    skills = Counter(mb.tag(r, "Skill") for r in recs)
    assert set(skills) == set(mb.SKILLS) and set(skills.values()) == {20}
    assert {r["family"] for r in recs} == set(mm.ALGEBRA_FAMILIES)  # every Algebra question type
    levels = Counter(mb.tag(r, "Difficulty").lower() for r in recs)
    for lv, share in mb.LEVEL_SHARE.items():
        assert abs(levels[lv] - 100 * share) <= 6, levels
    assert Counter(r["format"] for r in recs)["spr"] == 25


def test_bank_has_no_repeats_and_stable_ids():
    recs = mb.build(100, seed=2)
    assert len({mb.fingerprint(r) for r in recs}) == 100
    assert [r["id"] for r in recs][:2] == ["alg-001", "alg-002"] and len({r["id"] for r in recs}) == 100


def test_every_question_can_be_graded_by_code():
    for r in mb.build(100, seed=3):
        assert mb.tag(r, "Domain") == "Algebra"
        if r["format"] == "mcq":
            assert set(r["choices"]) == {"A", "B", "C", "D"} and r["answer"] in r["choices"]
        else:
            assert r["choices"] == {} and r["answer"]


def test_same_seed_same_bank():
    assert mb.build(30, seed=9) == mb.build(30, seed=9)


def test_advanced_math_bank():
    recs = mb.build(200, seed=4, bank="advanced-math")
    skills = Counter(mb.tag(r, "Skill") for r in recs)
    assert set(skills) == set(mb.ADV_SKILLS) and sum(skills.values()) == 200
    assert {r["family"] for r in recs} == set(mb.bank_families("advanced-math"))
    assert not set(mb.bank_families("advanced-math")) & set(mm.ALGEBRA_FAMILIES)
    assert len({mb.fingerprint(r) for r in recs}) == 200
    assert recs[0]["id"] == "adv-001"
    for r in recs:
        assert mb.tag(r, "Domain") == "Advanced Math"
        if r["format"] == "mcq":
            assert set(r["choices"]) == {"A", "B", "C", "D"} and r["answer"] in r["choices"]
        else:
            assert r["choices"] == {} and r["answer"]
