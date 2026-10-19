"""Runs model-requested tools for the session (SPEC 8, AGENTS rule 4).

Tool schemas shown to a model never include team_id or cycle_id. The executor takes them
from the Session and silently ignores them if a model sends them anyway.
"""

from __future__ import annotations

import re
from typing import Any, Callable

from tools import model_tools as mt
from tools.model_tools import Session

ITEM_ID = {"type": "string", "pattern": "^Q(0[0-9]|1[0-2])$"}
LEVEL = {"type": "string", "enum": ["basic", "individual", "teamwork", "growth"]}

# Function-tool definitions for the Responses API. No team_id / cycle_id anywhere.
TOOL_SCHEMAS: dict[str, dict] = {
    "get_item_view": {"item_id": ITEM_ID},
    "get_level_view": {"level": LEVEL},
    "get_goal_view": {},
    "get_q12_item": {"item_id": ITEM_ID},
    "read_decision_history": {"item_id": ITEM_ID},
    "search_gallup_docs": {"query": {"type": "string"}, "item_id": ITEM_ID, "level": LEVEL,
                           "doc": {"type": "string", "enum": ["d01_hierarchy", "d02_interpreting", "d03_outline", "d04_five_signs"]}},
    "get_commitments": {"status": {"type": "string", "enum": ["open", "done", "partial", "not_done"]}},
}
REQUIRED = {"get_item_view": ["item_id"], "get_level_view": ["level"], "get_q12_item": ["item_id"],
            "search_gallup_docs": ["query"]}

_IMPL: dict[str, Callable[..., Any]] = {
    "get_item_view": mt.get_item_view,
    "get_level_view": mt.get_level_view,
    "get_goal_view": mt.get_goal_view,
    "get_q12_item": mt.get_q12_item,
    "read_decision_history": mt.read_history,
    "search_gallup_docs": mt.search_gallup_docs,
    "get_commitments": mt.get_commitments,
}

SESSION_KEYS = {"team_id", "cycle_id"}


def tool_definitions(names: list[str]) -> list[dict]:
    return [{"type": "function", "name": n, "parameters": {
        "type": "object", "properties": TOOL_SCHEMAS[n], "required": REQUIRED.get(n, []),
        "additionalProperties": False}} for n in names]


class ToolError(ValueError):
    pass


def execute(name: str, args: dict, session: Session) -> Any:
    if name not in _IMPL:
        raise ToolError(f"unknown tool {name}")
    args = {k: v for k, v in (args or {}).items() if k not in SESSION_KEYS}  # rule 4: ignored
    allowed = TOOL_SCHEMAS[name]
    unknown = set(args) - set(allowed)
    if unknown:
        raise ToolError(f"unknown arguments {sorted(unknown)}")
    for key in REQUIRED.get(name, []):
        if args.get(key) in (None, ""):
            raise ToolError(f"missing {key}")
    if "item_id" in args and args["item_id"] is not None and not re.fullmatch(ITEM_ID["pattern"], args["item_id"]):
        raise ToolError("invalid item_id")
    if session.results is not None and session.results.hidden and name in ("get_item_view", "get_level_view"):
        raise ToolError("results are hidden for this team")  # MIN_N: no results reach a model
    return _IMPL[name](session, **args)
