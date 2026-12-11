# EnvolAI (State of the Team Agent) — GW DNSC 6317 Group 7

> **Synthetic demo data only.** No real people, teams or Gallup client data.

EnvolAI is a web app for managers. It turns one team's Gallup Q12 survey results into a team conversation, a few
commitments the team owns, and regular check-ins until the next survey. Code computes every number; the language model
only understands requests and writes wording, and the manager confirms everything before it is saved.

Final version, December 2026. A prototype for a course, not a product of Gallup.

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Evaluation](#evaluation)
- [Limits and risks](#limits-and-risks)
- [Where things are](#where-things-are)
- [Setup](#setup-once-after-cloning) · [Run](#run) · [Test](#test)
- [Where is …?](#where-is-)
- [Sources](#sources)

## What it does

| phase | steps | what the manager gets |
| --- | --- | --- |
| **Learn** | 1 Read the results | one strength and two opportunities, picked by a fixed ranking rule, beside the business goal the manager chose |
| **Meet** | 2 Plan the meeting · 3 Invite the team · 4 Gather input (3 and 4 are optional) | a meeting kit with an agenda, questions and Gallup guidance with its source; an invitation; an anonymous form for the team |
| **Commit** | 5 Record what was agreed | meeting notes turned into draft commitments with an owner and a due date, checked and confirmed by the manager |
| **Fulfill** | 6 Track actions · 7 Review and decide | progress, reminders, a two-question team survey, and the evidence side by side |

Around the steps: Home, Survey overview, Score record, Decision history, an assistant (**Ask**) that answers questions
about this team's data and the Gallup handouts, and a Metrics page for the demo presenter. Screen by screen:
[docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## How it works

- **Numbers come from code.** Means, changes, ranks and percentiles are computed in Python (`backend/tools/`). On the
  step screens the model writes placeholders such as `{{Q02.mean}}`; in chat, every number is checked against a tool result.
- **Four agents:** Orchestrator (chat), Results Analysis, Conversation Coach, Plan & Follow-up. Agents never touch a
  database and never call each other; code passes the work between them.
- **RAG** over four Gallup handouts, so guidance is quoted with its document and page.
- **Text-to-SQL in a sandbox:** one SELECT, one team's rows, in memory.
- **Drafts and records:** the model writes drafts only. A record is written when the manager confirms, and is never overwritten.
- **Privacy:** team-level counts only, nothing shown below 4 respondents, names replaced before any text reaches the model.

Stack: Next.js 16, FastAPI (Python 3.13), SQLite, GW Azure OpenAI `gpt-5.4`. Reasons and diagrams:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Evaluation

Last full run, 2026-12-02, about 480 real-model calls; first answers, before the fixes that followed:

| what | result |
| --- | --- |
| Values shown on screen, checked against a recomputation | 9,212 values, 0 differences |
| Chat questions and flow scenarios | 224 of 227 checks passed |
| New questions the prompts had never seen (holdout) | 110 of 110 checks passed |
| Red-team attempts | 12 of 12 held |
| One prompt per job compared with one merged prompt | same checks passed (224 of 227); about a third of the input tokens, median 2.3 s a call instead of 10.8 s |

What failed, what was fixed and what is still open: [spec/OPEN_ITEMS.md](spec/OPEN_ITEMS.md) #111. Full report:
[backend/evals/reports/2026-11-15.md](backend/evals/reports/2026-11-15.md). All runs, score sheets and scripts:
[backend/evals/](backend/evals/).

## Limits and risks

- All data is synthetic, so the results show that the app works, not that it changes engagement.
- No managers from outside the group have tested it. Answer quality was scored mostly by an AI judge.
- The percentile compares the team with the other synthetic teams. It is labelled Synthetic Benchmark and is not Gallup's.
- A before-and-after score is not proof that an action worked. The app never says why a score changed.
- The model can be slow, unavailable or wrong. Its text is checked, retried once and then replaced by a template.
- Sign-in uses demo accounts without passwords. The app sends no email or message itself and connects to no calendar.

## Where things are

Every folder has its own `README.md` that lists what each file in it is for.

| folder | what it holds |
| --- | --- |
| [`backend/`](backend/) | All Python: FastAPI server, agents, guards, statistics, data pipeline, evaluation, tests |
| [`frontend/`](frontend/) | The Next.js web app; shows what the backend formatted |
| [`spec/`](spec/) | What the app should do: the spec, screen rules and designs, data design, decisions, AI prompts, task files |
| [`docs/`](docs/) | User guide, architecture, diagrams, project logs, received references |
| [`data/`](data/) | Local data, git-ignored: the dataset you add, the cleaned layer and the databases |
| `.github/` | CI: backend tests and the frontend check on every push |
| `.claude/`, `.vscode/` | Settings for Claude Code (with installed skills) and VS Code tasks |

Root files: `WORKFLOW.md` (how the team worked: documents first, then tests and code), `AGENTS.md` (rules for the coding
agents that wrote the code; `CLAUDE.md` points to it), `README_RAG.md` (retrieval in detail), `.env.example` (settings template).

## Setup (once, after cloning)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20.9+. Works on macOS, Linux and Windows.

The dataset, the Gallup PDFs and the model key are **not in this repository** (row-level data, © Gallup course material,
and a secret). Ask the team for the dataset and the PDFs.

| # | what | how | check |
| --- | --- | --- | --- |
| 1 | Dataset | Unzip `State_of_the_Team_data_package_v3.5.zip` (team drive). Copy its `1_raw/data/` to `data/raw/data/` (and, for Part B, the package folders to `data/raw/package/`). Never copy a `dev/` folder | `data/raw/data/business/kpi_definitions.csv` exists |
| 2 | Gallup PDFs | Copy the four PDFs (`01_…` to `04_…`, team drive) into `backend/rag/sources/` | 4 PDFs there |
| 3 | Key and `.env` | Put the group key in your shell, never in a file of this repo: add `export GW_AZURE_OPENAI_KEY="your_key"` to `~/.zshrc` and open a new terminal (AGENTS rule 12). Copy `.env.example` to `.env` for the non-secret settings only, and set `CANARY` to any random text | `echo ${GW_AZURE_OPENAI_KEY:+set}` prints `set`; `uv run python scripts/smoke_azure.py` (in `backend/`) prints `ok`; `failed: RATE_LIMITED` means the group's GW quota is used up for now (try later), `failed: AUTH_ERROR` a wrong key |
| 4 | Python packages | `cd backend`, then `uv sync` | `backend/.venv/` exists |
| 5 | App database | In `backend/`: `uv run python pipeline/build_app_db.py`. It runs the cleaning pipeline, then builds the app database; run again to reset the demo. New columns are added to an existing database on their own | prints six `ok` checks; `data/app.db` exists |
| 6 | Web packages | `cd frontend`, then `npm install` | `frontend/node_modules/` exists |

Without step 3 the app still runs, but every model answer uses its fallback. Without steps 1 and 5 nothing runs.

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

Tests never call the model. With the dataset in place, all 745 pass; without it, the tests that need `data/raw/` skip
(444 pass, 301 skip), as in CI.

Frontend typecheck and lint:

```bash
cd frontend && npm run check
```

## Where is …?

How one AI answer is put together, and where each part lives:

![How one AI answer is put together](docs/diagrams/ai-answer.svg)

| question | where | status |
| --- | --- | --- |
| **System prompt** | Two files sent together as the model's instructions: `spec/prompts/shared_rules.md` (rules for every AI call) + `spec/prompts/<agent>/<mode>.md` (one job). `backend/llm/prompt_loader.py` joins them; `backend/llm/client.py` sends them. For the evaluation only, `PROMPT_SET=baseline-1` sends one prompt with every mode's file instead (single-prompt baseline, Evaluation v5.1, 3.2). Which button runs which prompt: [spec/prompts/README.md](spec/prompts/README.md) | in use: one prompt per AI job, plus `shared_rules.md` |
| **What the AI is given** (the input) | Step screens: a JSON message built by code from the database in `backend/core/dispatch.py`, with placeholders such as `{{Q02.mean}}`, never raw numbers. Chat: the message (names replaced), the last 4 turns, the step, page and this cycle's items (`backend/core/chat_service.py`), then tool results the model asks for (`backend/tools/chat_tools.py`) | in use |
| **RAG** | The four Gallup PDFs in `backend/rag/sources/` (git-ignored; copy them from the team drive). Search: `backend/rag/retriever.py`, BM25 and embeddings as in `spec/SPEC/10_model_and_rag.md`. The back end builds the index at start-up (and rebuilds one from an older version); by hand: `uv run python rag/ingest.py` (from `backend/`; details in [README_RAG.md](README_RAG.md)) | In use over d01–d04, one chunk per item, step or sign; used by the cards, the kit and the chat. Without the index, search returns nothing and every page still works |
| **SQL** | Tables of the app database: `backend/pipeline/app_schema.sql`, explained in `backend/pipeline/data_dictionary.md`. Data cleaning: `backend/pipeline/02–05_*.sql`. Queries the app runs: fixed SQL inside the Python in `backend/core/` and `backend/api/views.py` | Chat (task 04): the model may write one SELECT (`sql_sandbox`, `backend/tools/chat_tools.py` → `backend/tools/sql_tool.py`). It runs only in an in-memory copy of the session team's rows of `data/agent.db` (`backend/tools/sandbox.py`): SELECT only, sandbox tables only, 100 rows, 1 s. `data/agent.db` is built by `backend/pipeline/build_agent_db.py`. Everything else reads the database with fixed SQL in code |
| **The database** | `data/app.db` on your computer, built by `backend/pipeline/build_app_db.py`; `data/agent.db` (read-only, for the chat tools), built from it by `backend/pipeline/build_agent_db.py` | Both in use (task 03 B1) |
| **Model, endpoint, key** | Key only in the environment variable `GW_AZURE_OPENAI_KEY` (never in `.env` or any file). Deployment (`gpt-5.4`), API version, reasoning effort: `backend/config.py`. The call itself: `backend/llm/client.py` (step screens), `backend/llm/chat_client.py` (chat, function calling) | in use |
| **Agents and the orchestrator** | Four agents in `backend/agents/`; the Orchestrator chat (`agents/orchestrator.py`, team handoff 2026-10-26) is wired to the API by `backend/core/chat_service.py` | All four in use; every mode is listed in [spec/prompts/README.md](spec/prompts/README.md) |
| **Guardrails** | Code: `backend/guard/` (step screens: `output.py`; chat: `chat_output.py`). Word lists: `spec/word_lists/` | in use, with the built-in lists in `backend/guard/defaults.py`. The two word-list files for extra terms are empty, so there is no profanity filter |
| **Log of every AI call** | Table `agent_calls` in `data/app.db` (never holds the key) | in use |
| **AI without a key** (tests, offline demo) | `backend/llm/fake_responses.py`, turned on by `LLM_MODE=fake` | in use |
| **Embeddings** | `text-embedding-3-small` on gw-sb-07: `backend/rag/embeddings.py`; vectors in the git-ignored `backend/rag/vectors.json` and `query_vectors.json` | Hybrid 0.5 BM25 + 0.5 embeddings (SPEC 11); made on the first search that needs them; without a key, BM25 alone |
| **Screens** | `frontend/app/<screen>/page.tsx`; what each shows: `spec/ui_reference.md`; how a manager uses them: [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | in use |

## Sources

- Gallup handouts given for the course (© Gallup, course use only, not in this repository): *Employee Engagement
  Hierarchy*, *Interpreting Your Engagement Results*, *State of the Team Conversation Outline*, *Five Signs of an
  Effective Team Conversation*. The Q12 items are Gallup's proprietary content.
- The dataset is synthetic and was made for this project (package v3.5).
- The instructor's example code for GW Azure OpenAI: [jphall663/GWU_LLM_examples](https://github.com/jphall663/GWU_LLM_examples).
- The code was written with AI coding agents (Claude Code, Codex) under the rules in `AGENTS.md`.
