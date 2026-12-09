"""The step-mode model client: output limits per answer and what a failed call leaves in agent_calls (2026-12-09:
the meeting kit failed once on two computers with INVALID_OUTPUT and nothing logged said why). Never calls Azure."""

import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

import config
from agents.schemas import Kit
from llm.client import AzureLLM, LLMResult, set_llm


class Small(BaseModel):
    ok: int


def _llm(response):
    sent = []
    llm = AzureLLM.__new__(AzureLLM)
    llm.deployment = "test"

    def create(**kwargs):
        sent.append(kwargs)
        return response

    llm._client = SimpleNamespace(responses=SimpleNamespace(create=create))
    return llm, sent


def _response(text, reason=None, tokens=(900, 1600)):
    return SimpleNamespace(output_text=text, status="incomplete" if reason else "completed",
                           incomplete_details=SimpleNamespace(reason=reason) if reason else None,
                           usage=SimpleNamespace(input_tokens=tokens[0], output_tokens=tokens[1]))


def test_the_kit_may_write_more_than_the_other_answers_and_none_gets_less_than_1600():
    llm, sent = _llm(_response('{"ok": 1'))
    llm.structured(instructions="i", input="x", schema=Kit)
    llm.structured(instructions="i", input="x", schema=Small)
    assert [s["max_output_tokens"] for s in sent] == [config.max_output_tokens("Kit"), config.MAX_OUTPUT_TOKENS]
    assert config.max_output_tokens("Kit") > config.MAX_OUTPUT_TOKENS == 1600
    assert min(config.MAX_OUTPUT_TOKENS_BY_SCHEMA.values()) >= config.MAX_OUTPUT_TOKENS  # the guide: never lower


def test_an_answer_cut_off_at_the_limit_says_so_and_keeps_its_tokens():
    llm, _ = _llm(_response('{"goal_framing": "Use this', reason="max_output_tokens"))
    result = llm.structured(instructions="i", input="x", schema=Kit)
    assert (result.ok, result.error, result.cut_off) == (False, "INVALID_OUTPUT", True)
    assert (result.tokens_in, result.tokens_out, result.raw) == (900, 1600, '{"goal_framing": "Use this')


def test_a_failed_attempt_is_logged_with_its_tokens_and_whether_it_was_cut_off(app_db):
    from core.agent_runner import run_mode
    from core.db import connect
    from guard.output import GuardContext

    class CutOff:
        deployment = "test"

        def structured(self, **_):
            return LLMResult(False, raw='{"goal', error="INVALID_OUTPUT", deployment="test", tokens_in=900,
                             tokens_out=1600, cut_off=True)

    set_llm(CutOff())
    try:
        with connect() as con:
            run_mode(con, team_id="T006", agent="coach", mode="generate_kit", schema=Kit, payload={},
                     ctx=GuardContext(mode="generate_kit"))
            rows = con.execute("SELECT guard_result_json, tokens_in, tokens_out FROM agent_calls "
                               "WHERE mode='generate_kit' ORDER BY call_id DESC LIMIT 2").fetchall()
    finally:
        set_llm(None)
    assert [(json.loads(g), i, o) for g, i, o in rows] == [
        ({"error": "INVALID_OUTPUT", "attempt": a, "cut_off": True}, 900, 1600) for a in (1, 0)]


@pytest.mark.parametrize("reason", [None, "content_filter"])
def test_a_whole_answer_is_not_called_cut_off(reason):
    llm, _ = _llm(_response('{"ok": 1}', reason=reason))
    result = llm.structured(instructions="i", input="x", schema=Small)
    assert result.cut_off is False
