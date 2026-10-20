# Progress (task 02, Demo 0)

Each iteration: phase, plan, changes, test command and result, next step (AGENTS.md "How to work here").

## Task 03 Part A (2026-10-19) — align the web app with the handbook

Plan: put SPEC v1.5, task 03 and the AGENTS.md rule changes into the repo; write `docs/CODEMAP.md` with the baseline;
then A1–A10. Part B (real back end) is the next phase, one pull request per step.

| item | change (files) | tests |
| --- | --- | --- |
| docs | `spec/SPEC/*` = SPEC v1.5 verbatim, split by section; `spec/tasks/03_ALIGN_WITH_HANDBOOK.md`; AGENTS.md (four agents, org-average comparison only in "Why chosen", gpt-5.4, MIN_N 4, task 03 current); `docs/CODEMAP.md` | — |
| A1 MIN_N 4 | `config.py`; `core/messages.py` (`RESULTS_HIDDEN`, requirement strings); benchmark teams by `MIN_N` in `pipeline/build_app_db.py`; `/api/messages` sends `min_n`, the UI reads it (`frontend/lib/team.tsx`, Score record) | `test_7_min_n_three_respondents_are_hidden`, `test_7_min_n_four_respondents_are_shown`, `test_min_n_comes_from_the_api`; `test_data_build` (3 team-years below 4) |
| A2 screen requests | `SCREEN_REQUEST_UNSUPPORTED` v1.5 text; offline classifier checks screen words first; `spec/prompts/orchestrator/classify.md` v2 examples; the chat drawer never moves the screen (`navigate` → a "Go to" button) | `test_screen_request_in_chat_changes_nothing` |
| A3 fixed messages | checked word for word: `WHY_REDIRECT` (+ button to Step 2), `NOT_IN_DOCS`, `MODEL_UNAVAILABLE`, Ask panel header | existing chat tests |
| A4 notes upload | `core/notes_file.py` (.txt, .docx via the standard library, .pdf via pypdf; 2 MB); `POST /api/teams/{id}/notes/extract` (JSON, base64; saves nothing); Step 5 upload uses it | `test_notes_file.py` |
| A5 Favourite in DB | `team_view_prefs` (v1.5 columns) in `pipeline/app_schema.sql`; `core/view_prefs.py` (upgrades an older app.db); `GET/PUT/DELETE /api/teams/{id}/view`; Survey overview reads it per team, Save / Reset ask first | `test_view_prefs.py` (incl. SPEC 13 test 15) |
| A6 history note | "These are the original records from the time. The organization average is for reference only." | browser |
| A7 card fallback | each Step 1 card shows `CARD_FALLBACK` exactly, or the model text labelled "AI draft" | `test_set_goal_writes_ranking_and_fallback_cards` |
| A8 reminders | previews only; no code path sends anything; `notifications/` with `NoOpSender` | `test_notifications.py` |
| A9 labels | coloured percentile bands with number and word (`BandPill`); "Synthetic Benchmark" next to percentiles; "Synthetic demo data" on every screen | browser |
| A10 health | `/api/health`: `llm`, `deployment`, `key_present`, `min_n` (no key, no hostname) | `test_min_n_comes_from_the_api` |

Test: `cd backend && uv run pytest -q` → 100 passed, 1 failed (`test_readmes`, only because the old `web/` and
`cleaned/` folders are still on this computer). `cd frontend && npm run check` → passes. Click-through Home → Steps
1, 2, 5, 6, 7 → Decision History: no "Juniper", no 5-respondent threshold text. Support Center - Evening 2026: strength
Q12, opportunities Q07 and Q02, overall 3.93 (+0.11), 71st.

Not done in Part A: everything in Part B. New questions: `spec/OPEN_ITEMS.md` #19–25.

## Gate status (2026-10-14)

| phase | gate | status |
| --- | --- | --- |
| P0 Recon | layout, deps, `config.py`, `.gitignore`, `.env.example`, `docs/PLAN.md` | ✅ |
| P1 Data | cleaned layer v1.0 + `app.db`; counts, n = participation, cleaning log 731, dim/fact/agg counts, agent DB, no row-level table, 8 sub-threshold team-years | ✅ `test_counts_and_privacy`, `test_cleaning.py` |
| P2 Calculations | SPEC 13 tests 1–6, 11, 16; `kpi_evidence` annual; percentile lookup | ✅ |
| P3 Workflow | state machine, records, messages; SPEC 13 tests 7, 8, 9 | 🟡 engine, all requirement checks, messages, Set goal, test 7 and test 8 (disallowed steps) done; action bodies and test 9 open |
| P4 LLM & guards | client, prompt loader, FakeLLM, guards, executor; tests 10, 13 (executor), 14 | ✅ |
| P5 Agents | Demo 0 modes; each: valid accepted, bad → retry → fallback, logged | 🟡 classify, card_rationales, explain_card done; generate_kit, gallup_qa, extract_notes, review_summary and RAG open |
| P6 Screens | all screens; `scripts/demo_walkthrough.py` steps 0→5 | 🟡 screens laid out, Results/Overview/Score record/History live; walkthrough needs P3/P5 |
| P7 Live check | smoke `ok`; each built mode passes the guard once live | 🟡 smoke ok; classify, card_rationales, explain_card live-tested |
| P8 Docs | README, HOW_TO_USE, SUMMARY, RESPONSIBLE_AI, OPEN_ITEMS | 🟡 README, OPEN_ITEMS, PLAN, ARCHITECTURE, SPEC_CONFORMANCE done |

## Iterations

### 2026-10-14 · P0–P2 skeleton
- Plan: uv project, SPEC 12 layout, data build, calculation tools with SPEC 13 tests.
- Changes: `data/build_app_db.py`, `tools/stats|ranking|levels|plan_check.py`, `core/results.py`.
- Test: `uv run pytest -q` → green. Build log matches README (15/15/21/19/8 fixes, 8 team-years below n = 5).
- Next: workflow and LLM.

### 2026-10-14 · P4 + first agents, web UI
- Changes: `llm/client.py` (Responses API, FakeLLM), `guard/`, LangGraph chat flow, FastAPI, Next.js screens.
- Live: smoke failed with `minimal` reasoning effort (rejected by `gpt-5.4`) → `medium`; smoke `ok`.
- Prompt fixes after live runs: ranks vs statistics in `card_rationales`; no "down −0.18", no nested parentheses.

### 2026-10-14 · SPEC conformance pass
- Plan: put SPEC and the team's AGENTS.md in the repo; check every section; fix deviations.
- Fixed: agents read/wrote the DB (rule 3) → `core/dispatch.py`, `core/agent_runner.py`, `core/router.py`;
  wrong-step checks now evaluate every SPEC 5.2 requirement in 5.3.8 order; chat shows "Go to {screen}" buttons
  instead of auto-navigating (6.1); empty-state texts word for word from 6.3 via `GET /api/messages`; Set goal never
  hidden; tie note and Decline badge back on Results; "Demo mode: all teams"; forward-only demo date (2.3);
  Decision History link in the header (6.2); `tools/executor.py` (rule 4, test 13); `tools/evidence.py` (test 12);
  `tools/agenda.py` (test 16); `tools/history.py` (3.3); `data/data_dictionary.md`; client timeout 30 s and
  content-filter on `incomplete_details`; endpoint host removed from AGENTS.md; CI workflow.
- Test: `uv run pytest -q` → 72 passed.
- Next: P3 action bodies (Organize notes → Confirm meeting → Confirm review → Keep going / New focus) with
  `core/records.py` and SPEC 13 test 9; then P5 Coach + Plan & Follow-up modes and RAG.

### 2026-10-14 · Bug hunt (ponytail-audit) and simplification
- Found by using the app: Set goal showed "Couldn't reach the app server". Cause: `database is locked`. Set goal held
  a write transaction while the model wrote the cards (5–7 s); page loads that also write timed out.
- Fixed: autocommit connections, WAL set once at build, 30 s busy timeout; Set goal writes goal + ranking + step in one
  short transaction and calls the model after the commit (`core/db.transaction`).
- Fixed: parallel first page loads created several active cycles for one team (T001 had 4). Unique index
  `one_active_cycle_per_team` + `INSERT OR IGNORE`.
- Fixed: a double click on Set goal could write two goals. Step re-checked inside the transaction; buttons show a
  spinner and ignore clicks while their action runs (never greyed out).
- Fixed: every server error showed "Couldn't reach the app server"; 500s now say the server had a problem.
- Fixed: Next.js proxy timed out at 30 s, shorter than a model call plus one guard retry → 120 s.
- Fixed: rebuilding the DB could replay an old WAL file → build removes `app.db-wal` / `app.db-shm`.
- Lean: removed `llm/cache.py`, `rag/ingest.py`, `confirm_record`/`edit_record` stubs, `/api/demo/reset`, unused
  config constants, the step-change column nobody read, the meeting page's copy of the server's is_manager rule;
  card_rationales and explain_card prompts shortened (v4), still guard-clean on the first try live.
- Test: `uv run pytest -q` → 75 passed (new: `tests/test_concurrency.py`). Browser: double click, chat (explain, out
  of scope, injection, Gallup question), kit, meeting, team below MIN_N, demo date. Parallel burst through the proxy:
  all 200, one goal, one active cycle, no server errors.

### 2026-10-14 · Team documents: cleaned layer v1.0, ui_reference v2, build manual
- Plan: add the three documents; build the cleaned-layer pipeline the doc specifies; restyle the UI to ui_reference v2;
  record everything in `docs/CHANGELOG.md`.
- Changes: `cleaning/` (01–05, checks, run_all); `data/build_app_db.py` builds from the cleaned layer (app.db
  byte-identical to before); web UI rebuilt to v2 (step headers, bottom bar, folds, drawer, verb sidebar, mobile nav);
  key-name fallback; first review date default on the server.
- Test: `uv run pytest -q` → 85 passed. Browser at 1440 and 375 px.
- Next: P3 action bodies and SPEC 13 test 9; P5 Coach and Plan & Follow-up with RAG.

### 2026-10-19 · Workspace layout
- Plan: group the repo into `backend/`, `frontend/`, `data/`, `docs/`; a README in every folder; AGENTS.md rule that
  every new file is added to its folder's README; map old paths for SPEC, task files and received docs.
- Changes: see `docs/log/CHANGELOG.md` (2026-10-19 · Workspace layout). Paths come from `backend/config.py` only.
- Test: `cd backend && uv run pytest -q` → 91 passed (new: `tests/test_readmes.py`); `pipeline/build_app_db.py`, `pipeline/run_all.py` and
  `pipeline/01_clean.py` run from `backend/`; `cd frontend && npx tsc --noEmit && npm run lint && npm run build` clean;
  both servers start from `.claude/launch.json` and `/results` loads data with no console errors.
- Next: teammates move their local `Dataset/` and PDFs once (README "Moving from the old layout").

### 2026-10-19 · Team workflow view
- Plan: teammates see and edit only documents and prompts; agents do tests and code; diagrams make things easy to find.
- Changes: `team.code-workspace`, README "Team workflow", `docs/tasks/TEMPLATE.md`, `backend/prompts/README.md`
  (where each prompt runs), Mermaid in `docs/README.md` and `docs/ARCHITECTURE.md`, `frontend` `check` script,
  VS Code "Check before release", CI frontend job, AGENTS.md "Team workflow".
- Test: `cd backend && uv run pytest -q` → 91 passed; `cd frontend && npm run check` passes, also without the
  generated `next-env.d.ts` and `.next/` (as in CI); all six Mermaid diagrams render with mermaid 11 (checked in a
  browser), no syntax errors.

### 2026-10-19 · WORKFLOW.md, English only, drawn diagrams
- Plan: one place for the actual work; no Chinese in the repo; nicer diagrams (team chose beautiful-mermaid, style A).
- Changes: `WORKFLOW.md`; English `cleaned_layer_v1.0.md` and `build_manual.md`; `SETUP_zh.md` removed;
  `docs/diagrams/` (6 `.mmd` + `.svg`), `frontend/scripts/render-diagrams.mjs`, `npm run diagrams[:check]`, CI step.
- Test: `cd backend && uv run pytest -q` → 91 passed; `cd frontend && npm run check` and `npm run diagrams:check` pass;
  every SVG checked by eye in Chrome; no Chinese characters in any tracked file.

### 2026-10-19 · spec/ folder
- Plan: put everything teammates edit in one folder instead of hiding the rest with a VS Code workspace.
- Changes: `spec/` (spec, UI rules, designs, data design, open items, prompts, word lists, tasks) with its README;
  `team.code-workspace` removed; config paths, READMEs, AGENTS.md, WORKFLOW.md and two diagrams updated.
- Test: `cd backend && uv run pytest -q` → 91 passed; `npm run check` and `npm run diagrams:check` pass.

### 2026-10-19 · SPEC split, "Where is …?"
- Plan: smaller SPEC files without changing the spec; one clear answer to "where is the RAG / SQL / system prompt?".
- Changes: `spec/SPEC/` (11 files + index), README "Where is …?" with `ai-answer` diagram, links from WORKFLOW.md and
  `spec/README.md`, references updated, AGENTS.md rules for both.
- Test: split verified line for line against the original; `cd backend && uv run pytest -q` → 91 passed;
  `npm run check` and `npm run diagrams:check` pass.

### 2026-10-19 · spec/ in plain English
- Plan: make `spec/` readable for non-programmers without changing any requirement.
- Changes: humanizer skill installed; 14 files rewritten (six parallel agents); AGENTS.md writing rule.
- Test: a checker compared each file with its committed version (code spans, numbers, headings, list numbers,
  protected message and Q12 rows): all OK. Spot-checked the ranking, goal view and test 12 wording against the
  original. `cd backend && uv run pytest -q` → 91 passed.
