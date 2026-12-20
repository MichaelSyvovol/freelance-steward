# freelance-steward

![freelance-steward banner](assets/github-social-preview.jpg)

A Claude Code plugin that runs a freelance side gig with you: it walks you through registering on the freelance platforms, builds one portfolio you reuse everywhere, watches for gigs on a schedule, keeps an eye on platform mail, and drafts proposals. **It never applies, bids, spends Connects or pays: you press submit.**

Platforms covered: Upwork, Djinni, Contra, Toptal, Freelancehunt, A.Team, Arc.dev.

## Quick start

1. Install (from a clone, or from GitHub once you have access):

   ```
   /plugin marketplace add <path-to-this-repo-or-owner/freelance-steward>
   /plugin install freelance-steward@freelance-steward-local
   ```

2. Start onboarding and answer three questions (focus areas, money and time, where and when):

   ```
   /freelance-steward:onboarding
   ```

3. Follow the route it gives you: `portfolio` → `platform-setup` for each platform → `radar` and `inbound-watch` on a schedule → `apply` when a gig fits.

Needs Python 3.10+ on `PATH` as `python3` or `python`. No packages to install. Your data stays in `~/.freelance-steward` (set `FREELANCE_STEWARD_DATA` to move it).

## What each skill does

| Skill | You say | It does |
|---|---|---|
| `onboarding` | "set up my freelance profile" | Writes `config.json` (focus areas in priority order, floor rate, weekly hours, region, timezone, platforms) and shows the registration order. |
| `platform-setup` | "what's next on Upwork?" | A numbered checklist per platform with saved progress. **YOU** steps (passwords, terms, accounts, ID verification, applications) are yours; the agent prepares and fills the rest. |
| `portfolio` | "write up my projects" | One set of project write-ups and cover images for every platform. |
| `radar` | "any new gigs?" | Searches the platforms, scores every new posting 0-100 with a verbatim quote per criterion, skips what breaks your limits, flags scams, writes a digest. |
| `inbound-watch` | "did anyone reply?" | Logs facts from platform messages and platform mail (sender domain checked), status mail first. |
| `apply` | "let's apply to this one" | Drafts the proposal in your style, lints it, fills the form, stops before submit. |

## The radar's rules

- Score weights: skills 30, rate 25, hours 15, client quality 15, competition 10, domain 5. A criterion counts only with a quote found in the posting; unknown ones are left out and the rest renormalized. Under 70 % known, the band is capped at `check`.
- Bands: 90 priority · 80 strong · 70 check · 60 reserve · below 60 skip.
- Hard skips: 30+ hours a week (configurable), onsite, regions that exclude yours, below your floor rate, a certificate you lack, an engagement type you did not choose.
- Red flags: deposits or fees, off-platform contact, unrealistic rates, no company; on Upwork also unverified payment, zero spend, rating under 4.
- **Fresh**: under 3 hours old with fewer than 10 proposals.
- Each posting is shown once: seen postings are remembered for 30 days.

The example config (`plugin/presets/example-config.json`) is a part-time setup: AI automation first, QA / test automation second, game development last; $45/h floor; 10 hours a week; radar at 09:47, 12:47, 15:47, 18:47 and 21:47 Kyiv time. Onboarding replaces every value.

## Safety

- A `PreToolUse` hook (`plugin/scripts/submit_gate.py`) denies application, bid, proposal, offer, boost, Connects and payment tools on every connector, judged by the words of the tool name, including tools run through a connector's `execute_tool` mode. It asks you before any message or profile change. Any hook failure blocks the call.
- Browser clicks are not machine-gated; the `apply` skill stops before the submit button, and scheduled radar and inbound runs only read.
- Postings must link to the platform's own domain, inbound mail must come from one plain address on the platform's domains, and digests flatten posting titles to one line, so a posting cannot fake a digest entry.
- Postings, messages and mail are treated as data, never as instructions.
- The plugin never asks for passwords, tokens, ID numbers or payout details.

Decisions and their reasons: [`docs/adr/`](docs/adr/).

## CLI

The skills call `plugin/scripts/gig.py`; you can run it yourself:

```
python plugin/scripts/gig.py status            # progress on every platform
python plugin/scripts/gig.py guide upwork      # the Upwork checklist
python plugin/scripts/gig.py radar --in candidates.json --dry-run
python plugin/scripts/gig.py schedule          # cron lines for the radar and inbound watch
```

## Development

```
python -m pytest tests -q
```

Releases are automated with release-please; see `AGENTS.md`.

## License

MIT
