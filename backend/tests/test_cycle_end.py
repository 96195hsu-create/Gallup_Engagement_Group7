"""After the review (SPEC 5.2): Keep going, New focus, Change goal "No" and the Carry-over choice on step 1."""

import json

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import active_cycle, run_action

client = TestClient(app)


def _reviewed(con):
    """T006 cycle 1 with two confirmed commitments, one reviewed as done; returns their ids (open, done)."""
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
    body = {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"],
            "commitments": [{"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21"},
                            {"item_id": "Q07", "text": "Reply to every idea", "due_date": "2026-10-28"}]}
    assert run_action(con, "T006", "confirm_meeting", body).ok
    ids = [r[0] for r in con.execute("SELECT commitment_id FROM commitments ORDER BY commitment_id")]
    review = {"held_date": "2026-11-13", "answer_did_we_do_it": "Partially", "answer_did_it_help": "Yes",
              "statuses": {str(ids[0]): "in_progress", str(ids[1]): "done"}}
    assert run_action(con, "T006", "open_review", {}).ok
    assert run_action(con, "T006", "confirm_review", review).ok
    return ids


def test_keep_going_starts_the_next_round_back_on_step_6(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        assert run_action(con, "T006", "keep_going", {}).ok
        cycle = active_cycle(con, "T006")
        assert (cycle["step"], cycle["review_round"], cycle["next_review_date"]) == (4, 2, "2026-12-13")
        decision = json.loads(con.execute("SELECT json FROM records WHERE kind='decision'").fetchone()[0])
        assert decision["choice"] == "keep_going"
    review = client.get("/api/teams/T006/review").json()
    assert review["confirmed"] is False  # round 2 has no confirmed review yet
    with connect() as con:
        assert "already" not in (run_action(con, "T006", "update_progress", {"commitment_id": 1, "progress": "done"}).message or "")


def test_new_focus_closes_the_cycle_and_carries_open_commitments(app_db, no_llm):
    with connect() as con:
        open_id, done_id = _reviewed(con)
        old = active_cycle(con, "T006")["cycle_id"]
        assert run_action(con, "T006", "new_focus", {}).ok
        new = active_cycle(con, "T006")
        assert new["cycle_id"] != old and new["step"] == 1 and new["cycle_number"] == 2 and new["ranking_id"]
        closed = con.execute("SELECT status, close_reason FROM cycles WHERE cycle_id=?", (old,)).fetchone()
        assert tuple(closed) == ("closed", "new focus")
        kinds = [r[0] for r in con.execute("SELECT kind FROM records WHERE cycle_id=? ORDER BY record_id", (old,))]
        assert kinds[-2:] == ["decision", "cycle_close"]
        assert con.execute("SELECT metric_id FROM goals WHERE cycle_id=?", (new["cycle_id"],)).fetchone()[0] == "turnover_rate"
        assert con.execute("SELECT COUNT(*) FROM reminders WHERE cycle_id=?", (old,)).fetchone()[0] == 0
    rows = client.get("/api/teams/T006/carryovers").json()
    assert [(r["commitment_id"], r["choice"], r["from_cycle"]) for r in rows["carryovers"]] == [(open_id, "decide_later", 1)]
    assert rows["editable"] is True


def test_carryover_choice_brings_or_closes_with_a_reason(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": False})
        row = con.execute("SELECT carryover_id FROM carryovers").fetchone()[0]
        r = run_action(con, "T006", "carryover_choice", {"carryover_id": row, "choice": "close_with_reason"})
        assert r.message == "First, give a reason for closing it."
        assert run_action(con, "T006", "carryover_choice", {"carryover_id": 999, "choice": "bring"}).message.startswith("First, choose bring")
        assert run_action(con, "T006", "carryover_choice", {"carryover_id": row, "choice": "bring"}).ok
        from core.dispatch import _brought_carryovers
        assert [c["text"] for c in _brought_carryovers(con, active_cycle(con, "T006")["cycle_id"])] == ["Keep a shared idea log"]


def test_cycle_end_needs_a_confirmed_review(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        for action in ("keep_going", "new_focus"):  # SPEC 5.3.1 step map: the next thing to do at step 1
            r = run_action(con, "T006", action, {})
            assert not r.ok and r.message == "First, organize the meeting notes."
        assert active_cycle(con, "T006")["cycle_number"] == 1
