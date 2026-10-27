# Code map (task 03, step 1.2)

Written before the Part A edits, 2026-10-19. Task 03 names old-layout paths (`data/build_app_db.py`, `Dataset/`,
`rag/sources/`, `docs/SPEC.md`); this table gives where they are now.

## Front end (Next.js, `frontend/`)

| screen | file |
| --- | --- |
| Home (Dashboard) | `frontend/app/page.tsx` |
| Survey overview | `frontend/app/overview/page.tsx` (charts: `frontend/components/ScoreHeatmap.tsx`, `frontend/components/charts.tsx`) |
| Step 1 Read the results | `frontend/app/results/page.tsx` |
| Step 2 Plan the meeting | `frontend/app/kit/page.tsx` |
| Step 5 Record what was agreed | `frontend/app/meeting/page.tsx` |
| Step 6 Track actions | `frontend/app/track/page.tsx` |
| Step 7 Review and decide | `frontend/app/review/page.tsx` |
| Score record | `frontend/app/scores/page.tsx` |
| Decision history | `frontend/app/history/page.tsx` |
| Shell: sidebar (steps 3 and 4 "Soon"), top bar, assistant drawer | `frontend/components/Sidebar.tsx`, `TopBar.tsx`, `AssistantDrawer.tsx` |
| API client and types | `frontend/lib/api.ts` (all calls go to `/api/*`, proxied to the back end by `frontend/next.config.ts`) |

## Back end (FastAPI, `backend/`)

| what | where |
| --- | --- |
| API routes | `backend/api/main.py`; JSON shapes built in `backend/api/views.py` |
| `/api/health` | `backend/api/main.py` `health()` |
| Messages catalog (SPEC 6.3) | `backend/core/messages.py`, served by `GET /api/messages` |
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
