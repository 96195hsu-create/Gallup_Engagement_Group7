# State of the Team Agent — GW DNSC 4289 Group 7

> **Synthetic demo data only.** No real people, teams or Gallup client data.

A manager-facing web app that turns one team's Gallup Q12 results into a team conversation, a few owned commitments
and regular check-ins. Code computes every number; the language model only understands requests and writes wording.

Spec: [SPEC.md](SPEC.md) · Rules for coding agents: [AGENTS.md](AGENTS.md) · Status: [docs/log/PROGRESS.md](docs/log/PROGRESS.md)

## Team workflow

Open **`team.code-workspace`** in VS Code (File → Open Workspace from File…). It shows only the documents and the AI
prompts; the rest of the app is still there, just hidden. Accept the suggested Mermaid extension to see the diagrams.

You change the app by changing a document. The coding agent turns it into tests and code.

```mermaid
flowchart TB
    subgraph YOU["You"]
        direction LR
        a["1 · Edit the document<br/>or the prompt"] --> b["2 · Copy docs/tasks/TEMPLATE.md<br/>say what changes"]
    end
    subgraph AGENT["Coding agent"]
        direction LR
        c["3 · Tests first"] --> d["4 · Code"] --> e["5 · All checks green"]
    end
    subgraph TEAM["Team"]
        direction LR
        f["6 · Pull request<br/>CI checks again"] --> g["7 · Review and merge<br/>= new version"]
    end
    YOU -->|"Read AGENTS.md, then do docs/tasks/your file"| AGENT
    AGENT --> TEAM

    style YOU fill:#F6FBF8,stroke:#B9DCC6
    style AGENT fill:#F7F8FF,stroke:#C3C8F0
    style TEAM fill:#FFFCF5,stroke:#EBD3A0

    classDef you fill:#E8F5EE,stroke:#2E7D57,stroke-width:1.5px,color:#14301F
    classDef agent fill:#EEF2FF,stroke:#4F5BD5,stroke-width:1.5px,color:#1E2457
    classDef team fill:#FFF7E6,stroke:#C98A12,stroke-width:1.5px,color:#4A3305
    class a,b you
    class c,d,e agent
    class f,g team
```

**Which document?**

```mermaid
flowchart LR
    q{"What do you<br/>want to change?"}
    q -->|"how a screen looks or reads"| ui["docs/reference/ui_reference.md<br/>docs/design/"]
    q -->|"a rule, a step, a number,<br/>a fixed message"| sp["SPEC.md"]
    q -->|"what the AI writes"| pr["backend/prompts/<br/>its README shows where each runs"]
    q -->|"a threshold or open question"| oi["docs/log/OPEN_ITEMS.md"]
    q -->|"how the data is cleaned"| dd["docs/data/cleaned_layer_v1.0.md"]
    q -->|"something new"| tt["docs/tasks/TEMPLATE.md"]

    classDef ask fill:#FFFFFF,stroke:#2E7D57,stroke-width:2px,color:#14301F
    classDef doc fill:#F4F5F7,stroke:#9AA3AF,color:#1F2933
    class q ask
    class ui,sp,pr,oi,dd,tt doc
```

How the app works, in pictures: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Map of all documents: [docs/README.md](docs/README.md).

## Where things are

Every folder has its own `README.md` that lists what each file in it is for.

| folder | what it holds |
| --- | --- |
| [`backend/`](backend/) | All Python (uv project): FastAPI server, agents, guards, statistics, data pipeline, tests |
| [`frontend/`](frontend/) | Next.js web app; shows what the backend formatted |
| [`data/`](data/) | Local data, git-ignored: the dataset you add, the cleaned layer and `app.db` |
| [`docs/`](docs/) | Task files, received references, screen designs, data design and project logs |
| `.github/` | CI: backend tests and frontend check on every push and pull request |
| `.claude/` | Claude Code settings: preview servers (`launch.json`) and installed skills |
| `.vscode/` | VS Code tasks (Start app, Check before release, Run tests, Reset demo data) |

Root files: `SPEC.md` (team build spec v1.3), `AGENTS.md` (binding rules for coding agents), `CLAUDE.md` (points Claude
Code to `AGENTS.md`), `.env.example` (template for your `.env`), `team.code-workspace` (the team's VS Code view).

## Setup (once, after cloning)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. Works on macOS, Linux and Windows.

Some files are not in Git. Add them yourself; nobody can create them for you.

| # | what | how | check |
| --- | --- | --- | --- |
| 1 | Dataset | Unzip `Dataset_v3.4.zip` (team drive) into `data/`, rename `data/Dataset/` to `data/raw/`, delete `data/raw/dev/` (generator and answer key) | `data/raw/data/survey/survey_responses.csv` exists |
| 2 | Gallup PDFs | Copy the four PDFs (`01_…` to `04_…`, team drive) into `backend/rag/sources/` | 4 PDFs there |
| 3 | `.env` | Copy `.env.example` to `.env` (repo root). Set `GW_AZURE_OPENAI_KEY` (group key from the private Teams message) and set `CANARY` to any random text | `uv run python scripts/smoke_azure.py` (in `backend/`) prints `ok` |
| 4 | Python packages | `cd backend`, then `uv sync` | `backend/.venv/` exists |
| 5 | App database | In `backend/`: `uv run python pipeline/build_app_db.py`. It runs the cleaning pipeline, then builds the app database; run again to reset the demo | prints six `ok` checks; `data/app.db` exists |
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
