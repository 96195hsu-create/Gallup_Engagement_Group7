# backend/rag/

Retrieval over the four Gallup PDFs (SPEC 11). Used by the cards (Results Analysis), the conversation kit (Coach)
and the chat tool `search_gallup_docs` (Orchestrator). Nothing here calls a model.

| file | what it is |
| --- | --- |
| `retriever.py` | BM25 search over local Gallup document chunks, with Q12 item, level and document filters, the SPEC 11 fallback (item text + level name, no item filter, when fewer than 2 passages), an in-memory index cache, and `for_model()` (the fields a model may see) |
| `ingest.py` | Extracts and cleans text from the four Gallup PDFs, creates page-based chunks with metadata, and saves the local `chunks.jsonl` index |
| `qa_service.py` | `retrieve_evidence()`: `search()` plus a second "engagement hierarchy" query merged by reciprocal rank fusion for hierarchy questions; used by the chat tool `search_gallup_docs` |
| `sources/` | The PDFs themselves (git-ignored, © Gallup); see its README |
