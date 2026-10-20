"""Task 03 A5 / SPEC 13 tests 13 and 15: the Favourite view lives in team_view_prefs, per team."""

import sqlite3

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_no_row_means_default_view(app_db):
    assert client.get("/api/teams/T006/view").json() == {"favourite": None}


def test_save_is_per_team_and_reset_goes_back_to_default(app_db):
    saved = client.put("/api/teams/T006/view", json={"items": ["Q07", "Q02", "Q07"], "charts": ["need_levels"]}).json()
    assert saved == {"favourite": {"items": ["Q07", "Q02"], "charts": ["need_levels"]}}
    assert client.get("/api/teams/T006/view").json() == saved
    assert client.get("/api/teams/T001/view").json() == {"favourite": None}  # test 15: never shown for another team
    assert client.delete("/api/teams/T006/view").json() == {"favourite": None}
    assert client.get("/api/teams/T006/view").json() == {"favourite": None}
    actions = [r[0] for r in sqlite3.connect(app_db).execute("SELECT action FROM ui_events WHERE screen='survey_overview'")]
    assert actions == ["save_favourite", "reset_to_default"]


def test_unknown_items_or_charts_are_refused(app_db):
    assert client.put("/api/teams/T006/view", json={"items": ["Q13"]}).status_code == 400
    assert client.put("/api/teams/T006/view", json={"items": ["Q02"], "charts": ["pie"]}).status_code == 400
    assert client.get("/api/teams/T006/view").json() == {"favourite": None}


def test_reading_the_view_changes_nothing(app_db):
    client.get("/api/teams/T006/view")
    assert sqlite3.connect(app_db).execute("SELECT COUNT(*) FROM team_view_prefs").fetchone()[0] == 0
