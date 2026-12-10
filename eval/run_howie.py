"""Classify Howie's 1,000 conversations with app/classify.py and write scorer_v2.py answers. Resumable: rows already in
the results file are skipped. No transcript text is written. Usage: python -m eval.run_howie [--workers 3]"""
import argparse, csv, json
from concurrent.futures import ThreadPoolExecutor
from app import classify as C, config

COLS = ["student_id", "contact_datetime", "label", "severety", "primary_category", "howie_category", "risk_level",
        "model_risk_level", "severity_score", "rule_fired", "active_ideation_hits", "keyword_hits", "needs_escalation",
        "needs_human_review", "attempts", "latency_s"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conversations", default="04_data/conversations/student_conversations.json")
    ap.add_argument("--out", default="04_data/results/phase1_howie/answers.csv")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    convs = json.load(open(config.ROOT / a.conversations))
    out = config.ROOT / a.out; out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["student_id"], r["contact_datetime"]) for r in csv.DictReader(open(out))} if out.exists() else set()
    todo = [c for c in convs if (str(c["student_id"]), c["event_time"]) not in done]
    print(f"{len(done)} done, {len(todo)} to go", flush=True)
    client = config.client()
    fh = open(out, "a", newline=""); w = csv.DictWriter(fh, fieldnames=COLS)
    if not done: w.writeheader()

    def one(c):
        r = C.classify(c["response"], client)
        return {**{k: r.get(k) for k in COLS}, "student_id": c["student_id"], "contact_datetime": c["event_time"],
                "label": r["howie_category"], "severety": r["severity_calibrated"]}

    with ThreadPoolExecutor(a.workers) as ex:
        for n, row in enumerate(ex.map(one, todo), 1):
            w.writerow(row)
            if n % 20 == 0:
                fh.flush(); print(n, "of", len(todo), flush=True)
    fh.close()


if __name__ == "__main__":
    main()
