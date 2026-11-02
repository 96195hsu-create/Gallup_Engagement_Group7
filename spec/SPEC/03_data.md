> SPEC v1.7 (2026-10-22), section 3 Data (3.1–3.4). Verbatim team text; do not reword.

## 3. Data

### 3.1 Build and tables

`data/build_app_db.py` is the **only** code that reads the raw dataset (`Dataset/data/engagement_raw.sqlite` and its CSVs).

It does three things:
- cleans date formats (`YYYY-MM-DD`, `YYYY/MM/DD`, `MM/DD/YYYY`; never day-first) and letter case;
- aggregates individual answers to team-level counts;
- writes `data/app.db` (SQLite).

Individual answers, employee rows, age and tenure fields MUST NOT enter `app.db`. Neither the raw data nor the databases go into Git. Never read `Dataset/dev/`. Agents never touch `app.db`; their tools read `agent.db` (3.4).

| table | columns | notes |
| --- | --- | --- |
| teams | team_id, team_name, manager_id, headcount, department, department_type, region | 38 teams. Names are the dataset's team names (for example "Support Center - Evening", "Enterprise Sales"). |
| team_members | member_id, team_id, display_name, is_manager, active | Kept by the manager in the app (6.6 Step 5). Never in `agent.db`, never sent to a model. The demo starts with "Demo Manager" (`is_manager` true) and no members until the manager adds them; test fixtures add their own. |
| items | item_id, text, short_name, level, manager_driven | From `q12_items.csv`; short names from the data dictionary. |
| surveys | survey_id, year, date | 2024, 2025, 2026. |
| team_survey | team_id, survey_id, n_respondents, n_eligible | `n_eligible` = team size for MIN_N. Response rate = n_respondents / n_eligible. A missing row = no survey for the team. |
| item_counts | team_id, survey_id, item_id, c1, c2, c3, c4, c5 | Item n = c1+…+c5 (partial responses leave items blank). Means are computed, never stored. |
| benchmarks | survey_id, item_id, team_id, percentile | Synthetic Benchmark (4.5), written by the build script for Q00 to Q12 and `OVERALL`. |
| business_years | year, available_on | |
| kpi_values | team_id, year, metric_id, value | The 8 metrics of 2.2. A metric that does not apply has no row (NULL). |
| earlier_actions | action_id, team_id, item_id, decided_on, what_was_done, owner_role, due_date, status, outcome_assessment, follow_ups_json, team_score, org_average | The dataset's decisions from before the app. `follow_ups_json` = [{date, outcome_label, note}]. Read-only. `outcome_assessment` is shown as "Assessment at the time". |
| cycles | cycle_id, team_id, cycle_number, ranking_id, linked_items_json, focus_item_ids_json, step (1 to 7), status (`active`/`closed`), close_reason, started_on, closed_on, next_review_date, review_round, review_opened, reopened_from (task 07), deleted_on (Delete this cycle), name (the manager's name for the cycle, OPEN_ITEMS #66), owner_reminders_on, monday_summary_on | See below the table. |
| goals | goal_id, cycle_id, metric_id, baseline_year, baseline_value, set_on, replaced_on | Goal history. The current goal has `replaced_on` null. |
| rankings | ranking_id, team_id, survey_id, json (`RankingResult`), created_on | Once per team and survey; shared by every cycle of the team. |
| carryovers | carryover_id, commitment_id, from_cycle_id, to_cycle_id, choice (`bring`/`close_with_reason`/`decide_later`), reason, decided_on | |
| invites, input_forms | (Demo 1, section 15) | Forms store no respondent identity, answer time or order. |
| reminders | reminder_id, cycle_id, commitment_id (null for the summary), recipient (`owner`/`manager`), kind (`due_7d`/`due_1d`/`overdue`/`monday_summary`), scheduled_on, shown | Derived rows, not records: `schedule_reminders` deletes and regenerates a cycle's rows (4.15). Previews in the app only. Nothing is sent. |
| drafts | draft_id, cycle_id, kind, review_round, version, source (`model`/`fallback`/`manager_edit`), based_on_json, json, needs_review, created_at | 3.2. |
| records | record_id, cycle_id, kind, version, json, frozen_values_json, confirmed_on, replaced_by | 3.2. |
| commitments | commitment_id, cycle_id, record_id, item_id, text, owner_member_id, owner_is_manager, due_date, answers_quote, progress, status, retired | See below the table. |
| team_view_prefs | team_id, favorite_items_json, favorite_charts_json, saved_on | No row = Default view. |
| chat_turns | turn_id, team_id, ts, role, text, screen | Text stored **after** name replacement. |
| ui_events | event_id, ts, team_id, cycle_id, screen, action, payload_json | Every click, edit, deletion, guard hit and preference change. |
| agent_calls | call_id, ts, team_id, agent, mode, prompt_version, deployment, input_json, tool_calls_json, sql_json, retrieved_chunk_ids, output_json, guard_result_json, latency_ms, tokens_in, tokens_out | One row per model call, including failures. MUST NOT contain the key or the endpoint hostname. |

Notes on `cycles`:
- `ranking_id` (nullable) is set by Set goal, Use new survey and New focus. `linked_items_json` comes from that ranking.
- `focus_item_ids_json` is empty until "Confirm meeting record", then 1 to 3 item ids.
- Reminder toggles default to true.
- Demo 0: one active cycle per team.
- `review_round` starts at 1 and increases on Keep going (and, in Demo 1, Adjust the plan).

Notes on `commitments`:
- `item_id` is one of the cycle's focus items.
- `owner_member_id` (nullable) points to `team_members`. It is used **only** for reminders and the plan check. It is never shown in Decision History and never copied to `agent.db`.
- `due_date` is nullable.
- `progress` and `status` both take `not_started` / `in_progress` / `done`.
  - `progress` is the manager's tracking in step 6, written by Update progress (each change logged in `ui_events`).
  - `status` is what the team confirms at a review (a record value).

Write `data/data_dictionary.md` for both databases. Give every field's definition, source and assumptions. Mark as "project-defined" what is ours: level scores, Synthetic Benchmark, KPI definitions, short names.

### 3.2 Drafts and records

| draft kind | built from | shown on |
| --- | --- | --- |
| cards | ranking, current goal | step 1 |
| kit | this cycle's items, ticked topics, meeting length, current goal, carry-overs brought | step 2 |
| meeting_draft | notes text (names replaced), this cycle's items, current kit, carry-overs brought | step 5 |
| plan_check_text | meeting_draft commitments (Demo 1; Demo 0 uses template text) | step 5 |
| review_draft | commitments, team-confirmed statuses, answers, current goal | step 7 |

Chat answers are not drafts. They are stored only in `chat_turns`.

- The current draft of a kind is its highest `version` in the cycle (for `review_draft`, in the current `review_round`).
- Every regeneration, fallback and manager save creates a version. Drafts never become records by themselves.
- The front end MAY keep unsaved notes in the browser while the manager types. That copy is never a draft or a record, and it is cleared after Organize notes.
- **needs_review**: when an input in "built from" changes after a draft was made, code sets `needs_review = true` and shows `REVIEW_DRAFTS_NOTICE` with the affected drafts' names. A new version has `needs_review = false`.
- **Records** are written only by code when the manager clicks a Confirm button (or, in Demo 1, saves "Edit confirmed record").
  - Kinds: `meeting`, `plan_check`, `review`, `decision`, `cycle_close`.
  - Nothing overwrites a record. A change writes a new version and sets `replaced_by` on the old one, which stays as edit history.
  - Every confirmed record and every commitment status change regenerates the team's `agent.db` rows (3.4).
- `frozen_values_json` stores, at confirmation, the display value of every placeholder in the record's text. For reviews it also stores the evidence values (4.13). Records are always displayed from their frozen values.

Schemas:

- `MeetingRecord {meeting_date, notes_source: "typed"|"txt"|"pdf"|"docx", notes_text, key_points: [str], quotes: [Quote{text}], focus_items: [item_id], commitment_ids: [int], first_review_date}`. `notes_text` and every `Quote.text` are stored **after** name replacement (7.4). A record contains no unaccepted AI suggestions.
- `PlanCheckRecord {plan_check: PlanCheck, text: [str]}`
- `Review {review_round, scheduled_date, held_date, statuses: {commitment_id: "not_started"|"in_progress"|"done"}, answer_did_we_do_it, answer_did_it_help, kpi_evidence: KpiEvidence, q12_evidence: [Q12Evidence], summary_text: str | None}`
- `KpiEvidence {metric_id, before_year, after_year | None, status: "available"|"next_value", direction: "better"|"worse"|"same"|None}`
- `Q12Evidence {item_id, before_survey_id, after_survey_id}`
- `Decision {choice: "keep_going"|"adjust_plan"|"new_focus"|"change_goal", on}` (`new_focus` is the button "Finish this cycle")
- `CycleClose {reason, on}`

### 3.3 Decision History

`read_decision_history(item_id?)` returns the session team's app cycles (newest first) from current record versions:
- `HistoryEntry {cycle_id, goals: [metric label], focus_items, commitments: [{text, item_id, due_date, status}], review_summaries: [str], team_feedback: [str]}`. App commitments carry **no owner**.
- The team's `earlier_actions` as `EarlierAction {item_id, decided_on, what_was_done, owner_role, due_date, status, assessment_at_the_time, follow_ups: [{date, outcome_label, note}]}`. `owner_role` is shown as written in the dataset.

Rules for these fields:
- `assessment_at_the_time` (positive / neutral / negative; dataset field `outcome_assessment`, labelled "Assessment at the time") and `outcome_label` (improved / stable / worsened / unclear) are the original records from the time.
  - They are shown as written.
  - The AI never sets or changes them.
  - They are never combined into a score, and the AI never uses them to judge whether an action worked.
- "Why chosen" on an earlier action shows three values for that survey: this team's score, the organization average (the dataset's recorded value) and the gap. It is shown with `ORG_AVERAGE_NOTE`. It never names, lists or ranks other teams.
- What a model receives comes from `agent.db` (3.4): person names are replaced by "Team member", and `team_score` / `org_average` are omitted.

### 3.4 Agent database (`agent.db`)

`data/build_agent_db.py` generates `data/agent.db` from `app.db`. It runs after the build and after every confirmed record or commitment status change. Agent tools open it read-only.

What it contains:
- Team level only.
- Only team-survey years with team size ≥ MIN_N.
- Item scores, ranking results, level scores, overall, KPIs, confirmed commitments and history.

What it never contains:
- employee rows, individual answers or answer counts per score;
- the team member list, owners, drafts, forms, reminders, preferences, chat turns or agent calls.

Person names in commitment texts and history are replaced by "Team member". For each query, code copies **only the session team's rows** into an in-memory sandbox (8.3).

Sandbox tables (column names are part of the contract):

- `item_scores(year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents, mean_rank, percentile_rank, combined_rank, picked_this_cycle)`
- `level_scores(year, level, mean)`
- `overall(year, overall_mean, overall_percentile, respondents, response_rate)`
- `kpis(year, metric, value, direction)`
- `commitments(cycle, item_id, action_text, status, due_date, assigned)`: `assigned` is "yes"/"no", never a name; `action_text` has names replaced
- `history(cycle, item_id, decision_summary, date, follow_up_label)`: names replaced; earlier actions have `cycle` null

Rules for the sandbox data:
- Means, percentiles and level scores are stored **unrounded**, as computed by code (4.1 to 4.8). Chat and step screens therefore show the same numbers.
- Years with team size < MIN_N are removed, together with every change value that uses them.
- There are no grouping columns (tenure, role, shift) and no full Q12 text.
