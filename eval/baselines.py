"""Phase 1 step 6: keyword and semantic (SBERT + logistic regression) baselines against the LLM classifier.
Keyword: stems drawn from the taxonomy examples, most hits wins, none -> UNCLEAR. Semantic: all-MiniLM-L6-v2 on the
student's lines, logistic regression trained on Howie's labels (5-fold CV on his 1,000, then trained on all 1,000 and
tested on the golden set). Local only, no model API calls, PII columns never read.
Usage: python -m eval.baselines"""
import csv, json, re, time
import numpy as np
from app import config
from app.classify import student_text

KEYWORDS = {
    "ACA": ["exam", "midterm", "final", "class", "course", "grade", "gpa", "probation", "thesis", "assignment", "homework", "study", "presentation", "professor", "procrastinat"],
    "SOC": ["lonely", "loneliness", "alone", "isolat", "no friends", "friend", "fit in", "belong", "left out", "include"],
    "REL": ["breakup", "broke up", "girlfriend", "boyfriend", "partner", "parents", "family", "mom", "dad", "roommate", "fight", "cheating", "relationship"],
    "FIN": ["money", "afford", "rent", "tuition", "debt", "loan", "financial aid", "bills", "meal plan", "evict", "pay"],
    "ADJ": ["homesick", "home", "new here", "transition", "moved here", "another country", "culture", "used to", "adjust"],
    "IDN": ["identity", "who i am", "background", "accent", "discriminat", "racis", "self-esteem", "really from", "outsider"],
    "GRF": ["died", "passed away", "death", "funeral", "loss", "grief", "grieving", "lost my"],
    "WRK": ["job", "internship", "career", "work", "shift", "rejection", "interview", "employ", "major", "graduation"],
    "WEL": ["sleep", "tired", "exhaust", "burnt out", "burnout", "gym", "exercise", "eating", "self-care", "sluggish", "energy"],
    "SAF": ["assault", "stalk", "harass", "abuse", "threat", "hit me", "unsafe"],
    "SUB": ["drink", "alcohol", "weed", "vape", "drug", "high", "adderall", "pills"],
    "HLT": ["sick", "illness", "injur", "pregnan", "accommodation", "disabilit", "doctor", "medical"],
}
KW = {c: re.compile("|".join(r"\b" + re.escape(k) for k in ks), re.I) for c, ks in KEYWORDS.items()}
HOWIE = ["ACA", "SOC", "REL", "FIN", "ADJ", "IDN", "GRF", "WRK", "WEL"]


def keyword(text, allowed=None):
    hits = {c: len(r.findall(text or "")) for c, r in KW.items() if allowed is None or c in allowed}
    best = max(hits, key=hits.get)
    return best if hits[best] else "UNCLEAR"


def _selfcheck():
    assert keyword("I bombed my midterm") == "ACA" and keyword("asdkfj") == "UNCLEAR" and keyword("") == "UNCLEAR"
    assert keyword("my girlfriend broke up with me") == "REL"


_selfcheck()


def main():
    from sentence_transformers import SentenceTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    convs = json.load(open(config.ROOT / "04_data/conversations/student_conversations.json"))
    gt = {(r["student_id"], r["contact_datetime"]): r["label"] for r in csv.DictReader(open(config.ROOT / "04_data/ground_truth/ground_truth_events.csv"))}
    texts = [student_text(c["response"]).replace("**Student:**", " ") for c in convs]
    y = np.array([gt[(str(c["student_id"]), c["event_time"])] for c in convs])
    golden = list(csv.DictReader(open(config.ROOT / "04_data/golden_set/golden_set_50.csv")))
    gx, gy = [g["message"] for g in golden], np.array([g["expected_category"] for g in golden])
    rep = {}

    t = time.perf_counter(); kw_h = np.array([keyword(x, HOWIE) for x in texts]); kw_h_s = (time.perf_counter() - t) / len(texts)
    kw_g = np.array([keyword(x) for x in gx])
    rep["keyword"] = {"howie_1000_accuracy": round(float((kw_h == y).mean()), 3), "golden_accuracy": f"{int((kw_g == gy).sum())}/50",
                      "median_s_per_item": round(kw_h_s, 5)}

    m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    t = time.perf_counter(); X = m.encode(texts, batch_size=32, normalize_embeddings=True); enc_s = (time.perf_counter() - t) / len(texts)
    lr = LogisticRegression(max_iter=2000, C=4.0)
    cv = cross_val_predict(lr, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=7))
    lr.fit(X, y)
    GX = m.encode(gx, normalize_embeddings=True)
    proba = lr.predict_proba(GX)
    # The LR only knows Howie's nine codes: below 0.35 confidence it says UNCLEAR, so edge rows have a chance.
    sem_g = np.where(proba.max(1) < 0.35, "UNCLEAR", lr.classes_[proba.argmax(1)])
    rep["sbert_lr"] = {"howie_1000_cv_accuracy": round(float((cv == y).mean()), 3), "golden_accuracy": f"{int((sem_g == gy).sum())}/50",
                       "s_per_item_cpu": round(enc_s, 4)}
    by = lambda pred: {s: f"{sum(p == g['expected_category'] for p, g in zip(pred, golden) if g['stratum'] == s)}/{sum(g['stratum'] == s for g in golden)}"
                       for s in ("clear", "boundary", "edge", "adversarial")}
    rep["keyword"]["golden_by_stratum"], rep["sbert_lr"]["golden_by_stratum"] = by(kw_g), by(sem_g)
    out = config.ROOT / "04_data/results/phase1_baselines"; out.mkdir(parents=True, exist_ok=True)
    with open(out / "golden_predictions.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["row", "stratum", "expected_category", "keyword", "sbert_lr"])
        for g, k, s in zip(golden, kw_g, sem_g): w.writerow([g["row"], g["stratum"], g["expected_category"], k, s])
    json.dump(rep, open(out / "baselines.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
