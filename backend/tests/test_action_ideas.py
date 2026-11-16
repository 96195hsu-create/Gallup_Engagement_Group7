"""Step 5, Find action ideas from Gallup (2026-11-16): ideas for the focus items, each from a passage about that item,
saved as a draft and offered as options in each commitment's Action field. They are never commitments by themselves,
the step does not change, and the same focus items reuse the saved ideas. FakeLLM only."""

import json

import pytest

from core.db import connect
from core.messages import msg
from core.state_machine import active_cycle, run_action
from llm.client import FakeLLM, set_llm


def _passages(monkeypatch):
    import rag.retriever as retriever

    def search(query, item_id=None, k=3, **kw):
        return [{"chunk_id": f"d03-p2-{item_id}", "doc": "d03", "title": "Outline", "page_or_section": 2,
                 "item_ids": [item_id], "text": f"Questions about {item_id}: what would help you share ideas?"}]
    monkeypatch.setattr(retriever, "search", search)


def _at_step_5(con):
    cid = active_cycle(con, "T006")["cycle_id"]
    run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
    con.execute("UPDATE cycles SET step=3 WHERE cycle_id=?", (cid,))
    return cid


WHY = "Gives everyone a turn to be heard"


def _ideas(*rows):
    return json.dumps({"ideas": [{"item_id": r[0], "text": r[1], "citation_ids": r[2], "why": r[3] if len(r) > 3 else WHY}
                                 for r in rows], "citation_ids": []})


def test_ideas_are_saved_as_options_and_change_nothing_else(app_db, monkeypatch):
    _passages(monkeypatch)
    calls = []
    set_llm(FakeLLM({"ActionIdeas": lambda inp: calls.append(inp) or _ideas(
        ("Q07", "Ask the team what would help them share ideas", ["d03-p2-Q07"]))}))
    try:
        with connect() as con:
            cid = _at_step_5(con)
            r = run_action(con, "T006", "suggest_action_ideas", {"focus_items": ["Q07"]})
            again = run_action(con, "T006", "suggest_action_ideas", {"focus_items": ["Q07"]})
            from api.views import meeting
            view = meeting(con, "T006")
            step = con.execute("SELECT step FROM cycles WHERE cycle_id=?", (cid,)).fetchone()[0]
            commitments = con.execute("SELECT COUNT(*) FROM commitments WHERE cycle_id=?", (cid,)).fetchone()[0]
    finally:
        set_llm(None)
    assert r.ok and again.ok and len(calls) == 1  # the same focus items reuse the saved ideas
    assert view["action_ideas"]["ideas"] == [{"item_id": "Q07", "text": "Ask the team what would help them share ideas",
                                              "why": WHY, "source": {"title": "Outline", "page": 2}}]
    assert step == 3 and commitments == 0


@pytest.mark.parametrize("bad", [
    ("Q07", "Ask the team about ideas", []),                       # no passage
    ("Q07", "Ask the team about ideas", ["d01-p1-1"]),             # a passage that was not retrieved
    ("Q02", "Fix the request form", ["d03-p2-Q07"]),               # not a focus item
    ("Q07", " ".join(["word"] * 20), ["d03-p2-Q07"]),              # too long
    ("Q07", "Ask the team about ideas", ["d03-p2-Q07"], " ".join(["word"] * 13)),  # a why that is too long
    ("Q07", "Ask the team about ideas", ["d03-p2-Q07"], "This will raise the score"),  # a why that promises a score
])
def test_an_idea_without_its_own_passage_is_refused(app_db, monkeypatch, bad):
    _passages(monkeypatch)
    set_llm(FakeLLM({"ActionIdeas": _ideas(bad)}))
    try:
        with connect() as con:
            _at_step_5(con)
            r = run_action(con, "T006", "suggest_action_ideas", {"focus_items": ["Q07"]})
            from api.views import meeting
            ideas = meeting(con, "T006")["action_ideas"]["ideas"]
    finally:
        set_llm(None)
    assert r.ok and ideas == [] and r.message  # the manager is told; nothing unsupported is offered


def test_focus_items_are_needed_first(app_db):
    with connect() as con:
        _at_step_5(con)
        r = run_action(con, "T006", "suggest_action_ideas", {"focus_items": []})
    assert not r.ok and "items the team will improve" in r.message


def test_no_ideas_found_says_so(app_db, monkeypatch):
    _passages(monkeypatch)
    set_llm(FakeLLM({"ActionIdeas": _ideas()}))
    try:
        with connect() as con:
            _at_step_5(con)
            r = run_action(con, "T006", "suggest_action_ideas", {"focus_items": ["Q07"]})
    finally:
        set_llm(None)
    assert r.message == msg("IDEAS_NONE")


def test_ideas_saved_before_they_had_a_why_are_asked_again(app_db, monkeypatch):
    """Ideas saved by prompt v2 have no `why`; the same focus items ask once more instead of reusing them."""
    from core.records import new_draft

    _passages(monkeypatch)
    calls = []
    set_llm(FakeLLM({"ActionIdeas": lambda inp: calls.append(inp) or _ideas(
        ("Q07", "Ask the team what would help them share ideas", ["d03-p2-Q07"]))}))
    try:
        with connect() as con:
            cid = _at_step_5(con)
            new_draft(con, cid, "action_ideas", "model", json.dumps({"focus_items": ["Q07"], "ideas": [
                {"item_id": "Q07", "text": "Old idea", "source": None}]}), {})
            r = run_action(con, "T006", "suggest_action_ideas", {"focus_items": ["Q07"]})
            from api.views import meeting
            ideas = meeting(con, "T006")["action_ideas"]["ideas"]
    finally:
        set_llm(None)
    assert r.ok and len(calls) == 1 and ideas[0]["why"] == WHY
