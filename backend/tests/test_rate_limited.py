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
