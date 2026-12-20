import pytest

from giglib import text

GOOD = ("I build AI automation: LLM agents and workflow automation that save teams hours. "
        "I back them with test automation in Playwright and pytest, so they keep working. "
        "I also have some Unity experience.")


def test_good_profile_text_passes(cfg):
    assert text.focus_problems(GOOD, cfg["skills"]) == []
    assert text.proposal_problems(GOOD) == []


def test_first_area_must_appear_in_profile_text(cfg):
    assert any("missing" in p for p in text.focus_problems("Senior QA engineer: Playwright suites.", cfg["skills"]))


def test_wrong_order_flagged(cfg):
    bad = "Experienced in Playwright test automation. I also build LLM agents."
    assert any("focus order" in p for p in text.focus_problems(bad, cfg["skills"]))


def test_last_area_not_in_opening_sentence(cfg):
    bad = "AI automation engineer and Unity developer. I write pytest suites."
    assert any("opening sentence" in p for p in text.focus_problems(bad, cfg["skills"]))


def test_keywords_match_whole_words_only(cfg):
    # "qa" inside "Qatar" must not count as the QA focus area
    assert text.focus_problems("LLM agents for a client in Qatar.", cfg["skills"]) == []


def test_proposals_and_write_ups_have_no_focus_rule():
    assert text.proposal_problems("Unity developer here: I shipped three mobile games. Stack: Claude, pytest.") == []


@pytest.mark.parametrize("snippet", [
    "Hi [client name],", "TODO add link", "{company}", "<CLIENT_NAME>", "FIXME",
])
def test_placeholders(snippet):
    assert any("placeholder" in p for p in text.proposal_problems(GOOD + " " + snippet))


@pytest.mark.parametrize("snippet", [
    "me@example.com", "anna [at] mail dot com", "t.me/someone", "t\u200b.me/someone", "+380 50 123 45 67",
    "+1\u2013555\u2013123\u20134567", "my discord is x", "linkedin.com/in/someone", "mailto:x", "calendly.com/x",
])
def test_contacts(snippet):
    assert any("contact detail" in p for p in text.proposal_problems(GOOD + " " + snippet)), snippet


@pytest.mark.parametrize("snippet", ["Worked there 2019 - 2024.", "See [Portfolio](https://contra.com/p/1).",
                                     "Saved 12 hours a week."])
def test_no_false_positives(snippet):
    assert text.proposal_problems(GOOD + " " + snippet) == []


def test_empty_and_too_long():
    assert text.proposal_problems("  ") == ["text is empty"]
    assert any("characters" in p for p in text.proposal_problems("AI automation. " * 400))
