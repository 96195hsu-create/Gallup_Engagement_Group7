"""P5 gate for the built modes: valid output accepted; bad output -> one retry -> fallback; all logged."""

import json
import sqlite3

from fastapi.testclient import TestClient

from api.main import app
from core.messages import msg
from llm import client as llm_client
from llm.client import FakeLLM

api = TestClient(app)

GOOD_CARDS = None


def _picks() -> tuple[str, ...]:
    """T006's three picks as the code ranks them from app.db (the expected 13.2 values are tested separately)."""
    from core.db import connect
    from core.results import team_results
    from tools.ranking import rank_items

    with connect() as con:
        r = rank_items(list(team_results(con, "T006", "2026-Annual").items.values()), "2026-Annual")
    return (r.strength.item_id, *[p.item_id for p in r.opportunities])


def _cards(why: str, items=None) -> str:
    items = items or _picks()
    roles = ["strength", "opportunity", "opportunity"]
    return json.dumps({"cards": [{"item_id": i, "role": r, "why": why, "goal_context": None,
                                  "goal_context_citation_ids": [], "past_actions_summary": None}
                                 for i, r in zip(items, roles)],
                       # SPEC 7.2 (Results Analysis handoff): the model also explains the rule once
                       "explanation": {"text": "Each item is ranked by its mean and its percentile, equally."},
                       "citation_ids": []})


def _drafts(db):
    return sqlite3.connect(db).execute("SELECT source, json FROM drafts WHERE kind='cards'").fetchall()


def test_card_rationales_valid_output_is_used(app_db):
    llm_client.set_llm(FakeLLM({"Cards": _cards("It has the best combined rank.")}))
    api.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    (source, body), = _drafts(app_db)
    assert source == "model" and "best combined rank" in body
    llm_client.set_llm(None)


def test_card_rationales_bad_output_retries_then_falls_back(app_db):
    fake = FakeLLM({"Cards": [_cards("Q02 fell to 4.21 because of shift changes."), _cards("It led to turnover.")]})
    llm_client.set_llm(fake)
    api.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    (source, body), = _drafts(app_db)
    assert source == "fallback" and msg("CARD_FALLBACK") in body
    assert len(json.loads(body)["cards"]) == 3  # the fallback still shows the three picks (never an empty Step 1)
    calls = sqlite3.connect(app_db).execute("SELECT guard_result_json FROM agent_calls WHERE mode='card_rationales'").fetchall()
    assert len(calls) == 2 and all(not json.loads(c[0])["ok"] for c in calls)
    assert "Your previous answer failed these checks" in fake.calls[1][1]
    llm_client.set_llm(None)


def test_card_rationales_wrong_items_rejected(app_db):
    llm_client.set_llm(FakeLLM({"Cards": [_cards("Fine.", ("Q01", "Q02", "Q03"))] * 2}))
    api.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    assert _drafts(app_db)[0][0] == "fallback"
    llm_client.set_llm(None)


def test_card_explanation_reaches_the_page_and_not_in_the_fallback(app_db):
    """SPEC 6.6: "Why these three?" shows the model's explanation (AI draft); the fallback has none."""
    llm_client.set_llm(FakeLLM({"Cards": _cards("It has the best combined rank.")}))
    api.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    assert api.get("/api/teams/T006/results").json()["explanation"].startswith("Each item is ranked")
    llm_client.set_llm(None)


def test_no_explanation_in_the_fallback(app_db, no_llm):
    api.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    assert api.get("/api/teams/T006/results").json()["explanation"] is None
