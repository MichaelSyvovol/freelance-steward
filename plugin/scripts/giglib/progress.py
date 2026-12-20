from __future__ import annotations

import json
from pathlib import Path

from . import config

STATES = ("todo", "done", "skip")


def path(root: Path) -> Path:
    return root / "progress.json"


def load(root: Path) -> dict:
    data = config.read_json(path(root), {})
    return data if isinstance(data, dict) else {}


def set_step(root: Path, pid: str, step: str, state: str) -> None:
    plat = config.platform(pid)
    if step not in {s["id"] for s in plat["steps"]}:
        raise ValueError(f"unknown step {step!r} for {pid}; steps: {', '.join(s['id'] for s in plat['steps'])}")
    if state not in STATES:
        raise ValueError(f"state: one of {', '.join(STATES)}")
    data = load(root)
    data.setdefault(pid, {})[step] = state
    config.write_atomic(path(root), json.dumps(data, indent=2, sort_keys=True) + "\n")


def guide(root: Path, pid: str) -> str:
    plat, state = config.platform(pid), load(root).get(pid, {})
    marks = {"done": "[x]", "skip": "[-]", "todo": "[ ]"}
    lines = [f"{plat['name']} ({plat['url']})", ""]
    for n, s in enumerate(plat["steps"], 1):
        who = "YOU  " if s["who"] == "you" else "agent"
        lines.append(f"{marks[state.get(s['id'], 'todo')]} {n}. {who} {s['id']}: {s['text']}")
    if plat.get("notes"):
        lines += ["", "Notes:"] + [f"- {x}" for x in plat["notes"]]
    lines += ["", "YOU steps are yours alone; the agent prepares, you act on the site."]
    return "\n".join(lines)


def status(root: Path, enabled: list[str]) -> str:
    data = load(root)
    lines = []
    for plat in config.load_platforms()["platforms"]:
        pid = plat["id"]
        steps = plat["steps"]
        done = sum(1 for s in steps if data.get(pid, {}).get(s["id"]) in ("done", "skip"))
        nxt = next((s for s in steps if data.get(pid, {}).get(s["id"], "todo") == "todo"), None)
        tag = "radar" if pid in enabled else "     "
        tail = f"next: {nxt['id']} ({'YOU' if nxt['who'] == 'you' else 'agent'})" if nxt else "complete"
        lines.append(f"{tag} {plat['name']:<14} {done}/{len(steps)}  {tail}")
    return "\n".join(lines)
