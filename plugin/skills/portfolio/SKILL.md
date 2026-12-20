---
name: portfolio
description: Use when the user wants to write or reuse freelance portfolio projects, case studies or cover images for Upwork, Contra, Freelancehunt, A.Team or Arc.dev, asks "make my portfolio", "write up my projects", "I need covers for my services", or a platform-setup step needs portfolio items.
---

# One portfolio for every platform

Write each project once, then paste the same write-up into every platform's portfolio form.

## Write-ups

Store them in the data folder as `portfolio/<slug>.md` (data folder: `~/.freelance-steward` or `FREELANCE_STEWARD_DATA`; never in a repository). Each file:

```
# <Title, led by the outcome>
Focus area: <one of config.json skills>
Problem: <one or two sentences>
What I did: <three to five bullets, first person, concrete>
Result: <only numbers the user confirms; otherwise a qualitative result>
Stack: <tools and languages>
Links: <public links the user approves, or none>
Cover idea: <one line describing the image>
```

1. Ask the user for 3-6 projects, at least two in the first focus area. Their own products, open-source work and past client work all count; client work needs the client's permission to show.
2. Order the set by focus order: the first focus area first, the last one last and at most one item.
3. Draft, then run `python "${CLAUDE_PLUGIN_ROOT}/scripts/gig.py" proposal-check <file>` on each write-up (no placeholders or contact details; a write-up is about one project, so there is no focus-order rule) and show the set. Invent nothing: no metrics, clients or dates the user did not give.

## Cover images (optional)

- One cover per project and per service, in one consistent style so the profile reads as a set.
- The example user generated covers with Codex image generation: each image used roughly 0.1-0.15 % of a 30-day Codex usage window, so about 7-8 images per 1 %. That figure comes from one plan in December 2026; check the user's own usage before a large batch.
- Check each platform's current cover size and aspect ratio on its upload page before generating, then crop to fit. Keep text on covers large and short; small text is unreadable in search thumbnails.
- No logos or trademarks the user does not own, and no real people's faces.

## Reuse map

| Platform | Where the write-ups go |
|---|---|
| Upwork | Portfolio items (3-5), cover first |
| Contra | Portfolio projects; covers also for services |
| Freelancehunt | Portfolio projects |
| A.Team | Projects, with skill ratings 1-5 |
| Arc.dev | Projects |
