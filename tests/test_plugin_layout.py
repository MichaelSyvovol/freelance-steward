import json
import re

from conftest import ROOT

PLUGIN = ROOT / "plugin"
SKILLS = ["onboarding", "platform-setup", "portfolio", "radar", "inbound-watch", "apply"]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_marketplace_points_at_plugin_folder():
    entry = load(ROOT / ".claude-plugin" / "marketplace.json")["plugins"][0]
    manifest = load(PLUGIN / ".claude-plugin" / "plugin.json")
    assert entry["source"] == "./plugin" and entry["name"] == manifest["name"] == "freelance-steward"
    assert entry["description"] == manifest["description"]


def test_release_files_agree():
    manifest = load(PLUGIN / ".claude-plugin" / "plugin.json")
    assert load(ROOT / ".release-please-manifest.json")["."] == manifest["version"]
    extra = load(ROOT / "release-please-config.json")["packages"]["."]["extra-files"][0]
    assert extra["path"] == "plugin/.claude-plugin/plugin.json"


def test_hook_runs_gate_script():
    cmd = load(PLUGIN / "hooks" / "hooks.json")["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    assert "submit_gate.py" in cmd and "(exit 2)" in cmd
    assert (PLUGIN / "scripts" / "submit_gate.py").exists()


def test_every_skill_has_frontmatter_and_existing_references():
    for name in SKILLS:
        body = (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", body)
        assert front and front.group(1) == name and len(front.group(2)) > 40, name
        for ref in re.findall(r"`(references/[\w.-]+)`", body):
            assert (PLUGIN / "skills" / name / ref).exists(), (name, ref)
        for cmd in re.findall(r"gig\.py ([a-z-]+)", body):
            assert cmd in {"init", "check", "platforms", "status", "guide", "step", "radar", "inbound",
                           "proposal-check", "bio-check", "schedule"}, (name, cmd)


def test_platform_guides_exist_for_every_platform():
    ids = [p["id"] for p in load(PLUGIN / "data" / "platforms.json")["platforms"]]
    for pid in ids:
        assert (PLUGIN / "skills" / "platform-setup" / "references" / f"{pid}.md").exists(), pid


def test_no_personal_data_in_shipped_files():
    pattern = re.compile(r"[\w.+-]+@(?!example\.com)[\w-]+\.(?:com|net|org|io|ua)\b|gh[op]_[A-Za-z0-9]{20,}|"
                         r"linkedin\.com/in/|t\.me/\w")
    for path in [*PLUGIN.rglob("*"), ROOT / "README.md"]:
        if path.is_file() and path.suffix in {".md", ".json", ".py"}:
            assert not pattern.search(path.read_text(encoding="utf-8")), path
