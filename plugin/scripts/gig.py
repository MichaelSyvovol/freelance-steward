"""freelance-steward CLI. Run `python gig.py <command> -h` for each command's options."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from giglib import config, inbound, progress, radar, text  # noqa: E402


def _cfg(root: Path) -> dict:
    cfg = config.load(root)
    errors = config.validate(cfg)
    if errors:
        raise SystemExit("config.json is not valid:\n- " + "\n- ".join(errors))
    return cfg


def _read_json_file(path: str):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"cannot read JSON from {path}: {e}")


def cmd_init(a, root):
    print(f"wrote {config.init(root, a.force)} from the example; edit it with the onboarding skill, then run: check")


def cmd_check(a, root):
    errors = config.validate(config.load(root))
    if errors:
        print("config.json needs fixes:\n- " + "\n- ".join(errors))
        return 1
    print(f"config.json is valid ({root})")


def cmd_platforms(a, root):
    data = config.load_platforms()
    for n, p in enumerate(data["platforms"], 1):
        print(f"{n}. {p['id']:<14} {p['name']:<14} radar: {p['radar']:<21} {p['url']}")
    print("\nAlways yours: " + "; ".join(data["you_only"]) + ".")


def cmd_status(a, root):
    print(progress.status(root, _cfg(root)["platforms"]))


def cmd_guide(a, root):
    print(progress.guide(root, a.platform))


def cmd_step(a, root):
    progress.set_step(root, a.platform, a.step, a.state)
    print(f"{a.platform} {a.step}: {a.state}")


def cmd_radar(a, root):
    cfg = _cfg(root)
    candidates = _read_json_file(a.input)
    if not isinstance(candidates, list):
        raise SystemExit("radar input must be a JSON list of candidates")
    now = datetime.now().replace(microsecond=0)
    seen_path = root / "seen.json"
    results, skipped, invalid, seen = radar.run(candidates, cfg, config.read_json(seen_path, {}), now)
    report = radar.digest(results, skipped, invalid, now)
    if not a.dry_run:
        # The digest first: a posting is marked seen only once it is in a digest the user can read.
        out = root / "digests" / f"{now:%Y-%m-%d-%H%M%S}.md"
        config.write_atomic(out, report + "\n")
        config.write_atomic(seen_path, json.dumps(seen, indent=1, sort_keys=True) + "\n")
        print(f"digest: {out}\n")
    print(report)


def cmd_inbound(a, root):
    if a.action == "add":
        data = _read_json_file(a.input)
        added = 0
        for item in data if isinstance(data, list) else [data]:
            try:
                ok, iid = inbound.add(root, item)
            except (ValueError, AttributeError, TypeError) as e:
                print(f"rejected: {e}")
                continue
            added += ok
            print(("added " if ok else "already logged ") + iid)
        print(f"{added} new item(s) in {inbound.log_path(root)}")
    else:
        for i in inbound.ordered(inbound.load(root))[: a.limit]:
            extra = "".join(f" · {k}: {radar.clean(i[k])}" for k in ("next_step", "deadline", "url") if i.get(k))
            print(f"[{i['kind']}] {i['received']} {i['platform']}: {radar.clean(i['summary'])}{extra}")


def _text_check(a, root, fn):
    problems = fn(Path(a.file).read_text(encoding="utf-8"), _cfg(root)["skills"])
    if problems:
        print("fix before showing it to the user:\n- " + "\n- ".join(problems))
        return 1
    print("ok")


def cmd_schedule(a, root):
    cfg = _cfg(root)
    for name, key, skill in (("radar", "radar_times", "radar"), ("inbound watch", "inbound_times", "inbound-watch")):
        by_minute: dict[str, list[str]] = {}
        for t in cfg.get(key, []):
            h, m = t.split(":")
            by_minute.setdefault(str(int(m)), []).append(str(int(h)))
        for minute, hours in sorted(by_minute.items()):
            print(f"{name}: cron '{minute} {','.join(hours)} * * *' in {cfg['timezone']} -> run /freelance-steward:{skill}")
    print("\nCreate these as scheduled tasks only after the user agrees; they keep running until removed.")


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="gig.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="copy the example config into the data folder").add_argument("--force", action="store_true")
    sub.add_parser("check", help="validate config.json")
    sub.add_parser("platforms", help="list platforms in registration order")
    sub.add_parser("status", help="registration progress on every platform")
    g = sub.add_parser("guide", help="step-by-step checklist for one platform")
    g.add_argument("platform")
    s = sub.add_parser("step", help="mark a checklist step")
    s.add_argument("platform")
    s.add_argument("step")
    s.add_argument("state", choices=progress.STATES)
    r = sub.add_parser("radar", help="filter, score and dedup candidates, write a digest")
    r.add_argument("--in", dest="input", required=True, help="JSON list of candidates")
    r.add_argument("--dry-run", action="store_true", help="do not record seen postings or write a digest")
    i = sub.add_parser("inbound", help="facts-only log of status mail and client or recruiter messages")
    i.add_argument("action", choices=("add", "list"))
    i.add_argument("--in", dest="input", help="JSON object or list (for add)")
    i.add_argument("--limit", type=int, default=20)
    sub.add_parser("proposal-check", help="lint a proposal or portfolio write-up: placeholders, contact details"
                   ).add_argument("file")
    sub.add_parser("bio-check", help="lint profile text: focus order plus the proposal checks").add_argument("file")
    sub.add_parser("schedule", help="print the radar and inbound schedules as cron lines")
    a = p.parse_args(argv)
    if a.cmd == "inbound" and a.action == "add" and not a.input:
        p.error("inbound add needs --in")
    root = config.data_dir()
    handlers = {"init": cmd_init, "check": cmd_check, "platforms": cmd_platforms, "status": cmd_status,
                "guide": cmd_guide, "step": cmd_step, "radar": cmd_radar, "inbound": cmd_inbound,
                "schedule": cmd_schedule,
                "proposal-check": lambda a, r: _text_check(a, r, lambda t, sk: text.proposal_problems(t)),
                "bio-check": lambda a, r: _text_check(
                    a, r, lambda t, sk: text.focus_problems(t, sk) + text.proposal_problems(t))}
    try:
        return handlers[a.cmd](a, root) or 0
    except (FileNotFoundError, FileExistsError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
