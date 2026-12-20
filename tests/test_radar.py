from datetime import datetime, timedelta

from conftest import candidate
from giglib import radar

NOW = datetime(2026, 12, 20, 9, 47)


def run(cs, cfg, seen=None):
    return radar.run(cs, cfg, seen or {}, NOW)


def test_good_candidate_scores_fresh_and_clean(cfg):
    results, skipped, invalid, seen = run([candidate()], cfg)
    assert not skipped and not invalid and len(results) == 1
    r = results[0]
    assert r["score"].band == "priority" and r["fresh"] and r["flags"] == []
    assert "upwork:~01abc" in seen


def test_hard_skips(cfg):
    cases = {
        "h/week": candidate(hours_week=40),
        "engagement": candidate(engagement="full-time"),
        "onsite": candidate(onsite=True),
        "region excludes": candidate(regions_allowed=["United States"]),
        "below floor": candidate(rate_usd_hour=30),
        "missing required cert": candidate(required_certs=["ISTQB"]),
    }
    for reason, c in cases.items():
        _, skipped, _, _ = run([c], cfg)
        assert skipped and reason in "; ".join(skipped[0][1]), reason


def test_region_list_with_user_region_or_worldwide_passes(cfg):
    for regions in (["Ukraine", "Poland"], ["Worldwide"]):
        results, skipped, _, _ = run([candidate(regions_allowed=regions)], cfg)
        assert results and not skipped


def test_hours_between_max_and_hard_limit_are_scored_not_skipped(cfg):
    results, skipped, _, _ = run([candidate(hours_week=20)], cfg)
    assert results and not skipped


def test_certs_held_satisfy_requirement(cfg):
    cfg["certs_held"] = ["istqb"]
    results, _, _, _ = run([candidate(required_certs=["ISTQB"])], cfg)
    assert results


def test_red_flags_from_text_and_upwork_client(cfg):
    c = candidate(text="Pay a deposit first, then message me on Telegram.",
                  client={"payment_verified": False, "total_spent_usd": 0, "rating": 3.5}, scores={})
    flags = run([c], cfg)[0][0]["flags"]
    assert {"deposit or fee asked", "off-platform contact", "payment not verified", "client has zero spend"} <= set(flags)
    assert any("rating" in f for f in flags)


def test_no_company_flag_off_upwork(cfg):
    c = candidate(platform="djinni", client={}, scores={})
    assert "no company named" in run([c], cfg)[0][0]["flags"]


def test_fresh_needs_both_age_and_few_proposals(cfg):
    assert not run([candidate(posted_hours_ago=5)], cfg)[0][0]["fresh"]
    assert not run([candidate(proposals=15)], cfg)[0][0]["fresh"]
    assert not run([candidate(posted_hours_ago=None)], cfg)[0][0]["fresh"]


def test_dedup_and_30_day_window(cfg):
    recent = {"upwork:~01abc": (NOW - timedelta(days=3)).isoformat()}
    assert run([candidate()], cfg, recent)[0] == []
    old = {"upwork:~01abc": (NOW - timedelta(days=31)).isoformat(), "x:1": "garbage"}
    results, _, _, seen = run([candidate()], cfg, old)
    assert results and "x:1" not in seen


def test_same_posting_twice_in_one_run_counts_once(cfg):
    assert len(run([candidate(), candidate()], cfg)[0]) == 1


def test_invalid_candidates_reported(cfg):
    _, _, invalid, _ = run([candidate(url="http://x"), {"id": "y"}, "junk"], cfg)
    assert len(invalid) == 3


def test_results_sorted_by_score(cfg):
    low = candidate(id="low", scores={"skills": {"value": 0.3, "quote": "build an LLM agent"}})
    results = run([low, candidate()], cfg)[0]
    assert [r["c"]["id"] for r in results] == ["~01abc", "low"]


def test_digest_has_quotes_flags_and_skips(cfg):
    results, skipped, invalid, _ = run([candidate(), candidate(id="2", hours_week=35), {"id": "bad"}], cfg)
    md = radar.digest(results, skipped, invalid, NOW)
    assert '"build an LLM agent"' in md and "FRESH" in md and "Hard skips" in md and "Invalid" in md
    assert "Nothing was applied to" in md
