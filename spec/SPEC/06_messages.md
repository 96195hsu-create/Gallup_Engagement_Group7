> SPEC v1.7 (2026-10-22), section 6.4 Text catalog. Verbatim team text; do not reword.

### 6.4 Text catalog (back end, exact text, served from one messages catalog)

**Fixed chat messages.** They cost no tokens. They are used in these five cases only for now, and more may be added later:

| key | when | text |
| --- | --- | --- |
| REFUSAL_INPUT | input looks like instructions to the AI | I can't help with that request. I can help you read your team's results, prepare a team conversation, and follow up on commitments. |
| MODEL_UNAVAILABLE | model unavailable or no key | The assistant is unavailable right now. Your results and plan are still available. |
| RATE_LIMITED | the model answered 429 after the retries: the GW quota or rate is used up for now (OPEN_ITEMS #69) | The AI has reached its usage limit for now. Try again in a few minutes. Your results and plan are still available. |
| CONTENT_FILTERED | content filter | I can't respond to that. Please rephrase your request. |
| OUTPUT_CHECK_FAILED | output check failed twice | I can't answer that right now. Please try asking in a different way. |
| USAGE_LIMIT_HOURLY | usage limit, hourly | You've used this hour's chat messages. Please try again later. |
| USAGE_LIMIT_DAILY | usage limit, daily | You've used today's chat messages. |

**Interface text** (not chat). Reminder texts and the Demo 0 plan-check texts are program template text, not chat messages.

| key | text |
| --- | --- |
| ASK_HEADER | About this team only. It won't guess why scores changed. |
| RESULTS_HIDDEN | Results are hidden because fewer than 4 people answered this survey. |
| INSUFFICIENT_DATA | Insufficient data |
| KPI_NOT_AVAILABLE | This team has no data for this metric. |
| NEW_SURVEY_NOTICE | A newer survey is available. Choose Finish this cycle after your next review to use it. |
| VIEW_HIDDEN | That view isn't available for this team. |
| CONFIRM_SAVE_FAVORITE | Save the current view as this team's Favorite view? |
| CONFIRM_RESET_FAVORITE | Reset this team's view to the Default view? |
| INPUT_BLOCKED | This text looks like instructions to the assistant. Please remove that part and try again. |
| PLAN_CHECK_TITLE | Plan check · these never stop Confirm |
| SUGGESTION_ROW_HINT | The AI isn't sure the team agreed this. Accept it or remove it. |
| CONFIRM_PENDING | {count} AI suggestions to accept or remove before Confirm |
| FEEDBACK_SAVED | Thanks. Your feedback helps improve the AI. |
| FEEDBACK_INVALID | This feedback couldn't be saved. Try again after the page reloads. |
| IDEAS_NONE | The Gallup handouts have no action ideas for these items. |
| IDEAS_NOTE | Ideas from the Gallup handouts are in each Action field's list. Add only what the team agreed. |
| KIT_SELF_REFLECTION_TEMPLATE | Before the meeting, think about how you support {item} on this team today and what you could do differently. |
| TEAM_CHECK_NOTE | Each person answers two questions from 1 to 5, anonymously. The average shows once you close the survey, from 4 answers on; names, times and order are not kept. |
| MONITOR_NO_KEY | No key is set, so every AI answer is a fallback. |
| MONITOR_REFUSED | Azure refused the last call. Check the key and the deployment. |
| MONITOR_DOWN | The last {count} AI calls failed. Managers see fallbacks. |
| MONITOR_FAILED | {part} of {count} AI calls failed in the last 24 hours. |
| MONITOR_QUOTA | The quota ran out {count} times in the last 24 hours. |
| MONITOR_CAUGHT | Our checks stopped {part} of {count} AI answers in the last 24 hours. |
| MONITOR_SLOW | 5 in 100 AI answers take {seconds} or longer. |
| MONITOR_BAD | {count} AI answers were rated Bad since yesterday. |
| POINTERS_FOUND | These words may point to one person: {words}. The AI gets them as “a team member”. Rewrite them in the notes, or send anyway. |
| NOTES_SENT_NOTE | Organize notes sends the notes to the school's Azure OpenAI with names and words that point to one person made general. To send nothing, fill in the commitments yourself. |
| NOTES_LINES_LEFT_OUT | Some lines in the notes looked like instructions to the assistant, so the AI draft left them out. They stay in your notes. |
| UPLOAD_UNSUPPORTED | This file type can't be read. Upload a .txt or .pdf file under 2 MB, or paste the notes. |
| UPLOAD_DOCX_PENDING | Word files can't be read yet. Please paste the notes instead. |
| NAMES_TO_CHECK | These words may be names. Check them before confirming: {names}. |
| REVIEW_DRAFTS_NOTICE | Something earlier changed. These drafts may need review: {draft_list}. Confirmed records were not changed. |
| SAME_DISCUSSION_QUESTION | Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one. |
| NEXT_VALUE | Next value: {year} survey |
| EVIDENCE_NOTE | For reference only; not evidence of cause. |
| SYNTHETIC_BENCHMARK_NOTE | Percentile = how this team compares with the other teams in this company (a Synthetic Benchmark, not Gallup's official percentiles). |
| LEVELS_NOTE | Basic needs are the foundation for the other levels. |
| ORG_AVERAGE_NOTE | These are the original records from the time. The organization average is for reference only. |
| TRACK_NOTE | What was done, not whether it worked. At the review you record each status with the team, and the team can also answer anonymously. |
| REMINDERS_NOTE | Fixed wording, no owner names. Send opens your email app; the calendar file reminds you too. |
| NOTES_AI_NOTE | The AI works mainly from your notes. Anything it adds is marked "AI suggestion" for you to accept or remove. It never adds commitments or reasons that aren't in the notes. |
| REMINDER_OWNER | Reminder: "{commitment}" is due on {date}. |
| REMINDER_OVERDUE | "{commitment}" was due on {date}. |
| MONDAY_SUMMARY | This week: {done} of {count} commitments done. Next review on {date}. |
| MISSING_PREREQ | First, {requirement}. |
| NOT_NOW | {reason} |
| EMPTY_STEP_2 | No conversation kit yet. Create one when you're ready. |
| EMPTY_STEP_5 | No meeting record yet. Add your notes after the team conversation. |
| EMPTY_STEP_6 | No commitments yet. Record the meeting first. |
| EMPTY_STEP_7 | No commitments yet. Record the meeting first. |
| CARD_FALLBACK | Selected by the ranking rule: mean rank and percentile rank, weighted equally. |
| PLAN_FLAG_manager_heavy | Most commitments are owned by the manager ({{PLAN.manager_count}} of {{PLAN.count}}). Consider sharing ownership with the team. |
| PLAN_FLAG_missing_owner | Some commitments have no owner. A reminder needs an owner. |
| PLAN_FLAG_missing_due_date | Some commitments have no due date. |
| PLAN_FLAG_count_out_of_range | The plan has {{PLAN.count}} commitments. Three to four is usually easier to follow through. |
| PLAN_FLAG_no_review_date | Set a date to review progress with the team. |
| PLAN_FLAG_no_commitments | No commitments yet. Add the commitments the team agreed on. |
| GOAL_SUGGESTED | Suggested: it got worse in the last business year ({change}). |
| GOAL_SUGGESTED_FIRST | Suggested: none of this team's measures got worse, so this is the first one with data. |
| PLAN_DUE_BY_REVIEW | {n} of {count} commitments are due by the first review; the others are checked at a later check-in. |
| TRACK_ON_TRACK | Nothing to do now. Next check-in with the team: {date}. |
| TRACK_OVERDUE | {count} past the due date. Mark it done or give it two more weeks. |
| ATTN_REVIEW_LATE | Review {days} overdue |
| ATTN_REVIEW_TODAY | Review today |
| ATTN_REVIEW_SOON | Review in {days} |
| ATTN_LATE | {count} late |
| ATTN_DUE_SOON | {count} due within 7 days |
| ATTN_MEETING_PAST | Team conversation was {days} ago |
| ATTN_MEETING_TODAY | Team conversation today |
| ATTN_MEETING_SOON | Team conversation in {days} |
| ATTN_IDLE | Last worked on {days} ago |
| ATTN_EDIT | An edit is not finished |
| NEXT_SUGGESTED_new_focus | Suggested: every commitment is done, so pick a new focus. |
| NEXT_SUGGESTED_keep_going | Suggested: the work is moving, so keep going until the next check-in. |
| NEXT_SUGGESTED_adjust_plan | Suggested: some commitments have not started, so change the plan. |
| RESTORED_PREVIOUS | The previous version is back. |
| PLAN_OK | The plan has owners, due dates and a review date. |
| PREVIEW_NOTE | Example content, so you can see what this step holds. Nothing here is your team's data, and nothing can be changed. |
| EDIT_KIT_NOTE | Changing the kit does not change the meeting record or the commitments. Earlier versions are kept. |
| EDIT_MEETING_CONFIRM | Steps 6 and 7 lock until you confirm this record again. Unchanged commitments stay as they are, a changed one keeps its progress, and a removed one is retired. If the review was opened, you open and confirm it again. Earlier versions stay in the history. |
| EDIT_TRACKING_CONFIRM | Review and decide locks until you open the review again. The team's answers and the summary are kept, and the statuses update from Track actions. You then confirm the review again. |
| EDIT_REVIEW_CONFIRM | The confirmed review stays in place until you confirm the new version. Cancel keeps it as it is. |
| EDITING_MEETING | You are editing the confirmed meeting record. Steps 6 and 7 are locked until you confirm it. |
| EDITING_REVIEW | You are editing the confirmed review. Finish this cycle and Keep going wait until you confirm it. |
| FOLLOW_UP_TEMPLATE | What has happened with this since, and what should we keep or change? |
| REORGANIZE_CONFIRM | This replaces the commitments and key points drafted before, including your changes to them. Your notes stay, and so does a review date you picked. Replace the draft? |
| KIT_PART_UNCHANGED | The new draft had nothing different here. Try again, or keep this one. |
| FINISH_CYCLE_CONFIRM | This cycle goes into Decision history. The next cycle starts at Read the results with the same goal, and you can change the goal there. Unfinished commitments wait on Read the results, where you choose which to bring. |
| CLOSE_CYCLE_CONFIRM | This cycle goes into Decision history as it stands, and what you confirmed stays there. The next cycle starts at Read the results with the same goal, and you can change the goal there. Unfinished commitments wait on Read the results, where you choose which to bring. |
| DELETE_CYCLE_CONFIRM | This cycle disappears from the app: its goal, kit, notes, commitments and review leave Decision history and chat. You start again by setting a goal. This cannot be undone in the app. |

Notes on the table:
- In `NEXT_VALUE`, {year} = the year of the current survey + 1 (Demo: "Next value: 2027 survey").
- `CONFIRM_SAVE_FAVORITE` has the buttons Save / Cancel; `CONFIRM_RESET_FAVORITE` has Reset / Cancel.
- `NEW_SURVEY_NOTICE` shows on Step 1 and the Dashboard at steps 2 to 7 when a newer survey that passes MIN_N is current.

`MISSING_PREREQ` is followed by a button "Go to {page name}" (step names from 5.1, or "Dashboard").

| requirement | string | page |
| --- | --- | --- |
| no current goal in this cycle | use Change goal to change the goal | Step 1 |
| an available metric selected | choose a metric this team has data for | Step 1 |
| it differs from the current goal | choose a different metric from the current goal | Step 1 |
| goal set / ranking exists (no goal) | set a Business Goal | Step 1 |
| ranking exists (MIN_N failed) | results are hidden because fewer than 4 people answered this survey | Step 1 |
| a choice; a reason | give a reason for closing this commitment | Step 1 |
| the cycle has no ranking or its ranking survey is older than the current survey | results are already loaded for this cycle | Step 1 |
| the current survey passes MIN_N | wait for a survey that at least 4 people of this team answered | Step 1 |
| 1 or 2 opportunities ticked | select one or two opportunities to talk about | Step 2 |
| a meeting length | choose a meeting length | Step 2 |
| a kit draft exists | create the conversation kit | Step 2 |
| a non-empty name | enter a name | Step 5 |
| notes not empty | add the meeting notes | Step 5 |
| a meeting draft exists | organize the meeting notes | Step 5 |
| ≥ 1 commitment | add at least one commitment | Step 5 |
| 1 to 3 focus items | choose one to three items the team will improve this time | Step 5 |
| every commitment linked to a focus item | link each commitment to one of the items to improve | Step 5 |
| no AI suggestion left unaccepted | accept or remove each AI suggestion | Step 5 |
| first review date set | set the first review date | Step 5 |
| a confirmed meeting record / a non-retired commitment | confirm the meeting record | Step 5 |
| both answers non-empty | record both of the team's answers | Step 7 |
| every non-retired commitment has a team-confirmed status | confirm a status for every commitment with the team | Step 7 |
| a review confirmed in this round | confirm the review | Step 7 |

| action after its allowed steps | `NOT_NOW` reason |
| --- | --- |
| Set goal, Carry-over choice, Use new survey | The cycle has moved past step 1. Use Change goal to change the goal. |
| Organize notes, Save draft (step 5), Confirm meeting record | The meeting is already recorded. |
| Open the review | The review is already open. |

| when a request to the app server fails (UX review, 2026-11-16) | interface text |
| --- | --- |
| the sign-in has ended | Your sign-in has ended. Sign in again, then repeat the last step. |
| the team is not the manager's | This team isn't yours, so the app can't change it. Pick your own team at the top. |
| the item is gone | That item no longer exists. Reload the page to see the current state. |
| the change no longer fits the page | That change doesn't fit what's on the page now. Reload the page and try again. |
| too many requests | Too many requests in a short time. Wait a minute, then try again. |
| a server error | Something went wrong on the app server. Reload the page to check what was saved, then try again. |
| the server can't be reached | Couldn't reach the app server. Your changes on this page are kept; try again in a moment. |
