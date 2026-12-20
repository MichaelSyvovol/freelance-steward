import re

import pytest

from giglib import config, progress


def test_example_config_is_valid(cfg):
    assert config.validate(cfg) == []


def test_example_has_no_personal_data():
    raw = config.EXAMPLE_CONFIG.read_text(encoding="utf-8")
    assert not re.search(r"@|https?://|\+\d{6,}|t\.me", raw)


def test_init_refuses_to_overwrite(data):
    with pytest.raises(FileExistsError):
        config.init(data)
    config.init(data, force=True)


def test_missing_config_message(tmp_path):
    with pytest.raises(FileNotFoundError, match="gig.py init"):
        config.load(tmp_path)


def test_data_dir_env(tmp_path):
    assert config.data_dir({config.DATA_ENV: str(tmp_path)}) == tmp_path
    assert config.data_dir({}).name == ".freelance-steward"


@pytest.mark.parametrize("key,value,msg", [
    ("skills", [], "skills"),
    ("skills", [{"name": "AI", "keywords": "llm"}], "keywords"),
    ("floor_rate_usd", 0, "floor_rate_usd"),
    ("max_hours_week", True, "max_hours_week"),
    ("hard_skip_hours", 5, "at least max_hours_week"),
    ("engagement", ["gig"], "engagement"),
    ("region", " ", "region"),
    ("timezone", "Kyiv time", "timezone"),
    ("radar_times", ["9:47"], "radar_times"),
    ("radar_times", [], "radar_times"),
    ("platforms", ["fiverr"], "platforms"),
    ("weights", {"skills": 1}, "weights"),
    ("certs_held", "ISTQB", "certs_held"),
])
def test_validation_errors(cfg, key, value, msg):
    cfg[key] = value
    assert any(msg in e for e in config.validate(cfg))


def test_platform_data_integrity():
    data = config.load_platforms()
    ids = [p["id"] for p in data["platforms"]]
    assert ids == ["upwork", "djinni", "contra", "toptal", "freelancehunt", "ateam", "arc"]
    for p in data["platforms"]:
        assert p["url"].startswith("https://") and p["radar"] in {
            "connector", "connector-or-browser", "public-feed", "after-approval", "none"}
        assert all(re.fullmatch(r"[a-z0-9.-]+\.[a-z]+", d) for d in p["domains"])
        steps = [s["id"] for s in p["steps"]]
        assert len(steps) == len(set(steps)) and all(s["who"] in ("you", "agent") for s in p["steps"])


def test_user_only_actions_are_never_agent_steps():
    for p in config.load_platforms()["platforms"]:
        for s in p["steps"]:
            if s["id"] in ("account", "verify", "payouts", "vetting", "submit-review", "apply", "connects"):
                assert s["who"] == "you", (p["id"], s["id"])


def test_unknown_platform():
    with pytest.raises(ValueError, match="known"):
        config.platform("fiverr")


def test_progress_guide_and_status(data):
    progress.set_step(data, "upwork", "account", "done")
    progress.set_step(data, "upwork", "profile", "skip")
    guide = progress.guide(data, "upwork")
    assert "[x] 1. YOU   account" in guide and "[-] 2. agent profile" in guide and "[ ] 3." in guide
    status = progress.status(data, ["upwork"])
    assert "radar Upwork" in status and "2/9" in status and "next: portfolio (agent)" in status


@pytest.mark.parametrize("args", [("upwork", "nope", "done"), ("upwork", "account", "maybe"), ("fiverr", "x", "done")])
def test_progress_rejects_bad_input(data, args):
    with pytest.raises(ValueError):
        progress.set_step(data, *args)
