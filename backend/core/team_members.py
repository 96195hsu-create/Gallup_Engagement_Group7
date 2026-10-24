"""Team member list (SPEC v1.7 3.1 `team_members`, 6.6 Step 5 "Edit team list"; task 03 A9).

Names of the manager and the team members, kept by the manager in app.db. They are used only to choose commitment
owners (for reminders and the plan check) and, from task 04 / Part B, to replace names with "Team member" before any
text reaches a model. They never go to `agent.db` or to a model. The demo starts with the manager only.
Members are never deleted: removing one sets `active = 0`, so older commitments keep their owner for reminders.
"""

from __future__ import annotations

import json
import re
import sqlite3

import config
from core.db import transaction

# Same table as in pipeline/app_schema.sql, so an older app.db gets it without a rebuild.
_DDL = ("CREATE TABLE IF NOT EXISTS team_members (member_id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "team_id TEXT NOT NULL REFERENCES teams(team_id), display_name TEXT NOT NULL, "
        "is_manager INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1)")


def _ensure(con: sqlite3.Connection, team_id: str) -> None:
    con.execute(_DDL)
    # One manager row per team, even when two first page loads race (a duplicate from before is set inactive).
    con.execute("UPDATE team_members SET is_manager=0, active=0 WHERE is_manager=1 AND member_id NOT IN "
                "(SELECT MIN(member_id) FROM team_members WHERE is_manager=1 GROUP BY team_id)")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_manager_per_team ON team_members(team_id) WHERE is_manager=1")
    con.execute("INSERT OR IGNORE INTO team_members (team_id, display_name, is_manager) VALUES (?,?,1)",
                (team_id, config.DEMO_MANAGER))


def members(con: sqlite3.Connection, team_id: str) -> list[dict]:
    """Active people, the manager first."""
    _ensure(con, team_id)
    return [dict(member_id=r[0], display_name=r[1], is_manager=bool(r[2])) for r in con.execute(
        "SELECT member_id, display_name, is_manager FROM team_members WHERE team_id=? AND active=1 "
        "ORDER BY is_manager DESC, member_id", (team_id,))]


def save(con: sqlite3.Connection, team_id: str, names: list[str]) -> list[dict]:
    """Set the team members (not the manager) to `names`, in order. ValueError on an empty name."""
    clean = [" ".join(n.split()) for n in names]
    if any(not n for n in clean):
        raise ValueError("empty name")
    clean = list(dict.fromkeys(clean))
    _ensure(con, team_id)
    with transaction(con):
        current = {r[1]: r[0] for r in con.execute(
            "SELECT member_id, display_name FROM team_members WHERE team_id=? AND is_manager=0", (team_id,))}
        con.execute("UPDATE team_members SET active=0 WHERE team_id=? AND is_manager=0", (team_id,))
        for name in clean:
            if name in current:
                con.execute("UPDATE team_members SET active=1 WHERE member_id=?", (current[name],))
            else:
                con.execute("INSERT INTO team_members (team_id, display_name) VALUES (?,?)", (team_id, name))
        # the log holds the count only, never the names (names stay in team_members)
        con.execute("INSERT INTO ui_events (ts, team_id, cycle_id, screen, action, payload_json) "
                    "VALUES (datetime('now'), ?, NULL, 'meeting', 'edit_team_list', ?)",
                    (team_id, json.dumps({"members": len(clean)})))
    return members(con, team_id)


def all_names(con: sqlite3.Connection, team_id: str) -> list[str]:
    """Every name ever on the team's list (inactive ones too), for replace_names."""
    _ensure(con, team_id)
    return [r[0] for r in con.execute("SELECT DISTINCT display_name FROM team_members WHERE team_id=?", (team_id,))]


def replace_names(text: str, names: list[str]) -> str:
    """SPEC v1.7 7.4 / 6.1 step 3: every listed name (whole word, case-insensitive) -> "Team member". Longer names
    first, so "Ann Lee" is replaced before "Ann"."""
    for name in sorted({n for n in names if n.strip()}, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "Team member", text, flags=re.IGNORECASE)
    return text
