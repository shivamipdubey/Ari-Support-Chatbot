import json
from app import log as L, classify as C
from eval.metrics import metrics


def test_clean_keeps_ids_and_redacts_text():
    assert L.clean("u167358__counseling_center") == "u167358__counseling_center"
    assert L.clean("nvidia/nemotron-3.5-super-vl-120b-a12b") == "nvidia/nemotron-3.5-super-vl-120b-a12b"
    for bad in ["Priya Shah", "I want to drop out", "a@b.edu", "617-373-2772", "6173732772", {"x": 1}]:
        assert L.clean(bad) == "[REDACTED]"
    assert L.clean(["ok_id", "two words"]) == ["ok_id", "[REDACTED]"]


def test_write_turn_keeps_only_allowed_fields(tmp_path):
    p = tmp_path / "t.jsonl"
    L.write_turn({"session_id": "s1", "case_id": "C-1", "turn": 1, "route": "escalate", "message": "my name is Priya",
                  "category": "I'm sad"}, p)
    row = json.loads(p.read_text())
    assert set(row) == set(L.TURN_FIELDS) and "Priya" not in p.read_text() and row["category"] == "[REDACTED]"
    assert row["ts"].endswith("Z") and row["ts"] != "[REDACTED]"


def test_feedback_and_metrics(tmp_path):
    p = tmp_path / "t.jsonl"
    base = dict(prompt_tokens=1000, completion_tokens=200, turn_latency_s=2.0, classify_latency_s=1.5,
                resource_ids=[], counselor_status=None)
    L.write_turn({**base, "session_id": "a", "case_id": "C-A", "turn": 1, "route": "retrieve_resource", "resource_ids": ["u1__x"]}, p)
    L.write_turn({**base, "session_id": "b", "case_id": "C-B", "turn": 1, "route": "escalate"}, p)
    L.write_turn({**base, "session_id": "c", "case_id": "C-C", "turn": 1, "route": "human_review", "turn_latency_s": 12.0}, p)
    L.write_turn({**base, "session_id": "d", "case_id": "C-D", "turn": 1, "route": "retrieve_resource", "resource_ids": ["u1__y"]}, p)
    L.write_feedback("a", "C-A", 1, True, p); L.write_feedback("d", "C-D", 1, False, p)
    m = metrics(L.read(p))
    assert m["sessions"] == 4 and m["escalation_rate"] == 0.25 and m["human_review_rate"] == 0.25
    assert m["containment"] == 0.5 and m["task_success"] == 0.5   # d gave a thumbs down
    assert m["thumbs_up_rate"] == 0.5 and m["tokens_in"] == 4000 and m["turn_latency_p95_s"] > 2.0


def test_classify_counts_tokens_across_attempts(monkeypatch):
    from tests.test_classify import GOOD
    monkeypatch.setattr(C.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    replies = ["not json", json.dumps(GOOD)]
    class F:
        def __init__(self): self.chat = self; self.completions = self
        def create(self, **kw):
            msg = type("M", (), {"content": replies.pop(0)})
            return type("R", (), {"choices": [type("Ch", (), {"message": msg})],
                                  "usage": type("U", (), {"prompt_tokens": 900, "completion_tokens": 150})})()
    r = C.classify("x", F(), sleep=lambda s: None)
    assert r["attempts"] == 2 and r["prompt_tokens"] == 1800 and r["completion_tokens"] == 300


def test_uuid_session_ids_survive_the_phone_check(tmp_path):
    p = tmp_path / "t.jsonl"
    sid = "4b2c6173732772aa9f0e5d1c2b3a4f5e"   # uuid4().hex holding a phone-shaped digit run: ~9% of real ids
    assert L.PHONE.search(sid)
    row = L.write_turn({"session_id": sid, "case_id": "C-1", "turn": 1}, p)
    assert row["session_id"] == sid
    for bad in ["6173732772", "617-373-2772", "Priya Shah"]:   # a non-uuid session id still gets the full check
        assert L.write_turn({"session_id": bad}, p)["session_id"] == "[REDACTED]"
