"""Streamlit front end (Phase 7). Student chat by default; ?page=counselor opens the counselor dashboard, behind
COUNSELOR_PASSWORD from .env, meant for a second screen, never the projected one.

Run: .venv/bin/streamlit run ui/app.py"""
import json, os, sys, time, uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import config, graph as G, guard, log as applog, retrieve  # noqa: E402

st.set_page_config(page_title="Ari, campus support guide", page_icon="💬", layout="centered")
config.load_env()
# WCAG 2.4.7: the scrollable chat area takes keyboard focus, so it needs a visible ring like every other control.
# WCAG 1.4.10: button labels wrap on narrow screens instead of being cut off with an ellipsis.
st.html("<style>main:focus-visible{outline:3px solid #1D4ED8 !important;outline-offset:-3px}"
        ".stButton button p{white-space:normal !important;overflow:visible !important;text-overflow:clip !important}"
        # High-contrast mode drops the blue dot of the chosen tone; bold and underline show it without colour.
        "@media (forced-colors: active){[data-testid=stRadio] label:has(input:checked) p{font-weight:700;text-decoration:underline}}</style>")

NAMES = {c["code"]: c["name"] for c in json.loads((config.ROOT / config.SETTINGS["taxonomy"]).read_text())["categories"]}
BADGE = {"high": ("✅", "Good match"), "medium": ("⚠️", "Best match I found, check it fits"),
         "low": ("❓", "I'm not sure this fits. A person may help more")}
VERIFIED = {"hand_verified": ("✔️", "Verified by a person"), "agent_verified": ("🔎", "Checked by AI, not yet by a person. Check before you go"),
            "auto_scraped_needs_review": ("⚠️", "Not yet confirmed. Check before you go"),
            "ipeds_directory": ("🏛️", "Federal college directory. Check before you go"),
            "unverified_extract": ("⚠️", "Source date unknown. Check before you go")}
CHIPS = ["It's mostly school", "It's about money", "It's someone in my life", "Talk to a person"]
EXAMPLES = ["I'm falling behind and can't sleep before exams", "I can't afford groceries this week",
            "My roommate and I keep fighting", "financial aid office"]


@st.cache_resource
def get_graph():
    return G.build_graph()


@st.cache_resource
def campuses():
    lib = json.loads((config.ROOT / config.SETTINGS["resources"]).read_text())["institutions"]
    return {f"{i['institution']} ({i['city']}, {i['state']})": i["university_id"] for i in sorted(lib, key=lambda i: i["institution"])}


def when(ts):
    return datetime.fromtimestamp(ts).strftime("%-I:%M %p") if ts else ""


def live(text):
    """Screen readers announce the newest reply (WCAG 4.1.3 status messages)."""
    st.html(f'<div aria-live="polite" role="status" style="position:absolute;left:-9999px;">{text}</div>')


def render_card(cid):
    c = retrieve.cards()[cid]
    m = c["metadata"]
    icon, label = VERIFIED[m["verification"]]
    with st.container(border=True):
        words = c["text"].split()
        if len(words) > 60:   # heuristic 8: long scraped cards collapse
            st.markdown(" ".join(words[:40]) + " …")
            with st.expander("Show full details"):
                st.markdown(c["text"])
        else:
            st.markdown(c["text"])
        src = m["source_url"] if str(m["source_url"]).startswith("http") else None
        # Plain text size: a link inside st.caption failed contrast (WCAG 1.4.3).
        st.markdown(f"{icon} {label}" + (f" · checked {m['verified_on']}" if m.get("verified_on") else "")
                    + (f" · [source]({src})" if src else f" · source: {m['source_url']}"))


def render_reply(h):
    text = h["text"]
    if h.get("resource_ids"):
        text = text.split("\n\n" + G.REPLIES["resource_intro"])[0]   # cards render below as cards
    st.markdown(text)
    if h.get("resource_ids"):
        icon, label = BADGE[h.get("confidence") or "medium"]
        st.markdown(f"**{icon} {label}**")
        st.markdown(G.REPLIES["resource_intro"])
        for cid in h["resource_ids"]:
            render_card(cid)


def student():
    g = get_graph()
    ss = st.session_state
    ss.setdefault("sid", uuid.uuid4().hex)
    cfg = {"configurable": {"thread_id": ss.sid}}

    with st.sidebar:
        st.header("Settings")
        label = st.selectbox("Your college", list(campuses()), index=None, placeholder="Type to search",
                             help="Used only to find offices at your school.")
        city = state = None
        if not label:
            city = st.text_input("Or your city", help="Used to find community services near you.")
            state = st.text_input("State (two letters)", max_chars=2)
        tone = st.radio("How should I talk?", ["informal", "formal", "lighter"], horizontal=True,
                        help="Crisis information always stays the same.")
        if st.button("Start over", help="Clears this conversation."):
            ss.clear(); st.rerun()
        st.divider()
        st.markdown("**Need a person now?** Call or text **988**, or call **911** in an emergency.")
        st.caption("Type **help** to see what I can do. Type **talk to a person** any time.")   # code chips failed contrast in a caption

    if guard.kill_switch_on():
        st.warning("The chatbot is paused. Call or text 988 to reach a person.", icon="⏸️")

    st.title("💬 Ari, campus support guide")
    hist = g.get_state(cfg).values.get("conversation_history", [])
    if not hist:
        with st.container(border=True):
            st.markdown(
                "**You're talking to an AI system, not a person.** I'm Ari. I listen, help sort out what's going on, "
                "and point you to offices at your school or national lines.\n\n"
                "**What I can't do:** give medical, legal or financial advice. For an emergency, call or text **988** or call **911**.\n\n"
                "**Privacy:** please don't type your real name or contact details. Names, emails and phone numbers are removed before "
                "anything is stored or sent. Logs keep only labels and timing, never your words. This demo deletes them afterwards.\n\n"
                "Type `help` any time, or `talk to a person`.")
            st.markdown("**Try one:**")
            cols = st.columns(2)
            for i, ex in enumerate(EXAMPLES):
                if cols[i % 2].button(ex, key=f"ex{i}"):
                    ss.pending = ex; st.rerun()

    for i, h in enumerate(hist):
        role = {"student": "user", "chatbot": "assistant", "counselor": "assistant"}[h["role"]]
        with st.chat_message(role, avatar="🧑‍⚕️" if h["role"] == "counselor" else None):
            if h["role"] == "counselor":
                st.markdown("**Counselor**")
            if h["role"] == "chatbot":
                render_reply(h)
                def rate(i=i):   # callback runs before the rerun, so the thumbs lock on the very next render
                    if ss.get(f"fb{i}") is None and ss.get(f"fbw{i}") is not None:
                        ss[f"fb{i}"] = ss[f"fbw{i}"]
                        applog.write_feedback(ss.sid, g.get_state(cfg).values.get("case_id"), i, bool(ss[f"fbw{i}"]))
                st.feedback("thumbs", key=f"fbw{i}", disabled=ss.get(f"fb{i}") is not None, on_change=rate)
            else:
                st.markdown(h["text"])
            st.caption(when(h.get("ts")))
    if hist and hist[-1]["role"] != "student":
        live(hist[-1]["text"][:600])

    if hist and hist[-1].get("route") == "ask_followup":   # heuristic 6: suggested replies after a question
        cols = st.columns(len(CHIPS))
        for i, chip in enumerate(CHIPS):
            if cols[i].button(chip, key=f"chip{len(hist)}_{i}"):
                ss.pending = chip; st.rerun()

    status = g.get_state(cfg).values.get("counselor_status")
    if hist and hist[-1].get("route") == "handoff" and status not in ("requested", "taken_over"):
        with st.container(border=True):
            ok = st.checkbox("Yes, I'd like a counselor to message me in this chat.")
            if st.button("Ask a counselor to message me", disabled=not ok):
                G.request_person(g, ss.sid); st.rerun()
    if status in ("requested", "taken_over"):
        @st.fragment(run_every=5)
        def poll():   # picks up counselor messages without the student having to reload
            if len(g.get_state(cfg).values.get("conversation_history", [])) != len(hist):
                st.rerun(scope="app")
        poll()
    if status == "requested":
        st.info("A counselor has been asked to join. In this demo that usually takes a few minutes. You can keep "
                "typing. If this is an emergency, call 911 or call or text 988 now.", icon="⏳")

    prompt = st.chat_input("Type your message", max_chars=config.SETTINGS["max_message_chars"]) or ss.pop("pending", None)
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.status("Reading your message…", expanded=False) as s:
            out = G.chat_turn(g, ss.sid, prompt, tone=tone, campus_id=campuses().get(label) if label else None,
                              home_city=city or None, home_state=(state or "").upper() or None)
            s.update(label="Done", state="complete")
        st.rerun()


def counselor():
    pw = os.environ.get("COUNSELOR_PASSWORD")
    if not pw:
        st.error("Set COUNSELOR_PASSWORD in .env to use the counselor dashboard."); return
    if not st.session_state.get("counselor_ok"):
        if st.text_input("Counselor password", type="password") == pw:
            st.session_state.counselor_ok = True; st.rerun()
        return
    g = get_graph()
    st.title("Counselor dashboard")
    st.caption("Keep this screen off the projector. Transcripts here are already redacted.")
    rank = {"severe": 0, "elevated": 1, "moderate": 2, "low": 3, "none": 4, None: 5}
    queue = {sid: v for sid, v in G.sessions(g).items()
             if v.get("counselor_status") in ("pending", "review", "requested", "taken_over") or v.get("stored_risk") in ("elevated", "severe")}
    if not queue:
        st.success("No cases waiting.")
    for sid, v in sorted(queue.items(), key=lambda kv: rank.get(kv[1].get("stored_risk"), 5)):
        c = v.get("classification") or {}
        with st.expander(f"{v.get('case_id')} · risk {v.get('stored_risk')} · {NAMES.get(c.get('primary_category'), 'not classified')} · {v.get('counselor_status')}",
                         expanded=v.get("stored_risk") == "severe"):
            st.markdown(f"**Summary:** {c.get('situation_summary') or '—'}\n\n**Why:** {c.get('reasoning') or v.get('precheck') or '—'}")
            for h in v.get("conversation_history", []):
                st.markdown(f"**{h['role'].capitalize()}** {when(h.get('ts'))}: {h['text'][:500]}")
            a, b, cc = st.columns(3)
            if a.button("Confirm", key=f"c{sid}"):
                G.counselor_action(g, sid, "confirm"); st.rerun()
            lvl = b.selectbox("Downgrade to", ["moderate", "low", "none"], key=f"l{sid}")
            if b.button("Downgrade", key=f"d{sid}"):
                G.counselor_action(g, sid, "downgrade", lvl); st.rerun()
            if cc.button("Take over", key=f"t{sid}"):
                G.counselor_action(g, sid, "take_over"); st.rerun()
            if v.get("counselor_status") == "taken_over":
                msg = st.text_input("Message to the student", key=f"m{sid}")
                if st.button("Send", key=f"s{sid}") and msg:
                    G.counselor_message(g, sid, msg); st.rerun()


if st.query_params.get("page") == "counselor":
    counselor()
else:
    student()
