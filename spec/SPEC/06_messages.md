> SPEC v1.3, section 6.3. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

### 6.3 Fixed messages (`core/messages.py`, exact text)

Every chat reply, notice and error that code writes comes from this table, in exactly these words. Labels, headers and button names may be written freely.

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

`MISSING_PREREQ` appears as text followed by a button "Go to {screen name}". The screen names are 1 "Results", 2 "Conversation Kit", 3 "After the Meeting" and 4 "Review".

Each unmet condition has its own {requirement} string and the screen its button opens:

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

`NOT_NOW` appears when the manager uses one of these actions after its allowed steps (for Regenerate, outside its box's steps). Its {reason} depends on the action:

| action taken after its allowed steps | `NOT_NOW` reason |
| --- | --- |
| Set goal | The goal is already set. Use Change goal to change it. |
| Organize notes, Save meeting draft, Confirm meeting record | The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan. |
| Reschedule review, Save review draft, Draft review summary, Confirm review | This review is already confirmed. Choose what to do next on the Review screen. |
| Regenerate (outside its box's steps) | This draft can't be regenerated at this step. |
| Use new survey | Results are already loaded for this cycle. To use a newer survey, choose New focus after a review. |

