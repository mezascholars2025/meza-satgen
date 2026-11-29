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

Upload the folder's questions.json on the portal's Practice page (admins: Practice > Algebra bank > Add questions).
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
LEVEL_SHARE = {"easy": 0.3, "medium": 0.4, "hard": 0.3}
GRID_IN_SHARE = 0.25


def tag(record: dict, name: str) -> str:
    m = re.search(rf"\[{name}:\s*([^\]]+)\]", record["explanation"])
    return m.group(1).strip() if m else ""


def levels_for(family: str) -> tuple[str, ...]:
    return tuple(mm.FAMILY_LEVELS.get(family, mm.LEVELS))


def skill_families() -> dict[str, list[str]]:
    """Which skill each family belongs to, read from the [Skill: ...] tag of one sample question."""
    out: dict[str, list[str]] = defaultdict(list)
    for fam, make in mm.FAMILIES.items():
        item = make(random.Random(0), levels_for(fam)[0], "mcq")
        item.build_choices(random.Random(0), {})
        out[tag(item.to_record(), "Skill")].append(fam)
    unknown = set(out) - set(SKILLS)
    if unknown:
        raise SystemExit(f"meza_math has families in skills this bank doesn't list: {sorted(unknown)}")
    return out


def split_evenly(total: int, parts: int) -> list[int]:
    return [total // parts + (1 if i < total % parts else 0) for i in range(parts)]


def plan(count: int, rng: random.Random) -> list[tuple[str, str, str, str]]:
    """(skill, family, level, format) for every slot."""
    by_skill = skill_families()
    level_count: Counter[str] = Counter()
    last_level: dict[str, str] = {}
    slots = []
    for skill, n in zip(SKILLS, split_evenly(count, len(SKILLS))):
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


def build(count: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    mm._FRAME_DECK.clear()
    used: dict[str, int] = {}
    seen: set[tuple] = set()
    records = []
    for n, (skill, fam, level, fmt) in enumerate(plan(count, rng), start=1):
        for _ in range(20):
            item = mm.FAMILIES[fam](rng, level, fmt)
            item.build_choices(rng, used)
            record = item.to_record()
            if fingerprint(record) not in seen:
                break
        else:
            raise SystemExit(f"Couldn't make a new {fam} ({level}) question after 20 tries.")
        seen.add(fingerprint(record))
        if tag(record, "Skill") != skill or tag(record, "Domain") != DOMAIN:
            raise SystemExit(f"{fam} came back tagged {tag(record, 'Domain')} / {tag(record, 'Skill')}, not {skill}.")
        record["id"] = f"alg-{n:03d}"
        records.append(record)
    return records


def summary(records: list[dict]) -> str:
    lines = [f"{len(records)} questions"]
    for name in ("Skill", "Difficulty"):
        counts = Counter(tag(r, name) for r in records)
        lines.append(f"{name}: " + ", ".join(f"{k} {v}" for k, v in counts.most_common()))
    lines.append(f"Types: {len({r['family'] for r in records})} of {len(mm.FAMILIES)}")
    lines.append("Formats: " + ", ".join(f"{k} {v}" for k, v in Counter(r["format"] for r in records).items()))
    lines.append("Keys: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r["answer"] for r in records if r["format"] == "mcq").items())))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain", choices=["algebra"])
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    seed = args.seed if args.seed is not None else random.randrange(10**6)
    out = args.out or Path("runs") / f"bank-algebra-{datetime.now():%Y-%m-%d_%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    records = build(args.count, seed)
    (out / "questions.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(records)} questions to {out} (seed {seed})")
    print(summary(records))
    import meza_export

    meza_export.build(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
