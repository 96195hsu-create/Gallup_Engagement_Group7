"""Drafts and records (SPEC 3.2). Phase P3.

Rules this module will enforce:
- Model output only ever creates drafts; only code writes them (new version each time).
- Nothing overwrites a record: a change writes a new version and sets replaced_by on the old one.
- frozen_values_json stores the display value of every placeholder at confirmation.
"""

from __future__ import annotations

import json
import sqlite3


def new_draft(con: sqlite3.Connection, cycle_id: int, kind: str, source: str, payload_json: str,
              based_on: dict, review_round: int | None = None) -> int:
    """Write the next version of a draft kind. Never touches records."""
    version = con.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 FROM drafts WHERE cycle_id=? AND kind=? AND review_round IS ?",
        (cycle_id, kind, review_round)).fetchone()[0]
    cur = con.execute(
        "INSERT INTO drafts (cycle_id, kind, review_round, version, source, based_on_json, json, needs_review, created_at) "
        "VALUES (?,?,?,?,?,?,?,0,datetime('now'))",
        (cycle_id, kind, review_round, version, source, json.dumps(based_on), payload_json))
    return cur.lastrowid


def current_draft(con: sqlite3.Connection, cycle_id: int, kind: str, review_round: int | None = None):
    return con.execute("SELECT * FROM drafts WHERE cycle_id=? AND kind=? AND review_round IS ? ORDER BY version DESC LIMIT 1",
                       (cycle_id, kind, review_round)).fetchone()


def confirm_record(*args, **kwargs):
    raise NotImplementedError("Phase P3")


def edit_record(*args, **kwargs):
    raise NotImplementedError("Not in Demo 0")
