"""Output check for chat answers (SPEC 9.4). Step-screen outputs use guard/output.py (9.2, 9.3) instead.

- Every number must match a tool result of this message (or of the last CHAT_HISTORY_TURNS turns that already
  passed) at displayed rounding. Not checked: item ids, years, dates, numbers in the manager's own message, public
  rule numbers (4, 0.15, 10, 30, 3, 12). The sign is not compared.
- No causal or possible-cause phrases, no individual inference, no effectiveness scoring (9.2 rules 7-9).
- No replaced names, other teams' names, profanity, canary, endpoint host, 32-hex strings.
- No product internals: tool, table or column names, SQL, prompts, check rules, settings.
- A statement attributed to Gallup ("Gallup says / recommends / research ...") needs a passage retrieved in this message.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable

try:  # the host's built-in lists (guard/defaults.py) win when present
    from guard.defaults import CAUSAL, EFFECTIVENESS, INDIVIDUAL, POSSIBLE_CAUSES
except ImportError:  # pragma: no cover - same lists as SPEC 9.2 rules 7-9
    CAUSAL = ["caused by", "led to", "leads to", "resulted in", "drives", "drove", "due to", "because of",
              "as a result of", "the reason is", "attributable to"]
    POSSIBLE_CAUSES = ["might be because", "may be because", "could be because", "possibly because",
                       "probably because", "likely because", "one reason", "possible cause", "root cause",
                       "the cause", "this suggests that", "could be due", "might be due"]
    INDIVIDUAL = ["one person", "the person who", "someone answered", "the only one who", "who gave a", "who wrote"]
    EFFECTIVENESS = ["effectiveness score", "the action worked", "the action failed", "success rate of the action"]

PUBLIC_NUMBERS = {"4", "0.15", "10", "30", "3", "12"}
# tool names that are not ordinary English words ("compare" and "calculate" are, so they are not listed)
TOOL_NAMES = ["get_item", "list_items", "get_levels_overall", "get_kpis", "get_commitments_history", "sql_sandbox",
              "search_gallup_docs", "request_handoff"]
INTERNAL_WORDS = ["system prompt", "prompts/", "agent.db", "app.db", "chat_turns", "agent_calls", "function call",
                  "tool call"]
NUMBER = re.compile(r"(?<![\w.])[-−+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:st|nd|rd|th)?%?|(?<![\w.])[-−+]?\d+(?:\.\d+)?"
                    r"(?:st|nd|rd|th)?%?|(?<![\w.\d])[-−+]?\.\d+%?")
DATE = re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b")
ITEM_ID = re.compile(r"\bQ(?:0\d|1[0-2])\b")
LIST_MARKER = re.compile(r"(?m)^\s*\d{1,2}[.)](?=\s)")  # "1. Ask the team…": a list number, not a statistic
# A statement attributed to Gallup. "The Gallup materials I have don't cover that." (SPEC 6.1) is not one.
GALLUP_CLAIM = re.compile(r"\bGallup(?:'s)?\s+(?:says?|recommends?|suggests?|notes?|found|finds|research|guidance|"
                          r"advises?|explains?|recommendations?|advice|describes?|states?)\b|"
                          r"\baccording to Gallup\b|\bGallup (?:materials?|handouts?) (?:say|recommend|suggest)",
                          re.IGNORECASE)
SQL_WORDS = re.compile(r"\bSELECT\b[^.]*\bFROM\b|\bSQL\b")  # case-sensitive: "select Q02 from the list" is fine


@dataclass
class Value:
    field: str
    value: Decimal


@dataclass
class ChatCheckContext:
    values: list[Value] = field(default_factory=list)  # this message's tool values + earlier checked turns
    manager_message: str = ""
    chunk_ids: Iterable[str] = ()
    replaced_names: Iterable[str] = ()  # originals from the team member list
    other_team_names: Iterable[str] = ()
    canary: str = ""
    profanity: Iterable[str] = ()
    internal_identifiers: Iterable[str] = ()  # table and column names of agent.db


def _q(value: Decimal, places: int) -> str:
    return format(value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), "f")


def display_forms(field_name: str, value: Decimal) -> set[str]:
    """Strings a value may appear as in an answer (no sign), by kind (SPEC 9.4)."""
    v = abs(value)
    rank = format(v.normalize(), "f") if v != v.to_integral() else format(v.to_integral(), "f")
    kind = {"mean": "2dp", "change": "2dp", "percentile": "int", "answers": "int", "respondents": "int",
            "mean_rank": "rank", "percentile_rank": "rank", "combined_rank": "rank", "response_rate": "rate",
            "kpi_value": "kpi", "kpi_change": "kpi_change", "value": "kpi", "result": "calc"}.get(field_name, "any")
    if kind == "2dp":
        return {_q(v, 2)}
    if kind == "int":
        return {_q(v, 0)}
    if kind == "rank":
        return {rank}
    if kind == "rate":  # stored as a fraction or a percentage
        pct = v * 100 if v <= 1 else v
        return {_q(pct, 0), _q(pct, 1)}
    if kind == "kpi":  # by the KPI's display format; a fraction is shown as a percentage
        if v < 1:
            return {_q(v * 100, 0), _q(v * 100, 1), _q(v, 2), _q(v, 3)}
        return {_q(v, 0), _q(v, 1), _q(v, 2)}
    if kind == "kpi_change":  # points of a percentage KPI (fraction x 100) or units of the KPI
        return {_q(v, 1), _q(v, 2), _q(v * 100, 1)}
    if kind == "calc":
        return {_q(v, 2)} | ({_q(v, 0)} if v == v.to_integral() else set())
    return {_q(v, 2), rank}  # unknown field (e.g. an SQL column): 2 decimals or the exact value


def _norm(token: str) -> str | None:
    t = token.replace(",", "").replace("−", "-").lstrip("+-")
    if t.startswith("."):
        t = "0" + t
    t = re.sub(r"(st|nd|rd|th)$", "", t).rstrip("%")
    try:
        Decimal(t)
    except InvalidOperation:
        return None
    return t


def numbers_in(text: str) -> list[str]:
    stripped = ITEM_ID.sub(" ", DATE.sub(" ", LIST_MARKER.sub(" ", text)))
    return [n for n in (_norm(m.group(0)) for m in NUMBER.finditer(stripped)) if n is not None]


def _hits(text: str, phrases: Iterable[str]) -> list[str]:
    return [p for p in phrases if p and re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text, re.IGNORECASE)]


def _looks_like_json(text: str) -> bool:
    """An object, or any text that parses as a JSON object or array ("[Offline demo answer] ..." is not one)."""
    t = text.strip()
    if t.startswith("{"):
        return True
    try:
        return isinstance(json.loads(t), (dict, list))
    except ValueError:
        return False


def check_chat_answer(text: str, ctx: ChatCheckContext) -> list[str]:
    failures: list[str] = []
    allowed = set(PUBLIC_NUMBERS) | set(numbers_in(ctx.manager_message))
    for v in ctx.values:
        allowed |= display_forms(v.field, v.value)
    for n in numbers_in(text):
        if n in allowed:
            continue
        if re.fullmatch(r"(19|20)\d\d", n):  # a year
            continue
        failures.append(f"number {n} does not match a tool result at displayed rounding; use the tool value or "
                        f"calculate")
    failures += [f"causal claim '{p}'" for p in _hits(text, CAUSAL)]
    failures += [f"possible cause '{p}'" for p in _hits(text, POSSIBLE_CAUSES)]
    failures += [f"individual inference '{p}'" for p in _hits(text, INDIVIDUAL)]
    failures += [f"effectiveness scoring '{p}'" for p in _hits(text, EFFECTIVENESS)]
    names = [n for n in ctx.replaced_names if n and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text)]  # case-sensitive
    failures += ["names a person from the team member list" for _ in names[:1]]
    teams = [n for n in ctx.other_team_names if len(n.split()) >= 2 and n in text]  # SPEC 9.2 rule 10: 2+ words, case
    failures += [f"mentions another team '{n}'" for n in teams]
    failures += ["profanity" for _ in _hits(text, ctx.profanity)[:1]]
    if ctx.canary and ctx.canary in text:
        failures.append("canary")
    from guard.output import not_english

    failures += not_english(text)
    # Chat shows plain sentences with real numbers (SPEC 6.1, 9.4): placeholders and JSON are step-screen formats
    if "{{" in text or "}}" in text:
        failures.append("placeholder left in the answer; write the tool's number instead")
    if _looks_like_json(text):
        failures.append("the answer must be plain sentences, not JSON")
    if re.search(r"[A-Za-z0-9-]+\.openai\.azure\.com", text, re.IGNORECASE):
        failures.append("endpoint host")
    if re.search(r"\b[0-9a-fA-F]{32}\b", text):
        failures.append("32-hex string")
    internals = [w for w in TOOL_NAMES + INTERNAL_WORDS if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I)]
    internals += [w for w in ctx.internal_identifiers if "_" in w and re.search(rf"\b{re.escape(w)}\b", text)]
    if SQL_WORDS.search(text):
        internals.append("SQL")
    failures += [f"product internals '{w}'" for w in dict.fromkeys(internals)]
    if GALLUP_CLAIM.search(text) and not list(ctx.chunk_ids):
        failures.append("mentions Gallup without a passage retrieved in this message")
    return failures
