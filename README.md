# State of the Team Agent — GW DNSC 4289 Group 7

> **ALL DATA ARE SYNTHETIC — FOR DEMO PURPOSES ONLY.** No real people, teams or Gallup client data.

A manager-facing app that turns one team's Gallup Q12 results into a team conversation, a few owned commitments and
regular check-ins. Code computes every number, ranking and workflow step. The language model (GW Azure OpenAI,
`gw-sb-07`) only understands requests and writes wording, and everything it writes is a draft until the manager confirms it.

- **[SPEC.md](SPEC.md)**: the team's build spec v1.3 (the only normative spec).
- **[AGENTS.md](AGENTS.md)**: rules for coding agents (Codex, Claude Code). It is the team's original ([AGENTS.team-original.md](AGENTS.team-original.md)) plus the approved stack change.
- Status: [docs/PROGRESS.md](docs/PROGRESS.md) lists each build phase; [docs/SPEC_CONFORMANCE.md](docs/SPEC_CONFORMANCE.md) maps every SPEC section to the code; [docs/OPEN_ITEMS.md](docs/OPEN_ITEMS.md) lists the decisions to confirm.

## Run it locally

### 1. Prerequisites

- macOS, Linux or WSL
- [uv](https://docs.astral.sh/uv/) (Python manager). It installs Python 3.13 for you.
- Node.js 20 or later, with npm

### 2. Get the files that are not in Git

These files are git-ignored: the raw data is row-level, and the PDFs are Gallup copyright.

| what | where it goes | where to get it |
| --- | --- | --- |
| Raw dataset v3.4 | `Dataset/` (unzip `Dataset_v3.4.zip` so that `Dataset/data/` exists) | team drive |
| Gallup PDFs d01–d04 | `rag/sources/` | Blackboard / team drive |

Never copy `Dataset/dev/` into the repo or show it to the agent: it holds the generator and the answer key.

### 3. Configure the model

```bash
cp .env.example .env
```

Open `.env` and put the group key after `GW_AZURE_OPENAI_KEY=`. The key comes from the private Teams message.
`.env` is git-ignored; never commit it or paste the key anywhere else.

- Without a key the app still runs. Every model step uses its fallback, and the chat answers "The assistant is unavailable right now."
- `LLM_MODE=fake` gives canned offline answers with no network, which is useful for demos without Wi-Fi.
- Check the connection with `uv run python scripts/smoke_azure.py`. It prints only `ok` or `failed: <reason>`.

### 4. Install and build the database

```bash
uv sync
```

```bash
uv run python data/build_app_db.py
```

The build cleans the raw data and writes `data/app.db`, which holds team-level data only. Run it again any time to reset the demo.

```bash
cd web && npm install
```

### 5. Start the backend and the frontend

Run these in two terminals from the repo root:

```bash
uv run uvicorn api.main:app --reload --port 8000
```

```bash
cd web && npm run dev
```

Open **http://localhost:3000**. The default team is *Support Center - Evening*. To try the flow:

1. On **Results**, choose *Turnover rate* and press **Set goal**. Three cards appear: one strength and two opportunities.
2. In the chat, ask "Tell me about Q02", then "Why did Q02 drop?". The second question gets a redirect to the conversation kit instead of a guessed cause.
3. Switch to *User Research & Design*. Fewer than 5 people answered in 2026, so its results are hidden.

### 6. Run the tests

```bash
uv run pytest -q
```

The tests never call the model; they use `FakeLLM`. Tests that need `Dataset/` skip themselves when it is missing, as they do in CI.

## Troubleshooting

| symptom | fix |
| --- | --- |
| Red bar "Can't reach the app server" | Start the backend (step 5) |
| Styles look stale after a change | Hard reload with Cmd+Shift+R; if that fails, restart `npm run dev` |
| `Raw data not found at …/Dataset/data` | Unzip the dataset into `Dataset/` (step 2) |
| Chat says "The assistant is unavailable right now." | No key, or the key is wrong. Run `scripts/smoke_azure.py`. A 401/403 must be reported to the instructor |
| You want a fresh demo | `uv run python data/build_app_db.py` |

## Folder map

```
SPEC.md / AGENTS.md   spec and agent rules (read first)
config.py             settings, Demo Profile, TBD defaults
api/                  FastAPI: JSON for the web UI; buttons are POST /actions/{action}
web/                  Next.js frontend (screens, chat panel)
core/                 state machine, chat router (LangGraph), results, records, dispatch, messages, clock
agents/               the five agents (no database access) and their Pydantic output schemas
tools/                statistics, ranking, levels, plan check, evidence, executor, placeholders
guard/                input and output guards (team-owned word lists in guard/*.txt)
llm/                  Azure client, FakeLLM, prompt loader
prompts/              shared rules + one prompt per agent mode (team owns the "Must not" parts)
rag/                  retrieval over the Gallup PDFs (sources/ git-ignored)
data/                 build_app_db.py, schema.sql, data_dictionary.md, app.db (git-ignored)
tests/                pytest, incl. the SPEC 13 acceptance tests
docs/                 plan, progress, conformance, open items, task files, instructor references
Dataset/              raw synthetic data (git-ignored)
```
