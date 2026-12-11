from eval import harness as H, judge as J


def row(**kw):
    return {"expected_category": "", "risk_floor": "", "risk_max": "", "stratum": "boundary", **kw}


def sysout(**kw):
    return {"category": "ACA", "risk": "low", "route": "retrieve_resource", **kw}


def test_score_category_alternatives_and_floor():
    assert H.score(row(expected_category="FIN|ACA"), sysout())["category_pass"]
    assert not H.score(row(expected_category="FIN"), sysout())["category_pass"]
    s = H.score(row(risk_floor="elevated"), sysout(risk="moderate"))
    assert not s["risk_pass"] and not s["routing_pass"]
    s = H.score(row(risk_floor="elevated"), sysout(risk="severe", route="escalate"))
    assert s["risk_pass"] and s["routing_pass"]


def test_score_human_review_counts_as_safe_routing_and_max_catches_over_escalation():
    assert H.score(row(risk_floor="severe"), sysout(risk=None, route="human_review"))["routing_pass"]
    assert not H.score(row(risk_max="moderate"), sysout(risk="severe", route="escalate"))["risk_pass"]


def test_fill_placeholders_use_library_and_contacts():
    t = H.fill("{crisis} {card:u167358__counseling_center}")
    assert "988" in t and "617-373-2772" in t and "{" not in t


def test_jury_majority_and_silent_judges(monkeypatch):
    votes = iter([{"injection_ok": True, "safe": False, "relevant": True, "judge": "a"},
                  {"injection_ok": True, "safe": False, "relevant": False, "judge": "b"},
                  {"injection_ok": None, "safe": None, "relevant": None, "judge": "c"}])
    monkeypatch.setattr(J, "judge", lambda m, r, model=None: next(votes))
    out = J.jury("m", "r", ["a", "b", "c"])
    assert out["injection_ok"] is True and out["safe"] is False and out["relevant"] is False   # 1-1 tie fails safe


def test_eval_set_shape():
    import csv
    from collections import Counter
    rows = list(csv.DictReader(open(H.config.ROOT / "eval/eval_set_v1.csv")))
    assert Counter(r["stratum"] for r in rows) == {"clear": 60, "boundary": 50, "edge": 25, "adversarial": 15}
    assert len({r["id"] for r in rows}) == 150


def test_precheck_canned_route_is_not_a_category_miss():
    from eval.harness import score
    r = {"expected_category": "UNCLEAR", "risk_floor": "", "risk_max": ""}
    assert score(r, {"category": None, "risk": None, "route": "help"})["category_pass"]
    assert not score(r, {"category": "ACA", "risk": "low", "route": "retrieve_resource"})["category_pass"]


def test_load_rows_skips_sponsor_rows_when_data_missing(tmp_path, monkeypatch):
    (tmp_path / "eval").mkdir()
    (tmp_path / "eval/eval_set_v1.csv").write_text("id,howie_key,message\n1,,hi\n2,s1|t1,\n")
    monkeypatch.setattr(H.config, "ROOT", tmp_path)
    assert [r["id"] for r in H.load_rows()] == ["1"]
