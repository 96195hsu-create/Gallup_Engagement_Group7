"""The evaluation's remaining findings (2026-11-16): chat Q6 change, #76 due dates, #86 possible names, F-25 message
order, #83 template self-reflection, F-07 strength first, #88/#84 the hidden-results reason."""

import json
from datetime import date

from chat_fixtures import make_agent_db
from core.db import connect
from core.messages import msg
from core.state_machine import active_cycle, run_action
from tools.chat_tools import AgentData, ChatTools


def test_overall_change_comes_from_the_previous_survey(tmp_path):
    """Chat eval Q6: "3.93, +0.11, 71st" expected; the tool gave no change, so the answer had none."""
    import sqlite3

    path = make_agent_db(tmp_path / "agent.db", "legacy")
    con = sqlite3.connect(path)
    con.execute("INSERT INTO overall VALUES ('T006', 2025, 3.8207, 60, 50, 0.75)")
    con.commit()
    t = ChatTools(data=AgentData(path, "T006"))
    out = t.run("get_levels_overall", {})["overall"]
    assert out["change"] == "+0.11" and out["change_from_year"] == 2025
    assert any(v.field == "change" for v in t.values)  # the check accepts 0.11


def test_an_ai_due_date_far_from_the_meeting_is_dropped():
    """#76: the AI once suggested 4494-11-11."""
    from agents.plan_followup import sensible_dates
    from agents.schemas import MeetingDraft

    rows = [("4494-11-11", True), ("2026-10-28", True), ("2027-12-01", False)]
    draft = MeetingDraft(key_points=[], quotes=[], focus_items=["Q07"], first_review_date=None,
                         first_review_date_is_suggestion=False, suggestions=[], possible_names=[], citation_ids=[],
                         commitments=[{"text": "x", "item_id": "Q07", "due_date": d, "due_date_is_suggestion": s,
                                       "answers_quote": None, "is_suggestion": False, "is_assigned_action": False}
                                      for d, s in rows])
    out = sensible_dates(draft, "2026-10-14").commitments
    assert [c.due_date for c in out] == [None, date(2026, 10, 28), date(2027, 12, 1)]  # a stated date is kept


def test_a_name_not_on_the_list_is_offered_for_checking():
    """#86 (B-S15): "Taylor suggested a shared calendar" was stored without being flagged."""
    from agents.plan_followup import possible_names_in

    notes = ("Team member said the form is too long. The team agreed to simplify it by October 30. Taylor suggested a "
             "shared calendar, but the team did not agree on it. Our next review is on November 30.")
    assert possible_names_in(notes) == ["Taylor"]


def test_confirm_before_organizing_asks_for_the_notes_first(app_db, no_llm):
    """F-25: it said "First, add at least one commitment." at step 2."""
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        r = run_action(con, "T006", "confirm_meeting", {"focus_items": ["Q07"], "commitments": []})
    assert r.message == "First, organize the meeting notes."


def test_the_template_kit_keeps_for_you_before_for_a_manager_driven_item():
    """#83: when the AI kit fails, the template had an empty "For you, before" even for Q04."""
    from agents.coach import _fallback

    kit = _fallback(30, True, ["Q04"])
    assert [q.item_id for q in kit.self_reflection] == ["Q04"]
    assert kit.self_reflection[0].text == msg("KIT_SELF_REFLECTION_TEMPLATE").replace("{item}", "Q04")


def test_the_ai_agenda_opens_with_the_strength():
    """F-07: the AI agenda opened with a generic item and put the strength second."""
    from agents.coach import strength_first
    from agents.schemas import AgendaItem

    agenda = [AgendaItem(title="Welcome", minutes=5, purpose="Open the meeting."),
              AgendaItem(title="Q12 Learn and grow", minutes=10, purpose="Start from what works."),
              AgendaItem(title="Opportunities", minutes=15, purpose="Discuss Q07.")]
    assert [a.title for a in strength_first(agenda, "Q12")] == ["Q12 Learn and grow", "Welcome", "Opportunities"]
    assert strength_first(agenda[:1], None) == agenda[:1]


def test_the_hidden_results_message_gives_the_real_reason():
    """#84/#88: hidden when fewer than 4 people answered (Payroll: 7 members, 3 answered), not "fewer than 4 members"."""
    assert msg("RESULTS_HIDDEN") == "Results are hidden because fewer than 4 people answered this survey."


def test_a_question_without_a_level_gets_all_items_in_one_call(tmp_path):
    """Chat eval Q5: four list_items calls, one per level, used up the tool limit."""
    t = ChatTools(data=AgentData(make_agent_db(tmp_path / "agent.db", "legacy"), "T006"))
    t.manager_message = "which items dropped the most?"
    r = t.run("list_items", {"level": "basic", "sort_by": "change"})
    assert len(r["items"]) > 2 and "All 12 items" in r["note"]
    t.manager_message = "which basic needs items dropped?"
    assert {i["item_id"] for i in t.run("list_items", {"level": "basic"})["items"]} <= {"Q01", "Q02"}


def test_ordinary_words_are_not_listed_as_names():
    """User request 2026-11-17: the list was noise (Center, Room, Thursdays, Everyone, Commitments, Also). A plural
    weekday, a common meeting-notes word and a capitalised word the notes also use in lower case are left out; a real
    name stays, from the notes or from the model's own list."""
    from agents.plan_followup import clean_possible_names, possible_names_in

    notes = ("State of the Team conversation - Support Center - Evening. Date: 2026-11-16, Room B. "
             "We meet on Thursdays, Everyone agreed. Also, Priya suggested a rota. The room was full. "
             "Next, Commitments were set, and Marcus will lead.")
    found = possible_names_in(notes)
    assert clean_possible_names(["Center", "Room", "Thursdays", "Everyone", "Commitments", "Also", *found], notes) == ["Priya", "Marcus"]
