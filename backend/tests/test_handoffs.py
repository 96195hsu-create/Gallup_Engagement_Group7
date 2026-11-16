"""SPEC 15.3 chat hand-offs (Coach adjust_kit, Plan & Follow-up assistant) and Plan plan_check_text."""

import json

from core import chat_service
from core.db import connect
from core.state_machine import active_cycle, run_action, stage
from llm.client import FakeLLM, set_llm
from tests.test_kit_regenerate import _kit

REPLY = json.dumps({"text": "Start with the smallest step that can be done this week.",
                    "options_for_team": ["Split the idea log into one small first step", "Pick a day to look at it together"],
                    "citation_ids": []})


def test_adjust_kit_writes_a_new_draft_and_keeps_the_stage(app_db, no_llm):
    set_llm(FakeLLM(responses={"Kit": [_kit(["How do we share new ideas?"]), _kit(["What makes an idea feel heard?"])]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False}).ok
        text = chat_service.run_handoff(con, "T006", {"target": "coach.adjust_kit", "instruction": "make it 20 minutes, ask about being heard"}, "", [])
        assert text.startswith("I made a new draft of the kit")
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY version DESC").fetchone()["json"])
        assert kit["minutes"] == 20 and sum(a["minutes"] for a in kit["agenda"]) == 20  # the named length, applied by code
        assert [q["text"] for q in kit["questions_to_explore"]] == ["What makes an idea feel heard?"]
        assert stage(active_cycle(con, "T006")) == 2


def test_adjust_kit_keeps_the_kit_when_the_model_is_unavailable(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        before = con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0]
        text = chat_service.run_handoff(con, "T006", {"target": "coach.adjust_kit", "instruction": "shorter"}, "", [])
        assert "new draft" not in text
        assert con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0] == before


def test_assistant_needs_a_commitment_and_gives_options_without_owners(app_db, no_llm):
    fake = FakeLLM(responses={"AssistantReply": REPLY})
    set_llm(fake)
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        no_rows = chat_service.run_handoff(con, "T006", {"target": "plan.assistant_unstick", "instruction": "stuck"}, "", [])
        assert "no commitments yet" in no_rows
    with connect() as con:
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "fill_meeting_manually", {"notes": "n", "meeting_date": "2026-10-14"})
        assert run_action(con, "T006", "confirm_meeting", {"meeting_date": "2026-10-14", "first_review_date": "2026-11-13",
                                                           "focus_items": ["Q07"], "commitments": [
            {"item_id": "Q07", "text": "Keep a shared idea log", "due_date": "2026-10-21", "owner_member_id": 1}]}).ok
        text = chat_service.run_handoff(con, "T006", {"target": "plan.assistant_unstick", "instruction": "the idea log is stuck"}, "", [])
    assert text.startswith("Start with the smallest step") and "• Pick a day to look at it together" in text
    assert "project-authored" in text
    assert "owner_member_id" not in json.dumps(fake.calls[-1][1])  # no owners reach the model (AGENTS rule 20)


def test_explain_plan_check_needs_flags_and_writes_a_draft(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        run_action(con, "T006", "fill_meeting_manually", {"notes": "n", "meeting_date": "2026-10-14"})
        assert run_action(con, "T006", "save_meeting_draft", {"meeting_date": "2026-10-14", "focus_items": ["Q07"], "commitments": [
            {"item_id": "Q07", "text": "Keep a shared idea log"}, {"item_id": "Q07", "text": "Reply to every idea"}]}).ok
        flags = json.loads(con.execute("SELECT json FROM drafts WHERE kind='meeting_draft' ORDER BY version DESC").fetchone()["json"])["plan_check"]["warnings"]
        codes = {f["code"] for f in flags}
        assert len(flags) > len(codes)  # the plan check repeats a flag per commitment; the explanation does not
        set_llm(FakeLLM(responses={"PlanCheckText": json.dumps({"message": "A few things to check.",
                                                                "suggestions": ["Agree who leads it."] * len(codes), "citation_ids": []})}))
        assert run_action(con, "T006", "explain_plan_check", {}).ok
        row = json.loads(con.execute("SELECT json FROM drafts WHERE kind='plan_check_text'").fetchone()["json"])
    assert row["message"] == "A few things to check." and len(row["suggestions"]) == len(row["flags"]) == len(codes)


def test_adjust_kit_adds_at_most_two_new_questions(app_db, no_llm):
    new = [f"What about {w}?" for w in ("trust", "time", "tools", "habits", "feedback")]
    set_llm(FakeLLM(responses={"Kit": [_kit(["How do we share new ideas?"]), _kit(["How do we share new ideas?", *new])]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        text = chat_service.run_handoff(con, "T006", {"target": "coach.adjust_kit", "instruction": "add a question on quieter people"}, "", [])
        assert text.startswith("I made"), text
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY version DESC").fetchone()["json"])
    assert [q["text"] for q in kit["questions_to_explore"]] == ["How do we share new ideas?", "What about trust?", "What about time?"]
