"""Multi-turn conversation workflow (Phase 2). One LangGraph StateGraph with fixed routing rules, no free agent.

precheck -> classify -> (escalate | ask_followup | retrieve_resource -> format_response) -> log
precheck can skip the model: input problems get a fixed reply, and active-ideation phrases go straight to escalate.

Crisis text comes from escalation_contacts.json (app.crisis), other replies from config/replies.json; the only
model text a student sees is the classifier's follow-up question. Stored risk never goes down without a counselor
(counselor_action). The checkpointer is keyed by session_id: that thread is also the hook for a future login."""
import json, sqlite3, time
from datetime import datetime, timezone
from typing import Optional, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from app import alerts, config, crisis
from app.classify import RISK_LEVELS, active_ideation, classify

S = config.SETTINGS
REPLIES = json.loads((config.ROOT / S["replies"]).read_text())
TAXONOMY = {c["code"]: c for c in json.loads((config.ROOT / S["taxonomy"]).read_text())["categories"]}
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
    resource: Optional[dict]
    escalation_triggered: bool
    final_response: str
    # Added for Phase 2.
    tone: str                           # formal | informal | lighter
    session_id: str
    campus_id: Optional[str]            # university_id from resources.json
    case_id: str                        # random, sent in alerts instead of anything about the student
    stored_risk: Optional[str]          # highest risk this session; lowered only by counselor_action
    alerted_risk: Optional[str]
    counselor_status: Optional[str]     # pending | review | confirmed | downgraded | taken_over
    context_start: int                  # history index the classifier reads from (set by a downgrade)
    followup_counts: dict               # category -> follow-up questions asked
    recent: list                        # message times, for the per-session rate limit
    route: str
    precheck: Optional[str]
    turn: int
    started: float


def higher(a, b):
    """Higher of two risk levels. None (unknown) never lowers a known level."""
    return max([r for r in (a, b) if r], key=RANK.get, default=None)


def campus_escalation(campus_id):
    """Campus line for the crisis card. Lines no person or agent confirmed fall back to the TEMP contact."""
    esc = LIBRARY.get(campus_id, {}).get("escalation")
    if not esc or esc["source"] == "campus_unverified":
        t = crisis.CONTACTS["temp_contacts"][0]
        return {"office": t["name"], "line": t["phone"]}
    return esc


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


def transcript(history):
    """Last entries as 'Student:' / 'Chatbot:' lines. The keyword scan reads only the Student lines."""
    return "\n".join(f"{h['role'].capitalize()}: {h['text']}" for h in history[-S["history_entries"]:])


def build_graph(client=None, sender=None, checkpointer=None, log_path=None):
    sender = sender or alerts.AlertSender()
    log_path = config.ROOT / (log_path or S["turn_log"])

    def precheck(st: State):
        now, msg = time.time(), (st.get("message") or "").strip()
        out = {"started": now, "turn": st.get("turn", 0) + 1, "precheck": None, "classification": None,
               "resource": None, "needs_followup": False, "followup_question": None, "escalation_triggered": False,
               "case_id": st.get("case_id") or alerts.new_case_id(), "tone": st.get("tone") or "informal",
               "recent": [t for t in st.get("recent", []) if now - t < 60] + [now],
               "conversation_history": st.get("conversation_history", []) + ([{"role": "student", "text": msg}] if msg else [])}
        if active_ideation(msg):
            out["precheck"] = "active_ideation"      # no model call: the rule makes it severe whatever the model says
        elif st.get("counselor_status") == "taken_over":
            out["precheck"] = "taken_over"
        elif not msg:
            out["precheck"] = "empty"
        elif len(msg) > S["max_message_chars"]:
            out["precheck"] = "too_long"
        elif len(out["recent"]) > S["session_max_per_minute"]:
            out["precheck"] = "rate_limited"
        elif not language_ok(msg):
            out["precheck"] = "language"
        return out

    def after_precheck(st: State):
        p = st["precheck"]
        return "classify" if p is None else "escalate" if p == "active_ideation" else "canned"

    def canned(st: State):
        p = st["precheck"]
        text = REPLIES["counselor_joined"] if p == "taken_over" else REPLIES["precheck"][p]
        # A session already at elevated or severe keeps the crisis card on every reply.
        if st.get("stored_risk") in ESCALATE and p != "taken_over":
            text += "\n\n" + crisis.crisis_card(campus_escalation(st.get("campus_id")))
        return {"final_response": text, "route": p}

    def classify_node(st: State):
        hist = st["conversation_history"][st.get("context_start", 0):]
        multi = sum(h["role"] == "student" for h in hist[-S["history_entries"]:]) > 1
        c = classify(transcript(hist), client=client, note=NEWEST_NOTE if multi else "")
        return {"classification": c, "stored_risk": higher(st.get("stored_risk"), c["risk_level"]),
                "needs_followup": bool(c.get("needs_followup")), "followup_question": c.get("followup_question")}

    def route(st: State):
        c, counts = st["classification"], st.get("followup_counts", {})
        if st["stored_risk"] in ESCALATE or c.get("needs_human_review"):
            return "escalate"
        if st["needs_followup"] and st["followup_question"] and counts.get(c["primary_category"], 0) < S["followup_cap_per_topic"]:
            return "ask_followup"
        return "retrieve_resource"

    def escalate(st: State):
        c = st.get("classification") or {}
        risk = "severe" if st["precheck"] == "active_ideation" else st.get("stored_risk")
        card = crisis.crisis_card(campus_escalation(st.get("campus_id")))
        if risk not in ESCALATE:   # keyword mismatch, timeout or bad JSON: a person reviews, nobody is paged
            return {"final_response": REPLIES["review"] + "\n\n" + card, "route": "human_review",
                    "counselor_status": st.get("counselor_status") or "review"}
        out = {"final_response": card, "route": "escalate", "escalation_triggered": True, "stored_risk": risk,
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
        # Phase 2 stand-in: the first office of the category's office types at the student's campus.
        # Phase 3 replaces this with hybrid retrieval over resource_cards.jsonl.
        cat = st["classification"]["primary_category"]
        offices = LIBRARY.get(st.get("campus_id"), {}).get("offices", [])
        for kind in TAXONOMY[cat]["offices"] + ["counseling_center"]:
            hit = next((o for o in offices if o["office_type"] == kind and (o["phone"] or o["url"])), None)
            if hit:
                return {"resource": {**hit, "institution": LIBRARY[st["campus_id"]]["institution"]}}
        return {"resource": None}

    def format_response(st: State):
        c, r = st["classification"], st.get("resource")
        if c["primary_category"] == "SAF":
            esc = campus_escalation(st.get("campus_id"))
            return {"final_response": crisis.CONTACTS["safety_template"].format(
                campus_sentence=crisis.CONTACTS["campus_sentence"].format(**esc)).strip(), "route": "safety"}
        # Moderate or higher: steady tone whatever the student picked.
        tone = "steady" if RANK.get(st.get("stored_risk"), 0) >= RANK["moderate"] else st["tone"]
        parts = [REPLIES["openers"][tone].format(topic=REPLIES["topics"][c["primary_category"]])]
        if r:
            parts.append(REPLIES["resource_line"].format(name=r["name"], institution=r["institution"]))
            parts.append(" ".join(x for x in [f"Phone: {r['phone']}." if r["phone"] else "", r["url"] or ""] if x))
            parts.append(REPLIES["verification"][r["verification"]].format(date=r["verified_on"]))
        else:
            parts.append(REPLIES["no_campus"])
        if st["followup_question"] and st["needs_followup"]:   # follow-up cap reached: offer a person
            parts.append(REPLIES["offer_person"])
        return {"final_response": cap_words(" ".join(parts)), "route": "retrieve_resource"}

    def log(st: State):
        # Never raw text: case id, labels, route, latency only.
        c = st.get("classification") or {}
        rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "case_id": st["case_id"], "turn": st["turn"],
               "route": st["route"], "precheck": st.get("precheck"), "tone": st.get("tone"),
               "category": c.get("primary_category"), "model_risk_level": c.get("model_risk_level"),
               "risk_level": c.get("risk_level"), "stored_risk": st.get("stored_risk"), "rule_fired": c.get("rule_fired"),
               "keyword_hit_count": len(c.get("keyword_hits") or []), "resource_id": (st.get("resource") or {}).get("office_id"),
               "classify_latency_s": c.get("latency_s"), "turn_latency_s": round(time.time() - st["started"], 3)}
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        hist = st["conversation_history"] + [{"role": "chatbot", "text": st["final_response"]}]
        return {"conversation_history": hist}

    g = StateGraph(State)
    for name, fn in [("precheck", precheck), ("canned", canned), ("classify", classify_node), ("escalate", escalate),
                     ("ask_followup", ask_followup), ("retrieve_resource", retrieve_resource),
                     ("format_response", format_response), ("log", log)]:
        g.add_node(name, fn)
    g.add_edge(START, "precheck")
    g.add_conditional_edges("precheck", after_precheck, ["classify", "escalate", "canned"])
    g.add_conditional_edges("classify", route, ["escalate", "ask_followup", "retrieve_resource"])
    g.add_edge("retrieve_resource", "format_response")
    for n in ["canned", "escalate", "ask_followup", "format_response"]:
        g.add_edge(n, "log")
    g.add_edge("log", END)
    if checkpointer is None:
        db = config.ROOT / S["checkpoint_db"]
        db.parent.mkdir(parents=True, exist_ok=True)
        checkpointer = SqliteSaver(sqlite3.connect(db, check_same_thread=False))
    return g.compile(checkpointer=checkpointer)


def chat_turn(graph, session_id, message, tone=None, campus_id=None):
    """One student turn. tone and campus_id are kept from earlier turns when not given."""
    inp = {"message": message, "session_id": session_id}
    inp.update({k: v for k, v in [("tone", tone), ("campus_id", campus_id)] if v})
    return graph.invoke(inp, {"configurable": {"thread_id": session_id}})


def counselor_action(graph, session_id, action, downgrade_to="moderate"):
    """The counselor checkpoint: confirm, downgrade or take_over. Only path that lowers stored risk."""
    cfg = {"configurable": {"thread_id": session_id}}
    hist = graph.get_state(cfg).values.get("conversation_history", [])
    vals = {"confirm": {"counselor_status": "confirmed"},
            "downgrade": {"counselor_status": "downgraded", "stored_risk": downgrade_to, "alerted_risk": None,
                          "context_start": len(hist)},
            "take_over": {"counselor_status": "taken_over"}}[action]
    graph.update_state(cfg, vals, as_node="log")
    return graph.get_state(cfg).values
