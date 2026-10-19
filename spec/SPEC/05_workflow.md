> SPEC v1.3, section 5. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

## 5. Workflow

### 5.1 Steps and screens

Each cycle moves through six steps. Each step belongs to one screen.

| step | name | screen |
| --- | --- | --- |
| 0 | Set Business Goal | 1 Results |
| 1 | Understand Results | 1 Results |
| 2 | Prepare Conversation | 2 Conversation Kit |
| 3 | Capture Decisions and Commitments | 3 After the Meeting |
| 4 | Review Progress | 4 Review |
| 5 | Recalibrate | 4 Review |

The step is saved in the database as `cycles.step`. Which screen is open is only UI state (`active_screen`). **Changing screens never changes the step.** Screen 1 shows the results survey (4.9). If a ranking exists and a newer survey is current, Screen 1 also shows `NEW_SURVEY_NOTICE`.

### 5.2 Actions that change data

Only the actions below change data. Each one runs only at its **allowed steps**. Only the moves in the "step change" column change `cycles.step`. If a requirement is not met, the manager sees the requirement string for the first unmet one (6.3).

| action | where | allowed steps | requires (first unmet → requirement string, 6.3) | does | step change |
| --- | --- | --- | --- | --- | --- |
| Set goal | 1 goal bar | 0 | a metric selected | Saves the goal (baseline = latest quarter available on `today()`). If the current survey passes MIN_N, also saves the ranking and runs Results Analysis `card_rationales` to make a cards draft. | 0 → 1 |
| Use new survey | 1 | 1 | no ranking exists in this cycle; the current survey passes MIN_N | Saves a ranking on the current survey and runs `card_rationales`. The button appears only in this situation. | none |
| Change goal | 1 goal bar; 4 (as a recalibration option) | 1 to 5 | a metric selected; it differs from the current goal | Asks `SAME_DISCUSSION_QUESTION` with Yes and No buttons. **Yes**: adds a new goal row in this cycle, sets `replaced_on` on the old one, and marks cards, kit and review_draft `needs_review`. **No**: writes a `decision` (change_goal) if at step 5, closes the cycle, and starts a new cycle with the new goal set and a new ranking on the current survey (as Set goal). Open commitments of the closed cycle keep their status. | Yes: none. No: new cycle at 1 |
| Generate conversation kit | 2 | 1 to 5 | ranking exists; 1 to 3 focus items selected (default = the 3 card items) | Coach `generate_kit` writes a kit draft. | 1 → 2 |
| Save kit edits | 2 | 2 to 5 | a kit draft exists | Runs the input guard on the edited text and saves a new kit draft (`manager_edit`). | none |
| Organize notes | 3 | 1, 2, 3 | ranking exists; notes not empty | Runs the input guard on the notes. Plan `extract_notes` makes a meeting_draft. Code runs `check_plan`. Plan `plan_check_text` writes a draft. | 1 or 2 → 3 |
| Save meeting draft | 3 | 3 | a meeting draft exists | Runs the input guard on the edited text and saves a new meeting_draft (`manager_edit`). Recomputes `check_plan`. Marks plan_check_text `needs_review` if the commitments changed. | none |
| Confirm meeting record | 3 | 3 | ≥ 1 commitment; every commitment has an owner and a due date; first review date set | Saves what is on screen (as Save meeting draft) and recomputes `check_plan`. Then writes the `meeting` and `plan_check` records and the `commitments`. If plan_check_text is `needs_review` or missing, uses the code template text (6.3 `PLAN_FLAG_*`). If the cycle already has a meeting record (after Adjust the plan), the new meeting and plan_check records replace the old ones via `replaced_by`, and commitments are reconciled by `commitment_id` (rule 5.3.7). Sets `next_review_date` = first review date. | 3 → 4 |
| Reschedule review | 4 | 4 | a date after `today()` | Sets `next_review_date`. | none |
| Save review draft | 4 | 4 | none | Runs the input guard on the answers and saves a new review_draft (`manager_edit`). It holds the held date (default `today()`), the statuses and the answers. | none |
| Draft review summary | 4 | 4 | none | Saves the review draft and computes the KPI and Q12 evidence. Plan `review_summary` then writes a review_draft with `summary_text`. | none |
| Confirm review | 4 | 4 | both answers non-empty; every non-retired commitment has a status in the current round's review draft | Saves the review draft. Writes the `review` record (`scheduled_date` = `next_review_date`; frozen values including evidence). Updates commitment statuses. `summary_text` may be empty. | 4 → 5 |
| Keep going | 4 | 5 | none | Writes a `decision` (keep_going). Sets `next_review_date` = this review's `held_date` + REVIEW_DEFAULT_DAYS. Adds 1 to `review_round`, so the next review starts with no draft (empty statuses and answers). | 5 → 4 |
| Adjust the plan | 4 | 5 | none | Writes a `decision` (adjust_plan). Records stay. Adds 1 to `review_round`. The next "Organize notes" puts the current non-retired commitments into the meeting draft (7.4), so kept ones carry over. | 5 → 2 |
| New focus | 4 | 5 | none | Writes a `decision` (new_focus) and closes the cycle. Starts a new cycle with a new goal row for the same metric (`set_on` = `today()`, baseline = latest quarter available on `today()`), a ranking on the current survey (which may be newer) and a cards draft. | 5 → new cycle at 1 |
| Edit confirmed record | Decision History | any | the record is a current `meeting` or `review` version | Opens an edit form and runs the input guard on the edited text. Saves a new record version, sets `replaced_by` on the old one and copies the frozen values. Meeting edit: commitments are reconciled by `commitment_id` (rule 5.3.7). A new `plan_check` record version is written automatically, with `check_plan` recomputed and the `PLAN_FLAG_*` template text. If no review has been confirmed yet, `next_review_date` = the new first review date. Review edit: if the new version is the cycle's latest review, commitment statuses are set from it. Goals, plan checks, decisions and rankings cannot be edited. | none |
| Regenerate | on each model-written box | the box's own "allowed steps" (cards 1 to 5; kit 2 to 5; meeting_draft and plan_check_text 3; review_draft 4) | none (shown only on existing boxes) | Re-runs that mode without the cache and saves a new draft version. Never touches records. | none |
| View actions | Screen 1 controls, or chat via the Interface Agent | any | 6.4 | 6.4 | none |

### 5.3 Rules

1. **Wrong step or unmet requirement** (order in rule 8). When an action is pressed before its allowed steps, the message names what to do first. This is the step map: step 0 → "set a Business Goal"; step 1 or 2 → "organize the meeting notes"; step 3 → "confirm the meeting record"; step 4 → "confirm the review". In all of these cases nothing is written.
2. Buttons are never greyed out, and there are no error dialogs. Every screen opens at any step. A screen with nothing to show displays its empty-state text. The chat box is on every screen. A step-progress indicator shows the current step.
3. Nothing is deleted. Drafts are kept as versions. Records are replaced only through "Edit confirmed record" or a new meeting record after "Adjust the plan".
4. **No model output changes the step, writes a draft or record by itself, or changes a preference.** Agents return JSON. Code validates it and performs the action from this table.
5. If MIN_N fails, "Set goal" still saves the goal and moves to step 1, but no ranking is written. Every "ranking exists" requirement then uses the string "results are hidden for this team because fewer than 4 people responded" instead of "set a Business Goal". When a newer survey that passes MIN_N becomes current, Screen 1 offers "Use new survey".
6. Cards always show the current ranking. Their text comes from the current cards draft, or `CARD_FALLBACK` if no draft passed the guard.
7. **Commitment reconciliation** (meeting edit, and a new meeting record after Adjust the plan). Each row in the meeting draft carries the `commitment_id` it came from, if any. Carried-over rows and existing rows keep it. On confirm:
   - An unchanged row keeps its commitment row.
   - A changed row (text, owner or due date) gets a new row that inherits the old row's `status`, and the old row gets `retired = true`.
   - A row removed from the draft gets `retired = true`.
   - A new row (no `commitment_id`) is created with status `open`.
8. **Requirement order.** For any action, code checks in this order: (1) if the step is after the allowed steps → `NOT_NOW`; (2) else the first unmet requirement → `MISSING_PREREQ` with its string (table in 6.3); (3) else if the step is before the allowed steps → `MISSING_PREREQ` with the step map in rule 1.
