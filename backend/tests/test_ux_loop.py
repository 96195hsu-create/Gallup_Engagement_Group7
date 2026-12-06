"""Low-effort loop (user request 2026-11-16): code prepares a sensible default at each step and the manager confirms
once. A suggestion never writes a record and never changes the step by itself (AGENTS rules 5 and 6)."""

from core.db import connect
from core.messages import msg
from core.state_machine import active_cycle, run_action, suggested_goal


def test_the_suggested_goal_is_the_kpi_that_got_relatively_worse_the_most(app_db):
    with connect() as con:
        t006, t021 = suggested_goal(con, "T006"), suggested_goal(con, "T021")
        step = active_cycle(con, "T006")["step"]
    # T006 2025 -> 2026: customer experience 74.2 -> 71.8 is the largest relative fall (quality and productivity fell less)
    assert t006 == {"metric_id": "customer_experience_score", "reason": msg("GOAL_SUGGESTED", change="−2.4")}
    # T021: absenteeism 2.94% -> 4.20% (lower is better), the largest relative worsening
    assert t021 == {"metric_id": "absenteeism_rate", "reason": msg("GOAL_SUGGESTED", change="+1.3 pts")}
    assert step == 0  # suggesting sets nothing


def test_with_no_kpi_worse_the_first_one_with_data_is_suggested(app_db):
    with connect() as con:
        con.execute("UPDATE kpi_values SET value=(SELECT v.value FROM kpi_values v WHERE v.team_id=kpi_values.team_id "
                    "AND v.metric_id=kpi_values.metric_id AND v.year=2025) WHERE team_id='T021' AND year=2026")
        s = suggested_goal(con, "T021")
    assert s == {"metric_id": "turnover_rate", "reason": msg("GOAL_SUGGESTED_FIRST")}  # config.KPIS order


def test_the_goal_list_shows_each_change_and_tags_the_suggested_one(app_db):
    """User request 2026-12-06: the goal dropdown helps the choice, on first choice and on Change goal alike."""
    from api.views import state

    with connect() as con:
        before = {m["metric_id"]: m for m in state(con, "T006")["metrics"]}
        assert run_action(con, "T006", "set_goal", {"metric_id": "quality_score"}).ok
        after = {m["metric_id"]: m for m in state(con, "T006")["metrics"]}
    cx = before["customer_experience_score"]
    assert (cx["change"], cx["verdict"], cx["suggested"]) == ("−2.4", "worse", True)
    assert [k for k, m in before.items() if m["suggested"]] == ["customer_experience_score"]
    # a metric with no data has no change and is never suggested
    assert all(m["change"] is None and not m["suggested"] for m in before.values() if not m["available"])
    assert after == before  # still shown once a goal is set, so Change goal gets the same help


def _kit_ready(con, team="T006"):
    from llm.client import FakeLLM, set_llm

    set_llm(FakeLLM({}))  # every mode falls back: no model
    try:
        run_action(con, team, "set_goal", {"metric_id": "quality_score"})
        linked = __import__("json").loads(active_cycle(con, team)["linked_items_json"])
        assert run_action(con, team, "generate_kit", {"minutes": 30, "opportunities": linked[1:]}).ok
    finally:
        set_llm(None)
    return linked


def _draft(con, team="T006"):
    import json
    from api.views import meeting

    return meeting(con, team)["draft"]


def test_writing_it_myself_starts_from_a_prefilled_plan(app_db):
    from core.state_machine import run_action as _  # noqa: F401  (imported for the helper)

    with connect() as con:
        linked = _kit_ready(con)
        assert run_action(con, "T006", "fill_meeting_manually", {"meeting_date": "2026-10-20"}).ok
        d = _draft(con)
    assert d["focus_items"] == linked[1:]  # the opportunities ticked for the meeting
    assert [r["item_id"] for r in d["commitments"]] == linked[1:]
    assert {r["due_date"] for r in d["commitments"]} == {"2026-11-12"}  # a week before the review on 2026-11-19
    assert all(r["text"] == "" and not r["is_suggestion"] and not r["carried_over"] for r in d["commitments"])


def test_a_saved_gallup_idea_fills_the_action(app_db):
    import json

    from core.records import new_draft

    with connect() as con:
        linked = _kit_ready(con)
        cid = active_cycle(con, "T006")["cycle_id"]
        new_draft(con, cid, "action_ideas", "model", json.dumps({"focus_items": linked[1:], "ideas": [
            {"item_id": linked[1], "text": "Ask what gets in the way", "why": "Removes blockers", "source": None}]}), {})
        run_action(con, "T006", "fill_meeting_manually", {"meeting_date": "2026-10-20"})
        d = _draft(con)
    assert d["commitments"][0]["text"] == "Ask what gets in the way"


def test_the_plan_says_how_many_are_due_by_the_first_review(app_db):
    from core.state_machine import _plan_payload

    rows = [{"text": "a", "item_id": "Q07", "due_date": "2026-11-10"}, {"text": "b", "item_id": "Q07", "due_date": "2026-12-01"}]
    with connect() as con:
        cycle = active_cycle(con, "T006")
        mixed = _plan_payload(con, cycle, {"commitments": rows, "first_review_date": "2026-11-19"})
        early = _plan_payload(con, cycle, {"commitments": rows[:1], "first_review_date": "2026-11-19"})
    assert mixed["by_review"] == msg("PLAN_DUE_BY_REVIEW", n="1", count="2")
    assert "due_after_review" not in [w["code"] for w in mixed["warnings"]]  # a later date is fine: not a warning
    assert early["by_review"] is None  # all due by the review: nothing extra to read

def _tracking(con, due="2026-10-01"):
    """T006 at step 6 with one commitment due on `due` (demo today is 2026-10-14)."""
    linked = _kit_ready(con)
    run_action(con, "T006", "fill_meeting_manually", {"meeting_date": "2026-09-20"})
    d = _draft(con)
    member = con.execute("SELECT member_id FROM team_members WHERE team_id='T006' LIMIT 1").fetchone()[0]
    r = run_action(con, "T006", "confirm_meeting", {
        "meeting_date": "2026-09-20", "first_review_date": "2026-11-20", "focus_items": d["focus_items"],
        "commitments": [{"item_id": linked[1], "text": "Ask what gets in the way", "owner_member_id": member, "due_date": due}]})
    assert r.ok, r.message
    return con.execute("SELECT commitment_id FROM commitments WHERE cycle_id=? AND retired=0",
                       (active_cycle(con, "T006")["cycle_id"],)).fetchone()[0]


def test_step_6_is_quiet_when_nothing_is_late(app_db):
    from api.views import track

    with connect() as con:
        _tracking(con, due="2026-11-01")
        t = track(con, "T006")
    assert t["status"] == {"overdue": 0, "message": msg("TRACK_ON_TRACK", date="2026-11-20")}
    assert [c["overdue"] for c in t["commitments"]] == [False]


def test_a_late_commitment_gets_two_more_weeks_in_one_click(app_db):
    from api.views import track

    with connect() as con:
        cid = _tracking(con, due="2026-10-01")
        before = track(con, "T006")
        r = run_action(con, "T006", "postpone_due", {"commitment_id": cid})
        after = track(con, "T006")
        old = con.execute("SELECT retired FROM commitments WHERE commitment_id=?", (cid,)).fetchone()[0]
        step = active_cycle(con, "T006")["step"]
    assert before["status"]["overdue"] == 1 and before["commitments"][0]["overdue"]
    assert before["status"]["message"] == msg("TRACK_OVERDUE", count="1 commitment")
    assert r.ok and old == 1  # the old row is kept, retired; a new row carries the new date (AGENTS rule 6)
    assert [(c["due_date"], c["overdue"], c["text"]) for c in after["commitments"]] == [("2026-10-28", False, "Ask what gets in the way")]
    assert step == 4


def test_two_more_weeks_can_be_undone(app_db):
    from api.views import track

    with connect() as con:
        cid = _tracking(con, due="2026-10-01")
        run_action(con, "T006", "postpone_due", {"commitment_id": cid})
        new_id = track(con, "T006")["commitments"][0]["commitment_id"]
        r = run_action(con, "T006", "postpone_due", {"commitment_id": new_id, "due_date": "2026-10-01"})
        bad = run_action(con, "T006", "postpone_due", {"commitment_id": new_id, "due_date": "soon"})
        after = track(con, "T006")
    assert r.ok and not bad.ok
    assert [(c["due_date"], c["overdue"]) for c in after["commitments"]] == [("2026-10-01", True)]


def test_the_previous_kit_comes_back_as_a_new_version(app_db):
    import json

    from core.records import new_draft

    with connect() as con:
        _kit_ready(con)
        cid = active_cycle(con, "T006")["cycle_id"]
        first = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1", (cid,)).fetchone()[0]
        new_draft(con, cid, "kit", "model", json.dumps({**json.loads(first), "agenda": []}), {})
        r = run_action(con, "T006", "restore_draft", {"kind": "kit"})
        rows = con.execute("SELECT version, json, based_on_json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version", (cid,)).fetchall()
        again = run_action(con, "T006", "restore_draft", {"kind": "nonsense"})
    assert r.ok and r.message == msg("RESTORED_PREVIOUS")
    assert len(rows) == 3 and rows[-1]["json"] == first  # nothing deleted; the old text is the newest version again
    assert json.loads(rows[-1]["based_on_json"]) == json.loads(rows[0]["based_on_json"])  # still knows its ticked items
    assert not again.ok


def test_after_the_review_code_suggests_one_next_step():
    from core.state_machine import suggested_next

    assert suggested_next(["done", "done"]) == {"choice": "new_focus", "message": msg("NEXT_SUGGESTED_new_focus")}
    assert suggested_next(["done", "not_started"])["choice"] == "adjust_plan"
    assert suggested_next(["done", "in_progress"])["choice"] == "keep_going"
    assert suggested_next([]) is None
