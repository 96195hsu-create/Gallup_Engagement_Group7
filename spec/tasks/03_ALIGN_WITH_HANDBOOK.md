# Task 03 — Align the web app with the handbook (updated 2026-10-22 for SPEC v1.7)

Owner: Group 7. Source of truth: `docs/SPEC.md` **v1.7**, which follows the team handbook "State of the Team Agent" (Chinese tab, revised 2026-10-22). Where this file and SPEC v1.7 disagree, **this task file wins** for this task; note the conflict in `docs/OPEN_ITEMS.md`. Read `docs/tasks/00_READ_FIRST.md` first. The chat assistant has its own task: `docs/tasks/04_CHAT_ASSISTANT.md`.

The app today is a Next.js front end at `http://localhost:3000` with a FastAPI (Python) back end. It is a UI demo: most numbers and AI text are placeholders or fixed strings. This task does two things:

- **Part A (now):** small, safe changes so the running site matches decisions the team has made.
- **Part B (next):** the real back end in phases (databases → calculations → RAG → model client → agents), each phase merged on its own.

Work in the existing codebase and keep its stack.

---

## 1. Before you start

1. Read these, in this order:
   1. `docs/tasks/00_READ_FIRST.md`
   2. `AGENTS.md`
   3. this file
   4. `docs/SPEC.md` (v1.7)
   5. `docs/reference/ui_reference.md` (the running app's screens; its numbers yield to SPEC)
2. Map the codebase and write `docs/CODEMAP.md`. Do this before editing anything. Cover where these live:
   - the front-end pages;
   - the API routes (`/api/health`, messages catalog, chat, meeting upload, survey data);
   - constants such as the minimum team size;
   - the Favorite view storage.
3. Run the existing tests and the dev servers once, and note the baseline in `docs/CODEMAP.md`.
4. Make a branch per part (`align/part-a`, `align/b1-db`, …). Make one commit per checklist item where practical.

## 2. What changed since the last version of this task (all in SPEC v1.7)

| Topic | Old | Now |
|---|---|---|
| Minimum size | "fewer than 4 people responded", "Gallup's default confidentiality threshold", compared with respondents | Compared with **team size** (`n_eligible`); text "Results are hidden because this team has fewer than 4 members."; no Gallup claim (source TBC) |
| KPIs | Four | **Eight** (2.2); four new ones must first be added to the dataset; unavailable metrics are grey and can't be chosen as the goal |
| Chat | `classify` intents, `explain_card`, `gallup_qa`, `SCREEN_REQUEST_UNSUPPORTED`, `WHY_REDIRECT` | Free conversation by the Orchestrator with tools and a SQL sandbox (task 04); five fixed chat messages only |
| Databases | One `app.db` | `app.db` (computation) + read-only `agent.db` (agent tools) |
| Names | Replaced inside quotes after the model | Replaced from the **team member list** before any text reaches a model (notes and chat) |
| Owners | Typed names, required | Chosen from the member list, optional (warning only), used only for reminders; not shown in Decision History |
| Focus | One chosen item | 0–3 focus items chosen in the meeting (recommended 1); commitments link to a focus item |
| Notes extraction | "Only what is in your notes is used" | Works mainly from the notes; additions marked "AI suggestion" for the manager to accept or remove |
| Meeting length | 20 / 30 / 45 | 20 / 30 / 45 / 60 |
| Labels | "Next annual update: 2027 survey", "Favourite", "Team's view", "Focus items" (Dashboard) | "Next value: 2027 survey", "Favorite", "Assessment at the time", "This cycle's items" |
| Percentiles shown for the demo team | 82nd / 24th / 38th (5-person comparison set) | 83rd / 23rd / 37th after MIN_N = 4 (same picks) |

## 3. Security rules (unchanged, non-negotiable)

- **Key.** It lives only in the environment variable `GW_AZURE_OPENAI_KEY`. It never goes into code, notebooks, prompts, logs, commits, screenshots, test fixtures or API responses.
- **Health endpoint.** `/api/health` may report the deployment name and whether a key is present. It never reports the key or the endpoint hostname.
- **Resource.** Use only Group 7's resource (`gw-sb-07`). Never call or test another group's endpoint. If you find you can reach another group's resource, stop and tell the team so it can be reported to the instructor.
- **Data and repository.**
  - Do not read `Dataset/dev/`.
  - The repository stays private.
  - Gallup PDFs stay in the git-ignored `rag/sources/`.
  - Q12 item text is Gallup proprietary, course use only.
- **Tests** use `FakeLLM` and never call the real API.

---

## Part A — Make the current site match the decisions

For each item, make the change, then show where it was changed in the PR description.

- [ ] **A1. Minimum size 5 → 4, on team size.**
  - One back-end constant `MIN_N = 4`, compared with the team size of that survey (`n_eligible`). The front end reads it from the API, not from a literal.
  - Replace every user-facing string:
    - "results show from 5" → "results show for teams of 4 or more";
    - "fewer than 5 responses are hidden" → `RESULTS_HIDDEN` ("Results are hidden because this team has fewer than 4 members.").
  - Remove any claim that 4 is Gallup's threshold.
  - Search the whole repo for `5` near "respon", "people", "member", "MIN_N" to catch the rest.
  - Add a test: a team of 3 is hidden, a team of 4 is shown.
- [ ] **A2. Ask button and chat labels.**
  - Every page has an **"Ask"** button at the top right that opens the chat side panel; there is no separate Action Assistant panel.
  - Chat answers are labelled "AI-generated"; "AI draft" stays only on content waiting for confirmation.
  - Remove `SCREEN_REQUEST_UNSUPPORTED` and any path that changes the screen from chat.
  - Until task 04 wires the model, the panel keeps its current replies and "Go to" buttons. A "Go to" button changes the page only when the manager clicks it.
- [ ] **A3. Text catalog.** Make the messages catalog match SPEC 6.4 word for word:
  - the five fixed chat cases: `REFUSAL_INPUT`, `MODEL_UNAVAILABLE`, `CONTENT_FILTERED`, `OUTPUT_CHECK_FAILED`, `USAGE_LIMIT_HOURLY` / `USAGE_LIMIT_DAILY`;
  - the interface texts;
  - delete `WHY_REDIRECT`, `OUT_OF_SCOPE`, `CLARIFY_ITEM`, `CLARIFY_GENERIC`, `NOT_IN_DOCS`, `SCREEN_REQUEST_UNSUPPORTED` from the catalog. The model answers those cases conversationally (task 04).
- [ ] **A4. Meeting notes upload (Step 5).**
  - Accept `.txt` and `.pdf` (parsed in the back end with `pypdf`).
  - `.docx` is accepted only after the team approves `python-docx`; until then reply `UPLOAD_DOCX_PENDING`.
  - Limit 2 MB. Other types or larger files → `UPLOAD_UNSUPPORTED`.
  - Extracted text goes into the notes box. Nothing is stored before "Organize notes".
  - Notes are not blocked by the input check (SPEC 9.1).
- [ ] **A5. Favorite view in the database.**
  - Spell it "Favorite" everywhere; the button is "Save as favorite".
  - Move the view from `localStorage` to `team_view_prefs(team_id, favorite_items_json, favorite_charts_json, saved_on)`.
  - Save and Reset happen only on the manager's click, with `CONFIRM_SAVE_FAVORITE` / `CONFIRM_RESET_FAVORITE`. No row = Default view.
  - Until Part B1 exists, a small SQLite file is fine.
- [ ] **A6. Decision History.**
  - Rename "Team's view" → **"Assessment at the time"**.
  - Under "Earlier decisions" show `ORG_AVERAGE_NOTE`.
  - Show only this team's score, the organization average and the gap; never list or rank other teams.
  - Do not combine assessments or outcome labels into any score.
  - App commitments show no owner. Earlier decisions show the owner role as written.
- [ ] **A7. Step 1.**
  - Card fallback text exactly `CARD_FALLBACK`; model text labelled "AI draft".
  - The goal selector lists all eight KPIs; metrics this team has no data for are grey, cannot be selected, and show `KPI_NOT_AVAILABLE`.
- [ ] **A8. Step 2.**
  - Meeting length options 20 / 30 / 45 / 60.
  - The strength is always included; the manager ticks one or two opportunities (recommended one; default the first).
- [ ] **A9. Step 5.**
  - Replace "Only what is in your notes is used." with `NOTES_AI_NOTE`.
  - The Commitments tab gets:
    - a "Focus items" picker (1–3 of this cycle's items);
    - an item column limited to the focus items;
    - an owner select from the team member list (or none), with "Edit team list";
    - "AI suggestion" tags with Accept / Remove.
  - Missing owner or due date shows a plan-check warning but does not block "Confirm meeting record".
  - First review date defaults to meeting date + 30 days.
- [ ] **A10. Reminders.** Step 6 shows reminder previews only (7 days before, 1 day before, overdue, Monday summary) with template text. Make sure no code path sends email or calendar invites.
- [ ] **A11. Dashboard.**
  - Rename "Focus items" → **"This cycle's items"**.
  - Focus items appear only after the meeting record is confirmed.
  - The trend chart shows `NEXT_VALUE` ("Next value: 2027 survey").
- [ ] **A12. Step 7 and Survey overview.**
  - Step 7 shows this cycle's three items with the focus items marked.
  - The KPI line reads "71.8 before · Next value: 2027 survey".
  - Survey overview:
    - "Your charts" is a score-coloured table of this cycle's three items × years;
    - the "Items & chart" menu allows a line chart of up to 5 items and up to 3 charts;
    - business results show only the metrics the team has.
- [ ] **A13. Labels.**
  - Every screen keeps "Synthetic demo data".
  - Percentiles keep "Synthetic Benchmark".
  - Colour bands: ≥75 High (green), 50–74 Middle (yellow), <50 Low (red), always with the number and the text label.
- [ ] **A14. Health.** `/api/health` reports `llm: "azure"`, `deployment: "gpt-5.4"`, `key_present: true|false`, `min_n: 4`. Nothing else about the connection.

**Done when:**
- all A items are checked;
- existing tests pass;
- new tests for A1, A5, A7 (greyed KPI) and A9 (confirm with a missing owner) pass;
- a click-through of Dashboard → Steps 1, 2, 5, 6, 7 → Decision History shows none of these: "5" threshold text, "Team's view", "Favourite", "Next annual update", "Focus items" (on the Dashboard before the meeting).

---

## Part B — Build the real back end (one phase per PR)

Follow `docs/SPEC.md` v1.7 for every module. Keep the front end calling the same API shapes; replace placeholder data behind them.

**B1. Databases (SQL).**
- `data/build_app_db.py` reads the raw dataset and writes a team-level `data/app.db` with all tables in SPEC 3.1, including `team_members` and the eight KPI ids (new metrics stay NULL until the data owner adds them).
  - Means are computed from counts, not stored.
  - Clean date formats and letter case.
  - No row-level responses, age or tenure.
- `data/build_agent_db.py` writes the read-only `data/agent.db` (SPEC 3.4) and runs again after every confirmed record or commitment status change.
- Neither database goes into Git. Only the build script reads the raw data.

**B2. Calculations in code.** Implement these with `Decimal` and ROUND_HALF_UP:
- means from counts;
- change vs the previous survey;
- Decline Indicator (displayed change ≤ −0.15);
- Synthetic Benchmark over teams with team size ≥ 4;
- need-level means (equal weight per item; the lowest-percentile item per level);
- ranking (mean rank and percentile rank, average ranks for ties, equal weight; ties → Q01–Q06 first, then the lower number; the Business Goal is never used).

Expected for Support Center - Evening 2026: strength Q12 (83rd); opportunities Q07 (23rd) and Q02 (37th); overall 3.93 (+0.11), 71st. Write these as the SPEC 13.2 tests from `app.db`, not hard-coded in the app.

**B3. KPI definitions** (TBC in the handbook; implement as written in SPEC 2.2 and list in `docs/OPEN_ITEMS.md`):
- Store fractions; show percentages with one decimal.
- A metric that does not apply is NULL, never 0.
- Between surveys show `NEXT_VALUE`; never estimate.

**B4. RAG.**
- BM25 over d01–d04 in `rag/sources/` (chunk with title, page, section, related Q12 items).
- Passages: 3 per card item, 3 per ticked kit item plus 2 from d03, 3 in chat.
- An empty folder → empty results, and everything else still works.
- Gallup quotes are verbatim with a source; project-written questions are labelled "Project-authored".

**B5. Model client.**
- One module wraps the Responses API with the SPEC 10 settings. Step modes return JSON validated by Pydantic; the chat uses function calling.
- Failures:
  - empty output → wait and retry once;
  - 429 → back off;
  - content filter → `CONTENT_FILTERED`;
  - missing key → `MODEL_UNAVAILABLE` and the mode's fallback.
- Log every call to `agent_calls` with tokens and without keys or hostnames.
- First run `scripts/smoke_azure.py` to confirm the API version, `reasoning: minimal` and function calling work on gw-sb-07; record the result.

**B6. Agents and modes (Demo 0 = the "Yes" rows).** Prompts live in `prompts/`. The "must not" sections and `prompts/shared_rules.md` are owned by the team; create stubs and do not write them.

| Agent | Mode | Demo 0 | Fallback |
|---|---|---|---|
| Orchestrator | chat (task 04) | Yes | `MODEL_UNAVAILABLE` |
| Results Analysis | card rationales (once at Set goal / Change goal / Use new survey) | Yes | `CARD_FALLBACK` |
| Conversation Coach | conversation kit | Yes | template agenda, no questions |
| Plan & Follow-up | extract meeting notes (names replaced first, quotes verbatim, AI suggestions marked, no owners, nothing not in the notes) | Yes | carried-over commitments only |
| Plan & Follow-up | review summary (no numbers, no causal claims, no effectiveness score) | Yes | none; the manager writes it |
| Coach | revise kit (chat hand-off); form themes | No | — |
| Plan & Follow-up | plan-check explanation (Demo 0 uses template text); Action Assistant (chat hand-off); invitation | No | — |

Every step-screen call goes through these stages in order:
1. input check (notes are not blocked);
2. name replacement;
3. code prepares the input (placeholders for numbers);
4. the model;
5. output guard (numbers, sources, quotes, causal wording, individuals, leaks);
6. one regeneration with the reasons;
7. fallback;
8. save as a draft.

Only the manager's confirmation makes a record.

**B7. Chat.** Build it in task 04.

**Done when (Part B):**
- `scripts/demo_walkthrough.py` (headless, `FakeLLM`) drives Support Center - Evening through Steps 1, 2, 5, 6, 7 and asserts the records exist;
- with no key, every screen works on fallbacks;
- the SPEC v1.7 section 13 tests pass.

---

## 4. What to report back

At the end of each part, write in `docs/PROGRESS.md`:
- what changed (files);
- tests added;
- anything you could not do, and why;
- new questions for the team.

Put every assumption you made in `docs/OPEN_ITEMS.md`.

## 5. Still open (do not decide these yourself)

See SPEC v1.7 section 14. In particular:
- the Gallup source of the 4-member threshold;
- the definitions of the eight KPIs and the data for the four new ones;
- gw-sb-07 quota and usage limits;
- whether a focus item may be the strength or an item outside the three;
- the score colour scale;
- email permission;
- the RAG document list;
- the system prompts' "must not" text;
- who writes the eval sets;
- deployment;
- whether executives need a cross-team view.
