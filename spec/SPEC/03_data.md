> SPEC v1.3, section 3. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 3. Data

### 3.1 Tables (SQLite, `data/app.db`)

The database holds no records about individual employees. Survey data is stored only as answer counts per team.

| table | columns | notes |
| --- | --- | --- |
| teams | team_id, team_name, manager_name, headcount | 30 to 50 teams. `team_name` is "Team " plus an invented name from the fixed list in `data/generate.py` (for example Aurora, Cobalt, Juniper, Meridian, Solstice, Tamarack). Invented names must not be common English words. |
| surveys | survey_id, date | |
| team_survey | team_id, survey_id, n_respondents | A missing row means 0 respondents. |
| item_counts | team_id, survey_id, item_id, c1, c2, c3, c4, c5 | How many people gave each answer, 1 to 5. The item's n is c1+…+c5. Means are always computed, never stored. |
| percentile_table | item_id, mean, percentile | Anchor points for the Synthetic Benchmark: one curve per item, Q00 to Q12, plus `OVERALL`. |
| quarters | quarter_id, quarter_end | |
| kpi_values | team_id, quarter_id, metric_id, value | |
| cycles | cycle_id, team_id, cycle_number, step, status (`active`/`closed`), started_on, closed_on, next_review_date, review_round | Each team has one active cycle. A cycle is created at step 0 the first time a team is opened, and again by "New focus" and "Change goal (No)". `review_round` starts at 1 and goes up on "Keep going" and "Adjust the plan". |
| goals | goal_id, cycle_id, metric_id, baseline_quarter_id, baseline_value, set_on, replaced_on | Goal history. The current goal has `replaced_on` null. |
| rankings | ranking_id, cycle_id, survey_id, json (`RankingResult`), created_on | Written by code. The cycle's **current ranking** is its latest row. "Ranking exists" means the cycle has a ranking. |
| drafts | draft_id, cycle_id, kind, review_round, version, source (`model`/`fallback`/`manager_edit`), based_on_json, json, needs_review, created_at | See 3.2. `review_round` is filled in only for `review_draft`. |
| records | record_id, cycle_id, kind, version, json, frozen_values_json, confirmed_on, replaced_by | See 3.2. |
| commitments | commitment_id, cycle_id, record_id, text, owner_name, owner_is_manager, due_date, status (`open`/`done`/`partial`/`not_done`), retired | Written only when a meeting record is confirmed or edited. |
| team_view_prefs | team_id, open_view, open_view_args_json, pins_json, level_filter | No row means the system default applies. |
| chat_turns | turn_id, team_id, ts, role, text | Chat history for each team. |
| ui_events | event_id, ts, team_id, cycle_id, screen, action, payload_json | One row for every click, edit, deletion, guard hit and preference change. |
| agent_calls | call_id, ts, team_id, agent, mode, prompt_version, deployment, input_json, tool_calls_json, retrieved_chunk_ids, output_json, guard_result_json, cache_hit, latency_ms | One row per model call, including calls that failed. |
| llm_cache | key, output_json, created_at | See Section 10. |

`data/generate.py` also creates a confirmed history for the other teams (cycles, goals, meeting and review records, commitments), so the Metrics page has data to compute from. What that history contains is TBD by the data owner.

### 3.2 Drafts and records

**Drafts** hold what the model wrote and edits the manager has not confirmed yet. Each kind of draft, what it is built from, and the screen it is shown on are listed below. `based_on_json` stores the ids and versions of the inputs that were used.

| draft kind | built from | shown on |
| --- | --- | --- |
| cards | current ranking, current goal | 1 |
| kit | focus items, current goal | 2 |
| meeting_draft | notes text | 3 |
| plan_check_text | meeting_draft commitments | 3 |
| review_draft | commitments, answers, statuses, current goal | 4 |

- For each kind, the current draft is the one with the highest `version` in the cycle. For `review_draft`, it is the highest `version` within the cycle's current `review_round`. Every regeneration, every fallback and every manager save creates a new version. A draft never becomes a record on its own.
- **needs_review**: the manager is told when a draft may be out of date. If an input listed under "built from" changes after a draft was made (a new goal in the same cycle, a new ranking, or edited meeting_draft commitments), code sets `needs_review = true` on that draft. It then shows `REVIEW_DRAFTS_NOTICE` with the display names of the affected drafts, separated by commas ("Cards, Conversation kit"). A new version, from a regeneration or a manager save, has `needs_review = false`.

**Records** are written only by code, when the manager clicks Confirm or saves "Edit confirmed record". There are four kinds: `meeting` (`MeetingRecord`), `plan_check` (`PlanCheckRecord`), `review` (`Review`) and `decision` (`Decision`). Goals and rankings are records too, kept in the `goals` and `rankings` tables.

- Nothing overwrites a record. A change writes a new version of the record and sets `replaced_by` on the old one. The old version is kept and shown as edit history.
- The values shown in a record are frozen when it is confirmed. At that moment `frozen_values_json` stores the display value of every placeholder in the record's text. For reviews it also stores the values returned by `evidence_values(...)` (4.13). A record is always displayed from its frozen values. An edited record copies the frozen values of the version it replaces, with one exception: when a meeting record is edited, code automatically writes a new `plan_check` version, and that version freezes its newly computed values.

Schemas (the fields each record and its parts hold):

- `MeetingRecord {meeting_date, notes_raw, reasons: [Reason{quote}], chosen_items: [item_id], commitment_ids: [int], first_review_date}`
- `PlanCheckRecord {plan_check: PlanCheck, text: PlanCheckText}`
- `Review {review_round, scheduled_date, held_date, statuses: {commitment_id: "done"|"partial"|"not_done"}, answer_did_we_do_it, answer_did_it_help, kpi_evidence: KpiEvidence, q12_evidence: [Q12Evidence], summary_text: str | None}`
- `KpiEvidence {metric_id, before_quarter_id, after_quarter_id | None, status: "available"|"next_quarterly_update", direction: "better"|"worse"|"same"|None}`
- `Q12Evidence {item_id, before_survey_id, after_survey_id}`
- `Decision {choice: "keep_going"|"adjust_plan"|"new_focus"|"change_goal", on}`

### 3.3 Decision History

Decision History is read with `read_decision_history(item_id?)`. It returns one entry per cycle of the session's team, newest first, built only from the current version of each record: `HistoryEntry {cycle_id, goals: [metric label], chosen_items, commitments: [{text, status}], review_summaries: [str], team_feedback: [str]}`. `team_feedback` holds the review answers. When `item_id` is given, only cycles whose `chosen_items` include that item are returned. In any text returned to a model, every placeholder and every number from frozen values is replaced by `[number]`.
