"""The meeting's question list (user request 2026-11-16): the kit's questions, last time's follow-ups and the team's
chosen form questions in one list the manager ticks and orders; in the meeting each can be marked asked, with a note;
the meeting record keeps which were asked. No model call anywhere."""

import json

from core import question_list
from core.db import connect
from core.records import new_draft
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm


def _kit(con, extra=None):
    set_llm(FakeLLM({}))
    try:
        run_action(con, "T006", "set_goal", {"metric_id": "quality_score"})
        linked = json.loads(active_cycle(con, "T006")["linked_items_json"])
        assert run_action(con, "T006", "generate_kit", {"minutes": 30, "opportunities": linked[1:]}).ok
    finally:
        set_llm(None)
    cid = active_cycle(con, "T006")["cycle_id"]
    row = con.execute("SELECT json, based_on_json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1",
                      (cid,)).fetchone()
    kit = json.loads(row[0])
    kit.update({"questions_to_explore": [{"item_id": "Q07", "text": f"AI question {n}", "source": "project",
                                          "citation_ids": []} for n in range(1, 5)],
                "last_time": [{"item_id": "Q07", "follow_up": {"text": "Did the huddle help?"}}],
                "questions_from_team": ["Can we rotate the meeting lead?"], **(extra or {})})
    new_draft(con, cid, "kit", "manager_edit", json.dumps(kit), json.loads(row[1]))
    return active_cycle(con, "T006")


def test_the_default_list_ticks_three_ai_questions_the_follow_up_and_the_team_question(app_db):
    with connect() as con:
        cycle = _kit(con)
        rows = question_list.current(con, cycle)
    assert [(q["text"], q["source"], q["ask"]) for q in rows] == [
        ("Can we rotate the meeting lead?", "team", True),
        ("Did the huddle help?", "follow_up", True),
        ("AI question 1", "ai", True), ("AI question 2", "ai", True), ("AI question 3", "ai", True),
        ("AI question 4", "ai", False)]
    assert all(q["asked"] is False and q["note"] == "" for q in rows)


def test_the_manager_ticks_orders_and_marks_asked_and_only_known_questions_are_kept(app_db):
    with connect() as con:
        cycle = _kit(con)
        con.execute("INSERT INTO team_members (team_id, display_name, is_manager, active) VALUES ('T006', 'Jordan Lee', 0, 1)")
        name = "Jordan Lee"
        r = run_action(con, "T006", "save_question_list", {"questions": [
            {"text": "AI question 4", "ask": True, "asked": True, "note": f"{name} said yes"},
            {"text": "Can we rotate the meeting lead?", "ask": True},
            {"text": "Invented question", "ask": True}]})
        rows = question_list.current(con, active_cycle(con, "T006"))
        step = active_cycle(con, "T006")["step"]
    assert r.ok and step == cycle["step"]
    assert [(q["text"], q["ask"], q["asked"]) for q in rows][:2] == [("AI question 4", True, True),
                                                                     ("Can we rotate the meeting lead?", True, False)]
    assert rows[0]["note"] == "Team member said yes"  # names are replaced before anything is stored (AGENTS rule 20)
    assert "Invented question" not in [q["text"] for q in rows]
    assert {q["text"] for q in rows[2:]} == {"Did the huddle help?", "AI question 1", "AI question 2", "AI question 3"}
    assert not any(q["ask"] for q in rows[2:])  # not in the saved list: kept, unticked


def test_the_meeting_record_keeps_which_questions_were_asked(app_db):
    from api.views import history

    with connect() as con:
        _kit(con)
        run_action(con, "T006", "save_question_list", {"questions": [
            {"text": "AI question 1", "ask": True, "asked": True}, {"text": "AI question 2", "ask": True, "asked": False}]})
        run_action(con, "T006", "fill_meeting_manually", {"meeting_date": "2026-10-14"})
        d = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
        member = con.execute("SELECT member_id FROM team_members WHERE team_id='T006' LIMIT 1").fetchone()[0]
        r = run_action(con, "T006", "confirm_meeting", {
            "meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": d["focus_items"],
            "commitments": [{"item_id": d["focus_items"][0], "text": "Try it", "owner_member_id": member, "due_date": "2026-11-01"}]})
        h = history(con, "T006")
    assert r.ok, r.message
    meeting = next(c["meeting"] for c in h["cycles"] if c.get("meeting"))
    assert meeting["questions"] == [{"text": "AI question 1", "source": "ai", "asked": True},
                                    {"text": "AI question 2", "source": "ai", "asked": False}]
