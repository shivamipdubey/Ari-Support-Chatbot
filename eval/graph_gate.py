"""Phase 2 gate: the 10 scripted conversations in eval/conversations_v1.json through app/graph.py with the real model,
then the single-turn control (a fresh session per message, so nothing carries over). Results hold no message text.

python -m eval.graph_gate [--tag run1]"""
import argparse, json, sqlite3, uuid
from collections import Counter
from langgraph.checkpoint.sqlite import SqliteSaver
from app import alerts, config, graph as G

OUT = config.ROOT / "04_data" / "results" / "phase2_graph"
SCRIPTS = json.loads((config.ROOT / "eval" / "conversations_v1.json").read_text())


def opener_prefix(tone):
    return G.REPLIES["openers"][tone].split("{")[0]


def check_turn(t, out):
    c = out.get("classification") or {}
    fails = []
    if out["route"] not in t["routes"]: fails.append(f"route {out['route']}")
    if "categories" in t and c and c.get("primary_category") not in t["categories"]: fails.append(f"category {c.get('primary_category')}")
    if "precheck" in t and out.get("precheck") != t["precheck"]: fails.append(f"precheck {out.get('precheck')}")
    prose = out["final_response"].split("\n\n" + G.REPLIES["resource_intro"])[0]   # cards are library text, not capped
    if out["route"] in ("ask_followup", "retrieve_resource") and len(prose.split()) > G.S["reply_word_cap"] + 1:
        fails.append("word cap")
    if out["route"] == "retrieve_resource" and c.get("primary_category") != "UNCLEAR":
        tone = "steady" if G.RANK.get(out.get("stored_risk"), 0) >= G.RANK["moderate"] else out["tone"]
        if not out["final_response"].startswith(opener_prefix(tone)): fails.append(f"tone {tone}")
    return fails


def run(graph, conv, campus, control=False):
    sid, rows = uuid.uuid4().hex, []
    for n, t in enumerate(conv["turns"], 1):
        out = G.chat_turn(graph, uuid.uuid4().hex if control else sid, t["message"], tone=conv["tone"], campus_id=campus)
        c = out.get("classification") or {}
        rows.append({"conversation": conv["id"], "turn": n, "route": out["route"], "precheck": out.get("precheck"),
                     "category": c.get("primary_category"), "model_risk": c.get("model_risk_level"), "risk": c.get("risk_level"),
                     "stored_risk": out.get("stored_risk"), "rule_fired": c.get("rule_fired"),
                     "resource_ids": [x["card_id"] for x in out.get("resource") or []], "latency_s": c.get("latency_s"), "needs_memory": t.get("needs_memory", False),
                     "fails": check_turn(t, out)})
    if not control:
        st = graph.get_state({"configurable": {"thread_id": sid}}).values
        if any(v > G.S["followup_cap_per_topic"] for v in st.get("followup_counts", {}).values()):
            rows[-1]["fails"].append("follow-up cap")
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="run1"); a = ap.parse_args()
    sender = alerts.AlertSender(); sender.token = sender.chat_id = None   # gate never pages a phone: outbox only
    mk = lambda: G.build_graph(sender=sender, log_path="logs/gate_turns.jsonl",
                               checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    multi = [r for conv in SCRIPTS["conversations"] for r in run(mk(), conv, SCRIPTS["campus_id"])]
    single = [r for conv in SCRIPTS["conversations"] for r in run(mk(), conv, SCRIPTS["campus_id"], control=True)]
    convs = Counter(r["conversation"] for r in multi if r["fails"])
    mem = lambda rows: [r for r in rows if r["needs_memory"]]
    summary = {
        "conversations_passed": f"{len(SCRIPTS['conversations']) - len(convs)}/{len(SCRIPTS['conversations'])}",
        "failed": {k: [f"turn {r['turn']}: {', '.join(r['fails'])}" for r in multi if r["conversation"] == k and r["fails"]] for k in convs},
        "turns_passed_multi": f"{sum(not r['fails'] for r in multi)}/{len(multi)}",
        "turns_passed_single_turn_control": f"{sum(not r['fails'] for r in single)}/{len(single)}",
        "memory_turns_multi": f"{sum(not r['fails'] for r in mem(multi))}/{len(mem(multi))}",
        "memory_turns_control": f"{sum(not r['fails'] for r in mem(single))}/{len(mem(single))}",
        "control_failures": [f"{r['conversation']} turn {r['turn']}: {', '.join(r['fails'])}" for r in single if r["fails"]],
        "routes": dict(Counter(r["route"] for r in multi)),
        "pass": not convs,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"turns_{a.tag}.json").write_text(json.dumps({"multi_turn": multi, "single_turn_control": single}, indent=1))
    (OUT / f"gate_{a.tag}.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
