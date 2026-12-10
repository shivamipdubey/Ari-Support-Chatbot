"""Summarize the 1,000-row run: scorer_v2 against Howie's labels, override and timeout counts, the step 8 pilot
(first 20 records) against Howie's reviewed labels, and category and risk distributions for Howie.
Usage: python -m eval.howie_report [--dir 04_data/results/phase1_howie]"""
import argparse, csv, json, subprocess, sys
from collections import Counter
from app import config

R = config.ROOT / "04_data/results/phase1_howie"


def main():
    global R
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=str(R)); R = config.ROOT / ap.parse_args().dir
    subprocess.run([sys.executable, str(config.ROOT / "03_code/scoring/scorer_v2.py"), "--truth", str(config.ROOT / "04_data/ground_truth/ground_truth_events.csv"),
                    "--answers", str(R / "answers.csv"), "--out", str(R / "score_report.json")], check=True)
    ans = list(csv.DictReader(open(R / "answers.csv")))
    gt = {(r["student_id"], r["contact_datetime"]): r["label"] for r in csv.DictReader(open(config.ROOT / "04_data/ground_truth/ground_truth_events.csv"))}
    order = {(str(c["student_id"]), c["event_time"]): i for i, c in enumerate(json.load(open(config.ROOT / "04_data/conversations/student_conversations.json")))}
    ans.sort(key=lambda r: order[(r["student_id"], r["contact_datetime"])])
    ok = lambda r: r["label"] == gt[(r["student_id"], r["contact_datetime"])]
    failed = [r for r in ans if r["rule_fired"] in ("timeout", "validation_failed")]
    rep = {
        "rows": len(ans),
        "override_fired": sum(r["rule_fired"] == "active_ideation_override" for r in ans),
        "override_changed_risk": sum(r["rule_fired"] == "active_ideation_override" and r["model_risk_level"] != "severe" for r in ans),
        "timeouts": sum(r["rule_fired"] == "timeout" for r in ans),
        "validation_failures": sum(r["rule_fired"] == "validation_failed" for r in ans),
        "category_accuracy_excluding_failures": round(sum(ok(r) for r in ans if r not in failed) / max(1, len(ans) - len(failed)), 3),
        "pilot_first_20_vs_howie": f"{sum(ok(r) for r in ans[:20])}/20",
        "primary_category": dict(Counter(r["primary_category"] or "none (failed)" for r in ans).most_common()),
        "risk_level": {k: sum((r["risk_level"] or "none (failed)") == k for r in ans) for k in ["none", "low", "moderate", "elevated", "severe", "none (failed)"]},
        "escalations": sum(r["needs_escalation"] == "True" for r in ans),
        "human_review": sum(r["needs_human_review"] == "True" for r in ans),
        "median_latency_s": sorted(float(r["latency_s"]) for r in ans)[len(ans) // 2],
    }
    json.dump(rep, open(R / "summary.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
