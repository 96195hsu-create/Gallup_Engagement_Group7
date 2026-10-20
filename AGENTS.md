# AGENTS.md — State of the Team Agent (GW DNSC 4289, Group 7)

Instructions for AI coding agents (Codex, Claude Code) working in this repository. Read it fully before any task.

This file merges the team's AGENTS.md (kept verbatim in `docs/reference/AGENTS.team-original.md`) with the
starter's task and instructor sections. Where the approved stack change (below) alters a rule, the rule says so.

## What we are building

A manager-facing web app that turns one team's Gallup Q12 survey results into a team conversation, a few owned
commitments and regular check-ins. Code computes every number, ranking and workflow state; the language model
(GW Azure OpenAI) only understands requests and writes wording. All data is synthetic.

## Source of truth (higher wins)

1. The current task file in `spec/tasks/` (including its Demo Profile).
2. `spec/SPEC/` — the team's build spec v1.5 (2026-10-19), one file per section (index: `spec/SPEC/README.md`). It is the only normative spec. Features outside the current task are not built. Section 2 of `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` overrides it for the running web app.
3. This file.
4. `docs/reference/PROFESSOR_MATERIALS.md` (instructor facts), `spec/ui_reference.md` (screen design, v2),
   `spec/cleaned_layer_v1.0.md` (data layers, final), `docs/reference/build_manual.md` (team's build manual).
5. `data/raw/README.md` and `data/raw/docs/` (raw data and its privacy rules).

Every team-document update and the code change it caused is logged in `docs/log/CHANGELOG.md`.

- The team's framework doc and Chinese design doc explain the reasoning. They are not build instructions and are not in this repo. If anything you have seen elsewhere disagrees with the SPEC, follow the SPEC. Task files say `docs/SPEC.md`; it is `spec/SPEC/` ("SPEC 5.2" is section 5.2 in `spec/SPEC/05_workflow.md`). Their other paths are from the old layout; see "Repository layout" below.
- If the SPEC marks something TBD, use its stated default, keep it as a named constant in `config.py` with a `# TBD` comment, list it in `spec/OPEN_ITEMS.md` and in your PR description. Do not invent values.
- If the SPEC does not cover something you need, stop and ask in the PR or issue (write the question in `spec/OPEN_ITEMS.md`, choose the most conservative option: show less data, give the model less freedom). Do not guess.
- **Never invent sponsor facts, requirements, Gallup content, numbers, people or deployment names.**
- `docs/log/SPEC_CONFORMANCE.md` maps every SPEC section to the code and its status. Keep it current.

## Stack change (team decision 2026-10-14)

SPEC 10, 12 and 14 assume Streamlit and plain Python. The team approved instead:

- **Data**: `backend/pipeline/run_all.py` builds the cleaned layer (spec/cleaned_layer_v1.0.md) in `data/cleaned/`; `backend/pipeline/build_app_db.py` runs it and builds `data/app.db` from `data/cleaned/engagement_clean.sqlite`. Cleaning rules live only in `backend/pipeline/`.
- **Backend**: Python 3.13 with `uv`, all under `backend/`; FastAPI in `backend/api/` serves JSON to the UI. Everything SPEC says about `core/`, `tools/`, `guard/`, `llm/`, `agents/`, `rag/`, `prompts/` is unchanged; they live under `backend/`, and SPEC's `data/` code is `backend/pipeline/`.
- **Frontend**: Next.js 16 + Tailwind in `frontend/` (replaces SPEC's `app/`). It displays strings the backend already formatted and never computes a statistic. `frontend/AGENTS.md` (written by Next.js) applies inside `frontend/`.
- **Chat orchestration**: LangGraph in `backend/core/router.py` (SPEC 12's `core/router.py`). It routes chat only (SPEC 6.1) and holds no business state.
- Where SPEC or a task file says "Streamlit rerun", read "page load or render"; `st.data_editor` means an editable table; `.streamlit/secrets.toml` is not used.
- UI follows `spec/ui_reference.md` and the screen designs in `spec/design/screens/` (tokens in `frontend/app/globals.css`; `PageHeader`, `TaskCard`, `ActionBar`, `Fold`, `ChangeChip`, `QPill`, `Ring` in `frontend/components/ui.tsx`): one task per screen, one filled green button in the fixed bottom bar, folded sections, assistant as a drawer. `.claude/skills/apple-design` applies only to interaction details (press feedback, reduced motion). No developer or implementation text on screen.
- Code follows `.claude/skills/ponytail/SKILL.md` (MIT, DietrichGebert/ponytail): the smallest change that fully solves the task, no speculative code, deletion beats addition; `/ponytail-audit` for a whole-repo check. SPEC rules are requirements, never "bloat".
- Reasons and the request flow: `docs/ARCHITECTURE.md`.

## How to work here

1. The human starts a task with: "Read AGENTS.md, then do spec/tasks/<task file>." Do only that task.
   - `spec/tasks/01_UI_MOCKUP.md` — superseded by the Next.js UI in `frontend/`.
   - `spec/tasks/02_DEMO0_BUILD.md` — the real Demo 0 app: module details (task 03 section 2 overrides parts of it).
   - `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` — align the web app with the team handbook and SPEC v1.5 (current task). Part A: small changes now; Part B: the real back end, one phase per pull request.
2. Loop until the task's Definition of Done is met: **plan → build → test → fix → repeat**. Log each iteration in `docs/log/PROGRESS.md` (plan, changes, test command and result, next step).
3. Never claim something works unless you ran it. Unfinished work is listed in `docs/log/PROGRESS.md` and the task's summary file.
4. Before any task, check the "Setup" table in `README.md`. If `data/raw/data/`, `backend/rag/sources/*.pdf`, `.env` or `data/app.db` is missing, tell the human exactly which item is missing and how to add it. Never fabricate the dataset, the PDFs or a key.

## Team workflow

`WORKFLOW.md` is the teammates' process and the single place it is written down; keep it true when the process changes.

- Everything teammates edit is in `spec/`: the spec, UI rules, screen designs, the data design, open decisions, the AI
  prompts and task files. Teammates never edit anything outside `spec/`, and never tests or code.
- `spec/` holds only what defines the app. Explanations and records go to `docs/`, code to `backend/` or `frontend/`.
  A new team-edited document goes in `spec/`.
- On a task, work in this order: fill in the task's agent section → write the tests so they fail → change the code →
  run `cd backend && uv run pytest -q` and `cd frontend && npm run check` (VS Code task "Check before release") → open
  a pull request. Never change what a document in `spec/` means; ask in the pull request instead.
- Keep every diagram true in the same change. Diagrams live only in `docs/diagrams/`: edit the `.mmd`, run
  `cd frontend && npm run diagrams`, commit both; documents embed the `.svg`. CI fails on an out-of-date `.svg`.
  Use the colour classes already in the `.mmd` files (see `docs/diagrams/README.md`).
- README "Where is …?" answers where the system prompt, RAG, SQL, model, agents and guards live, and how far each is
  built. Update its table and `docs/diagrams/ai-answer.mmd` in the same change when any of them moves or changes status.
- The SPEC is cut into `spec/SPEC/` by section. Keep section numbers; a new section goes into the file of its number,
  and `spec/SPEC/README.md` (both tables) is updated with it.
- Every file in the repo is in English.
- Everything in `spec/` (except `spec/prompts/`, which the model reads as written, and the task files) is written in
  plain English for a teammate who does not code: follow `.claude/skills/humanizer/SKILL.md` (MIT, blader/humanizer),
  short sentences, what the manager sees first, technical detail after. Never change a requirement's strength, a
  number, a code name in backticks, a heading, a numbered item, a fixed message or Q12 item text while rewording.

## Repository layout

```
README.md  WORKFLOW.md  AGENTS.md  CLAUDE.md  .env.example     entry documents only
spec/          everything the team edits: what the app should do
  SPEC/          build spec v1.5, one file per section; README.md is the index
  ui_reference.md, design/   screen rules and screen designs
  cleaned_layer_v1.0.md      data design (final)
  OPEN_ITEMS.md  TBD values and open decisions
  prompts/       AI prompts, one folder per agent (SPEC 12 prompts/)
  word_lists/    blocked words and injection patterns for the guards (SPEC's guard/*.txt)
  tasks/         task files and TEMPLATE.md
backend/       all Python (uv project; run commands from here)
  config.py      settings, Demo Profile, TBD defaults, all paths
  api/           FastAPI (JSON for the UI)
  core/ agents/ tools/ guard/ llm/ rag/   SPEC 12 modules
  pipeline/      raw -> cleaned layer -> data/app.db (SPEC's data/ code)
  scripts/ tests/
frontend/      Next.js app (SPEC's app/)
data/          git-ignored local data: raw/ (dataset v3.4), cleaned/, app.db
docs/          explanations and records, kept by coding agents
  ARCHITECTURE.md  how the app works
  diagrams/      every picture (.mmd source + .svg)
  log/           PLAN, PROGRESS, CHANGELOG, SPEC_CONFORMANCE
  reference/     received documents: instructor facts, build manual, original AGENTS, codex-config
.github/ .claude/ .vscode/   CI, Claude Code, VS Code settings
```

**Every folder has a `README.md`** with one line on what the folder is for and a table with one row per file or
subfolder. Keep them true:

- Adding, renaming, moving or deleting a file or folder updates its folder's README in the same change.
- A new folder gets its own README, and its parent's README gets a row for it.
- `__init__.py` files need no row. `backend/tests/test_readmes.py` checks all of this, so a missing row fails CI.
- The root `README.md` lists the top-level folders. Tool folders (`.github/`, `.claude/`, `.vscode/`) and
  git-ignored folders are described in their parent's README instead of having their own.
- Received documents (`spec/SPEC/`, the task files, `spec/ui_reference.md`, `spec/design/`, `spec/cleaned_layer_v1.0.md`,
  `docs/reference/`) are never edited to match the layout; old paths in them map as follows.

| old path (SPEC, task files, received docs) | path now |
| --- | --- |
| `core/`, `agents/`, `tools/`, `guard/`, `llm/`, `rag/`, `api/`, `tests/`, `scripts/`, `config.py` | same name under `backend/` |
| `prompts/` | `spec/prompts/` |
| `guard/*.txt` | `spec/word_lists/` |
| `data/build_app_db.py`, `data/schema.sql`, `data/data_dictionary.md` | `backend/pipeline/build_app_db.py`, `backend/pipeline/app_schema.sql`, `backend/pipeline/data_dictionary.md` |
| `cleaning/` | `backend/pipeline/` |
| `app/` (SPEC), `web/` | `frontend/` |
| `Dataset/` | `data/raw/` |
| `cleaned/` | `data/cleaned/` |
| `data/app.db` | `data/app.db` (unchanged) |
| `rag/sources/` | `backend/rag/sources/` |
| `docs/PLAN.md`, `PROGRESS.md`, `CHANGELOG.md`, `SPEC_CONFORMANCE.md` | `docs/log/` |
| `docs/OPEN_ITEMS.md` | `spec/OPEN_ITEMS.md` |
| `docs/tasks/`, `docs/design/`, `docs/reference/ui_reference.md`, `docs/data/cleaned_layer_v1.0.md` | `spec/tasks/`, `spec/design/`, `spec/ui_reference.md`, `spec/cleaned_layer_v1.0.md` |
| `AGENTS.team-original.md`, `codex-config/` | `docs/reference/` (`SETUP_zh.md` removed; README Setup replaces it) |
| `docs/SPEC.md`, root `SPEC.md` | `spec/SPEC/` (cut by section and reworded in plain English; meaning and section numbers unchanged) |

## Hard rules (team's AGENTS.md; all apply)

1. The model never receives raw statistics. Model-callable tools return placeholders and qualitative facts only (SPEC 8.3). Statistical numbers reach the screen only through `fill_placeholders` (SPEC 9.3).
2. Every agent mode has a Pydantic output model. Validate every model response against it, then run `validate_output`.
3. There are exactly four agents (SPEC 7): Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up. There is no Interface Agent; view changes are dropdowns and buttons handled by code, and a screen request in chat gets `SCREEN_REQUEST_UNSUPPORTED` with no model call besides `classify`. Agents never read or write database tables and never call other agents. Code passes their inputs, executes their requests, and runs tools through `tools/executor.py`. (Code that builds agent inputs and writes drafts lives in `core/dispatch.py`; the runner that calls the model and logs `agent_calls` is `core/agent_runner.py`.)
4. Tool schemas shown to a model never include `team_id` or `cycle_id`. The executor injects them from the session and ignores them if the model sends them.
5. Only the buttons in SPEC 5.2 change `cycles.step`, and only at their allowed steps. Never lock screens, never grey out buttons, and never let model output change the step, write a record or change a preference.
6. Model output only ever creates drafts, and only code writes them. Never overwrite or delete a record. A record changes only as a new version through "Edit confirmed record" or a new meeting record after "Adjust the plan" (SPEC 3.2, 5.2).
7. Call the model only after a button click or a chat send, never during a page load or render (stack change: no model call in any GET endpoint). Cache only the modes listed in SPEC 10.
8. Use `decimal.Decimal` or `fractions.Fraction` for every computed number that is displayed or compared to a threshold. Read CSVs with `dtype=str`. Means and changes are rounded with `ROUND_HALF_UP` to 2 decimals for display and for the Decline threshold comparison; other formats are in SPEC 2.5. Ranks use method `average`.
9. Q12 item text is verbatim. Authority: `rag/sources/01_Gallup_Employee_Engagement_Hierarchy.pdf` (Q05 "My supervisor, or someone at work, seems to care about me as a person."; Q09 "My associates or fellow employees are committed to doing quality work."). SPEC 2.1 has two wrong items; follow the task file. Never paraphrase item text in code, prompts, UI or tests. (Repo is public: the text lives in `data/raw/` and `data/app.db`, not in source.)
10. No individual-level data anywhere. Survey data is team-level answer counts only. No splits by people and no comparison with other named teams; never list or rank other teams. The only comparison allowed is this team's score, the organization average and the gap, in Decision History's "Why chosen" row.
11. Secrets come from the environment or the git-ignored `.env` only (team decision 2026-10-14; the instructor's guide prefers the shell, see `spec/OPEN_ITEMS.md`). Never commit `.env`. Never print or log keys; the key never appears in code, prompts, tests, logs, `agent_calls` or the UI.
12. Allowed dependencies — backend: fastapi, uvicorn, langgraph, pydantic, pandas, numpy, pypdf, rank-bm25, openai, python-dotenv; dev: pytest, httpx. Frontend: next, react, react-dom, tailwindcss; dev: beautiful-mermaid (draws the doc diagrams; approved 2026-10-19). (Stack change replaces streamlit and altair.) Ask before adding anything else.
13. Every change to `backend/tools/`, `backend/core/`, `backend/guard/` or `backend/llm/` comes with tests. The acceptance tests in SPEC 13 must pass. Never weaken, skip or delete a test to make it pass.
14. All user-facing text is English. Every code-generated chat reply, notice and error comes from SPEC 6.3 (`backend/core/messages.py`), word for word, with the task's Demo Profile changes (agent replies that passed the output guard are shown as written). To add one, add it to SPEC 6.3 in the same PR. Ordinary labels, headers and button names are free.
15. The Business Goal never affects ranking or tie-breaks. Percentiles are always labelled Synthetic Benchmark.
16. Business dates come from `backend/core/clock.today()`, never from `date.today()` directly.

## Humans own these files

Do not write their real content. If one is missing, create a stub whose first line is `# TBD: owned by the team` and say so in the PR.

- `spec/prompts/shared_rules.md` (must contain the literal `{{CANARY}}` token) and the "must not" section of each agent prompt
- `spec/word_lists/*.txt`, including `profanity_en.txt`. You DO implement the built-in minimum lists in `backend/guard/defaults.py` exactly as listed in SPEC 9 (there is no built-in profanity list). Tests that need profanity use a word list injected by the test.
- expected answers in evaluation scenarios

## GW Azure OpenAI (instructor's rules)

- Resource `gw-sb-07` only; endpoint `https://<resource>.openai.azure.com/`, derived from `AZURE_OPENAI_RESOURCE`. Never try another group's resource.
- Responses API, `api_version="2025-03-01-preview"`, `max_output_tokens=1600` (do not lower), no `temperature`, read the parsed output. Reasoning effort: task 03 and the handbook say `{"effort": "minimal"}`; a live test on 2026-10-14 found `gpt-5.4` rejects `minimal`, so the code keeps `medium` until the team decides (`spec/OPEN_ITEMS.md`). Empty output → wait, retry once, then fallback. 429 → backoff and retry.
- App default deployment `gpt-5.4` for every mode (team decision 2026-10-19: the conversation kit and question suggestions need the strongest model); `gpt-5.4-mini` only if the team later decides it for simple modes such as `classify`. Others available: `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5-pro`; embeddings `text-embedding-3-small`.
- `pytest` and CI never call the model; use `FakeLLM`.
- If a live call returns 401/403 or behaves unexpectedly, stop and tell the human; the instructor wants such cases reported.

## Data and privacy

- Raw data in `data/raw/` is row-level and synthetic. Only `backend/pipeline/` reads it; it aggregates to team-level counts and never copies respondent rows, age band or tenure band into the app database.
- Results for a team-survey with fewer than 4 respondents are never shown (`MIN_N = 4`, Gallup's default confidentiality threshold; task 03 and SPEC v1.5). The dataset's own rule of 5 is not followed on this point. `MIN_N` lives once, in `backend/config.py`; the frontend reads it from the API.
- Never read or use `data/raw/dev/` (generator and answer key).
- `data/` (except its README), `backend/rag/sources/` (except its README) and `.env` stay out of Git. The build-manual PDF stays out too (its screenshots may contain the key).

## Commands

```bash
cd backend
uv sync                                          # backend deps (Python 3.13)
uv run python pipeline/build_app_db.py           # cleaning pipeline + data/app.db (also resets the demo)
uv run python pipeline/run_all.py                # cleaned layer only, with its checks
uv run pytest -q
uv run uvicorn api.main:app --reload --port 8000
cd ../frontend && npm install && npm run dev     # http://localhost:3000
```

## Workflow and Git

- One module per branch and pull request. Another team member reviews every PR.
- Run `pytest` before opening a PR. CI runs it on every push and never calls the model.
- Commit after each green gate with a message naming the phase. Before each commit check that no key, nothing under `data/` but its README, and no PDF from `backend/rag/sources/` is staged.
- In the PR description, list: what you built, which SPEC sections it covers, any TBD defaults you used, and anything in SPEC you found unclear.
