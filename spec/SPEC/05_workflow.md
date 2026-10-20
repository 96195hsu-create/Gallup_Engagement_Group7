> SPEC v1.5 (2026-10-19), section 5, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

## 5. Workflow

### 5.1 Steps and screens

| step | phase | name | screen |
| --- | --- | --- | --- |
| 1 | Learn | Read the results (goal, three cards, carry-overs) | Step 1 |
| 2 | Meet | Plan the meeting (conversation kit) | Step 2 |
| 3 | Meet | Invite the team (simulated) | Step 3 |
| 4 | Meet | Gather input (anonymous pre-meeting form, simulated) | Step 4 |
| 5 | Commit | Record what was agreed | Step 5 |
| 6 | Fulfill | Track actions (statuses, reminders) | Step 6 |
| 7 | Fulfill | Review and decide | Step 7 |

Other screens: Dashboard (home), Survey overview, Score record, Decision History, Metrics. `cycles.step` is stored in the DB per cycle. `active_screen` and `active_cycle_id` are UI state. **Changing screens or switching cycles never changes any step.** Step 1 shows the results survey (4.9). If the cycle's ranking survey is older than the current survey, it shows `NEW_SURVEY_NOTICE`.

### 5.2 Actions that change data

Only these change data. Each runs only at its **allowed steps** of the active cycle (cycle actions: see "where"). Only the "step change" column moves `cycles.step`.

| action | where | allowed steps | requires (first unmet → requirement string, 6.3) | does | step change |
| --- | --- | --- | --- | --- | --- |
| Start a new cycle | Dashboard | any (team level) | active cycles < MAX_ACTIVE_CYCLES | New cycle at step 1. If the team has a ranking on the current survey, the cycle uses it; otherwise writes one if MIN_N passes. | new cycle at 1 |
| Set goal | Step 1 goal selector | 1 | a metric selected | Write goal (baseline = latest year available on `today()`). If MIN_N passes on the current survey and the team has no ranking on it: write ranking. Run Results Analysis `card_rationales` → cards draft. | none |
| Carry-over choice | Step 1 "Still open from Cycle n" | 1 | a choice; a reason for `close_with_reason` | Write `carryovers` row. `bring` → kit draft and meeting draft get the commitment, marked `needs_review`. | none |
| Use new survey | Step 1 | 1 | the cycle's ranking survey is older than the current survey; the current survey passes MIN_N; no meeting record yet | Use (or write) the team's ranking on the current survey; run `card_rationales`. | none |
| Change goal | Step 1 goal selector; Step 7 option | 1 to 7 | a metric selected; it differs from the current goal | Ask `SAME_DISCUSSION_QUESTION`. **Yes**: new goal row in this cycle, `replaced_on` on the old one, mark cards, kit, review_draft `needs_review`. **No**: write `decision` (change_goal) if a review is confirmed in this round; close the cycle (`CycleClose` reason "goal changed"); new cycle with the new goal set, as Set goal. Open commitments of the closed cycle become carry-overs. | Yes: none. No: new cycle at 1 |
| Generate conversation kit | Step 2 | 1 to 7 | goal set; ranking exists; 1 to 3 linked items selected (default = the 3 card items) | Coach `generate_kit` → kit draft. | 1 → 2 |
| Save kit edits | Step 2 | 2 to 7 | a kit draft exists | Input guard on edited text; new kit draft (`manager_edit`). | none |
| Send invitation | Step 3 | 2, 3, 4 | a kit draft exists; date and time set | Plan `invite_message` → invite draft; on Send, write `invites` (simulated). | 2 → 3 |
| Open pre-meeting form | Step 4 | 2, 3, 4 | a kit draft exists | Write `input_forms`; closes at the meeting start; one reminder to the team the day before. | 2 or 3 → 4 |
| Add form questions to kit | Step 4 | 4 to 7 | response_count ≥ FORM_MIN_N | New kit draft with the selected questions under "Questions from the team". | none |
| Organize notes | Step 5 | 1 to 5 | ranking exists; notes not empty (typed, pasted, or uploaded Word, PDF or text) | Input guard on notes; Plan `extract_notes` → meeting_draft; `check_plan`; Plan `plan_check_text` → draft. | 1 to 4 → 5 |
| Save meeting draft | Step 5 | 5 | a meeting draft exists | Input guard on edited text; new meeting_draft (`manager_edit`); recompute `check_plan`; mark plan_check_text `needs_review` if commitments changed. Notes are also saved as a draft while typing. | none |
| Confirm meeting record | Step 5 | 5 | ≥ 1 commitment; every commitment has an owner and a due date; first review date set; exactly one chosen item; the chosen item is not the focus of another active cycle | Save current values, recompute `check_plan`, write `meeting` and `plan_check` records and `commitments`; set `focus_item_id`; schedule reminders. If the cycle already has a meeting record (after Adjust the plan), the new records replace the old ones via `replaced_by`, and commitments are reconciled (rule 5.3.7). Set `next_review_date` = first review date. | 5 → 6 |
| Update progress | Step 6 | 6, 7 | a non-retired commitment | Set `progress` (not_started / in_progress / done); reschedule its reminders. | none |
| Reminder settings | Step 6 | 6, 7 | none | Turn owner reminders and the Monday summary on or off for this cycle. | none |
| Reschedule review | Step 6 or 7 | 6, 7 | a date after `today()` | Set `next_review_date`. | none |
| Open the review | Step 6 | 6 | a confirmed meeting record | Show the review with statuses filled from `progress` ("Tracked"). | 6 → 7 |
| Save review draft | Step 7 | 7 | none | Input guard on answers; new review_draft (`manager_edit`) holding held date (default `today()`), team-confirmed statuses and answers. | none |
| Draft review summary | Step 7 | 7 | none | Save review draft; compute KPI and Q12 evidence; Plan `review_summary` → review_draft with `summary_text`. | none |
| Confirm review | Step 7 | 7 | both answers non-empty; every non-retired commitment has a team-confirmed status | Save review draft; write `review` record (`scheduled_date` = `next_review_date`; frozen values incl. evidence); update commitment statuses. Then the decision buttons are enabled. | none |
| Keep going | Step 7 | 7 | a review confirmed in this round | `decision` (keep_going); `next_review_date` = this review's `held_date` + REVIEW_DEFAULT_DAYS; `review_round` += 1. | 7 → 6 |
| Adjust the plan | Step 7 | 7 | a review confirmed in this round | `decision` (adjust_plan). Records stay. `review_round` += 1. The next "Organize notes" puts the current non-retired commitments into the meeting draft (7.4). | 7 → 2 |
| New focus | Step 7 | 7 | a review confirmed in this round | `decision` (new_focus); close the cycle (`CycleClose`); open commitments become carry-overs; new cycle at step 1 with a new goal row for the same metric (baseline = latest year available on `today()`). | new cycle at 1 |
| Close cycle | Dashboard, Decision History | any | a reason | Close the cycle (`CycleClose`); open commitments become carry-overs. | cycle closed |
| Edit confirmed record | Decision History | any | the record is a current `meeting` or `review` version | Edit form; input guard on edited text; new record version, `replaced_by` on the old one, frozen values copied. Meeting edit: commitments are reconciled (rule 5.3.7); a new `plan_check` record version is written automatically with `check_plan` recomputed and the `PLAN_FLAG_*` template text; if no review has been confirmed yet, `next_review_date` = the new first review date. Review edit: commitment statuses are set from the new version if it is the cycle's latest review. Goals, plan checks, decisions and rankings cannot be edited. | none |
| Regenerate | on each model-written box | the box's own steps (cards 1 to 7; kit 2 to 7; invite 2 to 4; form_themes 4 to 7; meeting_draft and plan_check_text 5; review_draft 7) | none (shown only on existing boxes) | Re-run that mode bypassing the cache → new draft version. Never touches records. | none |
| View actions | Survey overview controls (dropdowns and buttons only) | any | 6.4 | 6.4 | none |

### 5.3 Rules

1. **Wrong step or unmet requirement** (order in rule 8). Step map for actions pressed before their allowed steps: step 1 without a goal → "set a Business Goal"; step 1 to 4 → "organize the meeting notes"; step 5 → "confirm the meeting record"; step 6 → "open the review"; step 7 before a confirmed review → "confirm the review". Nothing is written in any of these cases.
2. Buttons are never greyed out. No error dialogs. All screens open at any step; a screen with nothing to show displays its empty-state text. "Ask the assistant" is on every screen. The sidebar shows the phases, the seven steps and the current step of the active cycle.
3. Nothing is deleted. Drafts are versioned; records are replaced only through "Edit confirmed record" or a new meeting record after "Adjust the plan".
4. **No model output changes a step, writes a draft or record by itself, or changes a preference.** Agents return JSON; code validates it and performs the action in this table.
5. If MIN_N fails, "Set goal" still writes the goal, but no ranking is written. Every requirement "ranking exists" then uses the string "results are hidden for this team because fewer than 4 people responded". When a newer survey that passes MIN_N becomes current, Step 1 offers "Use new survey".
6. Cards always render from the cycle's ranking. Their text comes from the current cards draft, or `CARD_FALLBACK` if none passed the guard.
7. **Commitment reconciliation** (meeting edit, and a new meeting record after Adjust the plan). Each row in the meeting draft carries the `commitment_id` it came from, if any (carried-over rows and existing rows keep it). On confirm: an unchanged row keeps its commitment row; a changed row (text, owner or due date) gets a new row that inherits the old row's `status` and `progress`, and the old row gets `retired = true`; a row removed from the draft gets `retired = true`; a new row (no `commitment_id`) is created with status `open` and progress `not_started`. A carried-over commitment from a closed cycle moves to the new cycle (`cycle_id` updated) and keeps its id.
8. **Requirement order.** For any action: (1) if the step is after the allowed steps → `NOT_NOW`; (2) else the first unmet requirement → `MISSING_PREREQ` with its string (table in 6.3); (3) else if the step is before the allowed steps → `MISSING_PREREQ` with the step map in rule 1.
9. **Several cycles.** Every action runs on `active_cycle_id`. Rankings are shared by survey and team. A cycle's focus item is set at "Confirm meeting record" and MUST NOT equal the focus item of another active cycle (`ITEM_IN_ACTIVE_CYCLE`). "Start a new cycle" at the limit returns `CYCLE_LIMIT`.
10. **Skipping steps 3 and 4.** While ALLOW_SKIP_MEET_STEPS is True, "Organize notes" is allowed from step 2.
11. **Reminders.** `schedule_reminders(cycle_id)` runs at "Confirm meeting record", on every progress or due-date change and on every `today()` change: `due_7d` on due − 7 days, `due_1d` on due − 1 day, `overdue` on the day after due while progress is not `done`; `monday_summary` every Monday while the cycle has open commitments. A reminder is shown in the app on or after its date; nothing is emailed.
