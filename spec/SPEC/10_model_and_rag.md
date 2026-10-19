> SPEC v1.3, section 10–11. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 10. LLM client (`llm/client.py`)

- The client uses `AzureOpenAI` from the `openai` package. It reads these environment settings: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION` (default `2024-10-21`), `AZURE_OPENAI_DEPLOYMENT_CHAT`, optional `AZURE_OPENAI_DEPLOYMENT_EMBED`, `CANARY`. `python-dotenv` loads them from `.env` or from `.streamlit/secrets.toml`, and both files are in `.gitignore`. Secrets never appear in code, prompts, logs or the UI.
- `model=` is the deployment name. The client asks for structured output with `response_format` `json_schema`, built from the Pydantic model. If that is rejected, it uses `json_object` plus Pydantic validation.
- Each call times out after 30 s. The client retries once on HTTP 429 or 5xx. A content-filter error or `finish_reason == "content_filter"` gives `CONTENT_FILTERED`. A missing deployment gives `MODEL_UNAVAILABLE` and the mode's fallback. The client never crashes.
- **Cache**: the client saves and reuses outputs only for `card_rationales`, `generate_kit`, `adjust_kit`, `extract_notes`, `plan_check_text`, `review_summary`, `screen_action`. The cache key is the sha256 of `agent|mode|prompt_version|deployment|canonical JSON of inputs`. Only outputs that pass the guard are cached. Regenerate skips the cache.
- The model is called only after a click or a chat send, never on a Streamlit rerun.
- `prompts/shared_rules.md` contains the literal `{{CANARY}}`, and the prompt loader replaces it with the value of `CANARY`.

## 11. Retrieval (RAG)

The app looks up and cites passages from these documents only:

| doc id | source |
| --- | --- |
| d01_hierarchy | 01_Gallup_Employee_Engagement_Hierarchy.pdf |
| d02_interpreting | 02_Interpreting_Your_Engagement_Results.pdf |
| d03_outline | 03_State_of_the_Team_Conversation_Outline.pdf |
| d04_five_signs | 04_Five_Signs_of_an_Effective_Team_Conversation.pdf |
| q12_summary | Gallup Q12 question summary page (TBD: PDF supplied by the team) |
| gallup_web_* | Gallup public pages saved as PDF (TBD: list and permission) |
| case_deck | Case study deck as PDF (TBD: supplied by the team) |

- The sources are only official Q12 materials, Gallup guidance and Gallup-published pages, plus the case deck. No third-party advice.
- `rag/ingest.py` reads the PDFs in `rag/sources/` with `pypdf` and splits them into paragraphs of 80 to 200 words, called chunks. Each chunk has `chunk_id` (`<doc>-p<page>-<n>`), `doc`, `title`, `publisher`, `page_or_section`, `section_heading`, `item_ids` (the Q-ids it mentions), `levels`, `source_url` and `retrieved_on`. The chunks are saved to `rag/chunks.jsonl`.
- `search_gallup_docs` filters by the `item_id`, `level` and `doc` it is given, then ranks chunks with BM25 (`rank-bm25`). If `AZURE_OPENAI_DEPLOYMENT_EMBED` is set, score = 0.5 · normalized BM25 + 0.5 · cosine. It returns the top k chunks (default 5).
