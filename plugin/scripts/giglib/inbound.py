from __future__ import annotations

import hashlib
import json
from email.utils import parseaddr
from pathlib import Path

from . import config

KINDS = ("status", "client", "recruiter", "other")  # status mail (accepted, verified, next screening step) first
CHANNELS = ("mail", "platform")
FIELDS = {"platform", "channel", "sender", "kind", "received", "summary", "next_step", "deadline", "url"}
MAX_SUMMARY = 300


def sender_ok(sender: str, platform_id: str) -> bool:
    """The address's own domain is a platform domain or its subdomain; display names and lookalikes do not count."""
    addr = parseaddr(sender)[1].lower()
    if addr.count("@") != 1:
        return False
    domain = addr.rsplit("@", 1)[1].rstrip(".")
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
    if not isinstance(item.get("received"), str) or not item["received"].strip():
        errors.append("received: ISO date or time")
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
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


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
