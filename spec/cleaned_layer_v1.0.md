# Cleaned Layer Design v1.0 (final)

Oct 14, 2026 · @Jessie · English translation of the team's original (the original is kept outside Git).

> All data are synthetic and for demo use only. This document combines two earlier ones, "Cleaned Layer Design and
> Cleaning Rules v0.1" and "Star Schema and SQL Concepts v0.2". Those two are kept as a record of the discussion.

## Summary of decisions

**Every design decision is final. Two things are still open: how n is counted waits for Gallup to confirm it, and the
benchmark is set in the evaluation phase.**

| # | decision | final |
| --- | --- | --- |
| 1 | Analysis table names | Analysis tables start with `dim_`, `fact_` or `agg_`, not `mart_` |
| 2 | Department column | Department analysis always uses the team's department from `dim_team`. `survey_responses.department` (the department at the time of answering) is kept but not used for analysis |
| 3 | Age / tenure bands | Used only inside team-level totals and never put in the agent database. They stay in `fact_survey_response` |
| 4 | Number of databases | The cleaned tables and the dim / fact / agg tables share one file, `engagement_clean.sqlite`. The agent has its own database |
| 5 | `dim_team.is_current` | Added. It means "the team still exists on the extract date". Today all 38 teams are 1 |
| 6 | Year t × year t+1 pairing table | Build `agg_team_engagement_outcomes`, which puts each team's year next to its following year. Rows with no next year are kept, and their next-year columns are NULL (empty) |
| 7 | GrandMean | Included, with one definition only: the mean of the 12 item means, so every item weighs the same |
| 8 | Teams with n < 5 | The agent never sees these teams' results. They stay in the cleaned layer, marked by `is_reportable`; the agent database holds only `is_reportable = 1` |
| 9 | `employees.department` | Removed. The department comes from `team_id` → `teams` → `departments` |
| 10 | Documents | This new document is the current one; the two older ones are kept as a record |
| 11 | Who gets the cleaning pipeline | Both the full package and the team package get the full Python + SQL pipeline. The answer key stays only in the full package's `dev/` |

Carried over from v0.2: there is no `dim_date`. `overall_satisfaction` lives in `fact_survey_response` and is not one
of the 12 items. `dim_team` stores only each team's state on the extract date; manager history stays in
`manager_assignments`.

## Layers and flow

**Data moves down one layer at a time and never changes the layer above it. Nobody changes the raw data, and the
agent reads only the last layer.**

| layer | where | contents | who may read it |
| --- | --- | --- | --- |
| raw | `data/*.csv`, `data/engagement_raw.sqlite` | the original v3.4 export (mixed date formats, inconsistent name casing), read-only | team members |
| cleaned | `cleaned/engagement_clean.sqlite` | the same 14 tables as raw, with values fixed and strict rules added | team members |
| star + agg | the same `engagement_clean.sqlite` | `dim_*`, `fact_*` (star tables for analysis) and `agg_*` (precomputed team totals) | team members |
| agent | `cleaned/agent_readonly.sqlite` | team-level content with `is_reportable = 1` only | the agent (the only database it may read) |

How a run works: Python reads the raw data and fixes values. SQL then builds the cleaned tables with a strict schema,
computes the dim / fact / agg tables, and copies the allowed content into the agent database. The run counts as done
only when every check passes. One command runs everything, and running it again gives the same result.

## Cleaning steps and rules

**Six steps, in order. The pipeline fixes only problems that are known and have exactly one right answer. When it
meets a value it does not recognise, it stops with an error instead of guessing.**

1. Read: read every raw CSV as text (`dtype=str, keep_default_na=False`). This way `4` does not become `4.0`, and
   blanks do not become NaN.
2. Fix dates: convert 5 columns to ISO `YYYY-MM-DD` (`created_at` becomes `YYYY-MM-DD HH:MM:SS`). Only
   `YYYY-MM-DD`, `YYYY/MM/DD` and `MM/DD/YYYY` (month first) are accepted. Any other format stops the run.
3. Fix names: match `department` and `owner` against the standard list, ignoring upper and lower case. Departments
   come from `departments.department_name`; owners are the five roles. A value with no match stops the run. Do not
   use `.title()`.
4. Convert types: Q01–Q12, counts and years become whole numbers; rates and scores become decimals. IDs
   (`response_id`, `team_id` and so on) always stay text. A blank becomes NULL.
5. Tidy the structure: remove `employees.department`. No other column is renamed.
6. Validate: load the data into the strict schema. Row counts must equal raw, every foreign key (link between tables)
   must hold, and every rule must pass. Then write the cleaning log.

**Only 5 tables change. The other 9 are copied as they are, with only their types converted:**

| table | what changes | expected count in v3.4 |
| --- | --- | --- |
| `employees` | `termination_date` to ISO; remove `department` | dates 152, names 206 (checked before removal) |
| `survey_responses` | `department` to its standard spelling | names 295 |
| `management_actions` | `due_date`, `created_at` to ISO; `owner` to its standard spelling | dates 15 + 15, names 8 |
| `action_followups` | `followup_date` to ISO | dates 21 |
| `decision_history` | `decision_date` to ISO | dates 19 |

**The cleaning log must total 731 changes: 222 dates and 509 names.** Any other total means something was missed or
changed twice. `_dataset_metadata` gets one row recording the cleaning date and version.

**Strict rules added in the cleaned layer:**

- Every date is ISO (`date(x) = x`).
- `owner` is one of the five roles, and a survey's `department` belongs to the same company.
- An action's due date is after its creation date. A follow-up date is after the creation date, and the action is
  not planned.
- On the extract date, an overdue action cannot be planned, and an action not yet due cannot be complete.
- The termination year is not before the hire year. A decision links to an action of the same team, item and day.

What cleaning does not do: it deletes no rows and fills in no values. The blank items of partial surveys and the blank
CX for teams without customers are correct as they are. It corrects no scores, and it does not recompute any column
that raw already has (for example `turnover_rate`).

## Star schema

**4 fact tables share 4 dims. Nothing links a survey to an employee, and no such link may be made.**

[embedded content: star schema v1.0 · 4 facts, 4 dims, PK / FK marked]

The facts sit in the middle and the dims on either side. Most analysis starts from `fact_survey_answer` (one survey ×
one item).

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

**Five join rules (how tables are combined):**

1. Always join on `survey_period` together with `dim_team.organization_id`, never on `survey_period` alone.
2. Build `fact_team_period` with LEFT JOIN so that no team disappears: missing business results stay NULL. Divide
   with `NULLIF(x, 0)`.
3. Department analysis always uses the department from `dim_team`. `department_at_survey` is only for checks.
4. Age and tenure live only in `fact_survey_response` (one row per survey). They are never copied to the 12 item
   rows.
5. After every JOIN, check that the row count did not grow.

Definition of `is_current`: 1 if the team still exists on the extract date (2026-10-09). The raw data has no disband
date yet, so all 38 teams are 1. A team disbanded later would be 0, and its past surveys would be kept.

## agg tables

**The agg tables hold precomputed team totals. They are computed from the dim and fact tables and stored as tables,
not views, so everyone gets the same numbers from the same data version. Teams with n < 5 are kept and marked by
`is_reportable`.**

| agg table | one row is | main columns | how it is computed | rows in v3.4 |
| --- | --- | --- | --- | --- |
| `agg_team_item_means` | one team × one year × one item | `item_mean`, `item_answers`, `n_respondents`, `is_reportable` | mean over respondents who answered the item (blanks skipped) | 1,368 (1,272 reportable) |
| `agg_team_hierarchy_means` | one team × one year × one level | `hierarchy_level` (Basic Needs, Individual, Teamwork, Growth, GrandMean), `level_mean`, `is_reportable` | mean of the level's item means; GrandMean = mean of the 12 item means | 570 (530 reportable) |
| `agg_team_engagement_outcomes` | one team × one year (t) | GrandMean in year t; CX / turnover / absenteeism / quality in year t+1; `is_reportable` | pair the same team's next year by `survey_year + 1`; no next year → NULL | 114 (the 38 rows for 2026 have NULL next-year columns) |
| `agg_team_composition` | one team × one category | age / tenure / work type, `headcount` | categories under 5 people are blank, with complementary suppression | 447 |

**Three definitions that must always agree. They are written once here, and everything else refers to them:**

- Item mean = `AVG(score)` for the same team × year × item, skipping blanks.
- Level score and GrandMean = the mean of the item means, with every item weighing the same. `overall_satisfaction`
  is never included.
- n = `survey_participation.response_count`, and `is_reportable` = n ≥ 5.

`score_delta` in `fact_action_followup`: the baseline is the latest released survey when the action was created, and
the comparison is the latest released survey at the follow-up. The difference is computed only when both have n ≥ 5;
otherwise it is NULL.

## Agent database and privacy rules

**The agent gets only `agent_readonly.sqlite`, which holds team-level content with n ≥ 5. The agent never gets the
raw or the cleaned database.**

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

Never in the agent database: `employees`, `manager_assignments`, `teams.manager_id`, `survey_responses`,
`fact_survey_response`, `fact_survey_answer`, means with `is_reportable = 0`, `_dataset_metadata`.

**Privacy rules (every layer):**

- n is the team's number of responses. When n < 5 for a team and year, no result is shown at all.
- Team level only. There are no department-level results, because subtracting them could reveal a small team. There
  are also no cross-tabs such as team × age. The README records this and why.
- Employee data is background only. It is offered only as team totals and never used for causal analysis or for
  conclusions about individuals. No output has individual-level detail: write "high staff turnover", not which
  manager left on which day.
- Survey data is never joined with `employees`. There is no key between them, and none may be built from age or
  tenure.
- Headcount categories under 5 people are hidden, with complementary suppression.

Checks after building: the agent database has no `employee_id`, `manager_id`, `response_id`, `age_band` or
`tenure_band` column, and the smallest n in every score table is ≥ 5.

## Python + SQL files, rules and automatic checks

**Python fixes values, and SQL builds the tables and does the calculations. One command, `python cleaning/run_all.py`,
runs everything. The full package and the team package contain the same pipeline.**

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

1. Raw is read-only. The code never writes to `data/`; all output goes to `cleaned/`.
2. Rerunnable: there are no manual steps and no hand edits in Excel.
3. When unsure, stop. Never use `errors='coerce'`, which turns errors into blanks.
4. Dates are stored as ISO text. Read them month first, and never use `dayfirst`.
5. Names are matched against standard lists. IDs are always text.
6. Every SQLite connection runs `PRAGMA foreign_keys = ON` first.
7. Table and column names are lower case with underscores. No column that raw already has is renamed.
8. Program output, and examples that tests print, never show an individual survey or employee.
9. Every output database records "SYNTHETIC – demo only".

**What `checks.py` validates:**

- Every cleaned table has the same row count as raw, `foreign_key_check` finds nothing, and every strict rule passes.
- The cleaning log totals 731 changes (222 dates, 509 names).
- The row counts of the dim, fact and agg tables match the expected numbers in the two tables above.
- The agent database has no personal columns, and its smallest n is ≥ 5.
- The team lead also compares the output with the full package's `dev/fixtures/clean_reference/`. The checks
  themselves never read the answer key, so the team package can run them too.

When you ask an AI to write the code, give it the AI coding notes from "Star Schema and SQL Concepts v0.2". Those notes
are updated to this document's final decisions while the pipeline is written.
