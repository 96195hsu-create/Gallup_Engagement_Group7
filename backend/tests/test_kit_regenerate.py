"""Regenerate one part or one question of the kit and keep the rest (OPEN_ITEMS #68)."""

import json

from fastapi.testclient import TestClient

from api.main import app
from core.db import connect
from core.state_machine import run_action
from llm.client import FakeLLM, set_llm

client = TestClient(app)


def _kit(questions):
    return json.dumps({
        "goal_framing": None, "goal_framing_citation_ids": [],
        "agenda": [{"title": "Opportunities", "minutes": 20, "purpose": "Talk about how ideas are heard."},
                   {"title": "Next steps", "minutes": 10, "purpose": "Agree on next steps."}],
        "self_reflection": [],
        "questions_to_explore": [{"item_id": "Q07", "text": q, "source": "project", "citation_ids": []} for q in questions],
        "follow_ups": [], "guidance": [], "citation_ids": []})


def _draft():
    return client.get("/api/teams/T006/kit").json()["draft"]


def test_one_question_is_replaced_and_the_rest_stay(app_db, no_llm):
    set_llm(FakeLLM(responses={"Kit": [
        _kit(["How do we share new ideas?", "What makes an idea feel heard?"]),
        _kit(["How do we share new ideas?", "What would help us hear quieter voices?"]),
    ]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False}).ok
        before = _draft()
        r = run_action(con, "T006", "regenerate_kit_part", {"part": "questions_to_explore", "indexes": [1]})
    assert r.ok and r.message is None
    after = _draft()
    assert [q["text"] for q in after["questions_to_explore"]] == ["How do we share new ideas?", "What would help us hear quieter voices?"]
    assert after["agenda"] == before["agenda"] and after["ticked_items"] == before["ticked_items"]


def test_nothing_changes_when_no_different_question_comes_back(app_db, no_llm):
    same = _kit(["How do we share new ideas?"])
    set_llm(FakeLLM(responses={"Kit": [same, same]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        versions = con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0]
        r = run_action(con, "T006", "regenerate_kit_part", {"part": "questions_to_explore", "indexes": [0]})
        assert r.ok and "nothing different" in r.message
        assert con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0] == versions


def test_a_whole_part_is_replaced_and_a_bad_part_is_refused(app_db, no_llm):
    set_llm(FakeLLM(responses={"Kit": [_kit(["A?"]), _kit(["B?", "C?"])]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        assert not run_action(con, "T006", "regenerate_kit_part", {"part": "nope"}).ok
        assert not run_action(con, "T006", "regenerate_kit_part", {"part": "questions_to_explore", "indexes": [7]}).ok
        assert run_action(con, "T006", "regenerate_kit_part", {"part": "questions_to_explore"}).ok
    assert [q["text"] for q in _draft()["questions_to_explore"]] == ["B?", "C?"]


def test_without_the_model_the_kit_stays_as_it_is(app_db, no_llm):
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        before = _draft()
        r = run_action(con, "T006", "regenerate_kit_part", {"part": "agenda"})
    assert r.ok and r.message  # MODEL_UNAVAILABLE
    assert _draft() == before


def test_several_chosen_items_change_in_one_call_and_agenda_minutes_stay(app_db, no_llm):
    fake = FakeLLM(responses={"Kit": [_kit(["A?", "B?", "C?"]), _kit(["A?", "D?", "E?"])]})
    set_llm(fake)
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        calls = len(fake.calls)
        assert run_action(con, "T006", "regenerate_kit_part", {"part": "questions_to_explore", "indexes": [0, 2]}).ok
        assert len(fake.calls) == calls + 1  # one model call for both
    # A? came back again, so it gets the first different question; B? was not chosen and stays
    assert [q["text"] for q in _draft()["questions_to_explore"]] == ["D?", "B?", "E?"]


def test_an_agenda_item_gets_new_words_and_keeps_its_minutes(app_db, no_llm):
    renamed = json.loads(_kit(["A?"]))
    renamed["agenda"][0] = {"title": "Hearing every idea", "minutes": 5, "purpose": "Start with how ideas are heard.", "kind": "reflect"}
    set_llm(FakeLLM(responses={"Kit": [_kit(["A?"]), json.dumps(renamed)]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        before = _draft()["agenda"]
        assert run_action(con, "T006", "regenerate_kit_part", {"part": "agenda", "indexes": [0]}).ok
    after = _draft()["agenda"]
    assert after[0]["title"] == "Hearing every idea" and after[0]["minutes"] == before[0]["minutes"]
    assert after[0]["kind"] == "reflect"  # the purpose tag comes with the new words
    assert after[1] == before[1]



def test_the_goal_framing_line_is_regenerated_on_its_own(app_db, no_llm, monkeypatch):
    import core.dispatch as dispatch

    set_llm(FakeLLM(responses={"Kit": [_kit(["A?"])]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        before = _draft()
        # the Coach's new kit differs everywhere; only the framing line and its citations may be taken from it
        new = {**before, "goal_framing": "A new framing.", "goal_framing_citation_ids": ["d03-p1-1"],
               "questions_to_explore": [{"item_id": "Q07", "text": "B?", "source": "project", "citation_ids": []}]}
        monkeypatch.setattr(dispatch, "_build_kit", lambda con, cycle, body: ("model", new, {}))
        assert not run_action(con, "T006", "regenerate_kit_part", {"part": "goal_framing", "indexes": [0]}).ok
        assert run_action(con, "T006", "regenerate_kit_part", {"part": "goal_framing"}).ok
    after = _draft()
    assert (after["goal_framing"], after["goal_framing_citation_ids"]) == ("A new framing.", ["d03-p1-1"])
    assert after["questions_to_explore"] == before["questions_to_explore"] and after["agenda"] == before["agenda"]


def test_the_manager_moves_an_agenda_part_and_nothing_else_changes(app_db, no_llm):
    """User request 2026-11-17: drag an agenda part to a new place. Code writes a new kit version; no model call."""
    three = json.loads(_kit(["A?"]))
    three["agenda"].append({"title": "Close", "minutes": 5, "purpose": "Close the meeting."})
    set_llm(FakeLLM(responses={"Kit": [json.dumps(three)]}))
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        run_action(con, "T006", "generate_kit", {"opportunities": ["Q07"], "minutes": 30, "include_strength": False})
        before = _draft()
        a, b, c = before["agenda"]
        versions = con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0]
        assert not run_action(con, "T006", "move_agenda_part", {"index": 0, "to": 0}).ok  # nowhere to go
        assert not run_action(con, "T006", "move_agenda_part", {"index": 9, "to": 1}).ok
        assert not run_action(con, "T006", "move_agenda_part", {"index": 0, "to": 3}).ok
        assert run_action(con, "T006", "move_agenda_part", {"index": 2, "to": 0}).ok  # two places up in one move
        assert con.execute("SELECT COUNT(*) FROM drafts WHERE kind='kit'").fetchone()[0] == versions + 1
    after = _draft()
    assert after["agenda"] == [c, a, b]
    same = lambda d: {k: v for k, v in d.items() if k not in ("agenda", "source", "kit_source")}  # noqa: E731
    assert same(after) == same(before) and (after["source"], after["kit_source"]) == ("manager_edit", "model")
