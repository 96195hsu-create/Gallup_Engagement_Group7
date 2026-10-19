# Architecture

State of the Team Agent, GW DNSC 4289 Group 7. **All data are synthetic.**

## Stack (team decision 2026-10-14)

| layer | choice | why |
| --- | --- | --- |
| Frontend | Next.js 16 (App Router) + Tailwind, in `frontend/` | Four fixed screens with drafts/confirm, side panels and a persistent chat need app-like state; no Streamlit rerun model |
| API | FastAPI, in `backend/api/` | Thin JSON layer over the Python core; the frontend can be swapped without touching it |
| Chat orchestration | LangGraph `StateGraph`, in `backend/core/router.py` (SPEC 12 name) | Explicit, testable routing graph for the Orchestrator |
| Model | GW Azure OpenAI `gw-sb-07`, Responses API, `openai` SDK | Instructor's access guide; `responses.parse` with Pydantic schemas |
| Data pipeline | `backend/pipeline/` (Python + SQL), cleaned layer v1.0 | raw → cleaned → star/agg → agent DB, with checks; one command |
| Storage | SQLite `data/app.db` | Built from the cleaned layer; team-level data, app state, logs and later the RAG index |
| Env / packages | `uv` (Python 3.13), npm | |

SPEC v1.3 assumed Streamlit + plain Python (SPEC 10, 12, 14). Everything else in SPEC still applies.

## Data flow

```
data/raw/data (read-only) ─ pipeline/run_all.py ─▶ data/cleaned/engagement_clean.sqlite (cleaned + dim/fact/agg)
                                                └▶ data/cleaned/agent_readonly.sqlite (team level, n ≥ 5)
data/cleaned/engagement_clean.sqlite ─ pipeline/build_app_db.py ─▶ data/app.db (answer counts c1..c5, KPIs, app state)
```

## Request flow

Backend paths are relative to `backend/`.

```
Browser (Next.js, :3000)
   │  /api/*  (rewrite proxy in frontend/next.config.ts)
   ▼
FastAPI (:8000)  api/main.py
   ├─ GET  /teams/{id}/state|results|scores|history   → api/views.py  (code only, no model)
   ├─ POST /teams/{id}/actions/{action}                → core/state_machine.py  (the ONLY way cycles.step changes)
   │                                                      └─ may call an agent mode → draft
   └─ POST /teams/{id}/chat                            → core/router.py (LangGraph)
                                                          input_guard → classify → validate → handler → END

core/dispatch.py builds each agent's inputs from the DB and writes the draft it returns.
agents/*.py never touch the DB (AGENTS rule 3); they receive a ModeCall.

Agent mode (core/agent_runner.py):
   prompt (prompts/shared_rules.md + prompts/<agent>/<mode>.md)
   → llm.structured(schema=Pydantic model)      (llm/client.py: AzureLLM | FakeLLM)
   → guard/output.py validate_output            (numbers, placeholders, causes, citations, leaks)
   → retry once with failure reasons → fallback
   → agent_calls row (never the key or endpoint)

Numbers: tools/*.py (Decimal) → placeholders {{Q02.mean}} in model text → tools/placeholders.py fills them at display time.
```

## What the model can and cannot do

- It receives placeholders and qualitative facts (`tools/model_tools.py`), never raw statistics.
- It never sees `team_id`/`cycle_id`, never reads tables, never writes data, never moves the step.
- Its output is always a **draft**; only the manager's Confirm writes a **record**.

## Status

See `docs/log/PROGRESS.md` (phase gates) and `docs/log/SPEC_CONFORMANCE.md` (every SPEC section).
