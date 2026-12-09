"""Runs one agent mode for code (SPEC 7, 9.2, 10).

model call -> Pydantic validation -> output guard -> one retry with the failure reasons ->
fallback (None). Every attempt is logged in agent_calls, without the key or the endpoint.

This is code, not an agent: agents (agents/*.py) never touch the database. Code builds
their inputs, hands them a `ModeCall`, and writes any draft from what they return.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Callable, TypeVar

from pydantic import BaseModel

import config
from guard.output import GuardContext, validate_output
from llm.client import get_llm
from llm.prompt_loader import load_prompt

T = TypeVar("T", bound=BaseModel)


@dataclass
class ModeResult:
    output: BaseModel | None  # None -> the caller uses the mode's fallback
    source: str               # "model" | "fallback"
    error: str | None = None  # MODEL_UNAVAILABLE | RATE_LIMITED | CONTENT_FILTERED | GUARD_FAILED


# What an agent receives from code: call(agent, mode, schema, payload, ctx) -> ModeResult
ModeCall = Callable[[str, str, type[BaseModel], dict, GuardContext], ModeResult]


def mode_caller(con: sqlite3.Connection, team_id: str) -> ModeCall:
    """A ModeCall bound to the session team; it logs every attempt in agent_calls."""

    def call(agent: str, mode: str, schema: type[T], payload: dict, ctx: GuardContext) -> ModeResult:
        return run_mode(con, team_id=team_id, agent=agent, mode=mode, schema=schema, payload=payload, ctx=ctx)

    return call


def run_mode(con: sqlite3.Connection, *, team_id: str, agent: str, mode: str, schema: type[T],
             payload: dict, ctx: GuardContext) -> ModeResult:
    llm = get_llm()
    version, instructions = load_prompt(agent, mode)
    if llm is None:
        _log(con, team_id, agent, mode, version, "none", payload, None, {"error": "MODEL_UNAVAILABLE"})
        return ModeResult(None, "fallback", "MODEL_UNAVAILABLE")

    ctx.canary = ctx.canary or config.CANARY
    user_input = json.dumps(payload, default=str)
    failures: list[str] = []
    for attempt in range(config.MAX_GUARD_RETRIES + 1):
        text = user_input if not failures else (
            user_input + "\n\nYour previous answer failed these checks; fix them:\n- " + "\n- ".join(failures))
        result = llm.structured(instructions=instructions, input=text, schema=schema)
        if not result.ok:
            _log(con, team_id, agent, mode, version, llm.deployment, payload, result.raw,
                 {"error": result.error, "attempt": attempt, **({"cut_off": True} if result.cut_off else {})}, result)
            if result.error in ("CONTENT_FILTERED", "RATE_LIMITED"):
                return ModeResult(None, "fallback", result.error)
            if result.error in ("MODEL_UNAVAILABLE", "AUTH_ERROR", "DEPLOYMENT_NOT_FOUND"):
                return ModeResult(None, "fallback", "MODEL_UNAVAILABLE")
            failures = ["The output was not valid JSON for the schema."]
            continue
        guard = validate_output(result.output, ctx)
        _log(con, team_id, agent, mode, version, llm.deployment, payload, result.output.model_dump_json(),
             {"ok": guard.ok, "failures": guard.failures, "attempt": attempt}, result)
        if guard.ok:
            return ModeResult(result.output, "model")
        failures = guard.failures
    return ModeResult(None, "fallback", "GUARD_FAILED")


def _log(con, team_id, agent, mode, version, deployment, payload, output, guard, result=None) -> None:
    """One attempt, with its tokens (AGENTS: log tokens for every call)."""
    con.execute(
        "INSERT INTO agent_calls (ts, team_id, agent, mode, prompt_version, deployment, input_json, "
        "output_json, guard_result_json, latency_ms, tokens_in, tokens_out) "
        "VALUES (datetime('now'),?,?,?,?,?,?,?,?,?,?,?)",
        (team_id, agent, mode, version, deployment, json.dumps(payload, default=str), output, json.dumps(guard),
         getattr(result, "latency_ms", 0), getattr(result, "tokens_in", None), getattr(result, "tokens_out", None)),
    )
