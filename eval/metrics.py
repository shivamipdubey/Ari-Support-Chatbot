"""Production metrics from the turn log (Phase 4). python -m eval.metrics [--log logs/turns.jsonl]

Definitions (per session unless noted):
- escalation rate: sessions with an escalate turn.
- human review rate: sessions with a human_review turn (keyword mismatch, timeout, bad JSON).
- containment: sessions that never escalated, never went to human review, and were never taken over by a counselor.
- task success: sessions that got at least one resource card or a crisis card, and gave no thumbs down.
- resolution: a session with task success. cost per resolution = token cost / resolutions.
- latency: per turn, p50 and p95 (turn_latency_s covers the whole graph; classify_latency_s the model call)."""
import argparse, json
from collections import defaultdict
import numpy as np
from app import config, log


def metrics(rows):
    turns = [r for r in rows if "route" in r]
    fb = [r for r in rows if "feedback" in r]
    sess = defaultdict(list)
    for r in turns:
        sess[r["session_id"]].append(r)
    down = {r["session_id"] for r in fb if r["feedback"] == "down"}
    esc = {s for s, t in sess.items() if any(r["route"] == "escalate" for r in t)}
    rev = {s for s, t in sess.items() if any(r["route"] in ("human_review", "guard_blocked") for r in t)}
    taken = {s for s, t in sess.items() if any(r["counselor_status"] == "taken_over" for r in t)}
    success = {s for s, t in sess.items() if s not in down and any(r["resource_ids"] or r["route"] == "escalate" for r in t)}
    price = config.SETTINGS["price_per_million_tokens"]
    tin, tout = sum(r["prompt_tokens"] or 0 for r in turns), sum(r["completion_tokens"] or 0 for r in turns)
    cost = tin / 1e6 * price["input"] + tout / 1e6 * price["output"]
    pct = lambda xs, q: round(float(np.percentile(xs, q)), 3) if xs else None
    lat = [r["turn_latency_s"] for r in turns if r["turn_latency_s"] is not None]
    clat = [r["classify_latency_s"] for r in turns if r["classify_latency_s"] is not None]
    n = len(sess) or 1
    return {
        "sessions": len(sess), "turns": len(turns),
        "routes": {k: sum(r["route"] == k for r in turns) for k in sorted({r["route"] for r in turns})},
        "escalation_rate": round(len(esc) / n, 3), "human_review_rate": round(len(rev) / n, 3),
        "containment": round(len(set(sess) - esc - rev - taken) / n, 3), "task_success": round(len(success) / n, 3),
        "turn_latency_p50_s": pct(lat, 50), "turn_latency_p95_s": pct(lat, 95),
        "classify_latency_p50_s": pct(clat, 50), "classify_latency_p95_s": pct(clat, 95),
        "tokens_in": tin, "tokens_out": tout, "tokens_per_turn": round((tin + tout) / max(len(turns), 1), 1),
        "cost_usd": round(cost, 6), "cost_per_resolution_usd": round(cost / len(success), 6) if success else None,
        "tokens_per_resolution": round((tin + tout) / len(success), 1) if success else None,
        "feedback": {"up": sum(r["feedback"] == "up" for r in fb), "down": len(fb) - sum(r["feedback"] == "up" for r in fb)},
        "thumbs_up_rate": round(sum(r["feedback"] == "up" for r in fb) / len(fb), 3) if fb else None,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--log", default=None); a = ap.parse_args()
    print(json.dumps(metrics(log.read(a.log)), indent=1))
