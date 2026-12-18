"""Dense, BM25 et RRF (S2), plus le reranking optionnel (S4)."""
import re
from rag.tracing import observe, log_step


def tokenize(text):
    return re.findall(r"[\w./+-]+", text.lower())


def fuse_rankings(rankings, top_k, k=60):
    scores, payloads = {}, {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, 1):
            i = hit["chunk_id"]
            payloads[i] = hit
            scores[i] = scores.get(i, 0) + 1 / (k + rank)
    best = sorted(scores, key=scores.get, reverse=True)[:top_k]
    return [{**payloads[i], "score": scores[i]} for i in best]


class Retriever:
    def __init__(self, store, reranker=None):
        self.store = store
        self.reranker = reranker
        self._chunks_cache = None

    def _chunks(self):
        if self._chunks_cache is None:
            self._chunks_cache = self.store.read_chunks()
        return self._chunks_cache

    def search_dense(self, question, top_k=5, authority=None):
        return self.store.search(question, top_k, authority)

    def search_bm25(self, question, top_k=5, authority=None):
        from rank_bm25 import BM25Okapi
        chunks = self._chunks()
        if not chunks:
            return []
        bm25 = BM25Okapi([tokenize(c["title"] + " " + c["location"] + " " + c["text"]) for c in chunks])
        scores = bm25.get_scores(tokenize(question))
        indices = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
        return [{**chunks[i], "score": float(scores[i])} for i in indices
                if scores[i] > 0 and (authority is None or chunks[i]["authority"] == authority)][:top_k]

    def search_hybrid(self, question, top_k=5, authority=None):
        pool = max(3 * top_k, 12)
        return fuse_rankings([self.search_dense(question, pool, authority),
                              self.search_bm25(question, pool, authority)], top_k)

    @observe("retrieve", as_type="retriever")
    def retrieve(self, question, top_k=5, mode="hybrid", authority=None, rerank=False, candidates=20):
        methods = {"dense": self.search_dense, "bm25": self.search_bm25, "hybrid": self.search_hybrid}
        if rerank and self.reranker:
            hits = self.reranker.rerank(question, methods[mode](question, candidates, authority), top_k)
        else:
            hits = methods[mode](question, top_k, authority)
        log_step(input={"question": question, "mode": mode, "top_k": top_k, "rerank": rerank},
                 output=[{"doc": h["doc_id"], "location": h["location"], "score": round(h["score"], 4),
                          "extrait": h["text"][:200]} for h in hits])
        return hits
