"""PreToolUse hook: the agent never applies, bids, spends or pays; messages and profile writes need the user's yes.

Rules work on the words of the MCP action name (after `mcp__<server>__`, any case or separator), so they hold under
any server name or id. Dispatcher tools (`execute_tool` and the like) are judged by the inner tool they would run.
Malformed input exits 2, which blocks the call (fail closed).
"""
from __future__ import annotations

import json
import re
import sys

READ_VERBS = {"get", "list", "search", "find", "read", "fetch", "query", "view", "describe", "download", "count",
              "whoami", "resolve"}
# Money, applications, offers, contracts, and the connector's own permission switches: the user does these on the site.
DENY_WORDS = {"bid", "bids", "proposal", "proposals", "offer", "offers", "boost", "connects", "checkout", "purchase",
              "buy", "pay", "payment", "payments", "invoice", "invoices", "milestone", "milestones", "contract",
              "contracts", "hire", "refund", "withdraw", "upgrade", "application", "applications", "permission",
              "permissions", "submit", "accept"}
APPLY_OBJECTS = {"job", "jobs", "mission", "missions", "project", "projects", "gig", "gigs", "role", "position"}
# Visible to clients or recruiters, or changes the user's public profile: the user approves the exact call.
ASK_WORDS = {"send", "reply", "forward", "message", "messages", "chat", "inquiry", "email", "mail", "dm", "profile",
             "portfolio", "cv", "resume", "service", "services", "product", "products", "subscription",
             "subscriptions", "meeting", "meetings", "feedback", "attachment", "upload", "publish", "preview", "share",
             "invite", "archive", "delete", "trash"}
DISPATCHERS = {"execute_tool", "call_tool", "run_tool", "invoke_tool", "execute_action", "run_action"}
INNER_KEYS = ("tool_name", "tool", "name", "action", "tool_id")
# Owner-facing servers: Telegram replies reach only the owner's own chat; artifacts start private to the owner.
# The app's own session, scheduling and terminal servers never reach a client or a platform.
OWNER_FACING = ("mcp__plugin_telegram_telegram__", "mcp__claude-artifacts__", "mcp__ccd_", "mcp__claude-code-remote__",
                "mcp__scheduled-tasks__", "mcp__terminal__")
PLATFORM_WORDS = {"upwork", "djinni", "contra", "toptal", "freelancehunt", "ateam", "arc"}

DENY_REASON = ("freelance-steward: the agent never submits applications, proposals or bids, never accepts offers, "
               "never spends Connects or money and never changes connector permissions. Show the user the filled "
               "draft; the user submits it on the site.")
ASK_REASON = "freelance-steward: this is visible to clients or recruiters. Approve only if you saw the exact content."
DISPATCH_REASON = ("freelance-steward: dispatcher call without a readable inner tool name. Switch the connector to "
                   "its full tool list instead of the compact mode.")


def words(action: str) -> list[str]:
    snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", action).lower()
    return [w for w in re.split(r"[^a-z0-9]+", snake) if w]


def _action(tool: str) -> str:
    """Everything after mcp__<server>__ (so mcp__s__apply_to_job__v2 keeps apply_to_job)."""
    parts = tool.split("__")
    return "_".join(parts[2:]) if len(parts) > 2 else parts[-1]


def action_words(action: str) -> list[str]:
    """Words of the action, without a leading platform name (upwork__find_jobs -> find, jobs)."""
    ws = words(action)
    return ws[1:] if len(ws) > 1 and ws[0] in PLATFORM_WORDS else ws


def judge(ws: list[str]):
    if not ws or ws[0] in READ_VERBS:
        return None
    s = set(ws)
    if s & DENY_WORDS or ws[-2:] == ["tool", "mode"] \
            or ("apply" in s and (s & APPLY_OBJECTS or len(ws) == 1 or {"quick", "easy"} & s)):
        return "deny", DENY_REASON
    if s & ASK_WORDS or ws[-1] == "confirm":
        return "ask", ASK_REASON
    return None


def decide(tool: str, tool_input=None):
    if not tool.lower().startswith("mcp__") or tool.startswith(OWNER_FACING):
        return None
    ws = action_words(_action(tool))
    if "_".join(ws) in DISPATCHERS:
        inner = next((tool_input[k] for k in INNER_KEYS if isinstance(tool_input, dict)
                      and isinstance(tool_input.get(k), str) and tool_input[k].strip()), None)
        inner_ws = action_words(_action(inner) if inner and inner.lower().startswith("mcp__") else inner or "")
        if not inner_ws or "_".join(inner_ws) in DISPATCHERS:
            return "deny", DISPATCH_REASON
        return judge(inner_ws)
    return judge(ws)


def main() -> int:
    try:
        event = json.loads(sys.stdin.read())
        tool = event["tool_name"]
        if not isinstance(tool, str) or not tool.strip():
            raise TypeError("tool_name is not a non-empty string")
        verdict = decide(tool, event.get("tool_input"))
    except Exception as e:  # noqa: BLE001 - any failure must block, never allow
        print(f"freelance-steward gate: unreadable hook input ({e}); blocking to stay safe", file=sys.stderr)
        return 2
    if verdict:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": verdict[0],
                                                 "permissionDecisionReason": verdict[1]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
