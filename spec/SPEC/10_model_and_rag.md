> SPEC v1.7 (2026-10-22), section 10 Model client and limits, 11 Retrieval (RAG). Verbatim team text; do not reword.

## 10. Model client (`llm/client.py`) and limits

- **Resource.** Use GW's Azure OpenAI resource **`gw-sb-07` only**; endpoint `https://gw-sb-07.openai.azure.com/`. Never call or test another group's resource. If one is reachable, stop and tell the team so it can be reported to the instructor.
- **Key.**
  - The key comes **only** from the environment variable `GW_AZURE_OPENAI_KEY`.
  - It MUST NOT be written to any file (including `.env`), code, notebook, prompt, test fixture, log, `agent_calls`, commit, screenshot or API response.
  - `.env` (git-ignored) may hold non-secret settings only.
- **Health.** `/api/health` reports `llm: "azure"`, `deployment`, `key_present: true|false`, `min_n`, and nothing else about the connection.
- **Calling the model.**
  - Use the `openai` package: `AzureOpenAI(azure_endpoint=..., api_key=..., api_version=LLM_API_VERSION)` with the **Responses API**: `client.responses.create(model=LLM_DEPLOYMENT, input=..., max_output_tokens=1600, reasoning={"effort": "minimal"})`.
  - Step-screen modes add `text={"format": {"type": "json_schema", ...}}` with the mode's Pydantic schema and read `response.output_text`. If structured output is rejected, ask for JSON in the instructions and validate with Pydantic.
  - The chat sends `tools=[...]` (function calling) and loops over tool calls up to CHAT_MAX_TOOL_CALLS.
  - Never lower `max_output_tokens`; never send `temperature`.
  - **[TBC]**: the school's deployment is older, so first test that this API version, `reasoning: minimal` and function calling work (`scripts/smoke_azure.py`). Record the result in `docs/OPEN_ITEMS.md`.
- **Failures.** Never crash; with no key, every page works on fallbacks.
  - Empty `output_text` → wait briefly, retry once, then fallback.
  - HTTP 429 → back off, at most 2 retries.
  - 5xx → one retry.
  - Content filter → `CONTENT_FILTERED`.
  - Missing key → `MODEL_UNAVAILABLE` and the mode's fallback.
- **Usage limits** (`core/usage.py`), counted from `chat_turns`:
  - CHAT_LIMIT_PER_MANAGER_HOUR messages per manager per rolling hour;
  - CHAT_LIMIT_PER_TEAM_DAY per team per calendar day.
  - Buttons on step screens are not counted [TBC].
- **Saving tokens** (the GW quota is small):
  - call the model only on a button press or a sent message;
  - reuse saved step-screen outputs instead of regenerating them;
  - send only the needed fields from tool results, at most 3 retrieval passages, the table descriptions and 4 turns of history;
  - log `tokens_in` / `tokens_out` for every call.
- **Embeddings** (Demo 1): deployment `text-embedding-3-small`.
- **Tests and CI** never call the model; they use `FakeLLM` (canned JSON and tool calls per mode, including bad outputs).
- `prompts/shared_rules.md` contains the literal `{{CANARY}}`; the prompt loader substitutes the `CANARY` setting (2.4).

## 11. Retrieval (RAG)

**Documents.**
- Version 1: BM25 (`rank-bm25`) over the four Gallup handouts in the git-ignored `rag/sources/`. Doc ids:
  - `d01` = `01_Gallup_Employee_Engagement_Hierarchy.pdf`
  - `d02` = `02_Interpreting_Your_Engagement_Results.pdf`
  - `d03` = `03_State_of_the_Team_Conversation_Outline.pdf`
  - `d04` = `04_Five_Signs_of_an_Effective_Team_Conversation.pdf`
- Hybrid scoring 0.5 BM25 + 0.5 `text-embedding-3-small` (built 2026-11-16; one version of the app, no Demo 0 / Demo 1 split). Without a key the app uses BM25 alone.
- Later: the Q12 item summary pages and Gallup public pages (the final list and permissions are [TBC]; a team member owns it).

**Ingest.** `rag/ingest.py` (`pypdf`) cuts each handout at its own sections: one chunk per item, per outline step and per sign. Each item's section is one whole chunk, however short, so one item's guidance is never cut in two or shared with another item. A section over 200 words is split at sentence or bullet boundaries. The page that lists all 12 items gets every level and no item. Each chunk has:
- `chunk_id` (`<doc>-p<page>-<n>`, for example `d03-p2-1`);
- `doc`, `title`, `publisher`, `page_or_section`, `section_heading`;
- `item_ids`, `levels`;
- `source_url`, `retrieved_on`;
- `kind` (`item`, `overview` or `section`).

Chunks are saved to `rag/chunks.jsonl`.

**Passages per use.**

| use | passages |
| --- | --- |
| cards | 3 per item |
| kit | 3 per ticked item, plus 2 from d03 for the agenda |
| chat | 3 |
| plan check (Demo 1) | d04, as needed |

When fewer than 2 passages come back for an item, search again with the item text + level name and no item filter.

**Rules.**
- An empty `rag/sources/` → retrieval returns `[]`, and everything else still works.
- Use only Gallup materials. No third-party advice is presented as Gallup guidance.
- Survey numbers come from tools and Gallup statements from passages; the two are never mixed. No Gallup data API is used.
- When nothing relevant is found, say the documents don't cover it. Never fill in from the model's own knowledge.
