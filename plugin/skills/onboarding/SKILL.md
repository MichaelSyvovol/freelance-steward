---
name: onboarding
description: Use when the user wants to start freelancing or a side gig, set up freelance-steward, register on freelance platforms (Upwork, Djinni, Contra, Toptal, Freelancehunt, A.Team, Arc.dev), or asks "where do I start", "set up my freelance profile", "onboard me". Run once; run again to change skills, rate, hours or platforms.
---

# Onboarding

Turns the user's answers into `config.json` in the data folder (`~/.freelance-steward`, or `FREELANCE_STEWARD_DATA`) and gives them the route through the platforms. Nothing personal goes into any repository.

CLI: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gig.py" <command>` (use `python3` where `python` is missing); below written as `gig.py <command>`.

## Steps

1. Run `gig.py check`. If a valid config exists, show `gig.py status` and ask what to change; otherwise run `gig.py init` (it copies the example config).
2. Ask these three questions in one message, each with the example value as the default:
   - **Focus areas, most important first**, with a few search keywords each. The order is the order every bio, headline and proposal follows: the first leads, the last stays light. The example user leads with AI automation, then QA / test automation, with game development last.
   - **Money and time**: floor hourly rate in USD (the radar skips anything below it), max hours per week (scores drop above it), the weekly hours that are a hard skip (default 30), engagement types (part-time, fixed, hourly, audit).
   - **Where and when**: country you work from and the region names that include it (for example UA, Europe, EMEA; region-locked postings that name none of them are skipped), IANA timezone, radar times (example: 09:47, 12:47, 15:47, 18:47, 21:47) and inbound-check times (three a day), certificates you hold, platforms to search, and an optional path to a file describing your writing style.
3. Write the answers into `config.json` (keep the keys of the example; remove `_comment`) and run `gig.py check` until it reports valid.
4. Run `gig.py platforms` and present the registration order with one line per platform:
   Upwork and Djinni first (fastest to first leads), Contra next (start its ID verification early: up to 3 days before payouts), then Toptal, Freelancehunt, A.Team and Arc.dev, whose reviews and vetting take days to weeks, so start them early and let them run in parallel.
5. Say plainly what is always the user's own: passwords and sign-in codes, accepting terms, creating accounts, ID verification and payout methods, and submitting applications, proposals and bids (including buying Connects). The agent prepares; the user acts on the site.
6. Offer the next steps in order: the `portfolio` skill (one set of write-ups for every platform), then `platform-setup` for the first platform, then `radar` and `inbound-watch` scheduling.

## Rules

- Profile, bio and pitch text you write follows the focus order; check it with `gig.py bio-check <file>` before showing it.
- Never ask for or store passwords, tokens, ID numbers or payout details.
