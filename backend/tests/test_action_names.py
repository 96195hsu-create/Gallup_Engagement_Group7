"""Step 5, Suggest names (user request 2026-11-22): the system names each commitment so the manager only chooses.
One click asks the Plan & Follow-up agent for 2 short names per commitment; without the model, code names it from its
own words. Saved as an `action_names` draft; nothing else changes. FakeLLM only."""

import json

from core.db import connect
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm

ROWS = [{"text": "Keep an idea log from each huddle and post what happened to every idea", "item_id": "Q07"},
        {"text": "List the faulty headsets and send the list to IT", "item_id": None}]


def _at_step_5(con):
    cid = active_cycle(con, "T006")["cycle_id"]
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    con.execute("UPDATE cycles SET step=3 WHERE cycle_id=?", (cid,))
    return cid


def _saved(con, cid):
    row = con.execute("SELECT source, json FROM drafts WHERE cycle_id=? AND kind='action_names' ORDER BY draft_id DESC LIMIT 1",
                      (cid,)).fetchone()
    return row["source"], json.loads(row["json"])["names"]


def test_two_short_names_per_commitment_are_saved(app_db):
    answer = {"names": [{"index": 0, "options": ["Huddle idea log", "Idea follow-up board"]},
                        {"index": 1, "options": ["Headset fix list", "Report faulty headsets"]}], "citation_ids": []}
    set_llm(FakeLLM({"ActionNames": json.dumps(answer)}))
    try:
        with connect() as con:
            cid = _at_step_5(con)
            step = active_cycle(con, "T006")["step"]
            assert run_action(con, "T006", "suggest_action_names", {"commitments": ROWS}).ok
            source, names = _saved(con, cid)
            assert active_cycle(con, "T006")["step"] == step
    finally:
        set_llm(None)
    assert source == "model"
    assert names == {ROWS[0]["text"]: ["Huddle idea log", "Idea follow-up board"], ROWS[1]["text"]: ["Headset fix list", "Report faulty headsets"]}


def test_a_long_name_fails_the_check_and_code_names_it_instead(app_db):
    answer = {"names": [{"index": 0, "options": ["A name that is much too long to be a name"]}], "citation_ids": []}
    set_llm(FakeLLM({"ActionNames": json.dumps(answer)}))
    try:
        with connect() as con:
            cid = _at_step_5(con)
            assert run_action(con, "T006", "suggest_action_names", {"commitments": ROWS[:1]}).ok
            source, names = _saved(con, cid)
    finally:
        set_llm(None)
    assert source == "fallback" and names[ROWS[0]["text"]] == ["Keep An Idea Log"]


def test_without_the_model_each_commitment_still_gets_a_name(app_db, no_llm):
    with connect() as con:
        cid = _at_step_5(con)
        assert run_action(con, "T006", "suggest_action_names", {"commitments": ROWS}).ok
        source, names = _saved(con, cid)
    assert source == "fallback" and names[ROWS[1]["text"]] == ["List The Faulty Headsets"]
    with connect() as con:
        assert not run_action(con, "T006", "suggest_action_names", {"commitments": []}).ok
