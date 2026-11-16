"""Anonymity beyond names (judges' feedback, 2026-11-16): words that point to one person are listed before the notes
go to the model and are made general in what it receives; step 5 can also be filled in without AI."""

import json

from core.db import connect
from core.identifying import generalize, pointers_in
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm

NOTES = ("The new hire said the form is confusing. She asked for help. The person on the night shift agreed to test it "
         "with our team lead. His idea was good. The team agreed to simplify the form.")


def test_words_that_point_to_one_person_are_found_and_made_general():
    assert pointers_in(NOTES) == ["The new hire", "She", "The person on the night shift", "our team lead", "His"]
    text = generalize(NOTES)
    assert text.startswith("A team member said the form is confusing. They asked for help. A team member agreed")
    assert "with a team member. Their idea" in text and "night" not in text and "She" not in text
    assert pointers_in("The team agreed to meet on Mondays.") == []


def test_the_model_gets_the_general_text_and_the_notes_stay_as_typed(app_db):
    seen = []
    draft = {"key_points": [], "quotes": [], "focus_items": ["Q07"], "first_review_date": None,
             "first_review_date_is_suggestion": False, "commitments": [], "suggestions": [], "possible_names": [],
             "citation_ids": []}
    set_llm(FakeLLM({"MeetingDraft": lambda inp: seen.append(inp) or json.dumps(draft)}))
    try:
        with connect() as con:
            run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
            run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
            run_action(con, "T006", "organize_notes", {"notes": NOTES, "meeting_date": "2026-10-14"})
            stored = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC "
                                            "LIMIT 1").fetchone()[0])["notes"]
    finally:
        set_llm(None)
    assert "new hire" not in seen[0] and "night shift" not in seen[0] and "She " not in seen[0]
    assert stored == NOTES


def test_step_5_can_be_filled_in_without_ai(app_db):
    calls = []
    set_llm(FakeLLM({"MeetingDraft": lambda inp: calls.append(inp) or "{}"}))
    try:
        with connect() as con:
            run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
            run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
            r = run_action(con, "T006", "fill_meeting_manually", {"notes": NOTES, "meeting_date": "2026-10-14"})
            row = con.execute("SELECT source, json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC LIMIT 1").fetchone()
            step = active_cycle(con, "T006")["step"]
    finally:
        set_llm(None)
    assert r.ok and step == 3 and row["source"] == "manager_edit" and calls == []  # nothing went to a model
    # since 2026-11-16 the plan starts prefilled by code (SPEC 5.2): one row per focus item, the action left to the manager
    assert [(c["item_id"], c["text"]) for c in json.loads(row["json"])["commitments"]] == [("Q07", "")]
