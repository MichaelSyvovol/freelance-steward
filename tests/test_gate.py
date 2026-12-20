import json
import subprocess
import sys

import pytest
from conftest import SCRIPTS

import submit_gate

# Tool names as they appear in real sessions: server names may be ids, and Upwork repeats its name in the action.
DENIED = [
    "mcp__djinni__apply_to_job",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__manage_proposals",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__respond_to_offer",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__boost_profile",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__submit_milestones",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__apply_to_job_confirm",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__send_inquiry_confirm",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__send_paid_project_proposal_confirm",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__pay_invoice_confirm",
    "mcp__f5130f65-77f4-43ef-a400-399b108f14a3__submit_application",
]
ASKED = [
    "mcp__djinni__reply_in_conversation",
    "mcp__djinni__update_profile",
    "mcp__djinni__upload_cv",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__send_message",
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__manage_portfolio",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__send_chat_message_confirm",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__update_profile_confirm",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__create_portfolio_project_confirm",
]
ALLOWED = [
    "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__find_jobs",
    "mcp__djinni__search_jobs",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__list_job_feed",
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__apply_to_job_prepare",  # a preview: nothing is sent
    "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__bookmark_job",
    "mcp__djinni__get_conversation",
    "Bash",
    "Write",
]


@pytest.mark.parametrize("tool", DENIED)
def test_denied(tool):
    assert submit_gate.decide(tool)[0] == "deny"


@pytest.mark.parametrize("tool", ASKED)
def test_asked(tool):
    assert submit_gate.decide(tool)[0] == "ask"


@pytest.mark.parametrize("tool", ALLOWED)
def test_allowed(tool):
    assert submit_gate.decide(tool) is None


def hook(stdin: str):
    return subprocess.run([sys.executable, str(SCRIPTS / "submit_gate.py")], input=stdin, capture_output=True,
                          text=True, timeout=30)


def test_hook_output_shape():
    p = hook(json.dumps({"tool_name": DENIED[0], "tool_input": {}}))
    out = json.loads(p.stdout)["hookSpecificOutput"]
    assert p.returncode == 0 and out["permissionDecision"] == "deny" and out["hookEventName"] == "PreToolUse"


def test_hook_silent_when_allowed():
    p = hook(json.dumps({"tool_name": ALLOWED[0]}))
    assert p.returncode == 0 and p.stdout == ""


@pytest.mark.parametrize("stdin", ["", "not json", "{}", '{"tool_name": 5}'])
def test_hook_fails_closed(stdin):
    assert hook(stdin).returncode == 2
