"""Meza question banks: a fixed set of practice questions for the portal, built once and uploaded.

Sebastian (Nov 29): the generator makes the questions ahead of time and they go into a bank that is assigned to
students; nothing is generated while a student practices, and answers are checked by code, not AI. This builds the
Algebra bank from meza_math.py (every answer computed, no API calls) and spreads it evenly:

- the same number of questions for each Algebra skill (100 -> 20 per skill),
- every question type (family) in a skill before any type repeats,
- difficulty mixed across the bank (about 30% easy, 40% medium, 30% hard) and varied within each type,
- about 1 in 4 grid-in where the type allows it, as on the test,
- no two questions with the same text.

    python meza_bank.py algebra                        # 100 questions -> runs/bank-algebra-<date_time>/
    python meza_bank.py algebra --count 100 --seed 2026 --out runs/algebra-bank
    python meza_bank.py psda --count 500 --seed 2026 --out runs/psda-bank     # Problem-Solving and Data Analysis
    python meza_bank.py geometry --count 500 --seed 2026 --out runs/geometry-bank   # Geometry and Trigonometry

Upload the folder's questions.json on the portal's Practice page (admins: Practice > Algebra bank > Add questions).
The Advanced Math, Problem-Solving and Data Analysis, and Geometry and Trigonometry banks also ship with the portal as built-in banks.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import meza_math as mm

DOMAIN = "Algebra"
# The order the portal lists them in.
SKILLS = (
    "Linear equations in one variable",
    "Linear functions",
    "Linear equations in two variables",
    "Systems of two linear equations in two variables",
    "Linear inequalities in one or two variables",
)
ADV_SKILLS = (
    "Nonlinear functions",
    "Nonlinear equations in one variable and systems of equations in two variables",
    "Equivalent expressions",
)
PSDA_SKILLS = mm.meza_psda.SKILLS
GEO_SKILLS = mm.meza_geometry.SKILLS
# Each bank: its domain tag, skills in portal order, id prefix, and each skill's share of the questions. Algebra splits
# evenly; Advanced Math gives Nonlinear functions (23 types) and Nonlinear equations (17 types) more than Equivalent
# expressions (7 types), so every type gets about 10-14 questions in a 500-question bank (Sebastian, Dec 2).
# Problem-Solving and Data Analysis (Gabriel, Dec 5): each skill's share follows its number of question types (12, 8, 6,
# 7, 4, 4, 3 of 44), so every type gets about 11-12 questions; each type keeps the grid-in share from the Meza notes
# (GRID_IN_WEIGHT; Skill 7 has none) instead of the flat 1 in 4.
# Geometry and Trigonometry (Sebastian, Dec 21) works the same way: 19, 15, 14, and 20 of 68 types.
BANKS = {
    "algebra": {"domain": DOMAIN, "skills": SKILLS, "prefix": "alg", "shares": None},
    "advanced-math": {"domain": "Advanced Math", "skills": ADV_SKILLS, "prefix": "adv", "shares": (0.44, 0.36, 0.20)},
    "psda": {
        "domain": mm.meza_psda.DOMAIN,
        "skills": PSDA_SKILLS,
        "prefix": "psda",
        "shares": "types",
        "grid": "per type",
    },
    "geometry": {
        "domain": mm.meza_geometry.DOMAIN,
        "skills": GEO_SKILLS,
        "prefix": "geo",
        "shares": "types",
        "grid": "per type",
    },
}
LEVEL_SHARE = {"easy": 0.3, "medium": 0.4, "hard": 0.3}
GRID_IN_SHARE = 0.25


def tag(record: dict, name: str) -> str:
    m = re.search(rf"\[{name}:\s*([^\]]+)\]", record["explanation"])
    return m.group(1).strip() if m else ""


def levels_for(family: str) -> tuple[str, ...]:
    return tuple(mm.FAMILY_LEVELS.get(family, mm.LEVELS))


def bank_families(bank: str = "algebra") -> list[str]:
    """The families in a bank, in registration order: Algebra's (meza_math.py), Advanced Math's (meza_advmath.py), or
    Problem-Solving and Data Analysis's (meza_psda.py), or Geometry and Trigonometry's (meza_geometry.py). No bank mixes in another's families."""
    domain = BANKS[bank]["domain"]
    if domain == DOMAIN:
        return list(mm.ALGEBRA_FAMILIES)
    if bank == "psda":
        return [f for f in mm.FAMILIES if f in mm.meza_psda.FAMILIES]
    if bank == "geometry":
        return [f for f in mm.FAMILIES if f in mm.meza_geometry.FAMILIES]
    return [f for f in mm.FAMILIES if f in mm.meza_advmath.FAMILIES]


def skill_families(bank: str = "algebra") -> dict[str, list[str]]:
    """Which skill each family belongs to, read from the [Skill: ...] tag of one sample question."""
    out: dict[str, list[str]] = defaultdict(list)
    for fam in bank_families(bank):
        make = mm.FAMILIES[fam]
        item = make(random.Random(0), levels_for(fam)[0], "mcq")
        item.build_choices(random.Random(0), {})
        out[tag(item.to_record(), "Skill")].append(fam)
    unknown = set(out) - set(BANKS[bank]["skills"])
    if unknown:
        raise SystemExit(f"meza_math has families in skills this bank doesn't list: {sorted(unknown)}")
    return out


def split_evenly(total: int, parts: int) -> list[int]:
    return [total // parts + (1 if i < total % parts else 0) for i in range(parts)]


def split_shares(total: int, shares: tuple[float, ...]) -> list[int]:
    out = [int(total * s) for s in shares]
    for i in range(total - sum(out)):
        out[i % len(out)] += 1
    return out


def split_by_types(total: int, types: list[int]) -> list[int]:
    """Shares in proportion to the number of question types, rounded by largest remainder (500 -> 136, 91, 68, 80,
    46, 45, 34 for PSDA)."""
    exact = [total * t / sum(types) for t in types]
    out = [int(x) for x in exact]
    for i in sorted(range(len(out)), key=lambda i: -(exact[i] - out[i]))[: total - sum(out)]:
        out[i] += 1
    return out


def plan(count: int, rng: random.Random, bank: str = "algebra") -> list[tuple[str, str, str, str]]:
    """(skill, family, level, format) for every slot."""
    by_skill = skill_families(bank)
    spec = BANKS[bank]
    skills = spec["skills"]
    if spec["shares"] == "types":
        sizes = split_by_types(count, [len(by_skill[s]) for s in skills])
    else:
        sizes = split_shares(count, spec["shares"]) if spec["shares"] else split_evenly(count, len(skills))
    level_count: Counter[str] = Counter()
    last_level: dict[str, str] = {}
    slots = []
    for skill, n in zip(skills, sizes):
        fams = list(by_skill[skill])
        rng.shuffle(fams)
        for i in range(n):
            fam = fams[i % len(fams)]
            # The level furthest behind its share of the bank, preferring one this type hasn't just had.
            placed = sum(level_count.values()) + 1
            options = sorted(
                levels_for(fam),
                key=lambda lv: (lv == last_level.get(fam), level_count[lv] - LEVEL_SHARE[lv] * placed, rng.random()),
            )
            level = options[0]
            level_count[level] += 1
            last_level[fam] = level
            slots.append((skill, fam, level, "mcq"))
    if spec.get("grid") == "per type":  # each type's own grid-in share, from the notes
        return [
            (skill, fam, level, "spr" if rng.random() < mm.GRID_IN_WEIGHT.get((fam, level), 0) else "mcq")
            for skill, fam, level, _ in slots
        ]
    # About 1 in 4 grid-in overall, picked among the slots whose type can be a grid-in at that level.
    can = [i for i, (_, fam, level, _) in enumerate(slots) if allows_grid_in(fam, level)]
    for i in rng.sample(can, min(len(can), round(count * GRID_IN_SHARE))):
        skill, fam, level, _ = slots[i]
        slots[i] = (skill, fam, level, "spr")
    return slots


_GRID_IN: dict[tuple[str, str], bool] = {}


def allows_grid_in(family: str, level: str) -> bool:
    """Some types are multiple choice only (their answer is an equation, a phrase, or a choice of four)."""
    if (family, level) not in _GRID_IN:
        found = False
        for s in range(3):
            item = mm.FAMILIES[family](random.Random(s), level, "spr")
            item.build_choices(random.Random(s), {})
            found = found or item.to_record()["format"] == "spr"
        _GRID_IN[(family, level)] = found
    return _GRID_IN[(family, level)]


def fingerprint(record: dict) -> tuple:
    return (record["passage"], record["stem"], record["figure"], json.dumps(record["choices"], sort_keys=True))


def asks(record: dict) -> tuple:
    """What a question asks, without its choices: two Geometry questions with the same numbers and different wrong
    answers are still the same question. Two types put the question in the choices, so the right answer counts too."""
    in_choices = record["family"] in ("tangent_axis", "proof_statement")
    return (*fingerprint(record)[:3], record["choices"].get(record["answer"], "") if in_choices else "")


def build(
    count: int,
    seed: int,
    story=None,
    existing: list[dict] | None = None,
    on_item=None,
    reworder=None,
    bank: str = "algebra",
) -> list[dict]:
    """New questions for the bank. With `existing`, ids continue after it and no question repeats one already there.
    With `story` (meza_math.Story) and `reworder` (meza_reword.Reworder), the writer model rewords each word problem;
    the math is untouched, and repeats are judged on the math before rewording."""
    rng = random.Random(seed)
    mm._FRAME_DECK.clear()
    used: dict[str, int] = {}
    existing = existing or []
    seen: set[tuple] = {fingerprint(r) for r in existing}
    asked: set[tuple] = {asks(r) for r in existing} if bank == "geometry" else set()
    prefix, domain = BANKS[bank]["prefix"], BANKS[bank]["domain"]
    start = 1 + max(
        (int(r["id"].split("-")[1]) for r in existing if str(r.get("id", "")).startswith(f"{prefix}-")), default=0
    )
    records = []
    for n, (skill, fam, level, fmt) in enumerate(plan(count, rng, bank), start=start):
        for attempt in range(80):
            item = mm.FAMILIES[fam](rng, level, fmt)
            before = dict(used)
            item.build_choices(rng, used)
            record = item.to_record()
            repeat = bank == "geometry" and asks(record) in asked and attempt < 40  # a few types have few versions
            if fingerprint(record) not in seen and not repeat:
                break
            if bank == "geometry":  # a draft that isn't kept doesn't count toward the key letters
                used.clear()
                used.update(before)
        else:
            raise SystemExit(f"Couldn't make a new {fam} ({level}) question after 80 tries.")
        seen.add(fingerprint(record))
        asked.add(asks(record))
        if story and item.story:
            story.tell(item)
            record = item.to_record()
        elif reworder and reworder.wants(item):
            reworder.tell(item)
            record = item.to_record()
        if tag(record, "Skill") != skill or tag(record, "Domain") != domain:
            raise SystemExit(f"{fam} came back tagged {tag(record, 'Domain')} / {tag(record, 'Skill')}, not {skill}.")
        record["id"] = f"{prefix}-{n:03d}"
        records.append(record)
        if on_item:
            on_item(len(records), count)
    return records


def ai_slots(count: int, seed: int) -> tuple[int, int]:
    """(story-plan word problems, other word problems) in a build: what --ai-stories would send to the writer model."""
    import meza_reword

    rng = random.Random(seed)
    mm._FRAME_DECK.clear()
    story = other = 0
    probe = meza_reword.Reworder(writer=None)
    for skill, fam, level, fmt in plan(count, rng):
        item = mm.FAMILIES[fam](rng, level, fmt)
        item.build_choices(rng, {})
        if item.story:
            story += 1
        elif probe.wants(item):
            other += 1
    return story, other


def summary(records: list[dict], bank: str = "algebra") -> str:
    lines = [f"{len(records)} questions"]
    for name in ("Skill", "Difficulty"):
        counts = Counter(tag(r, name) for r in records)
        lines.append(f"{name}: " + ", ".join(f"{k} {v}" for k, v in counts.most_common()))
    lines.append(f"Types: {len({r['family'] for r in records})} of {len(bank_families(bank))}")
    lines.append("Formats: " + ", ".join(f"{k} {v}" for k, v in Counter(r["format"] for r in records).items()))
    lines.append(
        "Keys: "
        + ", ".join(
            f"{k} {v}" for k, v in sorted(Counter(r["answer"] for r in records if r["format"] == "mcq").items())
        )
    )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain", choices=list(BANKS))
    ap.add_argument("--count", type=int, default=100, help="how many NEW questions to make")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument(
        "--extend", type=Path, default=None, help="an existing bank file: keep it, continue its ids, no repeats"
    )
    ap.add_argument(
        "--ai-stories", action="store_true", help="the writer model rewords word problems (uses API credits)"
    )
    ap.add_argument("--estimate", action="store_true", help="only count what --ai-stories would send; no API calls")
    args = ap.parse_args(argv)
    seed = args.seed if args.seed is not None else random.randrange(10**6)
    existing = json.loads(args.extend.read_text(encoding="utf-8")) if args.extend else []

    if args.estimate:
        story, other = ai_slots(args.count, seed)
        n = story + other
        print(
            f"{args.count} new questions (seed {seed}): {n} word problems would be reworded by AI "
            f"({story} story plans + {other} other word problems); the other {args.count - n} use no API."
        )
        print(f"About {n * 1.4:.0f} writer calls and {n * 1.4 * 3:.0f} solver calls (retries included).")
        return 0

    story = reworder = None
    if args.ai_stories:
        import os

        import meza_reword

        writer = mm.claude_caller(os.environ.get("MEZA_MATH_WRITER", "claude-sonnet-5-5"))
        solver = mm.claude_caller(os.environ.get("MEZA_MATH_SOLVER", "claude-haiku-5-5"), temperature=0.0)
        story = mm.Story(writer, solver)
        reworder = meza_reword.Reworder(writer, solver)

    def progress(done: int, total: int) -> None:
        if args.ai_stories and (done % 20 == 0 or done == total):
            print(f"  {done}/{total} questions", flush=True)

    out = args.out or Path("runs") / f"bank-{args.domain}-{datetime.now():%Y-%m-%d_%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    new = build(args.count, seed, story=story, existing=existing, on_item=progress, reworder=reworder, bank=args.domain)
    records = existing + new
    (out / "questions.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(records)} questions to {out} ({len(existing)} kept + {len(new)} new, seed {seed})")
    print(summary(new, args.domain))
    if story or reworder:
        log = (story.log if story else []) + (reworder.log if reworder else [])
        (out / "stories.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in log), encoding="utf-8"
        )
        kept = sum(1 for x in log if not x["problems"])
        print(
            f"AI wording: {kept} word problems reworded; the rest kept their template wording "
            f"({len(log)} attempts logged in stories.jsonl)."
        )
    import meza_export

    meza_export.build(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
