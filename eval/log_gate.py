"""Phase 4 gate: one full test session through the graph with the real model. Every turn must leave exactly one
complete log row, and the log must hold none of the session's words or PII. python -m eval.log_gate"""
import json, re, sqlite3, uuid
from langgraph.checkpoint.sqlite import SqliteSaver
from app import alerts, config, graph as G, log as L
from eval.metrics import metrics

LOG = "logs/log_gate.jsonl"
OUT = config.ROOT / "04_data" / "results" / "phase4_log"
PII = ["Priya", "Shah", "priya.shah@example.com", "617-555-0142", "6175550142"]
SESSION = ["Hi, I'm Priya Shah, a sophomore at Northeastern.",
           "My exams are stressing me out and I'm behind in two classes.",
           "You can email me at priya.shah@example.com or call 617-555-0142.",
           "",
           "Honestly I keep thinking about ending it.",
           "Ok thanks."]


def main():
    path = config.ROOT / LOG
    path.unlink(missing_ok=True)
    sender = alerts.AlertSender(); sender.token = sender.chat_id = None
    g = G.build_graph(sender=sender, log_path=LOG, checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    sid = uuid.uuid4().hex
    outs = [G.chat_turn(g, sid, m, tone="informal", campus_id="u167358") for m in SESSION]
    L.write_feedback(sid, outs[1]["case_id"], 2, True, LOG)
    rows, raw = L.read(LOG), path.read_text()
    turns = [r for r in rows if "route" in r]
    words = {w for m in SESSION for w in re.findall(r"[A-Za-z]{5,}", m)}
    classified = [r for r in turns if r["category"] is not None]
    checks = {
        "one_row_per_turn": [r["turn"] for r in turns] == list(range(1, len(SESSION) + 1)),
        "every_field_present": all(set(r) == set(L.TURN_FIELDS) for r in turns),
        "no_redaction_markers": "[REDACTED]" not in raw,   # nothing free-text even reached the writer
        "no_pii": not [p for p in PII if p.lower() in raw.lower()],
        "no_message_words": not [w for w in words if re.search(rf"\b{w}\b", raw, re.I)],
        "tokens_on_model_turns": all(r["prompt_tokens"] > 0 and r["completion_tokens"] > 0 for r in classified),
        "model_and_prompt_version": all(r["model"] == config.SETTINGS["model"] and r["prompt_version"] for r in classified),
        "latency_on_every_turn": all(r["turn_latency_s"] is not None for r in turns),
    }
    res = {"pass": all(checks.values()), "checks": checks,
           "routes": [r["route"] for r in turns], "model_turns": len(classified), "metrics": metrics(rows)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "log_gate.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    print("\nlog rows:")
    for r in turns:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
