from __future__ import annotations

import re
from datetime import datetime, timedelta

from . import scoring

SEEN_DAYS = 30
FRESH_HOURS = 3
FRESH_PROPOSALS = 10
_WORLDWIDE = {"worldwide", "anywhere", "global", "any"}
_FLAG_PATTERNS = {
    "deposit or fee asked": r"\b(?:deposit|upfront (?:fee|payment)|registration fee|pay (?:a|the) fee|buy (?:a|the) starter kit)\b",
    "off-platform contact": r"(?:\btelegram\b|\bwhatsapp\b|\bskype\b|\bsignal app\b|t\.me/|wa\.me/|outside (?:of )?(?:upwork|the platform)"
                            r"|contact me (?:at|on|via)|email me at|[\w.+-]+@[\w-]+\.[\w.]+)",
}


def key(c: dict) -> str:
    return f"{c['platform']}:{c['id']}"


def validate(c: dict) -> list[str]:
    errors = []
    for k in ("platform", "id", "title", "url", "text"):
        if not isinstance(c.get(k), str) or not c[k].strip():
            errors.append(f"{k} is required")
    if not str(c.get("url", "")).startswith("https://"):
        errors.append("url must start with https://")
    return errors


def hard_skips(c: dict, cfg: dict) -> list[str]:
    reasons = []
    hours = c.get("hours_week")
    if isinstance(hours, (int, float)) and hours >= cfg["hard_skip_hours"]:
        reasons.append(f"{hours:g} h/week (limit {cfg['hard_skip_hours']:g})")
    eng = c.get("engagement")
    if eng and eng not in cfg["engagement"]:
        reasons.append(f"engagement {eng} not in {', '.join(cfg['engagement'])}")
    if c.get("onsite") is True:
        reasons.append("onsite")
    regions = [r.strip().lower() for r in c.get("regions_allowed") or [] if isinstance(r, str)]
    if regions and not set(regions) & _WORLDWIDE and cfg["region"].strip().lower() not in regions:
        reasons.append(f"region excludes {cfg['region']}")
    rate = c.get("rate_usd_hour")
    if isinstance(rate, (int, float)) and rate < cfg["floor_rate_usd"]:
        reasons.append(f"${rate:g}/h below floor ${cfg['floor_rate_usd']:g}/h")
    held = {x.lower() for x in cfg.get("certs_held", [])}
    missing = [x for x in c.get("required_certs") or [] if x.lower() not in held]
    if missing:
        reasons.append("missing required cert: " + ", ".join(missing))
    return reasons


def red_flags(c: dict) -> list[str]:
    flags = [name for name, pat in _FLAG_PATTERNS.items() if re.search(pat, c["text"], re.IGNORECASE)]
    flags += [f for f in c.get("flags") or [] if isinstance(f, str) and f not in flags]
    client = c.get("client") or {}
    if c["platform"] == "upwork":
        if client.get("payment_verified") is False:
            flags.append("payment not verified")
        if client.get("total_spent_usd") == 0:
            flags.append("client has zero spend")
        rating = client.get("rating")
        if isinstance(rating, (int, float)) and rating < 4:
            flags.append(f"client rating {rating:g} < 4")
    elif not str(client.get("company") or "").strip():
        flags.append("no company named")
    return flags


def is_fresh(c: dict) -> bool:
    age, props = c.get("posted_hours_ago"), c.get("proposals")
    return (isinstance(age, (int, float)) and age < FRESH_HOURS
            and isinstance(props, (int, float)) and props < FRESH_PROPOSALS)


def prune(seen: dict, now: datetime) -> dict:
    cutoff = now - timedelta(days=SEEN_DAYS)
    kept = {}
    for k, ts in seen.items():
        try:
            if datetime.fromisoformat(ts) >= cutoff:
                kept[k] = ts
        except (TypeError, ValueError):
            pass
    return kept


def run(candidates: list, cfg: dict, seen: dict, now: datetime):
    """Returns (results, skipped, invalid, seen). Results and skipped are new postings only."""
    seen = prune(seen, now)
    results, skipped, invalid = [], [], []
    for c in candidates:
        errs = validate(c) if isinstance(c, dict) else ["not an object"]
        if errs:
            invalid.append((c.get("id") if isinstance(c, dict) else None, errs))
            continue
        k = key(c)
        if k in seen:
            continue
        seen[k] = now.isoformat(timespec="seconds")
        reasons = hard_skips(c, cfg)
        if reasons:
            skipped.append((c, reasons))
            continue
        s = scoring.score(c.get("scores") or {}, cfg["weights"], c["text"])
        results.append({"c": c, "score": s, "flags": red_flags(c), "fresh": is_fresh(c)})
    results.sort(key=lambda r: (-(r["score"].total or 0), not r["fresh"]))
    return results, skipped, invalid, seen


def digest(results, skipped, invalid, now: datetime) -> str:
    lines = [f"# Gig radar {now:%Y-%m-%d %H:%M}", "",
             f"{len(results)} new, {len(skipped)} hard-skipped, {len(invalid)} invalid. "
             "Nothing was applied to; pick one and run the apply skill together.", ""]
    for r in results:
        c, s = r["c"], r["score"]
        total = "n/a" if s.total is None else f"{s.total:g}"
        tags = (" · FRESH" if r["fresh"] else "") + (" · RED FLAGS" if r["flags"] else "")
        lines += [f"## [{s.band}] {total} · {c['title']}{tags}", f"{c['platform']} · {c['url']}",
                  f"Known: {round(100 * s.known_share)}%"]
        for crit, item in s.breakdown.items():
            if item is not None:
                lines.append(f"- {crit} {item[0]:.2f}: \"{item[1]}\"")
        if s.unquoted:
            lines.append("- dropped (quote not found in posting): " + ", ".join(s.unquoted))
        if r["flags"]:
            lines.append("- red flags: " + "; ".join(r["flags"]))
        lines.append("")
    if skipped:
        lines += ["## Hard skips", ""] + [f"- {c['title']} ({c['platform']}): {'; '.join(rs)}" for c, rs in skipped] + [""]
    if invalid:
        lines += ["## Invalid candidates", ""] + [f"- {i}: {'; '.join(e)}" for i, e in invalid] + [""]
    return "\n".join(lines)
