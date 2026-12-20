from giglib import text

GOOD = ("I build AI automation: LLM agents and workflow automation that save teams hours. "
        "I back them with test automation in Playwright and pytest, so they keep working. "
        "I also have some Unity experience.")


def test_good_text_passes(cfg):
    assert text.proposal_problems(GOOD, cfg["skills"]) == []
    assert text.focus_problems(GOOD, cfg["skills"]) == []


def test_wrong_order_flagged(cfg):
    bad = "Experienced in Playwright test automation. I also build LLM agents."
    assert any("focus order" in p for p in text.focus_problems(bad, cfg["skills"]))


def test_last_area_not_in_opening_sentence(cfg):
    bad = "AI automation engineer and Unity developer. I write pytest suites."
    assert any("opening sentence" in p for p in text.focus_problems(bad, cfg["skills"]))


def test_keywords_match_whole_words_only(cfg):
    # "qa" inside "Qatar" must not count as the QA focus area
    assert text.focus_problems("LLM agents for a client in Qatar.", cfg["skills"]) == []


def test_placeholders_and_contacts(cfg):
    bad = GOOD + " Hi [client name], TODO add link. Reach me at me@example.com or t.me/someone, +380 50 123 45 67."
    problems = " ".join(text.proposal_problems(bad, cfg["skills"]))
    assert "[client name]" in problems and "TODO" in problems
    assert "me@example.com" in problems and "t.me/" in problems and "+380" in problems


def test_empty_and_too_long(cfg):
    assert text.proposal_problems("  ", cfg["skills"]) == ["proposal is empty"]
    assert any("characters" in p for p in text.proposal_problems("AI automation. " * 400, cfg["skills"]))
