"""Text-to-SQL sandbox (SPEC v1.7 3.4, 8.3; task 04 section 5).

For every query, code copies only the session team's rows of `agent.db` into a new in-memory SQLite database with the
SPEC 3.4 tables (no team_id column), makes it read-only and throws it away afterwards. Every chat data tool reads
through it; `sql_sandbox` runs the model's own SELECT here.

Rules checked by code: one statement, SELECT only, only sandbox tables and columns, at most SQL_MAX_ROWS rows,
SQL_TIMEOUT_S timeout. Years below MIN_N are removed again here, with every change value that uses them (defence in
depth: agent.db should not contain them).
"""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

import config

# SPEC 3.4 sandbox tables; the column names are part of the contract.
TABLES = {
    "item_scores": ("year", "item_id", "level", "short_name", "mean", "change_vs_prev", "percentile", "respondents",
                    "mean_rank", "percentile_rank", "combined_rank", "picked_this_cycle"),
    "level_scores": ("year", "level", "mean"),
    "overall": ("year", "overall_mean", "overall_percentile", "respondents", "response_rate"),
    "kpis": ("year", "metric", "value", "direction"),
    "commitments": ("cycle", "item_id", "action_text", "status", "due_date", "assigned"),
    "history": ("cycle", "item_id", "decision_summary", "date", "follow_up_label"),
}

# What the model is told about the tables (no team id: the sandbox holds one team only).
DESCRIPTIONS = """Tables (one team only; years with fewer than 4 respondents are not included):
- item_scores(year, item_id, level, short_name, mean, change_vs_prev, percentile, respondents, mean_rank,
  percentile_rank, combined_rank, picked_this_cycle): one row per survey year and item. item_id Q00..Q12 (Q00 is
  overall satisfaction: no level, no rank). mean 1-5; change_vs_prev = mean minus the previous year's mean (NULL if
  none); percentile 1-99 is a Synthetic Benchmark; ranks: 1 = best of 12, ties share the average rank, combined_rank =
  average of the two ranks; picked_this_cycle = 'strength', 'opportunity' or NULL.
- level_scores(year, level, mean): the four need levels.
- overall(year, overall_mean, overall_percentile, respondents, response_rate): response_rate is a fraction (0.81 = 81%).
- kpis(year, metric, value, direction): business results; rates are fractions; direction = which way is better.
- commitments(cycle, item_id, action_text, status, due_date, assigned): status not_started / in_progress / done;
  assigned yes / no.
- history(cycle, item_id, decision_summary, date, follow_up_label): Decision History; cycle NULL = before the app."""

FUNCTIONS = {"avg", "count", "sum", "total", "min", "max", "round", "abs", "coalesce", "ifnull", "nullif", "iif",
             "substr", "length", "lower", "upper", "trim", "instr", "replace", "like", "group_concat"}


SCORE_COLUMNS = {"mean", "percentile", "overall_mean", "overall_percentile"}  # never averaged or added up


class SandboxError(ValueError):
    """The query was refused or failed; the message is safe to show to the model."""


def open_sandbox(team_id: str, path: Path | None = None) -> sqlite3.Connection:
    """A fresh in-memory copy of one team's rows. The caller closes it after one query."""
    path = path or config.AGENT_DB
    if not Path(path).exists():
        raise SandboxError("the team's data is not available right now")
    con = sqlite3.connect(":memory:", uri=True, cached_statements=0)
    try:
        con.execute("ATTACH DATABASE ? AS src", (Path(path).resolve().as_uri() + "?mode=ro",))
        for table, cols in TABLES.items():
            con.execute(f"CREATE TABLE {table} ({', '.join(cols)})")
            con.execute(f"INSERT INTO {table} SELECT {', '.join(cols)} FROM src.{table} WHERE team_id = ?", (team_id,))
        con.commit()
        con.execute("DETACH DATABASE src")
        _drop_small_years(con)
    except sqlite3.Error:
        con.close()
        raise SandboxError("the team's data is not available right now") from None
    con.execute("PRAGMA query_only = ON")
    con.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    con.set_authorizer(_authorizer)
    return con


def _drop_small_years(con: sqlite3.Connection) -> None:
    con.execute("DELETE FROM overall WHERE respondents IS NULL OR respondents < ?", (config.MIN_N,))
    for table in ("item_scores", "level_scores", "kpis"):
        con.execute(f"DELETE FROM {table} WHERE year NOT IN (SELECT year FROM overall)")
    con.execute("UPDATE item_scores SET change_vs_prev = NULL WHERE year - 1 NOT IN (SELECT year FROM overall)")
    con.commit()


def _authorizer(action, arg1, arg2, db_name, trigger):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ:
        cols = TABLES.get(arg1 or "")
        # count(*) reads a table with an empty column name
        return sqlite3.SQLITE_OK if cols and (arg2 or "") in ("", *cols) else sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY  # writes, PRAGMA, ATTACH, recursive CTEs, other functions


def _code_only(sql: str) -> str:
    """The SQL with string literals and comments blanked, for the checks."""
    return re.sub(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?(?:\*/|$)", " ", sql, flags=re.S)


def _adds_values(code: str) -> bool:
    """A + (or a minus of a negative) in the query, other than a year plus a whole number ("b.year + 1")."""
    return bool(re.search(r"\+|-\s*-", re.sub(r"(?i)\byear\s*\+\s*\d+\b|\b\d+\s*\+\s*(?:\w+\.)?year\b", " ", code)))


def query(con: sqlite3.Connection, sql: str) -> dict:
    """Run one SELECT. {columns, rows, truncated}; SandboxError on any rule."""
    code = _code_only(sql or "").strip().rstrip(";")
    if not re.match(r"(?is)^(select|with)\b", code):
        raise SandboxError("only SELECT queries are allowed")
    if ";" in code:
        raise SandboxError("only one statement is allowed")
    # data handbook R4 / Orchestrator manual 7: an average or sum of means or percentiles across years is not a valid
    # statistic, so it is refused (one year's values may be listed instead)
    # SQLite itself says which columns and functions a query uses, so no spelling gets around it (OPEN_ITEMS #102)
    uses: set[str] = set()

    def watch(action, arg1, arg2, db_name, trigger):
        if action == sqlite3.SQLITE_READ and arg2 in SCORE_COLUMNS:
            uses.add("score")
        elif action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in ("avg", "sum", "total"):
            uses.add("add up")
        return _authorizer(action, arg1, arg2, db_name, trigger)

    adds_by_hand = _adds_values(code)
    con.set_authorizer(watch)
    deadline = time.monotonic() + config.SQL_TIMEOUT_S
    con.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
    try:
        cur = con.execute(sql)
        if "score" in uses and ("add up" in uses or adds_by_hand):
            raise SandboxError("averages or sums of means or percentiles are not allowed; list each year's value instead")
        rows = cur.fetchmany(config.SQL_MAX_ROWS + 1)
    except sqlite3.Error as exc:
        text = str(exc)
        if "interrupted" in text:
            raise SandboxError("the query took too long") from None
        if "not authorized" in text or "prohibited" in text:
            raise SandboxError("the query uses a table, column or function that is not allowed") from None
        if "one statement" in text:
            raise SandboxError("only one statement is allowed") from None
        raise SandboxError("SQL error: " + text[:200]) from None
    finally:
        con.set_progress_handler(None, 0)
    return {"columns": [d[0] for d in cur.description or []], "rows": [list(r) for r in rows[:config.SQL_MAX_ROWS]],
            "truncated": len(rows) > config.SQL_MAX_ROWS}


def run(team_id: str, sql: str, params: tuple = (), path: Path | None = None) -> list[dict]:
    """Code tools: one fixed query in a fresh sandbox, as dicts."""
    con = open_sandbox(team_id, path)
    try:
        cur = con.execute(sql, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


def run_sql(team_id: str, sql: str, path: Path | None = None) -> dict:
    """sql_sandbox: the model's SQL in a fresh sandbox."""
    con = open_sandbox(team_id, path)
    try:
        return query(con, sql)
    finally:
        con.close()
