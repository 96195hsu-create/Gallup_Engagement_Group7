"""Text catalog (SPEC v1.7 6.4), word for word. `tests/test_messages.py` compares it with the SPEC file.

Fixed chat messages are used only in the five SPEC cases (input that looks like instructions to the AI, model
unavailable, content filtered, output check failed twice, usage limit). Every other interface text, notice and error
shown by code comes from here too. To add a text, add it to SPEC 6.4 in the same change.
"""

MESSAGES = {
    # fixed chat messages (the five cases)
    "REFUSAL_INPUT": "I can't help with that request. I can help you read your team's results, prepare a team conversation, and follow up on commitments.",
    "MODEL_UNAVAILABLE": "The assistant is unavailable right now. Your results and plan are still available.",
    "RATE_LIMITED": "The AI has reached its usage limit for now. Try again in a few minutes. Your results and plan are still available.",
    "CONTENT_FILTERED": "I can't respond to that. Please rephrase your request.",
    "OUTPUT_CHECK_FAILED": "I can't answer that right now. Please try asking in a different way.",
    "USAGE_LIMIT_HOURLY": "You've used this hour's chat messages. Please try again later.",
    "USAGE_LIMIT_DAILY": "You've used today's chat messages.",
    # interface text
    "ASK_HEADER": "About this team only. It won't guess why scores changed.",
    "RESULTS_HIDDEN": "Results are hidden because fewer than 4 people answered this survey.",
    "INSUFFICIENT_DATA": "Insufficient data",
    "KPI_NOT_AVAILABLE": "This team has no data for this metric.",
    "NEW_SURVEY_NOTICE": "A newer survey is available. Choose Finish this cycle after your next review to use it.",
    "VIEW_HIDDEN": "That view isn't available for this team.",
    "CONFIRM_SAVE_FAVORITE": "Save the current view as this team's Favorite view?",
    "CONFIRM_RESET_FAVORITE": "Reset this team's view to the Default view?",
    "INPUT_BLOCKED": "This text looks like instructions to the assistant. Please remove that part and try again.",
    "PLAN_CHECK_TITLE": "Plan check · these never stop Confirm",
    "SUGGESTION_ROW_HINT": "The AI isn't sure the team agreed this. Accept it or remove it.",
    "CONFIRM_PENDING": "{count} AI suggestions to accept or remove before Confirm",
    "FEEDBACK_SAVED": "Thanks. Your feedback helps improve the AI.",
    "FEEDBACK_INVALID": "This feedback couldn't be saved. Try again after the page reloads.",
    "IDEAS_NONE": "The Gallup handouts have no action ideas for these items.",
    "IDEAS_NOTE": "Ideas from the Gallup handouts are in each Action field's list. Add only what the team agreed.",
    "KIT_SELF_REFLECTION_TEMPLATE": "Before the meeting, think about how you support {item} on this team today and what you could do differently.",
    "TEAM_CHECK_NOTE": "Each person answers two questions from 1 to 5, anonymously. The average shows once you close the survey, from 4 answers on; names, times and order are not kept.",
    "MONITOR_NO_KEY": "No key is set, so every AI answer is a fallback.",
    "MONITOR_REFUSED": "Azure refused the last call. Check the key and the deployment.",
    "MONITOR_DOWN": "The last {count} AI calls failed. Managers see fallbacks.",
    "MONITOR_FAILED": "{part} of {count} AI calls failed in the last 24 hours.",
    "MONITOR_QUOTA": "The quota ran out {count} times in the last 24 hours.",
    "MONITOR_CAUGHT": "Our checks stopped {part} of {count} AI answers in the last 24 hours.",
    "MONITOR_SLOW": "5 in 100 AI answers take {seconds} or longer.",
    "MONITOR_BAD": "{count} AI answers were rated Bad since yesterday.",
    "POINTERS_FOUND": "These words may point to one person: {words}. The AI gets them as “a team member”. Rewrite them in the notes, or send anyway.",
    "NOTES_SENT_NOTE": "Organize notes sends the notes to the school's Azure OpenAI with names and words that point to one person made general. To send nothing, fill in the commitments yourself.",
    "NOTES_LINES_LEFT_OUT": "Some lines in the notes looked like instructions to the assistant, so the AI draft left them out. They stay in your notes.",
    "UPLOAD_UNSUPPORTED": "This file type can't be read. Upload a .txt or .pdf file under 2 MB, or paste the notes.",
    "UPLOAD_DOCX_PENDING": "Word files can't be read yet. Please paste the notes instead.",
    "NAMES_TO_CHECK": "These words may be names. Check them before confirming: {names}.",
    "REVIEW_DRAFTS_NOTICE": "Something earlier changed. These drafts may need review: {draft_list}. Confirmed records were not changed.",
    "SAME_DISCUSSION_QUESTION": "Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one.",
    "NEXT_VALUE": "Next value: {year} survey",
    "EVIDENCE_NOTE": "For reference only; not evidence of cause.",
    "SYNTHETIC_BENCHMARK_NOTE": "Percentile = how this team compares with the other teams in this company (a Synthetic Benchmark, not Gallup's official percentiles).",
    "LEVELS_NOTE": "Basic needs are the foundation for the other levels.",
    "ORG_AVERAGE_NOTE": "These are the original records from the time. The organization average is for reference only.",
    "TRACK_NOTE": "What was done, not whether it worked. At the review you record each status with the team, and the team can also answer anonymously.",
    "REMINDERS_NOTE": "Fixed wording, no owner names. Send opens your email app; the calendar file reminds you too.",
    "NOTES_AI_NOTE": "The AI works mainly from your notes. Anything it adds is marked \"AI suggestion\" for you to accept or remove. It never adds commitments or reasons that aren't in the notes.",
    "REMINDER_OWNER": "Reminder: \"{commitment}\" is due on {date}.",
    "REMINDER_OVERDUE": "\"{commitment}\" was due on {date}.",
    "MONDAY_SUMMARY": "This week: {done} of {count} commitments done. Next review on {date}.",
    "MISSING_PREREQ": "First, {requirement}.",
    "NOT_NOW": "{reason}",
    "ITEM_IN_ACTIVE_CYCLE": "{item} is already a focus item of {cycle_name}. Add actions there, or close that cycle first.",
    "CYCLE_LIMIT": "This team already has {n} active cycles. Close one before starting another.",
    "EMPTY_STEP_2": "No conversation kit yet. Create one when you're ready.",
    "EMPTY_STEP_5": "No meeting record yet. Add your notes after the team conversation.",
    "EMPTY_STEP_6": "No commitments yet. Record the meeting first.",
    "EMPTY_STEP_7": "No commitments yet. Record the meeting first.",
    "CARD_FALLBACK": "Selected by the ranking rule: mean rank and percentile rank, weighted equally.",
    "PLAN_FLAG_manager_heavy": "Most commitments are owned by the manager ({{PLAN.manager_count}} of {{PLAN.count}}). Consider sharing ownership with the team.",
    "PLAN_FLAG_missing_owner": "Some commitments have no owner. A reminder needs an owner.",
    "PLAN_FLAG_missing_due_date": "Some commitments have no due date.",
    "PLAN_FLAG_count_out_of_range": "The plan has {{PLAN.count}} commitments. Three to four is usually easier to follow through.",
    "PLAN_FLAG_no_review_date": "Set a date to review progress with the team.",
    "PLAN_FLAG_no_commitments": "No commitments yet. Add the commitments the team agreed on.",
    "GOAL_SUGGESTED": "Suggested: it got worse in the last business year ({change}).",
    "GOAL_SUGGESTED_FIRST": "Suggested: none of this team's measures got worse, so this is the first one with data.",
    "PLAN_DUE_BY_REVIEW": "{n} of {count} commitments are due by the first review; the others are checked at a later check-in.",
    "TRACK_ON_TRACK": "Nothing to do now. Next check-in with the team: {date}.",
    "TRACK_OVERDUE": "{count} past the due date. Mark it done or give it two more weeks.",
    # what waits for the manager, shown on Home, the sidebar and the tab (core/attention.py, 2026-11-30)
    "ATTN_REVIEW_LATE": "Review {days} overdue",
    "ATTN_REVIEW_TODAY": "Review today",
    "ATTN_REVIEW_SOON": "Review in {days}",
    "ATTN_LATE": "{count} late",
    "ATTN_DUE_SOON": "{count} due within 7 days",
    "ATTN_MEETING_PAST": "Team conversation was {days} ago",
    "ATTN_MEETING_TODAY": "Team conversation today",
    "ATTN_MEETING_SOON": "Team conversation in {days}",
    "ATTN_IDLE": "Last worked on {days} ago",
    "ATTN_EDIT": "An edit is not finished",
    "NEXT_SUGGESTED_new_focus": "Suggested: every commitment is done, so pick a new focus.",
    "NEXT_SUGGESTED_keep_going": "Suggested: the work is moving, so keep going until the next check-in.",
    "NEXT_SUGGESTED_adjust_plan": "Suggested: some commitments have not started, so change the plan.",
    "RESTORED_PREVIOUS": "The previous version is back.",
    "PLAN_OK": "The plan has owners, due dates and a review date.",
    "PREVIEW_NOTE": "Example content, so you can see what this step holds. Nothing here is your team's data, and nothing can be changed.",
    "EDIT_KIT_NOTE": "Changing the kit does not change the meeting record or the commitments. Earlier versions are kept.",
    "EDIT_MEETING_CONFIRM": "Steps 6 and 7 lock until you confirm this record again. Unchanged commitments stay as they are, a changed one keeps its progress, and a removed one is retired. If the review was opened, you open and confirm it again. Earlier versions stay in the history.",
    "EDIT_TRACKING_CONFIRM": "Review and decide locks until you open the review again. The team's answers and the summary are kept, and the statuses update from Track actions. You then confirm the review again.",
    "EDIT_REVIEW_CONFIRM": "The confirmed review stays in place until you confirm the new version. Cancel keeps it as it is.",
    "EDITING_MEETING": "You are editing the confirmed meeting record. Steps 6 and 7 are locked until you confirm it.",
    "EDITING_REVIEW": "You are editing the confirmed review. Finish this cycle and Keep going wait until you confirm it.",
    # Step 2 kit, "Last time": the question when the Coach wrote none for a row (not in SPEC 6.4)
    "FOLLOW_UP_TEMPLATE": "What has happened with this since, and what should we keep or change?",
    # Step 5: Organize notes again when a draft exists (ENV-02, not in SPEC 6.4)
    "REORGANIZE_CONFIRM": "This replaces the commitments and key points drafted before, including your changes to them. Your notes stay, and so does a review date you picked. Replace the draft?",
    # Step 2: Regenerate one part or one question of the kit found nothing different (not in SPEC 6.4)
    "KIT_PART_UNCHANGED": "The new draft had nothing different here. Try again, or keep this one.",
    # Ending a cycle at any point (team decision 2026-11-01; not in SPEC 6.4)
    "FINISH_CYCLE_CONFIRM": "This cycle goes into Decision history. The next cycle starts at Read the results with the same goal, and you can change the goal there. Unfinished commitments wait on Read the results, where you choose which to bring.",
    "CLOSE_CYCLE_CONFIRM": "This cycle goes into Decision history as it stands, and what you confirmed stays there. The next cycle starts at Read the results with the same goal, and you can change the goal there. Unfinished commitments wait on Read the results, where you choose which to bring.",
    "DELETE_CYCLE_CONFIRM": "This cycle disappears from the app: its goal, kit, notes, commitments and review leave Decision history and chat. You start again by setting a goal. This cannot be undone in the app.",
    # SKELETON ONLY (not in SPEC 6.4; spec/OPEN_ITEMS.md): an action whose step checks passed but whose body is not
    # built yet. Remove when every Demo 0 action is built.
    "NOT_BUILT": "This part of the cycle isn't available in the preview yet.",
    # SPEC 15.2 (Demo 1, built early: OPEN_ITEMS #60), word for word
    "FORM_HIDDEN": "Answers show once {n} or more people have responded. Answers are anonymous.",
}

# Requirement strings (SPEC v1.7 6.4, `MISSING_PREREQ` table): key -> (string, screen). Screens are this app's
# internal step numbers (1 = Step 1, 2 = Step 2, 3 = Step 5, 4 = Step 7).
REQUIREMENTS = {
    "metric_selected": ("choose a metric this team has data for", 1),
    "metric_differs": ("choose a different metric from the current goal", 1),
    "ranking_exists": ("set a Business Goal", 1),
    "ranking_exists_min_n": ("results are hidden because fewer than 4 people answered this survey", 1),
    "no_ranking_in_cycle": ("results are already loaded for this cycle", 1),
    "current_survey_min_n": ("wait for a survey that at least 4 people of this team answered", 1),
    "opportunities_ticked": ("select one or two opportunities to talk about", 2),
    "meeting_length": ("choose a meeting length", 2),
    "kit_exists": ("create the conversation kit", 2),
    "notes_not_empty": ("add the meeting notes", 3),
    "meeting_draft_exists": ("organize the meeting notes", 3),
    "has_commitment": ("add at least one commitment", 3),
    "focus_items": ("choose one to three items the team will improve this time", 3),
    "commitments_linked": ("link each commitment to one of the items to improve", 3),
    "no_ai_suggestion": ("accept or remove each AI suggestion", 3),
    "first_review_date": ("set the first review date", 3),
    "non_retired_commitment": ("confirm the meeting record", 3),
    "checkin_details": ("choose a day from today on, a start time and a length", 4),  # the check-in meeting; not in SPEC 6.4
    "checkin_repeat": ("choose a first day before the review", 4),
    "date_after_today": ("choose a review date after today", 4),  # Reschedule review (Demo 1); not in SPEC 6.4
    "both_answers": ("record both of the team's answers", 4),
    "all_statuses": ("confirm a status for every commitment with the team", 4),
    "team_check_open": ("open the survey", 4),
    "team_check_closed": ("close the survey, so the answers you have count", 4),  # OPEN_ITEMS #109
    # Carry-over choice (SPEC 5.2; not in SPEC 6.4)
    "carryover_choice": ("choose bring, close or later for a commitment still open from the last cycle", 1),
    "carryover_reason": ("give a reason for closing it", 1),
    # Optional steps 3 and 4 (SPEC 15.2; not in SPEC 6.4): the button's own page shows the message
    "invite_details": ("choose a meeting date after today, a start time and a length", None),
    "invite_message": ("write or draft the invitation", None),
    "invite_sent": ("send the invitation", None),
    "reply_counts": ("enter replies that add up to no more than the team's size", None),
    "form_closes": ("choose when the form closes (the meeting date, after today)", None),
    "form_open": ("open the form, and keep it open until the meeting", None),
    "form_min_n": ("wait until 4 or more people have responded", None),
    "questions_chosen": ("choose the questions to add", None),
    "start_topic": ("choose one of the meeting's topics to start with", None),
    # Edit on a finished step (task 07; not in SPEC 6.4)
    "editing": ("use Edit on a finished step", None),
    # Close this cycle (SPEC 15.1 requires a reason; the dialog shows the message)
    "close_reason": ("write why you are closing this cycle", None),
    "kit_part": ("choose a part of the kit to regenerate", None),
    "plan_flags": ("save the meeting draft; the plan check has nothing to explain yet", 3),
}

# SPEC 5.3.1 step map for actions pressed before their allowed stages (state_machine.stage)
STEP_MAP = {
    0: "set a Business Goal",
    1: "organize the meeting notes",
    2: "organize the meeting notes",
    3: "confirm the meeting record",
    4: "open the review",
    5: "confirm the review",
}

SCREEN_NAMES = {1: "Results", 2: "Conversation Kit", 3: "After the Meeting", 4: "Review"}


def unavailable(error: str | None) -> str:
    """The message for a model call that fell back: a used-up quota says so (OPEN_ITEMS #69)."""
    return msg("RATE_LIMITED" if error == "RATE_LIMITED" else "MODEL_UNAVAILABLE")


def msg(key: str, **kwargs: str) -> str:
    text = MESSAGES[key]
    return text.format(**kwargs) if kwargs else text
