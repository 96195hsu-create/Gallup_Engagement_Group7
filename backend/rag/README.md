# backend/rag/

Retrieval over the four Gallup PDFs (SPEC 11). Used by the cards (Results Analysis), the conversation kit (Coach)
and the chat tool `search_gallup_docs` (Orchestrator). Nothing here calls a model.

| file | what it is |
| --- | --- |
| `retriever.py` | BM25 search over local Gallup document chunks (heading + text, function words dropped, simple word forms), with Q12 item, level and document filters, a relative score cutoff, the overview only on request, the SPEC 11 fallback (item text + level name, no item filter, when fewer than 2 passages), an in-memory index cache, and `for_model()` (the fields a model may see) |
| `ingest.py` | Extracts and cleans text from the four Gallup PDFs, cuts it at the handouts' own sections (one chunk per item, step or sign), tags items from the structure, and saves the local `chunks.jsonl` index; rebuilds an index from an older version at start-up |
| `qa_service.py` | `retrieve_evidence()`: `search()` plus a second search merged by reciprocal rank fusion (the hierarchy, a named level, or the Conversation Outline); a question naming one item uses its filter; used by the chat tool `search_gallup_docs` |
| `sources/` | The PDFs themselves (git-ignored, © Gallup); see its README |
