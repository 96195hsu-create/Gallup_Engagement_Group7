"""Calendar file and chat message (judges' feedback, 2026-11-16): the plan goes into the manager's own tools without
connecting any account. No owner names, no survey numbers."""

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import run_action
from core.team_members import save

client = TestClient(app)


def _plan(con):
    save(con, "T006", ["Priya Shah"])
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "send_invite", {"meeting_date": "2026-10-20", "start_time": "10:00", "length_min": 30,
                                            "location": "Room 2", "subject": "Team conversation", "body": "Hello team"})
    run_action(con, "T006", "organize_notes", {"notes": "The team agreed to hold a weekly check-in.", "meeting_date": "2026-10-20"})
    owner = con.execute("SELECT member_id FROM team_members WHERE display_name='Priya Shah'").fetchone()[0]
    run_action(con, "T006", "confirm_meeting", {
        "meeting_date": "2026-10-20", "first_review_date": "2026-11-19", "focus_items": ["Q07"],
        "commitments": [{"item_id": "Q07", "text": "Hold a weekly check-in", "due_date": "2026-10-27", "owner_member_id": owner}]})


def test_the_calendar_file_has_the_meeting_the_review_and_the_due_dates(app_db, no_llm):
    with connect() as con:
        _plan(con)
    r = client.get("/api/teams/T006/calendar.ics")
    assert r.headers["content-type"].startswith("text/calendar")
    body = r.text
    assert body.startswith("BEGIN:VCALENDAR\r\n") and body.endswith("END:VCALENDAR\r\n")
    assert "DTSTART:20261020T100000" in body and "LOCATION:Room 2" in body
    assert "DTSTART;VALUE=DATE:20261119" in body and "SUMMARY:Due: Hold a weekly check-in" in body
    assert "Priya" not in body


def test_every_event_carries_its_own_reminder(app_db, no_llm):
    """UX review item 23: the calendar reminds the manager (a day before the meeting, the working day before each due
    date and the review), so nothing has to be sent by the app."""
    with connect() as con:
        _plan(con)
    body = client.get("/api/teams/T006/calendar.ics").text
    events = body.count("BEGIN:VEVENT")
    assert events == 3 and body.count("BEGIN:VALARM") == events
    assert "TRIGGER:-P1D" in body and body.count("TRIGGER:-PT15H") == 2
    assert "Priya" not in body


def test_the_message_lists_the_plan_without_owners(app_db, no_llm):
    with connect() as con:
        _plan(con)
    text = client.get("/api/teams/T006/plan-message").json()["text"]
    assert "• Hold a weekly check-in (by 2026-10-27)" in text and "2026-11-19" in text and "Priya" not in text
