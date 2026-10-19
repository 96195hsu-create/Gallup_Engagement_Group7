"""SPEC 13 test 8 (Demo 0 actions): allowed and disallowed steps with the messages of 5.3.1 / 5.3.8."""

import sqlite3

import pytest

from core.db import connect
from core.state_machine import ACTIONS, NotBuilt, active_cycle, gate, run_action


def _at_step(team: str, step: int) -> None:
    with connect() as con:
        cycle = active_cycle(con, team)
        con.execute("UPDATE cycles SET step=? WHERE cycle_id=?", (step, cycle["cycle_id"]))


# (action, a step after its allowed steps, the NOT_NOW reason)
NOT_NOW = [
    ("set_goal", 1, "The goal is already set. Use Change goal to change it."),
    ("organize_notes", 4, "The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan."),
    ("save_meeting_draft", 4, "The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan."),
    ("confirm_meeting", 5, "The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan."),
    ("save_review_draft", 5, "This review is already confirmed. Choose what to do next on the Review screen."),
    ("draft_review_summary", 5, "This review is already confirmed. Choose what to do next on the Review screen."),
    ("confirm_review", 5, "This review is already confirmed. Choose what to do next on the Review screen."),
]


@pytest.mark.parametrize("action,step,reason", NOT_NOW)
def test_after_allowed_steps_is_not_now(app_db, no_llm, action, step, reason):
    _at_step("T006", step)
    with connect() as con:
        r = run_action(con, "T006", action, {})
    assert not r.ok and r.message == reason


# Before the allowed steps, with requirements met -> the step map (5.3.1)
@pytest.mark.parametrize("action,step,body,expected", [
    ("save_kit_edits", 1, {}, None),  # requirement "kit draft exists" comes first
    ("keep_going", 0, {}, "First, set a Business Goal."),
    ("new_focus", 2, {}, "First, organize the meeting notes."),
    ("save_review_draft", 3, {}, "First, confirm the meeting record."),
    ("keep_going", 4, {}, "First, confirm the review."),
])
def test_before_allowed_steps(app_db, no_llm, action, step, body, expected):
    _at_step("T006", step)
    with connect() as con:
        r = run_action(con, "T006", action, body)
    if expected:
        assert r.message == expected
    else:
        assert r.message == "First, generate a conversation kit." and r.go_to_screen == 2


def test_requirement_comes_before_step_map(app_db, no_llm):
    # confirm_review at step 0 with no answers: first unmet requirement wins (5.3.8 order)
    with connect() as con:
        r = run_action(con, "T006", "confirm_review", {})
    assert r.message == "First, record both of the team's answers." and r.go_to_screen == 4


def test_review_needs_both_team_ratings(app_db, no_llm):
    # ui_reference P: after both answers, both Good / Fair / Poor ratings are required, in that order
    answers = {"answer_did_we_do_it": "Mostly.", "answer_did_it_help": "Somewhat."}
    with connect() as con:
        for ratings in ({}, {"rating_did_we_do_it": "good"}, {"rating_did_we_do_it": "good", "rating_did_it_help": "great"}):
            r = run_action(con, "T006", "confirm_review", {**answers, **ratings})
            assert r.message == "First, choose the team's rating for both questions." and r.go_to_screen == 4
        r = run_action(con, "T006", "confirm_review", {**answers, "rating_did_we_do_it": "good", "rating_did_it_help": "poor"})
    assert r.message != "First, choose the team's rating for both questions."


def test_ranking_requirement_strings(app_db, no_llm):
    with connect() as con:
        assert run_action(con, "T006", "generate_kit", {"focus_items": ["Q02"]}).message == "First, set a Business Goal."
        run_action(con, "T020", "set_goal", {"metric_id": "quality_score"})  # 3 respondents: no ranking
        r = run_action(con, "T020", "generate_kit", {"focus_items": ["Q02"]})
    assert r.message == "First, results are hidden for this team because fewer than 5 people responded."


def test_focus_items_and_notes_requirements(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "generate_kit", {"focus_items": []}).message == "First, select one to three focus items."
        assert run_action(con, "T006", "generate_kit", {"focus_items": ["Q01", "Q02", "Q03", "Q04"]}).message \
            == "First, select one to three focus items."
        assert run_action(con, "T006", "organize_notes", {"notes": "  "}).message == "First, paste the meeting notes."
        with pytest.raises(NotBuilt):  # all checks pass; the body is built in P3/P5
            run_action(con, "T006", "generate_kit", {"focus_items": ["Q02"]})


def test_blocked_actions_write_nothing(app_db, no_llm):
    con = sqlite3.connect(app_db)
    before = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("goals", "rankings", "drafts", "records")]
    with connect() as c:
        run_action(c, "T006", "set_goal", {"metric_id": "nope"})
        run_action(c, "T006", "confirm_meeting", {})
    after = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("goals", "rankings", "drafts", "records")]
    assert before == after


def test_every_spec_action_is_registered():
    assert set(ACTIONS) == {"set_goal", "use_new_survey", "change_goal", "generate_kit", "save_kit_edits",
                            "organize_notes", "save_meeting_draft", "confirm_meeting", "reschedule_review",
                            "save_review_draft", "draft_review_summary", "confirm_review", "keep_going",
                            "adjust_plan", "new_focus"}
    assert gate("set_goal", 0, None) is None


def test_first_review_date_defaults_to_meeting_plus_30_days(app_db, no_llm):
    _at_step("T006", 3)
    body = {"meeting_date": "2026-10-14", "commitments": [{"text": "x", "owner_name": "Priya", "due_date": "2026-11-01"}]}
    with connect() as con, pytest.raises(NotBuilt):  # every requirement met, incl. the defaulted review date
        run_action(con, "T006", "confirm_meeting", body)
    with connect() as con:
        assert run_action(con, "T006", "confirm_meeting", {"commitments": body["commitments"]}).message \
            == "First, set the first review date."
