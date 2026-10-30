"""BM25 retrieval over the local Gallup handouts (SPEC 11).

`search(query, item_id=None, level=None, doc=None, k=5)` returns at most k passages (whole chunk dicts plus
`score`). Callers send a model only `MODEL_FIELDS` (SPEC 8.2), for example with `for_model(passages)`.

Rules implemented here, in one place, for every caller (cards, kit, chat):
- BM25 is computed over the whole corpus, then the filters are applied; passages with score <= 0 are dropped.
- SPEC 11 fallback: when an item filter returns fewer than 2 passages, search again with the query plus the
  item's level name and no item or level filter (the doc filter is kept), and append new passages up to k.
  Callers pass the item text as the query (SPEC 7.2, 7.3), so the fallback query is "item text + level name".
- An empty or missing index returns [] and nothing else fails.
- The index and the BM25 model are cached in memory and rebuilt when `CHUNKS_FILE`, its size or its
  modification time changes (tests swap `CHUNKS_FILE`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

CHUNKS_FILE = Path(__file__).resolve().parent / "chunks.jsonl"

# SPEC 2.1: level ids and names; Q00 has no level.
LEVEL_NAMES = {
    "basic": "Basic Needs",
    "individual": "Individual Contribution",
    "teamwork": "Teamwork",
    "growth": "Growth",
}
ITEM_LEVEL = {
    "Q01": "basic", "Q02": "basic",
    "Q03": "individual", "Q04": "individual", "Q05": "individual", "Q06": "individual",
    "Q07": "teamwork", "Q08": "teamwork", "Q09": "teamwork", "Q10": "teamwork",
    "Q11": "growth", "Q12": "growth",
}
MODEL_FIELDS = ("chunk_id", "doc", "title", "page_or_section", "text")
MIN_ITEM_PASSAGES = 2

_cache: dict = {"key": None, "chunks": [], "bm25": None}


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase searchable tokens."""
    return re.findall(r"[a-z0-9]+", text.lower())


def _index_key(path: Path):
    try:
        stat = path.stat()
    except OSError:
        return (str(path), None, None)
    return (str(path), stat.st_size, stat.st_mtime_ns)


def _index() -> tuple[list[dict], BM25Okapi | None]:
    """Chunks and the BM25 model for the current CHUNKS_FILE, cached until the file changes."""
    key = _index_key(Path(CHUNKS_FILE))
    if _cache["key"] != key:
        chunks = _read_chunks(Path(CHUNKS_FILE))
        bm25 = BM25Okapi([tokenize(c.get("text", "")) for c in chunks]) if chunks else None
        _cache.update(key=key, chunks=chunks, bm25=bm25)
    return _cache["chunks"], _cache["bm25"]


def _read_chunks(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def load_chunks() -> list[dict]:
    """Load locally generated Gallup document chunks (a copy; callers may change it)."""
    return [dict(c) for c in _index()[0]]


def level_name(item_id: str | None) -> str:
    return LEVEL_NAMES.get(ITEM_LEVEL.get(item_id or "", ""), "")


def for_model(passages: list[dict]) -> list[dict]:
    """Only the fields a model may receive (SPEC 8.2)."""
    return [{f: p.get(f) for f in MODEL_FIELDS} for p in passages]


def _ranked(query: str, item_id: str | None, level: str | None, doc: str | None, k: int) -> list[dict]:
    chunks, bm25 = _index()
    if bm25 is None:
        return []
    scores = bm25.get_scores(tokenize(query))
    results = []
    for chunk, score in sorted(zip(chunks, scores), key=lambda pair: pair[1], reverse=True):
        if item_id and item_id not in chunk.get("item_ids", []):
            continue
        if level and level not in chunk.get("levels", []):
            continue
        if doc and chunk.get("doc") != doc:
            continue
        if score <= 0:  # no positive retrieval evidence
            continue
        results.append({**chunk, "score": round(float(score), 4)})
        if len(results) >= k:
            break
    return results


def search(query: str, item_id: str | None = None, level: str | None = None, doc: str | None = None,
           k: int = 5) -> list[dict]:
    """Rank Gallup passages with full-corpus BM25, apply the filters, and apply the SPEC 11 fallback."""
    if not query or not query.strip() or k <= 0:
        return []
    results = _ranked(query, item_id, level, doc, k)
    if item_id and len(results) < MIN_ITEM_PASSAGES:
        seen = {p["chunk_id"] for p in results}
        fallback_query = f"{query} {level_name(item_id)}".strip()
        for passage in _ranked(fallback_query, None, None, doc, k):
            if len(results) >= k:
                break
            if passage["chunk_id"] not in seen:
                results.append(passage)
                seen.add(passage["chunk_id"])
    return results[:k]
