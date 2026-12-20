from __future__ import annotations

import re
import unicodedata

PLACEHOLDER = re.compile(r"\[[^\]\n]{1,40}\](?!\()|\{[^}\n]{1,40}\}|<[A-Za-z0-9 _-]{2,30}>|\bTODO\b|\bTBD\b|\bFIXME\b"
                         r"|\bXXX\b|\blorem ipsum\b", re.IGNORECASE)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\w+\s*[\[(]\s*at\s*[\])]\s*\w+|mailto:|t\.me/|telegram\.me/|tg://|wa\.me/"
                     r"|linkedin\.com/in/|calendly\.com/|\btelegram\b|\bwhatsapp\b|\bskype\b|\bdiscord\b",
                     re.IGNORECASE)
PHONE = re.compile(r"\+?\d[\d\s().\u2010-\u2015-]{7,}\d")
MAX_PROPOSAL = 5000


def normalize(text: str) -> str:
    """NFKC, with zero-width and other invisible format characters removed, so they cannot hide a contact."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", text) if unicodedata.category(ch) != "Cf")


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
    """Profile-level text (headline, bio, overview, note): the first focus area appears and leads, the others follow
    in config order, and the last one stays out of the opening sentence."""
    text = normalize(text)
    problems = []
    found = _positions(text, skills)
    order = [i for _, i in found]
    if 0 not in order:
        problems.append(f"{skills[0]['name']} is missing; profile text leads with it")
    elif order != sorted(order):
        names = [skills[i]["name"] for i in order]
        problems.append("focus order is " + " > ".join(names) + "; lead with " + skills[0]["name"]
                        + " and keep the configured order")
    if len(skills) > 1:
        first_sentence = re.split(r"(?<=[.!?])\s|\n", text.strip(), maxsplit=1)[0]
        last = skills[-1]
        if _positions(first_sentence, [last]):
            problems.append(f"keep {last['name']} out of the opening sentence; it goes last and light")
    return problems


def proposal_problems(text: str) -> list[str]:
    """Proposals, cover letters and portfolio write-ups are tailored to one job or project, so there is no
    focus-order rule here: only what must never reach a client."""
    text = normalize(text)
    if not text.strip():
        return ["text is empty"]
    if len(text) > MAX_PROPOSAL:
        return [f"{len(text)} characters; keep it under {MAX_PROPOSAL}"]
    problems = [f"placeholder left: {m.group(0)!r}" for m in PLACEHOLDER.finditer(text)]
    contacts = [m.group(0).strip() for m in CONTACT.finditer(text)]
    contacts += [m.group(0).strip() for m in PHONE.finditer(text) if sum(ch.isdigit() for ch in m.group(0)) >= 10]
    problems += [f"contact detail {c!r}: platforms forbid off-platform contact before a contract" for c in contacts]
    return problems
