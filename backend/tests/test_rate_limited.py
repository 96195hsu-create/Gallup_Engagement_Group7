"""A used-up GW quota (429 after the retries) is told apart from other failures (OPEN_ITEMS #69). Never calls Azure."""

import json

import httpx
import openai
import pytest

from core.messages import msg, unavailable


def _rate_limit() -> openai.RateLimitError:
    request = httpx.Request("POST", "https://example.invalid")
    return openai.RateLimitError("rate limit", response=httpx.Response(429, request=request), body=None)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda *_: None)


def test_step_screens_name_a_used_up_quota():
    from llm.client import AzureLLM

    llm = AzureLLM.__new__(AzureLLM)  # no client, no key: only the retry logic runs
    llm.deployment = "test"
    calls = []

    def send():
        calls.append(1)
        raise _rate_limit()

    response, error = llm._request(send, lambda r: False)
    assert (response, error, len(calls)) == (None, "RATE_LIMITED", 3)  # first try + 2 retries


def test_chat_names_a_used_up_quota():
    from llm.chat_client import AzureChatLLM, ModelUnavailable, RateLimited

    llm = AzureChatLLM.__new__(AzureChatLLM)
    llm._deployment, llm._effort = "test", "low"

    class Responses:
        def create(self, **_):
            raise _rate_limit()

    llm._client = type("C", (), {"responses": Responses()})()
    with pytest.raises(RateLimited):
        llm.respond(instructions="", items=[], tools=[])
    assert issubclass(RateLimited, ModelUnavailable)  # every place that handled "unavailable" still does


def test_chat_tries_once_more_after_a_timeout():
    import httpx
    import openai

    from llm.chat_client import AzureChatLLM, ModelUnavailable

    llm = AzureChatLLM.__new__(AzureChatLLM)
    llm._deployment, llm._effort = "test", "low"
    calls = []

    class Responses:
        def create(self, **_):
            calls.append(1)
            raise openai.APITimeoutError(request=httpx.Request("POST", "https://example.test"))

    llm._client = type("C", (), {"responses": Responses()})()
    with pytest.raises(ModelUnavailable):
        llm.respond(instructions="", items=[], tools=[])
    assert len(calls) == 2


def test_chat_waits_as_long_as_the_service_asks_but_never_long():
    from llm.chat_client import MAX_WAIT_S, _wait

    def err(value):
        return type("E", (), {"response": type("R", (), {"headers": {"retry-after": value} if value else {}})()})()

    assert _wait(err("7"), 2) == 7 and _wait(err("60"), 2) == MAX_WAIT_S and _wait(err(None), 2) == 2 and _wait(err("x"), 4) == 4


def test_the_runner_passes_the_reason_on_and_logs_it(app_db):
    from agents.schemas import Kit
    from core.agent_runner import run_mode
    from core.db import connect
    from guard.output import GuardContext
    from llm.client import LLMResult, set_llm

    class Limited:
        deployment = "test"

        def structured(self, **_):
            return LLMResult(False, error="RATE_LIMITED", deployment="test")

    set_llm(Limited())
    with connect() as con:
        result = run_mode(con, team_id="T006", agent="coach", mode="generate_kit", schema=Kit, payload={},
                          ctx=GuardContext(mode="generate_kit"))
        logged = con.execute("SELECT guard_result_json FROM agent_calls ORDER BY call_id DESC LIMIT 1").fetchone()[0]
    assert (result.source, result.error) == ("fallback", "RATE_LIMITED")
    assert json.loads(logged)["error"] == "RATE_LIMITED"


def test_the_message_says_it_is_the_usage_limit():
    assert unavailable("RATE_LIMITED") == msg("RATE_LIMITED") and "usage limit" in msg("RATE_LIMITED")
    assert unavailable("MODEL_UNAVAILABLE") == unavailable(None) == msg("MODEL_UNAVAILABLE")


def test_step_1_says_why_the_card_explanations_are_the_template_and_can_redo_them(app_db):
    """User request 2026-11-09: Set goal used to succeed silently when the card explanations fell back."""
    from fastapi.testclient import TestClient

    from api.main import app
    from core.db import connect
    from core.state_machine import run_action
    from llm.client import LLMResult, set_llm

    class Limited:
        deployment = "test"

        def structured(self, **_):
            return LLMResult(False, error="RATE_LIMITED", deployment="test")

    client = TestClient(app)
    set_llm(Limited())
    try:
        with connect() as con:
            r = run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        assert r.ok and r.message == msg("RATE_LIMITED")
        results = client.get("/api/teams/T006/results").json()
        assert results["cards_notice"] == msg("RATE_LIMITED")
        assert all(c["why_source"] == "fallback" for c in results["cards"])

        set_llm(None)  # the model is still unavailable, for another reason
        with connect() as con:
            redo = run_action(con, "T006", "redo_cards", {})
            assert redo.ok and redo.message == msg("MODEL_UNAVAILABLE")
            assert con.execute("SELECT COUNT(*) FROM drafts WHERE kind='cards'").fetchone()[0] == 2  # a new version
            assert con.execute("SELECT step FROM cycles WHERE team_id='T006'").fetchone()[0] == 1  # the step stays
        assert client.get("/api/teams/T006/results").json()["cards_notice"] == msg("MODEL_UNAVAILABLE")
    finally:
        set_llm(None)
