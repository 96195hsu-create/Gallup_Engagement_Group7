# RAG — Group 7

**Specification:** SPEC v1.7 (section 11; tools 8.2).
**Status:** retrieval complete; connected to the cards, the kit and the chat through the integration task.

## What it does

- Processes the four approved Gallup PDFs (`d01`–`d04`) into chunks that follow the handouts' own sections
  (`chunk_id` = `<doc>-p<page>-<n>`; rebuilt 2026-11-15, `INGEST_VERSION` 2):
  - each item's explanation (d01 p2) and each item's discussion questions (d03 p2) are one chunk, tagged with that
    item only; the outline steps (d03 p1) are packed whole into two chunks; the five signs (d04) and the d02 headings
    are one chunk each;
  - the hierarchy page (d01 p1) lists all 12 items: it is `kind: "overview"`, tagged with every level and no item;
  - "Q12" naming the survey ("Q12 survey", "Q12®") is not item 12; "Q01-Q06" tags levels only;
  - layout noise is dropped and letter-spacing artifacts repaired ("T eam", "Q¹²").
- BM25 over the whole corpus (section heading + text; function words dropped, simple word forms matched), then item /
  level / document filters (level ids `basic`, `individual`, `teamwork`, `growth`). A passage under 25% of the best
  score for the same search is left out. The overview is returned only for questions about the levels.
- SPEC 11 fallback inside `search()`: when an item filter returns fewer than 2 passages, search again with the query
  plus the item's level name and no item filter. Callers pass the item text as the query, so no local data file is
  needed.
- Index cache: rebuilt only when `chunks.jsonl` changes.
- `retrieve_evidence()` (the chat tool `search_gallup_docs`) adds a second search merged by reciprocal rank fusion:
  the hierarchy for questions about the levels (the hierarchy page first), the named level ("basic needs"), or the
  Conversation Outline for how to open or run the conversation. A question naming one item uses that item's filter;
  a question naming the State of the Team conversation is searched in d03 and d04 without that name.
- Query words get a few synonyms (`SYNONYM_GROUPS`); the manager's own words count twice.
- An index built by an older ingest is rebuilt at start-up when the PDFs are there (`ensure_index`).
- Hybrid scoring (SPEC 11, `rag/embeddings.py`): 0.5 BM25 + 0.5 `text-embedding-3-small` on an absolute 0..1 scale,
  so a passage that says the same thing in other words is found, and a question the handouts do not cover scores low
  everywhere. Passage vectors are made on the first search that needs them and kept in `rag/vectors.json`; query
  vectors are cached under a hash in `rag/query_vectors.json` (both git-ignored). Each API call is logged in
  `agent_calls` (agent `rag`). Without a key, or in tests, retrieval is BM25 alone.

## Retrieval quality (Evaluation 3.5 queries, k = 3)

| | before (2026-11-15) | after |
| --- | --- | --- |
| M-08 items with at least 2 passages before the fallback | 12/12 | 12/12 |
| M-09 fallback used | 0/12 | 0/12 |
| Item passages that are about the item | judge: the hierarchy page in 12 of 12 items; Q05 cut in two; Q12 1 of 3 | 24 of 24 (each item: its explanation and its questions) |
| Chat questions C1–C5 | judge 9/15 | judge 14/14 (with embeddings, C5 gets 3 passages instead of 1) |
| Kit agenda (d03, 2 passages) | outline intro + Q01 questions | the whole 4-step outline |
| M-10 precision@3 (`evals/rag_judge.py`, gpt-5.4, same rubric) | 0.61 (31/51) | 1.00 (38/38), BM25 + embeddings |

"After" was judged on 2026-11-16 with the evaluation's own judge script; the sheets are in the git-ignored
`data/eval/` (`rag_relevance_2026-11-16_judged.csv`), and `evals/results/` was left as the evaluation recorded it.
Rounds: 0.94 after the rebuild; 1.00 with synonyms (below); 0.95 with embeddings everywhere (C3 1/3 again); 1.00 with
BM25 alone inside d03/d04, where every passage has the same topic. The synonym round (C3 "How should I open the State
of the Team conversation?" was 1/3) added a small synonym list ("open" ~ "approach", "recognize" ~ "recognition"; the manager's own
words count twice) and, when a question names the State of the Team conversation, a search of d03 and d04 with the
rest of its words, since that name is in every passage of both handouts.
Item searches now return 2 passages instead of 3: the third was always another item's text or the hierarchy page.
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

## Limits, and what could come next

- Gallup website pages as extra sources (SPEC 11 "Later"; document list and permissions are [TBC]). Not part of the final version. Plan: a page list
  file with ids `w01`…, fetched once at ingest time into the git-ignored `sources/`, chunked like the PDFs with
  `source_url`; never fetched at run time; offline tests with a saved HTML fixture. Needs a SPEC 11 update first.
- The four handouts are small and all about engagement, so a question they do not cover (remote work) can still
  bring passages that share its common words; the chat then says the documents don't cover it (SPEC 11).
