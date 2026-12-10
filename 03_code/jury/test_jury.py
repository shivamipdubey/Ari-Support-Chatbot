import json
import nvidia_jury as J


class R:
    def __init__(self, code, data): self.status_code, self._d = code, data
    def json(self): return self._d
    def raise_for_status(self):
        if self.status_code >= 400: raise RuntimeError(self.status_code)


def answer(cat, risk="low", conf="high", primary=None):
    sev = {"none": "Minor", "low": "Minor", "moderate": "Moderate", "elevated": "Severe", "severe": "Severe"}[risk]
    return json.dumps({"primary_category": primary or cat, "howie_category": cat, "secondary_category": None,
                       "problem_severity": sev, "risk_level": risk, "confidence": conf, "reasoning": "x"})


class FakeSession:
    """Five models. One is down, one returns bad JSON, three work."""
    def __init__(self): self.calls = []
    def get(self, url, headers, timeout):
        return R(200, {"data": [{"id": m} for m in ["nvidia/nemotron-3-super-120b-a12b", "meta/llama-3.3-70b-instruct",
                                                    "mistralai/mistral-large", "qwen/qwen3-down", "google/gemma-3-bad",
                                                    "nvidia/nv-embedqa-e5-v5"]]})
    def post(self, url, headers, json, timeout):
        m = json["model"]; self.calls.append(m)
        if "down" in m: return R(503, {})
        if "bad" in m: return R(200, {"choices": [{"message": {"content": "sorry"}}]})
        risk = "elevated" if "mistral" in m and "disappear" in json["messages"][1]["content"] else "low"
        return R(200, {"choices": [{"message": {"content": "```json\n" + answer("ACA", risk) + "\n```"}}]})


def test_discovery_filters_and_probes():
    api = J.Nvidia("k", rpm=100000, session=FakeSession())
    chosen, report = J.discover_and_select(api, k=5)
    names = [c["model"] for c in chosen]
    assert "nvidia/nv-embedqa-e5-v5" not in [r["model"] for r in report]
    assert set(names) == {"nvidia/nemotron-3-super-120b-a12b", "meta/llama-3.3-70b-instruct", "mistralai/mistral-large"}
    assert all(not r["ok"] for r in report if "down" in r["model"] or "bad" in r["model"])


def test_vote_majority_and_safety_tie():
    res = {"a": J.parse(answer("FIN", "low")), "b": J.parse(answer("FIN", "low")), "c": J.parse(answer("ACA", "elevated"))}
    v = J.vote(res)
    assert v["label"] == "FIN" and v["agreement"] == 0.67
    assert v["any_juror_severe"] and v["needs_review"]  # one juror said Severe, jury did not


def test_vote_tie_goes_to_more_severe():
    res = {"a": J.parse(answer("GRF", "moderate")), "b": J.parse(answer("GRF", "elevated"))}
    assert J.vote(res)["severety"] == "Severe"


def test_saf_maps_to_howie_and_forces_review():
    r = J.parse(answer("REL", "moderate", primary="SAF"))
    assert r["howie_category"] == "REL"
    assert J.vote({"a": r})["needs_review"]


def test_redaction():
    t = J.redact("email me at jo.smith@college.edu or 617-555-0123")
    assert "@" not in t and "555" not in t
