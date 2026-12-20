# Candidate format for `gig.py radar --in`

A JSON list. Required fields: `platform`, `id`, `title`, `url` (https), `text` (the full posting text the quotes come from). Everything else is optional; leave out or set `null` what the posting does not say.

```json
[
  {
    "platform": "upwork",
    "id": "~01abc",
    "title": "Build an LLM agent for support triage",
    "url": "https://www.upwork.com/jobs/~01abc",
    "text": "<full posting text>",
    "rate_usd_hour": 60,
    "hours_week": 8,
    "engagement": "hourly",
    "onsite": false,
    "regions_allowed": [],
    "required_certs": [],
    "posted_hours_ago": 1.5,
    "proposals": 4,
    "client": {"payment_verified": true, "total_spent_usd": 12000, "rating": 4.9, "company": "Acme"},
    "flags": ["unrealistic rate"],
    "scores": {
      "skills": {"value": 1.0, "quote": "build an LLM agent"},
      "rate": {"value": 1.0, "quote": "$60/hr"},
      "hours": {"value": 1.0, "quote": "about 8 hrs/week"},
      "client": {"value": 0.9, "quote": "payment verified"},
      "competition": {"value": 0.9, "quote": "Proposals: Less than 5"},
      "domain": null
    }
  }
]
```

Field notes:

- `platform`: one of the ids from `gig.py platforms`.
- `id`: the platform's own job id (from the URL): 1-80 letters, digits, `~`, `.`, `_` or `-`. With `platform` it is the dedup key.
- `url`: https on the platform's own domain (for example `www.upwork.com`); anything else makes the candidate invalid.
- `rate_usd_hour`: the effective hourly rate in USD. For a fixed price, use budget / hours only when the posting states both; otherwise `null` (a guess must not trigger the below-floor skip).
- `engagement`: one of `part-time`, `full-time`, `fixed`, `hourly`, `audit`, `contract`.
- `regions_allowed`: the countries or regions the posting allows (a list, or one string); empty or `["Worldwide"]` means anywhere. It passes when it names `region` or one of `region_aliases` from the config.
- `flags`: red flags you saw that the script cannot detect from text, such as `unrealistic rate` (pay far above the market for trivial work) or `no company`. Deposit requests and off-platform contact are detected by the script.
- Numbers (`rate_usd_hour`, `hours_week`, `posted_hours_ago`, `proposals`, client spend and rating) are non-negative numbers or `null`.
- `scores`: each value from 0 to 1 with a verbatim quote from `text` of at least two words or six characters.
  - skills: how well the required skills match the focus areas (first focus area matches score highest).
  - rate: 1 at or well above the floor, lower as it nears the floor.
  - hours: 1 at or under `max_hours_week`, falling toward 0 at `hard_skip_hours`.
  - client: verification, spend, rating, hire rate, clear scope.
  - competition: few proposals and no invite-only signs score high.
  - domain: the industry or problem is one the user knows.
