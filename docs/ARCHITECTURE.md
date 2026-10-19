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

```mermaid
flowchart LR
    raw[("data/raw/<br/>dataset v3.4 · read-only")] -->|"pipeline/run_all.py<br/>clean · star · agg · checks"| clean[("data/cleaned/<br/>engagement_clean.sqlite")]
    raw -.->|"same run"| agent[("data/cleaned/<br/>agent_readonly.sqlite<br/>team level, n ≥ 5")]
    clean -->|"pipeline/build_app_db.py"| app[("data/app.db<br/>answer counts c1..c5 · KPIs · app state")]

    classDef store fill:#F4F5F7,stroke:#9AA3AF,color:#1F2933
    classDef out fill:#E8F5EE,stroke:#2E7D57,stroke-width:1.5px,color:#14301F
    class raw,clean,agent store
    class app out
```

## Request flow

Backend paths are relative to `backend/`.

```mermaid
flowchart TD
    browser["Browser · Next.js :3000"] -->|"/api/* proxy"| api["FastAPI :8000<br/>api/main.py"]
    api -->|"GET state · results · scores · history"| views["api/views.py<br/>code only, never the model"]
    api -->|"POST a button action"| sm["core/state_machine.py<br/>the only place the step changes"]
    api -->|"POST a chat message"| router["core/router.py · LangGraph<br/>input guard → classify → validate → handler"]
    sm -->|"actions that need text"| dispatch["core/dispatch.py<br/>builds the agent input from the DB"]
    router --> dispatch
    dispatch --> runner["core/agent_runner.py"]
    runner --> prompt["prompts/<br/>shared_rules + agent/mode"]
    runner --> llm["llm/client.py<br/>Azure or FakeLLM"]
    llm --> guard{"guard/output.py<br/>validate_output"}
    guard -->|"fails: retry once,<br/>then fallback text"| runner
    guard -->|"passes"| draft["draft<br/>(written by code, never by the model)"]
    draft --> fill["tools/placeholders.py<br/>puts the real numbers in at display"]

    classDef ui fill:#FFFFFF,stroke:#C9D1DB,color:#1F2933
    classDef code fill:#F4F5F7,stroke:#9AA3AF,color:#1F2933
    classDef model fill:#EEF2FF,stroke:#4F5BD5,stroke-width:1.5px,color:#1E2457
    classDef safe fill:#E8F5EE,stroke:#2E7D57,stroke-width:1.5px,color:#14301F
    class browser ui
    class api,views,sm,router,dispatch,runner,fill code
    class prompt,llm model
    class guard,draft safe
```

Agents (`agents/*.py`) never touch the database (AGENTS rule 3): `core/dispatch.py` builds their inputs and writes the
draft they return. Every model call is logged in `agent_calls`, never with the key or endpoint. Numbers come from
`tools/*.py` (Decimal); the model writes placeholders such as `{{Q02.mean}}` instead.

## What the model can and cannot do

- It receives placeholders and qualitative facts (`tools/model_tools.py`), never raw statistics.
- It never sees `team_id`/`cycle_id`, never reads tables, never writes data, never moves the step.
- Its output is always a **draft**; only the manager's Confirm writes a **record**.

## Status

See `docs/log/PROGRESS.md` (phase gates) and `docs/log/SPEC_CONFORMANCE.md` (every SPEC section).
