"""Ending a cycle: Keep going, New focus (Finish this cycle), Change goal "No", the Carry-over choice on step 1, Close
this cycle and Delete this cycle (team decision 2026-11-01), and the date that follows the computer."""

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


def _bring_into_cycle_2(con):
    """Cycle 1 ended with one open commitment; cycle 2 brings it in and confirms it. Returns (cycle 1 id, its id)."""
    open_id, _ = _reviewed(con)
    first = active_cycle(con, "T006")["cycle_id"]
    assert run_action(con, "T006", "new_focus", {}).ok
    carry = con.execute("SELECT carryover_id FROM carryovers").fetchone()[0]
    assert run_action(con, "T006", "carryover_choice", {"carryover_id": carry, "choice": "bring"}).ok
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
    body = {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"],
            "commitments": [{"commitment_id": open_id, "carried_over": True, "item_id": "Q07", "text": "Keep a shared idea log"}]}
    assert run_action(con, "T006", "confirm_meeting", body).ok
    assert con.execute("SELECT cycle_id FROM commitments WHERE commitment_id=?", (open_id,)).fetchone()[0] != first
    return first, open_id


def test_a_cycle_can_be_closed_halfway_with_a_reason(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        old = active_cycle(con, "T006")["cycle_id"]
        blocked = run_action(con, "T006", "close_cycle", {"reason": "   "})
        assert not blocked.ok and "why you are closing" in blocked.message
        assert run_action(con, "T006", "close_cycle", {"reason": "Priorities changed"}).ok
        closed = con.execute("SELECT status, close_reason FROM cycles WHERE cycle_id=?", (old,)).fetchone()
        assert tuple(closed) == ("closed", "Priorities changed")
        new = active_cycle(con, "T006")
        assert (new["cycle_number"], new["step"]) == (2, 1)
        assert con.execute("SELECT metric_id FROM goals WHERE cycle_id=?", (new["cycle_id"],)).fetchone()[0] == "turnover_rate"
        assert con.execute("SELECT COUNT(*) FROM records WHERE kind='decision'").fetchone()[0] == 0  # no review, no decision
    state = client.get("/api/teams/T006/state").json()
    assert state["last_closed"]["cycle_number"] == 1
    history = client.get("/api/teams/T006/history").json()
    assert [c["close_reason"] for c in history["cycles"]] == [None, "Priorities changed"]


def test_closing_after_the_review_uses_finish(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        blocked = run_action(con, "T006", "close_cycle", {"reason": "Done"})
        assert not blocked.ok and "Finish this cycle" in blocked.message
        assert active_cycle(con, "T006")["cycle_number"] == 1


def test_a_cycle_without_a_goal_has_nothing_to_end(app_db, no_llm):
    with connect() as con:
        assert not run_action(con, "T006", "close_cycle", {"reason": "Not needed"}).ok
        assert not run_action(con, "T006", "delete_cycle", {}).ok


def test_a_closed_cycle_passes_on_commitments_still_waiting(app_db, no_llm):
    """A cycle closed before its meeting never reached the carry-overs waiting in it: they wait in the next one."""
    with connect() as con:
        open_id, _ = _reviewed(con)
        first = active_cycle(con, "T006")["cycle_id"]
        assert run_action(con, "T006", "new_focus", {}).ok
        assert run_action(con, "T006", "close_cycle", {"reason": "Restart"}).ok
        new = active_cycle(con, "T006")
        row = con.execute("SELECT commitment_id, from_cycle_id, choice FROM carryovers WHERE to_cycle_id=?", (new["cycle_id"],)).fetchall()
    assert [tuple(r) for r in row] == [(open_id, first, "decide_later")]


def test_deleting_a_cycle_hides_it_and_keeps_its_records(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        old = active_cycle(con, "T006")["cycle_id"]
        kept = con.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        assert run_action(con, "T006", "delete_cycle", {}).ok
        new = active_cycle(con, "T006")
        assert (new["cycle_number"], new["step"]) == (1, 0)  # the number is free again
        assert con.execute("SELECT COUNT(*) FROM records").fetchone()[0] == kept  # AGENTS rule 6
        assert con.execute("SELECT deleted_on FROM cycles WHERE cycle_id=?", (old,)).fetchone()[0]
        assert con.execute("SELECT COUNT(*) FROM reminders WHERE cycle_id=?", (old,)).fetchone()[0] == 0
    state = client.get("/api/teams/T006/state").json()
    assert state["cycle"]["stage"] == 0 and state["last_closed"] is None
    assert [c["cycle_number"] for c in client.get("/api/teams/T006/history").json()["cycles"]] == [1]
    assert client.get("/api/teams/T006/carryovers").json()["carryovers"] == []


def test_deleting_a_cycle_keeps_what_chat_and_the_kit_know_clean(app_db, no_llm, tmp_path, monkeypatch):
    import sqlite3

    import config
    from tools.history import read_decision_history

    monkeypatch.setattr(config, "AGENT_DB", tmp_path / "agent.db")
    with connect() as con:
        _reviewed(con)
        old = active_cycle(con, "T006")["cycle_id"]
        assert [e.cycle_id for e in read_decision_history(con, "T006")] == [old]
        assert run_action(con, "T006", "delete_cycle", {}).ok
        assert old not in [e.cycle_id for e in read_decision_history(con, "T006")]
    agent = sqlite3.connect(tmp_path / "agent.db")
    assert agent.execute("SELECT COUNT(*) FROM commitments WHERE team_id='T006'").fetchone()[0] == 0
    assert agent.execute("SELECT COUNT(*) FROM history WHERE team_id='T006' AND cycle IS NOT NULL").fetchone()[0] == 0


def test_deleting_a_cycle_returns_what_it_brought_in(app_db, no_llm):
    with connect() as con:
        first, open_id = _bring_into_cycle_2(con)
        assert run_action(con, "T006", "delete_cycle", {}).ok
        new = active_cycle(con, "T006")
        assert new["cycle_number"] == 2
        assert con.execute("SELECT cycle_id, retired FROM commitments WHERE commitment_id=?", (open_id,)).fetchone()[0] == first
        row = con.execute("SELECT commitment_id, from_cycle_id, choice FROM carryovers WHERE to_cycle_id=?", (new["cycle_id"],)).fetchone()
    assert tuple(row) == (open_id, first, "decide_later")


def test_an_older_database_gets_the_new_columns(tmp_path, no_llm):
    import sqlite3

    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE cycles (cycle_id INTEGER PRIMARY KEY)")
    old.close()
    with connect(path) as con:
        columns = {r[1] for r in con.execute("PRAGMA table_info(cycles)")}
    assert {"review_opened", "reopened_from", "deleted_on"} <= columns


def test_agent_db_builds_from_an_older_database(app_db, tmp_path, monkeypatch):
    import sqlite3

    from core import db
    from pipeline.build_agent_db import build

    old = sqlite3.connect(app_db)
    old.execute("ALTER TABLE cycles DROP COLUMN deleted_on")
    old.close()
    monkeypatch.setattr(db, "_upgraded", set())
    build(app_db, tmp_path / "agent.db")
    assert (tmp_path / "agent.db").exists()


def test_the_date_follows_the_computer(monkeypatch):
    from datetime import date

    import config
    from core import clock

    class Computer(date):
        now = date(2026, 11, 1)

        @classmethod
        def today(cls):
            return cls.now

    monkeypatch.setattr(clock, "date", Computer)
    monkeypatch.setattr(config, "DEMO_TODAY", None)
    monkeypatch.setattr(clock, "_demo_today", None)
    assert clock.today() == date(2026, 11, 1)
    Computer.now = date(2026, 11, 2)
    assert clock.today() == date(2026, 11, 2)  # the next day needs no change or restart

    clock.set_demo_today(date(2026, 12, 1))  # a date picked ahead holds...
    assert clock.today() == date(2026, 12, 1)
    Computer.now = date(2026, 12, 5)
    assert clock.today() == date(2026, 12, 5)  # ...until the real date passes it

    monkeypatch.setattr(config, "DEMO_TODAY", date(2026, 10, 14))  # DEMO_TODAY in .env fixes it
    monkeypatch.setattr(clock, "_demo_today", date(2026, 10, 14))
    assert clock.today() == date(2026, 10, 14)


def test_history_counts_live_status_before_the_review(app_db, no_llm):
    """ENV-01: before its review, a cycle counts step 6's live status."""
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
        run_action(con, "T006", "confirm_meeting", {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"],
                                                    "commitments": [{"item_id": "Q07", "text": "Keep a shared idea log"}]})
        first = con.execute("SELECT commitment_id FROM commitments").fetchone()[0]
        run_action(con, "T006", "update_progress", {"commitment_id": first, "progress": "in_progress"})
    live = client.get("/api/teams/T006/history").json()["cycles"][0]
    assert live["tracked_as"] == "live" and live["commitments"][0]["tracked"] == "in_progress"  # step 6, before any review


def test_history_counts_reviewed_commitments_once_as_confirmed(app_db, no_llm):
    with connect() as con:
        open_id, done_id = _reviewed(con)  # review confirmed: open one in progress, the other done
    reviewed = client.get("/api/teams/T006/history").json()["cycles"][0]
    assert reviewed["tracked_as"] == "at_review"
    assert {c["commitment_id"]: c["tracked"] for c in reviewed["commitments"]} == {open_id: "in_progress", done_id: "done"}
    with connect() as con:
        assert run_action(con, "T006", "new_focus", {}).ok
        carry = con.execute("SELECT carryover_id FROM carryovers").fetchone()
        if carry:
            run_action(con, "T006", "carryover_choice", {"carryover_id": carry[0], "choice": "bring"})
    closed = next(c for c in client.get("/api/teams/T006/history").json()["cycles"] if c["status"] == "closed")
    assert closed["tracked_as"] == "at_review"
    assert {c["commitment_id"]: c["tracked"] for c in closed["commitments"]}[done_id] == "done"
    ids = [x["commitment_id"] for c in client.get("/api/teams/T006/history").json()["cycles"] for x in c["commitments"]]
    assert len(ids) == len(set(ids))
