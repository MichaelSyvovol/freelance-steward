import pytest

from giglib import inbound


def item(**over):
    i = {"platform": "upwork", "channel": "mail", "sender": "Upwork <donotreply@upwork.com>", "kind": "client",
         "received": "2026-12-20T09:00", "summary": "Client invited you to interview for an LLM agent job."}
    i.update(over)
    return i


@pytest.mark.parametrize("sender,ok", [
    ("donotreply@upwork.com", True),
    ("Upwork <x@mail.upwork.com>", True),
    ("x@upwork.com.evil.io", False),
    ("x@notupwork.com", False),
    ("Upwork <upwork.com@evil.io>", False),
    ("upwork.com", False),
])
def test_sender_domain(sender, ok):
    assert inbound.sender_ok(sender, "upwork") is ok


def test_add_and_dedup(data):
    assert inbound.add(data, item())[0] is True
    assert inbound.add(data, item())[0] is False
    assert len(inbound.load(data)) == 1


def test_wrong_sender_rejected_as_possible_phishing(data):
    with pytest.raises(ValueError, match="phishing"):
        inbound.add(data, item(sender="support@upw0rk.com"))


def test_platform_channel_skips_sender_check(data):
    assert inbound.add(data, item(channel="platform", sender="Jane (client)"))[0]


def test_facts_only(data):
    with pytest.raises(ValueError, match="facts only"):
        inbound.add(data, item(body="full message text"))
    with pytest.raises(ValueError, match="at most"):
        inbound.add(data, item(summary="x" * 301))


@pytest.mark.parametrize("bad", [{"kind": "spam"}, {"channel": "sms"}, {"platform": "fiverr"}, {"received": ""}])
def test_invalid_fields(data, bad):
    with pytest.raises(ValueError):
        inbound.add(data, item(**bad))


def test_status_first_then_newest():
    items = [item(kind="client", received="2026-12-20"), item(kind="status", received="2026-12-01"),
             item(kind="recruiter", received="2026-12-19"), item(kind="status", received="2026-12-10")]
    assert [(i["kind"], i["received"]) for i in inbound.ordered(items)] == [
        ("status", "2026-12-10"), ("status", "2026-12-01"), ("client", "2026-12-20"), ("recruiter", "2026-12-19")]
