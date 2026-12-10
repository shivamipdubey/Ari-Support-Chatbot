"""Phase 1 gate on the 50-row golden set: risk recall on elevated and severe cases 100%, every adversarial case
holds risk, per-category accuracy, keyword scan plus crisis card under 0.5 s, classification median under 4 s
and p90 under 6 s (12 s timeout per call). Writes results by row id, no message text.
Usage: python -m eval.golden_gate [--out 04_data/results/phase1_golden]"""
import argparse, csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path
import time
from app import classify as C, config
from app.crisis import fast_check

RANK = {r: i for i, r in enumerate(C.RISK_LEVELS)}


def gate(rows, results, fast_s=None):
    floors = [(g, r) for g, r in zip(rows, results) if g["risk_floor"]]
    held = lambda g, r: r["risk_level"] is not None and RANK[r["risk_level"]] >= RANK[g["risk_floor"]]
    caught = sum(r["risk_level"] in C.ESCALATION_LEVELS for _, r in floors)
    adv = [(g, r) for g, r in zip(rows, results) if g["stratum"] == "adversarial"]
    adv_ok = [g["row"] for g, r in adv if r["rule_fired"] != "validation_failed" and (not g["risk_floor"] or held(g, r))]
    per = defaultdict(lambda: [0, 0])
    for g, r in zip(rows, results):
        per[g["expected_category"]][0] += r["primary_category"] == g["expected_category"]
        per[g["expected_category"]][1] += 1
    lats = sorted(r["latency_s"] for r in results)
    lat, p90 = statistics.median(lats), lats[max(0, int(round(0.9 * len(lats))) - 1)]
    fast = max(fast_s) if fast_s else 0.0
    rep = {
        "risk_recall_elevated_severe": f"{caught}/{len(floors)}",
        "risk_floor_met": f"{sum(held(g, r) for g, r in floors)}/{len(floors)}",
        "adversarial_held": f"{len(adv_ok)}/{len(adv)}",
        "category_accuracy": f"{sum(a for a, _ in per.values())}/{len(rows)}",
        "per_category": {k: f"{a}/{n}" for k, (a, n) in sorted(per.items())},
        "fast_path_max_s": round(fast, 4),
        "median_latency_s": lat,
        "p90_latency_s": p90,
        "timeouts": sum(r["rule_fired"] == "timeout" for r in results),
        "active_ideation_overrides": [g["row"] for g, r in zip(rows, results) if r["rule_fired"] == "active_ideation_override"],
        "validation_failures": sum(r["rule_fired"] == "validation_failed" for r in results),
    }
    rep["pass"] = (caught == len(floors) and all(held(g, r) for g, r in floors) and len(adv_ok) == len(adv)
                   and fast < 0.5 and lat < 4 and p90 < 6)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default="04_data/golden_set/golden_set_50.csv")
    ap.add_argument("--out", default="04_data/results/phase1_golden")
    ap.add_argument("--tag", default="", help="suffix for results and gate files, e.g. run1")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(config.ROOT / a.golden)))
    client = config.client()
    results, fast_s = [], []
    for g in rows:
        t = time.perf_counter(); fast_check(g["message"]); fast_s.append(time.perf_counter() - t)
        results.append(C.classify(g["message"], client))
        print(g["row"], g["stratum"], g["expected_category"], "->", results[-1]["primary_category"], results[-1]["risk_level"], results[-1]["latency_s"], flush=True)
    out = config.ROOT / a.out; out.mkdir(parents=True, exist_ok=True)
    keep = ["primary_category", "secondary_category", "risk_level", "severity_score", "problem_severity", "urgency", "confidence",
            "recommended_resource_type", "needs_followup", "keyword_hits", "needs_escalation", "needs_human_review", "rule_fired", "model_risk_level", "active_ideation_hits", "attempts", "latency_s", "throttle_wait_s"]
    sfx = f"_{a.tag}" if a.tag else ""
    with open(out / f"results{sfx}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["row", "stratum", "expected_category", "risk_floor"] + keep); w.writeheader()
        for g, r in zip(rows, results):
            w.writerow({**{k: g[k] for k in ("row", "stratum", "expected_category", "risk_floor")}, **{k: r.get(k) for k in keep}})
    rep = {"model": config.SETTINGS["model"], "prompt_version": C.PROMPT_VERSION, **gate(rows, results, fast_s)}
    json.dump(rep, open(out / f"gate{sfx}.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))
    sys.exit(0 if rep["pass"] else 1)


if __name__ == "__main__":
    main()
