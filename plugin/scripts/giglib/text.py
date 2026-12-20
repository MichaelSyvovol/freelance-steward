from __future__ import annotations

import re

PLACEHOLDER = re.compile(r"\[[^\]\n]{1,40}\]|\{[^}\n]{1,40}\}|<[A-Za-z _-]{2,30}>|\bTODO\b|\bTBD\b|\bXXX\b|\blorem ipsum\b",
                         re.IGNORECASE)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\+?\d[\d\s().-]{8,}\d|t\.me/|wa\.me/|\btelegram\b|\bwhatsapp\b|\bskype\b",
                     re.IGNORECASE)
MAX_PROPOSAL = 5000


def _positions(text: str, skills: list) -> list:
    """(first position, index in config) for each focus area mentioned by name or keyword."""
    low = text.lower()
    found = []
    for i, s in enumerate(skills):
        terms = [s["name"], *s.get("keywords", [])]
        hits = [m.start() for t in terms for m in re.finditer(r"(?<!\w)" + re.escape(t.lower()) + r"(?!\w)", low)]
        if hits:
            found.append((min(hits), i))
    return sorted(found)


def focus_problems(text: str, skills: list) -> list[str]:
    """Focus areas must first appear in config order, and the last one stays out of the opening sentence."""
    problems = []
    found = _positions(text, skills)
    order = [i for _, i in found]
    if order and order != sorted(order):
        names = [skills[i]["name"] for i in order]
        problems.append("focus order is " + " > ".join(names) + "; lead with " + skills[0]["name"]
                        + " and keep the configured order")
    if len(skills) > 1:
        first_sentence = re.split(r"(?<=[.!?])\s|\n", text.strip(), maxsplit=1)[0]
        last = skills[-1]
        if _positions(first_sentence, [last]):
            problems.append(f"keep {last['name']} out of the opening sentence; it goes last and light")
    return problems


def proposal_problems(text: str, skills: list) -> list[str]:
    problems = []
    if not text.strip():
        return ["proposal is empty"]
    for m in PLACEHOLDER.finditer(text):
        problems.append(f"placeholder left: {m.group(0)!r}")
    for m in CONTACT.finditer(text):
        problems.append(f"contact detail {m.group(0).strip()!r}: platforms forbid off-platform contact before a contract")
    if len(text) > MAX_PROPOSAL:
        problems.append(f"{len(text)} characters; keep it under {MAX_PROPOSAL}")
    return problems + focus_problems(text, skills)
