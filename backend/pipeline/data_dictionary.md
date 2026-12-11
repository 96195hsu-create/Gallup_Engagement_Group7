# data/app.db and data/agent.db — data dictionary

**ALL DATA ARE SYNTHETIC — FOR DEMO PURPOSES ONLY.** `data/app.db` is built by `backend/pipeline/build_app_db.py` from the
cleaned layer (`data/cleaned/engagement_clean.sqlite`, made by `backend/pipeline/run_all.py` from `data/raw/` v3.5;
design: `spec/cleaned_layer_v1.0.md`). Schema: `backend/pipeline/app_schema.sql` (SPEC v1.7 3.1). The database holds
**no individual employee or respondent rows, age or tenure**; survey data is team-level answer counts only. Decimal
values are stored as text and read back with `Decimal`. `data/agent.db` is built from `data/app.db` by
`backend/pipeline/build_agent_db.py` (SPEC 3.4, below). "Project-defined" marks what is ours, not the dataset's or Gallup's.

## Reference data (rebuilt from the cleaned layer)

| table | column | type | meaning |
| --- | --- | --- | --- |
| teams | team_id | text | `T001`…`T038` (dataset ids) |
| | team_name | text | `teams.csv` name as is |
| | headcount | int | current active + on-leave employees (team-level count only) |
| | department, department_type, region | text | from `departments.csv` / `teams.csv` |
| | (manager_id) | | SPEC column left out: it is an employee id (OPEN_ITEMS #46). The manager is the `team_members` row with `is_manager` 1 |
| team_members | member_id, team_id, display_name, is_manager, active | | kept by the manager in the app (Step 5 "Edit team list"); starts with "Demo Manager". Never in `agent.db`, never sent to a model |
| items | item_id | text | `Q00`…`Q12` (`overall_satisfaction` → `Q00`) |
| | text | text | verbatim Gallup wording (course use only). Q00 uses "…your company…" (PDF/SPEC) |
| | short_name | text | project-defined short name (`q12_items.csv` label) |
| | level | text | `basic` / `individual` / `teamwork` / `growth`; NULL for Q00 |
| | manager_driven | int | 1 for Q04, Q05, Q06, Q11 |
| surveys | survey_id | text | `2024-Annual`, `2025-Annual`, `2026-Annual` |
| | year | int | survey year |
| | date | date | `results_released` (Demo Profile: the survey's business date) |
| team_survey | team_id, survey_id | text | key; a missing row = no survey for the team |
| | n_respondents | int | team respondents; checked equal to `survey_participation.response_count`. **MIN_N applies to this** (team decision 2026-10-22, OPEN_ITEMS #30) |
| | n_eligible | int | team size (`survey_participation.eligible_count`). Response rate = n_respondents / n_eligible |
| item_counts | team_id, survey_id, item_id | text | key |
| | c1…c5 | int | number of answers 1…5. Item n = c1+…+c5 (partial responses leave items blank). Means are computed, never stored |
| benchmarks | survey_id, item_id, team_id | text | key; item `Q00`…`Q12` or `OVERALL`. Only teams with at least MIN_N respondents |
| | percentile | int | project-defined Synthetic Benchmark (SPEC 4.5): share of those teams' means in that survey at or below this team's, ×100, ROUND_HALF_UP, clamped 1–99 |
| business_years | year | int | one per survey year |
| | available_on | date | that year's survey date; the year's KPI values are available on D when `available_on ≤ D` |
| kpi_values | team_id, year, metric_id | | the eight metrics of SPEC 2.2 (`config.KPIS`; definitions project-defined, TBC). A metric that does not apply has no row |
| | value | text | Decimal; rates are fractions (0.2479), displayed ×100. The 12 months ending at that year's survey |
| earlier_actions | action_id | text | the dataset's decision id (`DEC…`); one row per `decision_history.csv` row |
| | item_id, decided_on | | the decision's item and date (cleaned: ISO dates) |
| | what_was_done | text | the decision's intervention, as written |
| | owner_role, due_date, status | | from the logged action (`management_actions.csv`), as written; NULL when none was logged |
| | outcome_assessment | text | positive / neutral / negative, shown as "Assessment at the time"; never re-scored |
| | follow_ups_json | text | `[{date, outcome_label, note}]` from `action_followups.csv`, in date order |
| | team_score, org_average | text | the values recorded in the decision text ("team 3.08 vs organization 3.47"); "Why chosen" only; never in `agent.db` |
| | situation, notes | text | the decision text and notes as written (not SPEC columns, OPEN_ITEMS #46); never in `agent.db` |

## App state (SPEC 3.1)

| table | notes |
| --- | --- |
| cycles | one active cycle per team; created at step 0 the first time a team is opened; `step` changes only through SPEC 5.2 actions (Demo 0 step numbers, OPEN_ITEMS #46). `ranking_id` / `linked_items_json` set by Set goal; `focus_item_ids_json` 1–3 items after "Confirm meeting record"; reminder toggles default on |
| goals | goal history; `baseline_year` = latest business year available on the set date; current goal has `replaced_on` NULL |
| rankings | `RankingResult` JSON written by code, once per team and survey, shared by every cycle of the team |
| carryovers | a carried-over commitment's choice: `bring` / `close_with_reason` / `decide_later` |
| reminders | derived previews (`due_7d`, `due_1d`, `overdue`, `monday_summary`), regenerated per cycle; nothing is sent |
| invites, input_forms | steps 3 and 4 (SPEC 15.2); empty until the manager uses them. Forms store no respondent identity, answer time or order |
| drafts | model output and unconfirmed edits; versioned per kind (`cards`, `kit`, `meeting_draft`, `plan_check_text`, `review_draft`); `source` = model / fallback / manager_edit |
| records | confirmed `meeting`, `plan_check`, `review`, `decision`, `cycle_close`; never overwritten (`replaced_by`); `frozen_values_json` holds display values |
| commitments | written when a meeting record is confirmed; `item_id` is a focus item; `owner_member_id` optional (reminders and plan check only); `due_date` optional; `progress` (step 6) and `status` (team-confirmed) are `not_started` / `in_progress` / `done` |
| chat_turns | chat history per team, after name replacement; `screen` = where the message was sent |
| feedback | the manager's Good (1), Fine (0) or Bad (-1) on a chat answer (`ref_id` = `chat_turns.turn_id`) or an AI draft (`ref_id` = `drafts.draft_id`); `note` input-checked, names replaced; changes no draft, record or step (project-defined, 2026-11-16) |
| team_view_prefs | Favorite view per team: item codes and chart names (JSON); no row = Default view (task 03 A5) |
| ui_events | clicks, blocked actions, guard hits, preference changes |
| agent_calls | one row per model call incl. failures: agent, mode, prompt version, deployment, input, tool calls, SQL, chunks, output, guard result, latency, tokens. Never the key or endpoint |

## data/agent.db (SPEC 3.4)

Read-only file (mode 0444) for the agents' tools, rebuilt after the app.db build and after every confirmed record
(`build_agent_db.build()`). Every table has `team_id`; the sandbox (`backend/tools/sandbox.py`) copies one team's rows
without it. Only survey years with at least MIN_N respondents that are released on `clock.today()`; a change against a
hidden year is NULL. Numbers are the app's own (`core/results.py`), unrounded (REAL). Names from any team's member list
are replaced by "Team member". Never: answer counts, the member list, owners, drafts, forms, reminders, preferences,
chat turns, agent calls, Q12 text, `team_score` / `org_average`.

| table | columns | meaning |
| --- | --- | --- |
| item_scores | year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents, mean_rank, percentile_rank, combined_rank, picked_this_cycle | one row per reportable year and item (Q00 has no level or rank). `level` is the level's name; `respondents` = the survey's respondents; ranks as in SPEC 4.10 (average ranks); `picked_this_cycle` = `strength` / `opportunity` / NULL, that survey's ranking result (OPEN_ITEMS #38) |
| level_scores | year, level, mean | the four need levels |
| overall | year, overall_mean, overall_percentile, respondents, response_rate | `response_rate` is a fraction |
| kpis | year, metric, value, direction | `direction` = `higher_is_better` / `lower_is_better`; rates are fractions |
| commitments | cycle, item_id, action_text, status, due_date, assigned | confirmed commitments (current record versions); `cycle` = cycle number; `assigned` = `yes` / `no`, never a name |
| history | cycle, item_id, decision_summary, date, follow_up_label | earlier actions (`cycle` NULL; what was done, the latest follow-up label) and the app's confirmed reviews and decisions |

## Cleaning log (`data/cleaned/cleaning_log.csv`, checked by `backend/pipeline/checks.py` on every build)

| column | values fixed |
| --- | --- |
| management_actions.due_date | 15 |
| management_actions.created_at | 15 |
| action_followups.followup_date | 21 |
| decision_history.decision_date | 19 |
| management_actions.owner (letter case) | 8 |

The cleaned layer also fixes `employees.termination_date` (152), `employees.department` (206, then dropped) and
`survey_responses.department` (295): 731 changes in total (222 dates, 509 names). app.db copies none of those columns.
