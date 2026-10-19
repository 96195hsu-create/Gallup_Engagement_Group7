# State of the Team Agent — GW DNSC 4289 Group 7

> **Synthetic demo data only.** No real people, teams or Gallup client data.

Spec: [SPEC.md](SPEC.md) · Rules for coding agents: [AGENTS.md](AGENTS.md) · Status: [docs/PROGRESS.md](docs/PROGRESS.md)

## Setup (once, after cloning)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. Works on macOS, Linux and Windows.

Some files are not in Git. Add them yourself; nobody can create them for you.

| # | what | how | check |
| --- | --- | --- | --- |
| 1 | Dataset | Unzip `Dataset_v3.4.zip` (team drive) into the repo root. If you get `Dataset_v3.4/Dataset/`, move the inner `Dataset/` up one level. Delete `Dataset/dev/` (generator and answer key). | `Dataset/data/survey/survey_responses.csv` exists |
| 2 | Gallup PDFs | Copy the four PDFs (`01_…` to `04_…`, team drive) into `rag/sources/` | 4 PDFs in `rag/sources/` |
| 3 | `.env` | Copy `.env.example` to `.env`. Set `GW_AZURE_OPENAI_KEY` (group key from the private Teams message) and set `CANARY` to any random text | `uv run python scripts/smoke_azure.py` prints `ok` |
| 4 | Python packages | `uv sync` | `.venv/` exists |
| 5 | App database | `uv run python data/build_app_db.py`. It runs the cleaning pipeline (`cleaning/`, design in `docs/data/cleaned_layer_v1.0.md`), then builds the app database; run again to reset the demo | prints six `ok` checks; `data/app.db` exists |
| 6 | Web packages | `cd web`, then `npm install` | `web/node_modules/` exists |

Without step 3 the app still runs, but every model answer uses its fallback. Without steps 1 and 5 nothing runs.

## Run

In VS Code, open this folder and press **Cmd+Shift+B** (Windows/Linux: Ctrl+Shift+B). The "Start app" task starts the
backend and the frontend in two terminals; then open http://localhost:3000. "Run tests" and "Reset demo data" are under
Terminal → Run Task….

Without VS Code, start the backend and the frontend in two terminals, then open http://localhost:3000.

```bash
uv run uvicorn api.main:app --reload --port 8000
```

```bash
cd web
npm run dev
```

## Test

```bash
uv run pytest -q
```

Tests never call the model. Tests that need `Dataset/` skip when it is missing.
