"""Evidence retrieval for Gallup questions in chat (SPEC 8.2 `search_gallup_docs`, SPEC 11).

`retrieve_evidence(question, k, item_id, level, doc)` is `search()` with one addition: a question about the
engagement hierarchy / levels also searches "Gallup employee engagement hierarchy" and merges both result lists
with reciprocal rank fusion (RRF, constant 60). Every other question gets exactly `search()`.

This module never calls a model: Gallup questions are answered by the Orchestrator chat (SPEC 6.1, 7.1) with the
passages returned here.
"""

from __future__ import annotations

from rag.retriever import search

HIERARCHY_QUERY = "Gallup employee engagement hierarchy"
RRF_K = 60


def is_hierarchy_question(question: str) -> bool:
    text = question.lower()
    return "engagement" in text and ("hierarchy" in text or "levels" in text)


def retrieve_evidence(question: str, k: int = 5, item_id: str | None = None, level: str | None = None,
                      doc: str | None = None) -> list[dict]:
    """Passages for a chat question, at most k, with the same filters as `search()`."""
    if not question or not question.strip() or k <= 0:
        return []
    if not is_hierarchy_question(question):
        return search(question, item_id=item_id, level=level, doc=doc, k=k)

    scores: dict[str, float] = {}
    passages: dict[str, dict] = {}
    for query in (question, HIERARCHY_QUERY):
        for rank, passage in enumerate(search(query, item_id=item_id, level=level, doc=doc, k=max(10, k)), start=1):
            passages[passage["chunk_id"]] = passage
            scores[passage["chunk_id"]] = scores.get(passage["chunk_id"], 0.0) + 1.0 / (RRF_K + rank)
    ranked = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    return [passages[cid] for cid in ranked[:k]]
