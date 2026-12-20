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

1. **`plugin/scripts/submit_gate.py`**, a PreToolUse hook on every MCP tool. It matches the action name (after the last `__`), so it works under any server name or id:
   - deny: `apply_to_job`, `submit_application`, `create_application`, `manage_proposals`, `respond_to_offer`, `boost_profile`, `submit_milestones`, `send_inquiry`, `send_paid_project_proposal`, `buy_product`, `pay_invoice`, `send_direct_payment` (and their `_confirm` forms);
   - ask: messages and profile writes (`send_message`, `reply_in_conversation`, `send_chat_message`, `update_profile`, `manage_portfolio`, `upload_cv`, `upload_resume`, create or update of portfolio projects, services and subscriptions);
   - unreadable hook input exits 2 and blocks the call.
2. **The `apply` skill** fills browser forms and stops before the submit button.

There is no approval token or override: a user who wants to submit does it on the site, which is one click once the form is filled.

### Consequences

* Good, because no prompt injection in a posting, no misread "yes" and no scheduled run can spend Connects or send an application.
* Bad, because browser clicks are not machine-gated: a click on a submit button looks like any other click. The skill rule is the only guard there.
* Bad, because the deny and ask lists are name-based; a connector that names its submit tool differently is not covered until it is added. Tests pin the names seen in December 2026.
* Neutral, because the ask rule also prompts for message tools of non-platform connectors with the same names (for example mail `send_message`); that prompt is a safe default.
