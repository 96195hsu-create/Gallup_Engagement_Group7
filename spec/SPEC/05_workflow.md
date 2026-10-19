> SPEC v1.3, section 5. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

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

