# Architecture

State of the Team Agent, GW DNSC 4289 Group 7. **All data are synthetic.**

## Stack (team decision 2026-10-14)

| layer | choice | why |
| --- | --- | --- |
| Frontend | Next.js 16 (App Router) + Tailwind, in `frontend/` | Four fixed screens with drafts/confirm, side panels and a persistent chat need app-like state; no Streamlit rerun model |
| API | FastAPI, in `backend/api/` | Thin JSON layer over the Python core; the frontend can be swapped without touching it |
| Chat orchestration | Plain Python: `backend/core/chat_service.py` runs `backend/agents/orchestrator.py` (the team's Orchestrator handoff, 2026-10-26); LangGraph removed | A tool loop with at most 3 calls needs no framework; every step is tested offline |
| Model | GW Azure OpenAI `gw-sb-07`, Responses API, `openai` SDK | Instructor's access guide; `responses.parse` with Pydantic schemas |
| Data pipeline | `backend/pipeline/` (Python + SQL), cleaned layer v1.0 | raw → cleaned → star/agg → agent DB, with checks; one command |
| Storage | SQLite `data/app.db` | Built from the cleaned layer; team-level data, app state, logs and later the RAG index |
| Env / packages | `uv` (Python 3.13), npm | |

SPEC v1.3 assumed Streamlit + plain Python (SPEC 10, 12, 14). Everything else in SPEC still applies.

## Data flow

![Data flow](diagrams/data-flow.svg)

## Request flow

Backend paths are relative to `backend/`.

![Request flow](diagrams/request-flow.svg)

Agents (`agents/*.py`) never touch the database (AGENTS rule 3): `core/dispatch.py` builds their inputs and writes the
draft they return. Every model call is logged in `agent_calls`, never with the key or endpoint. Numbers come from
`tools/*.py` (Decimal); the model writes placeholders such as `{{Q02.mean}}` instead.

## What the model can and cannot do

- It receives placeholders and qualitative facts (`tools/model_tools.py`), never raw statistics.
- It never sees `team_id`/`cycle_id`, never reads tables, never writes data, never moves the step.
- Its output is always a **draft**; only the manager's Confirm writes a **record**.

## Status

See `docs/log/PROGRESS.md` (phase gates) and `docs/log/SPEC_CONFORMANCE.md` (every SPEC section).
