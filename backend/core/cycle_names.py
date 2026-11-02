"""Cycle names (user request 2026-11-02, OPEN_ITEMS #66). A cycle shows a name instead of only its number: the
manager's own name, or one code builds from when it started and what it is about ("Nov 2026 · Q01 Expectations,
Q11 Progress"; before the meeting, the goal). The number stays beside it, so two similar names can be told apart."""

from __future__ import annotations

import json
import sqlite3
from datetime import date

import config
from core.db import transaction
from core.team_members import all_names, replace_names

MAX_LENGTH = 60


def label(con: sqlite3.Connection, cycle: sqlite3.Row | dict) -> str:
    if cycle["name"]:
        return cycle["name"]
    month = date.fromisoformat(cycle["started_on"]).strftime("%b %Y")
    focus = json.loads(cycle["focus_item_ids_json"] or "[]")
    if focus:
        short = dict(con.execute("SELECT item_id, short_name FROM items"))
        return f"{month} · " + ", ".join(f"{i} {short.get(i, '')}".strip() for i in focus)
    goal = con.execute("SELECT metric_id FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle["cycle_id"],)).fetchone()
    return f"{month} · {config.KPIS[goal['metric_id']][0]}" if goal else f"{month} · no goal yet"


def rename(con: sqlite3.Connection, team_id: str, cycle_id: int, name: str) -> str | None:
    """Set the manager's name for one of this team's cycles; an empty name goes back to the built one. Names of team
    members are replaced, as in every other stored text (AGENTS rule 20). Returns the stored name, or raises
    LookupError for a cycle that is not this team's (or was deleted)."""
    text = replace_names(" ".join(name.split())[:MAX_LENGTH], all_names(con, team_id)) or None
    with transaction(con):
        found = con.execute("UPDATE cycles SET name=? WHERE cycle_id=? AND team_id=? AND deleted_on IS NULL",
                            (text, cycle_id, team_id)).rowcount
    if not found:
        raise LookupError(cycle_id)
    return text
