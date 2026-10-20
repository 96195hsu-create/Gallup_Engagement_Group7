# data/app.db — data dictionary

**ALL DATA ARE SYNTHETIC — FOR DEMO PURPOSES ONLY.** Built by `backend/pipeline/build_app_db.py` from the cleaned layer
(`data/cleaned/engagement_clean.sqlite`, made by `backend/pipeline/run_all.py` from `data/raw/` v3.4; design: `spec/cleaned_layer_v1.0.md`).
Schema: `backend/pipeline/app_schema.sql`. The database holds **no individual employee or respondent rows**; survey data is
team-level answer counts only. Decimal values are stored as text and read back with `Decimal`.

## Reference data (rebuilt from the cleaned layer)

| table | column | type | meaning |
| --- | --- | --- | --- |
| teams | team_id | text | `T001`…`T038` (dataset ids) |
| | team_name | text | `teams.csv` name as is (Demo Profile) |
| | department_name, department_type, region | text | from `departments.csv` / `teams.csv` |
| | manager_name | text | "Demo Manager" for every team (Demo Profile; dataset has manager_id only) |
| | headcount | int | current active + on-leave employees (team-level count only) |
| q12_items | item_id | text | `Q00`…`Q12` (`overall_satisfaction` → `Q00`) |
| | item_label | text | short label from `q12_items.csv` |
| | level | text | `basic` / `individual` / `teamwork` / `growth`; NULL for Q00 |
| | manager_driven | int | 1 for Q04, Q05, Q06, Q11 |
| | item_text | text | verbatim Gallup wording (course use only). Q00 uses "…your company…" (PDF/SPEC) |
| surveys | survey_id | text | `2024-Annual`, `2025-Annual`, `2026-Annual` |
| | date | date | `results_released` (Demo Profile: the survey's business date) |
| | fielding_start, fielding_end | date | organization-wide fielding window |
| team_survey | team_id, survey_id | text | key |
| | eligible_count | int | invited (`survey_participation.eligible_count`) |
| | n_respondents | int | team respondents; checked equal to `survey_participation.response_count`. MIN_N applies to this |
| item_counts | team_id, survey_id, item_id | text | key |
| | c1…c5 | int | number of answers 1…5. Item n = c1+…+c5 (partial responses leave items blank). Means are computed, never stored |
| percentile_table | item_id | text | `Q00`…`Q12` or `OVERALL` |
| | survey_id | text | Demo Profile: one curve per item **per survey** |
| | mean | text | anchor mean (Decimal) |
| | percentile | int | Synthetic Benchmark: share of reportable team means (n ≥ 5) in that survey at or below the anchor, ×100, ROUND_HALF_UP, clamped 1–99 |
| kpi_periods | period_id | text | = survey_id (Demo Profile: annual windows instead of quarters) |
| | measured_from, measured_to | date | the 12 months ending on the survey's last fielding day. Available on D when `measured_to ≤ D` |
| kpi_values | team_id, period_id, metric_id | text | `turnover_rate`, `absenteeism_rate`, `customer_experience_score`, `quality_score`; missing values are skipped |
| | value | text | Decimal; rates are fractions (0.2479), displayed ×100 |
| hist_actions | (management_actions.csv columns) | | cleaned: ISO dates, canonical owner role |
| hist_followups | (action_followups.csv columns) | | cleaned: ISO dates |
| hist_decisions | (decision_history.csv columns) | | cleaned: ISO dates; shown as written, never re-scored |

## App state (SPEC 3.1)

| table | notes |
| --- | --- |
| cycles | one active cycle per team; created at step 0 the first time a team is opened; `step` changes only through SPEC 5.2 actions |
| goals | goal history; `baseline_period_id` (Demo Profile) = latest period available on the set date; current goal has `replaced_on` NULL |
| rankings | `RankingResult` JSON written by code; the cycle's current ranking is the latest row |
| drafts | model output and unconfirmed edits; versioned per kind (`cards`, `kit`, `meeting_draft`, `plan_check_text`, `review_draft`); `source` = model / fallback / manager_edit |
| records | confirmed `meeting`, `plan_check`, `review`, `decision`; never overwritten (`replaced_by`); `frozen_values_json` holds display values |
| commitments | written only when a meeting record is confirmed or edited; `owner_is_manager` set by code |
| chat_turns | chat history per team |
| team_view_prefs | Favourite view per team: item codes and chart names (JSON); no row = Default view (task 03 A5) |
| ui_events | clicks, blocked actions, guard hits, preference changes |
| agent_calls | one row per model call incl. failures: agent, mode, prompt version, deployment, input, output, guard result, latency. Never the key or endpoint |
| llm_cache | SPEC 10 cache (not used in Demo 0) |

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
