"""The strict flow (spec/tasks/07_STRICT_FLOW.md): a later step never works from an open earlier step, and Edit on a
finished step keeps every later step consistent with it."""

import json

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import active_cycle, run_action, stage

client = TestClient(app)
MEETING = {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"]}
ANSWERS = {"held_date": "2026-11-13", "answer_did_we_do_it": "Partially", "answer_did_it_help": "Yes"}


def _state():
    return client.get("/api/teams/T006/state").json()


def _meeting(con):
    """Stage 4: two commitments confirmed, the first one in progress. Returns their ids."""
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
    assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": [
        {"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21"},
        {"item_id": "Q07", "text": "Reply to every idea", "due_date": "2026-10-28"}]}).ok
    ids = [r[0] for r in con.execute("SELECT commitment_id FROM commitments ORDER BY commitment_id")]
    run_action(con, "T006", "update_progress", {"commitment_id": ids[0], "progress": "in_progress"})
    return ids


def _reviewed(con):
    """Stage 6: the review of those two commitments is confirmed."""
    ids = _meeting(con)
    assert run_action(con, "T006", "open_review", {}).ok
    statuses = {str(ids[0]): "in_progress", str(ids[1]): "not_started"}
    assert run_action(con, "T006", "confirm_review", {**ANSWERS, "statuses": statuses, "summary_text": "Summary."}).ok
    return ids


def test_each_step_waits_for_the_one_before(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "organize_notes", {"notes": "n"}).message == "First, create the conversation kit."
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        assert run_action(con, "T006", "open_review", {}).message == "First, organize the meeting notes."
    with connect() as con:
        ids = _meeting_after_kit(con)
        body = {**ANSWERS, "statuses": {str(ids[0]): "done"}}
        assert run_action(con, "T006", "confirm_review", body).message == "First, open the review."
        assert run_action(con, "T006", "open_review", {}).ok
        assert stage(active_cycle(con, "T006")) == 5
        assert run_action(con, "T006", "update_progress", {"commitment_id": ids[0], "progress": "done"}).message.startswith("The review is open")
    assert _state()["cycle"]["stage"] == 5


def _meeting_after_kit(con):
    run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
    assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": [
        {"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21"}]}).ok
    return [r[0] for r in con.execute("SELECT commitment_id FROM commitments")]


def test_editing_the_meeting_locks_later_steps_and_cancel_returns(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        assert run_action(con, "T006", "edit_meeting", {}).ok
        cycle = active_cycle(con, "T006")
        assert stage(cycle) == 3 and cycle["reopened_from"] == 6
        assert run_action(con, "T006", "open_review", {}).message.startswith("First, confirm the meeting record")
        # the steps that fed the record stay closed, and notes cannot replace the rows it came from
        assert "already recorded" in run_action(con, "T006", "organize_notes", {"notes": "new"}).message
        assert "already recorded" in run_action(con, "T006", "open_form", {"closes_at": "2026-10-20"}).message
    assert client.get("/api/teams/T006/review").json()["confirmed"] is False
    draft = client.get("/api/teams/T006/meeting").json()["draft"]
    assert [c["text"] for c in draft["commitments"]] == ["Keep a shared idea log", "Reply to every idea"]
    assert draft["first_review_date"] == "2026-11-13" and draft["focus_items"] == ["Q07"]
    with connect() as con:
        assert run_action(con, "T006", "cancel_edit", {}).ok
        cycle = active_cycle(con, "T006")
        assert stage(cycle) == 6 and cycle["reopened_from"] is None
        assert run_action(con, "T006", "cancel_edit", {}).message == "First, use Edit on a finished step."
    assert client.get("/api/teams/T006/review").json()["confirmed"] is True


def test_confirming_an_edit_reconciles_commitments_and_keeps_history(app_db, no_llm):
    with connect() as con:
        ids = _meeting(con)
        assert run_action(con, "T006", "edit_meeting", {}).ok
        rows = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC").fetchone()[0])["commitments"]
        body = {**MEETING, "commitments": [{**rows[0], "text": "Keep one shared idea log"},  # changed; the second is removed
                                           {"item_id": "Q07", "text": "A brand new action", "due_date": "2026-11-01"}]}
        assert run_action(con, "T006", "confirm_meeting", body).ok
        cycle = active_cycle(con, "T006")
        assert stage(cycle) == 4 and cycle["reopened_from"] is None
        rows = con.execute("SELECT * FROM commitments ORDER BY commitment_id").fetchall()
        assert [(r["text"], r["retired"], r["progress"]) for r in rows] == [
            ("Keep a shared idea log", 1, "in_progress"), ("Reply to every idea", 1, "not_started"),
            ("Keep one shared idea log", 0, "in_progress"), ("A brand new action", 0, "not_started")]
        assert rows[0]["commitment_id"] == ids[0]
        meetings = con.execute("SELECT version, replaced_by FROM records WHERE kind='meeting' ORDER BY version").fetchall()
        assert [m["version"] for m in meetings] == [1, 2] and meetings[0]["replaced_by"] and meetings[1]["replaced_by"] is None
        checks = con.execute("SELECT replaced_by FROM records WHERE kind='plan_check' ORDER BY version").fetchall()
        assert len(checks) == 2 and checks[0][0] and checks[1][0] is None
    track = client.get("/api/teams/T006/track").json()
    assert [c["text"] for c in track["commitments"]] == ["Keep one shared idea log", "A brand new action"]
    assert not any("Reply to every idea" in r["text"] for r in track["reminders"])


def test_an_unchanged_edit_keeps_the_rows(app_db, no_llm):
    with connect() as con:
        ids = _meeting(con)
        run_action(con, "T006", "edit_meeting", {})
        draft = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC").fetchone()[0])
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": draft["commitments"]}).ok
        assert [r[0] for r in con.execute("SELECT commitment_id FROM commitments WHERE retired=0 ORDER BY commitment_id")] == ids
        assert con.execute("SELECT COUNT(*) FROM commitments").fetchone()[0] == 2


def test_a_forged_commitment_id_is_a_new_row(app_db, no_llm):
    with connect() as con:
        ids = _meeting(con)
        run_action(con, "T006", "edit_meeting", {})
        rows = [{"commitment_id": 99999, "item_id": "Q07", "text": "New", "due_date": None}]
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": rows}).ok
        assert con.execute("SELECT progress FROM commitments WHERE retired=0").fetchall()[0][0] == "not_started"
        assert {r[0] for r in con.execute("SELECT commitment_id FROM commitments WHERE retired=1")} == set(ids)


def test_review_after_an_edit_uses_the_new_commitments_and_keeps_the_answers(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        run_action(con, "T006", "edit_meeting", {})
        rows = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC").fetchone()[0])["commitments"]
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": rows[:1]}).ok  # the second is removed
        assert run_action(con, "T006", "open_review", {}).ok
    review = client.get("/api/teams/T006/review").json()
    assert not review["confirmed"] and review["draft"]["answer_did_we_do_it"] == "Partially"
    assert review["draft"]["statuses"] == {str(ids[0]): "in_progress"}
    stale = _state()["stale"]  # statuses changed, so the summary written for the old ones is marked
    assert stale[0]["screen"] == 7 and "the review summary" in stale[0]["text"]
    with connect() as con:
        assert run_action(con, "T006", "confirm_review", {**ANSWERS, "statuses": {str(ids[0]): "done"}}).ok
        reviews = con.execute("SELECT version, replaced_by FROM records WHERE kind='review' ORDER BY version").fetchall()
        assert [r["version"] for r in reviews] == [1, 2] and reviews[0]["replaced_by"] and reviews[1]["replaced_by"] is None
        assert active_cycle(con, "T006")["reopened_from"] is None


def test_edit_tracking_flows_into_the_review(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        assert run_action(con, "T006", "edit_tracking", {}).ok
        assert stage(active_cycle(con, "T006")) == 4
        assert run_action(con, "T006", "confirm_review", {**ANSWERS, "statuses": {}}).message == "First, confirm a status for every commitment with the team."
        assert run_action(con, "T006", "update_progress", {"commitment_id": ids[1], "progress": "done"}).ok
        assert run_action(con, "T006", "open_review", {}).ok
    draft = client.get("/api/teams/T006/review").json()["draft"]
    assert draft["statuses"][str(ids[1])] == "done" and draft["answer_did_it_help"] == "Yes" and draft["summary_text"] == "Summary."


def test_edit_review_keeps_the_record_until_the_new_version_is_confirmed(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        assert run_action(con, "T006", "edit_review", {}).ok
        assert run_action(con, "T006", "keep_going", {}).message == "First, confirm the review."
        assert run_action(con, "T006", "cancel_edit", {}).ok
        assert stage(active_cycle(con, "T006")) == 6
        assert con.execute("SELECT status FROM commitments WHERE commitment_id=?", (ids[0],)).fetchone()[0] == "in_progress"
        assert run_action(con, "T006", "edit_review", {}).ok
        assert run_action(con, "T006", "confirm_review", {**ANSWERS, "answer_did_it_help": "No", "statuses": {str(i): "done" for i in ids}}).ok
        assert active_cycle(con, "T006")["reopened_from"] is None
        assert con.execute("SELECT DISTINCT status FROM commitments").fetchall()[0][0] == "done"
    assert client.get("/api/teams/T006/review").json()["draft"]["answer_did_it_help"] == "No"


def test_a_later_round_keeps_its_own_review(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        assert run_action(con, "T006", "keep_going", {}).ok
        assert run_action(con, "T006", "open_review", {}).ok
        assert run_action(con, "T006", "confirm_review", {**ANSWERS, "statuses": {str(i): "done" for i in ids}}).ok
        rows = con.execute("SELECT replaced_by FROM records WHERE kind='review'").fetchall()
        assert [r[0] for r in rows] == [None, None]  # round 2 does not replace round 1


def test_change_goal_keeps_a_confirmed_review_as_it_was(app_db, no_llm):
    with connect() as con:
        _reviewed(con)
        before = client.get("/api/teams/T006/review").json()["evidence"]["kpi"]
        assert run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": True}).ok
        assert stage(active_cycle(con, "T006")) == 6
    assert client.get("/api/teams/T006/review").json()["evidence"]["kpi"] == before


def test_change_goal_marks_the_kit_and_an_open_review(app_db, no_llm):
    with connect() as con:
        ids = _meeting(con)
        run_action(con, "T006", "open_review", {})
        run_action(con, "T006", "draft_review_summary", {**ANSWERS, "statuses": {str(i): "done" for i in ids}})
        assert run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": True}).ok
    assert [s["screen"] for s in _state()["stale"]] == [2, 7]
    assert client.get("/api/teams/T006/review").json()["evidence"]["kpi"]["label"] != "Turnover rate"


def test_a_new_kit_keeps_the_teams_questions_and_flags_what_it_overtook(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"})
        run_action(con, "T006", "add_sample_responses", {})
        question = json.loads(con.execute("SELECT questions_json FROM input_forms").fetchone()[0])[0]
        run_action(con, "T006", "add_form_questions", {"questions": [question]})
        run_action(con, "T006", "send_invite", {"meeting_date": "2026-10-21", "start_time": "10:00", "length_min": 30,
                                                "subject": "s", "body": "b"})
        assert _state()["stale"] == []
        opportunities = json.loads(active_cycle(con, "T006")["linked_items_json"])[1:]
        assert run_action(con, "T006", "generate_kit", {"opportunities": opportunities[1:], "minutes": 45}).ok
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY version DESC").fetchone()[0])
        assert kit["questions_from_team"] == [question]
    assert [s["screen"] for s in _state()["stale"]] == [3, 4]


def test_carryover_choice_after_the_kit_marks_the_kit(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        run_action(con, "T006", "new_focus", {})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        row = con.execute("SELECT carryover_id FROM carryovers WHERE commitment_id=?", (ids[0],)).fetchone()
        assert run_action(con, "T006", "carryover_choice", {"carryover_id": row[0], "choice": "bring"}).ok
    assert [s["screen"] for s in _state()["stale"]] == [2]


def test_track_gives_the_confirmed_focus_items(app_db, no_llm):
    """Step 5 shows a confirmed record read-only from the confirmed rows, focus items included."""
    with connect() as con:
        _meeting(con)
    assert client.get("/api/teams/T006/track").json()["focus_items"] == ["Q07"]


def test_a_commitment_keeps_its_name_and_done_when(app_db, no_llm):
    """User request 2026-11-22: the action name and "done when" are kept with the commitment, names replaced."""
    with connect() as con:
        con.execute("INSERT INTO team_members (team_id, display_name, is_manager, active) VALUES ('T006', 'Jordan Lee', 0, 1)")
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": [
            {"item_id": "Q07", "name": "Huddle idea log", "text": "Keep a shared idea log",
             "done_when": "Jordan Lee posts every idea's status", "due_date": "2026-10-21"}]}).ok
        row = con.execute("SELECT name, done_when FROM commitments WHERE retired=0").fetchone()
    assert (row["name"], row["done_when"]) == ("Huddle idea log", "Team member posts every idea's status")
