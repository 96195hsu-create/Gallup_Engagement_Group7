> SPEC v1.5 (2026-10-19), section 10, 11, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 10. LLM client (`llm/client.py`)

- `openai` package, `AzureOpenAI`. Environment: `AZURE_OPENAI_ENDPOINT`, `GW_AZURE_OPENAI_KEY` (the instructor's name; read first) or `AZURE_OPENAI_API_KEY` (fallback), `AZURE_OPENAI_API_VERSION` (default `2024-10-21`), `AZURE_OPENAI_DEPLOYMENT_CHAT`, optional `AZURE_OPENAI_DEPLOYMENT_EMBED`, `CANARY`. Loaded with `python-dotenv` from `.env` or from `.streamlit/secrets.toml`; both in `.gitignore`. Secrets never appear in code, notebooks, prompts, logs, commits, screenshots or the UI. With no key, every screen still works and model boxes use their fallbacks. The repository MUST be private; agents MUST NOT read `Dataset/dev/`; Gallup PDFs live in the git-ignored `rag/sources/`.
- `model=` is the deployment name. Structured output via `response_format` `json_schema` from the Pydantic model; if rejected, `json_object` plus Pydantic validation.
- Timeout 30 s; one retry on HTTP 429 or 5xx. Content-filter error or `finish_reason == "content_filter"` → `CONTENT_FILTERED`. Missing deployment → `MODEL_UNAVAILABLE` (and the mode's fallback). Never crash.
- **Cache** only for `card_rationales`, `generate_kit`, `adjust_kit`, `extract_notes`, `plan_check_text`, `review_summary`. Key = sha256 of `agent|mode|prompt_version|deployment|canonical JSON of inputs`. Only guard-passing outputs are cached. Regenerate bypasses the cache.
- Models are called only after a click or a chat send, never on a Streamlit rerun.
- `prompts/shared_rules.md` contains the literal `{{CANARY}}`; the prompt loader substitutes `CANARY`.

## 11. Retrieval (RAG)

| doc id | source |
| --- | --- |
| d01_hierarchy | 01_Gallup_Employee_Engagement_Hierarchy.pdf |
| d02_interpreting | 02_Interpreting_Your_Engagement_Results.pdf |
| d03_outline | 03_State_of_the_Team_Conversation_Outline.pdf |
| d04_five_signs | 04_Five_Signs_of_an_Effective_Team_Conversation.pdf |
| q12_summary | Gallup Q12 question summary page (TBD: PDF supplied by the team) |
| gallup_web_* | Gallup public pages saved as PDF (TBD: list and permission) |
| case_deck | Case study deck as PDF (TBD: supplied by the team) |

- Only official Q12 materials, Gallup guidance and Gallup-published pages, plus the case deck. No third-party advice.
- `rag/ingest.py`: `pypdf` on PDFs in `rag/sources/`; paragraphs of 80 to 200 words. Each chunk: `chunk_id` (`<doc>-p<page>-<n>`), `doc`, `title`, `publisher`, `page_or_section`, `section_heading`, `item_ids` (Q-ids mentioned), `levels`, `source_url`, `retrieved_on`. Save `rag/chunks.jsonl`.
- `search_gallup_docs`: filter by given `item_id`, `level`, `doc`; rank with BM25 (`rank-bm25`); if `AZURE_OPENAI_DEPLOYMENT_EMBED` is set, score = 0.5 · normalized BM25 + 0.5 · cosine. Top k (default 5).
