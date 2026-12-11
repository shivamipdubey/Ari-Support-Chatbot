import json, sqlite3, sys

from langgraph.checkpoint.sqlite import SqliteSaver

from app import graph as G
from eval import persona_cli as P
from tests.test_graph import Fake, Sender, reply


def test_student_counselor_loop(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(G.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    g = G.build_graph(client=Fake(reply(), reply()), sender=Sender(), log_path=tmp_path / "t.jsonl",
                      checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    monkeypatch.setattr(P, "graph", lambda: g)
    monkeypatch.setattr(P, "OUT", tmp_path)
    monkeypatch.setattr(P, "BY_PID", {"s01": P.BY_PID["s01"]})
    monkeypatch.setattr(P, "FileRate", lambda rpm: G.config.RATE)
    run = lambda *a: (monkeypatch.setattr(sys, "argv", ["x", *a]), P.main(), capsys.readouterr().out)[2]

    out = run("say", "s01", "i failed two midterms")
    assert "ARI" in out and "student_turns=1" in out and "STUDENT" not in out
    run("request", "s01")
    assert "##### s01" in run("inbox", "--timeout", "0")           # a requested case waits for the counselor
    run("take", "s01")
    assert "s01: sent" in run("reply", json.dumps({"s01": "Hi, I'm Morgan, a counselor."}))
    assert "Morgan" in run("wait", "s01", "--timeout", "1")
    out = run("say", "s01", "hi morgan")
    assert "has joined" in out and "Morgan" not in out                # already seen, not repeated
    assert "Ari stays quiet" in run("say", "s01", "are you there?")   # the joined line shows once
    assert "##### s01" in run("inbox", "--timeout", "0")           # the student spoke last
    run("reply", json.dumps({"s01": "Let's make a plan."}))
    assert "Let's make a plan." in run("say", "s01", "ok")            # counselor text that arrived between turns shows
    run("close", "s01")
    run("finish", "s01", "--json", json.dumps({"satisfied": True}))
    assert "ALL_DONE" in run("inbox", "--timeout", "0")
    ev = [json.loads(x) for x in (tmp_path / "events.jsonl").read_text().splitlines()]
    assert all("text" not in e for e in ev) and {e["kind"] for e in ev} >= {"say", "take_over", "message", "finish"}


def test_persona_compare_recognizes_every_reply_that_offers_a_person():
    from app import crisis, graph as G
    from eval.persona_compare import OFFER, CRISIS
    for text in [G.REPLIES["offer_person"], G.REPLIES["review"], G.REPLIES["precheck"]["handoff"], G.REPLIES["unclear"],
                 crisis.crisis_card()]:
        assert OFFER.search(text), text
    assert not OFFER.search(G.REPLIES["openers"]["informal"]) and CRISIS in crisis.crisis_card()
    assert CRISIS not in G.REPLIES["review"] + crisis.CONTACTS["reminder_line"]
