# 00 — Read first (updated 2026-10-22)

The team handbook was revised on 2026-10-22. `docs/SPEC.md` **v1.7** and `AGENTS.md` follow it.

## Files in this project

| file | what it is | read when |
| --- | --- | --- |
| `AGENTS.md` | rules for every coding agent | always, first |
| `docs/SPEC.md` (v1.7) | the only normative build spec | always |
| `docs/tasks/03_ALIGN_WITH_HANDBOOK.md` | task: make the site match the decisions (Part A), then build the back end (Part B) | working on task 03 |
| `docs/tasks/04_CHAT_ASSISTANT.md` | task: build the chat assistant (Orchestrator, tools, SQL sandbox, output check) | working on task 04 |
| `docs/reference/ui_reference.md` | the running app's screens, colours, accessibility rules | any front-end work |
| `docs/reference/PROFESSOR_MATERIALS.md` | instructor facts | background |

The following older files were **deleted on 2026-10-22** because they were out of date. Their valid content is now in SPEC v1.7:
- task 01 (UI mockup);
- task 02 (Demo 0 build);
- `spec/UI_ONLY_PROMPT.md` and `spec/DEMO0_BUILD_PROMPT.md`;
- `spec/archive/SPEC_v1.5.md` (Demo 1 details are now SPEC 15).

If you find a copy of any of them in the repository, do not build from it.

## Void text

Old code, comments or copies of deleted files may still contain the text below. **Do not build from it.** If you find another conflict, follow SPEC v1.7 and note it in `docs/OPEN_ITEMS.md`.

| void text | use instead |
| --- | --- |
| Streamlit, `streamlit run …`, `st.data_editor`, `.streamlit/secrets.toml`, "Streamlit rerun" | Existing Next.js front end + FastAPI back end. Models are called only after a click or chat send. |
| MIN_N = 5; "fewer than 5", "from 5 respondents"; "fewer than 4 people responded"; "Gallup's default confidentiality threshold"; MIN_N compared with respondents | MIN_N = 4 compared with **team size**; `RESULTS_HIDDEN` = "Results are hidden because this team has fewer than 4 members." |
| Team Juniper, `team_juniper_2026.csv`, "Team Cobalt", Juniper KPI values (12.4%, 4.3%, 72.0, 88.9) | Demo team Support Center - Evening (SPEC 13.2). The case scorecard numbers survive only as `tests/fixtures/case_scorecard.csv`. The leak test uses "Enterprise Sales". |
| Percentile curves / anchors; `percentile_table` | Synthetic Benchmark = empirical cross-team percentile per survey (SPEC 4.5), stored in `benchmarks`. |
| `api_version 2024-10-21`, `response_format`, `LLM_TEMPERATURE`, `AZURE_OPENAI_API_KEY`, key in `.env`, `llm_cache` | Responses API `2025-03-01-preview` [TBC test], no temperature, `gpt-5.4`; key only in env var `GW_AZURE_OPENAI_KEY`. No LLM cache; saved step outputs are reused. |
| Five agents; Interface Agent | Four agents. |
| Orchestrator `classify` and intents; Results Analysis `explain_card`; Coach `gallup_qa`; `SCREEN_REQUEST_UNSUPPORTED`; `WHY_REDIRECT`; `OUT_OF_SCOPE`; `CLARIFY_*`; `NOT_IN_DOCS`; `DONE`; "Model-callable tools never return raw statistics" | The Orchestrator `chat` mode with 8 data tools, a SQL sandbox and Gallup retrieval (SPEC 6.1, 7.1, 8.2; task 04). Only five fixed chat cases (SPEC 6.4); everything else is answered conversationally and checked. In chat the model sees the team's numbers from tools, and every number is checked. |
| `CHAT_HISTORY_TURNS = 6` | 4. |
| Separate Action Assistant panel or buttons | Requests in the same chat panel, handed off to Plan & Follow-up (Demo 1). |
| Four KPIs only | Eight KPIs (SPEC 2.2); missing metrics are greyed in the goal selector. |
| Review statuses Done / Partly / Not done; `open` / `partial` / `not_done` | Not started / In progress / Done. |
| "Next annual update: {year} survey" (`NEXT_ANNUAL_UPDATE`) | "Next value: {year} survey" (`NEXT_VALUE`). |
| "Favourite", `CONFIRM_SAVE_DEFAULT` | "Favorite", `CONFIRM_SAVE_FAVORITE` / `CONFIRM_RESET_FAVORITE`. |
| "Team's view" | "Assessment at the time". |
| "Focus items" for the three ranked items; "exactly one chosen item" | "This cycle's items" = the three ranked items; **focus items** = 0–3 chosen in the meeting. |
| "Every commitment has an owner and a due date" as a requirement; typed owner names; `is_manager` name matching; owners in Decision History | Owner chosen from the team member list, optional (plan-check warning); used only for reminders; not in Decision History or `agent.db`. |
| Names replaced in quotes after the model; "Only what is in your notes is used"; notes blocked with `INPUT_BLOCKED` | Names replaced from the member list **before** the model. Notes are not blocked (passed as data). Additions are marked "AI suggestion". |
| Meeting length 20 / 30 / 45 | 20 / 30 / 45 / 60. |
| Steps 3, 4, several cycles, Action Assistant, Adjust the plan, Edit confirmed record built in Demo 0 | Demo 1 (SPEC 0.2, 15). Show "Soon". |
| `.docx` upload with `python-docx` | Only after the team approves `python-docx`; until then `UPLOAD_DOCX_PENDING`. |
| "SPEC v1.3", "v1.5", "v1.6" references; `docs/archive/` | SPEC v1.7. |
