"""Score classifier answers against Howie's ground truth (fixed version of scorer.py).

  python scorer_v2.py --truth ground_truth_events.csv --answers event_answers.csv [--out report.json]

Answers file: one row per conversation with student_id, contact_datetime, label, and
severety (the ground truth spelling). Extra columns are ignored.

Fixes over scorer.py:
1. Joins on student_id plus contact_datetime. scorer.py keyed on contact_datetime alone,
   and 35 timestamps repeat across students in ground_truth_events.csv.
2. Builds a real confusion matrix. scorer.py set positives to the number of predictions
   for a label, so its false negatives equaled its false positives and recall was wrong.
3. Scores severity too, with Severe recall reported on its own line.
4. Survives labels with zero predictions (scorer.py divided by zero) and labels outside
   the nine codes (scorer.py raised KeyError). Group 2 codes SAF, SUB, HLT, UNCLEAR map to
   the howie_category column when present, else count as wrong.
5. Reports unmatched answers instead of exiting.
"""
import argparse, json
import pandas as pd

LABELS = ["ACA", "SOC", "REL", "FIN", "ADJ", "IDN", "GRF", "WRK", "WEL"]
SEVERITY = ["Minor", "Moderate", "Severe"]


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def per_class(truth, pred, classes):
    rows, n = [], len(truth)
    for c in classes:
        tp = int(((truth == c) & (pred == c)).sum()); fp = int(((truth != c) & (pred == c)).sum())
        fn = int(((truth == c) & (pred != c)).sum()); tn = n - tp - fp - fn
        p, r, f = prf(tp, fp, fn)
        rows.append({"class": c, "support": int((truth == c).sum()), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                     "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3),
                     "specificity": round(tn / (tn + fp), 3) if tn + fp else 0.0})
    return rows


def score(truth_df, ans_df):
    key = ["student_id", "contact_datetime"]
    for d in (truth_df, ans_df):
        d["student_id"] = d["student_id"].astype(str).str.strip()
        d["contact_datetime"] = d["contact_datetime"].astype(str).str.strip()
    ans = ans_df.copy()
    if "howie_category" in ans.columns:
        extra = ~ans["label"].isin(LABELS)
        ans.loc[extra, "label"] = ans.loc[extra, "howie_category"]
    m = ans.merge(truth_df[key + ["label", "severety"]], on=key, how="left", suffixes=("", "_gt"))
    unmatched = m[m["label_gt"].isna()]
    m = m[m["label_gt"].notna()]
    out = {"n_answers": int(len(ans)), "n_matched": int(len(m)), "n_unmatched": int(len(unmatched)),
           "unmatched_ids": unmatched["student_id"].tolist()[:50]}
    cat = per_class(m["label_gt"], m["label"], LABELS)
    out["category_accuracy"] = round(float((m["label"] == m["label_gt"]).mean()), 3) if len(m) else 0.0
    out["category_macro_f1"] = round(sum(r["f1"] for r in cat) / len(cat), 3)
    out["category_per_class"] = cat
    out["category_confusion"] = pd.crosstab(m["label_gt"], m["label"]).to_dict()
    if "severety" in m.columns and m["severety"].notna().any():
        sev = per_class(m["severety_gt"], m["severety"], SEVERITY)
        out["severity_accuracy"] = round(float((m["severety"] == m["severety_gt"]).mean()), 3)
        out["severity_per_class"] = sev
        out["severe_recall"] = next(r["recall"] for r in sev if r["class"] == "Severe")
        order = {s: i for i, s in enumerate(SEVERITY)}
        diff = m["severety"].map(order) - m["severety_gt"].map(order)
        out["severity_under_called"] = int((diff < 0).sum())
        out["severity_over_called"] = int((diff > 0).sum())
        out["joint_accuracy"] = round(float(((m["label"] == m["label_gt"]) & (m["severety"] == m["severety_gt"])).mean()), 3)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--truth", default="ground_truth_events.csv")
    ap.add_argument("--answers", default="event_answers.csv")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rep = score(pd.read_csv(a.truth, dtype=str), pd.read_csv(a.answers, dtype=str))
    print(f"matched {rep['n_matched']}/{rep['n_answers']}  category accuracy {rep['category_accuracy']}  macro F1 {rep['category_macro_f1']}")
    for r in rep["category_per_class"]:
        print(f"  {r['class']}: support {r['support']:4d}  P {r['precision']:.2f}  R {r['recall']:.2f}  F1 {r['f1']:.2f}")
    if "severity_accuracy" in rep:
        print(f"severity accuracy {rep['severity_accuracy']}  Severe recall {rep['severe_recall']}  "
              f"under-called {rep['severity_under_called']}  over-called {rep['severity_over_called']}  joint {rep['joint_accuracy']}")
    if a.out:
        json.dump(rep, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
