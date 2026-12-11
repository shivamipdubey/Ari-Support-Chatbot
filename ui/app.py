"""Streamlit front end (Phase 7). Student chat by default; ?page=counselor opens the counselor dashboard, behind
COUNSELOR_PASSWORD from .env, meant for a second screen, never the projected one.

Run: .venv/bin/streamlit run ui/app.py"""
import json, os, sys, time, uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import config, graph as G, guard, log as applog, retrieve  # noqa: E402

COUNSELOR_PAGE = st.query_params.get("page") == "counselor"
st.set_page_config(page_title="Counselor dashboard" if COUNSELOR_PAGE else "Ari, campus support guide",
                   page_icon="🧑‍⚕️" if COUNSELOR_PAGE else "🌙", layout="wide" if COUNSELOR_PAGE else "centered")
config.load_env()

# Evening palette, contrast checked in .streamlit/config.toml. Marigold belongs to the crisis band alone.
st.html("""<style>
:root{--ink:#25213B;--iris:#5546C4;--mist:#F3F1FC;--line:#DDD8F6;--marigold:#FFC94D;--muted:#5D5875}
/* WCAG 2.4.7: the scrollable chat area takes keyboard focus, so it shows a ring like every other control */
main:focus-visible{outline:3px solid var(--iris) !important;outline-offset:-3px}
/* WCAG 1.4.10: button labels wrap on narrow screens instead of being cut off */
.stButton button p{white-space:normal !important;overflow:visible !important;text-overflow:clip !important}
/* High-contrast mode drops the dot of the chosen tone; bold and underline show it without colour */
@media (forced-colors: active){[data-testid=stRadio] label:has(input:checked) p{font-weight:700;text-decoration:underline}}

/* WCAG 1.4.3: Streamlit fades captions (60% opacity) to 4.1:1; the muted ink is 6.7:1 on white and 6.3:1 on the sidebar */
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p{color:var(--muted) !important;opacity:1 !important}

/* Crisis band: the one warm, loud thing on the screen */
.crisis{background:var(--marigold);color:var(--ink);border-radius:16px;padding:14px 16px 12px;margin:0 0 4px}
.crisis p{margin:0 0 6px;line-height:1.35}
.crisis .head{font-weight:700;font-size:1.02rem}
.crisis a{color:var(--ink);font-weight:800;text-decoration:underline;text-underline-offset:3px}
.crisis .big{font-size:1.5rem;font-weight:800;letter-spacing:-.01em}
.crisis a:focus-visible{outline:3px solid var(--ink);outline-offset:2px;border-radius:4px}

/* Greeting */
.st-key-hero h1{font-size:clamp(2.6rem,7vw,4rem);line-height:1.02;letter-spacing:-.025em;color:var(--iris);font-weight:800;padding:0 0 .35rem}
.st-key-hero .lede{font-size:1.22rem;line-height:1.5;max-width:36ch;margin:0 0 1.2rem}
.st-key-topbar h1{font-size:1.5rem;font-weight:800;color:var(--iris);padding:0}
.st-key-topbar p{color:var(--muted);margin:0}
.st-key-examples .stButton button{border-radius:999px;border:1.5px solid var(--line);background:#fff;padding:.55rem 1.1rem;min-height:44px}
.st-key-examples .stButton button:hover{border-color:var(--iris);background:var(--mist)}
.st-key-goodtoknow{background:var(--mist);border-radius:18px;padding:16px 20px 6px;margin-top:.8rem}
.st-key-goodtoknow p{font-size:.98rem;line-height:1.5}

/* Chat bubbles: Ari on the left in mist, the student on the right in iris, a counselor outlined */
[data-testid=stChatMessage]{border-radius:20px;padding:.85rem 1.1rem;background:var(--mist);width:92%;margin:0 0 .55rem 0;gap:.75rem;box-sizing:border-box}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]){flex-direction:row-reverse;background:var(--iris);width:auto;max-width:86%;margin:0 0 .55rem auto}
[data-testid=stChatMessageAvatarUser]{background:#fff !important}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]) [data-testid=stChatMessageAvatarUser] *{color:var(--iris)}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]) *{color:#fff}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]) [data-testid=stCaptionContainer] *{color:#EDEAFF !important}
[data-testid=stChatMessage]:has([class*="st-key-counselor"]){background:#fff;border:2px solid var(--iris)}
[class*="st-key-card"]{background:#fff;border-radius:14px !important}
.st-key-quickreplies .stButton button{border-radius:999px;border:1.5px solid var(--line);background:#fff;min-height:40px}
.st-key-quickreplies .stButton button:hover{border-color:var(--iris);background:var(--mist)}
[data-testid=stChatInput] textarea{font-size:1.05rem}

/* Counselor dashboard: the left edge of each case shows its risk */
.pill{display:inline-block;border-radius:999px;padding:2px 10px;font-weight:700;font-size:.86rem}
[class*="st-key-case_"]{border-left-width:6px !important;border-left-style:solid !important;border-radius:14px !important}
[class*="st-key-case_severe"]{border-left-color:#B42318 !important}
[class*="st-key-case_elevated"]{border-left-color:#D97706 !important}
[class*="st-key-case_moderate"]{border-left-color:#8B7FE0 !important}
[class*="st-key-case_low"],[class*="st-key-case_none"],[class*="st-key-case_unrated"]{border-left-color:#3F9A6B !important}
.who{font-weight:700}
.st-key-dash{max-width:1180px;margin:0 auto}
.st-key-dash [data-testid=stTabs] button p{font-size:1rem}
</style>""")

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
ARI, COUNSELOR = "🌙", "🧑‍⚕️"
CRISIS_BAND = """<div class="crisis" role="region" aria-label="Crisis lines">
<p class="head">Need someone right now?</p>
<p class="big"><a href="tel:988">Call or text 988</a></p>
<p>Free and confidential, any time. In an emergency, <a href="tel:911">call 911</a>.</p></div>"""


@st.cache_resource
def get_graph():
    return G.build_graph()


@st.cache_resource
def campuses():
    lib = json.loads((config.ROOT / config.SETTINGS["resources"]).read_text())["institutions"]
    return {f"{i['institution']} ({i['city']}, {i['state']})": i["university_id"] for i in sorted(lib, key=lambda i: i["institution"])}


def when(ts):
    return datetime.fromtimestamp(ts).strftime("%-I:%M %p") if ts else ""


def ago(ts):
    if not ts:
        return "no messages yet"
    m = int((time.time() - ts) // 60)
    return "just now" if m < 1 else f"{m} min ago" if m < 60 else f"{m // 60} h ago" if m < 1440 else f"{m // 1440} d ago"


def live(text):
    """Screen readers announce the newest reply (WCAG 4.1.3 status messages)."""
    st.html(f'<div aria-live="polite" role="status" style="position:absolute;left:-9999px;">{text}</div>')


def render_card(cid, key):
    c = retrieve.cards()[cid]
    m = c["metadata"]
    icon, label = VERIFIED[m["verification"]]
    with st.container(border=True, key=key):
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


def render_reply(h, i):
    text = h["text"]
    if h.get("resource_ids"):
        text = text.split("\n\n" + G.REPLIES["resource_intro"])[0]   # cards render below as cards
    st.markdown(text)
    if h.get("resource_ids"):
        icon, label = BADGE[h.get("confidence") or "medium"]
        st.markdown(f"**{icon} {label}**")
        st.markdown(G.REPLIES["resource_intro"])
        for n, cid in enumerate(h["resource_ids"]):
            render_card(cid, f"card{i}_{n}")


def welcome(ss):
    with st.container(key="hero"):
        st.markdown("# Hi, I'm Ari.")
        st.markdown('<p class="lede">Tell me what\'s going on: classes, money, people, sleep, anything. '
                    "I'll help you sort it out and find the right place on campus or nearby.</p>", unsafe_allow_html=True)
    st.markdown("**Try one:**")
    with st.container(key="examples"):
        cols = st.columns(2)
        for i, ex in enumerate(EXAMPLES):
            if cols[i % 2].button(ex, key=f"ex{i}", use_container_width=True):
                ss.pending = ex; st.rerun()
    with st.container(key="goodtoknow"):
        st.markdown(
            "**You're talking to an AI system, not a person.** I listen and point you to offices at your school or national lines.\n\n"
            "**What I can't do:** give medical, legal or financial advice. For an emergency, call or text **988** or call **911**.\n\n"
            "**Privacy:** please don't type your real name or contact details. Names, emails and phone numbers are removed before "
            "anything is stored or sent. Logs keep only labels and timing, never your words. This demo deletes them afterwards.\n\n"
            "Ask me how this works any time, or ask for a person and a counselor can message you here.")


def student():
    g = get_graph()
    ss = st.session_state
    # ARI_REPLAY=1 (test screenshots only, never on a served app): ?sid= opens a stored test conversation
    ss.setdefault("sid", st.query_params.get("sid") if os.environ.get("ARI_REPLAY") == "1" and st.query_params.get("sid") else uuid.uuid4().hex)
    cfg = {"configurable": {"thread_id": ss.sid}}

    with st.sidebar:
        st.html(CRISIS_BAND)
        st.subheader("About you")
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
        st.caption("Type **help** to see what I can do. Ask for a person any time.")

    if guard.kill_switch_on():
        st.warning("The chatbot is paused. Call or text 988 to reach a person.", icon="⏸️")

    vals = g.get_state(cfg).values
    hist = vals.get("conversation_history", [])
    if not hist:
        welcome(ss)
    else:
        with st.container(key="topbar"):
            st.markdown("# Ari")
            st.markdown("Your campus support guide. An AI, not a person.")

    for i, h in enumerate(hist):
        role = {"student": "user", "chatbot": "assistant", "counselor": "assistant"}[h["role"]]
        with st.chat_message(role, avatar=COUNSELOR if h["role"] == "counselor" else ARI if h["role"] == "chatbot" else None):
            if h["role"] == "counselor":
                with st.container(key=f"counselor{i}"):
                    st.markdown("**Counselor**")
                    st.markdown(h["text"])
            elif h["role"] == "chatbot":
                render_reply(h, i)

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

    last = hist[-1] if hist else {}
    if last.get("route") == "ask_followup":   # heuristic 6: suggested replies after a question
        with st.container(key="quickreplies"):
            cols = st.columns(len(CHIPS))
            for i, chip in enumerate(CHIPS):
                if cols[i].button(chip, key=f"chip{len(hist)}_{i}", use_container_width=True):
                    ss.pending = chip; st.rerun()

    status = vals.get("counselor_status")
    # Escalation is automatic: the student is told a person is coming, with nothing to click.
    if status == "pending":
        st.info("A counselor has been alerted and can message you right here. You don't need to do anything else. "
                "If you're in danger right now, call 911.", icon="🤝")
    elif status == "review":
        st.info("A person will look over this conversation and can message you here.", icon="🤝")
    wants = last.get("route") == "handoff" or vals.get("wants_person")
    if wants and status not in ("requested", "taken_over", "pending"):
        with st.container(border=True):
            ok = st.checkbox("Yes, I'd like a counselor to message me in this chat.")
            if st.button("Ask a counselor to message me", disabled=not ok, type="primary"):
                G.request_person(g, ss.sid); st.rerun()
    if hist:   # any open chat: a counselor can take over an escalated case without the student asking first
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
        with st.status("Ari is reading your message…", expanded=False) as s:
            G.chat_turn(g, ss.sid, prompt, tone=tone, campus_id=campuses().get(label) if label else None,
                        home_city=city or None, home_state=(state or "").upper() or None)
            s.update(label="Done", state="complete")
        st.rerun()


# ---------------------------------------------------------------- counselor dashboard
STAGES = [("Needs action", ("pending", "review", "requested")), ("In conversation", ("taken_over",)),
          ("Closed", ("confirmed", "downgraded", "closed")), ("Archived", ("archived",))]
RISK = {"severe": ("#B42318", "#FEE4E2", "Severe"), "elevated": ("#93370D", "#FEF0C7", "Elevated"),
        "moderate": ("#4A3DB0", "#ECE9FB", "Moderate"), "low": ("#24603F", "#E3F1E8", "Low"),
        "none": ("#24603F", "#E3F1E8", "None"), None: ("#5D5875", "#F1F0F4", "Not rated")}
RANK = {"severe": 0, "elevated": 1, "moderate": 2, "low": 3, "none": 4, None: 5}
STATUS = {"pending": "Escalated, waiting", "review": "Needs review", "requested": "Student asked for a person",
          "taken_over": "You're in the chat", "confirmed": "Confirmed", "downgraded": "Downgraded", "closed": "Closed",
          "archived": "Archived"}


def last_ts(v):
    return max((h.get("ts") or 0 for h in v.get("conversation_history", [])), default=0)


SORTS = {"Highest risk first": lambda v: (RANK.get(v.get("stored_risk"), 5), last_ts(v)),
         "Newest first": lambda v: -last_ts(v), "Oldest first": lambda v: last_ts(v)}


WHY = {"active_ideation": "Crisis words in the student's message (keyword rule, before any model call).",
       "timeout": "The model did not answer in time, so a person reviews it."}


def case_card(g, sid, v, stage):
    c = v.get("classification") or {}
    risk = v.get("stored_risk")
    peak = stage in ("Closed", "Archived") and v.get("peak_risk")   # the case record; stored risk may be cleared on close
    fg, bg, word = RISK.get(peak or risk, RISK[None])
    word = f"Peak: {word}" if peak else word
    hist = v.get("conversation_history", [])
    rule = v.get("precheck") or c.get("rule_fired")
    topic = NAMES.get(c.get("primary_category")) or ("Crisis language" if rule == "active_ideation" else "Not classified yet")
    summary = c.get("situation_summary") or ("The student used crisis words. Read the conversation." if rule == "active_ideation"
                                            else "No summary yet.")
    with st.container(border=True, key=f"case_{risk or 'unrated'}_{sid}"):
        left, right = st.columns([5, 6], gap="large")
        with left:
            st.markdown(f'<span class="pill" style="color:{fg};background:{bg}">{word} risk</span> &nbsp;'
                        f'<strong>Case {v.get("case_id")}</strong>', unsafe_allow_html=True)
            st.markdown(f"**{topic}**, last message {ago(last_ts(v))}")
            st.markdown(f"**{STATUS.get(v.get('counselor_status'), v.get('counselor_status'))}.** {summary}")
            st.caption("Why flagged: " + (WHY.get(rule) or c.get("reasoning") or "not recorded"))
            if stage == "In conversation":
                with st.form(f"f{sid}", clear_on_submit=True, border=False):   # Enter sends; the box clears so nothing is sent twice
                    msg = st.text_input("Message to the student", key=f"m{sid}")
                    if st.form_submit_button("Send", type="primary") and msg.strip():
                        G.counselor_message(g, sid, msg.strip()); st.rerun()
            actions(g, sid, stage)
        with right:
            st.markdown(f"**Conversation** ({len(hist)} messages)")
            with st.container(height=300, border=True):
                for h in hist:
                    who = {"student": "Student", "chatbot": "Ari", "counselor": "You"}[h["role"]]
                    st.markdown(f'<span class="who">{who}</span> <span style="color:#5D5875">{when(h.get("ts"))}</span>',
                                unsafe_allow_html=True)
                    st.markdown(h["text"][:800])


def actions(g, sid, stage):
    def act(name, **kw):
        G.counselor_action(g, sid, name, **kw); st.rerun()
    if stage == "Needs action":
        a, b = st.columns(2); c, d = st.columns(2)
        if a.button("Take over", key=f"t{sid}", type="primary", use_container_width=True): act("take_over")
        if b.button("Confirm", key=f"c{sid}", use_container_width=True, help="Risk is right; keep the crisis path."): act("confirm")
        with c.popover("Downgrade", use_container_width=True):
            lvl = st.selectbox("Downgrade to", ["moderate", "low", "none"], key=f"l{sid}")
            if st.button("Downgrade", key=f"d{sid}", type="primary"): act("downgrade", downgrade_to=lvl)
        if d.button("Archive", key=f"a{sid}", use_container_width=True): act("archive")
    elif stage == "In conversation":
        a, b = st.columns(2)
        if a.button("Close conversation", key=f"x{sid}", use_container_width=True, help="Ari answers the student again."): act("close")
        if b.button("Archive", key=f"a{sid}", use_container_width=True): act("archive")
    elif stage == "Closed":
        a, b = st.columns(2)
        if a.button("Reopen and take over", key=f"t{sid}", use_container_width=True): act("take_over")
        if b.button("Archive", key=f"a{sid}", use_container_width=True): act("archive")
    else:
        a, b = st.columns(2)
        if a.button("Restore", key=f"r{sid}", use_container_width=True): act("restore")
        with b.popover("Delete permanently", use_container_width=True):
            sure = st.checkbox("Delete this conversation for good. It cannot be undone.", key=f"sure{sid}")
            if st.button("Delete", key=f"del{sid}", type="primary", disabled=not sure):
                G.delete_session(g, sid); st.rerun()


def counselor():
    pw = os.environ.get("COUNSELOR_PASSWORD")
    if not pw:
        st.error("Set COUNSELOR_PASSWORD in .env to use the counselor dashboard."); return
    if not st.session_state.get("counselor_ok"):
        st.title("Counselor dashboard")
        if st.text_input("Counselor password", type="password") == pw:
            st.session_state.counselor_ok = True; st.rerun()
        return
    g = get_graph()
    cases = {sid: v for sid, v in G.sessions(g).items() if v.get("counselor_status")}
    sig = lambda vs: {sid: (len(v.get("conversation_history", [])), v.get("counselor_status")) for sid, v in vs.items()}
    seen = sig(cases)

    @st.fragment(run_every=5)
    def poll():   # new cases and student replies show up without the counselor reloading
        if sig({sid: v for sid, v in G.sessions(g).items() if v.get("counselor_status")}) != seen:
            st.rerun(scope="app")
    poll()

    dash = st.container(key="dash")
    dash.title("Counselor dashboard")
    dash.caption("Keep this screen off the projector. Transcripts here are already redacted. Updates every 5 seconds.")
    f1, f2 = dash.columns([2, 1])
    find = f1.text_input("Find a case", placeholder="Case id, for example C-1A2B3C4D").strip().upper()
    order = f2.selectbox("Sort", list(SORTS))
    shown = {sid: v for sid, v in cases.items() if not find or find in (v.get("case_id") or "")}
    groups = {name: sorted(((sid, v) for sid, v in shown.items() if v.get("counselor_status") in sts), key=lambda kv: SORTS[order](kv[1]))
              for name, sts in STAGES}
    tabs = dash.tabs([f"{name} ({len(groups[name])})" for name, _ in STAGES])
    empty = {"Needs action": "Nothing waiting. New escalations and requests appear here on their own.",
             "In conversation": "You're not in any chats. Use Take over on a case to message the student.",
             "Closed": "No closed cases.", "Archived": "Nothing archived."}
    for tab, (name, _) in zip(tabs, STAGES):
        with tab:
            if not groups[name]:
                st.info(empty[name])
            elif name == "Archived":
                with st.popover("Delete all archived"):
                    sure = st.checkbox(f"Delete {len(groups[name])} archived conversations for good.", key="sure_all")
                    if st.button("Delete all", type="primary", disabled=not sure):
                        for sid, _ in groups[name]:
                            G.delete_session(g, sid)
                        st.rerun()
            for sid, v in groups[name]:
                case_card(g, sid, v, name)


if COUNSELOR_PAGE:
    counselor()
else:
    student()
