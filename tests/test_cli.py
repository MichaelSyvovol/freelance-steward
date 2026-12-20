import json
import os
import subprocess
import sys

from conftest import SCRIPTS, candidate, write_json

GIG = str(SCRIPTS / "gig.py")


def gig(data, *args):
    env = {**os.environ, "FREELANCE_STEWARD_DATA": str(data)}
    return subprocess.run([sys.executable, GIG, *args], capture_output=True, text=True, encoding="utf-8", env=env,
                          timeout=60)


def test_init_check_status_guide(tmp_path):
    assert gig(tmp_path, "check").returncode == 1  # no config yet
    assert gig(tmp_path, "init").returncode == 0
    assert gig(tmp_path, "init").returncode == 1
    assert "valid" in gig(tmp_path, "check").stdout
    assert "Freelancehunt" in gig(tmp_path, "status").stdout
    assert "YOU" in gig(tmp_path, "guide", "contra").stdout
    assert gig(tmp_path, "step", "contra", "verify", "done").returncode == 0
    assert "[x] 5. YOU   verify" in gig(tmp_path, "guide", "contra").stdout
    out = gig(tmp_path, "platforms").stdout
    assert out.index("upwork") < out.index("arc") and "Always yours" in out


def test_invalid_config_blocks_radar(data):
    cfg = json.loads((data / "config.json").read_text(encoding="utf-8"))
    cfg["floor_rate_usd"] = -1
    write_json(data / "config.json", cfg)
    p = gig(data, "radar", "--in", str(write_json(data / "c.json", [])))
    assert p.returncode != 0 and "floor_rate_usd" in (p.stdout + p.stderr)


def test_radar_writes_digest_and_dedups(data):
    src = write_json(data / "c.json", [candidate(), candidate(id="2", rate_usd_hour=20)])
    dry = gig(data, "radar", "--in", str(src), "--dry-run")
    assert dry.returncode == 0 and "[priority]" in dry.stdout and not (data / "seen.json").exists()
    first = gig(data, "radar", "--in", str(src))
    assert "digest:" in first.stdout and "below floor" in first.stdout
    assert list((data / "digests").glob("*.md"))
    second = gig(data, "radar", "--in", str(src))
    assert "0 new, 0 hard-skipped" in second.stdout


def test_radar_rejects_non_list(data):
    assert gig(data, "radar", "--in", str(write_json(data / "c.json", {"a": 1}))).returncode != 0


def test_inbound_add_and_list(data):
    items = [{"platform": "contra", "channel": "mail", "sender": "team@contra.com", "kind": "status",
              "received": "2026-12-19", "summary": "ID verification approved."},
             {"platform": "upwork", "channel": "mail", "sender": "x@upw0rk.com", "kind": "client",
              "received": "2026-12-20", "summary": "Fake invite."}]
    p = gig(data, "inbound", "add", "--in", str(write_json(data / "i.json", items)))
    assert "1 new item" in p.stdout and "phishing" in p.stdout
    assert "[status] 2026-12-19 contra: ID verification approved." in gig(data, "inbound", "list").stdout
    assert gig(data, "inbound", "add").returncode == 2


def test_text_checks(data):
    good = data / "p.txt"
    good.write_text("I build AI automation with LLM agents, tested with Playwright.", encoding="utf-8")
    assert gig(data, "proposal-check", str(good)).stdout.strip() == "ok"
    bad = data / "b.txt"
    bad.write_text("Unity developer. Mail me@example.com", encoding="utf-8")
    assert gig(data, "proposal-check", str(bad)).returncode == 1
    assert gig(data, "bio-check", str(bad)).returncode == 1


def test_schedule_groups_by_minute(data):
    out = gig(data, "schedule").stdout
    assert "radar: cron '47 9,12,15,18,21 * * *' in Europe/Kyiv" in out
    assert "/freelance-steward:inbound-watch" in out and "only after the user agrees" in out
