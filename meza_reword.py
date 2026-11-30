"""AI rewording for math word problems that meza_math.py writes from templates (Sebastian, Nov 29).

He wants the bank to grow to 500 Algebra questions with varied word problems, using AI only for the wording: the
math (numbers, equations, answer, wrong choices, explanation) stays exactly what the code built. meza_math.Story
already rewords the few families that carry a `story` plan; this covers the other word-problem families.

How it stays safe:
- Only the setup (everything before the final question) is reworded; code adds the exact question back.
- Equations, function names, and variable letters are swapped for markers (⟦1⟧, ⟦2⟧, ...) before the writer sees
  the text, and must come back exactly once each, in order. So "625 + 205p = 4,520" or "where p is ..." can't change.
- Every other number must appear exactly once, in the planned order, with no new numbers (story_numbers_ok).
- A blind solver (the cheap model) answers the reworded question 3 times; at least 2 must match the key.
- If anything fails after 2 tries, the template wording is kept. Every attempt is logged.
"""

from __future__ import annotations

import json
import re

import meza_math as mm

# Families whose stem is a real-world word problem but has no meza_math `story` plan.
REWORD_FAMILIES = {
    "rate_total_function",
    "cost_function",
    "two_var_equation",
    "tradeoff",
    "interpret_coefficients",
    "system_word_setup",
    "system_times_more",
    "ineq_max_word",
    "ineq_setup",
    "ineq_fence_range",
    "unit_conversion_function",
    "interpret_models",
    "intercept_meaning",
    "interpret_parts",
    "function_change",
    "payment_equation",
    "three_kinds_equation",
    "word_solve",
}

REWORD_PROMPT = """Rewrite the setup of a Digital SAT Math word problem so it reads fresh. The math must not change.

Keep exactly:
- every person's name, every object, and every unit (the question and answer choices refer to them);
- every number, written exactly as given, each once, in the same order: {numbers};
- every marker like ⟦1⟧, exactly once each and in the same order (each stands for math that must not change).
Do not add any other numbers, and do not explain how to solve the problem.

You may change the sentence structure and wording, merge or split sentences, and add one short natural detail about
the situation (with no numbers). Keep it to 2 to 4 sentences in plain, natural English.

Plain setup: {setup}
This exact question will come right after your text (do not write it): {question}
Reply with JSON only: {{"setup": "<the sentences>"}}"""

MARK = "⟦{}⟧"
# Tokens: numbers (with thousands commas and decimals), function names like f(x) or C(n), words, math symbols.
_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?|[A-Za-z]\([a-z]\)|[A-Za-z’']+|[=≤≥<>+−\-×·/()]|\s+|.", re.S)
_RELATION = set("=≤≥<>")


def _is_math(tok: str) -> bool:
    return bool(
        re.fullmatch(r"\d[\d,]*(?:\.\d+)?", tok)
        or re.fullmatch(r"[A-Za-z]\([a-z]\)", tok)
        or re.fullmatch(r"[a-z]", tok)  # a single-letter variable (articles are never alone in an equation)
        or tok in _RELATION
        or tok in "+−-×·/()"
        or tok.isspace()
    )


# Words that set a limit or a comparison. Rewording may restate one ("at most" -> "no more than") but may not add one
# the plan didn't have: "a budget of $480" -> "can spend at most $480" contradicts an equation with "= 480" (seen in the
# first 400-question run, Nov 29).
LIMIT_WORDS = re.compile(
    r"\b(at most|at least|no more than|no less than|maximum|minimum|limit|under|up to|more than|less than|fewer than|"
    r"greater than|exceed\w*|over|below|above)\b",
    re.I,
)


def added_limit(before: str, after: str) -> bool:
    return bool(LIMIT_WORDS.search(after)) and not LIMIT_WORDS.search(before)


def split_question(stem: str) -> tuple[str, str]:
    """(setup, question): the question is the last sentence, which ends with '?'."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", stem.strip())
    if len(parts) < 2 or not parts[-1].endswith("?"):
        return "", stem
    return " ".join(parts[:-1]), parts[-1]


def protect(text: str) -> tuple[str, list[str]]:
    """Swap the math for markers: whole equations and inequalities (any run of numbers, variables, function names,
    and math symbols that contains =, <, >, ≤, or ≥), then any other function name like C(n) and any single-letter
    variable like x. Plain numbers in sentences stay as they are; the writer must keep them as given."""
    tokens = _TOKEN.findall(text)
    out: list[str] = []
    spans: list[str] = []
    i = 0
    while i < len(tokens):
        if _is_math(tokens[i]) and not tokens[i].isspace():
            j = i
            while j < len(tokens) and _is_math(tokens[j]):
                j += 1
            run = "".join(tokens[i:j])
            core = run.rstrip()
            if any(c in _RELATION for c in core):
                spans.append(core)
                out.append(MARK.format(len(spans)) + run[len(core):])
                i = j
                continue
        tok = tokens[i]
        if re.fullmatch(r"[A-Za-z]\([a-z]\)", tok) or (re.fullmatch(r"[b-z]", tok) and not _glued(tokens, i)):
            spans.append(tok)
            out.append(MARK.format(len(spans)))
        else:
            out.append(tok)
        i += 1
    return "".join(out), spans


def _glued(tokens: list[str], i: int) -> bool:
    """A letter joined by a hyphen or apostrophe to a word (T-shirts, x-intercept) isn't a variable on its own."""
    before = tokens[i - 1] if i else ""
    after = tokens[i + 1] if i + 1 < len(tokens) else ""
    return before in ("-", "’", "'") or after in ("-", "’", "'")


def restore(text: str, spans: list[str]) -> str | None:
    """Put the math back. None if any marker is missing, repeated, out of order, or unknown."""
    marks = [int(n) for n in re.findall(r"⟦(\d+)⟧", text)]
    if marks != list(range(1, len(spans) + 1)):
        return None
    for n, span in enumerate(spans, start=1):
        text = text.replace(MARK.format(n), span, 1)
    return text


def numbers_in(text: str) -> list[str]:
    """Numbers as written (1,800 and 0.15 count as one), not counting the digits inside markers like ⟦1⟧."""
    return re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", re.sub(r"⟦\d+⟧", " ", text))


class Reworder:
    """Rewords the setup of template word problems with the writer model; keeps the template if any check fails."""

    def __init__(self, writer, solver=None, tries: int = 2):
        self.writer, self.solver, self.tries = writer, solver, tries
        self.log: list[dict] = []

    def wants(self, item) -> bool:
        return item.family in REWORD_FAMILIES and not item.story and bool(split_question(item.stem)[0])

    def tell(self, item) -> bool:
        if not self.wants(item):
            return False
        setup, question = split_question(item.stem)
        masked, spans = protect(setup)
        loose = numbers_in(masked)  # numbers outside the protected math
        for attempt in range(self.tries):
            reply = self.writer(REWORD_PROMPT.format(numbers=", ".join(loose) or "(none)", setup=masked, question=question))
            problems: list[str] = []
            try:
                got = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))["setup"].strip()
            except (AttributeError, ValueError, KeyError, TypeError):
                self.log.append({"family": item.family, "level": item.level, "attempt": attempt, "problems": ["bad JSON"]})
                continue
            if numbers_in(got) != loose:
                problems.append(f"numbers {numbers_in(got)} must be exactly {loose}, in order")
            if added_limit(setup, got):
                problems.append("the rewording adds a limit (like 'at most') that the original doesn't have")
            new_setup = restore(got, spans)
            if new_setup is None:
                problems.append("a math marker was dropped, repeated, or moved")
            stem = f"{new_setup} {question}" if new_setup else ""
            if not problems:
                problems += mm.story_numbers_ok(stem, [n.replace(",", "") for n in numbers_in(item.stem)])
            if not problems and self.solver:
                problems += self._blind_check(item, stem)
            self.log.append({"family": item.family, "level": item.level, "attempt": attempt, "stem": stem, "problems": problems})
            if not problems:
                item.stem = stem
                return True
        return False

    def _blind_check(self, item, stem: str) -> list[str]:
        votes = []
        if item.fmt == "mcq":
            shown = "\n".join([item.passage, stem] + [f"{k}) {v}" for k, v in item.choices.items()]).strip()
            for _ in range(3):
                m = re.search(r'"answer"\s*:\s*"?\s*([A-D])', self.solver(mm.SOLVE_MCQ_PROMPT.format(question=shown)))
                votes.append(m.group(1) if m else None)
            return [] if sum(v == item.key for v in votes) >= 2 else [f"a blind solver chose {votes}, not {item.key}"]
        from fractions import Fraction

        shown = "\n".join([item.passage, stem]).strip()
        for _ in range(3):
            m = re.search(r'"answer"\s*:\s*"?\s*(-?[\d,./]+)', self.solver(mm.SOLVE_PROMPT.format(stem=shown)))
            try:
                votes.append(Fraction(m.group(1).replace(",", "")) if m else None)
            except (ValueError, ZeroDivisionError):
                votes.append(None)
        return [] if sum(v == item.answer for v in votes) >= 2 else [f"a blind solver got {votes}, not {item.answer}"]
