> SPEC v1.5 (2026-10-19), section 3, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 3. Data

### 3.1 Tables (SQLite, `data/app.db`)

The database contains **no individual employee records**. `data/build_app_db.py` aggregates the dataset's individual rows into team-level answer counts; individual rows, age and tenure fields never enter `app.db`.

| table | columns | notes |
| --- | --- | --- |
| teams | team_id, team_name, manager_name, headcount | From the dataset (38 teams). |
| surveys | survey_id, year, date | 2024, 2025, 2026. |
| team_survey | team_id, survey_id, n_respondents | A missing row means 0 respondents. |
| item_counts | team_id, survey_id, item_id, c1, c2, c3, c4, c5 | Answer counts 1 to 5. Item n = c1+…+c5. Means are computed, never stored. |
| percentile_table | item_id, mean, percentile | Synthetic Benchmark anchors from the cross-team distribution of team means: one curve per item Q00 to Q12, plus `OVERALL`. |
| business_years | year, available_on | available_on = that year's survey date. |
| kpi_values | team_id, year, metric_id, value | From the dataset. |
| cycles | cycle_id, team_id, cycle_number, focus_item_id, step (1 to 7), status (`active`/`closed`), close_reason, started_on, closed_on, next_review_date, review_round | Several active cycles per team (≤ MAX_ACTIVE_CYCLES); `focus_item_id` is unique among a team's active cycles (null until the meeting record is confirmed). Created by "Start a new cycle", "New focus" and "Change goal (No)". `review_round` starts at 1 and increases on "Keep going" and "Adjust the plan". |
| goals | goal_id, cycle_id, metric_id, baseline_year, baseline_value, set_on, replaced_on | Goal history; current goal has `replaced_on` null. |
| rankings | ranking_id, survey_id, team_id, json (`RankingResult`), created_on | Written by code, once per team and survey; shared by every cycle of the team that uses that survey. |
| carryovers | carryover_id, commitment_id, from_cycle_id, to_cycle_id, choice (`bring`/`close_with_reason`/`decide_later`), reason, decided_on | `bring` adds the commitment to the new cycle's meeting draft and to the kit's "Last time on this item". |
| invites | invite_id, cycle_id, meeting_date, start_time, length_min, location, message, sent_on, replies_json | Simulated (no email or calendar calls). `message` contains no survey numbers. |
| input_forms | form_id, cycle_id, opened_on, closes_at, response_count, votes_json, questions_json | MUST NOT store who answered, answer times or order. |
| reminders | reminder_id, commitment_id (null for the summary), recipient (`owner`/`manager`), kind (`due_7d`/`due_1d`/`overdue`/`monday_summary`), scheduled_on, shown_on | In the app only (TBD). Fixed wording; no scores. |
| drafts | draft_id, cycle_id, kind, review_round, version, source (`model`/`fallback`/`manager_edit`), based_on_json, json, needs_review, created_at | See 3.2. `review_round` is set only for `review_draft`. |
| records | record_id, cycle_id, kind, version, json, frozen_values_json, confirmed_on, replaced_by | See 3.2. |
| commitments | commitment_id, cycle_id, record_id, item_id, text, owner_name, owner_is_manager, due_date, answers_quote, progress (`not_started`/`in_progress`/`done`), status (`open`/`done`/`partial`/`not_done`), retired | `progress` is tracked in step 6; `status` is what the team confirms at a review. Written only when a meeting record is confirmed or edited. |
| team_view_prefs | team_id, favourite_items_json, favourite_charts_json | No row = Default view. |
| chat_turns | turn_id, team_id, ts, role, text | Chat history per team. |
| ui_events | event_id, ts, team_id, cycle_id, screen, action, payload_json | Every click, edit, deletion, guard hit and preference change. |
| agent_calls | call_id, ts, team_id, agent, mode, prompt_version, deployment, input_json, tool_calls_json, retrieved_chunk_ids, output_json, guard_result_json, cache_hit, latency_ms | One row per model call, including failures. MUST NOT contain keys or endpoint hostnames. |
| llm_cache | key, output_json, created_at | Section 10. |

`data/build_app_db.py` also loads or generates confirmed history for the demo team (Team Juniper: Cycle 1 on Q02, goal absenteeism, closed 2026-10-01 with New focus, one open commitment) and for other teams, so Decision History and the Metrics page have something to show. Its content is set by the data owner.

### 3.2 Drafts and records

**Drafts** hold model output and the manager's unconfirmed edits. Kinds and what they are built from (`based_on_json` stores the ids/versions used):

| draft kind | built from | shown on |
| --- | --- | --- |
| cards | current ranking, current goal | step 1 |
| kit | linked items, current goal, carry-overs brought, form questions added | step 2 |
| invite | meeting date, linked items | step 3 |
| form_themes | form questions | step 4 |
| meeting_draft | notes text, carry-overs brought | step 5 |
| plan_check_text | meeting_draft commitments | step 5 |
| review_draft | commitments, answers, statuses, current goal | step 7 |

- The current draft of a kind is its highest `version` in the cycle (for `review_draft`: in the cycle's current `review_round`). Every regeneration, fallback and manager save creates a new version. Drafts never become records by themselves.
- **needs_review**: when an input in "built from" changes after a draft was made (new goal in the same cycle, new ranking, edited meeting_draft commitments), code sets `needs_review = true` on that draft and shows `REVIEW_DRAFTS_NOTICE` with the affected drafts' display names, comma-separated ("Cards, Conversation kit"). A new version (regenerate or manager save) has `needs_review = false`.

**Records** are written only by code when the manager clicks Confirm or saves "Edit confirmed record". Kinds: `meeting` (`MeetingRecord`), `plan_check` (`PlanCheckRecord`), `review` (`Review`), `decision` (`Decision`). Goals are records in the `goals` table; rankings in `rankings`.

- **Nothing overwrites a record.** A change writes a new record version and sets `replaced_by` on the old one. The old version stays and is shown as edit history.
- `frozen_values_json` stores, at confirmation, the display value of every placeholder in the record's text, plus for reviews the dict returned by `evidence_values(...)` (4.13). Records are always displayed from their frozen values. An edited record copies the frozen values of the version it replaces, except the automatic `plan_check` version written by a meeting edit, which freezes its recomputed values.

Schemas:

- `MeetingRecord {meeting_date, notes_raw, key_points: [str], reasons: [Reason{quote}], chosen_item: item_id, commitment_ids: [int], first_review_date}`
- `PlanCheckRecord {plan_check: PlanCheck, text: PlanCheckText}`
- `Review {review_round, scheduled_date, held_date, statuses: {commitment_id: "done"|"partial"|"not_done"}, answer_did_we_do_it, answer_did_it_help, kpi_evidence: KpiEvidence, q12_evidence: [Q12Evidence], summary_text: str | None}`
- `KpiEvidence {metric_id, before_year, after_year | None, status: "available"|"next_annual_update", direction: "better"|"worse"|"same"|None}`
- `Q12Evidence {item_id, before_survey_id, after_survey_id}`
- `Decision {choice: "keep_going"|"adjust_plan"|"new_focus"|"change_goal", on}`
- `CycleClose {reason, on}` (written when a cycle closes)

### 3.3 Decision History

`read_decision_history(item_id?)` returns, for the session team's cycles (newest first), from current record versions only: `HistoryEntry {cycle_id, goals: [metric label], chosen_item, commitments: [{text, status}], review_summaries: [str], team_feedback: [str]}`. `team_feedback` = the review answers. With `item_id`, only cycles whose `chosen_item` is it. In text returned to a model, every placeholder and every number from frozen values is replaced by `[number]`.
