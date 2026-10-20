"""Fixed messages (SPEC v1.5 6.3), word for word (MIN_N = 4).

Every code-generated chat reply, notice and error comes from this module.
"""

MESSAGES = {
    "REFUSAL_INPUT": "I can't help with that request. I can help you read your team's results, prepare a team conversation, and follow up on commitments.",
    "OUT_OF_SCOPE": "That's outside what I can help with here. I can help you read your team's results, prepare a team conversation, and follow up on commitments.",
    "WHY_REDIRECT": "Survey scores don't tell us why they changed. Your team is the best source for that. The conversation kit has questions you can ask them.",
    "CLARIFY_ITEM": "Which question do you mean? For example, Q02.",
    "CLARIFY_GENERIC": "Could you say a bit more about what you'd like to do?",
    "DONE": "Done.",
    "NOT_IN_DOCS": "The Gallup materials I have don't cover that.",
    "MODEL_UNAVAILABLE": "The assistant is unavailable right now. Your results and plan are still shown.",
    "CONTENT_FILTERED": "I can't respond to that. Please rephrase your request.",
    "RESULTS_HIDDEN": "Results are hidden because fewer than 4 people responded. This follows Gallup's default confidentiality threshold.",
    "INSUFFICIENT_DATA": "Insufficient data",
    "NEW_SURVEY_NOTICE": "A newer survey is available. Choose New focus after your next review, or start a new cycle, to use it.",
    "VIEW_HIDDEN": "That view isn't available for this team.",
    "SCREEN_REQUEST_UNSUPPORTED": "I can't change the screen from chat. Use the dropdowns on Survey overview to open a view, change the items, add a chart, or save or reset this team's Favourite view.",
    "CONFIRM_SAVE_DEFAULT": "Save the current view as this team's Favourite view? (buttons: Save / Cancel)",
    "CONFIRM_RESET_DEFAULT": "Reset this team's view to the Default view? (buttons: Reset / Cancel)",
    "INPUT_BLOCKED": "This text looks like instructions to the assistant. Please remove that part and try again.",
    "REVIEW_DRAFTS_NOTICE": "Something earlier changed. These drafts may need review: {draft_list}. Confirmed records were not changed.",
    "SAME_DISCUSSION_QUESTION": "Is this goal change part of the same team discussion? Yes keeps this cycle and saves the old goal in its history. No closes this cycle and starts a new one.",
    # DEMO PROFILE: annual KPIs
    "NEXT_QUARTERLY_UPDATE": "Next annual update",
    "EVIDENCE_NOTE": "For reference only; not evidence of cause.",
    "SYNTHETIC_BENCHMARK_NOTE": "Percentiles are a Synthetic Benchmark, not Gallup's official percentiles. Colour bands are project-defined.",
    "LEVELS_NOTE": "Basic needs are the foundation for the other levels.",
    "MISSING_PREREQ": "First, {requirement}.",
    "NOT_NOW": "{reason}",
    "EMPTY_SCREEN_2": "No conversation kit yet. Generate one when you're ready.",
    "EMPTY_SCREEN_3": "No meeting record yet. Paste your notes after the team conversation.",
    "EMPTY_SCREEN_4": "No commitments yet. Record the meeting first.",
    "CARD_FALLBACK": "Selected by the ranking rule: mean rank and percentile rank, weighted equally.",
    "PLAN_FLAG_manager_heavy": "Most commitments are owned by the manager ({{PLAN.manager_count}} of {{PLAN.count}}). Consider sharing ownership with the team.",
    "PLAN_FLAG_missing_owner": "Some commitments have no owner.",
    "PLAN_FLAG_missing_due_date": "Some commitments have no due date.",
    "PLAN_FLAG_count_out_of_range": "The plan has {{PLAN.count}} commitments. Three to four is usually easier to follow through.",
    "PLAN_FLAG_no_review_date": "Set a date to review progress with the team.",
    "PLAN_OK": "The plan has owners, due dates and a review date.",
    "PLAN_FLAG_no_commitments": "No commitments yet. Add the commitments the team agreed on.",
    # NOT IN SPEC 6.3 YET (task 03 A4 asks for "a clear message"; listed in spec/OPEN_ITEMS.md): notes upload
    "UPLOAD_TYPE": "Upload a Word (.docx), PDF or text (.txt) file, or paste the notes instead.",
    "UPLOAD_TOO_LARGE": "That file is larger than 2 MB. Upload a smaller file, or paste the notes instead.",
    "UPLOAD_UNREADABLE": "No text could be read from that file. Paste the notes instead.",
    # SKELETON ONLY (not in SPEC 6.3; listed in spec/OPEN_ITEMS.md): an action whose step checks
    # passed but whose body is not built yet. Remove when every Demo 0 action is built.
    "NOT_BUILT": "This part of the cycle isn't available in the preview yet.",
}

# Requirement strings (SPEC 6.3 second table): key -> (string, screen)
REQUIREMENTS = {
    "metric_selected": ("choose a metric", 1),
    "metric_differs": ("choose a different metric from the current goal", 1),
    "ranking_exists": ("set a Business Goal", 1),
    "ranking_exists_min_n": ("results are hidden for this team because fewer than 4 people responded", 1),
    "no_ranking_in_cycle": ("results are already loaded for this cycle", 1),
    "current_survey_min_n": ("wait for a survey with at least 4 respondents", 1),
    "focus_items": ("select one to three focus items", 2),
    "kit_exists": ("generate a conversation kit", 2),
    "notes_not_empty": ("paste the meeting notes", 3),
    "meeting_draft_exists": ("organize the meeting notes", 3),
    "has_commitment": ("add at least one commitment", 3),
    "owners_and_dates": ("give every commitment an owner and a due date", 3),
    "first_review_date": ("set the first review date", 3),
    "non_retired_commitment": ("confirm the meeting record", 3),
    "date_after_today": ("choose a review date after today", 4),
    "both_answers": ("record both of the team's answers", 4),
    "all_statuses": ("choose a status for every commitment", 4),
}

# SPEC 5.3.1 step map for actions pressed before their allowed steps
STEP_MAP = {
    0: "set a Business Goal",
    1: "organize the meeting notes",
    2: "organize the meeting notes",
    3: "confirm the meeting record",
    4: "confirm the review",
}

SCREEN_NAMES = {1: "Results", 2: "Conversation Kit", 3: "After the Meeting", 4: "Review"}


def msg(key: str, **kwargs: str) -> str:
    text = MESSAGES[key]
    return text.format(**kwargs) if kwargs else text
