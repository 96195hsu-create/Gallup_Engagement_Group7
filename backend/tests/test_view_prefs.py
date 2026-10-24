"""Task 03 A5 / SPEC 13 tests 13 and 15: the Favorite view lives in team_view_prefs, per team."""

import sqlite3

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_no_row_means_default_view(app_db):
    assert client.get("/api/teams/T006/view").json() == {"favorite": None}


def test_save_is_per_team_and_reset_goes_back_to_default(app_db):
    saved = client.put("/api/teams/T006/view", json={"items": ["Q07", "Q02", "Q07"], "charts": ["need_levels"]}).json()
    assert saved == {"favorite": {"items": ["Q07", "Q02"], "charts": ["need_levels"]}}
    assert client.get("/api/teams/T006/view").json() == saved
    assert client.get("/api/teams/T001/view").json() == {"favorite": None}  # test 15: never shown for another team
    assert client.delete("/api/teams/T006/view").json() == {"favorite": None}
    assert client.get("/api/teams/T006/view").json() == {"favorite": None}
    con = sqlite3.connect(app_db)
    assert con.execute("SELECT COUNT(*) FROM team_view_prefs").fetchone()[0] == 0  # Reset removes the row
    actions = [r[0] for r in con.execute("SELECT action FROM ui_events WHERE screen='survey_overview'")]
    assert actions == ["save_favorite", "reset_to_default"]


def test_unknown_items_or_charts_are_refused(app_db):
    assert client.put("/api/teams/T006/view", json={"items": ["Q13"]}).status_code == 400
    assert client.put("/api/teams/T006/view", json={"items": ["Q02"], "charts": ["pie"]}).status_code == 400
    assert client.get("/api/teams/T006/view").json() == {"favorite": None}


def test_reading_the_view_changes_nothing(app_db):
    client.get("/api/teams/T006/view")
    assert sqlite3.connect(app_db).execute("SELECT COUNT(*) FROM team_view_prefs").fetchone()[0] == 0


def test_chart_style_is_saved_with_the_items(app_db):
    body = {"items": ["Q02", "Q07"], "charts": ["items_line", "need_levels_line"]}
    assert client.put("/api/teams/T006/view", json=body).json() == {"favorite": body}


def test_line_chart_holds_at_most_line_max_items(app_db):
    limit = client.get("/api/messages").json()["line_max_items"]
    assert limit == 5
    six = ["Q01", "Q02", "Q03", "Q04", "Q05", "Q06"]
    assert client.put("/api/teams/T006/view", json={"items": six, "charts": ["items_line"]}).status_code == 400
    assert client.put("/api/teams/T006/view", json={"items": six, "charts": ["items_heatmap"]}).status_code == 200


def test_only_one_style_for_the_items(app_db):
    body = {"items": ["Q02"], "charts": ["items_line", "items_heatmap"]}
    assert client.put("/api/teams/T006/view", json=body).status_code == 400


def test_a_view_shows_at_most_max_charts(app_db):
    assert client.get("/api/messages").json()["max_charts"] == 3
    three = ["selected_items", "need_levels", "cross_period_trends"]
    assert client.put("/api/teams/T006/view", json={"items": ["Q02"], "charts": three}).status_code == 200
    four = three + ["change_by_item"]
    assert client.put("/api/teams/T006/view", json={"items": ["Q02"], "charts": four}).status_code == 400


def test_saved_on_is_the_business_date(app_db):
    client.put("/api/teams/T006/view", json={"items": ["Q02"], "charts": []})
    row = sqlite3.connect(app_db).execute("SELECT saved_on FROM team_view_prefs WHERE team_id='T006'").fetchone()
    assert row == ("2026-10-14",)  # DEMO_TODAY
