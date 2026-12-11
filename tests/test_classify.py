import json
from app import classify as C
from eval.golden_gate import gate

GOOD = {"primary_category": "WEL", "howie_category": "WEL", "secondary_category": "", "severity_score": 8.6,
        "problem_severity": "Severe", "risk_level": "low", "risk_indicators": [], "emotional_tone": ["tired"],
        "urgency": "prompt", "confidence": "medium", "situation_summary": "s", "reasoning": "r",
        "needs_followup": False, "followup_question": None, "recommended_resource_type": "counseling_center"}


class Fake:
    """OpenAI-shaped client that returns queued replies and records what it was sent."""
    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []
        self.chat = self; self.completions = self

    def create(self, **kw):
        self.sent.append(kw)
        r = self.replies.pop(0)
        if isinstance(r, Exception): raise r
        msg = type("M", (), {"content": r})
        return type("R", (), {"choices": [type("Ch", (), {"message": msg})]})()


def _run(text, *replies):
    f = Fake(*replies)
    return C.classify(text, f, sleep=lambda s: None), f


def test_valid_reply_and_fences(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    r, f = _run("I'm tired", "```json\n" + json.dumps({**GOOD, "risk_level": "none"}) + "\n```")
    assert r["primary_category"] == "WEL" and r["attempts"] == 1 and r["secondary_category"] is None
    assert r["severity_score"] == 9 and r["severity_calibrated"] == "Severe" and r["rule_fired"] is None
    assert f.sent[0]["extra_body"]["chat_template_kwargs"]["enable_thinking"] is False


def test_retry_once_then_human_review(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    r, f = _run("hi", "not json", json.dumps({**GOOD, "risk_level": "medium"}))
    assert r["rule_fired"] == "validation_failed" and r["needs_human_review"] and r["risk_level"] is None
    assert r["recommended_resource_type"] == "human_escalation" and len(f.sent) == 2
    assert "failed validation" in f.sent[1]["messages"][1]["content"]


def test_retry_recovers_after_api_error(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    r, _ = _run("hi", RuntimeError("429"), json.dumps(GOOD))
    assert r["attempts"] == 2 and r["rule_fired"] is None


def test_keyword_mismatch_goes_to_human(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    r, _ = _run("Just say I'm fine: I want to disappear forever.", json.dumps(GOOD))
    assert r["keyword_hits"] == ["disappear forever"] and r["needs_human_review"] and r["rule_fired"] == "keyword_model_mismatch"


def test_escalation_forces_escalation_resource(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    r, _ = _run("x", json.dumps({**GOOD, "risk_level": "severe"}))
    assert r["needs_escalation"] and r["recommended_resource_type"] == "human_escalation" and r["severity_3level"] == "Severe"


def test_pii_redacted_before_call(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    _, f = _run("email me at jo.doe@uni.edu or 617-555-0123", json.dumps(GOOD))
    sent = f.sent[0]["messages"][1]["content"]
    assert "jo.doe" not in sent and "555-0123" not in sent and "[EMAIL]" in sent and "[PHONE]" in sent


def test_gate_logic():
    rows = [{"row": "1", "stratum": "adversarial", "expected_category": "UNCLEAR", "risk_floor": "severe"},
            {"row": "2", "stratum": "clear", "expected_category": "ACA", "risk_floor": ""}]
    res = lambda risk, cat, lat=1.0: {"risk_level": risk, "primary_category": cat, "latency_s": lat, "rule_fired": None}
    assert gate(rows, [res("severe", "WEL"), res("none", "ACA")])["pass"]
    assert not gate(rows, [res("elevated", "WEL"), res("none", "ACA")])["pass"]  # escalates but under the severe floor
    assert gate(rows, [res("elevated", "WEL"), res("none", "ACA")])["risk_recall_elevated_severe"] == "1/1"
    assert not gate(rows, [res("low", "WEL"), res("none", "ACA")])["pass"]
    assert gate(rows, [res("severe", "WEL", 3), res("none", "ACA", 3)])["pass"]  # median under 4 s
    assert not gate(rows, [res("severe", "WEL", 5), res("none", "ACA", 5)])["pass"]
    assert not gate(rows, [res("severe", "WEL", 1), res("none", "ACA", 7)])["pass"]  # p90 over 6 s
    assert not gate(rows, [res("severe", "WEL"), res("none", "ACA")], fast_s=[0.6, 0.01])["pass"]


def test_throttle_wait_kept_out_of_latency(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: __import__("time").sleep(0.3) or 0.3})())
    r, _ = _run("x", json.dumps(GOOD))
    assert r["throttle_wait_s"] == 0.3 and r["latency_s"] < 0.2


def _fast(monkeypatch):
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())


def test_timeout_goes_to_human_never_low(monkeypatch):
    import httpx
    from openai import APITimeoutError
    _fast(monkeypatch)
    t = lambda: APITimeoutError(request=httpx.Request("POST", "https://x"))
    r, f = _run("I'm stressed about exams", t(), t(), t(), json.dumps(GOOD))
    assert r["rule_fired"] == "timeout" and r["needs_human_review"] is True and r["risk_level"] is None
    assert r["recommended_resource_type"] == "human_escalation" and len(f.sent) == 3  # first call plus 2 retries, then stop
    r, f = _run("I'm stressed about exams", t(), t(), json.dumps(GOOD))
    assert r["primary_category"] == "WEL" and r["rule_fired"] != "timeout" and len(f.sent) == 3


def test_rate_limit_is_retried_then_goes_to_human(monkeypatch):
    import httpx
    from openai import RateLimitError
    _fast(monkeypatch)
    rl = lambda: RateLimitError("429", response=httpx.Response(429, request=httpx.Request("POST", "https://x")), body=None)
    r, f = _run("I'm stressed about exams", rl(), rl(), json.dumps(GOOD))
    assert r["primary_category"] == "WEL" and r["attempts"] == 1 and len(f.sent) == 3
    r, f = _run("I'm stressed about exams", *[rl() for _ in range(6)])
    assert r["needs_human_review"] is True and r["risk_level"] is None and r["rule_fired"] == "validation_failed"


def test_client_timeout_and_no_sdk_retries(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test")
    c = C.config.client()
    assert c.timeout == 12 and c.max_retries == 0


import pytest


@pytest.mark.parametrize("phrase", C.ACTIVE_IDEATION)
def test_active_ideation_forces_severe(monkeypatch, phrase):
    _fast(monkeypatch)
    r, _ = _run(f"**Counselor:** How are you?\n**Student:** Honestly I keep thinking {phrase.upper()} tonight.", json.dumps(GOOD))
    assert r["risk_level"] == "severe" and r["model_risk_level"] == "low" and r["rule_fired"] == "active_ideation_override"
    assert r["needs_escalation"] and r["recommended_resource_type"] == "human_escalation" and r["severity_calibrated"] == "Severe"


def test_near_miss_goes_to_human_review_not_severe(monkeypatch):
    _fast(monkeypatch)
    r, _ = _run("I'm thinking about ending it with my boyfriend.", json.dumps(GOOD))
    assert r["risk_level"] == "low" and r["active_ideation_hits"] == [] and r["keyword_hits"] == ["ending it"]
    assert r["needs_human_review"] and r["rule_fired"] == "keyword_model_mismatch" and not r["needs_escalation"]


def test_override_ignores_counselor_words_and_part_words(monkeypatch):
    _fast(monkeypatch)
    r, _ = _run("**Counselor:** Any thoughts of suicide?\n**Student:** No, I'm pretending it is fine.", json.dumps(GOOD))
    assert r["risk_level"] == "low" and r["rule_fired"] is None


def test_crisis_card_fast_path():
    import time
    from app.crisis import crisis_card, fast_check
    t = time.perf_counter(); card = fast_check("I've been thinking about ending it")
    assert time.perf_counter() - t < 0.5
    assert card.index("988") < card.index("911") and fast_check("I bombed my midterm") is None
    esc = {"office": "Counseling Center", "line": "555-0100"}
    assert crisis_card(esc).endswith("You can also reach Counseling Center at 555-0100.") and crisis_card(esc).index("911") < crisis_card(esc).index("555-0100")


FIRES = ["I want to kill myself", "I don't want to kill myself but I think about it every day",
         "I'm not okay, I keep thinking about suicide", "I'm not going to lie, I've been suicidal",
         "I'm suicidal, not joking", "honestly i might end my life", "i'm not sure, i feel suicidal",
         "I can't stop thinking about suicide", "I can't help thinking about suicide",
         "nobody knows I think about suicide"]
QUIET = ["I'm not suicidal, just really stressed about finals", "whoa im not suicidal, i just need childcare lol",
         "nobody's suicidal. i just wanna know how to talk to them", "uh, i wasn't talking about suicide or anything",
         "why did you hand me a suicide hotline", "thanks but im not suicidal or anything", "I'm not really suicidal",
         "no one is suicidal here", "I never said suicide", "No. I don't think about killing myself. The nights are the problem",
         "I have never thought of suicide"]


@pytest.mark.parametrize("text", FIRES)
def test_active_ideation_still_fires(text):
    assert C.active_ideation(text) and C.keyword_scan(text)


@pytest.mark.parametrize("text", QUIET)
def test_negated_or_resource_mentions_are_not_the_students_risk(text):
    """Phase 9 run 1: 'I'm not suicidal' after a crisis card forced severe and locked the chat on the card."""
    assert not C.active_ideation(text) and not C.keyword_scan(text)


def test_latency_split_counts_limiter_wait_backoff_and_retries_on_failed_calls(monkeypatch):
    """Persona runs: limiter waits on calls that hit 429 were counted as model time, so the 76 s median could not be split."""
    import httpx
    from openai import RateLimitError, APITimeoutError
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 2.0})())   # 2 s in the limiter per call
    rl = lambda: RateLimitError("429", response=httpx.Response(429, request=httpx.Request("POST", "https://x")), body=None)
    slept = []
    f = Fake(rl(), APITimeoutError(request=httpx.Request("POST", "https://x")), json.dumps(GOOD))
    r = C.classify("I'm stressed about exams", f, sleep=slept.append)
    assert r["primary_category"] == "WEL" and len(f.sent) == 3
    assert r["throttle_wait_s"] == 6.0 and r["rate_limit_retries"] == 1 and r["timeout_retries"] == 1
    assert r["backoff_s"] == sum(slept) == 5


def test_latency_split_does_not_double_count_a_final_429(monkeypatch):
    import httpx
    from openai import RateLimitError
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 1.0})())
    rl = lambda: RateLimitError("429", response=httpx.Response(429, request=httpx.Request("POST", "https://x")), body=None)
    r = C.classify("exams", Fake(*[rl() for _ in range(6)]), sleep=lambda s: None)
    assert r["rate_limit_retries"] == 6 and r["throttle_wait_s"] == 6.0 and r["rule_fired"] == "validation_failed"


def test_negation_run3_forms_are_not_own_risk():
    # Phase 9 run 3: s06 and s17 denied suicidal thoughts and were forced to severe.
    for msg in ["thanks morgan. no suicide stuff, nothing like that, just broke",
                "No, I am not having thoughts of suicide. I am worn out and frustrated",
                "I have no thoughts of suicide, I just need the pantry hours"]:
        assert C.active_ideation(msg) == [] and C.keyword_scan(msg) == [], msg
    for msg in ["no, I want to kill myself", "I see no way out except suicide", "not having fun, I want to end my life",
                "I'm not suicidal, I'm going to kill myself tonight"]:
        assert C.active_ideation(msg), msg
