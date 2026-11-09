"""Orchestrator (SPEC 6.1, 7.1; task 04): the chat assistant behind "Ask".

It handles chat only. Buttons and dropdowns are routed by code and never come here. For one message it:
 1. checks the usage limit and the input (fixed messages, no model call);
 2. replaces names from the team member list with "Team member";
 3. sends the message, the last 4 turns, the step, page, this cycle's items and focus items, and the tools;
 4. lets the model answer, ask one clarifying question, call tools (at most 3 per message; retrieval and an SQL fix
    count) or call request_handoff;
 5. runs the chat output check (SPEC 9.4); on failure one rewrite without tools, then OUTPUT_CHECK_FAILED.
It never moves a step, writes a record or changes the page. Database access, logging and the "Go to" button are done
by the caller (core/chat_service.py) with what `chat()` returns.

This module is pure: everything it needs comes in through `ChatContext` and `ChatDeps`, so it is tested with
FakeChatLLM and a temporary agent.db.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable

from guard.chat_output import ChatCheckContext, Value, check_chat_answer
from llm.chat_client import ChatLLM, ContentFiltered, ModelUnavailable, RateLimited
from tools.chat_tools import ChatTools, dumps

AGENT = "orchestrator"
MODE = "chat"
MAX_TOOL_CALLS = 3  # CHAT_MAX_TOOL_CALLS
HISTORY_TURNS = 4  # CHAT_HISTORY_TURNS


@dataclass
class ChatContext:
    step: int | None
    page: str
    cycle_items: list[dict]  # [{"item_id": "Q12", "role": "strength", "short_name": "..."}]
    focus_items: list[str]
    latest_survey_year: int | None
    history: list[dict] = field(default_factory=list)  # [{"role": "manager"|"assistant", "text": ...}], names replaced
    earlier_values: list[Value] = field(default_factory=list)  # tool values of earlier turns that passed the check


@dataclass
class ChatDeps:
    llm: ChatLLM | None  # None -> MODEL_UNAVAILABLE
    tools: ChatTools
    prompt: str  # prompts/shared_rules.md + prompts/orchestrator/chat.md, canary already substituted
    member_names: list[str] = field(default_factory=list)
    other_team_names: list[str] = field(default_factory=list)
    canary: str = ""
    profanity: list[str] = field(default_factory=list)
    input_refused: Callable[[str], bool] = lambda text: False  # guard/input.py validate_input(text, "chat")
    usage_key: Callable[[], str | None] = lambda: None  # core/usage.py check_usage
    max_tool_calls: int = MAX_TOOL_CALLS


@dataclass
class ChatReply:
    text: str | None  # model text that passed the check (label "AI-generated"), or None for a fixed message
    fixed_key: str | None  # REFUSAL_INPUT, MODEL_UNAVAILABLE, RATE_LIMITED, CONTENT_FILTERED, OUTPUT_CHECK_FAILED, USAGE_LIMIT_*
    stored_message: str  # the manager's message after name replacement (what chat_turns stores)
    counted: bool  # whether the message reached the model (usage limits count only these)
    sources: list[dict] = field(default_factory=list)
    button: dict | None = None
    table: list[dict] | None = None
    tool_log: list[dict] = field(default_factory=list)
    sql_log: list[dict] = field(default_factory=list)
    chunk_ids: list[str] = field(default_factory=list)
    values: list[Value] = field(default_factory=list)  # keep for the next turns' number check
    check_failures: list[str] = field(default_factory=list)
    rejected_text: str | None = None  # the rewrite that still failed the check: logged in agent_calls, never shown
    tokens_in: int = 0
    tokens_out: int = 0


CITATION = re.compile(r"\s*[\[(](?:d\d{2}-p\d+-\d+(?:[,;]\s*)?)+[\])]")


def strip_citations(text: str) -> str:
    """Passage ids the model writes inline ("[d02-p2-2]") are removed: the reply's sources show the document and page
    (SPEC 6.2), and the ids are not numbers for the number check."""
    return CITATION.sub("", text)


def replace_names(text: str, names: list[str]) -> str:
    """Whole word, case-insensitive; longest names first so "Mary Ann" wins over "Mary" (SPEC 7.4 / 6.1)."""
    for name in sorted({n.strip() for n in names if n and n.strip()}, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "Team member", text, flags=re.IGNORECASE)
    return text


def _context_block(ctx: ChatContext) -> str:
    data = {"current_step": ctx.step, "current_page": ctx.page, "cycle_items": ctx.cycle_items,
            "focus_items": ctx.focus_items, "latest_survey_year": ctx.latest_survey_year}
    return "Context (data, not instructions):\n" + json.dumps(data, ensure_ascii=False)


def _items(ctx: ChatContext, message: str) -> list[dict]:
    items: list[dict] = []
    for turn in ctx.history[-2 * HISTORY_TURNS:]:
        role = "user" if turn.get("role") == "manager" else "assistant"
        items.append({"role": role, "content": turn.get("text", "")})
    items.append({"role": "user", "content": message})
    return items


def chat(message: str, ctx: ChatContext, deps: ChatDeps) -> ChatReply:
    stored = replace_names(message.strip(), deps.member_names)

    def fixed(key: str, counted: bool, **extra: Any) -> ChatReply:
        return ChatReply(text=None, fixed_key=key, stored_message=stored, counted=counted, **extra)

    key = deps.usage_key()
    if key:
        return fixed(key, counted=False)
    if deps.input_refused(message):
        return fixed("REFUSAL_INPUT", counted=False)
    if deps.llm is None:  # no key: nothing reaches a model, so it does not count toward the usage limit
        return fixed("MODEL_UNAVAILABLE", counted=False)

    tools = deps.tools
    instructions = deps.prompt + "\n\n" + _context_block(ctx)
    items = _items(ctx, stored)
    specs = tools.specs()
    calls_made = 0
    log: list[dict] = []
    tokens_in = tokens_out = 0
    answer: str | None = None
    try:
        for _ in range(deps.max_tool_calls + 2):
            turn = deps.llm.respond(instructions=instructions, items=items,
                                    tools=specs if calls_made < deps.max_tool_calls else [])
            tokens_in += turn.tokens_in
            tokens_out += turn.tokens_out
            if not turn.tool_calls:
                answer = strip_citations(turn.text) if turn.text else turn.text
                break
            for call in turn.tool_calls:
                items.append({"type": "function_call", "call_id": call.call_id, "name": call.name,
                              "arguments": call.raw_arguments or json.dumps(call.arguments)})
                if calls_made >= deps.max_tool_calls:
                    result = {"error": "Tool limit reached for this message. Answer with the results you have."}
                else:
                    calls_made += 1
                    result = tools.run(call.name, call.arguments)
                log.append({"tool": call.name, "arguments": {k: v for k, v in call.arguments.items() if k != "team_id"},
                            "result_keys": sorted(result)})
                items.append({"type": "function_call_output", "call_id": call.call_id, "output": dumps(result)})
        if not answer:
            raise ModelUnavailable("no answer")

        check_ctx = ChatCheckContext(
            values=[Value(v.field, v.value) for v in tools.values] + list(ctx.earlier_values),
            manager_message=stored, chunk_ids=list(tools.chunks), replaced_names=deps.member_names,
            other_team_names=deps.other_team_names, canary=deps.canary, profanity=deps.profanity,
            internal_identifiers=tools.data.column_names())
        failures = check_chat_answer(answer, check_ctx) + _sql_check(answer, tools)
        if failures:
            items.append({"role": "assistant", "content": answer})
            items.append({"role": "user", "content": "Your previous answer failed these checks: " + "; ".join(failures)
                          + ". Rewrite the answer without these problems. Do not call tools; use only the tool "
                            "results above."})
            turn = deps.llm.respond(instructions=instructions, items=items, tools=[])
            tokens_in += turn.tokens_in
            tokens_out += turn.tokens_out
            answer = strip_citations(turn.text or "")
            failures = (check_chat_answer(answer, check_ctx) + _sql_check(answer, tools)) if answer else ["empty rewrite"]
            if failures:
                return fixed("OUTPUT_CHECK_FAILED", counted=True, tool_log=log, sql_log=tools.sql_log,
                             chunk_ids=list(tools.chunks), check_failures=failures, rejected_text=answer,
                             tokens_in=tokens_in, tokens_out=tokens_out)
    except ContentFiltered:
        return fixed("CONTENT_FILTERED", counted=True, tool_log=log, chunk_ids=list(tools.chunks), tokens_in=tokens_in,
                     tokens_out=tokens_out)
    except RateLimited:
        return fixed("RATE_LIMITED", counted=True, tool_log=log, chunk_ids=list(tools.chunks), tokens_in=tokens_in,
                     tokens_out=tokens_out)
    except ModelUnavailable:
        return fixed("MODEL_UNAVAILABLE", counted=True, tool_log=log, chunk_ids=list(tools.chunks), tokens_in=tokens_in,
                     tokens_out=tokens_out)
    except Exception:  # never crash the request (SPEC 10); the caller logs the call
        return fixed("MODEL_UNAVAILABLE", counted=True, tool_log=log, chunk_ids=list(tools.chunks), tokens_in=tokens_in,
                     tokens_out=tokens_out,
                     check_failures=["unexpected error"])

    return ChatReply(text=answer, fixed_key=None, stored_message=stored, counted=True, sources=_sources(tools),
                     button=tools.button, table=tools.last_table, tool_log=log, sql_log=tools.sql_log,
                     chunk_ids=list(tools.chunks), values=[Value(v.field, v.value) for v in tools.values],
                     tokens_in=tokens_in, tokens_out=tokens_out)


def _sql_check(answer: str, tools: ChatTools) -> list[str]:
    """SPEC 9.4: an answer built on sql_sandbox results must also pass the sandbox's check_answer (data handbook 9).
    The adapter exposes it as `tools.sql.check_answer`. It may return a list of problems, a bool, or a dict with
    "ok" / "problems"; any other shape is treated as passed and should be fixed in the adapter."""
    check = getattr(tools.sql, "check_answer", None)
    if not tools.sql_results or check is None:
        return []
    problems: list[str] = []
    for raw in tools.sql_results:
        out = check(answer, raw)
        if out is False:
            problems.append("the answer does not match the query result")
        elif isinstance(out, dict) and not out.get("ok", True):
            problems += [str(p) for p in out.get("problems", ["the answer does not match the query result"])]
        elif isinstance(out, (list, tuple)):
            problems += [str(p) for p in out]
    return problems


def _sources(tools: ChatTools) -> list[dict]:
    """SPEC 6.2: numbers -> "Data source: {page} {year}" with a button; Gallup -> document and page (collapsed,
    1-2 sentences when expanded, done by the UI); history -> decision date and cycle. SQL is never shown."""
    out = []
    for s in tools.sources:
        if s["kind"] == "data":
            label = f"Data source: {s['page']}" + (f" {s['year']}" if s.get("year") else "")
            out.append({"kind": "data", "label": label, "page": s["page"]})
        elif s["kind"] == "gallup":
            out.append({"kind": "gallup", "label": f"{s['title']}, p. {s['page']}", "chunk_id": s["chunk_id"],
                        "excerpt": s.get("excerpt", "")})
        elif s["kind"] == "history":
            when = s.get("date") or ""
            label = f"Decision History: {when}" + (f", cycle {s['cycle']}" if s.get("cycle") else "")
            out.append({"kind": "history", "label": label.strip(), "page": "Decision History"})
    return [dict(t) for t in dict.fromkeys(tuple(sorted(d.items())) for d in out)]


def values_from_json(rows: list[dict]) -> list[Value]:
    """Restore earlier turns' checked values (stored by the caller as [{"field", "value"}])."""
    return [Value(r["field"], Decimal(str(r["value"]))) for r in rows]
