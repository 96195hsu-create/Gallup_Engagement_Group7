# Code map (task 03, step 1.2)

Started 2026-10-19; baselines and "before task 03" notes are from that time. Task 03 names old-layout paths (`data/build_app_db.py`, `Dataset/`,
`rag/sources/`, `docs/SPEC.md`); this table gives where they are now.

## Front end (Next.js, `frontend/`)

| screen | file |
| --- | --- |
| Home (Dashboard) | `frontend/app/page.tsx` |
| Survey overview | `frontend/app/overview/page.tsx` (charts: `frontend/components/ScoreHeatmap.tsx`, `frontend/components/charts.tsx`) |
| Step 1 Read the results | `frontend/app/results/page.tsx` |
| Step 2 Plan the meeting | `frontend/app/kit/page.tsx` |
| Step 3 Invite the team, step 4 Gather input | `frontend/app/invite/page.tsx`, `frontend/app/input/page.tsx` |
| Pages the team opens from a link | `frontend/app/form/page.tsx` (before the meeting), `frontend/app/check/page.tsx` (at the review) |
| Step 5 Record what was agreed | `frontend/app/meeting/page.tsx` |
| Step 6 Track actions | `frontend/app/track/page.tsx` |
| Step 7 Review and decide | `frontend/app/review/page.tsx` |
| Score record | `frontend/app/scores/page.tsx` |
| Decision history | `frontend/app/history/page.tsx` |
| Finished cycle, Cycle summary | `frontend/app/done/page.tsx`, `frontend/app/summary/page.tsx` |
| Sign in, About, Metrics | `frontend/app/login/page.tsx`, `about/page.tsx`, `metrics/page.tsx` |
| Shell: sidebar (with Close or delete this cycle), top bar, assistant drawer | `frontend/components/Sidebar.tsx`, `TopBar.tsx`, `AssistantDrawer.tsx` |
| Part icons, status colors | `frontend/components/RouteMap.tsx`, `STATUS_TONE` in `ui.tsx` |
| API client and types | `frontend/lib/api.ts` (all calls go to `/api/*`, proxied to the back end by `frontend/next.config.ts`) |

## Back end (FastAPI, `backend/`)

| what | where |
| --- | --- |
| API routes | `backend/api/main.py`; JSON shapes built in `backend/api/views.py` |
| `/api/health` | `backend/api/main.py` `health()` |
| Messages catalog (SPEC 6.4) | `backend/core/messages.py`, served by `GET /api/messages` |
| Chat | `POST /api/teams/{team_id}/chat` → `backend/core/chat_service.py` → `backend/agents/orchestrator.py` (tools: `backend/tools/chat_tools.py`; check: `backend/guard/chat_output.py`) |
| Meeting notes upload | none before task 03 (the browser read `.txt` only); added in A4 |
| Survey data | `GET /api/teams/{id}/results`, `/scores`, `/history`, `/state` |
| Button actions (SPEC 5.2) | `POST /api/teams/{id}/actions/{action}` → `backend/core/state_machine.py` |
| Constants (MIN_N, thresholds, model settings) | `backend/config.py` (`MIN_N` was 5 before A1) |
| MIN_N checks | `backend/core/results.py` (`check_min_n`, `team_results`) |
| Database | `data/app.db`, built by `backend/pipeline/build_app_db.py` from `data/raw/` (old `Dataset/`); schema `backend/pipeline/app_schema.sql` |
| Gallup PDFs | `backend/rag/sources/` (old `rag/sources/`), git-ignored |
| Model client | `backend/llm/client.py` (`FakeLLM` in `backend/llm/fake_responses.py`) |

## Favourite view

Before task 03: kept in the browser only (`localStorage` key `sota.overview.favourite`, in
`frontend/app/overview/page.tsx`), one favourite for all teams. A5 moves it to the back end table `team_view_prefs`.

## Baseline (before Part A)

- `cd backend && uv run pytest -q`: 90 passed, 1 failed. The failure is `tests/test_readmes.py`, caused only by the
  old-layout leftover folders `web/` and `cleaned/` at the repo root (git-ignored output that the layout change left
  behind; delete them locally). No product test failed.
- `cd frontend && npm run check`: passes.
- Dev servers: back end on port 8000 (`/api/health` 200), front end on port 3000 (200). Azure mode with a key present.
- Demo team in the UI: Support Center - Evening (`T006`). No "Juniper" in the front end or back end code.

## Agent handoffs (task 06, 2026-10-27)

What exists after the merge. Removed earlier (2026-10-26) and not brought back: `core/router.py`, `tools/executor.py`,
`guard/chat_check.py`; `5_app_integration/sql_tool.py` is `backend/tools/sql_tool.py` here (`config.SQL_TOOL_PATH`).

| piece | where | exports / role |
| --- | --- | --- |
| Chat (one stack) | `core/chat_service.py` → `agents/orchestrator.py`; `tools/chat_tools.py`; `guard/chat_output.py`; `core/usage.py`; `llm/chat_client.py` (function calling) | `chat_service.chat`; `orchestrator.chat`, `strip_citations`; `ChatTools`, `AgentData`, `excerpt`; `check_chat_answer`; `check_usage` |
| SQL sandbox | `tools/sql_tool.py` → `tools/sandbox.py` | `answer_query` |
| RAG | `rag/retriever.py`, `rag/qa_service.py`, `rag/ingest.py` | `search`, `for_model`, `LEVEL_NAMES`; `retrieve_evidence` (chat); index `rag/chunks.jsonl` (git-ignored) |
| Results Analysis | `agents/results_analysis.py`; `core/dispatch.write_cards` | `card_rationales`, `picks_from_view`, `card_chunks`, `history_from_agent_db`, `history_for_model` |
| Conversation Coach | `agents/coach.py`; `core/dispatch.write_kit`; `GET /api/teams/{id}/kit` (`views.kit`) | `generate_kit`, `kit_chunks`, `minutes_options` |
| Plan & Follow-up | `agents/plan_followup.py`; `core/dispatch.organize_notes`, `draft_review_summary`; `tools/plan_check.py`, `tools/evidence.py`, `tools/reminders.py` | `extract_notes`, `review_summary`, `contract_failures`; `check_plan`; `kpi_evidence`, `model_view`; `schedule` |
| Step 5–7 actions | `core/state_machine.py` | `generate_kit`, `organize_notes`, `save_meeting_draft`, `confirm_meeting`, `update_progress`, `reminder_settings`, `open_review`, `save_review_draft`, `draft_review_summary`, `confirm_review` |
| Step 5–7 data | `GET /api/teams/{id}/meeting`, `/track`, `/review` (`api/views.py`) | drafts, members, commitments, reminder previews, review evidence |
| Guard hook | `guard/output.py` | `GuardContext.extra_checks` (agent contracts get the one regeneration), `not_english` |
| KPI change rule | `tools/stats.kpi_change` (moved from `api/views.py`) | used by the Survey overview and the review evidence |
| Settings | `config.py` | `AGENT_DB`, `KIT_MINUTES_OPTIONS` (20, 30, 45, 60), `KIT_DEFAULT_MINUTES`, `RAG_K_CARD` / `RAG_K_KIT_ITEM` / `RAG_K_KIT_AGENDA` / `RAG_K_CHAT`, `REASONING_EFFORT`, `endpoint_is_ours()` |
| Steps 3–4 (optional) | `core/team_input.py`; `GET /invite`, `/input`, `/form`, `POST /form`; pages `app/invite`, `app/input`, `app/form` | `invite_view`, `form_view`, `submit_response`, `requirements`, `ACTIONS` |
| Stage, Edit and reconciliation (task 07) | `core/state_machine.py` | `stage`, `_set_stage`, `_edit_meeting`, `_edit_tracking`, `_edit_review`, `_cancel_edit`, `_confirm_meeting`, `_new_record` |
| Step rules (screens) | `frontend/lib/flow.ts`, `frontend/components/flow.tsx` | `FLOW`, `useStep`, `LockedStep`, `StepBanner`, `useUnsaved`; examples in `components/previews.tsx` |
| Tables | `pipeline/app_schema.sql` | `carryovers` commitments a closed cycle passes on, written by the end of a cycle and the carry-over choice |

Baseline before task 06: `cd backend && uv run pytest -q` → 225 passed; `cd frontend && npm run check` passes.
