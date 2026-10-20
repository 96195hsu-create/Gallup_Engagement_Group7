# Task 03 — Align the web app with the handbook (2026-10-19)

Owner: Group 7. Source of truth for this task: the team handbook "State of the Team Agent" (Chinese tab, revised 2026-10-19) and `docs/SPEC.md` v1.5. Where this file and SPEC disagree, **this file wins** (section 2 lists the overrides).

The app today is a Next.js front end at `http://localhost:3000` with a FastAPI (Python) back end. It is a UI demo: most numbers and AI text are placeholders or fixed strings. This task does two things:

- **Part A (now):** small, safe changes so the running site matches decisions the team has made.
- **Part B (next):** the real back end in phases (database → calculations → RAG → model client → agents), each phase merged on its own.

Work in the existing codebase and keep its stack. Do not port anything to Streamlit.

---

## 1. Before you start

1. Read, in this order: this file, `AGENTS.md`, `docs/SPEC.md` (v1.5), `docs/reference/ui_reference.md` (section S describes the running app), `docs/tasks/02_DEMO0_BUILD.md`.
2. Map the codebase and write `docs/CODEMAP.md`: where the front-end pages live, where the API routes live (`/api/health`, messages catalog, chat, meeting upload, survey data), where constants such as the minimum team size live, and where the Favourite view is stored. Do this before editing anything.
3. Run the existing tests and the dev servers once and note the baseline in `docs/CODEMAP.md`.
4. Make a branch per part (`align/part-a`, `align/b1-db`, …). One commit per checklist item where practical.

## 2. Overrides to SPEC v1.5 and older task files

| Topic | Old text | Use instead |
|---|---|---|
| Stack | Streamlit, `streamlit run app/main.py`, "never on a Streamlit rerun", `.streamlit/secrets.toml` | Next.js + FastAPI as built. Models are called only after a button click or a chat send, never on page load, route change or dropdown change. Secrets only in `.env` (git-ignored). |
| Demo team | Team Juniper, Cycle 1 on Q02, `team_juniper_2026.csv` | **Support Center - Evening** from dataset v3.4 (55 of 68 responded in 2026). Its history comes from the dataset's earlier actions (Q07 in 2024-11 and 2025-10, Q06 once). Juniper values may stay only as a unit-test fixture for the rounding tests; nothing in the UI mentions Juniper. |
| Percentile curves | "must pass through Team Juniper's pairs" | Synthetic Benchmark: a team's percentile on an item = share of all team means in the same survey (teams with n ≥ MIN_N) that are ≤ its mean, × 100, rounded half-up, clamped to 1–99. Same for overall and Q00. Label every percentile "Synthetic Benchmark". |
| MIN_N | Demo Profile in task 02 says 5 | **4** everywhere (results, levels, form, benchmark reportability). The dataset's own rule of 5 is not followed on this point. |
| Model API | `api_version 2024-10-21`, `response_format` | Responses API, `api_version="2025-03-01-preview"`, `max_output_tokens=1600` (never lower), `reasoning={"effort":"minimal"}`, no `temperature`. Default deployment **gpt-5.4** for every mode. `gpt-5.4-mini` only if the team later decides it for simple modes such as `classify`. |
| Agents | Five agents in old drafts | **Four**: Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up. No Interface Agent. A screen request in chat → `SCREEN_REQUEST_UNSUPPORTED`, no model call. |
| Steps 3 and 4, multiple cycles | In scope | **Demo 1.** Keep them as "Soon" in the sidebar; one active cycle per team in Demo 0. When built later: max 3 active cycles; the manager picks the cycle for each commitment in Step 5. |
| Email, invitations, reminders | Simulated | Stay **in-app previews only**. Nothing is sent. Leave a `notifications/` interface with a no-op sender so a real sender can be added once the team has permission. |

## 3. Security rules (unchanged, non-negotiable)

- The key lives only in the environment variable `GW_AZURE_OPENAI_KEY`. Never in code, notebooks, prompts, logs, commits, screenshots, test fixtures or API responses. `/api/health` may report the deployment name and whether a key is present; never the key or the endpoint hostname.
- Use only Group 7's resource (`gw-sb-07`). Never call or test another group's endpoint. If you find you can reach another group's resource, stop and tell the team so it can be reported to the instructor.
- Do not read `Dataset/dev/`. The repository stays private. Gallup PDFs stay in the git-ignored `rag/sources/`; Q12 item text is Gallup proprietary, course use only.
- Tests use `FakeLLM` and never call the real API.

---

## Part A — Make the current site match the decisions

Each item: change, then show where it was changed in the PR description.

- [ ] **A1. MIN_N 5 → 4.** One constant in the back end (`MIN_N = 4`) and the front end reads it from the API, not a literal. Update every user-facing string: "results show from 5" → "from 4", "fewer than 5 responses are hidden" → "fewer than 4 …", the form's "5 or more" → "4 or more". Search the whole repo for `5` near "respon", "people", "MIN_N" to catch the rest. Add a test that a team with 3 respondents is hidden and one with 4 is shown.
- [ ] **A2. Screen requests in chat.** If the chat endpoint still has any path that changes the screen from chat, remove it. A message like "show me Q07 over the years" returns exactly this text and changes nothing:
  `I can't change the screen from chat. Use the dropdowns on Survey overview to open a view, change the items, add a chart, or save or reset this team's Favourite view.`
  The `navigate` field in the chat response may still be used for "Go to Step N" buttons the assistant offers, but never to change a view on the manager's behalf.
- [ ] **A3. Fixed assistant messages** (keep the existing catalog; check these exist word for word):
  - why-question: "Survey scores don't tell us why they changed. Your team is the best source for that." plus a button to the conversation kit.
  - not covered: "The Gallup materials I have don't cover that."
  - model unavailable: says the results and plan are still shown.
  - Ask panel header: "About this team only. It won't guess why scores changed."
- [ ] **A4. Meeting notes upload (Step 5).** Accept `.txt`, `.docx` and `.pdf`. Parse in the back end (`python-docx` and `pypdf`; ask the team before adding `python-docx`, it is not in the allowed list yet). Limit 2 MB; reject other types with a clear message. Extracted text goes into the notes box for the manager to check; nothing is saved until "Confirm meeting record".
- [ ] **A5. Favourite view in the database.** Move the Favourite view from `localStorage` to the back end table `team_view_prefs(team_id, favourite_items_json, favourite_charts_json)`. Save and Reset happen only on the manager's click, with the confirm messages from SPEC (`CONFIRM_SAVE_DEFAULT`, `CONFIRM_RESET_DEFAULT`). No row = Default view. Until Part B1 exists, a small SQLite file is fine.
- [ ] **A6. Decision History notes.** Under "Earlier decisions" show the line: "These are the original records from the time. The organization average is for reference only." Show only this team's score, the organization average and the gap; never list or rank other teams. Do not combine "team's view" or review outcome labels into any score.
- [ ] **A7. Step 1 card fallback.** When there is no model text, each card shows exactly: "Selected by the ranking rule: mean rank and percentile rank, weighted equally." Label model text "AI draft".
- [ ] **A8. Reminders.** Step 6 shows reminder previews only (7 days before, 1 day before, overdue, Monday summary). Make sure no code path sends email or calendar invites.
- [ ] **A9. Labels.** Every screen keeps "Synthetic demo data"; percentiles keep "Synthetic Benchmark"; colour bands: ≥75 High (green), 50–74 Middle (yellow), <50 Low (red), always with the number and the text label.
- [ ] **A10. Health.** `/api/health` reports `llm: "azure"`, `deployment: "gpt-5.4"`, `key_present: true|false`, `min_n: 4`. Nothing else about the connection.

**Done when:** all A items checked, existing tests pass, new tests for A1, A2 and A5 pass, and a click-through of Dashboard → Steps 1, 2, 5, 6, 7 → Decision History shows no "5" threshold text and no Juniper.

---

## Part B — Build the real back end (one phase per PR)

Follow `docs/tasks/02_DEMO0_BUILD.md` for the details of each module, with the section 2 overrides. Keep the front end calling the same API shapes; replace placeholder data behind them.

**B1. Database (SQL).** `data/build_app_db.py` reads the raw dataset (`Dataset/data/engagement_raw.sqlite` and CSVs) and writes a team-level `data/app.db` (SQLite): teams (with department, department type, region), items, survey results (mean, counts 1–5, respondents, eligible headcount), need levels, percentile lookup, KPIs, cycles, goals, meetings, commitments, reminders, reviews, team_view_prefs, earlier actions (from the dataset's decision records), chat_turns, agent_calls, llm_cache. Clean date formats and letter case. No row-level responses, age or tenure in `app.db`. Neither the raw data nor `app.db` goes into Git. Only this script reads the raw data.

**B2. Calculations in code.** Means from counts with `Decimal` and ROUND_HALF_UP; change vs previous survey; Decline Indicator (drop ≥ 0.15); Synthetic Benchmark (section 2); need-level means (equal weight per item; lowest-percentile item per level); ranking (mean rank and percentile rank, average ranks for ties, equal weight; ties → Q01–Q06 first, then lower number; Business Goal never used). Expected for Support Center - Evening 2026: strength Q12; opportunities Q07 and Q02; overall 3.93 (+0.11), 71st. Write these as tests from `app.db`, not hard-coded in the app.

**B3. KPI definitions** (marked [To confirm] in the handbook; implement as written and list in `docs/OPEN_ITEMS.md`): turnover = departures ÷ average monthly headcount (all exits); absenteeism = unplanned absence hours ÷ scheduled hours; customer experience 0–100 (none for teams without external customers); quality 0–100. Store fractions, show percentages with one decimal. Between surveys show "Next annual update: 2027 survey"; never estimate.

**B4. RAG.** BM25 over the four handouts d01–d04 in `rag/sources/` (chunk with title, page, section, related Q12 items). Empty folder → empty results, everything else still works. Later: Q12 item pages and Gallup public pages (a team member owns the document list), then hybrid scoring 0.5 keyword + 0.5 `text-embedding-3-small`. Gallup quotes are verbatim with a source; project-written questions are labelled "Project-authored".

**B5. Model client.** One module wraps the Responses API with the section 2 settings, JSON output validated by Pydantic, empty output → wait and retry once, 429 → backoff, content filter → `CONTENT_FILTERED`, missing key → `MODEL_UNAVAILABLE` and the mode's fallback. Log every call to `agent_calls` without keys or hostnames. Placeholders such as `{{Q02.mean}}` in model text are filled by code just before display; the model never sees real numbers or a team ID.

**B6. Agents and modes (Demo 0 = the "Yes" rows).** Prompts in `prompts/`; the "must not" sections and `prompts/shared_rules.md` are owned by the team (create stubs, do not write them).

| Agent | Mode | Demo 0 | Fallback |
|---|---|---|---|
| Orchestrator | classify chat intent (explain card, why-question, Gallup question, navigate, screen request, out of scope) | Yes | out of scope, fixed reply |
| Results Analysis | card rationales | Yes | fixed line (A7) |
| Results Analysis | answer a question about a card | Yes | unavailable message |
| Conversation Coach | conversation kit | Yes | template agenda, no questions |
| Conversation Coach | Gallup Q&A | Yes | "not covered" / unavailable |
| Plan & Follow-up | extract meeting notes (quotes verbatim, names → "Team member", nothing not in the notes) | Yes | carried-over commitments only |
| Plan & Follow-up | review summary (no numbers, no causal claims, no effectiveness score) | Yes | none; manager writes it |
| Coach | revise kit; form themes | No | — |
| Plan & Follow-up | plan-check explanation (Demo 0 uses fixed wording); Action Assistant; invitation | No | — |

Every call: input guard (instruction-like text blocked) → code prepares input → model → output guard (numbers, sources, quotes, causal wording, individuals, leaks) → one regenerate with reasons → fallback → save as draft. Only the manager's confirm makes a record.

**B7. Chat sources.** A team member is designing how answers show sources. Add an optional `sources: [{title, page, url?}]` field to the chat response now and render it as a small list under the answer when present; leave the visual design to the team.

**Done when (Part B):** `scripts/demo_walkthrough` (headless, `FakeLLM`) drives Support Center - Evening through Steps 1, 2, 5, 6, 7 and asserts the records exist; with no key every screen works on fallbacks; SPEC section 13 tests that apply to Demo 0 pass.

---

## 4. What to report back

At the end of each part, write in `docs/PROGRESS.md`: what changed (files), tests added, anything you could not do and why, and new questions for the team. Put every assumption you made in `docs/OPEN_ITEMS.md`.

## 5. Still open (do not decide these yourself)

Usage limits on the GW resource; how to get permission to send email; the final RAG document list and permissions; chat source design; system prompt "must not" text; test scenarios and timeline; deployment.
