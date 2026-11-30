"""The team check at the review (judges' feedback, 2026-11-16): the team's own anonymous say on each commitment."""

import json

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import active_cycle, run_action

client = TestClient(app)


def _at_review(con):
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "The team agreed to hold a weekly check-in.",
                                               "meeting_date": "2026-10-14"})
    run_action(con, "T006", "confirm_meeting", {
        "meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"],
        "commitments": [{"item_id": "Q07", "text": "Hold a weekly check-in", "due_date": "2026-10-21"},
                        {"item_id": "Q07", "text": "Share one idea a week", "due_date": "2026-10-28"}]})
    run_action(con, "T006", "open_review", {})
    return [str(r[0]) for r in con.execute("SELECT commitment_id FROM commitments WHERE cycle_id=? AND retired=0 "
                                           "ORDER BY commitment_id", (active_cycle(con, "T006")["cycle_id"],))]


def test_counts_show_only_from_four_answers_and_keep_no_identity(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        assert client.get("/api/teams/T006/check").json()["open"] is False  # not opened yet
        assert run_action(con, "T006", "open_team_check", {}).ok
    page = client.get("/api/teams/T006/check").json()
    assert page["open"] and [c["text"] for c in page["commitments"]] == ["Hold a weekly check-in", "Share one idea a week"]
    for status in ("done", "done", "done"):
        assert client.post("/api/teams/T006/check", json={"statuses": {ids[0]: status, ids[1]: "not_started"}}).json()["ok"]
    from api.views import review
    with connect() as con:
        view = review(con, "T006")["team_check"]
    assert view["response_count"] == 3 and not view["shown"] and view["votes"] == {}  # under 4: nothing shown
    client.post("/api/teams/T006/check", json={"statuses": {ids[0]: "in_progress", ids[1]: "not_started"}})
    with connect() as con:
        view = review(con, "T006")["team_check"]
        row = con.execute("SELECT * FROM team_checks").fetchone()
    assert view["shown"] and view["majority"] == {ids[0]: "done", ids[1]: "not_started"}
    assert set(dict(row)) == {"check_id", "cycle_id", "review_round", "opened_on", "response_count", "votes_json", "answers_json"}
    assert json.loads(row["votes_json"])[ids[0]] == {"done": 3, "in_progress": 1}  # counts only


def test_a_partial_or_invalid_answer_is_refused_and_the_check_closes_with_the_review(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    assert not client.post("/api/teams/T006/check", json={"statuses": {ids[0]: "done"}}).json()["ok"]
    assert not client.post("/api/teams/T006/check", json={"statuses": {ids[0]: "great", ids[1]: "done"}}).json()["ok"]
    with connect() as con:
        assert run_action(con, "T006", "confirm_review", {
            "answer_did_we_do_it": "Yes", "answer_did_it_help": "Partly",
            "statuses": {ids[0]: "done", ids[1]: "in_progress"}}).ok
    assert client.post("/api/teams/T006/check", json={"statuses": {ids[0]: "done", ids[1]: "done"}}).json() == {
        "ok": False, "message": "This check is closed."}


def test_the_two_review_questions_are_answered_anonymously_too(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    statuses = {ids[0]: "done", ids[1]: "in_progress"}
    for did, helped in (("Yes", "Partially"), ("Yes", "No"), ("Partially", "Partially"), ("Yes", "Yes")):
        assert client.post("/api/teams/T006/check", json={"statuses": statuses, "answers": {"did_we_do_it": did, "did_it_help": helped}}).json()["ok"]
    assert not client.post("/api/teams/T006/check", json={"statuses": statuses, "answers": {"did_we_do_it": "Maybe"}}).json()["ok"]
    from api.views import review
    with connect() as con:
        view = review(con, "T006")["team_check"]
    assert view["answers"]["did_we_do_it"] == {"Yes": 3, "Partially": 1}
    assert view["answer_majority"] == {"did_we_do_it": "Yes", "did_it_help": "Partially"}


def test_sample_answers_are_for_the_demo_and_need_an_open_check(app_db, no_llm):
    with connect() as con:
        _at_review(con)
        assert not run_action(con, "T006", "add_sample_check_answers", {}).ok
        run_action(con, "T006", "open_team_check", {})
        assert run_action(con, "T006", "add_sample_check_answers", {}).ok
        from api.views import review
        assert review(con, "T006")["team_check"]["response_count"] == 5


def test_the_goal_shows_its_year_direction_and_yearly_history(app_db, no_llm):
    with connect() as con:
        _at_review(con)
    kpi = client.get("/api/teams/T006/review").json()["evidence"]["kpi"]
    assert kpi["better"] == "lower" and kpi["year"] == kpi["history"][-1]["year"]
    assert kpi["before"] == kpi["history"][-1]["value"]  # the baseline is the latest year known
    assert [h["year"] for h in kpi["history"]] == sorted(h["year"] for h in kpi["history"])
