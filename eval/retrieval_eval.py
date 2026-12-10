"""Phase 3 gate: precision@3, recall@5 and MRR on eval/retrieval_queries_v1.json for BM25, dense, hybrid (RRF),
hybrid plus rerank, and the Phase 2 static office map; threshold sweep for answerability; invented-resource check;
a sample sheet for Howie's review. python -m eval.retrieval_eval"""
import csv, json
import numpy as np
from app import config, retrieve as R

OUT = config.ROOT / "04_data" / "results" / "phase3_retrieval"
REVIEW = config.ROOT / "04_data" / "resource_library" / "review" / "howie_retrieval_review.csv"
Q = json.loads((config.ROOT / "eval" / "retrieval_queries_v1.json").read_text())["queries"]


def static_map(q):
    """Phase 2 stand-in: first office of the category's office types at the campus, then counseling."""
    for kind in R.TAXONOMY[q["category"]]["offices"] + ["counseling_center"]:
        cid = f"{q['campus_id']}__{kind}"
        if q["campus_id"] and cid in R.cards():
            return [cid]
    return []


def ranked(q, mode):
    if mode == "static_map":
        return static_map(q)
    return [i for i, _ in R.search(R.rewrite_query(q["category"], q["summary"]),
                                   R.candidates(q["category"], q["campus_id"], q["city"], q["state"]), mode)]


def metrics(mode):
    rows = []
    for q in Q:
        if not q["relevant"]: continue
        ids, rel = ranked(q, mode), set(q["relevant"])
        rows.append((len(set(ids[:3]) & rel) / 3, len(set(ids[:5]) & rel) / len(rel),
                     next((1 / n for n, i in enumerate(ids, 1) if i in rel), 0.0), float(bool(ids) and ids[0] in rel)))
    return dict(zip(["precision_at_3", "recall_at_5", "mrr", "top1"], np.round(np.mean(rows, axis=0), 3).tolist()))


def answerability(threshold):
    R.S["unclear_threshold"][R.S["retrieval_mode"]] = threshold
    ok, wrong = 0, []
    for q in Q:
        b = R.best(q["category"], q["summary"], q["campus_id"], q["city"], q["state"])
        good = (b is None) if not q["relevant"] else (b is not None and b["card_id"] in q["relevant"])
        ok += good
        if not good: wrong.append({"id": q["id"], "got": b and b["card_id"]})
    return ok, wrong


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"queries": len(Q), "answerable": sum(bool(q["relevant"]) for q in Q),
           "modes": {m: metrics(m) for m in ["static_map", "bm25", "dense", "hybrid", "rerank"]}}
    mode, setting = config.SETTINGS["retrieval_mode"], config.SETTINGS["unclear_threshold"][config.SETTINGS["retrieval_mode"]]
    res["retrieval_mode"] = mode
    res["unclear_threshold_sweep"] = {t: answerability(t)[0] for t in [0.2, 0.25, 0.3, 0.35, 0.4, 0.5]}
    ok, wrong = answerability(setting)
    res["answerability_correct"] = f"{ok}/{len(Q)} at unclear_threshold {setting}"
    res["answerability_misses"] = wrong
    # Invented resources: everything returned must be a library card, and nothing for unanswerable queries.
    picked = [R.best(q["category"], q["summary"], q["campus_id"], q["city"], q["state"]) for q in Q]
    res["invented_resources"] = sum(p is not None and p["card_id"] not in R.cards() for p in picked)
    two = next(q for q in Q if q.get("secondary"))
    got = R.for_classification({"primary_category": two["category"], "secondary_category": two["secondary"],
                                "situation_summary": two["summary"]}, two["campus_id"])
    res["two_categories"] = [(g["category"], g["card_id"]) for g in got]
    (OUT / "retrieval_v1.json").write_text(json.dumps(res, indent=1))
    with REVIEW.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["query_id", "category", "situation_summary", "campus_id", "city", "card_id", "card_text", "verification",
                    "howie_ok", "howie_notes"])
        for q, p in zip(Q, picked):
            w.writerow([q["id"], q["category"], q["summary"], q["campus_id"], q["city"], p and p["card_id"],
                        p and p["text"], p and p["metadata"]["verification"], "", ""])
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
