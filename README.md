# EnvolAI (State of the Team Agent) — GW DNSC 4289 Group 7

> **Synthetic demo data only.** No real people, teams or Gallup client data.

A manager-facing web app that turns one team's Gallup Q12 results into a team conversation, a few owned commitments
and regular check-ins. Code computes every number; the language model only understands requests and writes wording.

How we work: [WORKFLOW.md](WORKFLOW.md) · What the team edits: [spec/](spec/) · Rules for coding agents: [AGENTS.md](AGENTS.md) · Status: [docs/log/PROGRESS.md](docs/log/PROGRESS.md)

## How we work

**[WORKFLOW.md](WORKFLOW.md)** — the one place that says how a change gets into the app: you edit a document, a coding
agent writes the tests and code, a teammate reviews and merges. **Everything the team edits is in [`spec/`](spec/)**;
nothing outside it needs a teammate's hands.

## Where is …?

How one AI answer is put together, and where each part lives:

![How one AI answer is put together](docs/diagrams/ai-answer.svg)

| question | where | status |
| --- | --- | --- |
| **System prompt** | Two files sent together as the model's instructions: `spec/prompts/shared_rules.md` (rules for every AI call) + `spec/prompts/<agent>/<mode>.md` (one job). `backend/llm/prompt_loader.py` joins them; `backend/llm/client.py` sends them. For the evaluation only, `PROMPT_SET=baseline-1` sends one prompt with every mode's file instead (single-prompt baseline, Evaluation v5.1, 3.2). Which button runs which prompt: [spec/prompts/README.md](spec/prompts/README.md) | 5 job prompts in use (`results_analysis/card_rationales.md`, `coach/generate_kit.md`, `plan_followup/extract_notes.md`, `plan_followup/review_summary.md`, `orchestrator/chat.md`); `shared_rules.md` and every "Must not" section still to be written by the team |
| **What the AI is given** (the input) | Step screens: a JSON message built by code from the database in `backend/core/dispatch.py`, with placeholders such as `{{Q02.mean}}`, never raw numbers. Chat: the message (names replaced), the last 4 turns, the step, page and this cycle's items (`backend/core/chat_service.py`), then tool results the model asks for (`backend/tools/chat_tools.py`) | in use |
| **RAG** | The four Gallup PDFs in `backend/rag/sources/` (git-ignored; copy them from the team drive). Search: `backend/rag/retriever.py`, BM25 as in `spec/SPEC/10_model_and_rag.md`. The back end builds the index at start-up (and rebuilds one from an older version); by hand: `uv run python rag/ingest.py` (from `backend/`; details in [README_RAG.md](README_RAG.md)) | BM25 over d01–d04, one chunk per item, step or sign; used by the cards, the kit and the chat. Without the index, search returns nothing and every page still works |
| **SQL** | Tables of the app database: `backend/pipeline/app_schema.sql`, explained in `backend/pipeline/data_dictionary.md`. Data cleaning: `backend/pipeline/02–05_*.sql`. Queries the app runs: fixed SQL inside the Python in `backend/core/` and `backend/api/views.py` | Chat (task 04): the model may write one SELECT (`sql_sandbox`, `backend/tools/chat_tools.py` → `backend/tools/sql_tool.py`). It runs only in an in-memory copy of the session team's rows of `data/agent.db` (`backend/tools/sandbox.py`): SELECT only, sandbox tables only, 100 rows, 1 s. `data/agent.db` is built by `backend/pipeline/build_agent_db.py`. Everything else reads the database with fixed SQL in code |
| **The database** | `data/app.db` on your computer, built by `backend/pipeline/build_app_db.py`; `data/agent.db` (read-only, for the chat tools), built from it by `backend/pipeline/build_agent_db.py` | Both in use (task 03 B1) |
| **Model, endpoint, key** | Key only in the environment variable `GW_AZURE_OPENAI_KEY` (never in `.env` or any file). Deployment (`gpt-5.4`), API version, reasoning effort: `backend/config.py`. The call itself: `backend/llm/client.py` (step screens), `backend/llm/chat_client.py` (chat, function calling) | in use |
| **Agents and the orchestrator** | Four agents in `backend/agents/`; the Orchestrator chat (`agents/orchestrator.py`, team handoff 2026-10-26) is wired to the API by `backend/core/chat_service.py` | All four in use: Orchestrator `chat`, Results Analysis `card_rationales`, Coach `generate_kit`, Plan & Follow-up `extract_notes` and `review_summary` (task 06) |
| **Guardrails** | Code: `backend/guard/` (step screens: `output.py`; chat: `chat_output.py`). Word lists: `spec/word_lists/` | in use; word lists still to be written by the team |
| **Log of every AI call** | Table `agent_calls` in `data/app.db` (never holds the key) | in use |
| **AI without a key** (tests, offline demo) | `backend/llm/fake_responses.py`, turned on by `LLM_MODE=fake` | in use |
| **Embeddings** | `text-embedding-3-small` on gw-sb-07: `backend/rag/embeddings.py`; vectors in the git-ignored `backend/rag/vectors.json` and `query_vectors.json` | Hybrid 0.5 BM25 + 0.5 embeddings (SPEC 11); made on the first search that needs them; without a key, BM25 alone |
| **Screens** | `frontend/app/<screen>/page.tsx`; what each shows: `spec/ui_reference.md`; how a manager uses them: [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | in use |

## Where things are

Every folder has its own `README.md` that lists what each file in it is for.

| folder | what it holds |
| --- | --- |
| [`spec/`](spec/) | **What the team edits**: the spec, UI rules and designs, data design, open decisions, AI prompts, word lists, task files |
| [`backend/`](backend/) | All Python (uv project): FastAPI server, agents, guards, statistics, data pipeline, tests |
| [`frontend/`](frontend/) | Next.js web app; shows what the backend formatted |
| [`data/`](data/) | Local data, git-ignored: the dataset you add, the cleaned layer and `app.db` |
| [`docs/`](docs/) | Explanations and records kept by the coding agents: architecture, diagrams, logs, received references |
| `.github/` | CI: backend tests and frontend check on every push and pull request |
| `.claude/` | Claude Code settings: preview servers (`launch.json`) and installed skills |
| `.vscode/` | VS Code tasks (Start app, Check before release, Run tests, Reset demo data) |

Root files: `WORKFLOW.md` (how we work), `AGENTS.md` (binding rules for coding agents), `CLAUDE.md` (points Claude Code
to `AGENTS.md`), `.env.example` (template for your `.env`).

## Setup (once, after cloning)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. Works on macOS, Linux and Windows.

Some files are not in Git. Add them yourself; nobody can create them for you.

| # | what | how | check |
| --- | --- | --- | --- |
| 1 | Dataset | Unzip `State_of_the_Team_data_package_v3.5.zip` (team drive). Copy its `1_raw/data/` to `data/raw/data/` (and, for Part B, the package folders to `data/raw/package/`). Never copy a `dev/` folder | `data/raw/data/business/kpi_definitions.csv` exists |
| 2 | Gallup PDFs | Copy the four PDFs (`01_…` to `04_…`, team drive) into `backend/rag/sources/` | 4 PDFs there |
| 3 | Key and `.env` | Put the group key in your shell, never in a file of this repo: add `export GW_AZURE_OPENAI_KEY="your_key"` to `~/.zshrc` and open a new terminal (AGENTS rule 12). Copy `.env.example` to `.env` for the non-secret settings only, and set `CANARY` to any random text | `echo ${GW_AZURE_OPENAI_KEY:+set}` prints `set`; `uv run python scripts/smoke_azure.py` (in `backend/`) prints `ok`; `failed: RATE_LIMITED` means the group's GW quota is used up for now (try later), `failed: AUTH_ERROR` a wrong key |
| 4 | Python packages | `cd backend`, then `uv sync` | `backend/.venv/` exists |
| 5 | App database | In `backend/`: `uv run python pipeline/build_app_db.py`. It runs the cleaning pipeline, then builds the app database; run again to reset the demo. New columns are added to an existing database on their own | prints six `ok` checks; `data/app.db` exists |
| 6 | Web packages | `cd frontend`, then `npm install` | `frontend/node_modules/` exists |

Without step 3 the app still runs, but every model answer uses its fallback. Without steps 1 and 5 nothing runs.

**Moving from the old layout** (before 2026-10-19): after pulling, move your local files once, from the repo root:
`mv Dataset data/raw`, `mv rag/sources/*.pdf backend/rag/sources/`, then delete the old `.venv/`, `cleaned/` and
`web/` folders if they are still there, and redo steps 4–6.

## Run

In VS Code, open this folder and press **Cmd+Shift+B** (Windows/Linux: Ctrl+Shift+B). The "Start app" task starts the
backend and the frontend in two terminals; then open http://localhost:3000. "Check before release", "Run tests"
and "Reset demo data" are under Terminal → Run Task….

Without VS Code, start the backend and the frontend in two terminals, then open http://localhost:3000.

```bash
cd backend && uv run uvicorn api.main:app --reload --port 8000
```

```bash
cd frontend && npm run dev
```

## Test

```bash
cd backend && uv run pytest -q
```

Tests never call the model. Tests that need `data/raw/` skip when it is missing.
