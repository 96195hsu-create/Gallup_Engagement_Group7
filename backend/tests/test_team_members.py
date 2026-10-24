"""Task 03 A9 / SPEC v1.7 3.1: the team member list, kept by the manager, starts with the manager only."""

import sqlite3

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_starts_with_the_manager_only(app_db):
    assert client.get("/api/teams/T006/members").json() == {
        "members": [{"member_id": 1, "display_name": "Demo Manager", "is_manager": True}]}


def test_edit_team_list_keeps_the_manager_and_never_deletes(app_db):
    r = client.put("/api/teams/T006/members", json={"names": ["Priya  Shah", "Leo", "Leo"]}).json()
    assert [m["display_name"] for m in r["members"]] == ["Demo Manager", "Priya Shah", "Leo"] and r["message"] is None
    r = client.put("/api/teams/T006/members", json={"names": ["Leo"]}).json()
    assert [m["display_name"] for m in r["members"]] == ["Demo Manager", "Leo"]
    con = sqlite3.connect(app_db)
    assert con.execute("SELECT active FROM team_members WHERE display_name='Priya Shah'").fetchone() == (0,)
    # the log has the count only, never a name
    assert all("Priya" not in (p or "") for (p,) in con.execute("SELECT payload_json FROM ui_events"))
    assert client.get("/api/teams/T001/members").json()["members"][0]["display_name"] == "Demo Manager"  # per team


def test_an_empty_name_is_refused(app_db):
    r = client.put("/api/teams/T006/members", json={"names": ["Leo", "  "]}).json()
    assert r["message"] == "First, enter a name." and len(r["members"]) == 1


def test_one_manager_even_when_first_loads_race(app_db):
    from core import team_members
    from core.db import connect

    with connect() as a, connect() as b:  # two first page loads
        team_members.members(a, "T006")
        team_members.members(b, "T006")
    assert [m["display_name"] for m in client.get("/api/teams/T006/members").json()["members"]] == ["Demo Manager"]
