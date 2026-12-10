import json
import os
import tempfile

import pytest

os.environ["ALERT_OUTBOX"] = os.path.join(tempfile.mkdtemp(), "test_outbox.jsonl")
import alerts  # noqa: E402
from alerts import Alert, AlertSender, new_case_id  # noqa: E402


class FakeResp:
    def __init__(self, code): self.status_code = code


class FakeSession:
    def __init__(self, code=200): self.calls, self.code = [], code
    def post(self, url, json, timeout):
        self.calls.append((url, json)); return FakeResp(self.code)


def mk(level="severe"):
    return Alert(case_id=new_case_id(), risk_level=level, category="GRF", campus="northeastern_university")


def test_severe_sends_at_once_and_has_no_student_text():
    s = FakeSession(); a = AlertSender("tok", "123", digest_minutes=30, session=s)
    r = a.notify(mk("severe"))
    assert r["ok"] and r["channel"] == "telegram" and len(s.calls) == 1
    text = s.calls[0][1]["text"]
    assert "SEVERE" in text and "GRF" in text
    assert set(s.calls[0][1]) == {"chat_id", "text", "disable_web_page_preview"}


def test_elevated_queues_into_digest():
    s = FakeSession(); a = AlertSender("tok", "123", digest_minutes=30, session=s)
    assert a.notify(mk("elevated"))["status"] == "queued"
    assert s.calls == []
    a._last_flush -= 31 * 60
    r = a.flush_if_due()
    assert r["ok"] and "digest" in s.calls[0][1]["text"]


def test_demo_mode_sends_elevated_at_once():
    s = FakeSession(); a = AlertSender("tok", "123", digest_minutes=0, session=s)
    assert a.notify(mk("elevated"))["ok"]


def test_missing_config_falls_back_to_outbox():
    a = AlertSender(token="", chat_id="", digest_minutes=0)
    a.token = a.chat_id = None
    r = a.notify(mk("severe"))
    assert r["channel"] == "outbox" and not r["ok"]


def test_http_error_falls_back():
    a = AlertSender("tok", "123", digest_minutes=0, session=FakeSession(500))
    r = a.notify(mk("severe"))
    assert not r["ok"] and r["error"] == "HTTP 500"


def test_rejects_low_risk():
    with pytest.raises(ValueError):
        AlertSender("t", "c").notify(mk("moderate"))
