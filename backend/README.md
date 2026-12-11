# backend/

All Python: the FastAPI server, agents, guards, statistics and the data pipeline. Prompts and word lists are in `spec/`. A uv project; run every command from this folder (`cd backend`). Folder names follow SPEC 12.

| file | what it is |
| --- | --- |
| `config.py` | Settings, Demo Profile values and `# TBD` defaults; all paths (`data/`, `.env` at the repo root) |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python 3.13 dependencies (`uv sync`) and pytest settings |
| `api/` | HTTP endpoints the frontend calls |
| `core/` | Workflow state, database access, chat router, agent runner, fixed messages |
| `agents/` | The agents (SPEC v1.7 7: four, no Interface Agent) and their Pydantic output models |
| `tools/` | Code-only statistics, ranking and the tools a model may request |
| `guard/` | Input and output guards (SPEC 9) |
| `llm/` | GW Azure OpenAI client, FakeLLM, prompt loader |
| `rag/` | Gallup PDF retrieval (SPEC 11): BM25 and embeddings; index built by `rag/ingest.py` |
| `plan_followup_agent/` | Portable entry points of the Plan & Follow-up handoff (`extract_notes`, `review_summary`, `check_plan`) and an offline demo |
| `notifications/` | Where a real email or calendar sender would plug in; the app sends nothing itself |
| `pipeline/` | Dataset → cleaned layer → `data/app.db` |
| `scripts/` | One-off helper scripts |
| `tests/` | pytest suite (never calls the model) |
| `evals/` | Evaluation inputs and results (`results/run_log.csv`); never read by the app |

```bash
uv sync
uv run python pipeline/build_app_db.py   # build or reset data/app.db
uv run uvicorn api.main:app --reload --port 8000
uv run pytest -q
```
