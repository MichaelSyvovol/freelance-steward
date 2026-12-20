from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping, Optional

BANDS = [(90, "priority"), (80, "strong"), (70, "check"), (60, "reserve"), (0, "skip")]
MIN_KNOWN_SHARE = 0.70


@dataclass
class Score:
    total: Optional[float]
    band: str
    known_share: float
    breakdown: dict = field(default_factory=dict)  # criterion -> (value, quote) or None
    unquoted: list = field(default_factory=list)  # criteria dropped because the quote is not in the posting


def _norm(s: str) -> str:
    return " ".join(re.sub(r"[\u2018\u2019]", "'", re.sub(r"[\u201c\u201d]", '"', s)).lower().split())


def quoted(quote, text: str) -> bool:
    """A real quote: two or more words or six or more characters, found in the posting (so "the" proves nothing)."""
    if not isinstance(quote, str):
        return False
    q = _norm(quote)
    return (len(q.split()) >= 2 or len(q) >= 6) and q in _norm(text)


def score(scores: Mapping[str, object], weights: Mapping[str, float], text: str) -> Score:
    """scores: criterion -> {"value": 0..1, "quote": verbatim text from the posting} or None for unknown."""
    breakdown, unquoted = {}, []
    for k in scores:
        if k not in weights:
            raise ValueError(f"unknown criterion {k!r}; use {', '.join(weights)}")
    for k in weights:
        item = scores.get(k)
        if item is None:
            breakdown[k] = None
            continue
        value = item.get("value") if isinstance(item, dict) else None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"{k}: value must be a number from 0 to 1")
        if not quoted(item.get("quote"), text):
            breakdown[k] = None
            unquoted.append(k)
            continue
        breakdown[k] = (float(value), item["quote"].strip())
    wsum = sum(weights.values())
    known = sum(w for k, w in weights.items() if breakdown[k] is not None)
    share = known / wsum if wsum else 0.0
    if not known:
        return Score(None, "check", 0.0, breakdown, unquoted)
    total = round(100 * sum(w * breakdown[k][0] for k, w in weights.items() if breakdown[k] is not None) / known, 1)
    band = next(name for floor, name in BANDS if total >= floor)
    if share < MIN_KNOWN_SHARE - 1e-9 and total >= 70:
        band = "check"
    return Score(total, band, share, breakdown, unquoted)
