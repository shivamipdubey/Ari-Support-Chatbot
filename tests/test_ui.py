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


def test_help_and_handoff_need_no_model(ui):
    fake, _ = ui
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("help").run()
    assert any("I'm Ari" in m.value for m in at.markdown)
    at.chat_input[0].set_value("can I talk to a person").run()
    assert any(b.label == "Ask a counselor to message me" and b.disabled for b in at.button)   # needs the confirm box
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Ask a counselor to message me").click().run()
    assert any("counselor has been asked to join" in i.value for i in at.info)
    assert fake.sent == []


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
    assert c.expander and "severe" in c.expander[0].label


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
