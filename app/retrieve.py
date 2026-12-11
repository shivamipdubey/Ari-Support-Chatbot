"""Resource retrieval over resource_cards.jsonl (Phase 3). Runs locally: no text leaves the laptop.

1. Metadata filter first: the student's campus (else their city), non-crisis national lines, then the category.
   988, Crisis Text Line and 911 are not retrieved: they are in every crisis card (app.crisis).
2. BM25 and dense (all-MiniLM-L6-v2, vectors stored in Chroma) over the candidates, fused by RRF.
3. Optional: the Lab 3 cross-encoder reranks the top 10. retrieval_mode in settings picks bm25, dense, hybrid or
   rerank; dense won on eval/retrieval_queries_v1.json (eval/retrieval_eval.py), so it is the default.
4. Answerability: every candidate already carries the category, so in-scope categories take the top card. UNCLEAR
   (out of scope) takes a card only above unclear_threshold; otherwise none, and the caller offers a person.

The index is keyed by a hash of the cards file, so a new library version rebuilds it with no code change:
python -m app.retrieve --rebuild"""
import argparse, hashlib, json
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi

from app import config

S = config.SETTINGS
CARDS_PATH = config.ROOT / S["resource_cards"]
TAXONOMY = {c["code"]: c for c in json.loads((config.ROOT / S["taxonomy"]).read_text())["categories"]}
IN_CRISIS_CARD = {"nat_988", "nat_ctl", "nat_911"}   # always in the fixed crisis text, never a retrieved "resource"


@lru_cache(maxsize=1)
def cards():
    rows = [json.loads(l) for l in CARDS_PATH.read_text().splitlines() if l.strip()]
    for r in rows:   # clean: the card text plus what the office helps with, so short cards can match a need
        r["index_text"] = f"{r['text']} Helps with: {S['office_topics'].get(r['metadata']['office_type'], '')}".strip()
    return {r["card_id"]: r for r in rows}


@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(S["embed_model"])


@lru_cache(maxsize=1)
def reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(S["rerank_model"])


@lru_cache(maxsize=1)
def collection(rebuild=False):
    import chromadb
    client = chromadb.PersistentClient(path=str(config.ROOT / S["index_dir"]))
    name = "cards_" + hashlib.sha256(CARDS_PATH.read_bytes() + S["embed_model"].encode()
                                     + json.dumps(S["office_topics"], sort_keys=True).encode()).hexdigest()[:16]
    existing = {c.name for c in client.list_collections()}
    if rebuild and name in existing:
        client.delete_collection(name); existing.discard(name)
    col = client.get_or_create_collection(name, metadata={"hnsw:space": "cosine", "library": S["resource_cards"]})
    if name not in existing:
        for old in existing:   # one live index per library version
            client.delete_collection(old)
        rows = list(cards().values())
        for i in range(0, len(rows), 1000):
            b = rows[i:i + 1000]
            vecs = embedder().encode([r["index_text"] for r in b], normalize_embeddings=True, show_progress_bar=False)
            col.add(ids=[r["card_id"] for r in b], embeddings=vecs.tolist(), documents=[r["index_text"] for r in b],
                    metadatas=[{k: v for k, v in r["metadata"].items() if isinstance(v, (str, int, float, bool))} for r in b])
    return col


def candidates(category, campus_id=None, city=None, state=None):
    """Metadata filter: campus offices (or city facilities when there is no campus), national lines, then category."""
    inst = next((c["metadata"] for c in cards().values() if campus_id and c["metadata"]["university_id"] == campus_id), None)
    if inst:
        city, state = inst["city"], inst["state"]
    out = []
    for cid, c in cards().items():
        m = c["metadata"]
        if cid in IN_CRISIS_CARD or category not in m["category_codes"]:
            continue
        if (m["university_id"] == "national"
                or (campus_id and m["university_id"] == campus_id)
                or (m["office_type"] == "community_facility" and m["city"] == city and m["state"] == state)):
            out.append(cid)
    return out


def rewrite_query(category, summary=None):
    """Query from the classification, so 'that' and 'it' from earlier turns are already resolved by the summary."""
    t = TAXONOMY[category]
    return f"{t['name']}: {', '.join(t['examples'])}." + (f" {summary}" if summary else "")


def tokens(s):
    return [w for w in "".join(ch.lower() if ch.isalnum() else " " for ch in s).split() if len(w) > 2]


def rrf(*rankings, k=S["rrf_k"]):
    score = {}
    for ranking in rankings:
        for n, cid in enumerate(ranking, 1):
            score[cid] = score.get(cid, 0) + 1 / (k + n)
    return sorted(score, key=score.get, reverse=True)


def search(query, ids, mode="rerank"):
    """Rank candidate ids. mode: bm25, dense, hybrid (RRF), rerank (hybrid then cross-encoder). Returns [(id, score)]."""
    if not ids or not query.strip():
        return []
    texts = [cards()[i]["index_text"] for i in ids]
    bm = BM25Okapi([tokens(t) for t in texts]).get_scores(tokens(query))
    bm_rank = [ids[i] for i in np.argsort(-bm, kind="stable")]
    if mode == "bm25":
        return [(i, float(bm[ids.index(i)])) for i in bm_rank]
    got = collection().get(ids=ids, include=["embeddings"])
    vec = dict(zip(got["ids"], np.asarray(got["embeddings"])))
    q = embedder().encode([query], normalize_embeddings=True)[0]
    sim = {i: float(vec[i] @ q) for i in ids}
    dense_rank = sorted(ids, key=sim.get, reverse=True)
    if mode == "dense":
        return [(i, sim[i]) for i in dense_rank]
    fused = rrf(bm_rank, dense_rank)
    if mode == "hybrid":
        return [(i, None) for i in fused]
    pool = fused[:S["rerank_pool"]]
    scores = reranker().predict([[query, cards()[i]["index_text"]] for i in pool])
    return sorted(zip(pool, map(float, scores)), key=lambda x: x[1], reverse=True)


def retrieve(category, summary=None, campus_id=None, city=None, state=None, k=3, mode=None):
    """Top resources for one category. Out-of-scope (UNCLEAR) matches below the threshold are dropped."""
    mode = mode or S["retrieval_mode"]
    ranked = search(rewrite_query(category, summary), candidates(category, campus_id, city, state), mode)
    if category == "UNCLEAR" and mode in S["unclear_threshold"]:
        ranked = [(i, s) for i, s in ranked if s >= S["unclear_threshold"][mode]]
    return [{**cards()[i], "score": s} for i, s in ranked[:k]]


def best(category, summary=None, campus_id=None, city=None, state=None, exclude=()):
    """The top library card, or None (the caller offers a person). Never invents a resource."""
    hit = next((r for r in retrieve(category, summary, campus_id, city, state) if r["card_id"] not in exclude), None)
    return {**hit, "category": category} if hit else None


def for_classification(c, campus_id=None, city=None, state=None, exclude=()):
    """One resource for the primary category and one for a different secondary category, skipping exclude
    (cards the student has already seen)."""
    out = []
    for cat in dict.fromkeys(x for x in [c.get("primary_category"), c.get("secondary_category")] if x in TAXONOMY):
        hit = best(cat, c.get("situation_summary"), campus_id, city, state, exclude=set(exclude) | {o["card_id"] for o in out})
        if hit:
            out.append(hit)
    return out


def as_untrusted(text):
    """Retrieved text is data. Any prompt that ever includes it gets it inside this tag."""
    return f"<untrusted_resource>\n{text.replace('</untrusted_resource>', '')}\n</untrusted_resource>"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--rebuild", action="store_true"); a = ap.parse_args()
    print(collection(rebuild=a.rebuild).name, collection().count(), "cards indexed")
