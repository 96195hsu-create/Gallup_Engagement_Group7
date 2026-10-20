> SPEC v1.5 (2026-10-19), section 6.3, verbatim from the team's SPEC.md v1.5. For the running web app, `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` section 2 overrides parts of it. Index: [README.md](README.md).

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
| NEW_SURVEY_NOTICE | A newer survey is available. Choose New focus after your next review, or start a new cycle, to use it. |
| VIEW_HIDDEN | That view isn't available for this team. |
| SCREEN_REQUEST_UNSUPPORTED | I can't change the screen from chat. Use the dropdowns on Survey overview to open a view, change the items, add a chart, or save or reset this team's Favourite view. |
| CONFIRM_SAVE_DEFAULT | Save the current view as this team's Favourite view? (buttons: Save / Cancel) |
| CONFIRM_RESET_DEFAULT | Reset this team's view to the Default view? (buttons: Reset / Cancel) |
| INPUT_BLOCKED | This text looks like instructions to the assistant. Please remove that part and try again. |
| REVIEW_DRAFTS_NOTICE | Something earlier changed. These drafts may need review: {draft_list}. Confirmed records were not changed. |
| SAME_DISCUSSION_QUESTION | Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one. |
| NEXT_ANNUAL_UPDATE | Next annual update: {year} survey |
| FORM_HIDDEN | Answers show once {n} or more people have responded. Answers are anonymous. |
| CYCLE_LIMIT | This team already has {n} active cycles. Close one before starting another. |
| ITEM_IN_ACTIVE_CYCLE | {item} is already the focus of {cycle_name}. Add actions there, or close that cycle first. |
| CLOSE_CYCLE_REASON | Why are you closing this cycle? |
| REMINDER_OWNER | Reminder: "{commitment}" is due on {date}. |
| REMINDER_OVERDUE | "{commitment}" was due on {date}. |
| MONDAY_SUMMARY | This week: {done} of {count} commitments done. Next review on {date}. |
| EVIDENCE_NOTE | For reference only; not evidence of cause. |
| SYNTHETIC_BENCHMARK_NOTE | Percentiles are a Synthetic Benchmark, not Gallup's official percentiles. Colour bands are project-defined. |
| LEVELS_NOTE | Basic needs are the foundation for the other levels. |
| MISSING_PREREQ | First, {requirement}. |
| NOT_NOW | {reason} |
| EMPTY_STEP_2 | No conversation kit yet. Generate one when you're ready. |
| EMPTY_STEP_5 | No meeting record yet. Paste your notes after the team conversation. |
| EMPTY_STEP_6 | No commitments yet. Record the meeting first. |
| EMPTY_STEP_7 | No commitments yet. Record the meeting first. |
| CARD_FALLBACK | Selected by the ranking rule: mean rank and percentile rank, weighted equally. |
| PLAN_FLAG_manager_heavy | Most commitments are owned by the manager ({{PLAN.manager_count}} of {{PLAN.count}}). Consider sharing ownership with the team. |
| PLAN_FLAG_missing_owner | Some commitments have no owner. |
| PLAN_FLAG_missing_due_date | Some commitments have no due date. |
| PLAN_FLAG_count_out_of_range | The plan has {{PLAN.count}} commitments. Three to four is usually easier to follow through. |
| PLAN_FLAG_no_review_date | Set a date to review progress with the team. |
| PLAN_OK | The plan has owners, due dates and a review date. |
| PLAN_FLAG_no_commitments | No commitments yet. Add the commitments the team agreed on. |

`MISSING_PREREQ` is shown as text, then a button "Go to {screen name}". Screen names: Step 1 "Read the results", Step 2 "Plan the meeting", Step 3 "Invite the team", Step 4 "Gather input", Step 5 "Record what was agreed", Step 6 "Track actions", Step 7 "Review and decide", "Dashboard".

| requirement (condition in 5.2 / 6.1) | string | screen |
| --- | --- | --- |
| active cycles < MAX_ACTIVE_CYCLES | close a cycle before starting another | Dashboard |
| a metric selected | choose a metric | Step 1 |
| it differs from the current goal | choose a different metric from the current goal | Step 1 |
| goal set | set a Business Goal | Step 1 |
| ranking exists (goal not set) | set a Business Goal | Step 1 |
| ranking exists (MIN_N failed) | results are hidden for this team because fewer than 4 people responded | Step 1 |
| a choice; a reason for close_with_reason | give a reason for closing this commitment | Step 1 |
| the cycle's ranking survey is older than the current survey | results are already loaded for this cycle | Step 1 |
| the current survey passes MIN_N | wait for a survey with at least 4 respondents | Step 1 |
| 1 to 3 linked items selected | select one to three items | Step 2 |
| a kit draft exists | generate a conversation kit | Step 2 |
| date and time set | choose a date and time | Step 3 |
| response_count ≥ FORM_MIN_N | wait until at least 4 people have responded | Step 4 |
| notes not empty | add the meeting notes | Step 5 |
| a meeting draft exists | organize the meeting notes | Step 5 |
| ≥ 1 commitment | add at least one commitment | Step 5 |
| every commitment has an owner and a due date | give every commitment an owner and a due date | Step 5 |
| first review date set | set the first review date | Step 5 |
| exactly one chosen item | choose the one item the team will work on | Step 5 |
| the chosen item is not the focus of another active cycle | choose an item that no other active cycle is working on | Step 5 |
| a confirmed meeting record; ≥ 1 non-retired commitment | confirm the meeting record | Step 5 |
| a date after today() | choose a review date after today | Step 6 |
| both answers non-empty | record both of the team's answers | Step 7 |
| every non-retired commitment has a team-confirmed status | confirm a status for every commitment with the team | Step 7 |
| a review confirmed in this round | confirm the review | Step 7 |
| a reason | give a reason for closing this cycle | Dashboard |

| action taken after its allowed steps | `NOT_NOW` reason |
| --- | --- |
| Set goal | The goal is already set. Use Change goal to change it. |
| Set goal, Carry-over choice | The cycle has moved past step 1. Use Change goal to change the goal. |
| Send invitation, Open pre-meeting form | The meeting is already recorded. |
| Organize notes, Save meeting draft, Confirm meeting record | The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan. |
| Open the review | The review is already open. |
| Regenerate (outside its box's steps) | This draft can't be regenerated at this step. |
| Use new survey | The meeting is already recorded. To use a newer survey, choose New focus after a review or start a new cycle. |
