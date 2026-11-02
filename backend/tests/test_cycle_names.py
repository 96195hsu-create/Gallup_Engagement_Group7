"""Cycle names (OPEN_ITEMS #66): a built name from the start month and the focus items or goal, or the manager's."""

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import run_action

client = TestClient(app)


def _state():
    return client.get("/api/teams/T006/state").json()


def test_a_cycle_is_named_by_its_month_and_goal_then_its_focus_items(app_db, no_llm):
    assert _state()["cycle"]["label"] == "Oct 2026 · no goal yet"
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    assert _state()["cycle"]["label"] == "Oct 2026 · Turnover rate"
    with connect() as con:
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
        assert run_action(con, "T006", "confirm_meeting", {
            "meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"],
            "commitments": [{"item_id": "Q07", "text": "Keep a shared idea log"}]}).ok
    label = _state()["cycle"]["label"]
    assert label.startswith("Oct 2026 · Q07 ")
    assert client.get("/api/teams/T006/history").json()["cycles"][0]["label"] == label


def test_the_manager_can_rename_a_cycle_and_go_back(app_db, no_llm):
    cid = _state()["cycle"]["cycle_id"]
    r = client.put(f"/api/teams/T006/cycles/{cid}/name", json={"name": "  Ideas   heard  "}).json()
    assert r == {"name": "Ideas heard", "label": "Ideas heard"}
    assert _state()["cycle"]["label"] == "Ideas heard"
    assert client.put(f"/api/teams/T006/cycles/{cid}/name", json={"name": "x" * 80}).json()["name"] == "x" * 60
    assert client.put(f"/api/teams/T006/cycles/{cid}/name", json={"name": " "}).json()["name"] is None
    assert _state()["cycle"]["label"] == "Oct 2026 · no goal yet"


def test_a_name_cannot_reach_another_team_or_hold_a_member_name(app_db, no_llm):
    from core import team_members

    with connect() as con:
        team_members.save(con, "T006", ["Alex Kim"])
        other = con.execute("SELECT cycle_id FROM cycles WHERE team_id != 'T006' LIMIT 1").fetchone()
    cid = _state()["cycle"]["cycle_id"]
    assert client.put(f"/api/teams/T006/cycles/{cid}/name", json={"name": "Alex Kim's plan"}).json()["name"] == "Team member's plan"
    if other:
        assert client.put(f"/api/teams/T006/cycles/{other[0]}/name", json={"name": "x"}).status_code == 404
    assert client.put("/api/teams/T006/cycles/99999/name", json={"name": "x"}).status_code == 404
