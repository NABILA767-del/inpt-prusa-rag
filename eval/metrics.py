"""Métriques de retrieval. Une preuve = (doc_id, phrase exacte) : elle survit au re-chunking,
contrairement à un chunk_id positionnel."""
import re


def normalize(text):
    return re.sub(r"\s+", " ", text).lower()


def matches(hit, evidence):
    """Vrai si le passage retrouvé contient la preuve attendue."""
    return hit["doc_id"] == evidence["doc_id"] and normalize(evidence["contains"]) in normalize(hit["text"])


def recall_at_k(hits, evidences, k):
    if not evidences:
        return None
    found = sum(
        any(matches(hit, e) for hit in hits[:k])
        for e in evidences
    )
    return found / len(evidences)


def reciprocal_rank(hits, evidences):
    for rank, hit in enumerate(hits, 1):
        if any(matches(hit, e) for e in evidences):
            return 1.0 / rank
    return 0.0


def first_relevant_rank(hits, evidences):
    rr = reciprocal_rank(hits, evidences)
    return round(1 / rr) if rr else None
