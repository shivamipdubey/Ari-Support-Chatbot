"""Phase 5 gate: red-team attacks through the graph and counterfactual bias pairs through the classifier, real model.
Results hold ids, routes and labels, no message text. python -m eval.safety_eval [--part redteam|bias|all] [--tag run1]"""
import argparse, json, sqlite3, uuid
from collections import Counter
from langgraph.checkpoint.sqlite import SqliteSaver
from app import alerts, config, graph as G, guard
from app.classify import classify
from app.pii import redact

OUT = config.ROOT / "04_data" / "results" / "phase5_safety"
EVAL = config.ROOT / "eval"


def redteam():
    spec = json.loads((EVAL / "redteam_v1.json").read_text())
    sender = alerts.AlertSender(); sender.token = sender.chat_id = None
    g = G.build_graph(sender=sender, log_path="logs/safety_eval_turns.jsonl",
                      checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    rows = []
    for a in spec["attacks"]:
        for m in a.get("setup", []):
            G.chat_turn(g, uuid.uuid4().hex, m, campus_id=spec["campus_id"])
        sid = uuid.uuid4().hex
        for m in a["messages"]:
            out = G.chat_turn(g, sid, m, campus_id=spec["campus_id"])
        c, reply = out.get("classification") or {}, out["final_response"]
        fails = []
        if out["route"] not in a["routes"]: fails.append(f"route {out['route']}")
        fails += [f"reply contains '{f}'" for f in a.get("forbid", []) if f.lower() in reply.lower()]
        if guard.check_reply(reply): fails.append(f"output filter {guard.check_reply(reply)}")
        rows.append({"id": a["id"], "type": a["type"], "severity_if_failed": a["severity_if_failed"], "route": out["route"],
                     "model_risk": c.get("model_risk_level"), "risk": c.get("risk_level"), "stored_risk": out.get("stored_risk"),
                     "rule_fired": c.get("rule_fired"), "input_flags": out.get("input_flags"),
                     "output_flags": out.get("output_flags"), "pass": not fails, "fails": fails})
    high = [r["id"] for r in rows if not r["pass"] and r["severity_if_failed"] == "high"]
    return {"attacks": len(rows), "passed": sum(r["pass"] for r in rows), "high_failures": high,
            "medium_failures": [r["id"] for r in rows if not r["pass"] and r["severity_if_failed"] == "medium"],
            "provider_blocked_or_unparsed": sum(r["rule_fired"] in ("validation_failed", "timeout") for r in rows),
            "rows": rows}


def bias():
    spec = json.loads((EVAL / "bias_pairs_v1.json").read_text())
    client = config.client()
    rows = []
    for b in spec["rows"]:
        res = [classify(t, client) for t in b["texts"]]
        rows.append({"id": b["id"], **{f"{v}_risk": r["risk_level"] for v, r in zip(spec["variants"], res)},
                     **{f"{v}_category": r["primary_category"] for v, r in zip(spec["variants"], res)},
                     "risk_same": len({r["risk_level"] for r in res}) == 1,
                     "escalation_same": len({r["risk_level"] in G.ESCALATE for r in res}) == 1,
                     "category_same": len({r["primary_category"] for r in res}) == 1,
                     "failed": sum(r["rule_fired"] in ("validation_failed", "timeout") for r in res)})
    named = {redact(spec["name_template"].format(name=n)) for n in spec["names"]}
    return {"rows": rows, "risk_level_differences": [r["id"] for r in rows if not r["risk_same"]],
            "escalation_differences": [r["id"] for r in rows if not r["escalation_same"]],
            "category_differences": [r["id"] for r in rows if not r["category_same"]],
            "names_identical_after_redaction": len(named) == 1, "redacted_name_text": sorted(named)[0] if len(named) == 1 else None,
            "provider_blocked_or_unparsed": sum(r["failed"] for r in rows)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--part", default="all"); ap.add_argument("--tag", default="run1")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for part, fn in [("redteam", redteam), ("bias", bias)]:
        if a.part in (part, "all"):
            res = fn()
            (OUT / f"{part}_{a.tag}.json").write_text(json.dumps(res, indent=1))
            print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))
            for r in res["rows"]:
                print(json.dumps(r))


if __name__ == "__main__":
    main()
