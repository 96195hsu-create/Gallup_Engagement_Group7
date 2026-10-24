"""Runs the Orchestrator's chat tools for the session (SPEC v1.7 8.2, 8.3; task 04 section 4; AGENTS rule 4).

Tool schemas shown to the model never include team_id or cycle_id. The executor takes the team from the ChatSession
and silently ignores session ids if the model sends them anyway. Data tools read only agent.db, through a fresh
one-team sandbox per query (tools/sandbox.py). Every result is kept on the session: the chat output check compares
the answer's numbers with them, and `calculate` only accepts numbers that came from them.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Callable

import config
from core.team_members import replace_names
from tools import sandbox
from tools.sandbox import SandboxError

ITEM_ID = {"type": "string", "pattern": "^Q(0[0-9]|1[0-2])$"}
YEAR = {"type": "integer", "minimum": 2000, "maximum": 2100}
LEVEL = {"type": "string", "enum": list(config.LEVELS)}
STATUS = {"type": "string", "enum": ["not_started", "in_progress", "done"]}

# request_handoff targets (SPEC 7.1) -> the page of the "Go to" button. None is built in Demo 0.
HANDOFFS = {"coach.adjust_kit": "2", "plan.assistant_unstick": "track", "plan.assistant_prep_review": "4",
            "plan.assistant_update": "track"}

# name -> (description, properties, required). No team_id / cycle_id anywhere.
TOOLS: dict[str, tuple[str, dict, list[str]]] = {
    "get_item": ("One item in one survey year (default: the latest): mean, change, percentile, respondents, ranks.",
                 {"item_id": ITEM_ID, "year": YEAR}, ["item_id"]),
    "list_items": ("Q01-Q12 in one survey year (default: the latest), filtered and sorted.",
                   {"year": YEAR, "level": LEVEL,
                    "sort_by": {"type": "string", "enum": ["change", "percentile", "mean"]},
                    "order": {"type": "string", "enum": ["asc", "desc"]},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 12}}, ["sort_by"]),
    "compare": ("Two values side by side: one item against another item, another year, or its level mean. Give "
                "exactly one of other_item_id, other_year, vs_level_mean. Use calculate for the difference.",
                {"item_id": ITEM_ID, "year": YEAR, "other_item_id": ITEM_ID, "other_year": YEAR,
                 "vs_level_mean": {"type": "boolean"}}, ["item_id"]),
    "get_levels_overall": ("The four need levels, overall engagement and its percentile, respondents and response "
                           "rate (a fraction) for one survey year (default: the latest).", {"year": YEAR}, []),
    "get_kpis": ("The team's business results by year (only metrics the team has); `better` says which way is "
                 "better; values with unit percent are fractions (0.25 = 25.0%).",
                 {"metric": {"type": "string", "enum": list(config.KPIS)}}, []),
    "get_commitments_history": ("This cycle's commitments with status (assigned yes/no) and the Decision History.",
                                {"item_id": ITEM_ID, "status": STATUS}, []),
    "calculate": ("Difference (first minus second), ratio (first divided by second) or average of numbers taken "
                  "from earlier tool results. Never do arithmetic yourself.",
                  {"operation": {"type": "string", "enum": ["difference", "ratio", "average"]},
                   "values": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 12}},
                  ["operation", "values"]),
    "sql_sandbox": ("Run one SELECT on the team's tables. At most 100 rows, 1 second. " + sandbox.DESCRIPTIONS,
                    {"sql": {"type": "string"}}, ["sql"]),
    "search_gallup_docs": ("Up to 3 passages from the Gallup handouts.",
                           {"query": {"type": "string"}, "item_id": ITEM_ID,
                            "level": LEVEL,
                            "doc": {"type": "string", "enum": ["d01", "d02", "d03", "d04"]}}, ["query"]),
    "request_handoff": ("Ask code to hand the request to another agent: change the kit (coach.adjust_kit) or the "
                        "three action-assistant requests (plan.assistant_*).",
                        {"target": {"type": "string", "enum": list(HANDOFFS)}, "instruction": {"type": "string"}},
                        ["target"]),
}
SESSION_KEYS = {"team_id", "cycle_id"}


class ToolError(ValueError):
    """Bad arguments or a refused query; the message is safe to show to the model."""


@dataclass
class ChatSession:
    """What code knows about one chat message. Never shown to the model."""

    team_id: str
    names: list[str] = field(default_factory=list)          # team member list, for replace_names
    earlier_results: list[Any] = field(default_factory=list)  # results of recent turns that passed the check
    calls: list[dict] = field(default_factory=list)          # {name, args, result | error} of this message
    sql_errors: int = 0

    def results(self) -> list[Any]:
        return self.earlier_results + [c["result"] for c in self.calls if "result" in c]


def tool_definitions() -> list[dict]:
    return [{"type": "function", "name": n, "description": d,
             "parameters": {"type": "object", "properties": p, "required": r, "additionalProperties": False}}
            for n, (d, p, r) in TOOLS.items()]


def execute(name: str, args: dict | None, s: ChatSession) -> Any:
    """Run one tool. Raises ToolError; the caller logs every call on the session."""
    if name not in TOOLS:
        raise ToolError(f"unknown tool {name}")
    args = {k: v for k, v in (args or {}).items() if k not in SESSION_KEYS}  # rule 4: ignored
    _, props, required = TOOLS[name]
    if set(args) - set(props):
        raise ToolError(f"unknown arguments {sorted(set(args) - set(props))}")
    for key in required:
        if args.get(key) in (None, ""):
            raise ToolError(f"missing {key}")
    for key, value in args.items():
        spec = props[key]
        if value is None:
            continue
        if "enum" in spec and value not in spec["enum"]:
            raise ToolError(f"invalid {key}")
        if "pattern" in spec and not (isinstance(value, str) and re.fullmatch(spec["pattern"], value)):
            raise ToolError(f"invalid {key}")
        if spec["type"] == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            raise ToolError(f"invalid {key}")
    try:
        result = _IMPL[name](s, **args)
    except SandboxError as exc:
        raise ToolError(str(exc)) from None
    return _scrub(result, s.names)


def _scrub(value: Any, names: list[str]) -> Any:
    """Names from the team list never reach the model, even from tool results."""
    if isinstance(value, str):
        return replace_names(value, names)
    if isinstance(value, list):
        return [_scrub(v, names) for v in value]
    if isinstance(value, dict):
        return {k: _scrub(v, names) for k, v in value.items()}
    return value


# ---------------------------------------------------------------- the tools
ITEM_COLS = "item_id, short_name, level, year, mean, change_vs_prev, percentile, respondents, mean_rank, " \
            "percentile_rank, combined_rank, picked_this_cycle"


def _year(s: ChatSession, year: int | None) -> int | None:
    if year is not None:
        return year
    rows = sandbox.run(s.team_id, "SELECT MAX(year) AS y FROM overall")
    return rows[0]["y"] if rows else None


def get_item(s: ChatSession, item_id: str, year: int | None = None) -> dict:
    y = _year(s, year)
    rows = sandbox.run(s.team_id, f"SELECT {ITEM_COLS} FROM item_scores WHERE item_id=? AND year=?", (item_id, y))
    if not rows:
        return {"found": False, "note": "No reportable result for this item and year."}
    return rows[0]


def list_items(s: ChatSession, sort_by: str, year: int | None = None, level: str | None = None,
               order: str = "asc", limit: int = 12) -> dict:
    column = {"change": "change_vs_prev", "percentile": "percentile", "mean": "mean"}[sort_by]
    where, params = "year=? AND item_id != 'Q00'", [_year(s, year)]
    if level:  # agent.db spells the level names its own way ("Individual"); match on the first word
        where, params = where + " AND level LIKE ?", params + [config.LEVELS[level][0].split()[0] + "%"]
    rows = sandbox.run(s.team_id, f"SELECT item_id, short_name, level, year, mean, change_vs_prev, percentile, "
                                  f"combined_rank, picked_this_cycle FROM item_scores WHERE {where} "
                                  f"ORDER BY {column} IS NULL, {column} {'DESC' if order == 'desc' else 'ASC'}, "
                                  f"item_id LIMIT ?", (*params, limit))
    return {"items": rows}


def compare(s: ChatSession, item_id: str, year: int | None = None, other_item_id: str | None = None,
            other_year: int | None = None, vs_level_mean: bool | None = None) -> dict:
    if sum(x is not None and x is not False for x in (other_item_id, other_year, vs_level_mean)) != 1:
        raise ToolError("give exactly one of other_item_id, other_year, vs_level_mean")
    y = _year(s, year)
    a = get_item(s, item_id, y)
    if other_item_id:
        b = get_item(s, other_item_id, y)
    elif other_year is not None:
        b = get_item(s, item_id, other_year)
    else:
        rows = sandbox.run(s.team_id, "SELECT l.level, l.year, l.mean FROM level_scores l JOIN item_scores i "
                                      "ON i.level = l.level AND i.year = l.year WHERE i.item_id=? AND i.year=?",
                           (item_id, y))
        b = rows[0] if rows else {"found": False, "note": "This item has no level mean."}
    return {"a": a, "b": b}


def get_levels_overall(s: ChatSession, year: int | None = None) -> dict:
    y = _year(s, year)
    overall = sandbox.run(s.team_id, "SELECT * FROM overall WHERE year=?", (y,))
    return {"year": y, "levels": sandbox.run(s.team_id, "SELECT level, mean FROM level_scores WHERE year=?", (y,)),
            "overall": overall[0] if overall else {"found": False, "note": "No reportable survey for this year."}}


def get_kpis(s: ChatSession, metric: str | None = None) -> dict:
    rows = sandbox.run(s.team_id, "SELECT year, metric, value FROM kpis ORDER BY metric, year")
    out = []
    for r in rows:
        if r["metric"] not in config.KPIS or (metric and r["metric"] != metric):
            continue
        label, better, display = config.KPIS[r["metric"]]
        out.append({**r, "label": label, "better": better, "unit": "percent" if display == "pct1" else "value"})
    return {"kpis": out}


def get_commitments_history(s: ChatSession, item_id: str | None = None, status: str | None = None) -> dict:
    commitments = sandbox.run(s.team_id, "SELECT * FROM commitments ORDER BY cycle, item_id")
    history = sandbox.run(s.team_id, "SELECT * FROM history ORDER BY date")
    return {"commitments": [c for c in commitments if (not item_id or c["item_id"] == item_id)
                            and (not status or c["status"] == status)],
            "history": [h for h in history if not item_id or h["item_id"] == item_id]}


def _numbers(value: Any) -> list[Decimal]:
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [Decimal(repr(value))]
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return [n for v in value for n in _numbers(v)]
    if isinstance(value, str) and re.fullmatch(r"-?\d+(\.\d+)?", value):
        return [Decimal(value)]
    return []


def _from_results(x: Decimal, pool: list[Decimal]) -> bool:
    """x was copied from a tool result, at its own precision (3.58 for 3.5833...)."""
    places = Decimal(1).scaleb(x.as_tuple().exponent) if x.as_tuple().exponent < 0 else Decimal(1)
    return any(p.quantize(places, rounding=ROUND_HALF_UP) == x for p in pool)


def calculate(s: ChatSession, operation: str, values: list) -> dict:
    try:
        nums = [Decimal(repr(v)) if isinstance(v, float) else Decimal(v) for v in values]
    except (InvalidOperation, TypeError):
        raise ToolError("values must be numbers") from None
    pool = _numbers(s.results())
    if not all(_from_results(n, pool) for n in nums):
        raise ToolError("every value must come from an earlier tool result")
    if operation == "difference":
        if len(nums) != 2:
            raise ToolError("difference needs exactly two values")
        out = nums[0] - nums[1]
    elif operation == "ratio":
        if len(nums) != 2 or nums[1] == 0:
            raise ToolError("ratio needs two values and a non-zero second value")
        out = nums[0] / nums[1]
    else:
        out = sum(nums) / len(nums)
    return {"operation": operation, "result": str(out.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))}


def sql_sandbox(s: ChatSession, sql: str) -> dict:
    if s.sql_errors >= 2:
        raise ToolError("no more SQL in this message")
    try:
        return sandbox.run_sql(s.team_id, sql)
    except SandboxError as exc:
        s.sql_errors += 1
        if s.sql_errors >= 2:  # task 04 section 5: one fix only
            raise ToolError(f"{exc}. Do not try again: tell the manager the data could not be found and suggest "
                            f"the Score record page.") from None
        raise


def search_gallup_docs(s: ChatSession, query: str, item_id: str | None = None, level: str | None = None,
                       doc: str | None = None) -> dict:
    from rag.retriever import search

    keep = ("chunk_id", "doc", "title", "page_or_section", "text")
    passages = search(query=query, item_id=item_id, level=level, doc=doc, k=config.RAG_K_CHAT)
    return {"passages": [{k: p.get(k) for k in keep} for p in passages[:config.RAG_K_CHAT]]}


def request_handoff(s: ChatSession, target: str, instruction: str | None = None) -> dict:
    return {"available": False, "page": HANDOFFS[target]}  # Demo 0: no hand-off is built


_IMPL: dict[str, Callable[..., Any]] = {
    "get_item": get_item, "list_items": list_items, "compare": compare, "get_levels_overall": get_levels_overall,
    "get_kpis": get_kpis, "get_commitments_history": get_commitments_history, "calculate": calculate,
    "sql_sandbox": sql_sandbox, "search_gallup_docs": search_gallup_docs, "request_handoff": request_handoff,
}


def result_json(result: Any) -> str:
    return json.dumps(result, default=str, ensure_ascii=False)
