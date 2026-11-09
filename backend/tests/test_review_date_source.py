"""ENV-02, ENV-04, ENV-05 (teammates' feedback 2026-11-04): the first review date comes from the manager, then the notes, then the
default; a default from an earlier Organize notes never hides a date the notes state."""

import json

from core.db import connect
from core.state_machine import run_action
from llm.client import FakeLLM, set_llm

NOTES = ("We agreed to introduce a monthly learning session. The manager will coordinate the first session by "
         "November 17, 2026. Our next review will be on November 30, 2026.")


def _extraction(review_date):
    return json.dumps({
        "key_points": ["The team agreed to introduce a monthly learning session."], "quotes": [],
        "focus_items": ["Q07"], "first_review_date": review_date, "first_review_date_is_suggestion": False,
        "commitments": [{"text": "Coordinate the first learning session", "item_id": "Q07", "due_date": "2026-11-17",
                         "due_date_is_suggestion": False, "answers_quote": "The manager will coordinate the first session by November 17, 2026.",
                         "is_suggestion": False, "is_assigned_action": True}],
        "suggestions": [], "possible_names": [], "citation_ids": []})


def _draft(con):
    return json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])


def _ready(con):
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})


def test_the_review_date_and_the_due_date_go_to_their_own_fields(app_db, no_llm):
    set_llm(FakeLLM({"MeetingDraft": _extraction("2026-11-30")}))
    with connect() as con:
        _ready(con)
        assert run_action(con, "T006", "organize_notes", {"notes": NOTES, "meeting_date": "2026-11-12"}).ok
        draft = _draft(con)
    assert (draft["first_review_date"], draft["first_review_date_source"]) == ("2026-11-30", "notes")
    assert draft["commitments"][0]["due_date"] == "2026-11-17"  # Nov 17 is the action's deadline, not the review


def test_an_earlier_default_does_not_hide_the_date_in_the_notes(app_db, no_llm):
    """The reported bug: the default from the first run came back as if the manager had chosen it."""
    # the first notes state no review date; the second ones do (the fake answers by what it was given)
    set_llm(FakeLLM({"MeetingDraft": lambda given: _extraction("2026-11-30" if "November 30" in str(given) else None)}))
    with connect() as con:
        _ready(con)
        run_action(con, "T006", "organize_notes", {"notes": NOTES.replace(" Our next review will be on November 30, 2026.", ""),
                                                   "meeting_date": "2026-11-12"})
        first = _draft(con)
        assert (first["first_review_date"], first["first_review_date_source"]) == ("2026-12-12", "default")
        # the page sends the date it shows back, without the manual flag
        run_action(con, "T006", "organize_notes", {"notes": NOTES, "meeting_date": "2026-11-12",
                                                   "first_review_date": first["first_review_date"]})
        assert _draft(con)["first_review_date"] == "2026-11-30"


def test_a_date_the_manager_picked_survives_organize_notes(app_db, no_llm):
    set_llm(FakeLLM({"MeetingDraft": _extraction("2026-11-30")}))
    with connect() as con:
        _ready(con)
        run_action(con, "T006", "organize_notes", {"notes": NOTES, "meeting_date": "2026-11-12",
                                                   "first_review_date": "2026-12-02", "first_review_date_manual": True})
        draft = _draft(con)
    assert (draft["first_review_date"], draft["first_review_date_source"]) == ("2026-12-02", "manager")


def test_edited_key_points_are_kept_and_only_real_quotes_stay(app_db, no_llm):
    """ENV-05: the key points the manager edited reach the record; a quote not in the notes is dropped."""
    from core import team_members

    set_llm(FakeLLM({"MeetingDraft": _extraction("2026-11-30")}))
    with connect() as con:
        team_members.save(con, "T006", ["Alex Kim"])
        _ready(con)
        run_action(con, "T006", "organize_notes", {"notes": NOTES, "meeting_date": "2026-11-12"})
        draft = _draft(con)
        body = {"notes": NOTES, "meeting_date": "2026-11-12", "first_review_date": "2026-11-30", "focus_items": ["Q07"],
                "commitments": [{k: c[k] for k in ("text", "item_id", "due_date")} for c in draft["commitments"]],
                "key_points": ["Alex Kim will run the first learning session.", "  "],
                "quotes": [{"text": "Our next review will be on November 30, 2026."}, {"text": "A reworded quote."}]}
        assert run_action(con, "T006", "save_meeting_draft", body).ok
        saved = _draft(con)
        assert saved["key_points"] == ["Team member will run the first learning session."]
        assert [q["text"] for q in saved["quotes"]] == ["Our next review will be on November 30, 2026."]
        assert run_action(con, "T006", "confirm_meeting", body).ok
        record = json.loads(con.execute("SELECT json FROM records WHERE kind='meeting'").fetchone()[0])
    assert record["key_points"] == ["Team member will run the first learning session."]
    assert [q["text"] for q in record["quotes"]] == ["Our next review will be on November 30, 2026."]


def test_the_invitation_offers_the_kits_lengths_and_starts_at_the_kits(app_db, no_llm):
    """ENV-04: no length an invitation can set that the kit has no agenda for."""
    from fastapi.testclient import TestClient

    import config
    from api.main import app

    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 45})
    invite = TestClient(app).get("/api/teams/T006/invite").json()
    assert invite["length_options"] == list(config.KIT_MINUTES_OPTIONS) and 15 not in invite["length_options"]
    assert invite["defaults"]["length_min"] == 45
