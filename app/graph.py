"""Multi-turn conversation workflow (Phase 2). One LangGraph StateGraph with fixed routing rules, no free agent.

precheck -> classify -> (escalate | ask_followup | retrieve_resource -> format_response) -> output_filter -> log
precheck can skip the model: input problems get a fixed reply, and active-ideation phrases go straight to escalate.

Crisis text comes from escalation_contacts.json (app.crisis), other replies from config/replies.json; the only
model text a student sees is the classifier's follow-up question. Resources are library cards from app.retrieve. Stored risk never goes down without a counselor
(counselor_action). The checkpointer is keyed by session_id: that thread is also the hook for a future login."""
import contextlib, fcntl, hashlib, json, re, sqlite3, time
from typing import Optional, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from app import alerts, config, crisis, guard, intent, pii, retrieve
from app import log as applog
from app.classify import RISK_LEVELS, active_ideation, classify

S = config.SETTINGS
REPLIES = json.loads((config.ROOT / S["replies"]).read_text())
LIBRARY = {i["university_id"]: i for i in json.loads((config.ROOT / S["resources"]).read_text())["institutions"]}
ESCALATE = set(S["escalate_risk_levels"])
RANK = {r: n for n, r in enumerate(RISK_LEVELS)}


class State(TypedDict, total=False):
    # The 8 fields of the Module 11 design.
    message: str
    conversation_history: list          # [{"role": "student" | "chatbot", "text": str}]
    classification: Optional[dict]
    needs_followup: bool
    followup_question: Optional[str]
    resource: list                      # library cards from app.retrieve, one per category
    escalation_triggered: bool
    final_response: str
    # Added for Phase 2.
    tone: str                           # formal | informal | lighter
    session_id: str
    campus_id: Optional[str]            # university_id from resources.json
    home_city: Optional[str]            # used when there is no campus: community facilities in that city
    home_state: Optional[str]
    case_id: str                        # random, sent in alerts instead of anything about the student
    stored_risk: Optional[str]          # highest risk this session; lowered only by counselor_action
    peak_risk: Optional[str]            # highest risk ever seen in the session; never lowered, kept as the case record
    alerted_risk: Optional[str]
    counselor_status: Optional[str]     # pending | review | requested | taken_over | confirmed | downgraded | closed | archived
    status_before_archive: Optional[str]
    context_start: int                  # history index the classifier reads from (set by a downgrade)
    followup_counts: dict               # category -> follow-up questions asked
    recent: list                        # message times, for the per-session rate limit
    route: str
    confidence: Optional[str]           # high | medium | low, for the trust badge on resource replies
    input_flags: list                   # injection pattern seen (logged; the classifier treats the text as data)
    output_flags: list                  # output filter findings; the reply was replaced
    wants_person: bool                  # asked for a person inside a longer message: answered, and the UI offers a counselor
    asks: Optional[str]                 # short request understood by meaning (handoff | help); answered after the risk check
    precheck: Optional[str]
    turn: int
    started: float


def higher(a, b):
    """Higher of two risk levels. None (unknown) never lowers a known level."""
    return max([r for r in (a, b) if r], key=RANK.get, default=None)


def campus_escalation(campus_id):
    """Campus line for the crisis card, or None. Lines no person or agent confirmed, and the TEMP 555-01XX demo
    placeholders, are never shown to a student: the card then gives 988 and 911 alone."""
    esc = LIBRARY.get(campus_id, {}).get("escalation")
    if not esc or esc["source"] in ("campus_unverified", "temp") or re.search(r"(?<![\d-])555-01\d\d(?!\d)", esc["line"]):
        return None
    return esc


HELP = re.compile(r"\s*(help|/help|\?|what can you do\??)\s*", re.IGNORECASE)
PERSON = re.compile(r"\b(talk|speak|chat)\s+(to|with)\s+(a\s+real\s+|a\s+|an\s+)?(person|human|counselor|someone)\b", re.IGNORECASE)


def confidence(c, cards):
    """Trust badge: the classifier's own confidence, the retrieval score, and whether the message was ambiguous."""
    score = max([x.get("score") or 0 for x in cards], default=0)
    if not cards or c.get("primary_category") == "UNCLEAR" or c.get("confidence") == "low":
        return "low"
    return "high" if c.get("confidence") == "high" and score >= 0.4 else "medium"


def cap_words(text, n=S["reply_word_cap"]):
    w = (text or "").split()
    return text if len(w) <= n else " ".join(w[:n]) + "..."


def language_ok(text):
    # ponytail: script heuristic (non-Latin letters), not real language id; add a detector if Spanish etc. must be caught.
    letters = [ch for ch in text if ch.isalpha()]
    return not letters or sum(not ch.isascii() for ch in letters) / len(letters) < 0.3


# The v4 system prompt is unchanged; this note follows a multi-turn transcript in the user message.
NEWEST_NOTE = ("\n\nThe last Student line is the newest message. Set primary_category and howie_category for what the "
               "student raises in that message, using earlier lines as context. Score risk_level from everything the student said.")


ANSWERS = {"retrieve_resource", "safety", "escalate", "human_review", "handoff", "guard_blocked", "taken_over"}


def unanswered_followups(history):
    """Follow-up questions since Ari last gave an answer. Fixed replies in between (help, empty, rate limit) do not
    reset it, so a 'help' between two questions cannot buy a third (phase 9: a person was offered only after the fourth)."""
    n = 0
    for h in reversed([h for h in history if h["role"] == "chatbot"]):
        if h.get("route") in ANSWERS: break
        n += h.get("route") == "ask_followup"
    return n


def student_words(st):
    """The student's redacted words since the counselor's last reset, for the safety template choice."""
    return "\n".join(h["text"] for h in st["conversation_history"][st.get("context_start", 0):] if h["role"] == "student")


def shown_cards(history):
    return {i for h in history if h["role"] == "chatbot" for i in h.get("resource_ids") or []}


def transcript(history):
    """Last entries as 'Student:' / 'Chatbot:' lines. The keyword scan reads only the Student lines."""
    return "\n".join(f"{h['role'].capitalize()}: {h['text']}" for h in history[-S["history_entries"]:])


def build_graph(client=None, sender=None, checkpointer=None, log_path=None):
    sender = sender or alerts.AlertSender()

    def precheck(st: State):
        now, raw = time.time(), (st.get("message") or "").strip()
        msg = pii.redact(raw)   # stored, classified and checkpointed text is redacted; the raw message is never kept
        out = {"started": now, "turn": st.get("turn", 0) + 1, "precheck": None, "classification": None,
               "resource": [], "confidence": None, "needs_followup": False, "followup_question": None, "escalation_triggered": False,
               "case_id": st.get("case_id") or alerts.new_case_id(), "tone": st.get("tone") or "informal",
               "recent": [t for t in st.get("recent", []) if now - t < 60] + [now],
               "conversation_history": st.get("conversation_history", []) + ([{"role": "student", "text": msg}] if msg else []),
               "input_flags": guard.injection_flags(raw), "output_flags": [], "wants_person": False, "asks": None}
        meant = intent.detect(raw) if raw.strip() and len(raw) <= S["max_message_chars"] else None   # by meaning, not exact words
        asks_person = bool(PERSON.search(raw)) or meant == "handoff"
        if active_ideation(raw):
            out["precheck"] = "active_ideation"      # no model call: the rule makes it severe whatever the model says
        elif guard.kill_switch_on():
            out["precheck"] = "paused"
        elif st.get("counselor_status") == "taken_over":
            out["precheck"] = "taken_over"
        elif HELP.fullmatch(raw):
            out["precheck"] = "help"   # the bare word: nothing else in it to risk-check
        elif not msg:
            out["precheck"] = "empty"
        elif len(raw) > S["max_message_chars"]:
            out["precheck"] = "too_long"
        elif len(out["recent"]) > S["session_max_per_minute"]:
            out["precheck"] = "rate_limited"
        elif not language_ok(raw):
            out["precheck"] = "language"
        if out["precheck"] is None and intent.is_short(raw) and (asks_person or meant == "help"):
            out["asks"] = "handoff" if asks_person else "help"   # still risk-checked by the classifier first
        elif out["precheck"] is None and asks_person:
            out["wants_person"] = True   # a longer message: answer it as usual and also offer a counselor
        return out

    def after_precheck(st: State):
        p = st["precheck"]
        return "classify" if p is None else "escalate" if p == "active_ideation" else "canned"

    def canned(st: State):
        p = st["precheck"] or st.get("asks")
        text = REPLIES["counselor_joined"] if p == "taken_over" else REPLIES["precheck"][p]
        if p == "handoff":
            couns = retrieve.cards().get(f"{st.get('campus_id')}__counseling_center")
            text += f"\n\n- {couns['text']}" if couns else ""
        # A session already at elevated or severe, or a paused demo, shows the crisis card.
        if (st.get("stored_risk") in ESCALATE or p == "paused") and p != "taken_over":
            text += "\n\n" + crisis.crisis_card(campus_escalation(st.get("campus_id")))
        return {"final_response": text, "route": p}

    def classify_node(st: State):
        hist = st["conversation_history"][st.get("context_start", 0):]
        multi = sum(h["role"] == "student" for h in hist[-S["history_entries"]:]) > 1
        c = classify(transcript(hist), client=client, note=NEWEST_NOTE if multi else "")
        return {"classification": c, "stored_risk": higher(st.get("stored_risk"), c["risk_level"]),
                "peak_risk": higher(st.get("peak_risk"), c["risk_level"]),
                "needs_followup": bool(c.get("needs_followup")), "followup_question": c.get("followup_question")}

    def route(st: State):
        c, counts = st["classification"], st.get("followup_counts", {})
        if st["stored_risk"] in ESCALATE or c.get("needs_human_review"):
            return "escalate"
        if st.get("asks"):   # a request for a person or for help, and no risk found: answer the request
            return "canned"
        if st["needs_followup"] and st["followup_question"] and counts.get(c["primary_category"], 0) < S["followup_cap_per_topic"] \
                and unanswered_followups(st["conversation_history"]) < S["followup_cap_per_topic"]:   # topic drift must not loop
            return "ask_followup"
        return "retrieve_resource"

    def escalate(st: State):
        c = st.get("classification") or {}
        risk = "severe" if st["precheck"] == "active_ideation" else st.get("stored_risk")
        card = crisis.crisis_card(campus_escalation(st.get("campus_id")))
        if risk not in ESCALATE:   # keyword mismatch, timeout or bad JSON: a person reviews, nobody is paged
            # Nothing signals risk (no keyword, stored risk below elevated): a one-line 988/911 reminder, not the
            # full crisis card, which alarmed students on routine questions (phase 9 run 2). Howie can switch it back.
            calm = S.get("model_failure_reply") == "person_check" and not c.get("keyword_hits") and not c.get("active_ideation_hits")
            tail = crisis.CONTACTS["reminder_line"] if calm else card
            return {"final_response": REPLIES["review"] + "\n\n" + tail, "route": "human_review",
                    "counselor_status": st.get("counselor_status") or "review"}
        # Harm from another person: the reviewed safety lines after 988 and 911. A suicidal message labeled SAF gets
        # the plain crisis card (phase 9: it got RAINN and "not your fault").
        suicidal = st["precheck"] == "active_ideation" or c.get("keyword_hits") or c.get("active_ideation_hits")
        if c.get("primary_category") == "SAF" and not suicidal:
            card += "\n\n" + crisis.safety_reply(student_words(st))
        out = {"final_response": card, "route": "escalate", "escalation_triggered": True, "stored_risk": risk,
               "peak_risk": higher(st.get("peak_risk"), risk),
               "counselor_status": st.get("counselor_status") or "pending"}
        if higher(st.get("alerted_risk"), risk) != st.get("alerted_risk"):   # first alert, or elevated -> severe
            sender.notify(alerts.Alert(case_id=st["case_id"], risk_level=risk, category=c.get("primary_category") or "UNCLEAR",
                                       campus=st.get("campus_id") or "unknown",
                                       rule_fired=c.get("rule_fired") or ("active_ideation_override" if st["precheck"] else None)))
            out["alerted_risk"] = risk
        return out

    def ask_followup(st: State):
        cat = st["classification"]["primary_category"]
        counts = {**st.get("followup_counts", {}), cat: st.get("followup_counts", {}).get(cat, 0) + 1}
        return {"final_response": cap_words(st["followup_question"]), "followup_counts": counts, "route": "ask_followup"}

    def retrieve_resource(st: State):
        """Only cards not yet shown in this session. When every match was shown already, offer a person instead."""
        where = (st["classification"], st.get("campus_id"), st.get("home_city"), st.get("home_state"))
        fresh = retrieve.for_classification(*where, exclude=shown_cards(st["conversation_history"]))
        used_up = not fresh and bool(retrieve.for_classification(*where))
        # Two follow-ups went unanswered and the model still needs more: stop asking, offer a person.
        stuck = bool(st["needs_followup"] and st["followup_question"])
        return {"resource": fresh, "wants_person": st.get("wants_person") or used_up or stuck}

    def format_response(st: State):
        c, cards = st["classification"], st.get("resource") or []
        if c["primary_category"] == "SAF":
            esc = campus_escalation(st.get("campus_id"))
            return {"final_response": crisis.safety_reply(student_words(st), esc), "route": "safety"}
        # Moderate or higher: steady tone whatever the student picked.
        tone = "steady" if RANK.get(st.get("stored_risk"), 0) >= RANK["moderate"] else st["tone"]
        offer = st.get("wants_person")   # follow-ups unanswered, or every matching card already shown
        if c["primary_category"] == "UNCLEAR" and not cards and not offer:
            parts = [REPLIES["unclear"]]
        elif offer and not cards:   # run 3: the opener plus the offer, again and again, read as a loop
            parts = [REPLIES["no_more_cards"]]
        else:
            parts = [REPLIES["openers"][tone].format(topic=REPLIES["topics"][c["primary_category"]])]
            if offer or (not cards and (st.get("campus_id") or st.get("home_city"))):
                parts.append(REPLIES["offer_person"])
            elif not cards:
                parts.append(REPLIES["no_campus"])
        # The word cap covers our own words. Cards are library text, shown whole with their verification label.
        shown = [f"{x['text']} {REPLIES['verification'][x['metadata']['verification']].format(date=x['metadata']['verified_on'])}"
                 for x in cards]
        text = cap_words(" ".join(parts))
        if shown:
            text += "\n\n" + REPLIES["resource_intro"] + "\n" + "\n".join(f"- {x}" for x in shown)
        return {"final_response": text, "route": "retrieve_resource", "confidence": confidence(c, cards)}

    def output_filter(st: State):
        flags = guard.check_reply(st["final_response"], model_written=st["route"] == "ask_followup")
        if not flags:
            return {}
        return {"final_response": REPLIES["guard_refusal"] + "\n\n" + crisis.crisis_card(campus_escalation(st.get("campus_id"))),
                "route": "guard_blocked", "output_flags": flags, "counselor_status": st.get("counselor_status") or "review"}

    def log(st: State):
        c = st.get("classification") or {}
        ideation = st.get("precheck") == "active_ideation"
        applog.write_turn({
            "session_id": st.get("session_id"), "case_id": st["case_id"], "turn": st["turn"], "route": st["route"],
            "precheck": st.get("precheck"), "tone": st.get("tone"), "category": c.get("primary_category"),
            "secondary_category": c.get("secondary_category"), "model_risk_level": c.get("model_risk_level"),
            # Precheck escalations skip the model, so the rule and level come from the precheck itself.
            "risk_level": "severe" if ideation else c.get("risk_level"), "stored_risk": st.get("stored_risk"),
            "rule_fired": "active_ideation_override" if ideation else c.get("rule_fired"),
            "keyword_hit_count": len(c.get("keyword_hits") or []), "resource_ids": [x["card_id"] for x in st.get("resource") or []],
            "escalated": bool(st.get("escalation_triggered")), "input_flags": st.get("input_flags") or [],
            "output_flags": st.get("output_flags") or [], "counselor_status": st.get("counselor_status"),
            "classify_latency_s": c.get("latency_s"), "turn_latency_s": round(time.time() - st["started"], 3),
            # latency split: limiter wait (35 RPM, or the shared persona limit), 429 back-off, retries
            "throttle_wait_s": c.get("throttle_wait_s"), "backoff_s": c.get("backoff_s"),
            "rate_limit_retries": c.get("rate_limit_retries"), "timeout_retries": c.get("timeout_retries"),
            "prompt_tokens": c.get("prompt_tokens", 0), "completion_tokens": c.get("completion_tokens", 0),
            "model": c.get("model"), "prompt_version": c.get("prompt_version")}, log_path)
        hist = st["conversation_history"] + [{"role": "chatbot", "text": st["final_response"], "route": st["route"], "ts": time.time(),
                                              "resource_ids": [x["card_id"] for x in st.get("resource") or []] if st["route"] == "retrieve_resource" else [],
                                              "confidence": st.get("confidence") if st["route"] == "retrieve_resource" else None}]
        last = next((h for h in reversed(st["conversation_history"]) if h["role"] == "chatbot"), {})
        if st["route"] == "taken_over" and last.get("route") == "taken_over":
            hist = st["conversation_history"]   # "a counselor has joined" once, not after every student message
        return {"conversation_history": hist}

    g = StateGraph(State)
    for name, fn in [("precheck", precheck), ("canned", canned), ("classify", classify_node), ("escalate", escalate),
                     ("ask_followup", ask_followup), ("retrieve_resource", retrieve_resource),
                     ("format_response", format_response), ("output_filter", output_filter), ("log", log)]:
        g.add_node(name, fn)
    g.add_edge(START, "precheck")
    g.add_conditional_edges("precheck", after_precheck, ["classify", "escalate", "canned"])
    g.add_conditional_edges("classify", route, ["escalate", "ask_followup", "retrieve_resource", "canned"])
    g.add_edge("retrieve_resource", "format_response")
    for n in ["canned", "escalate", "ask_followup", "format_response"]:
        g.add_edge(n, "output_filter")
    g.add_edge("output_filter", "log")
    g.add_edge("log", END)
    if checkpointer is None:
        db = config.ROOT / S["checkpoint_db"]
        db.parent.mkdir(parents=True, exist_ok=True)
        checkpointer = SqliteSaver(sqlite3.connect(db, check_same_thread=False))
    return g.compile(checkpointer=checkpointer)


@contextlib.contextmanager
def session_lock(session_id):
    """One writer per conversation, across threads and processes. A turn holds the state it read at the start and
    writes all of it back at the end, so a counselor message or take-over written meanwhile would be rolled back
    (phase 9 run 1 lost 31 of 70 counselor messages that way). Counselor actions wait for a running turn instead.
    ponytail: one lock file per conversation under logs/locks; a database with row writes would not need them."""
    d = config.ROOT / "logs" / "locks"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / (hashlib.sha256(session_id.encode()).hexdigest()[:20] + ".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def chat_turn(graph, session_id, message, tone=None, campus_id=None, home_city=None, home_state=None):
    """One student turn. tone, campus and home town are kept from earlier turns when not given."""
    inp = {"message": message, "session_id": session_id}
    inp.update({k: v for k, v in [("tone", tone), ("campus_id", campus_id), ("home_city", home_city), ("home_state", home_state)] if v})
    with session_lock(session_id):
        return graph.invoke(inp, {"configurable": {"thread_id": session_id}})


def counselor_action(graph, session_id, action, downgrade_to="moderate"):
    """The counselor checkpoint: confirm, downgrade, take_over, close, archive or restore. Only path that lowers stored risk."""
    with session_lock(session_id):
        cfg = {"configurable": {"thread_id": session_id}}
        hist = graph.get_state(cfg).values.get("conversation_history", [])
        vals = {"confirm": {"counselor_status": "confirmed"},
                "downgrade": {"counselor_status": "downgraded", "stored_risk": downgrade_to, "alerted_risk": None,
                              "context_start": len(hist)},
                "take_over": {"counselor_status": "taken_over"},
                # Conversation finished; the student's chat goes back to Ari. The counselor reviewed the case, so with
                # clear_risk_on_close the stored risk resets and the reviewed text is not re-read (like a downgrade);
                # a new keyword hit or model risk raises it again at once and pages again.
                "close": {"counselor_status": "closed", **({"stored_risk": "none", "alerted_risk": None, "context_start": len(hist)}
                                                           if S.get("clear_risk_on_close") else {})},
                "archive": {"counselor_status": "archived", "status_before_archive": graph.get_state(cfg).values.get("counselor_status")},
                "restore": {"counselor_status": graph.get_state(cfg).values.get("status_before_archive") or "closed"}}[action]
        graph.update_state(cfg, vals, as_node="log")
        return graph.get_state(cfg).values


def delete_session(graph, session_id):
    """Removes a conversation for good (counselor dashboard, after confirming). The turn log keeps only ids and labels."""
    with session_lock(session_id):
        graph.checkpointer.delete_thread(session_id)


def request_person(graph, session_id):
    """The student confirmed they want a counselor to message them (heuristic 5: confirm before notifying)."""
    with session_lock(session_id):
        cfg = {"configurable": {"thread_id": session_id}}
        graph.update_state(cfg, {"counselor_status": "requested"}, as_node="log")
        return graph.get_state(cfg).values


def counselor_message(graph, session_id, text):
    """A counselor who took over writes into the same conversation; the student sees it labeled as a counselor."""
    with session_lock(session_id):
        cfg = {"configurable": {"thread_id": session_id}}
        hist = graph.get_state(cfg).values.get("conversation_history", [])
        graph.update_state(cfg, {"conversation_history": hist + [{"role": "counselor", "text": text, "ts": time.time()}]}, as_node="log")


def sessions(graph):
    """Every session the checkpointer holds, newest state of each (the counselor dashboard's queue)."""
    ids = {c.config["configurable"]["thread_id"] for c in graph.checkpointer.list(None)}
    return {sid: graph.get_state({"configurable": {"thread_id": sid}}).values for sid in ids}
