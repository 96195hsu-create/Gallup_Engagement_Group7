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


def _answer(did, helped):
    return client.post("/api/teams/T006/check", json={"answers": {"did_we_do_it": did, "did_it_help": helped}}).json()


def _close():
    return client.post("/api/teams/T006/actions/close_team_check", json={}).json()


def _view():
    return client.get("/api/teams/T006/review").json()["team_check"]


def test_the_mean_shows_from_four_answers_while_open_and_keeps_no_identity(app_db, no_llm):
    with connect() as con:
        _at_review(con)
        assert client.get("/api/teams/T006/check").json()["open"] is False  # not opened yet
        assert run_action(con, "T006", "open_team_check", {}).ok
    page = client.get("/api/teams/T006/check").json()
    assert page["open"] and [c["text"] for c in page["commitments"]] == ["Hold a weekly check-in", "Share one idea a week"]
    for did, helped in ((5, 4), (4, 3), (4, 5)):
        assert _answer(did, helped)["ok"]
    assert _view()["response_count"] == 3 and not _view()["shown"] and _view()["scores"] == {}  # below 4: only how many
    assert _answer("4", "3")["ok"]
    view = _view()  # owner 2026-12-09: from 4 answers the mean shows while the survey is still open
    assert view["open"] and view["shown"]
    assert _close()["ok"] and _answer(1, 1) == {"ok": False, "message": "This check is closed."}
    assert _view()["scores"] == view["scores"]  # closing stops answers and changes nothing shown
    view = _view()
    # 17 / 4 = 4.25 and 15 / 4 = 3.75; no distribution, no statuses
    assert view["shown"] and view["scores"] == {"did_we_do_it": {"mean": "4.25", "n": 4}, "did_it_help": {"mean": "3.75", "n": 4}}
    assert set(view) == {"opened_on", "open", "closed_on", "response_count", "min_n", "shown", "scores"}
    with connect() as con:
        row = con.execute("SELECT * FROM team_checks").fetchone()
    assert set(dict(row)) == {"check_id", "cycle_id", "review_round", "opened_on", "response_count", "votes_json", "answers_json", "closed_on"}
    assert json.loads(row["answers_json"])["did_we_do_it"] == {"5": 1, "4": 3} and json.loads(row["votes_json"]) == {}


def test_the_mean_is_rounded_half_up(app_db, no_llm):
    with connect() as con:
        _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    for did in (5, 5, 5, 4, 4, 4, 4, 4):  # 35 / 8 = 4.375
        _answer(did, 1)
    _close()
    assert _view()["scores"]["did_we_do_it"]["mean"] == "4.38" and _view()["scores"]["did_it_help"]["mean"] == "1.00"


def test_only_one_to_five_for_both_questions_and_closed_with_the_review(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    for did, helped in ((0, 3), (6, 3), ("Yes", 3), (4.5, 3), (None, 3), ("", 3)):
        r = client.post("/api/teams/T006/check", json={"answers": {"did_we_do_it": did, "did_it_help": helped}})
        assert r.status_code == 422 or not r.json()["ok"], (did, helped)
    assert not client.post("/api/teams/T006/check", json={"answers": {"did_we_do_it": 4}}).json()["ok"]
    assert not client.post("/api/teams/T006/check", json={}).json()["ok"]
    assert _view()["response_count"] == 0  # nobody answered: the open survey does not stand in the way
    with connect() as con:
        assert run_action(con, "T006", "confirm_review", {"answer_did_we_do_it": "4 of 5", "answer_did_it_help": "3 of 5",
                                                          "statuses": {ids[0]: "done", ids[1]: "in_progress"}}).ok
    assert _answer(4, 4) == {"ok": False, "message": "This check is closed."}


def _recorded():
    return next(c for c in client.get("/api/teams/T006/history").json()["cycles"] if c["status"] == "active")["review"]


def test_the_review_records_the_surveys_mean_not_what_was_typed(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    for a in (5, 5, 4, 4):
        _answer(a, 2)
    _close()
    with connect() as con:
        assert run_action(con, "T006", "confirm_review", {"answer_did_we_do_it": "1 of 5. We met every week", "answer_did_it_help": "",
                                                          "statuses": {i: "done" for i in ids}}).ok
        record = json.loads(con.execute("SELECT json FROM records WHERE kind='review'").fetchone()[0])
    assert (_recorded()["answer_did_we_do_it"], _recorded()["answer_did_it_help"]) == ("4.50 of 5. We met every week", "2.00 of 5")
    assert record["answer_sources"]["did_we_do_it"] == {"source": "survey", "n": 4}


def test_with_too_few_answers_the_meetings_answer_is_recorded_and_needed(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    _answer(5, 5)
    _close()
    assert not _view()["shown"] and _view()["scores"] == {}  # closed with one answer: still nothing shown
    body = {"answer_did_we_do_it": "3 of 5", "answer_did_it_help": "", "statuses": {i: "done" for i in ids}}
    with connect() as con:
        assert not run_action(con, "T006", "confirm_review", body).ok  # one answer is missing
        assert run_action(con, "T006", "confirm_review", {**body, "answer_did_it_help": "4 of 5"}).ok
    assert _recorded()["answer_did_we_do_it"] == "3 of 5"


def test_counts_from_before_the_change_are_never_read_as_scores(app_db, no_llm):
    with connect() as con:
        _at_review(con)
        run_action(con, "T006", "open_team_check", {})
        con.execute("UPDATE team_checks SET response_count=5, closed_on='2026-10-14', answers_json=?", (json.dumps({q: {"Yes": 4, "No": 1} for q in ("did_we_do_it", "did_it_help")}),))
        con.commit()
    assert _view()["scores"] == {} and not _view()["shown"]


def test_confirming_with_the_survey_open_records_the_mean_shown_and_ends_it(app_db, no_llm):
    with connect() as con:
        ids = _at_review(con)
        assert not run_action(con, "T006", "close_team_check", {}).ok  # none is open
        run_action(con, "T006", "open_team_check", {})
    for _ in range(4):
        _answer(5, 4)
    body = {"answer_did_we_do_it": "3 of 5", "answer_did_it_help": "3 of 5", "statuses": {i: "done" for i in ids}}
    with connect() as con:
        assert run_action(con, "T006", "confirm_review", body).ok  # no need to close first (owner, 2026-12-09)
    assert _recorded()["answer_did_we_do_it"] == "5.00 of 5" and _recorded()["answer_did_it_help"] == "4.00 of 5"
    with connect() as con:
        assert run_action(con, "T006", "edit_review", {}).ok
    assert client.get("/api/teams/T006/check").json()["open"] is False and not _answer(1, 1)["ok"]


def test_a_closed_survey_stays_closed(app_db, no_llm):
    with connect() as con:
        _at_review(con)
        run_action(con, "T006", "open_team_check", {})
    _answer(5, 5)
    assert _close()["ok"] and not _close()["ok"]
    with connect() as con:
        run_action(con, "T006", "open_team_check", {})  # opening again changes nothing
    assert client.get("/api/teams/T006/check").json()["open"] is False and not _answer(1, 1)["ok"]


def test_no_score_reaches_a_model(app_db, no_llm):
    from core.team_check import without_scores
    from tools.history import read_decision_history

    assert without_scores("4.25 of 5. We met") == "(the team's score is on record). We met" and without_scores("Yes") == "Yes"
    with connect() as con:
        ids = _at_review(con)
        run_action(con, "T006", "confirm_review", {"answer_did_we_do_it": "4 of 5. We met", "answer_did_it_help": "2 of 5", "statuses": {i: "done" for i in ids}})
        text = str(read_decision_history(con, "T006"))
    assert "of 5" not in text and "We met" in text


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
