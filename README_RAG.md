# RAG — Group 7

**Specification:** SPEC v1.8 (section 11; tools 8.2).
**Status:** retrieval complete; connected to the cards, the kit and the chat through the integration task.

## What it does

- Processes the four approved Gallup PDFs (`d01`–`d04`) into page-based chunks (`chunk_id` = `<doc>-p<page>-<n>`).
- BM25 over the whole corpus, then item / level / document filters (level ids `basic`, `individual`, `teamwork`,
  `growth`).
- SPEC 11 fallback inside `search()`: when an item filter returns fewer than 2 passages, search again with the query
  plus the item's level name and no item filter. Callers pass the item text as the query, so no local data file is
  needed.
- Index cache: rebuilt only when `chunks.jsonl` changes.
- `retrieve_evidence()` adds a hierarchy query with reciprocal rank fusion for "engagement levels / hierarchy"
  questions; the chat tool `search_gallup_docs` uses it.
- Models receive only `chunk_id`, `doc`, `title`, `page_or_section`, `text` (`retriever.for_model`).
- No model call in `rag/`. Gallup questions are answered by the Orchestrator chat (SPEC 6.1), which receives the
  passages from `retrieve_evidence()`.

## How to run

From `backend/`:

```bash
uv sync
uv run python rag/ingest.py      # needs the four PDFs in backend/rag/sources/
uv run pytest -q tests/test_rag.py tests/test_rag_qa.py
```

## Not done yet (team decision needed)

- Gallup website pages as extra sources (SPEC 11 "Later"; document list and permissions are [TBC]). Plan: a page list
  file with ids `w01`…, fetched once at ingest time into the git-ignored `sources/`, chunked like the PDFs with
  `source_url`; never fetched at run time; offline tests with a saved HTML fixture. Needs a SPEC 11 update first.
- Report how many passages each of Q01–Q12 gets on the real PDFs.
