"""Task 06 (agent handoffs): the step 5-7 rules the integration added, and the fixes found in the live walk-through of
2026-10-27. FakeLLM only; no real model call."""

import json

from core.db import connect
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm

MEETING = {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13", "focus_items": ["Q07"]}


def _confirmed_cycle(con, owner=None, metric="turnover_rate"):
    """T006 cycle 1 with one confirmed commitment on Q07; returns its commitment id."""
    run_action(con, "T006", "set_goal", {"metric_id": metric})
    run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
    run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
    body = {**MEETING, "commitments": [{"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21",
                                        "owner_member_id": owner}]}
    assert run_action(con, "T006", "confirm_meeting", body).ok
    return con.execute("SELECT commitment_id FROM commitments WHERE cycle_id=?",
                       (active_cycle(con, "T006")["cycle_id"],)).fetchone()[0]


def test_brought_carryover_moves_and_a_forged_id_is_ignored(app_db, no_llm):
    """SPEC 5.2: a carry-over brought at step 1 keeps its id and moves to the new cycle (no new row); the client's
    `carried_over` flag on any other id is ignored, so another team's commitment is never moved."""
    with connect() as con:
        kept = _confirmed_cycle(con)
        old = active_cycle(con, "T006")["cycle_id"]
        assert run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": False}).ok
        new = active_cycle(con, "T006")["cycle_id"]
        con.execute("INSERT INTO carryovers (commitment_id, from_cycle_id, to_cycle_id, choice, decided_on) "
                    "VALUES (?,?,?,'bring','2026-10-14')", (kept, old, new))
        other = con.execute("SELECT cycle_id FROM cycles WHERE team_id='T005' AND status='active'").fetchone()
        other = other[0] if other else active_cycle(con, "T005")["cycle_id"]
        forged = con.execute("INSERT INTO commitments (cycle_id, item_id, text) VALUES (?, 'Q02', 'Other team')",
                             (other,)).lastrowid
        con.execute("UPDATE cycles SET step=3 WHERE cycle_id=?", (new,))
        before = con.execute("SELECT COUNT(*) FROM commitments").fetchone()[0]
        body = {**MEETING, "focus_items": ["Q07"], "commitments": [
            {"commitment_id": kept, "carried_over": True, "item_id": "Q07", "text": "Keep a shared idea log"},
            {"commitment_id": forged, "carried_over": True, "item_id": "Q07", "text": "A new one"}]}
        assert run_action(con, "T006", "confirm_meeting", body).ok
        assert con.execute("SELECT cycle_id FROM commitments WHERE commitment_id=?", (kept,)).fetchone()[0] == new
        assert con.execute("SELECT cycle_id FROM commitments WHERE commitment_id=?", (forged,)).fetchone()[0] == other
        assert con.execute("SELECT COUNT(*) FROM commitments").fetchone()[0] == before + 1  # only "A new one" is new


def test_owner_from_another_team_is_not_stored(app_db, no_llm):
    with connect() as con:
        from core.team_members import save
        stranger = next(p for p in save(con, "T005", ["Someone Else"]) if p["display_name"] == "Someone Else")
        cid = _confirmed_cycle(con, owner=stranger["member_id"])
        assert con.execute("SELECT owner_member_id FROM commitments WHERE commitment_id=?", (cid,)).fetchone()[0] is None


def test_unaccepted_suggested_dates_block_confirm(app_db, no_llm):
    """SPEC 5.2: "No AI suggestion left unaccepted" covers a suggested due date and a suggested first review date."""
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "organize_notes", {"notes": "notes", "meeting_date": "2026-10-14"})
        row = {"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21"}
        blocked = "First, accept or remove each AI suggestion."
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "commitments": [
            {**row, "due_date_ai_suggestion": True}]}).message == blocked
        assert run_action(con, "T006", "confirm_meeting", {**MEETING, "first_review_date_ai_suggestion": True,
                                                            "commitments": [row]}).message == blocked


def test_review_summary_input_has_no_kpi_value_and_may_quote_commitments(app_db):
    """SPEC 4.13, 7.4: no display value reaches the model (the demo goal's baseline is 71.8). Repeating a commitment's text
    is not an unverified quote, so the first answer passes without a regeneration."""
    seen = []

    def summary(raw):
        seen.append(raw)
        return json.dumps({"text": "“Keep a shared idea log” is in progress. The goal's result is not available yet.",
                           "citation_ids": []})

    set_llm(FakeLLM(responses={"ReviewSummary": summary}))
    try:
        with connect() as con:
            cid = _confirmed_cycle(con, metric="customer_experience_score")
            run_action(con, "T006", "open_review", {})
            body = {"answer_did_we_do_it": "Partially", "answer_did_it_help": "Yes", "statuses": {str(cid): "in_progress"}}
            assert run_action(con, "T006", "draft_review_summary", body).ok
            draft = con.execute("SELECT json, source FROM drafts WHERE kind='review_draft' ORDER BY draft_id DESC LIMIT 1").fetchone()
    finally:
        set_llm(None)
    assert len(seen) == 1 and draft["source"] == "model"
    assert "71.8" not in seen[0] and '"status": "next_value"' in seen[0]
    assert json.loads(draft["json"])["summary_text"].startswith("“Keep a shared idea log”")


def test_notes_may_cite_the_kits_passages(app_db, monkeypatch):
    """The kit given to extract_notes carries its passages' ids; citing one is not an unknown citation."""
    from core import dispatch

    monkeypatch.setattr(dispatch, "_brought_carryovers", lambda con, cycle_id: [])
    draft = {"key_points": ["The team agreed to focus on Q07."], "quotes": [], "focus_items": ["Q07"],
             "first_review_date": None, "first_review_date_is_suggestion": False, "commitments": [],
             "suggestions": [], "possible_names": [], "citation_ids": ["d03-p2-3"]}
    set_llm(FakeLLM(responses={"MeetingDraft": json.dumps(draft)}))
    try:
        with connect() as con:
            run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
            cycle = active_cycle(con, "T006")
            kit = {"agenda": [], "sources": [{"chunk_id": "d03-p2-3", "doc": "d03", "title": "t", "page_or_section": 2}]}
            con.execute("INSERT INTO drafts (cycle_id, kind, version, source, json, created_at) "
                        "VALUES (?, 'kit', 1, 'model', ?, '2026-10-14')", (cycle["cycle_id"], json.dumps(kit)))
            con.execute("UPDATE cycles SET step=2 WHERE cycle_id=?", (cycle["cycle_id"],))
            r = run_action(con, "T006", "organize_notes", {"notes": "The team agreed to focus on Q07.",
                                                          "meeting_date": "2026-10-14"})
            stored = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' "
                                            "ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
    finally:
        set_llm(None)
    assert r.ok and r.message is None and stored["focus_items"] == ["Q07"]


def test_kit_route_offers_the_lengths_and_the_draft(app_db, no_llm):
    """Task 06 Part 4: GET /kit gives this cycle's items with their role, the length options and the kit draft."""
    from fastapi.testclient import TestClient

    from api.main import app

    client = TestClient(app)
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 20}).ok
    kit = client.get("/api/teams/T006/kit").json()
    assert kit["minutes_options"] == [20, 30, 45, 60] and kit["default_minutes"] == 30
    assert [(i["item_id"], i["role"]) for i in kit["cycle_items"]] == [("Q12", "strength"), ("Q07", "opportunity"),
                                                                       ("Q02", "opportunity")]
    draft = kit["draft"]
    assert draft["source"] == "fallback" and sum(a["minutes"] for a in draft["agenda"]) == 20
    assert draft["ticked_items"] == ["Q12", "Q07"] and draft["questions_from_team"] == []
