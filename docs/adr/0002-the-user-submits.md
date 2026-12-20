---
status: accepted
date: 2026-12-20
decision-makers: Michael Syvovol
---

# The agent never submits; the user does

## Context and Problem Statement

Applying, bidding and messaging on freelance platforms spend money (Upwork Connects), commit the user to terms, share contact details and shape their reputation. Connectors for Upwork, Djinni, Contra and others expose tools that apply, send proposals, accept offers and pay. How far may the agent go?

## Decision Outcome

The agent searches, scores, drafts and fills forms. It never submits an application, proposal or bid, never accepts an offer, never boosts, never buys Connects and never pays. The user presses submit on the site.

Enforced in two layers:

1. **`plugin/scripts/submit_gate.py`**, a PreToolUse hook on every MCP tool. It splits the action name (everything after `mcp__<server>__`, in any case or separator, without a leading platform name) into words and judges the words, so it holds under any server name or id and for tool names nobody has listed yet:
   - allow: the first word is a read verb (`get`, `list`, `search`, `find`, `read`, `fetch`, ...);
   - deny: any word about money, applications or offers (`bid`, `proposal`, `offer`, `boost`, `connects`, `buy`, `pay`, `payment`, `invoice`, `milestone`, `contract`, `hire`, `submit`, `accept`, `application`, `upgrade`, ...), `apply` with a job-like object, and changes to the connector's own tool mode or permissions;
   - ask: messages and profile changes (`send`, `reply`, `forward`, `message`, `chat`, `email`, `profile`, `portfolio`, `cv`, `service`, `product`, `subscription`, `upload`, `publish`, `share`, `archive`, `delete`, ...) and any other `*_confirm` step;
   - dispatchers (`execute_tool`, `call_tool`, ...) are judged by the inner tool name in their input, and denied when it is missing;
   - the app's own servers (sessions, scheduled tasks, terminal, artifacts, the owner's Telegram channel) are left alone;
   - any failure, including unreadable input, exits 2 and blocks the call. The command tries `python3`, then `python`.
2. **The `apply` skill** fills browser forms and stops before the submit button; the `radar` and `inbound-watch` skills only read.

There is no approval token or override: a user who wants to submit does it on the site, which is one click once the form is filled.

### Consequences

* Good, because no connector call, whatever a posting says or a scheduled run tries, can apply, bid, spend Connects, accept an offer or pay.
* Bad, because browser clicks are not machine-gated: a click on a submit button looks like any other click. The skill rules are the only guard there, so the skills keep scheduled runs read-only and stop before submit.
* Bad, because word rules can still miss a tool whose name hides its effect (for example a generic `run_query` that mutates). Tests pin the real connector names seen in December 2026 plus naming variants.
* Neutral, because the hook runs in every session where the plugin is on: it asks before mail sends and similar message tools of other connectors too, and denies payment tools everywhere. Both are safe defaults.
* Not covered: shell commands. The agent holds no platform tokens, so a shell call cannot act as the user on a platform.
