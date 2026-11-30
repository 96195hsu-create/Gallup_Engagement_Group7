"""Optional steps 3 Invite the team and 4 Gather input (SPEC 15.2, core/team_input.py). FakeLLM or no model."""

import json

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm

client = TestClient(app)
WHEN = {"meeting_date": "2026-10-21", "start_time": "10:00", "length_min": 30, "location": "Room 4"}


def _kit(con):
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30}).ok


def test_steps_3_and_4_open_after_the_kit_and_close_with_the_meeting(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "draft_invite", WHEN).message == "First, create the conversation kit."
        assert run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"}).message == "First, create the conversation kit."
        _kit(con)
        assert run_action(con, "T006", "draft_invite", WHEN).ok
        con.execute("UPDATE cycles SET step=4 WHERE cycle_id=?", (active_cycle(con, "T006")["cycle_id"],))
        closed = "The meeting is already recorded, so the invitation and the team's form are closed."
        assert closed in run_action(con, "T006", "send_invite", {**WHEN, "subject": "s", "body": "b"}).message
        assert closed in run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"}).message


def test_invite_template_has_only_date_time_and_length_and_replies_are_recorded(app_db, no_llm):
    with connect() as con:
        _kit(con)
        step = active_cycle(con, "T006")["step"]
        assert run_action(con, "T006", "draft_invite", {**WHEN, "meeting_date": "2026-10-14"}).message.startswith("First, choose a meeting date after today")
        assert run_action(con, "T006", "draft_invite", WHEN).ok
        view = client.get("/api/teams/T006/invite").json()
        draft = view["draft"]
        assert draft["source"] == "fallback" and "2026-10-21" in draft["body"] and "10:00" in draft["body"]
        digits = {t for t in json.dumps([draft["subject"], draft["body"]]).replace("2026-10-21", "").replace("10:00", "").split() if any(ch.isdigit() for ch in t)}
        assert digits <= {"30", "4"}  # the length and "Room 4"; no survey numbers
        assert view["headcount"] == 72 and "free_busy" not in view  # nobody's calendar is read
        assert client.get("/api/teams/T006/invite.ics").status_code == 404  # nothing to put in a calendar yet
        assert run_action(con, "T006", "send_invite", {**WHEN, "subject": " ", "body": "x"}).message == "First, write or draft the invitation."
        assert run_action(con, "T006", "send_invite", {**WHEN, "subject": draft["subject"], "body": draft["body"]}).ok
        assert active_cycle(con, "T006")["step"] == step  # optional steps never move the cycle
    sent = client.get("/api/teams/T006/invite").json()["sent"]
    # sent from the manager's email app: nobody has replied yet, and nothing is made up
    assert sent["replies"] == {"accepted": 0, "maybe": 0, "declined": 0, "no_reply": 72, "recorded": False}
    ics = client.get("/api/teams/T006/invite.ics").text
    assert "DTSTART:20261021T100000" in ics and "DESCRIPTION:" in ics and "TRIGGER:-P1D" in ics
    with connect() as con:
        assert run_action(con, "T006", "record_replies", {"accepted": 70, "maybe": 2, "declined": 1}).message \
            == "First, enter replies that add up to no more than the team's size."
        assert run_action(con, "T006", "record_replies", {"accepted": 40, "maybe": 5, "declined": 3}).ok
    replies = client.get("/api/teams/T006/invite").json()["sent"]["replies"]
    assert (replies["accepted"], replies["no_reply"], replies["recorded"]) == (40, 24, True)
    assert client.get("/api/teams/T006/state").json()["cycle"]["invite_sent_on"] == "2026-10-14"
    with connect() as con:
        assert run_action(con, "T006", "remind_invite", {}).ok
    assert client.get("/api/teams/T006/invite").json()["sent"]["replies"]["reminded_on"] == "2026-10-14"


def test_invite_from_the_model_may_not_carry_survey_numbers(app_db, no_llm):
    bad = json.dumps({"subject": "Team chat", "body": "Q07 is at the 23rd percentile, so let's meet on 2026-10-21.", "citation_ids": []})
    set_llm(FakeLLM(responses={"Invite": [bad, bad]}))
    try:
        with connect() as con:
            _kit(con)
            assert run_action(con, "T006", "draft_invite", WHEN).ok
    finally:
        set_llm(None)
    draft = client.get("/api/teams/T006/invite").json()["draft"]
    assert draft["source"] == "fallback" and "percentile" not in draft["body"]


def test_form_is_anonymous_hidden_below_min_n_and_never_shown_to_the_team(app_db, no_llm):
    with connect() as con:
        from core.team_members import save
        save(con, "T006", ["Priya Shah"])
        _kit(con)
        assert run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"}).ok
    form = client.get("/api/teams/T006/form").json()
    assert form["open"] and [o["item_id"] for o in form["options"]] == ["Q12", "Q07"] and "votes" not in form
    assert client.post("/api/teams/T006/form", json={"vote": "Q02"}).json()["message"] == "Choose one of the topics."
    for q in ["Can Priya Shah share the tracker?", "What do we stop doing?", None]:
        assert client.post("/api/teams/T006/form", json={"vote": "Q07", "questions": [q] if q else []}).json()["ok"]
    hidden = client.get("/api/teams/T006/input").json()
    assert not hidden["shown"] and hidden["questions"] is None and hidden["votes"] is None
    assert hidden["hidden_message"] == "Answers show once 4 or more people have responded. Answers are anonymous."
    assert client.post("/api/teams/T006/form", json={"vote": "Q12"}).json()["ok"]
    shown = client.get("/api/teams/T006/input").json()
    assert shown["shown"] and shown["votes"] == {"Q07": 3, "Q12": 1} and shown["form"]["response_count"] == 4
    assert sorted(shown["questions"]) == ["Can Team member share the tracker?", "What do we stop doing?"]
    with connect() as con:
        row = con.execute("SELECT * FROM input_forms").fetchone()
        assert set(row.keys()) == {"form_id", "cycle_id", "opened_on", "closes_at", "response_count", "votes_json", "questions_json"}


def test_form_closes_at_the_meeting(app_db, no_llm, monkeypatch):
    from datetime import date

    from core import clock

    with connect() as con:
        _kit(con)
        run_action(con, "T006", "open_form", {"closes_at": "2026-10-15"})
    assert client.post("/api/teams/T006/form", json={"vote": "Q07"}).json()["ok"]
    with connect() as con:  # a confirmed meeting record closes the form too
        con.execute("UPDATE cycles SET step=4 WHERE cycle_id=?", (active_cycle(con, "T006")["cycle_id"],))
    assert client.post("/api/teams/T006/form", json={"vote": "Q07"}).json()["message"] == "This form is closed."
    with connect() as con:
        con.execute("UPDATE cycles SET step=2 WHERE cycle_id=?", (active_cycle(con, "T006")["cycle_id"],))
    monkeypatch.setattr(clock, "_demo_today", date(2026, 10, 15))  # restored after the test
    assert client.post("/api/teams/T006/form", json={"vote": "Q07"}).json()["message"] == "This form is closed."


def test_chosen_questions_go_to_the_kit_and_themes_use_valid_indexes(app_db, no_llm):
    from agents.coach import form_theme_failures
    from agents.schemas import FormThemes

    with connect() as con:
        _kit(con)
        run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"})
        assert run_action(con, "T006", "add_sample_responses", {}).ok
        questions = json.loads(con.execute("SELECT questions_json FROM input_forms").fetchone()[0])
        assert run_action(con, "T006", "add_form_questions", {"questions": [questions[0], "Not from the form"]}).ok
        kit = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
        assert kit["questions_from_team"] == [questions[0]] and kit["agenda"]
        topic = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])["ticked_items"][0]
        themes = {"themes": [{"title": "Following up ideas", "item_id": topic, "question_indexes": list(range(len(questions)))}],
                  "citation_ids": []}
        set_llm(FakeLLM(responses={"FormThemes": json.dumps(themes)}))
        try:
            assert run_action(con, "T006", "group_form_questions", {}).ok
        finally:
            set_llm(None)
        stored = json.loads(con.execute("SELECT json FROM drafts WHERE kind='form_themes'").fetchone()[0])
        assert stored["themes"][0]["item_id"] == topic and stored["themes"][0]["question_indexes"] == list(range(len(questions)))
    bad = FormThemes.model_validate({"themes": [{"title": "A", "question_indexes": [0, 0, 99]}], "citation_ids": []})
    assert any("two themes" in f for f in form_theme_failures(bad, 3)) and any("does not exist" in f for f in form_theme_failures(bad, 3))


def test_questions_are_grouped_under_the_meetings_topics(app_db, no_llm):
    """User request 2026-11-17: each team question sits under the topic it is about (the topics the team voted on),
    so the vote and the questions read together; a question about none of them is left for "Other questions" (the
    groups are only the topics: no titles of the model's own)."""
    from agents.coach import form_theme_failures
    from agents.schemas import FormThemes
    from core.team_input import _form_options

    with connect() as con:
        _kit(con)
        run_action(con, "T006", "open_form", {"closes_at": "2026-10-21"})
        assert run_action(con, "T006", "add_sample_responses", {}).ok
        questions = json.loads(con.execute("SELECT questions_json FROM input_forms").fetchone()[0])
        topics = _form_options(con, active_cycle(con, "T006"))
        first = topics[0]
        themes = {"themes": [{"title": "Whatever the model wrote", "item_id": first["item_id"], "question_indexes": [0]},
                             {"title": "Meetings", "item_id": None, "question_indexes": list(range(1, len(questions)))}],
                  "citation_ids": []}
        set_llm(FakeLLM(responses={"FormThemes": json.dumps(themes)}))
        try:
            assert run_action(con, "T006", "group_form_questions", {}).ok
        finally:
            set_llm(None)
        stored = json.loads(con.execute("SELECT json FROM drafts WHERE kind='form_themes' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
    # a topic group is named by the item's own short name, never by the model's words
    assert [(t["item_id"], t["title"]) for t in stored["themes"]] == [(first["item_id"], first["short_name"])]
    stranger = next(f"Q{n:02d}" for n in range(1, 13) if f"Q{n:02d}" not in {t["item_id"] for t in topics})
    other = FormThemes.model_validate({"themes": [{"title": "X", "item_id": stranger, "question_indexes": [0]}], "citation_ids": []})
    assert any("not a topic" in f for f in form_theme_failures(other, 1, topic_ids={t["item_id"] for t in topics}))


def test_the_topic_to_start_with_moves_its_agenda_part_first_among_the_topics(app_db, no_llm):
    """User request 2026-11-17: in step 4 the manager picks the topic to start with (the team's vote preselected); its
    agenda part takes the place of the first topic part, after the opening. Code only; a new kit version."""
    kit = {"goal_framing": None, "goal_framing_citation_ids": [], "self_reflection": [], "questions_to_explore": [],
           "follow_ups": [], "guidance": [], "citation_ids": []}
    kit["agenda"] = [{"title": "Open the conversation", "minutes": 5, "purpose": "Set the goal.", "kind": "open"},
                     {"title": "Discuss Q12", "minutes": 10, "purpose": "Strength.", "kind": "discuss"},
                     {"title": "Discuss Q07", "minutes": 10, "purpose": "Opportunity.", "kind": "discuss"},
                     {"title": "Next steps", "minutes": 5, "purpose": "Plan.", "kind": "plan"}]
    set_llm(FakeLLM(responses={"Kit": [json.dumps(kit)]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30}).ok
        before = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])
        ticked, titles = before["ticked_items"], [a["title"] for a in before["agenda"]]
        assert not run_action(con, "T006", "set_start_topic", {"item_id": "Q01"}).ok  # not a topic of this meeting
        assert run_action(con, "T006", "set_start_topic", {"item_id": "Q07"}).ok
        versions = con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0]
        assert run_action(con, "T006", "set_start_topic", {"item_id": "Q07"}).ok  # already first: nothing new written
        assert con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0] == versions
        agenda = json.loads(con.execute("SELECT json FROM drafts WHERE kind='kit' ORDER BY draft_id DESC LIMIT 1").fetchone()[0])["agenda"]
    assert "Q07" in ticked
    # "Discuss Q07" takes the place of the first topic part (here the strength, which the kit puts first); the rest keep
    # their order
    first = min(titles.index("Discuss Q12"), titles.index("Discuss Q07"))
    expected = [t for t in titles if t != "Discuss Q07"]
    expected.insert(first, "Discuss Q07")
    assert titles.index("Discuss Q07") > first and [a["title"] for a in agenda] == expected
