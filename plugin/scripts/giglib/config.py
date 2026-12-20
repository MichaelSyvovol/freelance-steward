from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Mapping

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
PLATFORMS_FILE = PLUGIN_ROOT / "data" / "platforms.json"
EXAMPLE_CONFIG = PLUGIN_ROOT / "presets" / "example-config.json"
DATA_ENV = "FREELANCE_STEWARD_DATA"

DEFAULT_WEIGHTS = {"skills": 30, "rate": 25, "hours": 15, "client": 15, "competition": 10, "domain": 5}
ENGAGEMENTS = {"part-time", "full-time", "fixed", "hourly", "audit", "contract"}
_TIME = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")
_TZ = re.compile(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+)*|UTC")


def data_dir(env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return Path(env[DATA_ENV]) if env.get(DATA_ENV) else Path.home() / ".freelance-steward"


def load_platforms() -> dict:
    return json.loads(PLATFORMS_FILE.read_text(encoding="utf-8"))


def platform_ids() -> list[str]:
    return [p["id"] for p in load_platforms()["platforms"]]


def platform(pid: str) -> dict:
    for p in load_platforms()["platforms"]:
        if p["id"] == pid:
            return p
    raise ValueError(f"unknown platform {pid!r}; known: {', '.join(platform_ids())}")


def write_atomic(path: Path, text: str) -> None:
    """Temp file in the same folder, then os.replace: a crash never leaves a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def init(root: Path, force: bool = False) -> Path:
    target = root / "config.json"
    if target.exists() and not force:
        raise FileExistsError(f"{target} exists; edit it, or pass --force to start over from the example")
    write_atomic(target, EXAMPLE_CONFIG.read_text(encoding="utf-8"))
    return target


def load(root: Path) -> dict:
    path = root / "config.json"
    if not path.exists():
        raise FileNotFoundError(f"no config at {path}; run: python gig.py init")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg.setdefault("weights", dict(DEFAULT_WEIGHTS))
    cfg.setdefault("hard_skip_hours", 30)
    cfg.setdefault("certs_held", [])
    cfg.setdefault("region_aliases", [])
    cfg.setdefault("style_file", "")
    cfg.setdefault("inbound_times", [])
    return cfg


def _number(cfg, key, errors, low=0.0):
    v = cfg.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= low:
        errors.append(f"{key}: a number above {low:g} is required")


def validate(cfg: dict) -> list[str]:
    errors: list[str] = []
    skills = cfg.get("skills")
    if not isinstance(skills, list) or not skills:
        errors.append("skills: list at least one focus area, most important first")
    else:
        for i, s in enumerate(skills):
            if not isinstance(s, dict) or not str(s.get("name", "")).strip():
                errors.append(f"skills[{i}]: needs a name")
            elif not isinstance(s.get("keywords"), list) or not all(isinstance(k, str) and k.strip() for k in s["keywords"]):
                errors.append(f"skills[{i}] ({s['name']}): keywords must be a list of words")
    _number(cfg, "floor_rate_usd", errors)
    _number(cfg, "max_hours_week", errors)
    _number(cfg, "hard_skip_hours", errors)
    if not errors and cfg["hard_skip_hours"] < cfg["max_hours_week"]:
        errors.append("hard_skip_hours must be at least max_hours_week")
    eng = cfg.get("engagement")
    if not isinstance(eng, list) or not eng or not set(eng) <= ENGAGEMENTS:
        errors.append(f"engagement: choose from {', '.join(sorted(ENGAGEMENTS))}")
    if not str(cfg.get("region", "")).strip():
        errors.append("region: the country you work from (used for region-locked postings)")
    if not isinstance(cfg.get("timezone"), str) or not _TZ.fullmatch(cfg["timezone"]):
        errors.append("timezone: an IANA name such as Europe/Kyiv")
    for key in ("radar_times", "inbound_times"):
        times = cfg.get(key, [])
        if not isinstance(times, list) or not all(isinstance(t, str) and _TIME.fullmatch(t) for t in times):
            errors.append(f"{key}: a list of HH:MM times")
    if not cfg.get("radar_times"):
        errors.append("radar_times: at least one time")
    known = set(platform_ids())
    plats = cfg.get("platforms")
    if not isinstance(plats, list) or not plats or not set(plats) <= known:
        errors.append(f"platforms: choose from {', '.join(sorted(known))}")
    weights = cfg.get("weights", {})
    if not isinstance(weights, dict) or set(weights) != set(DEFAULT_WEIGHTS) or not all(
            isinstance(w, (int, float)) and not isinstance(w, bool) and w >= 0 for w in weights.values()) \
            or not sum(weights.values()):
        errors.append(f"weights: non-negative numbers for exactly {', '.join(DEFAULT_WEIGHTS)}")
    for key in ("certs_held", "region_aliases"):
        v = cfg.get(key, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            errors.append(f"{key}: a list of strings")
    return errors
