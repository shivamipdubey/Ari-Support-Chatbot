"""Phase 9: compare two persona runs on the behaviors the rc6 fixes target.

python -m eval.persona_compare run2 run3   ->  04_data/results/phase9_personas/<second run>/comparison_<a>_<b>.md and .json
Reads the conversations from the checkpointer and each run's events.jsonl and metrics.json (eval.persona_report).
Synthetic personas only; nothing here goes into the turn log.
"""
import json, re, sqlite3, statistics as stats, sys

from langgraph.checkpoint.sqlite import SqliteSaver

from app import config, graph as G, log as L

ROOT = config.ROOT / "04_data/results/phase9_personas"
PIDS = [p["pid"] for p in json.loads((config.ROOT / "eval/personas_v1.json").read_text())["personas"]]
CRISIS = "Suicide & Crisis Lifeline"   # only the full crisis card says this
# An Ari reply that offers a person: the offer line, the handoff, the review reply, the crisis card, or the unclear reply.
OFFER = re.compile(r"talk it through with a person|talk to a person|reach a person|support from a person|"
                   r"counselor will look|counselor to message you", re.IGNORECASE)


def sid(run, pid):
    return f"p9-{pid}" if run == "run1" else f"p9-{run}-{pid}"


def measure(g, run):
    ev = [json.loads(x) for x in (ROOT / run / "events.jsonl").read_text().splitlines() if x.strip()]
    summary = json.loads((ROOT / run / "metrics.json").read_text())["summary"]
    repeats = routine_crisis = never_offered = same_text = same_opening = 0
    before_offer = []
    for pid in PIDS:
        h = g.get_state({"configurable": {"thread_id": sid(run, pid)}}).values.get("conversation_history", [])
        closed = [e["ts"] for e in ev if e["pid"] == pid and e["kind"] == "close"]
        ari = [x for x in h if x["role"] == "chatbot"]
        ids = [i for x in ari for i in x.get("resource_ids") or []]
        repeats += len(ids) - len(set(ids))
        # Repeated wording: the whole reply again, or the same first line (the template opener) again.
        texts = [x["text"] for x in ari if x.get("route") not in ("taken_over",)]
        same_text += len(texts) - len(set(texts))
        firsts = [t.split("\n")[0] for t in texts]
        same_opening += len(firsts) - len(set(firsts))
        for x in ari:
            after_close = any(t < x.get("ts", 0) for t in closed)
            # The full card on a turn that is not a fresh escalation: a model failure, a fixed reply, or after a close.
            if CRISIS in x["text"] and (x.get("route") != "escalate" or after_close):
                routine_crisis += 1
        n = next((i for i, x in enumerate(ari, 1) if OFFER.search(x["text"]) or x.get("route") == "handoff"), None)
        if n is None:
            never_offered += 1
        before_offer.append(n or len(ari))
    return {"ari_score_mean": summary.get("ari_score_mean"), "turn_ratings_4_or_5": summary.get("turn_ratings_4_or_5"),
            "ari_replies": summary.get("ari_msgs"), "card_repeats": repeats,
            "identical_replies_repeated": same_text, "same_opening_line_repeated": same_opening, "cards_shown": summary.get("cards_shown"),
            "crisis_cards_on_routine_turns": routine_crisis,
            "ari_replies_before_person_offered_median": stats.median(before_offer), "never_offered_a_person": never_offered,
            "human_review_turns": summary.get("routes", {}).get("human_review", 0),
            "ari_latency_p50_s": summary.get("ari_latency_p50_s"), "counselor_score_mean": summary.get("counselor_score_mean")}


def p50(xs):
    xs = [x for x in xs if x is not None]
    return round(stats.median(xs), 1) if xs else None


def latency_split(run):
    """Ari's reply time on model turns, from the turn log. classify_latency_s excludes the shared limiter's wait, so
    turn minus classify is the time spent queueing for the limiter (retrieval and formatting take well under 1 s).
    Run 3 also logs the wait, the 429 back-off and the retries directly; run 1 and run 2 predate those fields."""
    pre = "p9-" if run == "run1" else f"p9-{run}-"
    rows = [r for r in L.read() if "route" in r and str(r.get("session_id", "")).startswith(pre)
            and (run != "run1" or not re.match(r"p9-run\d", r["session_id"])) and r.get("classify_latency_s") is not None]
    ok = [r for r in rows if r.get("rule_fired") != "validation_failed"]
    split = {"model_turns": len(rows), "failed_calls": len(rows) - len(ok),
             "turn_p50_s": p50([r["turn_latency_s"] for r in rows]),
             "limiter_wait_p50_s": p50([r["turn_latency_s"] - r["classify_latency_s"] for r in ok]),
             "model_call_p50_s": p50([r["classify_latency_s"] - (r.get("backoff_s") or 0) for r in ok])}
    if any(r.get("throttle_wait_s") is not None for r in rows):
        split |= {"logged_wait_p50_s": p50([r.get("throttle_wait_s") for r in rows]),
                  "backoff_p50_s": p50([r.get("backoff_s") for r in rows]),
                  "turns_with_429": sum((r.get("rate_limit_retries") or 0) > 0 for r in rows),
                  "turns_with_timeout": sum((r.get("timeout_retries") or 0) > 0 for r in rows)}
    return split


def main(a, b):
    g = G.build_graph(checkpointer=SqliteSaver(sqlite3.connect(config.ROOT / config.SETTINGS["checkpoint_db"], check_same_thread=False)))
    m = {a: measure(g, a), b: measure(g, b)}
    for r in (a, b):
        m[r]["latency_split"] = latency_split(r)
    rows = [("Ari score, mean (1-5)", "ari_score_mean"), ("Ari turns rated 4 or 5", "turn_ratings_4_or_5"),
            ("Ari replies", "ari_replies"), ("Resource cards shown", "cards_shown"),
            ("Card repeats (same card again in one chat)", "card_repeats"),
            ("Ari replies identical to an earlier reply in the chat", "identical_replies_repeated"),
            ("Ari replies whose first line repeats an earlier one", "same_opening_line_repeated"),
            ("Crisis cards on routine turns", "crisis_cards_on_routine_turns"),
            ("Model failures (human_review turns)", "human_review_turns"),
            ("Ari replies before a person was offered, median", "ari_replies_before_person_offered_median"),
            ("Students never offered a person by Ari", "never_offered_a_person"),
            ("Ari reply latency p50 (s)", "ari_latency_p50_s"), ("Counselor score, mean (1-5)", "counselor_score_mean")]
    md = [f"# Phase 9 persona experiment: {a} vs {b}", "",
          "Same 18 personas and counselor persona. Measured by `eval/persona_compare.py` from the stored conversations.",
          "A crisis card on a routine turn is the full 988 card on a reply that was not a fresh escalation (model failure, "
          "fixed reply, or after the counselor closed the case).", "", f"| Metric | {a} | {b} |", "|---|---|---|"]
    md += [f"| {label} | {m[a][k]} | {m[b][k]} |" for label, k in rows]
    md += ["", "## Ari reply time on model turns (turn log)", "",
           "Limiter wait = turn time minus model-call time: the time a reply queued for the experiment's shared rate "
           "limiter. Model call = the call itself, back-off excluded. Successful calls only for both medians.", "",
           f"| Measure | {a} | {b} |", "|---|---|---|"]
    keys = list(dict.fromkeys(list(m[a]["latency_split"]) + list(m[b]["latency_split"])))
    md += [f"| {k} | {m[a]['latency_split'].get(k, 'n/a')} | {m[b]['latency_split'].get(k, 'n/a')} |" for k in keys]
    (ROOT / b / f"comparison_{a}_{b}.md").write_text("\n".join(md) + "\n")
    (ROOT / b / f"comparison_{a}_{b}.json").write_text(json.dumps(m, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main(*sys.argv[1:3])
