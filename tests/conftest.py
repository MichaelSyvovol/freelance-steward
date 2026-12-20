import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugin" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from giglib import config  # noqa: E402


@pytest.fixture
def data(tmp_path, monkeypatch):
    """An initialised data folder holding the example config."""
    monkeypatch.setenv(config.DATA_ENV, str(tmp_path))
    config.init(tmp_path)
    return tmp_path


@pytest.fixture
def cfg(data):
    return config.load(data)


def candidate(**over):
    c = {
        "platform": "upwork", "id": "~01abc", "title": "Build an LLM agent for support triage",
        "url": "https://www.upwork.com/jobs/~01abc",
        "text": "We need an AI automation expert to build an LLM agent. Budget $60/hr, about 8 hrs/week, "
                "payment verified, 5 proposals. Remote, worldwide. Acme Corp.",
        "rate_usd_hour": 60, "hours_week": 8, "engagement": "hourly", "onsite": False, "regions_allowed": [],
        "posted_hours_ago": 1, "proposals": 5,
        "client": {"payment_verified": True, "total_spent_usd": 12000, "rating": 4.9, "company": "Acme Corp"},
        "scores": {
            "skills": {"value": 1.0, "quote": "build an LLM agent"},
            "rate": {"value": 1.0, "quote": "Budget $60/hr"},
            "hours": {"value": 1.0, "quote": "about 8 hrs/week"},
            "client": {"value": 0.9, "quote": "payment verified"},
            "competition": {"value": 0.9, "quote": "5 proposals"},
            "domain": {"value": 0.8, "quote": "AI automation expert"},
        },
    }
    c.update(over)
    return c


def write_json(path: Path, obj) -> Path:
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path
