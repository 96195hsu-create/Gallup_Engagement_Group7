"""SPEC 15.1 several cycles: up to MAX_ACTIVE_CYCLES, a switcher that changes no state, one active cycle per focus
item, one meeting for several cycles, and closing into another active cycle."""

import json

from fastapi.testclient import TestClient

import config
from api.main import app
from core.db import connect
from core.state_machine import active_cycle, active_cycles, run_action, select_cycle, stage
from tests.test_strict_flow import MEETING, _meeting

client = TestClient(app)


def test_start_up_to_the_limit_and_switching_changes_no_state(app_db, no_llm):
    with connect() as con:
        first = _meeting(con)  # cycle 1 at stage 4
        assert run_action(con, "T006", "start_cycle", {}).ok
        assert stage(active_cycle(con, "T006")) == 0  # the new one is selected
        assert run_action(con, "T006", "start_cycle", {}).ok
        blocked = run_action(con, "T006", "start_cycle", {})
        assert not blocked.ok and blocked.message == "This team already has 3 active cycles. Close one before starting another."
        cycles = active_cycles(con, "T006")
        assert len(cycles) == config.MAX_ACTIVE_CYCLES
        before = [(c["step"], c["review_opened"]) for c in cycles]
        assert select_cycle(con, "T006", cycles[0]["cycle_id"])
        assert active_cycle(con, "T006")["cycle_id"] == cycles[0]["cycle_id"]
        assert [(c["step"], c["review_opened"]) for c in active_cycles(con, "T006")] == before
        assert not select_cycle(con, "T001", cycles[0]["cycle_id"])  # another team's cycle
        assert len(first) == 2
    state = client.get("/api/teams/T006/state").json()
    assert [c["stage"] for c in state["cycles"]] == [4, 0, 0] and state["max_active_cycles"] == 3


def test_an_item_is_a_focus_item_of_one_active_cycle(app_db, no_llm):
    with connect() as con:
        _meeting(con)  # Q07 is cycle 1's focus item
        run_action(con, "T006", "start_cycle", {})
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "fill_meeting_manually", {"notes": "n", "meeting_date": "2026-10-14"})
        r = run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": [{"item_id": "Q07", "text": "Another log"}]})
        assert not r.ok and r.message.startswith("Q07 is already a focus item of ") and "close that cycle first" in r.message


def test_one_meeting_adds_commitments_to_another_active_cycle(app_db, no_llm):
    with connect() as con:
        _meeting(con)
        one = active_cycle(con, "T006")["cycle_id"]
        run_action(con, "T006", "start_cycle", {})
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        linked = json.loads(active_cycle(con, "T006")["linked_items_json"])
        other = next(i for i in linked[1:] if i != "Q07")
        run_action(con, "T006", "generate_kit", {"opportunities": [other], "minutes": 30})
        run_action(con, "T006", "fill_meeting_manually", {"notes": "n", "meeting_date": "2026-10-14"})
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "focus_items": [other], "commitments": [
            {"item_id": other, "text": "Here"}, {"item_id": "Q07", "text": "For cycle one", "cycle_id": one}]}).ok
        rows = {r["text"]: r["cycle_id"] for r in con.execute("SELECT text, cycle_id FROM commitments WHERE retired=0")}
        assert rows["For cycle one"] == one and rows["Here"] == active_cycle(con, "T006")["cycle_id"]
        # a row for another cycle must be on one of its focus items


def test_close_into_another_active_cycle_carries_the_open_commitments(app_db, no_llm):
    with connect() as con:
        ids = _meeting(con)
        one = active_cycle(con, "T006")["cycle_id"]
        run_action(con, "T006", "start_cycle", {})
        two = active_cycle(con, "T006")["cycle_id"]
        select_cycle(con, "T006", one)
        assert run_action(con, "T006", "close_cycle", {"reason": "merged", "into_cycle_id": two}).ok
        assert [c["cycle_id"] for c in active_cycles(con, "T006")] == [two]  # no new cycle was started
        assert active_cycle(con, "T006")["cycle_id"] == two
        waiting = {r["commitment_id"] for r in con.execute("SELECT commitment_id FROM carryovers WHERE to_cycle_id=?", (two,))}
        assert waiting == set(ids)


def test_deleting_one_of_several_cycles_selects_another(app_db, no_llm):
    with connect() as con:
        _meeting(con)
        one = active_cycle(con, "T006")["cycle_id"]
        run_action(con, "T006", "start_cycle", {})
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "delete_cycle", {}).ok
        assert [c["cycle_id"] for c in active_cycles(con, "T006")] == [one]
        assert active_cycle(con, "T006")["cycle_id"] == one
