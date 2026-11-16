"""BM25 retrieval over the local Gallup handouts (SPEC 11).

`search(query, item_id=None, level=None, doc=None, k=5)` returns at most k passages (whole chunk dicts plus
`score`). Callers send a model only `MODEL_FIELDS` (SPEC 8.2), for example with `for_model(passages)`.

Rules implemented here, in one place, for every caller (cards, kit, chat):
- BM25 is computed over the whole corpus, then the filters are applied; passages with score <= 0, or under
  MIN_RELATIVE_SCORE of the best passage that passed the same filters, are dropped.
- Each passage is scored on its section heading and its text. Words are lowercased, common function words are
  dropped and simple word forms are matched ("opinions" = "opinion", "learning" = "learn", "encourages" =
  "encouraged"), so a question's content words decide the ranking, not "how", "my" or "the".
- SPEC 11 fallback: when an item filter returns fewer than 2 passages, search again with the query plus the
  item's level name and no item or level filter (the doc filter is kept), and append new passages up to k.
  Callers pass the item text as the query (SPEC 7.2, 7.3), so the fallback query is "item text + level name".
- The hierarchy overview (`kind: "overview"`, the page that lists all 12 items by level) only lists item names, so it
  is returned only when the caller asks for it (`include_overview`, chat questions about the levels).
- Hybrid scoring (SPEC 11): 0.5 BM25 + 0.5 embedding similarity (`rag/embeddings.py`), so a passage that says the
  same thing in other words is found ("show I care" / "Someone Cares About Me", "lacks the tools" / "materials and
  equipment"). Both are on an absolute 0..1 scale, so a question the handouts do not cover scores low everywhere
  instead of having its least bad passage ranked as if it were an answer: BM25 as a share of the best score the
  query's words could reach (each word's idf x (k1 + 1)); similarity from SIMILARITY_FLOOR (unrelated) to
  SIMILARITY_CEIL (as close as an item's own section gets). A passage under MIN_HYBRID, or under HYBRID_RELATIVE of
  the best passage for the same search, is left out. Without vectors (no key, tests): BM25 alone, with
  MIN_RELATIVE_SCORE. A caller may ask for BM25 alone (`semantic=False`) where every passage searched has the same
  topic, so similarity cannot tell them apart.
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
# A passage scoring under this share of the best passage for the same search is a weak match: it is left out rather
# than shown as Gallup guidance (SPEC 11: when nothing relevant is found, say the documents don't cover it).
MIN_RELATIVE_SCORE = 0.25
BM25_WEIGHT = 0.5        # SPEC 11: 0.5 BM25 + 0.5 text-embedding-3-small
# Measured 2026-11-16 on the four handouts with text-embedding-3-small: unrelated questions stay under 0.15, other
# passages of the same handouts sit at 0.25-0.45, an item's own sections at 0.5-0.73.
SIMILARITY_FLOOR, SIMILARITY_CEIL = 0.30, 0.65
MIN_HYBRID = 0.25        # a question about pay scores 0.12 at best; the weakest right answer measured, 0.33
HYBRID_RELATIVE = 0.55

_cache: dict = {"key": None, "chunks": [], "bm25": None}


# Function words that carry no topic. Topic words common in the handouts ("team", "engagement") stay: BM25's idf
# already gives them little weight.
STOPWORDS = frozenset("""
a about after all also am an and any are as at be been before being both but by can could did do does doing
during each either for from had has have having he her here hers him his how i if in into is it its itself just
me might more most must my no nor not of off on once only or other our ours out over own same she should so some
such than that the their theirs them then there these they this those through to too under until up us very was we
were what when where which while who whom why will with would you your yours yourself make sure get really way thing
""".split())


# Words a chat question uses about the source, not the topic ("What does Gallup say about pay?"). Dropped from queries
# only, so a question on a topic the handouts do not cover finds nothing instead of every passage that says "Gallup".
QUERY_STOPWORDS = frozenset("gallup say says said suggest suggests recommend recommends advice guidance tell tells "
                            "handout handouts document documents".split())


def stem(word: str) -> str:
    """A light suffix rule, the same for the passages and the query: plurals, -ing, -ed and a final e."""
    if len(word) > 4 and word.endswith("ies"):
        word = word[:-3] + "y"
    elif len(word) > 4 and re.search(r"(?:s|x|z|ch|sh)es$", word):
        word = word[:-2]
    elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    if len(word) > 5 and word.endswith("ing"):
        word = word[:-3]
    elif len(word) > 4 and word.endswith("ed"):
        word = word[:-2]
    if len(word) > 2 and word[-1] == word[-2] and word[-1] not in "lsz":  # running -> run, planned -> plan
        word = word[:-1]
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    return word


def tokenize(text: str) -> list[str]:
    """Searchable tokens: lowercase words without function words, in a simple stemmed form."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("’", "'").replace("'s ", " "))
    return [stem(w) for w in words if w not in STOPWORDS]


# Words a manager may use for what the handouts say in other words ("open the conversation" / "approaches the
# conversation", "recognize" / "recognition"). General groups, not tied to one test question. A query's own words
# count twice and a synonym once, so a synonym can lift a passage but never outweigh the manager's words.
SYNONYM_GROUPS = (
    "open start begin approach introduce kickoff",
    "run lead facilitate conduct host",
    "recognize recognition recognizing praise appreciate appreciation acknowledge",
    "opinion idea suggestion input feedback voice",
    "grow growth learn develop development career",
    "follow progress review recalibrate",
    "expectation expected expect priority clarity",
    "equipment material tool resource",
    "friend friendship trust",
    "mission purpose",
)


def _synonym_map() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for group in SYNONYM_GROUPS:
        stems = {stem(w) for w in group.split()}
        for s in stems:
            out.setdefault(s, set()).update(stems)
    return out


def query_tokens(query: str) -> list[str]:
    """The tokens of a query: as tokenize(), without the words about the source; each word twice, then its synonyms
    once (SYNONYM_GROUPS)."""
    words = tokenize(" ".join(w for w in re.findall(r"[\w’']+", query) if w.lower() not in QUERY_STOPWORDS))
    extra = sorted({syn for w in words for syn in SYNONYMS.get(w, ())} - set(words))
    return words + words + extra


SYNONYMS = _synonym_map()


def _indexed_text(chunk: dict) -> str:
    """What BM25 scores: the section heading (names the item, step or sign) and the passage."""
    return f"{chunk.get('section_heading') or ''} {chunk.get('text', '')}"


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
        bm25 = BM25Okapi([tokenize(_indexed_text(c)) for c in chunks]) if chunks else None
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


def _scores(chunks: list[dict], bm25: BM25Okapi, query: str, semantic: bool = True) -> tuple[list[float], bool]:
    """(scores, hybrid): the hybrid score on 0..1 when vectors are available and `semantic`, else BM25 alone."""
    from rag import embeddings

    tokens = query_tokens(query)
    raw = list(bm25.get_scores(tokens)) if tokens else [0.0] * len(chunks)
    vectors = embeddings.chunk_vectors({c["chunk_id"]: _indexed_text(c) for c in chunks}) if semantic else None
    q = embeddings.query_vector(query) if vectors else None
    if not q:
        return raw, False
    ideal = sum(bm25.idf.get(t, 0.0) * (bm25.k1 + 1) for t in tokens)
    lexical = [min(1.0, r / ideal) if ideal > 0 else 0.0 for r in raw]
    span = SIMILARITY_CEIL - SIMILARITY_FLOOR
    semantic = [min(1.0, max(0.0, (embeddings.cosine(q, vectors[c["chunk_id"]]) - SIMILARITY_FLOOR) / span))
                for c in chunks]
    return [BM25_WEIGHT * b + (1 - BM25_WEIGHT) * v for b, v in zip(lexical, semantic)], True


def _ranked(query: str, item_id: str | None, level: str | None, doc: str | None, k: int,
            include_overview: bool = False, semantic: bool = True) -> list[dict]:
    chunks, bm25 = _index()
    if bm25 is None:
        return []
    scores, hybrid = _scores(chunks, bm25, query, semantic)
    floor, relative = (MIN_HYBRID, HYBRID_RELATIVE) if hybrid else (0.0, MIN_RELATIVE_SCORE)
    if item_id:  # an item's own sections are about it by construction: none is left out for scoring lower
        floor, relative = 0.0, 0.0
    results = []
    for chunk, score in sorted(zip(chunks, scores), key=lambda pair: pair[1], reverse=True):
        if item_id and item_id not in chunk.get("item_ids", []):
            continue
        if level and level not in chunk.get("levels", []):
            continue
        if doc and chunk.get("doc") != doc:
            continue
        if chunk.get("kind") == "overview" and not include_overview:
            continue
        if score <= floor:  # no (or too little) retrieval evidence
            continue
        if results and score < relative * results[0]["score"]:
            break  # sorted by score: every later passage is weaker still
        results.append({**chunk, "score": round(float(score), 4)})
        if len(results) >= k:
            break
    return results


def search(query: str, item_id: str | None = None, level: str | None = None, doc: str | None = None,
           k: int = 5, include_overview: bool = False, semantic: bool = True) -> list[dict]:
    """Rank Gallup passages with full-corpus BM25, apply the filters, and apply the SPEC 11 fallback."""
    if not query or not query.strip() or k <= 0:
        return []
    results = _ranked(query, item_id, level, doc, k, include_overview, semantic)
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
