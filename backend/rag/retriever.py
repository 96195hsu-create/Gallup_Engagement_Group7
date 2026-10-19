"""search_gallup_docs (SPEC 11). Not built yet (phase P5): BM25 over rag/chunks.jsonl.

Demo 0 rule: if rag/sources/ is empty or the index is missing, retrieval returns [] and
everything still works (kit guidance falls back, gallup_qa replies NOT_IN_DOCS).
"""

from __future__ import annotations


def search(query: str, item_id: str | None = None, level: str | None = None, doc: str | None = None,
           k: int = 5) -> list[dict]:
    return []
