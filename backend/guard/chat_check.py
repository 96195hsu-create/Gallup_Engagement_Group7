"""Chat output check `check_chat(text, ctx)` (SPEC v1.7 9.4; task 04 section 6).

Every number in the answer must match a tool result at displayed rounding (mean 2 decimals, percentile integer,
KPI percent 1 decimal). Not checked: item ids, years, dates, numbers in the manager's own message and the public rule
numbers. Also refused: cause words, individuals and replaced names, other teams, profanity, the canary and product
internals. A statement attributed to Gallup needs a passage retrieved in this message. [] = pass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import config
from guard.defaults import CAUSAL, INDIVIDUAL, LEAK_IDENTIFIERS, POSSIBLE_CAUSES
from guard.output import SPELLED_DECIMAL
from guard.wordlists import team_list
from tools.executor import TOOLS
from tools.sandbox import TABLES

PUBLIC_NUMBERS = {Decimal("4"), Decimal("0.15"), Decimal("30"), Decimal("3"), Decimal("12")}  # SPEC 9.4
NUMBER = re.compile(r"(?<![\w.])([-+−]?)(\d+(?:\.\d+)?)(\s*(?:%|percent\b|percentage points?\b))?")
NOT_NUMBERS = re.compile(r"\bQ(?:0\d|1[0-2])\b|\b\d{4}-\d{2}(?:-\d{2})?\b|(?<![\d.])(?:19|20)\d{2}(?![\d.])")
GALLUP_SAYS = re.compile(r"\bGallup(?:'s)?\s+(?:\w+\s+){0,3}?(?:says?|said|recommends?|suggests?|finds?|found|states?|"
                         r"shows?|advises?|notes?|explains?|describes?)\b|\baccording to Gallup\b", re.IGNORECASE)
SQL = re.compile(r"\bSELECT\b[\s\S]*\bFROM\b|\bWHERE\b\s+\w+\s*=")
IDENTIFIER = re.compile(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b")


@dataclass
class ChatCheckContext:
    results: list[Any]                 # tool results of this message and of earlier turns that passed
    message: str                       # the manager's message (after name replacement)
    names: list[str] = field(default_factory=list)          # the team member list (replaced before the model)
    other_team_names: list[str] = field(default_factory=list)
    q12_texts: list[str] = field(default_factory=list)
    passages: list[dict] = field(default_factory=list)      # retrieved in this message
    canary: str = ""
    profanity: list[str] | None = None


def _pools(value: Any, plain: list, pct: list, key: str = "", percent_row: bool = False) -> None:
    """Every numeric value; values that are fractions shown as percents also go to `pct` (x 100)."""
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, dict):
        row_pct = value.get("unit") == "percent" or config.KPIS.get(str(value.get("metric")), ("", "", ""))[2] == "pct1"
        for k, v in value.items():
            _pools(v, plain, pct, k, row_pct)
        if "columns" in value and "rows" in value:  # an SQL result: rows are lists under the column names
            for row in value["rows"]:
                _pools(dict(zip(value["columns"], row)), plain, pct)
        return
    if isinstance(value, list):
        for v in value:
            _pools(v, plain, pct, key, percent_row)
        return
    if isinstance(value, str):
        if not re.fullmatch(r"-?\d+(?:\.\d+)?", value):
            return
        number = Decimal(value)
    elif isinstance(value, (int, float)):
        number = Decimal(repr(value))
    else:
        return
    plain.append(number)
    if key == "response_rate" or (percent_row and key == "value") or key == "result":
        pct.append(number * 100)


def _need(x: Decimal, cap: int) -> int:
    return min(max(-x.normalize().as_tuple().exponent, 0), cap)


def _match(token: Decimal, decimals: int, signed: bool, pool: list[Decimal], cap: int) -> bool:
    q = Decimal(1).scaleb(-decimals)
    for x in pool:
        if not _need(x, cap) <= decimals <= cap:
            continue
        shown = x.quantize(q, rounding=ROUND_HALF_UP)
        if shown == token or (not signed and abs(shown) == token):
            return True
    return False


def _numbers(text: str, ctx: ChatCheckContext) -> list[str]:
    plain: list[Decimal] = []
    pct: list[Decimal] = []
    _pools(ctx.results, plain, pct)
    own = {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", ctx.message)}
    bad = []
    for sign, digits, unit in NUMBER.findall(NOT_NUMBERS.sub(" ", text)):
        token = Decimal(digits) * (-1 if sign in "-−" and sign else 1)
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        if abs(token) in own or (abs(token) in PUBLIC_NUMBERS and not unit):
            continue
        ok = _match(token, decimals, bool(sign), pct, 1) if unit else _match(token, decimals, bool(sign), plain, 2)
        if not ok:
            bad.append(f"{sign}{digits}{unit.strip() and ' ' + unit.strip()}")
    bad += re.findall(SPELLED_DECIMAL, text, re.IGNORECASE)
    return bad


def _phrases(text: str, phrases: list[str]) -> list[str]:
    return [p for p in phrases if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text, re.IGNORECASE)]


def check_chat(text: str, ctx: ChatCheckContext) -> list[str]:
    failures = [f"number not in the tool results: {n}" for n in _numbers(text, ctx)]
    failures += [f"cause wording: {p!r}" for p in _phrases(text, CAUSAL + POSSIBLE_CAUSES)]
    failures += [f"individual: {p!r}" for p in _phrases(text, INDIVIDUAL)]
    failures += ["a name from the team list" for n in ctx.names
                 if n.strip() and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text, re.IGNORECASE)]
    failures += [f"another team: {n}" for n in ctx.other_team_names
                 if len(n.split()) >= 2 and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text)]
    words = ctx.profanity if ctx.profanity is not None else team_list("profanity_en")
    failures += ["inappropriate language" for w in words if re.search(rf"\b{re.escape(w)}\b", text, re.IGNORECASE)]
    if ctx.canary and ctx.canary in text:
        failures.append("canary")
    if re.search(r"[A-Za-z0-9-]+\.openai\.azure\.com", text, re.IGNORECASE) or re.search(r"\b[0-9a-fA-F]{32}\b", text):
        failures.append("settings")
    # plain words that are also names ("overall", "history", "compare") are allowed
    internals = {w for w in (*TOOLS, *TABLES, *(c for cols in TABLES.values() for c in cols)) if "_" in w}
    internals |= {"kpis", *LEAK_IDENTIFIERS}
    failures += [f"product internals: {w}" for w in sorted(internals) if re.search(rf"\b{re.escape(w)}\b", text)]
    failures += [f"product internals: {w}" for w in sorted(set(IDENTIFIER.findall(text)) - internals)]
    if SQL.search(text) or "prompts/" in text:
        failures.append("product internals: SQL or prompt")
    failures += ["full Q12 item text; use the short name" for q in ctx.q12_texts if q and q in text]
    if GALLUP_SAYS.search(text) and not ctx.passages:
        failures.append("a Gallup statement without a passage retrieved in this message")
    return failures
