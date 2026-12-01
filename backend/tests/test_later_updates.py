"""A commitment left in a finished cycle can still be updated (user 2026-11-30, OPEN_ITEMS #107): a new row each time, the
confirmed record never changes, and the running cycle is untouched."""

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import run_action

client = TestClient(app)


def _finished(con, statuses=("in_progress", "not_started")):
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "The team agreed.", "meeting_date": "2026-10-14"})
    run_action(con, "T006", "confirm_meeting", {"meeting_date": "2026-10-14", "first_review_date": "2026-10-14", "focus_items": ["Q07"],
        "commitments": [{"item_id": "Q07", "text": f"Action {i}", "due_date": "2026-10-20"} for i in range(len(statuses))]})
    ids = [r[0] for r in con.execute("SELECT commitment_id FROM commitments ORDER BY commitment_id")]
    run_action(con, "T006", "open_review", {})
    assert run_action(con, "T006", "confirm_review", {"held_date": "2026-10-14", "answer_did_we_do_it": "Partially", "answer_did_it_help": "Yes",
        "statuses": {str(i): s for i, s in zip(ids, statuses)}, "summary_text": "We started."}).ok
    assert run_action(con, "T006", "new_focus", {}).ok
    return ids


def _act(cid, progress, team="T006"):
    return client.post(f"/api/teams/{team}/actions/update_closed_commitment", json={"commitment_id": cid, "progress": progress}).json()


def _history():
    return {x["commitment_id"]: x for c in client.get("/api/teams/T006/history").json()["cycles"] if c["status"] == "closed" for x in c["commitments"]}


def test_a_later_status_shows_and_the_record_stays(app_db, no_llm):
    with connect() as con:
        first, second = _finished(con)
        before = [tuple(r) for r in con.execute("SELECT * FROM commitments ORDER BY 1")] + [tuple(r) for r in con.execute("SELECT * FROM records ORDER BY 1")]
    stage = client.get("/api/teams/T006/state").json()["cycle"]["stage"]
    assert _act(first, "done")["ok"]
    row = _history()[first]
    assert (row["at_close"], row["tracked"], row["can_update"]) == ("in_progress", "done", True) and row["updated_on"]
    assert _history()[second]["tracked"] == "not_started" and "updated_on" not in _history()[second]
    assert _act(first, "in_progress")["ok"]  # a slip can be put back; both rows are kept
    assert _history()[first]["tracked"] == "in_progress"
    with connect() as con:
        after = [tuple(r) for r in con.execute("SELECT * FROM commitments ORDER BY 1")] + [tuple(r) for r in con.execute("SELECT * FROM records ORDER BY 1")]
        assert after == before
        assert con.execute("SELECT COUNT(*) FROM commitment_updates").fetchone()[0] == 2
    assert client.get("/api/teams/T006/state").json()["cycle"]["stage"] == stage


def test_finished_later_is_no_longer_still_open(app_db, no_llm):
    with connect() as con:
        first, second = _finished(con)
    open_ids = lambda: [r["commitment_id"] for r in client.get("/api/teams/T006/carryovers").json()["carryovers"]]  # noqa: E731
    assert open_ids() == [first, second]
    _act(first, "done")
    assert open_ids() == [second]
    _act(first, "in_progress")
    assert open_ids() == [first, second]


def test_one_brought_into_the_running_cycle_is_updated_there(app_db, no_llm):
    with connect() as con:
        first, _ = _finished(con)
        k = con.execute("SELECT carryover_id FROM carryovers WHERE commitment_id=?", (first,)).fetchone()[0]
        assert run_action(con, "T006", "carryover_choice", {"carryover_id": k, "choice": "bring"}).ok
    out = _act(first, "done")
    assert not out["ok"] and "current cycle" in out["message"] and _history()[first]["can_update"] is False


def test_only_this_teams_finished_cycles_and_only_known_statuses(app_db, no_llm):
    with connect() as con:
        first, _ = _finished(con)
    client.get("/api/teams/T001/state")
    for out in (_act(first, "done", "T001"), _act(99999, "done"), _act(first, "great"), _act("x", "done"), _act(None, "done"), _act(True, "done")):
        assert not out["ok"] and out["message"]
    with connect() as con:
        assert con.execute("SELECT COUNT(*) FROM commitment_updates").fetchone()[0] == 0
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    assert _act(first, "done")["ok"]  # at any stage of the running cycle
