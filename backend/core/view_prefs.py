"""Survey overview Favourite view per team (SPEC v1.5 3.1 `team_view_prefs`, 6.4; task 03 A5).

No row = Default view. The row holds item codes and chart names only, never data. It changes only when the manager
clicks Save or Reset in the confirm dialog (`CONFIRM_SAVE_DEFAULT` / `CONFIRM_RESET_DEFAULT`); the model never
changes it (AGENTS rule 5). Every change is logged in `ui_events`.
"""

from __future__ import annotations

import json
import sqlite3

import config
from core.db import transaction

ITEMS = set(config.ITEM_IDS)  # Q00 to Q12
CHARTS = {"change_by_item", "need_levels", "cross_period_trends"}  # SPEC 6.4 views a Favourite may add

# Same table as in pipeline/app_schema.sql, so an app.db built before task 03 gets it without a rebuild.
_DDL = ("CREATE TABLE IF NOT EXISTS team_view_prefs (team_id TEXT PRIMARY KEY REFERENCES teams(team_id), "
        "favourite_items_json TEXT NOT NULL, favourite_charts_json TEXT NOT NULL)")


def _ensure(con: sqlite3.Connection) -> None:
    cols = {r[1] for r in con.execute("PRAGMA table_info(team_view_prefs)")}
    if cols and "favourite_items_json" not in cols:
        # An app.db built before task 03 has the SPEC v1.3 table (open view, pins), which Demo 0 never wrote.
        con.execute("DROP TABLE team_view_prefs")
    con.execute(_DDL)


def get(con: sqlite3.Connection, team_id: str) -> dict | None:
    _ensure(con)
    row = con.execute("SELECT favourite_items_json, favourite_charts_json FROM team_view_prefs WHERE team_id=?",
                      (team_id,)).fetchone()
    return {"items": json.loads(row[0]), "charts": json.loads(row[1])} if row else None


def save(con: sqlite3.Connection, team_id: str, items: list[str], charts: list[str]) -> dict:
    """Save this team's Favourite view. Unknown item codes or charts are refused (ValueError); order is kept."""
    if not all(i in ITEMS for i in items) or not all(c in CHARTS for c in charts):
        raise ValueError("unknown item or chart")
    items, charts = list(dict.fromkeys(items)), list(dict.fromkeys(charts))
    _ensure(con)
    with transaction(con):
        con.execute("INSERT INTO team_view_prefs VALUES (?,?,?) ON CONFLICT(team_id) DO UPDATE SET "
                    "favourite_items_json=excluded.favourite_items_json, favourite_charts_json=excluded.favourite_charts_json",
                    (team_id, json.dumps(items), json.dumps(charts)))
        _log(con, team_id, "save_favourite", {"items": items, "charts": charts})
    return {"items": items, "charts": charts}


def reset(con: sqlite3.Connection, team_id: str) -> None:
    """Back to the Default view: the team's row is removed."""
    _ensure(con)
    with transaction(con):
        con.execute("DELETE FROM team_view_prefs WHERE team_id=?", (team_id,))
        _log(con, team_id, "reset_to_default", {})


def _log(con: sqlite3.Connection, team_id: str, action: str, payload: dict) -> None:
    con.execute("INSERT INTO ui_events (ts, team_id, cycle_id, screen, action, payload_json) "
                "VALUES (datetime('now'), ?, NULL, 'survey_overview', ?, ?)", (team_id, action, json.dumps(payload)))
