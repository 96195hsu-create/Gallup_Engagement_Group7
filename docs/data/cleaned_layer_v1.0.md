# Cleaned Layer Design v1.0 (final)

Oct 14, 2026 · @Jessie · English translation of the team's original (the original is kept outside Git).

> All data are synthetic, for demo use only. This document merges "Cleaned Layer Design and Cleaning Rules v0.1" and
> "Star Schema and SQL Concepts v0.2"; the two older documents are kept as a record of the discussion.

## Summary of decisions

**Every design decision is final; only "how n is counted" waits for Gallup's confirmation, and the benchmark is set
in the evaluation phase.**

| # | decision | final |
| --- | --- | --- |
| 1 | Analysis table names | Use `dim_`, `fact_`, `agg_`; not `mart_` |
| 2 | Department column | Keep `survey_responses.department` (the department at the time of answering), but analysis always uses the department from `dim_team` |
| 3 | Age / tenure bands | Stay in `fact_survey_response`, used only in team-level totals, never in the agent database |
| 4 | Number of databases | Cleaned tables and dim / fact / agg tables share one `engagement_clean.sqlite`; the agent has its own database |
| 5 | `dim_team.is_current` | Added; means "the team still exists on the extract date". All 38 teams are 1 today |
| 6 | Year t × year t+1 pairing table | Build `agg_team_engagement_outcomes`; rows without a next year are kept, with the next-year columns NULL |
| 7 | GrandMean | Included, with one definition only: the mean of the 12 item means (every item weighs the same) |
| 8 | Teams with n < 5 | Stay in the cleaned layer, marked by `is_reportable`; the agent database holds only `is_reportable = 1` |
| 9 | `employees.department` | Removed; the department comes from `team_id` → `teams` → `departments` |
| 10 | Documents | Start this new document; keep the two older ones as a record |
| 11 | Who gets the cleaning pipeline | The full Python + SQL pipeline goes in both the full package and the team package; the answer key stays only in the full package's `dev/` |

**Carried over from v0.2:** no `dim_date`; `overall_satisfaction` lives in `fact_survey_response` and is not one of
the 12 items; `dim_team` stores only the state on the extract date, and manager history stays in
`manager_assignments`.

## Layers and flow

**Data only moves down one layer and never changes the layer above; raw is never touched, and the agent reads only
the last layer.**

| layer | where | contents | who may read it |
| --- | --- | --- | --- |
| raw | `data/*.csv`, `data/engagement_raw.sqlite` | v3.4 original export (mixed date formats, inconsistent name casing), read-only | team members |
| cleaned | `cleaned/engagement_clean.sqlite` | the same 14 tables as raw, values fixed, strict rules added | team members |
| star + agg | the same `engagement_clean.sqlite` | `dim_*`, `fact_*` (star tables for analysis) and `agg_*` (precomputed team totals) | team members |
| agent | `cleaned/agent_readonly.sqlite` | team-level content with `is_reportable = 1` only | the agent (the only database it may read) |

**Flow:** Python reads raw and fixes values → SQL builds the cleaned tables with a strict schema → SQL computes dim /
fact / agg → SQL copies the allowed content into the agent database → the checks must all pass before the run counts
as done. One command runs everything, and a rerun gives the same result.

## Cleaning steps and rules

**Six steps, in order. Fix only problems that are known and have exactly one right answer; on any value it does not
recognise, stop with an error instead of guessing.**

1. **Read:** read every raw CSV as text (`dtype=str, keep_default_na=False`), so `4` does not become `4.0` and blanks
   do not become NaN.
2. **Fix dates:** convert 5 columns to ISO `YYYY-MM-DD` (`created_at` is `YYYY-MM-DD HH:MM:SS`). Accept only
   `YYYY-MM-DD`, `YYYY/MM/DD` and `MM/DD/YYYY` (month first); any other format → stop.
3. **Fix names:** match `department` and `owner` case-insensitively against the standard list (departments from
   `departments.department_name`, owners are the five roles); no match → stop. Do not use `.title()`.
4. **Convert types:** Q01–Q12, counts and years are integers; rates and scores are decimals; IDs (`response_id`,
   `team_id` and so on) are always text; blank → NULL.
5. **Tidy the structure:** remove `employees.department`; rename no other column.
6. **Validate:** load into the strict schema; row counts equal raw, every foreign key holds, every rule passes; write
   the cleaning log.

**Only 5 tables change; the other 9 are copied as they are (types converted only):**

| table | what changes | expected count in v3.4 |
| --- | --- | --- |
| `employees` | `termination_date` to ISO; remove `department` | dates 152, names 206 (checked before removal) |
| `survey_responses` | `department` to its standard spelling | names 295 |
| `management_actions` | `due_date`, `created_at` to ISO; `owner` to its standard spelling | dates 15 + 15, names 8 |
| `action_followups` | `followup_date` to ISO | dates 21 |
| `decision_history` | `decision_date` to ISO | dates 19 |

**The cleaning log must total 731 changes (222 dates, 509 names)**; any other number means something was missed or
changed twice. `_dataset_metadata` gets one row recording the cleaning date and version.

**Strict rules added in the cleaned layer:**

- Every date is ISO (`date(x) = x`).
- `owner` is one of the five roles; a survey's `department` belongs to the same company.
- The due date is after the creation date; a follow-up date is after the creation date, and the action is not planned.
- By the extract date: an overdue action cannot be planned, and one not yet due cannot be complete.
- The termination year is not before the hire year; a decision links to an action of the same team, item and day.

**Not done:** no rows deleted, no values filled in (the blank items of partial surveys and blank CX for teams without
customers are correct), no scores corrected, no column that raw already has recomputed (for example `turnover_rate`).

## Star schema

**4 fact tables share 4 dims; there is no key between surveys and employees, and none may be made.**

[embedded content: star schema v1.0 · 4 facts, 4 dims, PK / FK marked]

Facts in the middle, dims on either side; `fact_survey_answer` (one survey × one item) is where most analysis starts.

| table | one row is | key | main columns | rows in v3.4 |
| --- | --- | --- | --- | --- |
| `dim_team` | one team | PK `team_id` | team name, department, department type, region, `organization_id`, `is_current` | 38 |
| `dim_survey_period` | one company × one annual survey | PK `organization_id` + `survey_period` | `survey_year`, field period, release date | 3 |
| `dim_q12_item` | one item | PK `item_id` | item label, Gallup hierarchy level, level order | 12 |
| `dim_action` | one improvement action | PK `action_id`; FK `team_id`, `item_id` | type, owner, status, created, due | 100 (22 without a follow-up) |
| `fact_survey_response` | one survey | PK `response_id`; FK `team_id`, `survey_period` | status, `overall_satisfaction`, `department_at_survey`, `age_band`, `tenure_band` | 3,691 |
| `fact_survey_answer` | one survey × one item | PK `response_id` + `item_id`; FK `team_id`, `survey_period` | `score` 1–5 (no row for a blank item) | 43,346 |
| `fact_team_period` | one team × one year | PK `team_id` + `survey_period` | invited, responses, response rate, CX, turnover, absenteeism, quality, leavers, `is_reportable` | 114 |
| `fact_action_followup` | one follow-up | PK `followup_id`; FK `action_id` | follow-up date, outcome, `qualitative_feedback`, baseline / comparison period, `score_delta` | 138 |

**Five join rules:**

1. Always join `survey_period` together with `dim_team.organization_id`, never on `survey_period` alone.
2. Build `fact_team_period` with LEFT JOIN: missing business results stay NULL so no team disappears; divide with
   `NULLIF(x, 0)`.
3. Department analysis always uses the department from `dim_team`; `department_at_survey` is only for checks.
4. Age and tenure live only in `fact_survey_response` (one row per survey) and are never copied to the 12 item rows.
5. After every JOIN, check that the row count did not grow.

**Definition of `is_current`:** 1 if the team still exists on the extract date (2026-10-09). Raw has no disband date
today, so all 38 teams are 1; a team disbanded later would be 0, and its past surveys would be kept.

## agg tables

**agg tables are computed from dim / fact and stored as tables, not views, so everyone gets the same numbers from the
same data version. Teams with n < 5 are kept and marked by `is_reportable`.**

| agg table | one row is | main columns | how it is computed | rows in v3.4 |
| --- | --- | --- | --- | --- |
| `agg_team_item_means` | one team × one year × one item | `item_mean`, `item_answers`, `n_respondents`, `is_reportable` | mean over respondents who answered the item (blanks skipped) | 1,368 (1,272 reportable) |
| `agg_team_hierarchy_means` | one team × one year × one level | `hierarchy_level` (Basic Needs, Individual, Teamwork, Growth, GrandMean), `level_mean`, `is_reportable` | mean of the level's item means; GrandMean = mean of the 12 item means | 570 (530 reportable) |
| `agg_team_engagement_outcomes` | one team × one year (t) | GrandMean in year t; CX / turnover / absenteeism / quality in year t+1; `is_reportable` | pair the same team's next year by `survey_year + 1`; no next year → NULL | 114 (the 38 rows for 2026 have NULL next-year columns) |
| `agg_team_composition` | one team × one category | age / tenure / work type, `headcount` | categories under 5 people are blank, with complementary suppression | 447 |

**Three definitions that must always agree (written once here, referenced everywhere else):**

- Item mean = `AVG(score)` for the same team × year × item, blanks skipped.
- Level score and GrandMean = the mean of item means, every item weighing the same; `overall_satisfaction` is never
  included.
- n = `survey_participation.response_count`; `is_reportable` = n ≥ 5.

**`score_delta` in `fact_action_followup`:** baseline = the latest released survey when the action was created;
comparison = the latest released survey at the follow-up; the difference is computed only when both have n ≥ 5,
otherwise NULL.

## Agent database and privacy rules

**The agent gets only `agent_readonly.sqlite`: team-level content with n ≥ 5. Neither the raw nor the cleaned
database is given to the agent.**

| table in the agent database | source |
| --- | --- |
| `team_item_means` | `agg_team_item_means`, only `is_reportable = 1`, without `item_answers` |
| `team_hierarchy_means` | `agg_team_hierarchy_means`, only `is_reportable = 1` |
| `team_engagement_outcomes` | `agg_team_engagement_outcomes`, only `is_reportable = 1` |
| `team_composition` | `agg_team_composition` (small categories already suppressed) |
| `team_directory` | `dim_team` + current headcount (active + on leave), without `manager_id` |
| `team_periods` | `fact_team_period` (invited, responses, business results, leavers) |
| `action_followups` | `fact_action_followup` + `dim_action` (including `qualitative_feedback`, which managers wrote) |
| `organizations`, `departments`, `survey_periods`, `q12_items`, `decision_history`, `action_library` | cleaned tables copied as they are |

**Never in the agent database:** `employees`, `manager_assignments`, `teams.manager_id`, `survey_responses`,
`fact_survey_response`, `fact_survey_answer`, means with `is_reportable = 0`, `_dataset_metadata`.

**Privacy rules (every layer):**

- n = the team's number of responses; a team-year with n < 5 shows no result at all.
- Team level only: no department-level results (subtracting them could reveal a small team), and no team × age or
  similar cross-tabs. The README records this and why.
- Employee data is background: offered only as team totals; never used for causal analysis or conclusions about
  individuals, and no output has individual-level detail (write "high staff turnover", not which manager left on
  which day).
- Survey data is never joined with `employees`; there is no key, and none may be built from age or tenure.
- Headcount categories under 5 people are hidden, with complementary suppression.

**Checks after building:** the agent database has no `employee_id`, `manager_id`, `response_id`, `age_band` or
`tenure_band` column; the smallest n in every score table is ≥ 5.

## Python + SQL files, rules and automatic checks

**Python fixes values; SQL builds tables and computes; `python cleaning/run_all.py` runs everything in one command.
The full package and the team package contain the same pipeline.**

| file | contents |
| --- | --- |
| `cleaning/01_clean.py` | reads raw, fixes dates and names, converts types, writes clean CSVs and `cleaning_log.csv` |
| `cleaning/02_clean_schema.sql` | strict schema of the cleaned layer (adapted from `target_schema.sql`) |
| `cleaning/03_star.sql` | every `dim_` and `fact_` table |
| `cleaning/04_agg.sql` | every `agg_` table |
| `cleaning/05_agent_extract.sql` | builds the agent database |
| `cleaning/checks.py` | every validation; any failure stops the run |
| `cleaning/run_all.py` | deletes old outputs, runs 01–05 in order, then the checks |

**Rules:**

1. Raw is read-only: the code never writes to `data/`; all output goes to `cleaned/`.
2. Rerunnable: no manual steps, no hand edits in Excel.
3. When unsure, stop: no `errors='coerce'` (it turns errors into blanks).
4. Dates are stored as ISO text; month first, no `dayfirst`.
5. Names are matched against standard lists; IDs are always text.
6. Every SQLite connection runs `PRAGMA foreign_keys = ON` first.
7. Tables and columns are lower case with underscores; no column that raw already has is renamed.
8. Program output and examples printed by tests never show an individual survey or employee.
9. Every output database records "SYNTHETIC – demo only".

**What `checks.py` validates:**

- Every cleaned table has the same row count as raw; `foreign_key_check` is empty; every strict rule passes.
- The cleaning log totals 731 changes (222 dates, 509 names).
- dim / fact / agg row counts match the expected numbers in the two tables above.
- The agent database has no personal columns, and its smallest n is ≥ 5.
- The team lead also compares against the full package's `dev/fixtures/clean_reference/`; the checks themselves never
  read the answer key, so the team package can run them too.

**When asking an AI to write the code:** give it the AI coding notes from "Star Schema and SQL Concepts v0.2"; those
notes are updated to this document's final decisions while the pipeline is written.
