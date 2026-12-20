# Upwork

Observed in December 2026. Platforms change their screens and prices; when a page differs, follow the page and tell the user.

- **Profile.** Title of about 10 words led by the first focus area. Overview: first two lines carry the offer (they show in search before "more"), then proof from the portfolio, then the secondary areas. Hourly rate at or above the floor.
- **Portfolio.** 3-5 items from the shared write-ups, each with a cover image. Upwork shows the cover in search, so the first item should be the strongest one in the first focus area.
- **Project Catalog.** Fixed-price packages clients can buy without a proposal. Good fits for a part-time freelancer: an audit (for example "AI automation audit of one workflow"), a small build with a clear deliverable, a test-automation starter. The agent drafts scope, tiers and delivery time; the user reviews and publishes.
- **Availability badge.** Set it to match `max_hours_week`; switch it off when the week is full.
- **Saved searches.** One per focus area: keywords from `config.json`, hourly or fixed, payment verified, the user's experience level. The radar uses the same keywords.
- **Push alerts** for saved searches need the paid Freelancer Plus plan. Buying it is the user's decision; the radar works without alerts.
- **Connects.** Every proposal costs Connects (the job page shows how many). Buy them only when a chosen proposal needs them. The agent states the cost in the draft and never spends Connects; the submit-gate hook blocks proposal tools.
- **Client checks** the radar applies: payment verified, total spend above zero, rating 4 or higher. Missing any is a red flag, not an automatic skip.
- **Off-platform contact** before a contract is against Upwork's rules; proposal lint flags emails, phone numbers and messenger links.
