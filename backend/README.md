# backend/

All Python: the FastAPI server, agents, guards, statistics and the data pipeline. A uv project; run every command from this folder (`cd backend`). Folder names follow SPEC 12.

| file | what it is |
| --- | --- |
| `config.py` | Settings, Demo Profile values and `# TBD` defaults; all paths (`data/`, `.env` at the repo root) |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python 3.13 dependencies (`uv sync`) and pytest settings |
| `api/` | HTTP endpoints the frontend calls |
| `core/` | Workflow state, database access, chat router, agent runner, fixed messages |
| `agents/` | The five agents (SPEC 7) and their Pydantic output models |
| `tools/` | Code-only statistics, ranking and the tools a model may request |
| `guard/` | Input and output guards (SPEC 9) |
| `llm/` | GW Azure OpenAI client, FakeLLM, prompt loader |
| `prompts/` | Prompt text per agent and mode |
| `rag/` | Gallup PDF retrieval (SPEC 11) |
| `pipeline/` | Dataset → cleaned layer → `data/app.db` |
| `scripts/` | One-off helper scripts |
| `tests/` | pytest suite (never calls the model) |

```bash
uv sync
uv run python pipeline/build_app_db.py   # build or reset data/app.db
uv run uvicorn api.main:app --reload --port 8000
uv run pytest -q
```
