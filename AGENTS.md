# AGENTS.md — State of the Team Agent (GW DNSC 6317, Group 7)

Updated 2026-10-22 to the team's AGENTS.md for SPEC v1.7 (hard rules, GW, data and privacy taken over word for word with
this repository's paths).

Instructions for AI coding agents (Codex, Claude Code) working in this repository. Read it fully before any task.

This file merges the team's AGENTS.md (kept verbatim in `docs/reference/AGENTS.team-original.md`) with the
starter's task and instructor sections. Where the approved stack change (below) alters a rule, the rule says so.

## What we are building

A manager-facing web app that turns one team's Gallup Q12 survey results into a team conversation, a few owned
commitments and regular check-ins. Code computes every number, ranking, state change, reminder and write. The language
model (GW Azure OpenAI, `gpt-5.4`) understands requests, writes wording and, in chat, chooses which tools to call
(including SQL that runs only in a sandbox). All data is synthetic.

## Source of truth (higher wins)

1. The current task file in `spec/tasks/` (`03_ALIGN_WITH_HANDBOOK.md` or `04_CHAT_ASSISTANT.md`), for that task.
   Report any difference from SPEC in `spec/OPEN_ITEMS.md`. Read `spec/tasks/00_READ_FIRST.md` before any task file;
   it lists old text that is void.
2. `spec/SPEC/` — the team's build spec **v1.7** (2026-10-22), one file per section (index: `spec/SPEC/README.md`).
   It is the only normative spec.
3. This file.
4. Background, whose numbers, thresholds and labels yield to SPEC v1.7: `spec/ui_reference.md` (the running app's
   screens), `docs/reference/PROFESSOR_MATERIALS.md` (instructor facts), `spec/cleaned_layer_v1.0.md`.
5. `data/raw/README.md` and the dataset docs. The dataset wins over SPEC for item text, teams, surveys and KPIs,
   except MIN_N (stays 4). Record every difference in `spec/OPEN_ITEMS.md`.

The team's handbook ("State of the Team Agent: Product Narrative and IAF Framework", Chinese tab) explains the
reasoning but is not a build instruction and is not in this repo. Every team-document update and the code change it
caused is logged in `docs/log/CHANGELOG.md`.

- Task files say `docs/SPEC.md`; it is `spec/SPEC/` ("SPEC 6.4" is section 6.4 in `spec/SPEC/06_messages.md`). Their
  other paths are from the team's layout; see "Repository layout" below.
- When information is missing: use the default SPEC gives, mark it `# TBD` in `backend/config.py` and list it in
  `spec/OPEN_ITEMS.md`; if there is no default, write the question there, choose the most conservative option (show
  less data, give the model less freedom) and continue.
- **Never invent sponsor facts, requirements, Gallup content, numbers, people or deployment names.**
- `docs/log/SPEC_CONFORMANCE.md` maps SPEC sections to the code and its status. Keep it current.

## Stack change (team decision 2026-10-14)

SPEC 10, 12 and 14 assume Streamlit and plain Python. The team approved instead:

- **Data**: `backend/pipeline/run_all.py` builds the cleaned layer (spec/cleaned_layer_v1.0.md) in `data/cleaned/`; `backend/pipeline/build_app_db.py` runs it and builds `data/app.db` from `data/cleaned/engagement_clean.sqlite`. Cleaning rules live only in `backend/pipeline/`.
- **Backend**: Python 3.13 with `uv`, all under `backend/`; FastAPI in `backend/api/` serves JSON to the UI. Everything SPEC says about `core/`, `tools/`, `guard/`, `llm/`, `agents/`, `rag/`, `prompts/` is unchanged; they live under `backend/`, and SPEC's `data/` code is `backend/pipeline/`.
- **Frontend**: Next.js 16 + Tailwind in `frontend/` (replaces SPEC's `app/`). It displays strings the backend already formatted and never computes a statistic. `frontend/AGENTS.md` (written by Next.js) applies inside `frontend/`.
- **Chat orchestration**: plain code, no framework: `backend/core/chat_service.py` (API wiring) runs `backend/agents/orchestrator.py` (the team's Orchestrator handoff, 2026-10-26) with the tools in `backend/tools/chat_tools.py`. It answers chat only (SPEC 6.1) and holds no business state. LangGraph was removed on 2026-10-26.
- Where SPEC or a task file says "Streamlit rerun", read "page load or render"; `st.data_editor` means an editable table; `.streamlit/secrets.toml` is not used.
- UI follows `spec/ui_reference.md` and the screen designs in `spec/design/screens/` (tokens in `frontend/app/globals.css`; `PageHeader`, `TaskCard`, `ActionBar`, `Fold`, `ChangeChip`, `QPill`, `Ring` in `frontend/components/ui.tsx`): one task per screen, one filled green button in the fixed bottom bar, folded sections, assistant as a drawer. `.claude/skills/apple-design` applies only to interaction details (press feedback, reduced motion). No developer or implementation text on screen.
- Code follows `.claude/skills/ponytail/SKILL.md` (MIT, DietrichGebert/ponytail): the smallest change that fully solves the task, no speculative code, deletion beats addition; `/ponytail-audit` for a whole-repo check. SPEC rules are requirements, never "bloat".
- Reasons and the request flow: `docs/ARCHITECTURE.md`.

## How to work here

1. The human starts a task with: "Read AGENTS.md, then do spec/tasks/<task file>." Do only that task.
   - `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` — align the web app with SPEC v1.7 (Part A: A1–A14 small changes; Part B: the real back end, one phase per pull request).
   - `spec/tasks/04_CHAT_ASSISTANT.md` — the chat assistant (Orchestrator, 8 data tools, Text-to-SQL sandbox, output check).
   - `spec/tasks/07_STRICT_FLOW.md` — the strict flow: previews, read-only steps, Edit and what follows from it.
   Tasks 01 and 02 were deleted on 2026-10-22; do not build from copies of them.
2. Loop until the task's Definition of Done is met: **plan → build → test → fix → repeat**. Log each iteration in `docs/log/PROGRESS.md` (plan, changes, test command and result, next step).
3. Never claim something works unless you ran it. Unfinished work is listed in `docs/log/PROGRESS.md` and the task's summary file.
4. Before any task, check the "Setup" table in `README.md`. If `data/raw/data/`, `backend/rag/sources/*.pdf`, the `GW_AZURE_OPENAI_KEY` environment variable or `data/app.db` is missing, tell the human exactly which item is missing and how to add it. Never fabricate the dataset, the PDFs or a key.

## Team workflow

`WORKFLOW.md` is the teammates' process and the single place it is written down; keep it true when the process changes.

- Everything teammates edit is in `spec/`: the spec, UI rules, screen designs, the data design, open decisions, the AI
  prompts and task files. Teammates never edit anything outside `spec/`, and never tests or code.
- `spec/` holds only what defines the app. Explanations and records go to `docs/`, code to `backend/` or `frontend/`.
  A new team-edited document goes in `spec/`.
- On a task, work in this order: fill in the task's agent section → write the tests so they fail → change the code →
  run `cd backend && uv run pytest -q` and `cd frontend && npm run check` (VS Code task "Check before release") →
  commit and merge into `main` once the checks pass (a pull request is optional; no review is required). Never change
  what a document in `spec/` means; ask in the pull request instead.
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
  SPEC/          build spec v1.7, one file per section; README.md is the index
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
| `docs/PROGRESS.md`, `docs/CODEMAP.md` | `docs/log/PROGRESS.md`, `docs/CODEMAP.md` |
| `docs/tasks/`, `docs/design/`, `docs/reference/ui_reference.md`, `docs/data/cleaned_layer_v1.0.md` | `spec/tasks/`, `spec/design/`, `spec/ui_reference.md`, `spec/cleaned_layer_v1.0.md` |
| `data/build_agent_db.py`, `data/agent.db` | `backend/pipeline/build_agent_db.py` (task 03 B1), `data/agent.db` |
| `evals/` | `backend/evals/` |
| `AGENTS.team-original.md`, `codex-config/` | `docs/reference/` (`SETUP_zh.md` removed; README Setup replaces it) |
| `docs/SPEC.md`, root `SPEC.md` | `spec/SPEC/` (cut by section, verbatim; section numbers unchanged) |

## Hard rules (team AGENTS.md, 2026-10-22; all apply)

1. **Numbers come from code.**
   - Step-screen modes (cards, kit, notes, review summary) receive numbers only as placeholders. Numbers reach the screen through `fill_placeholders` (SPEC 9.3).
   - In chat, the model sees the session team's numbers only as tool results from `agent.db`. Every number in an answer must match a tool result at displayed rounding (SPEC 9.4). The model never does arithmetic; it calls `calculate`.
   - The front end never computes a mean, change, percentile, rank, band or threshold.
2. Every step-screen mode has a Pydantic output model. Validate every model response against it, then run the output guard. Chat answers run the chat output check.
3. **Agents.** There are exactly four (SPEC 7): Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up. There is no Interface Agent.
   - The Orchestrator handles chat only; buttons are routed by code straight to the specialist agent.
   - View changes are dropdowns and buttons handled by code. A screen request in chat is answered by explaining the dropdowns.
   - Agents never read or write a database directly and never call each other. Hand-offs go through code (`request_handoff`).
4. **Tool arguments.** Tool schemas shown to a model never include `team_id` or `cycle_id`. The executor injects them from the session and ignores them if the model sends them.
   - Agent tools read only `agent.db`, through a per-query in-memory sandbox holding only the session team's rows.
   - SQL rules: SELECT only, one statement, 100 rows, 1 s (SPEC 8.3).
5. Only the actions in SPEC 5.2 and `spec/tasks/07_STRICT_FLOW.md` change `cycles.step`, and only at their allowed stages.
   - The flow is strict (team decision 2026-10-30). A step not reached yet is a preview with no controls. A finished step is read-only, with an Edit button where a change is possible; Edit locks the later steps until the step is confirmed again, and what came after is updated, never left stale.
   - One table holds these rules: `frontend/lib/flow.ts`. The back end enforces the same order.
   - On a step that is open, buttons are never greyed out; a blocked button explains what is missing. The one other exception: KPIs a team has no data for are greyed in the goal selector.
   - Never let model output or chat change the step, write a record or change a preference.
6. Model output only creates drafts, and only code writes them. Chat answers are not drafts. Never overwrite or delete a record; a record changes only as a new version (SPEC 3.2). Delete this cycle hides a cycle and keeps its rows (`cycles.deleted_on`).
7. Call the model only after a button click or a chat send, never on page load, route change or dropdown change. Reuse saved step outputs instead of regenerating them; the GW quota is small.
8. **Arithmetic.**
   - Use `decimal.Decimal` or `fractions.Fraction` for every computed number that is displayed or compared to a threshold.
   - Read CSVs with `dtype=str`.
   - Round means and changes with `ROUND_HALF_UP` to 2 decimals.
   - Ranks use method `average`.
9. Q12 item text is verbatim from the dataset item file (`q12_items.csv`), locked by a test (SPEC 2.1). Never paraphrase it. It is Gallup proprietary content, course use only. Chat uses short names, never the full text.
10. **No individual-level data anywhere in the app.**
    - Survey data in `app.db` is team-level answer counts only.
    - `agent.db` has no answer counts, no member list and no owner names.
    - No splits by people and no comparison with other named teams. The only comparison allowed is the organization average (and the gap) in Decision History's "Why chosen" row.
11. **MIN_N = 4** on the **number of respondents** everywhere (results, levels, Synthetic Benchmark, `agent.db`; decided 2026-11-16, OPEN_ITEMS #88).
    - One constant in the back end; the front end reads it from the API.
    - No "5" threshold text, and no claim that 4 is Gallup's threshold (source TBC).
12. **Secrets.**
    - The key comes only from the environment variable `GW_AZURE_OPENAI_KEY`.
    - It is never written to any file (including `.env`), code, notebook, prompt, test fixture, log, `agent_calls`, commit, screenshot or API response, and never printed.
    - `.env` (git-ignored) may hold non-secret settings only.
    - Use only resource `gw-sb-07`.
13. **Dependencies.**
    - Allowed Python dependencies: fastapi, uvicorn, pydantic, pandas, numpy, pypdf, rank-bm25, pytest, httpx, openai, python-dotenv.
    - `python-docx` only after the team approves it.
    - Front end: what the repository already uses.
    - Ask before adding anything else.
14. **Tests.**
    - Every change to `backend/tools/`, `backend/core/`, `backend/guard/` or `backend/llm/` comes with tests.
    - SPEC 13 tests that apply to Demo 0 must pass. Never weaken, skip or delete a test to make it pass.
    - If a dataset test (SPEC 13.2) disagrees with `app.db`, do not change code to match. Mark that test `xfail(strict=True)` with the OPEN_ITEMS number and report it in `spec/OPEN_ITEMS.md`.
15. **User-facing text.**
    - All of it is in English.
    - Every fixed chat message and interface text comes from SPEC 6.4 word for word. To add one, add it to SPEC 6.4 in the same change.
    - Fixed chat messages are used only in the five SPEC cases, plus `RATE_LIMITED` when the GW quota is used up (OPEN_ITEMS #69); other chat replies are model text that passed the output check.
    - Labels: "AI draft" for content waiting for confirmation, "AI-generated" for chat answers, "AI suggestion" inside notes drafts.
16. The Business Goal and the Decline Indicator never affect ranking or tie-breaks. Percentiles are always labelled Synthetic Benchmark.
17. Business dates come from `backend/core/clock.today()`, never `date.today()` directly. It follows the computer's date unless `DEMO_TODAY` is set.
18. There is one version of the app (no Demo 0 / Demo 1 split, 2026-11-16). Every feature in SPEC 15 is built (user decision 2026-11-16: the whole SPEC is the product to submit; nothing shows as "Soon"):
    - several cycles (15.1: up to `MAX_ACTIVE_CYCLES`, a switcher, one active cycle per focus item, one meeting for several cycles);
    - steps 3 and 4 (15.2). Step 3 goes out from the manager's own email app and calendar: the app connects no account and sends nothing itself, and the manager records the reply counts;
    - Adjust the plan, Reschedule review, Edit confirmed record (from the step or from Decision History), Regenerate, Coach `adjust_kit` and the Plan & Follow-up assistant as chat hand-offs, `plan_check_text`, and the Metrics page (15.3).
19. Execution statuses are Not started / In progress / Done (`not_started` / `in_progress` / `done`) for both step 6 progress and the team-confirmed review status. Never "Partly" / "Not done", and never a score.
20. **Names and owners.**
    - Before any text (notes or chat) goes to a model, code replaces every name from the team member list with "Team member". Only the replaced text is stored.
    - Owners are chosen from that list and are used only for reminders and the plan check. They are never shown in Decision History and never copied to `agent.db`.

### Prompts and word lists

`spec/prompts/shared_rules.md` must contain the literal `{{CANARY}}`. Tests inject their own word lists. You DO implement the built-in minimum lists in `backend/guard/defaults.py` exactly as SPEC 9 lists them.

## GW Azure OpenAI (instructor's rules)

- **Resource.** Use `gw-sb-07` only; endpoint `https://<resource>.openai.azure.com/` with `<resource>` = `gw-sb-07` (built in `backend/config.py`). Never call or test another group's resource. If you can reach one, stop and tell the team so it can be reported to the instructor.
- **Settings.**
  - Responses API, `api_version="2025-03-01-preview"`, `max_output_tokens=1600` (never lower), `reasoning={"effort": "minimal"}`, no `temperature`.
  - Step modes: structured output with `text.format` json_schema; read `response.output_text`.
  - Chat: function calling.
  - The school's deployment is older, so test these settings first with `backend/scripts/smoke_azure.py` [TBC].
- **Retries.** Empty output → wait, retry once, then fallback. 429 → back off and retry, at most 2 times.
- **Deployment.** `gpt-5.4` for every mode. Embeddings: `text-embedding-3-small` (RAG hybrid scoring, `backend/rag/embeddings.py`; built 2026-11-16).
- **Usage limits.** 15 chat messages per manager per hour and 60 per team per day [TBC]. Log tokens for every call.
- `pytest` and CI never call the model; use `FakeLLM`. The eval sets use the real model only when prompts or versions change.
- If a live call returns 401/403 or behaves unexpectedly, stop and tell the human.

## Data and privacy

- Raw data in `data/raw/` is row-level and synthetic. Only `backend/pipeline/build_app_db.py` reads it. It aggregates to team-level counts and never copies respondent rows, age or tenure into `app.db`.
- `backend/pipeline/build_agent_db.py` builds `agent.db` from `app.db` (SPEC 3.4).
- Demo team: **Support Center - Evening**; `DEMO_TODAY` 2026-10-14.
- Never read or use `data/raw/dev/` (generator and answer key).
- `data/raw/`, `backend/rag/sources/`, `data/*.db` and `.env` stay out of Git. The repository is public for the final submission
  (the instructor recommends it), so nothing proprietary, row-level or secret may be committed.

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

- Merge into `main` once `pytest` and `npm run check` pass. No review is required; a branch or pull request is optional.
  CI runs the checks on every push and never calls the model.
- Commit after each green gate with a message naming the phase. Before each commit check that no key, nothing under `data/` but its README, and no PDF from `backend/rag/sources/` is staged.
- If you open a pull request, its description lists what you built and which SPEC sections it covers.
