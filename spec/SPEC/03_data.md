> SPEC v1.3, section 3. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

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

