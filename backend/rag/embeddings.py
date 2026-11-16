"""Embeddings for hybrid retrieval (SPEC 11: 0.5 BM25 + 0.5 `text-embedding-3-small`).

- Passage vectors live in the git-ignored `rag/vectors.json`, one per chunk, with a hash of the text it was made from.
  They are made on the first search that needs them (always after a button click or a chat send, AGENTS rule 7) or by
  `uv run python rag/ingest.py`, and remade only for passages whose text changed.
- Query vectors are cached in the git-ignored `rag/query_vectors.json` under a hash of the query, so the cards and the
  kit (whose queries are the fixed item texts) call the API once per item, ever. The question text is not stored.
- Every API call is logged in `agent_calls` (agent "rag", mode "embed": count of texts, tokens, latency; never text,
  key or endpoint host). 429 is retried twice with back-off (SPEC 10).
- No key, another endpoint, `LLM_MODE=fake` (tests) or a failed call: no vectors, and retrieval is BM25 alone, as before.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Protocol

RAG_DIR = Path(__file__).resolve().parent
VECTORS_FILE = RAG_DIR / "vectors.json"
QUERY_CACHE_FILE = RAG_DIR / "query_vectors.json"
QUERY_CACHE_MAX = 2000
BATCH = 64


class Embedder(Protocol):
    deployment: str

    def embed(self, texts: list[str]) -> list[list[float]] | None: ...


def _log(deployment: str, count: int, tokens: int, latency_ms: int, error: str | None) -> None:
    """One agent_calls row per API call. Never the texts."""
    try:
        from core.db import connect

        with connect() as con:
            con.execute("INSERT INTO agent_calls (ts, team_id, agent, mode, prompt_version, deployment, input_json, "
                        "output_json, latency_ms, tokens_in, tokens_out) VALUES (datetime('now'),NULL,'rag','embed',"
                        "NULL,?,?,?,?,?,0)",
                        (deployment, json.dumps({"texts": count}), json.dumps({"ok": error is None, "error": error}),
                         latency_ms, tokens))
    except Exception:  # logging never stops retrieval
        pass


class AzureEmbedder:
    def __init__(self, deployment: str):
        import config
        from openai import AzureOpenAI

        self.deployment = deployment
        self._client = AzureOpenAI(azure_endpoint=config.AZURE_OPENAI_ENDPOINT, api_key=config.api_key(),
                                   api_version=config.AZURE_OPENAI_API_VERSION, timeout=30)

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        import openai

        out: list[list[float]] = []
        for i in range(0, len(texts), BATCH):
            batch, start, attempts = texts[i:i + BATCH], time.monotonic(), 0
            while True:
                try:
                    r = self._client.embeddings.create(model=self.deployment, input=batch)
                    break
                except openai.RateLimitError:
                    attempts += 1
                    if attempts > 2:
                        _log(self.deployment, len(batch), 0, _ms(start), "RATE_LIMITED")
                        return None
                    time.sleep(2 ** attempts)
                except Exception as e:  # never the message: it could carry the endpoint
                    _log(self.deployment, len(batch), 0, _ms(start), type(e).__name__)
                    return None
            _log(self.deployment, len(batch), getattr(r.usage, "total_tokens", 0) or 0, _ms(start), None)
            out += [d.embedding for d in sorted(r.data, key=lambda d: d.index)]
        return out


def _ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)


_embedder: Embedder | None | bool = False  # False: not chosen yet


def get_embedder() -> Embedder | None:
    """The app's embedder, or None (BM25 alone)."""
    global _embedder
    if _embedder is False:
        import config

        name = config.AZURE_OPENAI_DEPLOYMENT_EMBED
        ok = config.LLM_MODE != "fake" and name and config.api_key() and config.endpoint_is_ours()
        _embedder = AzureEmbedder(name) if ok else None
    return _embedder or None


def set_embedder(embedder: Embedder | None) -> None:
    """Tests inject their own embedder (or None) here; the vector caches start empty."""
    global _embedder
    _embedder = embedder
    _memory.clear()


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(path)


_memory: dict[str, object] = {}


def chunk_vectors(texts: dict[str, str]) -> dict[str, list[float]] | None:
    """A vector for every chunk id ({chunk_id: indexed text}), made only for missing or changed texts. None when one
    is missing and cannot be made (no embedder, API failure)."""
    embedder = get_embedder()
    if embedder is None:
        return None
    key = (embedder.deployment, tuple(sorted((cid, text_hash(t)) for cid, t in texts.items())))
    if _memory.get("chunks_key") == key:
        return _memory["chunks"]  # type: ignore[return-value]
    stored = _read(VECTORS_FILE)
    items = stored.get("items", {}) if stored.get("deployment") == embedder.deployment else {}
    todo = [cid for cid, t in texts.items() if items.get(cid, {}).get("hash") != text_hash(t)]
    if todo:
        made = embedder.embed([texts[cid] for cid in todo])
        if made is None or len(made) != len(todo):
            return None
        items = {cid: items[cid] for cid in texts if cid in items and cid not in todo}
        items.update({cid: {"hash": text_hash(texts[cid]), "vector": v} for cid, v in zip(todo, made)})
        _write(VECTORS_FILE, {"deployment": embedder.deployment, "items": items})
    vectors = {cid: items[cid]["vector"] for cid in texts}
    _memory.update(chunks_key=key, chunks=vectors)
    return vectors


def query_vector(query: str) -> list[float] | None:
    """The query's vector, from the cache or one API call."""
    embedder = get_embedder()
    if embedder is None:
        return None
    key = text_hash(embedder.deployment + "\n" + query)
    cache: dict = _memory.get("queries") or _read(QUERY_CACHE_FILE)
    _memory["queries"] = cache
    if key in cache:
        return cache[key]
    made = embedder.embed([query])
    if not made:
        return None
    cache[key] = made[0]
    while len(cache) > QUERY_CACHE_MAX:
        cache.pop(next(iter(cache)))
    _write(QUERY_CACHE_FILE, cache)
    return made[0]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0
