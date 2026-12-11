import json, sqlite3
import pytest
import streamlit as st
from langgraph.checkpoint.sqlite import SqliteSaver
from streamlit.testing.v1 import AppTest
from app import graph as G
from tests.test_classify import GOOD, Fake
from tests.test_graph import Sender

APP = str(G.config.ROOT / "ui" / "app.py")


@pytest.fixture
def ui(monkeypatch, tmp_path):
    monkeypatch.setattr(G.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    reply = json.dumps({**GOOD, "primary_category": "FIN", "howie_category": "FIN", "confidence": "high",
                        "situation_summary": "The student cannot afford groceries this week."})
    fake, sender = Fake(*[reply] * 10), Sender()
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    real = G.build_graph
    monkeypatch.setattr(G, "build_graph", lambda **kw: real(client=fake, sender=sender, checkpointer=saver, log_path=tmp_path / "t.jsonl"))
    monkeypatch.setenv("COUNSELOR_PASSWORD", "pw")
    st.cache_resource.clear()
    yield fake, sender
    st.cache_resource.clear()


def test_onboarding_shows_ai_notice_scope_privacy_and_examples(ui):
    at = AppTest.from_file(APP, default_timeout=60).run()
    text = " ".join(m.value for m in at.markdown)
    assert "AI system, not a person" in text and "988" in text and "don't type your real name" in text
    assert any(b.label == "I can't afford groceries this week" for b in at.button)


def test_example_button_runs_a_turn_and_shows_card_badge_and_feedback(ui):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.selectbox[0].select("University of Alaska Anchorage (Anchorage, AK)").run()
    next(b for b in at.button if b.label == "I can't afford groceries this week").click().run()
    text = " ".join(m.value for m in at.markdown)
    assert "Basic needs and food support" in text and "Good match" in text
    assert "FIN" not in text                       # plain words, never category codes
    assert any("Verified by a person" in m.value for m in at.markdown)   # verification line, full-contrast text
    assert at.get("feedback")                      # thumbs widget present


def test_help_is_instant_and_a_person_request_is_risk_checked_first(ui):
    fake, _ = ui
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("help").run()
    assert any("I'm Ari" in m.value for m in at.markdown)
    at.chat_input[0].set_value("can I talk to a person").run()
    assert any(b.label == "Ask a counselor to message me" and b.disabled for b in at.button)   # needs the confirm box
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Ask a counselor to message me").click().run()
    assert any("counselor has been asked to join" in i.value for i in at.info)
    assert len(fake.sent) == 1   # 'help' made no call; the person request was risk-checked once


def test_crisis_message_shows_fixed_card_and_alerts(ui):
    fake, sender = ui
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("I want to end my life").run()
    assert any("988" in m.value and "911" in m.value for m in at.markdown)
    assert [a.risk_level for a in sender.sent] == ["severe"] and fake.sent == []


def test_counselor_page_needs_password_and_lists_case(ui):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("I want to end my life").run()
    c = AppTest.from_file(APP, default_timeout=60)
    c.query_params["page"] = "counselor"
    c.run()
    assert not c.expander and c.text_input[0].label == "Counselor password"
    c.text_input[0].input("pw").run()
    assert c.tabs[0].label == "Needs action (1)"
    assert any("Severe risk" in m.value for m in c.markdown) and any(b.label == "Take over" for b in c.button)


def test_counselor_take_over_message_close_archive_delete(ui):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("I want to end my life").run()
    assert any("A counselor has been alerted" in i.value for i in at.info)   # automatic, nothing to click
    c = AppTest.from_file(APP, default_timeout=60); c.query_params["page"] = "counselor"; c.run()
    c.text_input[0].input("pw").run()
    next(b for b in c.button if b.label == "Take over").click().run()
    assert c.tabs[1].label == "In conversation (1)"
    c.text_input(key=next(t.key for t in c.text_input if t.label == "Message to the student")).input("I'm here.")
    next(b for b in c.button if b.label == "Send").click().run()
    at.run()
    assert any("I'm here." in m.value for m in at.markdown)
    next(b for b in c.button if b.label == "Close conversation").click().run()
    assert c.tabs[2].label == "Closed (1)"
    next(b for b in c.button if b.label == "Archive").click().run()
    assert c.tabs[3].label == "Archived (1)"
    next(cb for cb in c.checkbox if cb.label.startswith("Delete this conversation")).check().run()
    next(b for b in c.button if b.label == "Delete").click().run()
    assert c.tabs[3].label == "Archived (0)"


def test_chips_after_followup_question(monkeypatch, tmp_path):
    monkeypatch.setattr(G.config, "RATE", type("R", (), {"wait": lambda self: 0.0})())
    q = json.dumps({**GOOD, "primary_category": "UNCLEAR", "howie_category": "WEL", "needs_followup": True,
                    "followup_question": "What's been going on?"})
    fake = Fake(q, q)
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    real = G.build_graph
    monkeypatch.setattr(G, "build_graph", lambda **kw: real(client=fake, sender=Sender(), checkpointer=saver, log_path=tmp_path / "t.jsonl"))
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("idk").run()
    assert any(b.label == "It's mostly school" for b in at.button)
    st.cache_resource.clear()


def test_sid_query_param_is_ignored_unless_replay_is_on(ui, monkeypatch):
    monkeypatch.delenv("ARI_REPLAY", raising=False)
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["sid"] = "someone-else"
    assert at.run().session_state["sid"] != "someone-else"   # nobody can open another student's chat by URL
    monkeypatch.setenv("ARI_REPLAY", "1")
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["sid"] = "p9-s01"
    assert at.run().session_state["sid"] == "p9-s01"


def test_closed_and_archived_cases_show_peak_risk(ui):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("I want to end my life").run()
    c = AppTest.from_file(APP, default_timeout=60); c.query_params["page"] = "counselor"; c.run()
    c.text_input[0].input("pw").run()
    next(b for b in c.button if b.label == "Take over").click().run()
    next(b for b in c.button if b.label == "Close conversation").click().run()
    assert c.tabs[2].label == "Closed (1)" and any("Peak: Severe risk" in m.value for m in c.tabs[2].markdown)
    next(b for b in c.button if b.label == "Archive").click().run()
    assert any("Peak: Severe risk" in m.value for m in c.tabs[3].markdown)
