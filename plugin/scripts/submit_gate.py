"""PreToolUse hook: the agent never applies, bids, spends or pays; messages and profile writes need the user's yes.

Matches on the MCP action name (the part after the last "__"), so it works under any server name or id.
Malformed input exits 2, which blocks the call (fail closed).
"""
from __future__ import annotations

import json
import re
import sys

# The user does these on the site: applications, proposals (they spend Connects), offers, boosts, payments.
DENY = re.compile(
    r"(?:apply_to_job|submit_application|create_application|manage_proposals|respond_to_offer|boost_profile"
    r"|submit_milestones|send_inquiry|send_paid_project_proposal|buy_product|pay_invoice|send_direct_payment)"
    r"(?:_confirm)?")
# Visible to clients or recruiters: the user approves the exact text in the permission prompt.
ASK = re.compile(
    r"(?:send_message|reply_in_conversation|send_chat_message|update_profile|manage_portfolio|upload_cv|upload_resume"
    r"|(?:create|update)_(?:portfolio_project|productized_service|subscription))(?:_confirm)?")

DENY_REASON = ("freelance-steward: the agent never submits applications, proposals or bids, never spends Connects "
               "and never pays. Show the user the filled draft; the user submits it on the site.")
ASK_REASON = "freelance-steward: this is visible to clients or recruiters. Approve only if you saw the exact text."


def decide(tool: str):
    if not tool.startswith("mcp__"):
        return None
    action = tool.rsplit("__", 1)[-1].lower()
    if DENY.fullmatch(action):
        return "deny", DENY_REASON
    if ASK.fullmatch(action):
        return "ask", ASK_REASON
    return None


def main() -> int:
    try:
        event = json.loads(sys.stdin.read())
        tool = event["tool_name"]
        if not isinstance(tool, str):
            raise TypeError("tool_name is not a string")
    except (ValueError, KeyError, TypeError) as e:
        print(f"freelance-steward gate: unreadable hook input ({e}); blocking to stay safe", file=sys.stderr)
        return 2
    verdict = decide(tool)
    if verdict:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": verdict[0],
                                                 "permissionDecisionReason": verdict[1]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
