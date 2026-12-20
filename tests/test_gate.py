import json
import subprocess
import sys

import pytest
from conftest import ROOT, SCRIPTS

import submit_gate

UP = "mcp__b5c03942-027b-48b9-83b6-41f1f1f850a4__upwork__"
CONTRA = "mcp__2a9f49cb-cd5b-494f-aab7-c58538d302ff__"
GMAIL = "mcp__872d2575-8ab6-4cee-92b6-da471b3969ca__"

# Tool names as they appear in real sessions (server names may be ids), plus naming variants from the reviews.
DENIED = [
    "mcp__djinni__apply_to_job",
    UP + "manage_proposals", UP + "respond_to_offer", UP + "boost_profile", UP + "submit_milestones",
    UP + "set_tool_mode", UP + "set_tool_permission", UP + "submit_feedback",
    CONTRA + "apply_to_job_confirm", CONTRA + "apply_to_job_prepare",
    CONTRA + "send_paid_project_proposal_confirm", CONTRA + "pay_invoice_confirm", CONTRA + "create_invoice_confirm",
    CONTRA + "send_invoice_draft_confirm", CONTRA + "create_payment_link_confirm",
    CONTRA + "publish_payment_link_confirm", CONTRA + "admin_soft_approve_contra_labs_task_payment_confirm",
    CONTRA + "send_direct_payment_prepare", CONTRA + "buy_product_confirm",
    "mcp__f5130f65-77f4-43ef-a400-399b108f14a3__submit_application",
    "mcp__f5130f65-77f4-43ef-a400-399b108f14a3__create_application",
    "mcp__x__submit_proposal", "mcp__x__place_bid", "mcp__x__accept_offer", "mcp__x__buy_connects",
    "mcp__x__fund_milestone", "mcp__x__quick_apply", "mcp__x__apply", "mcp__x__applyToJob", "mcp__x__apply-to-job",
    "mcp__x__apply_to_job__v2", "mcp__x__sign_contract", "mcp__x__upgrade_plan", "mcp__x__checkout",
    "MCP__x__apply_to_job",
]
ASKED = [
    "mcp__djinni__reply_in_conversation", "mcp__djinni__update_profile", "mcp__djinni__upload_cv",
    "mcp__djinni__create_subscription", "mcp__djinni__archive_conversation",
    UP + "send_message", UP + "manage_portfolio", UP + "manage_meetings", UP + "confirm_preview",
    UP + "start_attachment_upload",
    CONTRA + "send_chat_message_confirm", CONTRA + "send_inquiry_confirm", CONTRA + "update_profile_confirm", CONTRA + "create_portfolio_project_confirm",
    CONTRA + "create_product_confirm", CONTRA + "delete_portfolio_project_confirm", CONTRA + "revert_mcp_write_confirm",
    GMAIL + "send_message", GMAIL + "reply", GMAIL + "forward", GMAIL + "trash_message",
    "mcp__x__send_email", "mcp__x__sendMessage",
]
ALLOWED = [
    UP + "find_jobs", UP + "get_preview", UP + "list_freelancer_proposals", UP + "list_offers", UP + "save_job",
    UP + "search_tools", UP + "get_tool_help",
    "mcp__djinni__search_jobs", "mcp__djinni__get_conversation",
    CONTRA + "list_job_feed", CONTRA + "bookmark_job", CONTRA + "get_invoice_status", CONTRA + "list_invoices_sent",
    GMAIL + "search_threads", GMAIL + "create_draft",
    "mcp__plugin_telegram_telegram__reply", "mcp__claude-artifacts__publish_version",
    "mcp__ccd_session_mgmt__send_message", "mcp__4b755e07-876f-44f4-9139-2994e245e719__create_pull_request",
    "Bash", "Write",
]


@pytest.mark.parametrize("tool", DENIED)
def test_denied(tool):
    assert submit_gate.decide(tool) == ("deny", submit_gate.DENY_REASON)


@pytest.mark.parametrize("tool", ASKED)
def test_asked(tool):
    assert submit_gate.decide(tool)[0] == "ask"


@pytest.mark.parametrize("tool", ALLOWED)
def test_allowed(tool):
    assert submit_gate.decide(tool) is None


@pytest.mark.parametrize("inner,verdict", [
    ("find_jobs", None), ("upwork__manage_proposals", "deny"), ("send_message", "ask"),
    ("mcp__b5c__upwork__respond_to_offer", "deny"), ("execute_tool", "deny"),
])
def test_dispatcher_judged_by_inner_tool(inner, verdict):
    got = submit_gate.decide(UP + "execute_tool", {"tool_name": inner})
    assert (got[0] if got else None) == verdict


@pytest.mark.parametrize("tool_input", [None, {}, {"tool_name": ""}, {"tool_name": 5}, "manage_proposals"])
def test_dispatcher_without_inner_name_denied(tool_input):
    assert submit_gate.decide(UP + "execute_tool", tool_input)[0] == "deny"


def hook(stdin: str):
    return subprocess.run([sys.executable, str(SCRIPTS / "submit_gate.py")], input=stdin, capture_output=True,
                          text=True, timeout=30)


def test_hook_output_shape():
    p = hook(json.dumps({"tool_name": DENIED[0], "tool_input": {}}))
    out = json.loads(p.stdout)["hookSpecificOutput"]
    assert p.returncode == 0 and out["permissionDecision"] == "deny" and out["hookEventName"] == "PreToolUse"


def test_hook_reads_dispatcher_input():
    p = hook(json.dumps({"tool_name": UP + "execute_tool", "tool_input": {"tool_name": "manage_proposals"}}))
    assert json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_hook_silent_when_allowed():
    p = hook(json.dumps({"tool_name": ALLOWED[0]}))
    assert p.returncode == 0 and p.stdout == ""


@pytest.mark.parametrize("stdin", ["", "not json", "{}", '{"tool_name": 5}', '{"tool_name": ""}', "[1]"])
def test_hook_fails_closed(stdin):
    assert hook(stdin).returncode == 2


def test_hooks_json_command_runs_through_the_shell():
    """The exact hooks.json command, run by a POSIX shell as Claude Code does, blocks and allows as expected."""
    import shutil
    sh = shutil.which("sh") or shutil.which("bash")
    if not sh:
        pytest.skip("no POSIX shell")
    cmd = json.loads((ROOT / "plugin" / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    cmd = cmd["hooks"]["PreToolUse"][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}",
                                                                      (ROOT / "plugin").as_posix())
    deny = subprocess.run([sh, "-c", cmd], input=json.dumps({"tool_name": DENIED[0]}), capture_output=True, text=True,
                          timeout=60)
    assert deny.returncode == 0 and '"deny"' in deny.stdout
    bad = subprocess.run([sh, "-c", cmd], input="garbage", capture_output=True, text=True, timeout=60)
    assert bad.returncode == 2
