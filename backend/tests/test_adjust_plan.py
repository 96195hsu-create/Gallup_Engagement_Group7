"""SPEC 15.3 Adjust the plan and Reschedule review."""

import json

from core.db import connect
from core.state_machine import active_cycle, run_action, stage
from tests.test_strict_flow import ANSWERS, MEETING, _meeting, _reviewed


def test_adjust_the_plan_goes_back_to_the_kit_and_carries_the_commitments(app_db, no_llm):
    with connect() as con:
        ids = _reviewed(con)
        assert run_action(con, "T006", "adjust_plan", {}).ok
        cycle = active_cycle(con, "T006")
        assert stage(cycle) == 2 and cycle["review_round"] == 2
        decision = con.execute("SELECT json FROM records WHERE kind='decision'").fetchone()
        assert json.loads(decision["json"])["choice"] == "adjust_plan"
        # step 5 opens on the plan as it stands
        opened = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC").fetchone()["json"])
        assert [c["commitment_id"] for c in opened["commitments"]] == ids and opened["notes"] == ""
        # a second click does nothing more
        assert not run_action(con, "T006", "adjust_plan", {}).ok
        assert run_action(con, "T006", "fill_meeting_manually", {"notes": "We met again."}).ok
        draft = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY draft_id DESC").fetchone()["json"])
        assert [c["commitment_id"] for c in draft["commitments"]] == ids and draft["focus_items"] == ["Q07"]
        # one row unchanged, one changed, one new
        rows = draft["commitments"]
        rows[1] = {**rows[1], "text": "Reply to every idea within a week"}
        rows.append({"item_id": "Q07", "text": "Show one idea we used each month", "due_date": "2026-12-01"})
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "first_review_date": "2026-12-14", "commitments": rows}).ok
        live = con.execute("SELECT commitment_id, text, progress, status FROM commitments WHERE retired=0 ORDER BY commitment_id").fetchall()
        assert live[0]["commitment_id"] == ids[0] and live[0]["progress"] == "in_progress"
        assert live[1]["text"] == "Reply to every idea within a week" and live[1]["commitment_id"] not in ids
        assert live[2]["progress"] == "not_started" and len(live) == 3
        assert con.execute("SELECT retired FROM commitments WHERE commitment_id=?", (ids[1],)).fetchone()[0] == 1
        # the earlier round's review stays; the new round has its own
        assert stage(active_cycle(con, "T006")) == 4
        assert con.execute("SELECT COUNT(*) FROM records WHERE kind='review' AND replaced_by IS NULL").fetchone()[0] == 1


def test_adjust_the_plan_only_after_a_confirmed_review(app_db, no_llm):
    with connect() as con:
        _meeting(con)
        assert not run_action(con, "T006", "adjust_plan", {}).ok
        assert stage(active_cycle(con, "T006")) == 4


def test_reschedule_review_needs_a_later_date_and_moves_the_reminders(app_db, no_llm):
    with connect() as con:
        _meeting(con)
        blocked = run_action(con, "T006", "reschedule_review", {"date": "2026-10-14"})
        assert not blocked.ok and active_cycle(con, "T006")["next_review_date"] == "2026-11-13"
        assert run_action(con, "T006", "reschedule_review", {"date": "2026-11-20"}).ok
        assert active_cycle(con, "T006")["next_review_date"] == "2026-11-20"
        assert run_action(con, "T006", "open_review", {}).ok
        assert run_action(con, "T006", "reschedule_review", {"date": "2026-11-27"}).ok
