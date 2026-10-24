"""Orchestrator (SPEC v1.7 7.1): the `chat` mode, chat only. Buttons are routed by code straight to the specialists.

The model answers, asks one clarifying question, calls tools or asks code to hand off (`request_handoff`). Code runs
every tool (`run_tool`, bound to the session team) and stops tool use after CHAT_MAX_TOOL_CALLS calls. The agent never
touches a database, never moves a step and never writes a record.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import config
from llm.client import LLM, ChatStep


@dataclass
class ChatTurn:
    text: str | None                                   # None -> the caller shows a fixed message
    error: str | None = None                           # MODEL_UNAVAILABLE | CONTENT_FILTERED
    steps: list[ChatStep] = field(default_factory=list)  # every model call, for agent_calls
    transcript: list = field(default_factory=list)     # the model input so far, reused for a rewrite


def answer(llm: LLM, *, instructions: str, tools: list[dict], history: list[dict], context: dict, message: str,
           run_tool: Callable[[str, dict], Any]) -> ChatTurn:
    """One manager message -> one answer text, after at most CHAT_MAX_TOOL_CALLS tool calls."""
    transcript: list = [*history, {"role": "user", "content": (
        f"Context from the app: {json.dumps(context)}\n\nManager's message:\n{message}")}]
    turn = ChatTurn(None, transcript=transcript)
    used = 0
    for _ in range(config.CHAT_MAX_TOOL_CALLS + 2):
        step = llm.chat(instructions=instructions, input=transcript, tools=tools,
                        allow_tools=used < config.CHAT_MAX_TOOL_CALLS)
        turn.steps.append(step)
        if not step.ok:
            turn.error = "CONTENT_FILTERED" if step.error == "CONTENT_FILTERED" else "MODEL_UNAVAILABLE"
            return turn
        if not step.tool_calls:
            turn.text = (step.text or "").strip() or None
            turn.error = None if turn.text else "MODEL_UNAVAILABLE"
            return turn
        transcript.extend(step.output_items)
        for call in step.tool_calls:
            if used >= config.CHAT_MAX_TOOL_CALLS:
                output: Any = {"error": "Tool limit reached for this message. Answer with what you have."}
            else:
                used += 1
                try:
                    args = json.loads(call["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = None
                output = run_tool(call["name"], args) if isinstance(args, dict) else {"error": "arguments are not JSON"}
            transcript.append({"type": "function_call_output", "call_id": call["call_id"],
                               "output": json.dumps(output, default=str, ensure_ascii=False)})
    turn.error = "MODEL_UNAVAILABLE"  # still calling tools after it was told to answer
    return turn


def rewrite(llm: LLM, *, instructions: str, tools: list[dict], turn: ChatTurn, failures: list[str]) -> ChatTurn:
    """The one rewrite after a failed output check (SPEC 9.4). No new tool calls."""
    transcript = [*turn.transcript, {"role": "assistant", "content": turn.text or ""},
                  {"role": "user", "content": "Your answer failed these checks. Rewrite it so it passes, using only "
                                              "the tool results above:\n- " + "\n- ".join(failures)}]
    step = llm.chat(instructions=instructions, input=transcript, tools=tools, allow_tools=False)
    out = ChatTurn(None, steps=[step], transcript=transcript)
    if not step.ok:
        out.error = "CONTENT_FILTERED" if step.error == "CONTENT_FILTERED" else "MODEL_UNAVAILABLE"
    elif step.tool_calls or not (step.text or "").strip():
        out.error = "OUTPUT_CHECK_FAILED"
    else:
        out.text = step.text.strip()
    return out
