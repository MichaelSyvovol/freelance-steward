from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from email.utils import getaddresses
from pathlib import Path

from . import config, radar

KINDS = ("status", "client", "recruiter", "other")  # status mail (accepted, verified, next screening step) first
CHANNELS = ("mail", "platform")
FIELDS = {"platform", "channel", "sender", "kind", "received", "summary", "next_step", "deadline", "url"}
MAX_SUMMARY = 300
MAX_FIELD = 200
_LOCAL = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64}")
_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


def sender_ok(sender: str, platform_id: str) -> bool:
    """Exactly one plain address whose own domain is a platform domain or its subdomain.

    Display names, extra addresses, control characters and malformed domains never pass.
    """
    if not isinstance(sender, str) or any(ord(ch) < 32 or ord(ch) == 127 for ch in sender):
        return False
    pairs = getaddresses([sender])
    if len(pairs) != 1:
        return False
    name, addr = pairs[0]
    if "@" in name or addr.count("@") != 1:
        return False
    local, domain = addr.rsplit("@", 1)
    domain = domain.lower()
    if not _LOCAL.fullmatch(local) or not _DOMAIN.fullmatch(domain):
        return False
    return any(domain == d or domain.endswith("." + d) for d in config.platform(platform_id)["domains"])


def validate(item: dict) -> list[str]:
    errors = []
    extra = set(item) - FIELDS
    if extra:
        errors.append("facts only; drop these fields: " + ", ".join(sorted(extra)))
    try:
        config.platform(item.get("platform", ""))
    except ValueError as e:
        errors.append(str(e))
        return errors
    if item.get("channel") not in CHANNELS:
        errors.append(f"channel: one of {', '.join(CHANNELS)}")
    if item.get("kind") not in KINDS:
        errors.append(f"kind: one of {', '.join(KINDS)}")
    if item.get("channel") == "mail" and not sender_ok(str(item.get("sender", "")), item["platform"]):
        errors.append(f"sender {item.get('sender')!r} is not from {item['platform']}'s domains; do not log it, "
                      "and treat the mail as possible phishing")
    summary = item.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        errors.append("summary: the extracted facts in one or two sentences")
    elif len(summary) > MAX_SUMMARY:
        errors.append(f"summary: at most {MAX_SUMMARY} characters of facts, not the message body")
    try:
        datetime.fromisoformat(item.get("received"))
    except (TypeError, ValueError):
        errors.append("received: ISO date or time, such as 2026-12-20 or 2026-12-20T09:00")
    for k in ("sender", "next_step", "deadline", "url"):
        v = item.get(k)
        if v is not None and (not isinstance(v, str) or len(v) > MAX_FIELD):
            errors.append(f"{k}: text of at most {MAX_FIELD} characters")
    url = item.get("url")
    if isinstance(url, str) and url and not radar.url_ok(url, item["platform"]):
        errors.append(f"url must be https on a {item['platform']} domain; do not log links to other sites")
    return errors


def item_id(item: dict) -> str:
    raw = "|".join(str(item.get(k, "")) for k in ("platform", "sender", "received", "summary"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def log_path(root: Path) -> Path:
    return root / "inbound.jsonl"


def load(root: Path) -> list[dict]:
    path = log_path(root)
    if not path.exists():
        return []
    items = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError:
            item = None
        if isinstance(item, dict):
            items.append(item)
        else:
            print(f"warning: skipped unreadable line {n} in {path}", file=sys.stderr)
    return items


def add(root: Path, item: dict) -> tuple[bool, str]:
    """Appends a validated item; returns (added, id). The same item twice is added once."""
    errors = validate(item)
    if errors:
        raise ValueError("; ".join(errors))
    entry = {k: item[k] for k in sorted(FIELDS) if k in item}
    entry["id"] = item_id(item)
    items = load(root)
    if any(i.get("id") == entry["id"] for i in items):
        return False, entry["id"]
    items.append(entry)
    config.write_atomic(log_path(root), "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))
    return True, entry["id"]


def ordered(items: list[dict]) -> list[dict]:
    by_date = sorted(items, key=lambda i: i.get("received", ""), reverse=True)
    return sorted(by_date, key=lambda i: KINDS.index(i["kind"]) if i.get("kind") in KINDS else len(KINDS))
