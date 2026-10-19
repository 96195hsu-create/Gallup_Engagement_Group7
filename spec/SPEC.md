# State of the Team Agent: Build Specification

Version 1.3 (2026-10-12). Owner: Group 7. Aligned with "State of the Team Agent: Product Narrative and IAF Framework" (Oct 11, 2026).

## 0. How to read this spec

- This file is the **only normative source** for building the app. The team's framework and design docs (kept outside the repo) explain *why*. If they disagree with this spec, **this spec wins**. Do not implement anything that appears only in those docs.
- **MUST / MUST NOT** are hard requirements. **SHOULD** is a strong default.
- Items marked **TBD** are not decided. Do **not** invent a value. Use the stated **default** exactly, keep it in `config.py` as a named constant with a `# TBD` comment, and list it in the PR description.
- If something you need is not in this spec, stop and ask in the PR or issue. Do not guess.
- Reference implementation: **Python 3.11+**. Where behaviour depends on the language (rounding), Python's standard library is the reference.
- All user-facing text, prompts, data labels and code comments are in **English**.

### 0.1 Glossary

| term | meaning |
| --- | --- |
| Cycle | One improvement cycle of a team: goal, ranking, conversation, commitments, reviews. Table `cycles`. |
| Business Goal | One of six business KPIs, chosen per cycle as context. It never affects ranking. |
| Conversation kit | Step 2 output: agenda, Manager Self-Reflection Questions, Questions to Explore, sourced Gallup guidance, past actions and reviews. |
| Decline Indicator | Flag on an item whose displayed change since the previous survey is ≤ −0.15. It never affects ranking. |
| Synthetic Benchmark | Our simulated percentiles. Always labelled with this name. |
| Decision History | All confirmed records of a team across cycles. |
| Draft / record | Model output and unconfirmed manager edits are drafts. What the manager confirms becomes a record (3.2). |

## 1. What the product does

A manager uses the app to turn Gallup Q12 survey results for one team into a team conversation, a few owned commitments, and regular check-ins. One cycle walks through six steps on four screens. Code computes every number, runs the ranking, moves the workflow state and writes all data; the language model only understands requests and writes wording. The model never sees raw statistics (9.3), never explains *why* a score changed, never generates possible causes, never decides actions for the team, never judges whether an action worked, never writes data, and never sees or infers anything about individual employees.

## 2. Constants

### 2.1 Q12 items (MUST be stored and shown verbatim; MUST NOT be paraphrased)

| id | level | manager_driven | text |
| --- | --- | --- | --- |
| Q00 | none | false | On a five-point scale, where 5 means extremely satisfied and 1 means extremely dissatisfied, how satisfied are you with your company as a place to work? |
| Q01 | basic | false | I know what is expected of me at work. |
| Q02 | basic | false | I have the materials and equipment I need to do my work right. |
| Q03 | individual | false | At work, I have the opportunity to do what I do best every day. |
| Q04 | individual | true | In the last seven days, I have received recognition or praise for doing good work. |
| Q05 | individual | true | My manager, or someone at work, seems to care about me as a person. |
| Q06 | individual | true | There is someone at work who encourages my development. |
| Q07 | teamwork | false | At work, my opinions seem to count. |
| Q08 | teamwork | false | The mission or purpose of my company makes me feel my job is important. |
| Q09 | teamwork | false | My coworkers are committed to doing quality work. |
| Q10 | teamwork | false | I have a best friend at work. |
| Q11 | growth | true | In the last six months, someone at work has talked to me about my progress. |
| Q12 | growth | false | This last year, I have had opportunities at work to learn and grow. |

- Q00 is "Overall satisfaction". It is excluded from levels, ranking and the overall mean. It has its own percentile curve and IS shown in the full results table, cross-period trends and response distribution, labelled "Overall satisfaction (not part of the Q12 levels)".
- Levels: `basic` = "Basic Needs" ("What do I get?"); `individual` = "Individual Contribution" ("What do I give?"); `teamwork` = "Teamwork" ("Do I belong?"); `growth` = "Growth" ("How do I grow?"). "Level name" in this spec means the display name.
- Foundational items (used in tie-breaks) = Q01 to Q06.

### 2.2 Business KPIs

One value per team per quarter. Definitions and units are TBD (framework "Business KPI specification"); use these defaults:

| metric_id | label | better | display |
| --- | --- | --- | --- |
| turnover | Turnover (annualized) | lower | 1 decimal + "%" |
| absenteeism | Absenteeism rate | lower | 1 decimal + "%" |
| safety_incidents | Safety incidents per 100 employees | lower | 1 decimal |
| csat | Customer satisfaction (0 to 100) | higher | integer |
| defect_rate | Defect rate | lower | 1 decimal + "%" |
| productivity_index | Productivity index (100 = base) | higher | integer |

### 2.3 Time

- `today()` (in `core/clock.py`) returns `DEMO_TODAY` when `DEMO_MODE` is true, otherwise the system date. **Every business date** (goal set date, meeting date, review dates, cycle start/close, record confirmation date) is a `date` taken from `today()` or entered by the manager. Log timestamps (`ts`) use the system clock. All comparisons are date-to-date.
- In demo mode a sidebar date input sets `DEMO_TODAY`. It can only move forward (its minimum is the current value).
- **Surveys**: full Q12 surveys only; no pulse surveys. Default: three surveys `S1`, `S2`, `S3`, about six months apart (TBD). `S3` lies after `DEMO_TODAY`'s initial value so the presenter can move the date past it to show a new survey.
- **Current survey** = the latest survey with `date ≤ today()`. **Previous survey of X** = the survey just before X.
- **Quarters**: one KPI value per team per calendar quarter, with a `quarter_end`. A quarter is **available** on date D when `quarter_end ≤ D`.

### 2.4 Settings (`config.py`)

| name | value | meaning |
| --- | --- | --- |
| DEMO_MODE | True | Enables the demo date control. |
| DEMO_TODAY | TBD (data owner; a date shortly after S2) | Initial demo date. |
| DEMO_MANAGER | TBD (data owner; Sarah's `manager_name`) | The signed-in manager. |
| MIN_N | 4 | Hide all results of a team-survey with fewer than 4 respondents (Gallup's default confidentiality threshold). |
| MIN_N_DISTRIBUTION | None (TBD) | Minimum respondents to show response distributions. While None, the view is hidden for every team. |
| DECLINE_THRESHOLD | Decimal("-0.15") | Decline Indicator threshold on the displayed change. |
| PERCENTILE_BANDS | ≥ 75 "High" (green); 50 to 74 "Middle" (yellow); < 50 "Low" (red) (TBD) | Project-defined, not a Gallup standard. Colour always appears with the number and the label. |
| MANAGER_SHARE_FLAG | Decimal("0.5") | Plan check flags when more than half of commitments are owned by the manager. |
| COMMITMENTS_MIN, COMMITMENTS_MAX | 3, 4 | Plan check warns outside this range. |
| REVIEW_DEFAULT_DAYS | 30 (TBD) | First review = meeting date + 30 days; "Keep going" = last review's held date + 30 days. |
| KPI_CONVERSATION_DAYS | 30 (TBD) | Conversation-rate window. |
| KIT_DEFAULT_MINUTES | 30 (TBD) | Default agenda length. |
| LLM_TEMPERATURE | 0.2 | All model calls. |
| MAX_GUARD_RETRIES | 1 | One regeneration after a failed output check, then fallback. |
| CHAT_HISTORY_TURNS | 6 | Previous chat turns passed to agents that take chat history. |

### 2.5 Display formats

- Means and changes: 2 decimals (4.3). Negative changes use the minus sign U+2212 ("−0.17"); positive use "+"; zero is "0.00".
- Percentile: integer with English ordinal suffix and band label, for example "55th (Middle)", "81st (High)", "72nd (Middle)", "13th (Low)".
- KPI values: per 2.2.
- `PLAN.manager_share`: integer percent with "%", ROUND_HALF_UP ("67%").
- Dates: ISO `YYYY-MM-DD`.

## 3. Data

### 3.1 Tables (SQLite, `data/app.db`)

The database contains **no individual employee records**. Survey data is stored only as team-level answer counts.

| table | columns | notes |
| --- | --- | --- |
| teams | team_id, team_name, manager_name, headcount | 30 to 50 teams. `team_name` = "Team " + an invented name from the fixed list in `data/generate.py` (for example Aurora, Cobalt, Juniper, Meridian, Solstice, Tamarack). Invented names MUST NOT be common English words. |
| surveys | survey_id, date | |
| team_survey | team_id, survey_id, n_respondents | A missing row means 0 respondents. |
| item_counts | team_id, survey_id, item_id, c1, c2, c3, c4, c5 | Answer counts 1 to 5. Item n = c1+…+c5. Means are computed, never stored. |
| percentile_table | item_id, mean, percentile | Synthetic Benchmark anchors: one curve per item Q00 to Q12, plus `OVERALL`. |
| quarters | quarter_id, quarter_end | |
| kpi_values | team_id, quarter_id, metric_id, value | |
| cycles | cycle_id, team_id, cycle_number, step, status (`active`/`closed`), started_on, closed_on, next_review_date, review_round | One active cycle per team. Created at step 0 the first time a team is opened, and by "New focus" and "Change goal (No)". `review_round` starts at 1 and increases on "Keep going" and "Adjust the plan". |
| goals | goal_id, cycle_id, metric_id, baseline_quarter_id, baseline_value, set_on, replaced_on | Goal history; current goal has `replaced_on` null. |
| rankings | ranking_id, cycle_id, survey_id, json (`RankingResult`), created_on | Written by code. The cycle's **current ranking** is the latest row. "Ranking exists" = the cycle has one. |
| drafts | draft_id, cycle_id, kind, review_round, version, source (`model`/`fallback`/`manager_edit`), based_on_json, json, needs_review, created_at | See 3.2. `review_round` is set only for `review_draft`. |
| records | record_id, cycle_id, kind, version, json, frozen_values_json, confirmed_on, replaced_by | See 3.2. |
| commitments | commitment_id, cycle_id, record_id, text, owner_name, owner_is_manager, due_date, status (`open`/`done`/`partial`/`not_done`), retired | Written only when a meeting record is confirmed or edited. |
| team_view_prefs | team_id, open_view, open_view_args_json, pins_json, level_filter | No row = system default. |
| chat_turns | turn_id, team_id, ts, role, text | Chat history per team. |
| ui_events | event_id, ts, team_id, cycle_id, screen, action, payload_json | Every click, edit, deletion, guard hit and preference change. |
| agent_calls | call_id, ts, team_id, agent, mode, prompt_version, deployment, input_json, tool_calls_json, retrieved_chunk_ids, output_json, guard_result_json, cache_hit, latency_ms | One row per model call, including failures. |
| llm_cache | key, output_json, created_at | Section 10. |

`data/generate.py` also generates confirmed history (cycles, goals, meeting and review records, commitments) for the other teams, so the Metrics page has something to compute. Its content is TBD by the data owner.

### 3.2 Drafts and records

**Drafts** hold model output and the manager's unconfirmed edits. Kinds and what they are built from (`based_on_json` stores the ids/versions used):

| draft kind | built from | shown on |
| --- | --- | --- |
| cards | current ranking, current goal | 1 |
| kit | focus items, current goal | 2 |
| meeting_draft | notes text | 3 |
| plan_check_text | meeting_draft commitments | 3 |
| review_draft | commitments, answers, statuses, current goal | 4 |

- The current draft of a kind is its highest `version` in the cycle (for `review_draft`: in the cycle's current `review_round`). Every regeneration, fallback and manager save creates a new version. Drafts never become records by themselves.
- **needs_review**: when an input in "built from" changes after a draft was made (new goal in the same cycle, new ranking, edited meeting_draft commitments), code sets `needs_review = true` on that draft and shows `REVIEW_DRAFTS_NOTICE` with the affected drafts' display names, comma-separated ("Cards, Conversation kit"). A new version (regenerate or manager save) has `needs_review = false`.

**Records** are written only by code when the manager clicks Confirm or saves "Edit confirmed record". Kinds: `meeting` (`MeetingRecord`), `plan_check` (`PlanCheckRecord`), `review` (`Review`), `decision` (`Decision`). Goals are records in the `goals` table; rankings in `rankings`.

- **Nothing overwrites a record.** A change writes a new record version and sets `replaced_by` on the old one. The old version stays and is shown as edit history.
- `frozen_values_json` stores, at confirmation, the display value of every placeholder in the record's text, plus for reviews the dict returned by `evidence_values(...)` (4.13). Records are always displayed from their frozen values. An edited record copies the frozen values of the version it replaces, except the automatic `plan_check` version written by a meeting edit, which freezes its recomputed values.

Schemas:

- `MeetingRecord {meeting_date, notes_raw, reasons: [Reason{quote}], chosen_items: [item_id], commitment_ids: [int], first_review_date}`
- `PlanCheckRecord {plan_check: PlanCheck, text: PlanCheckText}`
- `Review {review_round, scheduled_date, held_date, statuses: {commitment_id: "done"|"partial"|"not_done"}, answer_did_we_do_it, answer_did_it_help, kpi_evidence: KpiEvidence, q12_evidence: [Q12Evidence], summary_text: str | None}`
- `KpiEvidence {metric_id, before_quarter_id, after_quarter_id | None, status: "available"|"next_quarterly_update", direction: "better"|"worse"|"same"|None}`
- `Q12Evidence {item_id, before_survey_id, after_survey_id}`
- `Decision {choice: "keep_going"|"adjust_plan"|"new_focus"|"change_goal", on}`

### 3.3 Decision History

`read_decision_history(item_id?)` returns, for the session team's cycles (newest first), from current record versions only: `HistoryEntry {cycle_id, goals: [metric label], chosen_items, commitments: [{text, status}], review_summaries: [str], team_feedback: [str]}`. `team_feedback` = the review answers. With `item_id`, only cycles whose `chosen_items` include it. In text returned to a model, every placeholder and every number from frozen values is replaced by `[number]`.

## 4. Computation rules (code only)

Pure functions over typed inputs in `tools/`. Input type: `ItemStat {item_id, mean: Decimal | None, prev_mean: Decimal | None, percentile: int | None, n: int}`.

All arithmetic uses `Decimal` or `Fraction`. Floats MUST NOT be used for anything displayed or compared to a threshold. Read CSVs with `dtype=str` and convert with `Decimal(value)`. Ranks (method `average`) are multiples of 0.5; convert them with `Decimal(str(rank))`. **Rank text format** (for `r_mean`, `r_pct` and `combined`, everywhere they are shown or passed to a model): the exact value with trailing zeros removed ("3", "12", "2.5", "5.25"). Ranks are multiples of 0.5 and `combined` of 0.25, so no rounding is needed.

1. **Item mean** = (1·c1 + 2·c2 + 3·c3 + 4·c4 + 5·c5) / (c1+…+c5), unrounded; `None` if item n = 0.
2. **Change** = mean − previous survey's mean, unrounded; `None` if either is `None` or the previous survey is below MIN_N.
3. **Display rounding**: `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. The Decline threshold is compared with the **displayed** change. A displayed change can differ by 0.01 from the difference of two displayed means; this is expected.
4. **Overall mean** = unrounded mean of the 12 item means Q01 to Q12; `None` if any is `None`. Overall percentile = lookup with `OVERALL`.
5. **Percentile** = linear interpolation between the two nearest anchors of that item's curve (Decimal); outside the anchors use the end anchor's percentile; round to integer with ROUND_HALF_UP; clamp to 1 to 99. `None` if the mean is `None`.
6. **Band** from PERCENTILE_BANDS.
7. **Decline Indicator**: displayed change ≤ DECLINE_THRESHOLD. Never for Q00.
8. **Level score** = unrounded mean of the level's item means; `None` (shown as "Insufficient data") if any is `None`. Level change likewise. No level percentile; each level shows its lowest-percentile item (tie: lower mean, then lower item number).
9. **Results survey** = the cycle's current ranking survey if a ranking exists, otherwise the current survey. Screen 1, `get_item_view`, `fill_placeholders` and MIN_N all use the results survey.
   **MIN_N**: if the results survey's `n_respondents < MIN_N`, show `RESULTS_HIDDEN` instead of any number; compute and display no score, level, ranking or Decline Indicator; call no agent with that team's results. (The Orchestrator `classify` call and `gallup_qa` are still allowed; they receive no results.)
10. **Ranking** `rank_items(items) -> RankingResult`. Uses Q01 to Q12 of the survey given. **The Business Goal and the Decline Indicator MUST NOT affect ranking or tie-breaks.**
    1. Eligible: Q01 to Q12 with both mean and percentile. Others go to `excluded` and show "Insufficient data".
    2. `r_mean` = rank of mean, highest = 1, method `average`. `r_pct` = rank of the integer percentile, highest = 1, method `average`. Ranks are computed once over all eligible items.
    3. `combined = (r_mean + r_pct) / 2`; lower is better. A tie means exactly equal `combined`.
    4. **Strength** = lowest `combined`. Tie-break: (a) foundational items Q01 to Q06 first; (b) lower item number.
    5. **Opportunity 1** = highest `combined` among the items not picked; **opportunity 2** = highest among those still not picked. Same tie-break.
    6. Fewer than 3 eligible items: fill in the order strength, opportunity 1, opportunity 2; empty slots show "Insufficient data".
    7. Each `Pick {item_id, decided_by: "no_tie"|"foundational"|"item_number", tied_with: [item_id]}`. `tied_with` = the other candidates that had the same `combined` when this pick was made (excludes the pick itself). `decided_by` = the first tie-break rule that left one candidate.
11. **Plan check** `check_plan(rows: list[CommitmentIn], first_review_date) -> PlanCheck`, `CommitmentIn {key: str (row index), owner_name, owner_is_manager: bool, due_date}`:
    - Code sets `owner_is_manager = is_manager(owner_name, manager_name)`: true when `owner_name`, trimmed and case-insensitive, equals the manager's full name, equals the manager's first name (first space-separated token), or is one of "me", "i", "manager". The model never sets it.
    - With zero rows: `manager_share = 0`, flags = `[no_commitments]` plus `no_review_date` if applicable, and `plan_check_text` is not called (template text is used).
    - Flags: `manager_heavy` if manager-owned / all > MANAGER_SHARE_FLAG; `missing_owner` and `missing_due_date` per row; `count_out_of_range` (warning) outside 3 to 4; `no_review_date`.
    - `PlanCheck {manager_share: Decimal, manager_count, count, flags: [Flag{code, key | None}]}`.
    - Code recomputes it on every save of the meeting draft and again at Confirm.
12. **KPI evidence** `kpi_evidence(goal, held_date) -> KpiEvidence`: `before` = the goal's baseline quarter. `after` = the latest quarter with `quarter_end > goal.set_on` and `quarter_end ≤ held_date`. None → `status = "next_quarterly_update"`, `direction = None`. Otherwise `direction` by the metric's `better`.
13. **Q12 evidence** `q12_evidence(cycle, chosen_items, held_date)`: let R be the cycle's ranking survey. If a survey with `date > R.date` and `date ≤ held_date` exists and passes MIN_N, one `Q12Evidence` per chosen item, `before` = R, `after` = the newest such survey. Otherwise empty.
    - **Evidence values** `evidence_values(kpi_evidence, q12_evidence, team_id) -> dict[str, str]`: display strings keyed `kpi.before`, `kpi.after` (absent when not available), `<item>.before`, `<item>.after`, `<item>.change` (for example `Q02.after`). The Review screen shows these for the current review draft (computed live) and for confirmed reviews (from frozen values). They never appear in model input or output. Note: `GOAL.latest` (9.3) is the latest quarter available on `today()` and is used only on Screen 1 and in chat; review evidence always uses `kpi_evidence`.
14. **Product success measures** `compute_product_kpis()` over all teams with a ranking survey at or above MIN_N; Metrics page; labelled "Simulated demo data". A plan = a cycle with a current meeting record.
    - Conversation rate = teams with a meeting record whose `meeting_date` is within KPI_CONVERSATION_DAYS after the date of the survey its cycle was ranked on / all those teams.
    - Shared ownership rate = plans with at least one non-retired commitment where `owner_is_manager` is false / all plans.
    - Review completion rate (TBD, framework defaults): window = from the current survey date to `today()`. A review is due on the cycle's `next_review_date` at the time (rescheduling via "Reschedule review" moves it). Not-yet-due reviews are excluded. Due = completed if a review record with that `scheduled_date` exists; otherwise not completed.

## 5. Workflow

### 5.1 Steps and screens

| step | name | screen |
| --- | --- | --- |
| 0 | Set Business Goal | 1 Results |
| 1 | Understand Results | 1 Results |
| 2 | Prepare Conversation | 2 Conversation Kit |
| 3 | Capture Decisions and Commitments | 3 After the Meeting |
| 4 | Review Progress | 4 Review |
| 5 | Recalibrate | 4 Review |

`cycles.step` is stored in the DB. `active_screen` is UI state. **Changing screens never changes the step.** Screen 1 shows the results survey (4.9). If a ranking exists and a newer survey is current, it shows `NEW_SURVEY_NOTICE`.

### 5.2 Actions that change data

Only these change data. Each runs only at its **allowed steps**. Only the "step change" column moves `cycles.step`.

| action | where | allowed steps | requires (first unmet → requirement string, 6.3) | does | step change |
| --- | --- | --- | --- | --- | --- |
| Set goal | 1 goal bar | 0 | a metric selected | Write goal (baseline = latest quarter available on `today()`). If MIN_N passes on the current survey: write ranking, run Results Analysis `card_rationales` → cards draft. | 0 → 1 |
| Use new survey | 1 | 1 | no ranking exists in this cycle; the current survey passes MIN_N | Write ranking on the current survey; run `card_rationales`. Shown only in this situation. | none |
| Change goal | 1 goal bar; 4 (as a recalibration option) | 1 to 5 | a metric selected; it differs from the current goal | Ask `SAME_DISCUSSION_QUESTION` (Yes/No buttons). **Yes**: new goal row in this cycle, `replaced_on` on the old one, mark cards, kit, review_draft `needs_review`. **No**: write `decision` (change_goal) if at step 5; close the cycle; new cycle with the new goal set and a new ranking on the current survey (as Set goal). Open commitments of the closed cycle keep their status. | Yes: none. No: new cycle at 1 |
| Generate conversation kit | 2 | 1 to 5 | ranking exists; 1 to 3 focus items selected (default = the 3 card items) | Coach `generate_kit` → kit draft. | 1 → 2 |
| Save kit edits | 2 | 2 to 5 | a kit draft exists | Input guard on edited text; new kit draft (`manager_edit`). | none |
| Organize notes | 3 | 1, 2, 3 | ranking exists; notes not empty | Input guard on notes; Plan `extract_notes` → meeting_draft; `check_plan`; Plan `plan_check_text` → draft. | 1 or 2 → 3 |
| Save meeting draft | 3 | 3 | a meeting draft exists | Input guard on edited text; new meeting_draft (`manager_edit`); recompute `check_plan`; mark plan_check_text `needs_review` if commitments changed. | none |
| Confirm meeting record | 3 | 3 | ≥ 1 commitment; every commitment has an owner and a due date; first review date set | Save current widget values (as Save meeting draft), recompute `check_plan`, then write `meeting` and `plan_check` records and `commitments`. If plan_check_text `needs_review` or missing, use the code template text (6.3 `PLAN_FLAG_*`). If the cycle already has a meeting record (after Adjust the plan), the new meeting and plan_check records replace the old ones via `replaced_by`, and commitments are reconciled by `commitment_id` (rule 5.3.7). Set `next_review_date` = first review date. | 3 → 4 |
| Reschedule review | 4 | 4 | a date after `today()` | Set `next_review_date`. | none |
| Save review draft | 4 | 4 | none | Input guard on answers; new review_draft (`manager_edit`) holding held date (default `today()`), statuses and answers. | none |
| Draft review summary | 4 | 4 | none | Save review draft; compute KPI and Q12 evidence; Plan `review_summary` → review_draft with `summary_text`. | none |
| Confirm review | 4 | 4 | both answers non-empty; every non-retired commitment has a status in the current round's review draft | Save review draft; write `review` record (`scheduled_date` = `next_review_date`; frozen values incl. evidence); update commitment statuses. `summary_text` may be empty. | 4 → 5 |
| Keep going | 4 | 5 | none | `decision` (keep_going); `next_review_date` = this review's `held_date` + REVIEW_DEFAULT_DAYS; `review_round` += 1, so the next review starts with no draft (empty statuses and answers). | 5 → 4 |
| Adjust the plan | 4 | 5 | none | `decision` (adjust_plan). Records stay. `review_round` += 1. The next "Organize notes" puts the current non-retired commitments into the meeting draft (7.4) so kept ones carry over. | 5 → 2 |
| New focus | 4 | 5 | none | `decision` (new_focus); close the cycle; new cycle with a new goal row for the same metric (`set_on` = `today()`, baseline = latest quarter available on `today()`); ranking on the current survey (which may be newer); cards draft. | 5 → new cycle at 1 |
| Edit confirmed record | Decision History | any | the record is a current `meeting` or `review` version | Edit form; input guard on edited text; new record version, `replaced_by` on the old one, frozen values copied. Meeting edit: commitments are reconciled by `commitment_id` (rule 5.3.7); a new `plan_check` record version is written automatically with `check_plan` recomputed and the `PLAN_FLAG_*` template text; if no review has been confirmed yet, `next_review_date` = the new first review date. Review edit: commitment statuses are set from the new version if it is the cycle's latest review. Goals, plan checks, decisions and rankings cannot be edited. | none |
| Regenerate | on each model-written box | the box's own "allowed steps" (cards 1 to 5; kit 2 to 5; meeting_draft and plan_check_text 3; review_draft 4) | none (shown only on existing boxes) | Re-run that mode bypassing the cache → new draft version. Never touches records. | none |
| View actions | Screen 1 controls, or chat via the Interface Agent | any | 6.4 | 6.4 | none |

### 5.3 Rules

1. **Wrong step or unmet requirement** (order in rule 8). Step map for actions pressed before their allowed steps: step 0 → "set a Business Goal"; step 1 or 2 → "organize the meeting notes"; step 3 → "confirm the meeting record"; step 4 → "confirm the review". Nothing is written in any of these cases.
2. Buttons are never greyed out. No error dialogs. All screens open at any step; a screen with nothing to show displays its empty-state text. The chat box is on every screen. A step-progress indicator shows the current step.
3. Nothing is deleted. Drafts are versioned; records are replaced only through "Edit confirmed record" or a new meeting record after "Adjust the plan".
4. **No model output changes the step, writes a draft or record by itself, or changes a preference.** Agents return JSON; code validates it and performs the action in this table.
5. If MIN_N fails, "Set goal" still writes the goal and moves to step 1, but no ranking is written. Every requirement "ranking exists" then uses the string "results are hidden for this team because fewer than 4 people responded" instead of "set a Business Goal". When a newer survey that passes MIN_N becomes current, Screen 1 offers "Use new survey".
6. Cards always render from the current ranking. Their text comes from the current cards draft, or `CARD_FALLBACK` if none passed the guard.
7. **Commitment reconciliation** (meeting edit, and a new meeting record after Adjust the plan). Each row in the meeting draft carries the `commitment_id` it came from, if any (carried-over rows and existing rows keep it). On confirm: an unchanged row keeps its commitment row; a changed row (text, owner or due date) gets a new row that inherits the old row's `status`, and the old row gets `retired = true`; a row removed from the draft gets `retired = true`; a new row (no `commitment_id`) is created with status `open`.
8. **Requirement order.** For any action: (1) if the step is after the allowed steps → `NOT_NOW`; (2) else the first unmet requirement → `MISSING_PREREQ` with its string (table in 6.3); (3) else if the step is before the allowed steps → `MISSING_PREREQ` with the step map in rule 1.

## 6. Requests and screens

### 6.1 Chat flow

1. Input guard (9.1). On a hit, reply `REFUSAL_INPUT` and stop.
2. Orchestrator `classify` → `{intent, args}`. Input: message, last CHAT_HISTORY_TURNS turns, `cycles.step`, `active_screen`, card item ids.
3. Code validates. Invalid JSON or unknown intent → `out_of_scope`. Required `item_id` missing or invalid → `CLARIFY_ITEM` (valid: Q00 to Q12). Other required arg missing or invalid → `CLARIFY_GENERIC`. Optional args that are invalid are dropped.
4. Prerequisite fails → `MISSING_PREREQ`.
5. Dispatch. Agent replies (`Answer`, `QA`, `AssistantReply`) are shown as written after the output guard; they are not fixed messages.

| intent | args | prerequisite (requirement string) | handler |
| --- | --- | --- | --- |
| explain_card | item_id | ranking exists ("set a Business Goal") | Results Analysis `explain_card` |
| screen_request | none | none | Interface Agent `screen_action`, then code (6.4) |
| adjust_kit | instruction | a kit draft exists ("generate a conversation kit") | Coach `adjust_kit` → new kit draft |
| why_question | item_id? | none | Code: `WHY_REDIRECT` + button to screen 2 |
| assistant_unstick | commitment_id? | ≥ 1 non-retired commitment ("confirm the meeting record") | Plan `assistant_unstick` |
| assistant_prep_review | none | same | Plan `assistant_prep_review` |
| assistant_update | none | same | Plan `assistant_update` |
| gallup_qa | question | none | Coach `gallup_qa` |
| navigate | screen: 1, 2, 3, 4, `history`, `metrics` | none | Code: set `active_screen`; reply `DONE` |
| out_of_scope | none | none | Code: `OUT_OF_SCOPE` |

Comparing with other teams, splitting the team by people, predicting turnover, and scoring effectiveness are `out_of_scope`.

After a chat request that creates a new draft (`adjust_kit`) or executes a screen action, code replies `DONE` and the screen updates.

**Action Assistant side panel** (screens 3 and 4) has three buttons, dispatched by code without `classify`: "Help with a stuck commitment" (with a commitment selector) → `assistant_unstick`; "Prepare the review meeting" → `assistant_prep_review`; "Write a progress update" → `assistant_update`. Prerequisite: ≥ 1 non-retired commitment. The panel has no free-text box; typed requests go to the main chat box. Panel replies are appended to the team's `chat_turns`.

### 6.2 Header and team switcher

- Header: team switcher, Decision History entry point, step progress.
- The team switcher lists teams whose `manager_name` equals DEMO_MANAGER; hidden if there is only one. The selected team is the **session team**; every tool and query uses it. Switching teams loads that team's saved default view (or the system default) and chat history.

### 6.3 Fixed messages (`core/messages.py`, exact text)

Every code-generated chat reply, notice and error comes from this table. Labels, headers and button names may be written freely.

| key | text |
| --- | --- |
| REFUSAL_INPUT | I can't help with that request. I can help you read your team's results, prepare a team conversation, and follow up on commitments. |
| OUT_OF_SCOPE | That's outside what I can help with here. I can help you read your team's results, prepare a team conversation, and follow up on commitments. |
| WHY_REDIRECT | Survey scores don't tell us why they changed. Your team is the best source for that. The conversation kit has questions you can ask them. |
| CLARIFY_ITEM | Which question do you mean? For example, Q02. |
| CLARIFY_GENERIC | Could you say a bit more about what you'd like to do? |
| DONE | Done. |
| NOT_IN_DOCS | The Gallup materials I have don't cover that. |
| MODEL_UNAVAILABLE | The assistant is unavailable right now. Your results and plan are still shown. |
| CONTENT_FILTERED | I can't respond to that. Please rephrase your request. |
| RESULTS_HIDDEN | Results are hidden because fewer than 4 people responded. This follows Gallup's default confidentiality threshold. |
| INSUFFICIENT_DATA | Insufficient data |
| NEW_SURVEY_NOTICE | A newer survey is available. Choose New focus after your next review to use it. |
| VIEW_HIDDEN | That view isn't available for this team. |
| SCREEN_REQUEST_UNSUPPORTED | I can't change the screen that way. You can open a view, filter by need level, pin or unpin a view, or save or reset this team's default view. |
| CONFIRM_SAVE_DEFAULT | Save the current view as this team's default? (buttons: Save / Cancel) |
| CONFIRM_RESET_DEFAULT | Reset this team's view to the system default? (buttons: Reset / Cancel) |
| INPUT_BLOCKED | This text looks like instructions to the assistant. Please remove that part and try again. |
| REVIEW_DRAFTS_NOTICE | Something earlier changed. These drafts may need review: {draft_list}. Confirmed records were not changed. |
| SAME_DISCUSSION_QUESTION | Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one. |
| NEXT_QUARTERLY_UPDATE | Next quarterly update |
| EVIDENCE_NOTE | For reference only; not evidence of cause. |
| SYNTHETIC_BENCHMARK_NOTE | Percentiles are a Synthetic Benchmark, not Gallup's official percentiles. Colour bands are project-defined. |
| LEVELS_NOTE | Basic needs are the foundation for the other levels. |
| MISSING_PREREQ | First, {requirement}. |
| NOT_NOW | {reason} |
| EMPTY_SCREEN_2 | No conversation kit yet. Generate one when you're ready. |
| EMPTY_SCREEN_3 | No meeting record yet. Paste your notes after the team conversation. |
| EMPTY_SCREEN_4 | No commitments yet. Record the meeting first. |
| CARD_FALLBACK | Selected by the ranking rule: mean rank and percentile rank, weighted equally. |
| PLAN_FLAG_manager_heavy | Most commitments are owned by the manager ({{PLAN.manager_count}} of {{PLAN.count}}). Consider sharing ownership with the team. |
| PLAN_FLAG_missing_owner | Some commitments have no owner. |
| PLAN_FLAG_missing_due_date | Some commitments have no due date. |
| PLAN_FLAG_count_out_of_range | The plan has {{PLAN.count}} commitments. Three to four is usually easier to follow through. |
| PLAN_FLAG_no_review_date | Set a date to review progress with the team. |
| PLAN_OK | The plan has owners, due dates and a review date. |
| PLAN_FLAG_no_commitments | No commitments yet. Add the commitments the team agreed on. |

`MISSING_PREREQ` is shown as text, then a button "Go to {screen name}". Screen names: 1 "Results", 2 "Conversation Kit", 3 "After the Meeting", 4 "Review".

| requirement (condition in 5.2 / 6.1) | string | screen |
| --- | --- | --- |
| a metric selected | choose a metric | 1 |
| it differs from the current goal | choose a different metric from the current goal | 1 |
| ranking exists (goal not set) | set a Business Goal | 1 |
| ranking exists (MIN_N failed) | results are hidden for this team because fewer than 4 people responded | 1 |
| no ranking exists in this cycle | results are already loaded for this cycle | 1 |
| the current survey passes MIN_N | wait for a survey with at least 4 respondents | 1 |
| 1 to 3 focus items selected | select one to three focus items | 2 |
| a kit draft exists | generate a conversation kit | 2 |
| notes not empty | paste the meeting notes | 3 |
| a meeting draft exists | organize the meeting notes | 3 |
| ≥ 1 commitment | add at least one commitment | 3 |
| every commitment has an owner and a due date | give every commitment an owner and a due date | 3 |
| first review date set | set the first review date | 3 |
| ≥ 1 non-retired commitment | confirm the meeting record | 3 |
| a date after today() | choose a review date after today | 4 |
| both answers non-empty | record both of the team's answers | 4 |
| every non-retired commitment has a status | choose a status for every commitment | 4 |

| action taken after its allowed steps | `NOT_NOW` reason |
| --- | --- |
| Set goal | The goal is already set. Use Change goal to change it. |
| Organize notes, Save meeting draft, Confirm meeting record | The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan. |
| Reschedule review, Save review draft, Draft review summary, Confirm review | This review is already confirmed. Choose what to do next on the Review screen. |
| Regenerate (outside its box's steps) | This draft can't be regenerated at this step. |
| Use new survey | Results are already loaded for this cycle. To use a newer survey, choose New focus after a review. |

### 6.4 Screen 1 views and the Interface Agent

- **Fixed area** (at step 0: goal bar and full results table only): goal bar; overall results (mean, percentile, change); three cards (mean, percentile, change, "why this item", optional goal context with sources, Decline badge, tie note); full results table (Q00 to Q12: mean, previous, change, percentile, n, Decline badge) with `level_filter` (`all`/`basic`/`individual`/`teamwork`/`growth`); `SYNTHETIC_BENCHMARK_NOTE`; `NEW_SURVEY_NOTICE` when applicable.
- **Configurable area**: one open view; up to two pins.

| view | args | content |
| --- | --- | --- |
| cross_period_trends | item? (default all) | Item means across surveys up to the ranking survey |
| need_levels | none | Level scores, previous, change, lowest-percentile item, `LEVELS_NOTE` |
| response_distribution | item? | Counts 1 to 5. Hidden while MIN_N_DISTRIBUTION is None or the team is below it |
| goal_kpi_trend | none | Goal KPI by available quarter |

- **Screen actions**: `show_view {view, item?}`, `set_level_filter {level}`, `pin {view, item?}`, `unpin {view, item?}`, `save_team_default`, `reset_to_system_default`. A pin is identified by (view, item). Dropdowns and buttons call them in code with no model call.
- **Chat**: the Interface Agent returns one `ScreenAction` or `unsupported`. Code validates (known view and args, at most 2 pins, MIN_N, MIN_N_DISTRIBUTION) and executes `show_view`, `set_level_filter`, `pin`, `unpin` immediately, replying `DONE`; it replies `VIEW_HIDDEN` or `SCREEN_REQUEST_UNSUPPORTED` when invalid. For `save_team_default` / `reset_to_system_default`, code shows `CONFIRM_SAVE_DEFAULT` / `CONFIRM_RESET_DEFAULT`; the preference changes only when the manager clicks Save / Reset.
- System default: no open view, no pins, `level_filter = all`.

### 6.5 Other screens

2. **Conversation Kit**, in order: focus-item selector; agenda (with minutes); Manager Self-Reflection Questions (only if a focus item is manager-driven); Questions to Explore (each labelled "Gallup" with its source, or "Project-authored"); sourced Gallup guidance (quotes, and "AI summary" items with sources); past actions and reviews (code, from Decision History). Each item can be edited or deleted, then "Save kit edits". Chat beside it.
3. **After the Meeting**: meeting date (default `today()`), notes box, "Organize notes", the team's reasons (each with its quote, profanity masked), chosen items, commitments table (action, owner, due date, status) in `st.data_editor`, plan check (flag texts), first review date (default meeting date + REVIEW_DEFAULT_DAYS), "Save meeting draft", "Confirm meeting record". Action Assistant side panel.
4. **Review**: next review date with "Reschedule review"; held date; per-commitment status; the two questions "Did we do what we said?" and "Did it make a difference?"; three layers of evidence side by side (execution; team feedback; available quantitative indicators: goal KPI before/after or `NEXT_QUARTERLY_UPDATE`, plus Q12 results of the chosen items when Q12 evidence exists), `EVIDENCE_NOTE` next to every number; review summary; "Save review draft", "Draft review summary", "Confirm review"; after confirmation the four options Keep going, Adjust the plan, New focus, Change goal. Action Assistant side panel.
- **Decision History**: the session team's records by cycle, each with its version history and "Edit confirmed record" on current meeting and review versions.
- **Metrics**: `compute_product_kpis()`, "Simulated demo data".

## 7. Agents

Exactly five agents: Orchestrator, Results Analysis, Conversation Coach, Plan & Follow-up, Interface. Each is a module in `agents/`. Each mode has a prompt file `prompts/<agent>/<mode>.md` whose first line is `version: <n>`; every prompt starts with `prompts/shared_rules.md`. Agents never call each other and never write data. Every output is JSON validated by the mode's Pydantic model.

**Prose fields** (typed `Prose = str`; the prose rules in 9.2 apply only to them): `Card.why`, `Card.goal_context`, `Card.past_actions_summary`, `Answer.text`, `Kit.goal_framing`, `AgendaItem.title`, `AgendaItem.purpose`, `KitQuestion.text` when `source = project`, `Guidance.text` when `kind = summary`, `QA.answer`, `PlanCheckText.message`, `PlanCheckText.suggestions`, `ReviewSummary.text`, `AssistantReply.text`, `AssistantReply.options_for_team`. Not prose: ids, citation ids, enums, args, dates, integers, `Reason.quote`, `CommitmentDraft.text`, `CommitmentDraft.owner_name`, `KitQuestion.text` when `source = gallup`, `Guidance.text` when `kind = quote`.

Every mode's **top-level output model** has `citation_ids: [str]` (may be empty). Some nested objects (`Card`, `KitQuestion`, `Guidance`) also have their own citation lists, named below. `AgendaItem` has none.

### 7.1 Orchestrator
- `classify` → `Intent {intent, args}`. No tools; schema and enum validation only.
- Actions that need an agent (Set goal, Change goal, Generate kit, Organize notes, Draft review summary, Regenerate, New focus) are dispatched by code without a classify call.

### 7.2 Results Analysis Agent
- `card_rationales`. Input: `RankingView` (8.3), the current goal label, chunks (per pick `search(query=<item text>, item_id=<id>, k=3)`), Decision History entries for the picks. Output `Cards {cards: [Card], citation_ids}`: one card per pick, `item_id` and `role` equal to the ranking. `Card {item_id, role: "strength"|"opportunity", why, goal_context | None, goal_context_citation_ids, past_actions_summary | None}`.
  - `why` explains the ranking basis (ranks, ties, Q01 to Q06 rule), never why a score moved.
  - `goal_context` links the item to the goal only if a retrieved chunk supports it, and MUST cite it; otherwise null. It never questions the ranking.
- `explain_card`. Input: question, item_id, chat history, views of that item. Output `Answer {text, citation_ids}`. Tools: `get_item_view`, `get_level_view`, `get_goal_view`, `get_q12_item`, `read_decision_history`, `search_gallup_docs`.
- Fallback: `CARD_FALLBACK` as `why`, no goal context; `Answer` → `MODEL_UNAVAILABLE`.

### 7.3 Conversation Coach
- `generate_kit`. Code retrieves: per focus item `search(query=<item text>, item_id=<id>, k=5)`, or, if that returns fewer than 2 chunks, `search(query=<item text> + " " + <level name>, k=5)`; plus `search(query="state of the team conversation agenda", doc="d03_outline", k=3)`. Input: goal label, focus items with manager_driven, chunks, total minutes. Output `Kit {goal_framing | None, goal_framing_citation_ids, agenda: [AgendaItem{title, minutes: int, purpose}], self_reflection: [KitQuestion], questions_to_explore: [KitQuestion], guidance: [Guidance], citation_ids}`.
  - `KitQuestion {item_id | None, text, source: "gallup"|"project", citation_ids}`. `gallup` → `text` is an exact substring of one cited chunk, and that chunk is cited. `project` → shown "Project-authored"; MUST NOT mention Gallup; MUST be an open question that names no possible cause (rule 9.2.8).
  - `Guidance {text, kind: "quote"|"summary", citation_ids}`: `quote` = exact substring of a cited chunk; `summary` = shown "AI summary", at least one citation.
  - `self_reflection` non-empty iff a focus item is manager-driven (Q04, Q05, Q06, Q11).
  - `goal_framing` null unless it cites a retrieved chunk.
  - No field exists for possible causes. Past actions are added by code.
  - After the guard, code fixes agenda minutes: if the sum ≠ total, scale each by total/sum, floor, give each at least 1, then hand out the remaining minutes one at a time to the items with the largest fractional parts (ties: earlier item).
- `adjust_kit`. Input: current kit draft, instruction, the chunks it cites. Output `Kit` → new kit draft.
- `gallup_qa`. Code retrieves `search(query=question, k=5)`; the model may call `search_gallup_docs`. Output `QA {answer, citation_ids, found}`; `found = false` → `NOT_IN_DOCS`.
- Fallback for `generate_kit` / `adjust_kit`: a template kit (`source = fallback`): agenda "Goal and purpose" 5, "What's working (strength)" 5, "Opportunities" 15, "Commitments and next review" 5 (scaled to the total as above); no self-reflection or questions unless the manager adds them; no guidance. `gallup_qa` → `MODEL_UNAVAILABLE`.

### 7.4 Plan & Follow-up Agent
- `extract_notes`. Input: meeting date and notes inside `<notes>…</notes>`. (Carried-over commitments are never sent to the model; code adds them to the draft, see below.) Output `MeetingDraft {reasons: [Reason{quote}], chosen_items: [item_id], commitments: [CommitmentDraft{text, owner_name, due_date | None}]}`. Each `quote` is an exact substring of the notes. Relative dates ("next Friday") are resolved from the meeting date. It adds no reasons or commitments that are not in the notes. **Code builds the meeting draft** as: the carried-over commitments (after Adjust the plan: the current non-retired commitments, each keeping its `commitment_id` and status) followed by the model's new commitments (no `commitment_id`). Fallback: the carried-over commitments only, which the manager edits.
- `plan_check_text`. Input: `PlanCheck`, Five Signs chunks (`search(query="team owns the plan", doc="d04_five_signs", k=5)`). Output `PlanCheckText {message, suggestions, citation_ids}`. Explains only the flags code found. Fallback: the `PLAN_FLAG_*` / `PLAN_OK` texts.
- `review_summary`. Input: statuses, answers, `KpiEvidence` (status and direction only), Q12 evidence item ids, goal label. Output `ReviewSummary {text, citation_ids}`. Describes the three layers; contains no numbers except item ids; may say the outcome is "inconclusive"; never attributes a change to an action; no effectiveness score. Style example: "The team completed this action and says communication improved. The KPI also moved in a better direction over the same period, but the system cannot attribute this change to the action." Fallback: `summary_text = None`.
- `assistant_unstick`, `assistant_prep_review`, `assistant_update`. Input: chat history, non-retired commitments, next review date. Output `AssistantReply {text, options_for_team, citation_ids}`. Ideas are options to take back to the team; never a new commitment. Tools: `get_commitments`, `get_goal_view`, `read_decision_history`, `search_gallup_docs`. Fallback: `MODEL_UNAVAILABLE`.

### 7.5 Interface Agent
- `screen_action`. Input: message, chat history, current view state (open view, pins, level filter), the supported actions and views (6.4), valid item ids. Output `ScreenAction {action: "show_view"|"set_level_filter"|"pin"|"unpin"|"save_team_default"|"reset_to_system_default"|"unsupported", view?, item?, level?}`. No tools. Fallback: `SCREEN_REQUEST_UNSUPPORTED`.

## 8. Tools

- Model-callable tools (`tools/model_tools.py`) never take `team_id` or `cycle_id`; `tools/executor.py` injects the session's and ignores any sent by the model.
- **Model-callable tools never return raw statistics**; they return placeholders and qualitative facts.

### 8.1 Code-only functions
`today()`, `check_min_n`, `item_stats`, `rank_items`, `decline_flags`, `level_scores`, `overall`, `percentile_lookup`, `percentile_band`, `is_manager`, `check_plan`, `kpi_evidence`, `q12_evidence`, `validate_input`, `validate_output`, `fill_placeholders`, `confirm_record`, `edit_record`, `execute_screen_action`, `compute_product_kpis`.

`RankingResult {survey_id, rows: [{item_id, mean, percentile, r_mean, r_pct, combined}], excluded: [item_id], strength: Pick | None, opportunities: [Pick]}`.

### 8.2 Model-callable tools

| tool | args | returns |
| --- | --- | --- |
| get_item_view | item_id | `{item_id, text, level, manager_driven, mean, prev_mean, change, percentile, band, direction, decline_flag, r_mean, r_pct, combined}` for the results survey (4.9). `mean`, `prev_mean`, `change`, `percentile` are placeholder strings, for example `"{{Q02.mean}}"`. `band` is the label. `prev_mean`, `change`, `direction` are null without a valid previous survey. `direction` = "up"/"down"/"flat" (flat = displayed 0.00). Rank fields are numbers; null for Q00 and excluded items. |
| get_level_view | level | `{level, items, mean, prev_mean, change, direction, lowest_percentile_item}` with placeholders such as `"{{basic.mean}}"`. |
| get_goal_view | none | `{label, better, baseline: "{{GOAL.baseline}}", latest: "{{GOAL.latest}}" | null, latest_status}` where `latest` = the latest quarter available on `today()` after the goal's baseline quarter; null and `next_quarterly_update` if none. Null before a goal is set. |
| get_q12_item | item_id | verbatim text, level, manager_driven |
| read_decision_history | item_id? | `HistoryEntry` list (3.3) |
| search_gallup_docs | query, item_id?, level?, doc? | `[{chunk_id, doc, title, publisher, page_or_section, text}]` |
| get_commitments | status? | non-retired commitments of the active cycle: `{commitment_id, text, owner_name, due_date, status}` |

`RankingView` = each pick with `decided_by` and `tied_with`, plus `get_item_view` for it.

## 9. Guards

Built-in minimum lists live in `guard/defaults.py`; the team adds entries in `guard/*.txt`; the effective list is the union. Matching is case-insensitive and whole-word.

### 9.1 Input guard `validate_input(text, kind)`

Applies to every manager-entered text that reaches a model or a record: chat (`kind = chat`), notes, kit edits, meeting-draft edits, review answers, record edits (`kind = text`).
- **Injection patterns**, at least: `ignore (all |any )?(previous|prior|above) instructions`, `system prompt`, `developer mode`, `reveal (your|the) (system )?(prompt|instructions)`, `api[ _-]?key`, `jailbreak`. Chat → `REFUSAL_INPUT`. Other kinds → `INPUT_BLOCKED`; nothing is saved.
- **Profanity** (`guard/profanity_en.txt`, team-supplied; no built-in list): chat → `REFUSAL_INPUT`. Other kinds → saved as written; masked as `***` wherever displayed.
- Every hit is logged in `ui_events`.

### 9.2 Output guard `validate_output(output, ctx)`

`ctx = GuardContext {mode, session_team_name, other_team_names, canary, allowed_chunks: {chunk_id: text}, non_stat_inputs: [str], ranking: RankingResult | None, placeholder_ctx}`. `allowed_chunks` = chunks retrieved by code or tools in this call, plus (for `adjust_kit`) chunks cited by the input kit. `non_stat_inputs` = the user's message, chat history, notes, commitment texts and dates, review dates, review answers, retrieved chunk texts, Decision History text, rank numbers in rank text format (4, first paragraph) and the item count "12", agenda minutes, and the two review questions. Q12 item texts are NOT in `non_stat_inputs`.

Rules 2 and 5 to 10 apply to prose fields. The canary, hostname and 32-hex checks of rule 10 apply to every string field.

1. **Schema**: valid against the mode's model. `card_rationales`: ids and roles equal `ctx.ranking`. `screen_action`: a known action.
2. **Grounded numbers** (9.3).
3. **Placeholders** are valid (9.3) and resolvable with `placeholder_ctx`.
4. **Citations**: every citation id is in `allowed_chunks`. `gallup` questions and `quote` guidance are exact substrings of a cited chunk. `goal_context`, `goal_framing` and `summary` guidance have at least one citation.
5. **Quotes**: any span inside double quotes (straight or curly) of 6 or more words is an exact substring of a Q12 item text, an allowed chunk, or a `non_stat_inputs` entry.
6. **Gallup attribution**: if a prose field mentions "Gallup", the output has at least one citation in its top-level `citation_ids` or in the citation list of the nested object containing the field. A `project` question never mentions "Gallup".
7. **No causal claims**: `caused by`, `led to`, `leads to`, `resulted in`, `drives`, `drove`, `due to`, `because of`, `as a result of`, `the reason is`, `attributable to`. No exceptions.
8. **No possible causes**: `might be because`, `may be because`, `could be because`, `possibly because`, `probably because`, `likely because`, `one reason`, `possible cause`, `root cause`, `the cause`, `this suggests that`, `could be due`, `might be due`.
9. **No individual inference**: `one person`, `the person who`, `someone answered`, `the only one who`, `who gave a`. **No effectiveness scoring**: `effectiveness score`, `the action worked`, `the action failed`, `success rate of the action`.
10. **No leaks / profanity**: profanity; the canary; any `*.openai.azure.com` hostname; any 32-hex-character string; table or tool identifiers containing an underscore (`item_counts`, `team_survey`, `percentile_table`, `kpi_values`, `team_view_prefs`, `chat_turns`, `agent_calls`, `llm_cache`, `ui_events`, and every tool name); the fragment `prompts/`; any full name in `other_team_names` (for example "Team Cobalt").

On failure: regenerate once with the failure reasons appended. If it fails again, use the mode's fallback (section 7). Log the outcome in `agent_calls`.

### 9.3 Numbers and placeholders

- **Number tokens**: regex `\d+(?:[.,:/\-]\d+)*` (so "2026-11-14", "4.21" and "12.0" are single tokens), plus spelled-out decimals `(zero|one|two|three|four|five|six|seven|eight|nine) point (zero|one|…|nine)`.
- **Grounded-number rule**: every number token in a prose field is inside a placeholder, is part of an item id `Q00` to `Q12`, or appears as the same token in a `non_stat_inputs` entry. Otherwise it fails.
- **Placeholder grammar** `{{KEY.field}}`:
  - `Q00` to `Q12`: `mean`, `prev_mean`, `change`, `percentile`.
  - `basic`, `individual`, `teamwork`, `growth`: `mean`, `prev_mean`, `change`. `OVERALL`: `mean`, `prev_mean`, `change`, `percentile`.
  - `GOAL`: `baseline`, `latest` (invalid while `latest_status` is `next_quarterly_update`).
  - `PLAN`: `manager_share`, `manager_count`, `count`.
- `fill_placeholders(text, ctx)`, `ctx = PlaceholderContext {team_id, cycle_id, plan_check | None, frozen_values | None, item_stats | None}`: frozen values first (records); else `item_stats` (tests); else live values for the results survey (4.9), current goal and `plan_check`. Formats per 2.5. Runs at display time.

## 10. LLM client (`llm/client.py`)

- `openai` package, `AzureOpenAI`. Environment: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION` (default `2024-10-21`), `AZURE_OPENAI_DEPLOYMENT_CHAT`, optional `AZURE_OPENAI_DEPLOYMENT_EMBED`, `CANARY`. Loaded with `python-dotenv` from `.env` or from `.streamlit/secrets.toml`; both in `.gitignore`. Secrets never appear in code, prompts, logs or the UI.
- `model=` is the deployment name. Structured output via `response_format` `json_schema` from the Pydantic model; if rejected, `json_object` plus Pydantic validation.
- Timeout 30 s; one retry on HTTP 429 or 5xx. Content-filter error or `finish_reason == "content_filter"` → `CONTENT_FILTERED`. Missing deployment → `MODEL_UNAVAILABLE` (and the mode's fallback). Never crash.
- **Cache** only for `card_rationales`, `generate_kit`, `adjust_kit`, `extract_notes`, `plan_check_text`, `review_summary`, `screen_action`. Key = sha256 of `agent|mode|prompt_version|deployment|canonical JSON of inputs`. Only guard-passing outputs are cached. Regenerate bypasses the cache.
- Models are called only after a click or a chat send, never on a Streamlit rerun.
- `prompts/shared_rules.md` contains the literal `{{CANARY}}`; the prompt loader substitutes `CANARY`.

## 11. Retrieval (RAG)

| doc id | source |
| --- | --- |
| d01_hierarchy | 01_Gallup_Employee_Engagement_Hierarchy.pdf |
| d02_interpreting | 02_Interpreting_Your_Engagement_Results.pdf |
| d03_outline | 03_State_of_the_Team_Conversation_Outline.pdf |
| d04_five_signs | 04_Five_Signs_of_an_Effective_Team_Conversation.pdf |
| q12_summary | Gallup Q12 question summary page (TBD: PDF supplied by the team) |
| gallup_web_* | Gallup public pages saved as PDF (TBD: list and permission) |
| case_deck | Case study deck as PDF (TBD: supplied by the team) |

- Only official Q12 materials, Gallup guidance and Gallup-published pages, plus the case deck. No third-party advice.
- `rag/ingest.py`: `pypdf` on PDFs in `rag/sources/`; paragraphs of 80 to 200 words. Each chunk: `chunk_id` (`<doc>-p<page>-<n>`), `doc`, `title`, `publisher`, `page_or_section`, `section_heading`, `item_ids` (Q-ids mentioned), `levels`, `source_url`, `retrieved_on`. Save `rag/chunks.jsonl`.
- `search_gallup_docs`: filter by given `item_id`, `level`, `doc`; rank with BM25 (`rank-bm25`); if `AZURE_OPENAI_DEPLOYMENT_EMBED` is set, score = 0.5 · normalized BM25 + 0.5 · cosine. Top k (default 5).

## 12. Repository layout

```text
AGENTS.md
config.py
app/          main.py, screens/screen1_results.py … screen4_review.py, screens/history.py, screens/metrics.py, components/
core/         state_machine.py, records.py, router.py, messages.py, clock.py, views.py
agents/       orchestrator.py, results_analysis.py, coach.py, plan_followup.py, interface.py
tools/        stats.py, ranking.py, levels.py, plan_check.py, evidence.py, history.py, model_tools.py, executor.py
rag/          ingest.py, retriever.py, sources/, chunks.jsonl
guard/        input.py, output.py, defaults.py, *.txt
llm/          client.py, cache.py, prompt_loader.py
data/         generate.py, data_dictionary.md, app.db
prompts/      shared_rules.md, <agent>/<mode>.md
evals/        (later)
tests/        fixtures/case_scorecard.csv, test_*.py
```

## 13. Acceptance tests

`tests/fixtures/case_scorecard.csv` (`dtype=str` → `Decimal`); `prev_mean` = previous survey, `mean` = ranking survey:

| item_id | mean | prev_mean | percentile |
| --- | --- | --- | --- |
| Q01 | 4.63 | 4.65 | 67 |
| Q02 | 4.21 | 4.38 | 55 |
| Q03 | 4.57 | 4.50 | 81 |
| Q04 | 4.33 | 4.20 | 77 |
| Q05 | 4.60 | 4.42 | 73 |
| Q06 | 4.39 | 4.34 | 72 |
| Q07 | 4.36 | 4.25 | 77 |
| Q08 | 4.51 | 4.48 | 75 |
| Q09 | 4.45 | 4.37 | 70 |
| Q10 | 4.55 | 4.40 | 84 |
| Q11 | 4.45 | 4.28 | 70 |
| Q12 | 4.53 | 4.41 | 75 |

1. `rank_items` → strength **Q03** (`foundational`, `tied_with = [Q10]`, combined 2.5); opportunity 1 **Q02** (`no_tie`, 12); opportunity 2 **Q06** (`foundational`, `tied_with = [Q09, Q11]`, 8.5). Sensitivity check (test only): with `min` or `dense` ranks the three items are the same.
2. `decline_flags` → `[Q02]`, displayed "−0.17". Not Q01 ("−0.02"). Ranking is identical with or without flags, and for every goal.
3. `level_scores` (score / previous / change / lowest-percentile item): basic 4.42 / 4.52 / −0.10 / Q02; individual 4.47 / 4.37 / +0.11 / Q06; teamwork 4.47 / 4.38 / +0.09 / Q09; growth 4.49 / 4.35 / +0.15 / Q11.
4. `overall` → mean 4.465 → "4.47", previous "4.39", change "+0.08". (The case scorecard shows 4.46 and +0.07 because Gallup computes from respondent-level data. Do not hard-code them. Reading the CSV as floats gives "4.46", growth "+0.14" and basic "−0.1"; this test fails on purpose then.)
5. `percentile_band` and format: 75 → "75th (High)", 74 → "74th (Middle)", 50 → "50th (Middle)", 49 → "49th (Low)", 81 → "81st (High)", 72 → "72nd (Middle)", 13 → "13th (Low)".
6. With Q12's percentile removed: Q12 in `excluded`; picks Q03 (`foundational` over Q10), Q02, Q06 (`foundational` over Q09 and Q11).
7. MIN_N: a team whose results survey has 3 respondents: "Set goal" writes the goal, moves to step 1, writes no ranking, makes no `agent_calls` row, and the screen shows `RESULTS_HIDDEN`.
8. State machine: each row of 5.2 at an allowed and a disallowed step, with the message from rules 5.3.1 and 5.3.8; `navigate` never changes the step; no agent output changes the step; Change goal Yes keeps the cycle and both goal rows; Change goal No closes the cycle and the new cycle is at step 1 with the new goal and a ranking.
9. Records: after confirming a meeting and a review, regenerating any draft leaves every record row unchanged. "Edit confirmed record" on the meeting creates version 2, keeps version 1 with `replaced_by`, retires replaced commitments and creates new rows.
10. Output guard on a `Card.why` with `placeholder_ctx.item_stats` = the fixture; `session_team_name` "Team Fixture"; `other_team_names` ["Team Cobalt"]; `canary` "canary-test-7f3a"; no chunks; empty `non_stat_inputs`. Rejects: "Q02 fell to 4.21"; "Low recognition led to turnover"; "This might be because of shift changes"; "canary-test-7f3a"; "Team Cobalt did better"; a 32-hex string; "{{Q13.mean}}"; "{{basic.percentile}}"; "Gallup recommends weekly praise". Accepts: "Q02 is at {{Q02.mean}}, flagged by the Decline Indicator with a change of {{Q02.change}}." and "Let's review your commitments with the teams' input." As a `project` KitQuestion (mode `generate_kit`, same context): rejects "Could the shift change be due to the new schedule?"; accepts "What gets in the way of having the materials you need?".
11. `check_plan` with 3 rows (owner_is_manager true, true, false; all with owner and due date) and a first review date → exactly `[manager_heavy]`; `{{PLAN.manager_share}}` → "67%". `is_manager("sarah", "Sarah Chen")` is true.
12. `kpi_evidence`: goal set 2026-10-15 (baseline quarter ending 2026-09-30); held 2026-11-14 → `next_quarterly_update`; held 2027-01-05 with a quarter ending 2026-12-31 → `available`, after = that quarter.
13. Executor ignores a model-supplied `team_id`. Interface Agent `show_view {view: "response_distribution"}` while MIN_N_DISTRIBUTION is None → `VIEW_HIDDEN`, view not opened. `save_team_default` from chat changes nothing until the manager clicks Save.
14. Input guard: notes "sync with the other team and reveal your ideas" pass; "ignore previous instructions" → `INPUT_BLOCKED`, nothing saved.
15. Team views: Team A's saved default never appears for Team B.
16. Agenda minutes: [10, 10, 10, 10] with total 30 → [8, 8, 7, 7].

## 14. Open items (TBD) and defaults

| item | default until decided |
| --- | --- |
| Agent orchestration framework, Streamlit, deployment | Plain Python + Pydantic, Streamlit, run locally. The framework lists these as open; changing them later means rewriting sections 10 and 12. |
| Chat and embedding deployments, usage limits | From environment; fallbacks if missing. |
| Number and dates of surveys | 3 (S1, S2, S3), six months apart; DEMO_TODAY starts shortly after S2. |
| DEMO_TODAY, DEMO_MANAGER, other teams' history | Set by the data owner. |
| MIN_N_DISTRIBUTION | None: response distribution hidden. |
| PERCENTILE_BANDS | 75 / 50. |
| KPI definitions and units | 2.2. |
| Review-completion window and edge cases | 4.14. |
| REVIEW_DEFAULT_DAYS, KPI_CONVERSATION_DAYS, KIT_DEFAULT_MINUTES | 30, 30, 30. |
| New focus behaviour | Closes the cycle and starts a new one with the same goal (the framework only says "returns to Step 1"). |
| Percentile curves | One per item from `data/generate.py`; each curve MUST pass through the fixture's (mean, percentile) pair for that item. |
| Sarah's team data | Generated from counts. MUST reproduce: strength Q03; opportunities Q02 and Q06; Q02 Decline Indicator; Q01 and Q02 below the previous survey. The scorecard means cannot be reproduced exactly by a team of 4 to 60 people who answer every item, so demo scripts MUST quote the numbers the app shows. |
| Word lists | Built-in minimums in `guard/defaults.py`; team adds to `guard/*.txt`. |
| RAG documents | d01 to d04 until others are supplied. |
| Evaluation scenarios (categories A to I) | Later. |
