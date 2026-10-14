# Changelog: team documents and what changed in the code

Each entry: which team document changed, what it decided, and how the repo follows it. Newest first.
The full SPEC map is `docs/SPEC_CONFORMANCE.md`; open questions are in `docs/OPEN_ITEMS.md`.

## 2026-10-14 · Cleaned layer v1.0, ui_reference v2, build manual

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `Cleaned 層設計 v1.0（定案）.md` (@Jessie) | `docs/data/cleaned_layer_v1.0.md` (verbatim) | final; supersedes "Cleaned Layer 設計與清理守則 v0.1" and "Star Schema 與 SQL 概念 v0.2" |
| `ui_reference.md` v2 (team design canvas) | `docs/reference/ui_reference.md` (replaced) | the only file that changed in `gallup-codex-starter` (3) / `.zip` (2) |
| `Team Agent Demo 建置手冊.pdf` (13 p.) | `docs/reference/build_manual.md` (summary) | PDF not committed: 11.6 MB, and the manual warns its screenshots may contain the key |

### Code changes that follow them

**Data (cleaned layer v1.0)**
- New `cleaning/` pipeline exactly as the doc names it: `01_clean.py`, `02_clean_schema.sql`, `03_star.sql`, `04_agg.sql`,
  `05_agent_extract.sql`, `checks.py`, `run_all.py`. Outputs in `cleaned/` (git-ignored): `engagement_clean.sqlite`,
  `agent_readonly.sqlite`, `cleaning_log.csv`, `csv/`.
- `checks.py` passes every number in the doc: cleaning log 731 (222 dates, 509 names); dim_team 38, dim_survey_period 3,
  dim_q12_item 12, dim_action 100, fact_survey_response 3,691, fact_survey_answer 43,346, fact_team_period 114,
  fact_action_followup 138, agg_team_item_means 1,368 (1,272 reportable), agg_team_hierarchy_means 570 (530),
  agg_team_engagement_outcomes 114, agg_team_composition 447; agent DB without personal columns, minimum n ≥ 5.
- `data/build_app_db.py` now runs the pipeline and builds `app.db` from `cleaned/engagement_clean.sqlite`. Its own copy of
  the cleaning rules was removed, so the rules live in one place. Every app.db table is byte-identical to the previous build.
- The app still never reads `agent_readonly.sqlite` or row-level data: agents receive inputs from code (AGENTS rule 3).

**UI (ui_reference v2)**
- Tokens: page #F7F7F5, ink #242729, action green #007A3D, brand #009C4E, bands per the table; Libre Franklin + Newsreader;
  radius 8/12; borders, no shadows. Replaces the earlier Apple-style palette (the apple-design skill stays for interaction only).
- One task per screen: "STEP N OF 4", task title, one sentence; sticky bottom bar with one primary action.
- Folded sections closed by default: Why these three?, See all 12 items, Before the meeting, Gallup guidance, Last time on Qxx,
  What the team said, See the evidence side by side, Summary for the record.
- No right-hand panel: "Ask the assistant" opens a drawer from the top bar.
- Sidebar labels are verbs (Dashboard, Read results, Prepare, Record decisions, Review, Score record, Decision history),
  white with a green bar on the current item; below 768 px it becomes a top bar.
- Dashboard = your next step + three numbers + one chart; need levels moved to Score record (with Download CSV).
- Decline badge says "Dropped 0.17"; async buttons show a spinner and "…ing" text; inline SVG icons, no glyph icons; skip link.
- Demo 0 scope from the manual: Change goal, Adjust the plan and Reschedule review buttons removed from the screens;
  next-step choices (Keep going, New focus) appear only after Confirm review.

**Build manual**
- Item 08: the key is read from `GW_AZURE_OPENAI_KEY`, with SPEC's `AZURE_OPENAI_API_KEY` as fallback.
- First review date defaults to meeting date + `REVIEW_DEFAULT_DAYS` on the server (SPEC 6.5).
- Items 01–09 are tracked in `docs/OPEN_ITEMS.md`; item 01 conflicts with the task file (see there).

### Tests

85 passed (new: `tests/test_cleaning.py`, first-review-date default). Browser: dashboard, results with goal, why-these-three,
kit with assistant drawer and "Last time on Q07", 375 px layout without horizontal scroll.

## 2026-10-14 · Earlier the same day

See `docs/PROGRESS.md` for the skeleton, the SPEC conformance pass and the bug hunt (database lock, duplicate cycles).
