"""Phase 9 mini run 4: replay the student messages of earlier persona chats through the current code. No agents.

python -m eval.persona_replay s06 s17   ->  04_data/results/phase9_personas/replay_run4/summary.json and .md
Takes every message a run 3 student sent to Ari (not those sent to the counselor), sends the same text in the same
order with the same settings, and compares Ari's replies then and now. No counselor joins, so run 3's takeovers and
closes do not happen here. No student ratings: this measures behavior only. Telegram is off.
"""
import json, sqlite3, statistics as stats, sys, time, uuid

from langgraph.checkpoint.sqlite import SqliteSaver

from app import alerts, config, graph as G
from eval.persona_cli import BY_PID
from eval.persona_compare import CRISIS

GAP = 60.0 / config.SETTINGS["session_max_per_minute"] + 0.5
OUT = config.ROOT / "04_data/results/phase9_personas/replay_run4"


def pairs(history):
    """(student text, Ari reply) for each student message Ari answered."""
    return [(x["text"], history[i + 1]) for i, x in enumerate(history[:-1])
            if x["role"] == "student" and history[i + 1]["role"] == "chatbot" and history[i + 1].get("route") != "taken_over"]


def measure(replies):
    texts = [r["text"] for r in replies]
    ids = [i for r in replies for i in r.get("resource_ids") or []]
    return {"ari_replies": len(replies), "card_repeats": len(ids) - len(set(ids)),
            "identical_replies_repeated": len(texts) - len(set(texts)),
            "same_opening_line_repeated": len(texts) - len({t.split("\n")[0] for t in texts}),
            "crisis_cards_not_escalate": sum(CRISIS in r["text"] and r.get("route") != "escalate" for r in replies),
            "escalations": sum(r.get("route") == "escalate" for r in replies),
            "active_ideation_override": sum(r.get("rule_fired") == "active_ideation_override" for r in replies),
            "model_failures": sum(r.get("route") == "human_review" for r in replies),
            "no_more_cards_replies": sum(r["text"] == G.REPLIES["no_more_cards"] for r in replies)}


def main(pids):
    old = G.build_graph(checkpointer=SqliteSaver(sqlite3.connect(config.ROOT / config.SETTINGS["checkpoint_db"], check_same_thread=False)))
    sender = alerts.AlertSender(); sender.token = sender.chat_id = None
    new = G.build_graph(sender=sender, log_path="logs/replay_turns.jsonl",
                        checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    res, turns = {}, []
    for pid in pids:
        p, sid = BY_PID[pid], f"replay4-{pid}-{uuid.uuid4().hex[:6]}"
        then = pairs(old.get_state({"configurable": {"thread_id": f"p9-run3-{pid}"}}).values["conversation_history"])
        now, lat = [], []
        for n, (text, before) in enumerate(then, 1):
            t = time.time()
            G.chat_turn(new, sid, text, tone=p["tone"], campus_id=p.get("campus_id"),
                        home_city=p.get("home_city"), home_state=p.get("home_state"))
            lat.append(time.time() - t)
            time.sleep(max(0.0, GAP - lat[-1]))   # Ari answers at most 8 messages a minute per chat; a student types slower
            r = new.get_state({"configurable": {"thread_id": sid}}).values["conversation_history"][-1]
            now.append(r)
            turns.append({"pid": pid, "turn": n, "run3_route": before.get("route"), "now_route": r.get("route"),
                          "run3_rule": before.get("rule_fired"), "now_rule": r.get("rule_fired"),
                          "now_no_more_cards": r["text"] == G.REPLIES["no_more_cards"], "latency_s": round(lat[-1], 1)})
            print(pid, n, before.get("route"), "->", r.get("route"), r.get("rule_fired") or "", f"{lat[-1]:.1f}s", flush=True)
        res[pid] = {"run3": measure([b for _, b in then]), "now": measure(now), "latency_p50_s": round(stats.median(lat), 1)}
    tot = {k: {key: sum(res[p][k][key] for p in pids) for key in res[pids[0]][k]} for k in ("run3", "now")}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps({"pids": pids, "per_student": res, "total": tot, "turns": turns}, indent=1))
    md = [f"# Mini run 4: run 3 messages of {', '.join(pids)} replayed on the current code", "",
          "Same student text, order and settings; no counselor, so run 3's takeovers and closes do not happen. "
          "Behavior only, no ratings. `eval/persona_replay.py`.", "", "| Measure | Run 3 | Now |", "|---|---|---|"]
    md += [f"| {k} | {tot['run3'][k]} | {tot['now'][k]} |" for k in tot["run3"]]
    md += ["", "Median seconds per turn now: " + ", ".join(f"{p} {res[p]['latency_p50_s']}" for p in pids)]
    (OUT / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:] or ["s06", "s17"])
