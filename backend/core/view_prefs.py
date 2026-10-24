"""Survey overview Favorite view per team (SPEC v1.7 3.1 `team_view_prefs`, 6.5; task 03 A5).

No row = Default view. The row holds item codes and chart names only, never data. It changes only when the manager
clicks Save or Reset in the confirm dialog (`CONFIRM_SAVE_FAVORITE` / `CONFIRM_RESET_FAVORITE`); the model never
changes it (AGENTS rule 5). Every change is logged in `ui_events`.
"""

from __future__ import annotations

import json
import sqlite3

import config
from core import clock
from core.db import transaction

ITEMS = set(config.ITEM_IDS)  # Q00 to Q12
CHARTS = {"change_by_item", "need_levels", "cross_period_trends"}  # SPEC 6.4 views a Favorite may add
# How the selected items are drawn (one of these; heatmap when none) and the need levels as a line chart
# (team decision 2026-10-19, spec/OPEN_ITEMS.md #27).
ITEM_STYLES = {"items_heatmap", "items_line"}  # change bars are the change_by_item chart, so not a style too
# The charts shown on the page, at most MAX_CHARTS of them (team decision 2026-10-20, spec/OPEN_ITEMS.md #27).
VIEWS = {"selected_items", "change_by_item", "need_levels", "cross_period_trends"}
CHARTS |= ITEM_STYLES | VIEWS | {"need_levels_line"}

# Same table as in pipeline/app_schema.sql, so an older app.db gets it without a rebuild.
_DDL = ("CREATE TABLE IF NOT EXISTS team_view_prefs (team_id TEXT PRIMARY KEY REFERENCES teams(team_id), "
        "favorite_items_json TEXT NOT NULL, favorite_charts_json TEXT NOT NULL, saved_on TEXT NOT NULL)")


def _ensure(con: sqlite3.Connection) -> None:
    cols = {r[1] for r in con.execute("PRAGMA table_info(team_view_prefs)")}
    if cols and "saved_on" not in cols:
        # An older app.db: the SPEC v1.3 table (open view, pins; never written) or the v1.5 one ("favourite_*").
        old = (con.execute("SELECT team_id, favourite_items_json, favourite_charts_json FROM team_view_prefs").fetchall()
               if "favourite_items_json" in cols else [])
        con.execute("DROP TABLE team_view_prefs")
        con.execute(_DDL)
        con.executemany("INSERT INTO team_view_prefs VALUES (?,?,?,?)", [(*r, clock.today().isoformat()) for r in old])
    con.execute(_DDL)


def get(con: sqlite3.Connection, team_id: str) -> dict | None:
    _ensure(con)
    row = con.execute("SELECT favorite_items_json, favorite_charts_json FROM team_view_prefs WHERE team_id=?",
                      (team_id,)).fetchone()
    return {"items": json.loads(row[0]), "charts": json.loads(row[1])} if row else None


def save(con: sqlite3.Connection, team_id: str, items: list[str], charts: list[str]) -> dict:
    """Save this team's Favorite view; order is kept. Refused (ValueError): unknown item codes or charts, more than
    one item style, more than MAX_CHARTS charts, or a line chart with more than LINE_MAX_ITEMS items."""
    if not all(i in ITEMS for i in items) or not all(c in CHARTS for c in charts):
        raise ValueError("unknown item or chart")
    items, charts = list(dict.fromkeys(items)), list(dict.fromkeys(charts))
    if len(ITEM_STYLES.intersection(charts)) > 1:
        raise ValueError("more than one item style")
    if len(VIEWS.intersection(charts)) > config.MAX_CHARTS:
        raise ValueError("too many charts")
    if "items_line" in charts and len(items) > config.LINE_MAX_ITEMS:
        raise ValueError("too many items for a line chart")
    _ensure(con)
    with transaction(con):
        con.execute("INSERT INTO team_view_prefs VALUES (?,?,?,?) ON CONFLICT(team_id) DO UPDATE SET "
                    "favorite_items_json=excluded.favorite_items_json, favorite_charts_json=excluded.favorite_charts_json, "
                    "saved_on=excluded.saved_on", (team_id, json.dumps(items), json.dumps(charts), clock.today().isoformat()))
        _log(con, team_id, "save_favorite", {"items": items, "charts": charts})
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
