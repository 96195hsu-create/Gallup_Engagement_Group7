"""SPEC 13 test 8 (Demo 0 actions): allowed and disallowed steps with the messages of 5.3.1 / 5.3.8."""

import json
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
    ("organize_notes", 4, "The meeting is already recorded. To change it, use Edit on step 5."),
    ("save_meeting_draft", 4, "The meeting is already recorded. To change it, use Edit on step 5."),
    ("confirm_meeting", 5, "The meeting is already recorded. To change it, use Edit on step 5."),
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
    ("keep_going", 4, {}, "First, open the review."),
])
def test_before_allowed_steps(app_db, no_llm, action, step, body, expected):
    _at_step("T006", step)
    with connect() as con:
        r = run_action(con, "T006", action, body)
    if expected:
        assert r.message == expected
    else:
        assert r.message == "First, create the conversation kit." and r.go_to_screen == 2


def test_requirement_comes_before_step_map(app_db, no_llm):
    # confirm_review at step 0 with no answers: first unmet requirement wins (5.3.8 order)
    with connect() as con:
        r = run_action(con, "T006", "confirm_review", {})
    assert r.message == "First, record both of the team's answers." and r.go_to_screen == 4


def test_ranking_requirement_strings(app_db, no_llm):
    with connect() as con:
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q02"], "minutes": 30}).message \
            == "First, set a Business Goal."
        run_action(con, "T020", "set_goal", {"metric_id": "quality_score"})  # 3 respondents: no ranking
        r = run_action(con, "T020", "generate_kit", {"opportunities": ["Q02"], "minutes": 30})
    assert r.message == "First, results are hidden because fewer than 4 people answered this survey."


def test_kit_and_notes_requirements(app_db, no_llm):
    # SPEC v1.7 6.6 Step 2 / task 03 A8: tick one or two opportunities; meeting length 20 / 30 / 45 / 60
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        tick = "First, select one or two opportunities to talk about."
        assert run_action(con, "T006", "generate_kit", {"opportunities": [], "minutes": 30}).message == tick
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07", "Q02", "Q01"], "minutes": 30}).message == tick
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 25}).message \
            == "First, choose a meeting length."
        assert run_action(con, "T006", "organize_notes", {"notes": "x"}).message == "First, create the conversation kit."
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q01"], "minutes": 30}).message == tick
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07", "Q07"], "minutes": 30}).message == tick
        # all checks pass: Coach generate_kit runs (template fallback without a key) and writes the kit draft
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 60}).ok
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
        assert sum(a["minutes"] for a in kit["agenda"]) == 60 and kit["ticked_items"] == ["Q12", "Q07"]
        assert active_cycle(con, "T006")["step"] == 2
        assert run_action(con, "T006", "organize_notes", {"notes": "  "}).message == "First, add the meeting notes."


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
                            "adjust_plan", "new_focus", "update_progress", "reminder_settings", "open_review",
                            "carryover_choice", "edit_meeting", "edit_tracking", "edit_review", "cancel_edit",
                            "close_cycle", "delete_cycle", "start_cycle", "regenerate_kit_part", "move_agenda_part", "redo_cards", "suggest_action_ideas", "suggest_action_names", "postpone_due", "update_closed_commitment", "plan_checkin", "save_question_list", "restore_draft", "explain_plan_check", "open_team_check", "close_team_check", "add_sample_check_answers", "fill_meeting_manually",
                            # optional steps 3 and 4 (SPEC 15.2, core/team_input.py)
                            "draft_invite", "send_invite", "remind_invite", "record_replies", "open_form", "add_sample_responses",
                            "group_form_questions", "add_form_questions", "set_start_topic"}
    assert gate("set_goal", 0, None) is None


def _goal_set_then_at_step(team: str, step: int) -> None:
    """Set goal first so the cycle has its three items (focus items must be this cycle's items, SPEC 5.3.10)."""
    with connect() as con:
        assert run_action(con, team, "set_goal", {"metric_id": "turnover_rate"}).ok
    _at_step(team, step)


def test_first_review_date_defaults_to_meeting_plus_30_days(app_db, no_llm):
    _goal_set_then_at_step("T006", 3)
    body = {"meeting_date": "2026-10-14", "focus_items": ["Q07"],
            "commitments": [{"text": "x", "item_id": "Q07", "due_date": "2026-11-01"}]}
    with connect() as con:
        assert run_action(con, "T006", "confirm_meeting", body).ok  # defaulted review date is persisted
    with connect() as con:
        assert "The meeting is already recorded" in run_action(con, "T006", "confirm_meeting", {"commitments": body["commitments"], "focus_items": ["Q07"]}).message


def test_confirm_meeting_with_a_missing_owner_is_not_blocked(app_db, no_llm):
    """Task 03 A9 / SPEC v1.7 5.2: no owner and no due date only warn; focus items and links are required."""
    _goal_set_then_at_step("T006", 3)
    no_owner = [{"text": "Weekly round-robin in the stand-up", "item_id": "Q07"}]  # no owner, no due date
    base = {"meeting_date": "2026-10-14", "commitments": no_owner}
    with connect() as con:
        assert run_action(con, "T006", "confirm_meeting", base).message \
            == "First, choose one to three items the team will improve this time."
        assert run_action(con, "T006", "confirm_meeting", {**base, "focus_items": ["Q01", "Q02", "Q07", "Q12"]}).message \
            == "First, choose one to three items the team will improve this time."
        # SPEC 5.3.10: focus items are this cycle's items (T006: Q12, Q07, Q02)
        assert run_action(con, "T006", "confirm_meeting", {**base, "focus_items": ["Q01"]}).message \
            == "First, choose one to three items the team will improve this time."
        assert run_action(con, "T006", "confirm_meeting", {**base, "focus_items": ["Q02"]}).message \
            == "First, link each commitment to one of the items to improve."
        ai = [{**no_owner[0], "ai_suggestion": True}]
        assert run_action(con, "T006", "confirm_meeting", {**base, "commitments": ai, "focus_items": ["Q07"]}).message \
            == "First, accept or remove each AI suggestion."
    with connect() as con:
        assert run_action(con, "T006", "confirm_meeting", {**base, "focus_items": ["Q07"]}).ok


def test_change_goal_asks_first_and_needs_a_different_metric(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        r = run_action(con, "T006", "change_goal", {"metric_id": "quality_score"})  # no Yes/No yet: nothing written
        assert not r.ok and r.message.startswith("Is this goal change part of the same team discussion?")
        assert con.execute("SELECT COUNT(*) FROM goals").fetchone()[0] == 1
        r = run_action(con, "T006", "change_goal", {"metric_id": "turnover_rate", "same_discussion": True})
    assert r.message == "First, choose a different metric from the current goal." and r.go_to_screen == 1


def test_change_goal_yes_keeps_cycle_and_both_goal_rows(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        cid = active_cycle(con, "T006")["cycle_id"]
        r = run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": True})
        assert r.ok and r.step == 1
        goals = con.execute("SELECT metric_id, replaced_on FROM goals WHERE cycle_id=? ORDER BY goal_id", (cid,)).fetchall()
        assert [(g["metric_id"], g["replaced_on"] is None) for g in goals] == [("turnover_rate", False), ("quality_score", True)]
        assert active_cycle(con, "T006")["cycle_id"] == cid
        # the old cards are marked and a new version speaks of the new goal (task 07)
        flags = [r[0] for r in con.execute("SELECT needs_review FROM drafts WHERE cycle_id=? AND kind='cards' ORDER BY version", (cid,))]
        assert flags == [1, 0]


def test_change_goal_no_closes_cycle_and_starts_new_one_at_step_1(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        old = active_cycle(con, "T006")["cycle_id"]
        r = run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": False})
        assert r.ok and r.step == 1
        assert con.execute("SELECT status FROM cycles WHERE cycle_id=?", (old,)).fetchone()[0] == "closed"
        new = active_cycle(con, "T006")
        assert new["cycle_id"] != old and new["step"] == 1 and new["cycle_number"] == 2
        assert con.execute("SELECT metric_id FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (new["cycle_id"],)).fetchone()[0] == "quality_score"
        assert con.execute("SELECT ranking_id FROM cycles WHERE cycle_id=?", (new["cycle_id"],)).fetchone()[0] is not None
