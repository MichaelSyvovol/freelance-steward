---
status: accepted
date: 2026-12-20
decision-makers: Michael Syvovol
---

# Standard library only; the agent searches, the scripts decide

## Context and Problem Statement

The radar must read several platforms. Some have connectors (Upwork, Djinni, Contra), one has a public feed and an API with a personal token (Freelancehunt), others open only after approval (A.Team, Arc.dev). Should the plugin ship API clients or scrapers?

## Decision Outcome

No API clients, scrapers or third-party packages. The agent searches with the connectors and browser the user already has and writes candidates as JSON with verbatim quotes. Deterministic Python (standard library, 3.10+) then validates, dedups, applies hard skips and red flags, scores and writes the digest.

### Consequences

* Good, because nothing in the repo holds or needs credentials, platform layout changes do not break code, and every score is traceable to a quote the script checks against the posting text.
* Good, because the rules (weights, bands, skips, flags, 30-day dedup) are unit-tested and identical on every run.
* Bad, because search quality depends on the agent and on which connectors the user has; a scheduled run without them falls back to the browser and may stop at a sign-in page.
* Neutral, because a Freelancehunt API client can be added later behind the same candidate format, with the token kept outside the repo.
