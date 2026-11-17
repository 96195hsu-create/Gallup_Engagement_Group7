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


def test_the_default_list_selects_every_question(app_db):
    """User request 2026-11-17: until the manager takes one out, every question the kit gives is asked in the meeting."""
    with connect() as con:
        cycle = _kit(con)
        rows = question_list.current(con, cycle)
    assert [(q["text"], q["source"], q["ask"]) for q in rows] == [
        ("Can we rotate the meeting lead?", "team", True),
        ("Did the huddle help?", "follow_up", True),
        ("AI question 1", "ai", True), ("AI question 2", "ai", True), ("AI question 3", "ai", True),
        ("AI question 4", "ai", True)]
    assert all(q["asked"] is False and q["note"] == "" for q in rows)


def test_the_manager_selects_orders_and_marks_asked_and_only_known_questions_are_kept(app_db):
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
    assert all(q["ask"] for q in rows[2:])  # not in the saved list yet (new to the manager): selected by default


def test_the_meeting_record_keeps_which_questions_were_asked(app_db):
    from api.views import history

    with connect() as con:
        cycle = _kit(con)
        # every question starts selected; the manager keeps two and takes the rest out
        rest = [{"text": q["text"], "ask": False} for q in question_list.current(con, cycle)
                if q["text"] not in ("AI question 1", "AI question 2")]
        run_action(con, "T006", "save_question_list", {"questions": [
            {"text": "AI question 1", "ask": True, "asked": True}, {"text": "AI question 2", "ask": True, "asked": False}, *rest]})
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


def test_a_kit_line_that_only_repeats_the_item_is_not_a_question():
    """User request 2026-11-17: "Q04 In the last seven days, ..." is the item itself, not a question to ask."""
    from core.question_list import candidates

    kit = {"questions_to_explore": [
        {"text": "Q04 In the last seven days, I have received recognition or praise for doing good work.", "item_id": "Q04"},
        {"text": "What kinds of recognition feel most meaningful?", "item_id": "Q04"},
    ]}
    assert [q["text"] for q in candidates(kit)] == ["What kinds of recognition feel most meaningful?"]


def test_a_question_taken_out_stays_out_and_a_new_kit_question_comes_in_selected(app_db):
    with connect() as con:
        cycle = _kit(con)
        rows = question_list.current(con, cycle)
        run_action(con, "T006", "save_question_list", {"questions": [
            {**q, "ask": q["text"] != "AI question 2"} for q in rows]})
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY rowid DESC LIMIT 1").fetchone()[0])
        kit["questions_to_explore"].append({"item_id": "Q07", "text": "AI question 5", "source": "project", "citation_ids": []})
        new_draft(con, cycle["cycle_id"], "kit", "model", json.dumps(kit), {})
        asks = {q["text"]: q["ask"] for q in question_list.current(con, active_cycle(con, "T006"))}
    assert asks["AI question 2"] is False and asks["AI question 5"] is True and asks["AI question 1"] is True
