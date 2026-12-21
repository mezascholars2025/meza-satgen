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


def test_psda_bank():
    """Problem-Solving and Data Analysis (Gabriel, Dec 5): skills sized by their number of question types, every type
    about equally often, each type's own grid-in share (Skill 7 is multiple choice only)."""
    import meza_psda as P

    recs = mb.build(500, seed=5, bank="psda")
    skills = Counter(mb.tag(r, "Skill") for r in recs)
    assert [skills[s] for s in mb.PSDA_SKILLS] == [136, 91, 68, 80, 46, 45, 34]
    fams = Counter(r["family"] for r in recs)
    assert set(fams) == set(P.FAMILIES) and max(fams.values()) - min(fams.values()) <= 1
    assert not set(mb.bank_families("psda")) & (set(mm.ALGEBRA_FAMILIES) | set(mb.bank_families("advanced-math")))
    assert len({mb.fingerprint(r) for r in recs}) == 500
    assert recs[0]["id"] == "psda-001" and recs[-1]["id"] == "psda-500"
    levels = Counter(mb.tag(r, "Difficulty").lower() for r in recs)
    for lv, share in mb.LEVEL_SHARE.items():
        assert abs(levels[lv] - 500 * share) <= 10, levels
    assert 0.15 < Counter(r["format"] for r in recs)["spr"] / 500 < 0.35
    for r in recs:
        assert mb.tag(r, "Domain") == P.DOMAIN
        if r["format"] == "mcq":
            assert set(r["choices"]) == {"A", "B", "C", "D"} and r["answer"] in r["choices"]
        else:
            assert r["choices"] == {} and r["answer"] and len(str(r["answer"])) <= 5
            assert r["family"] not in P.CLAIM_FAMILIES


def test_psda_bank_file_matches_the_builder():
    """banks/psda.json is what `meza_bank.py psda --count 500 --seed 2026` builds."""
    import json
    from pathlib import Path

    saved = json.loads((Path(__file__).resolve().parent.parent / "banks" / "psda.json").read_text(encoding="utf-8"))
    assert mb.build(500, seed=2026, bank="psda") == saved


def test_geometry_bank():
    """Geometry and Trigonometry (Sebastian, Dec 21): 68 types over 4 skills, sized by their number of types, and almost
    no question asked twice (a few proof questions only have a handful of versions)."""
    import meza_geometry as G

    recs = mb.build(500, seed=5, bank="geometry")
    skills = Counter(mb.tag(r, "Skill") for r in recs)
    assert [skills[s] for s in mb.GEO_SKILLS] == [140, 110, 103, 147]
    fams = Counter(r["family"] for r in recs)
    assert set(fams) == set(G.FAMILIES) and set(fams.values()) == {7, 8}
    assert len({mb.fingerprint(r) for r in recs}) == 500
    assert len({mb.asks(r) for r in recs}) >= 497
    assert recs[0]["id"] == "geo-001" and recs[-1]["id"] == "geo-500"
    levels = Counter(mb.tag(r, "Difficulty").lower() for r in recs)
    for lv, share in mb.LEVEL_SHARE.items():
        assert abs(levels[lv] - 500 * share) <= 10, levels
    assert 0.15 < Counter(r["format"] for r in recs)["spr"] / 500 < 0.35
    for r in recs:
        assert mb.tag(r, "Domain") == G.DOMAIN
        if r["format"] == "mcq":
            assert set(r["choices"]) == {"A", "B", "C", "D"} and r["answer"] in r["choices"]
        else:
            assert r["choices"] == {} and r["answer"] and len(str(r["answer"]).lstrip("-")) <= 5


def test_geometry_bank_file_matches_the_builder():
    """banks/geometry.json is what `meza_bank.py geometry --count 500 --seed 2026` builds."""
    import json
    from pathlib import Path

    saved = json.loads((Path(__file__).resolve().parent.parent / "banks" / "geometry.json").read_text(encoding="utf-8"))
    assert mb.build(500, seed=2026, bank="geometry") == saved
