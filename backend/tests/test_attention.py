"""What waits for the manager (core/attention.py, OPEN_ITEMS #106): dates only, most urgent first."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from api.main import app
from core import clock
from core.db import connect
from core.state_machine import run_action

client = TestClient(app)


def _attention():
    return [(a["tone"], a["text"]) for a in client.get("/api/teams/T006/state").json()["attention"]]


def _tracking(con, due="2026-10-27", review="2026-11-19"):
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "The team agreed.", "meeting_date": "2026-10-14"})
    run_action(con, "T006", "confirm_meeting", {"meeting_date": "2026-10-14", "first_review_date": review, "focus_items": ["Q07"],
                                               "commitments": [{"item_id": "Q07", "text": "Weekly check-in", "due_date": due}]})


def _on(monkeypatch, day):
    monkeypatch.setattr(clock, "today", lambda: date.fromisoformat(day))


def test_a_new_cycle_waits_for_nothing(app_db, no_llm):
    assert _attention() == []


@pytest.mark.parametrize("day,expected", [
    ("2026-10-15", []),
    ("2026-10-20", [("soon", "1 commitment due within 7 days")]),
    ("2026-10-27", [("soon", "1 commitment due within 7 days")]),
    ("2026-10-28", [("late", "1 commitment late")]),
    ("2026-11-12", [("late", "1 commitment late"), ("soon", "Review in 7 days")]),
    ("2026-11-19", [("late", "1 commitment late"), ("today", "Review today")]),
    ("2026-11-20", [("late", "Review 1 day overdue"), ("late", "1 commitment late")]),
])
def test_dates_of_the_plan(app_db, no_llm, monkeypatch, day, expected):
    with connect() as con:
        _tracking(con)
    _on(monkeypatch, day)
    assert _attention() == expected


def test_a_done_commitment_is_never_late(app_db, no_llm, monkeypatch):
    with connect() as con:
        _tracking(con)
        cid = con.execute("SELECT commitment_id FROM commitments").fetchone()[0]
        run_action(con, "T006", "update_progress", {"commitment_id": cid, "progress": "done"})
    _on(monkeypatch, "2026-10-28")
    assert _attention() == []


def test_the_team_conversation_before_and_after_its_day(app_db, no_llm, monkeypatch):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "send_invite", {"meeting_date": "2026-10-20", "start_time": "10:00", "length_min": 30,
                                                "location": "Room 2", "subject": "Talk", "body": "Hello"})
    for day, tone, text in (("2026-10-18", "soon", "Team conversation in 2 days"), ("2026-10-20", "today", "Team conversation today"),
                            ("2026-10-23", "late", "Team conversation was 3 days ago")):
        _on(monkeypatch, day)
        assert _attention() == [(tone, text)]


def test_a_cycle_left_for_a_week_says_so_but_never_over_something_dated(app_db, no_llm, monkeypatch):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        con.execute("UPDATE ui_events SET ts='2026-10-14 09:00:00'")
        con.commit()
    _on(monkeypatch, "2026-10-20")
    assert _attention() == []
    _on(monkeypatch, "2026-10-21")
    assert _attention() == [("idle", "Last worked on 7 days ago")]


def test_nothing_about_people_or_scores(app_db, no_llm, monkeypatch):
    with connect() as con:
        _tracking(con)
    _on(monkeypatch, "2026-12-01")
    text = str(client.get("/api/teams/T006/state").json()["attention"])
    assert "Weekly check-in" not in text and "Q07" not in text
