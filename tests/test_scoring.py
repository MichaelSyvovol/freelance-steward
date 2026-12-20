import pytest

from giglib import config, scoring

W = config.DEFAULT_WEIGHTS
TEXT = "Senior LLM engineer, $70/hr, 10 hours a week, verified client, 3 proposals, fintech."


def s(value, quote):
    return {"value": value, "quote": quote}


def test_all_known_full_marks_is_priority():
    r = scoring.score({k: s(1, "LLM engineer") for k in W}, W, TEXT)
    assert r.total == 100 and r.band == "priority" and r.known_share == 1


def test_bands():
    for value, band in ((0.95, "priority"), (0.85, "strong"), (0.75, "check"), (0.65, "reserve"), (0.3, "skip")):
        assert scoring.score({k: s(value, "LLM engineer") for k in W}, W, TEXT).band == band


def test_unknown_weights_renormalized():
    r = scoring.score({"skills": s(1, "LLM engineer"), "rate": s(0.5, "$70/hr"), "hours": None,
                       "client": s(1, "verified client"), "competition": None, "domain": None}, W, TEXT)
    assert r.known_share == pytest.approx(70 / 100)
    assert r.total == pytest.approx(round(100 * (30 + 12.5 + 15) / 70, 1))


def test_low_known_share_caps_at_check():
    r = scoring.score({"skills": s(1, "LLM engineer"), "rate": s(1, "$70/hr")}, W, TEXT)
    assert r.total == 100 and r.known_share < 0.7 and r.band == "check"


def test_low_known_share_does_not_raise_a_low_score():
    r = scoring.score({"skills": s(0.2, "LLM engineer")}, W, TEXT)
    assert r.band == "skip"


def test_quote_must_be_in_posting():
    r = scoring.score({k: s(1, "LLM engineer") for k in W} | {"rate": s(1, "$200/hr")}, W, TEXT)
    assert "rate" in r.unquoted and r.breakdown["rate"] is None


def test_quote_matching_ignores_case_whitespace_and_smart_quotes():
    assert scoring.quoted("llm   ENGINEER", TEXT)
    assert scoring.quoted("\u201cfast\u201d", 'we are "fast"')
    assert not scoring.quoted("ab", TEXT) and not scoring.quoted(None, TEXT)
    assert not scoring.quoted("LLM", TEXT) and scoring.quoted("10 hours", TEXT) and scoring.quoted("$70/hr", TEXT)


def test_nothing_known_is_check_without_total():
    r = scoring.score({}, W, TEXT)
    assert r.total is None and r.band == "check"


@pytest.mark.parametrize("bad", [{"nope": s(1, "x")}, {"rate": s(1.5, "$70/hr")}, {"rate": s(True, "$70/hr")}])
def test_invalid_scores_raise(bad):
    with pytest.raises(ValueError):
        scoring.score(bad, W, TEXT)
