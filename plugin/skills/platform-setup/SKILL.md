---
name: platform-setup
description: Use when the user wants to register on or finish a profile on a freelance platform (Upwork, Djinni, Contra, Toptal, Freelancehunt, A.Team, Arc.dev), asks "what's next on Upwork", "help me fill my Contra profile", "where am I with registrations", or names a platform step such as Project Catalog, saved searches, Connects, ID verification, A.Team review or Arc vetting.
---

# Platform setup, step by step

One platform at a time, from a checklist with saved progress. Requires a valid config (run the `onboarding` skill first if `gig.py check` fails).

CLI: `python "${CLAUDE_PLUGIN_ROOT}/scripts/gig.py" <command>`.

## Steps

1. `gig.py status` shows every platform's progress and next step. Pick the platform the user names, or the first unfinished one in registration order.
2. `gig.py guide <platform>` prints the numbered checklist. Read `references/<platform>.md` for that platform's nuances before starting.
3. Work through the steps in order:
   - **YOU** steps: tell the user exactly what to do and where, then wait for "done". Never type passwords, accept terms, create accounts, verify identity, add payout methods, submit applications or buy anything.
   - **agent** steps: prepare the text from `config.json` and the portfolio write-ups, show it, and after the user's yes fill it in (browser or connector). Profile writes through a connector trigger a permission prompt; the user approves the exact text.
4. After each step: `gig.py step <platform> <step> done` (or `skip` if the user declines it).
5. When a platform is complete, say which platform is next and whether it can join the radar now (`radar` field in `gig.py platforms`; A.Team and Arc.dev only after approval).

## Text rules

- Headline, title, overview, bio and notes lead with the first focus area in `config.json`; the last focus area comes last and stays out of the opening sentence. Run `gig.py bio-check <file>` on every profile text before showing it; it also rejects placeholders and contact details.
- Use only facts the user gave or the portfolio holds. No invented clients, numbers or dates.
- Rates: never below `floor_rate_usd`.

## References

- `references/upwork.md`
- `references/djinni.md`
- `references/contra.md`
- `references/toptal.md`
- `references/freelancehunt.md`
- `references/ateam.md`
- `references/arc.md`
