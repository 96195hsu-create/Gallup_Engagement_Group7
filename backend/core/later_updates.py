"""What happened to a commitment after its cycle was finished (user 2026-11-30, OPEN_ITEMS #107).

A finished cycle's records never change (AGENTS rule 6): the status the team confirmed at the review stays in
`commitments` and in the review record. A later status is a new row here, with its date, and the newest row is what the
screens show next to the confirmed one. Only commitments left in a finished cycle: one that was brought into a running
cycle is updated there.
"""

from __future__ import annotations

import sqlite3

from core import clock

SCHEMA = """CREATE TABLE IF NOT EXISTS commitment_updates (   -- append only
    update_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    commitment_id INTEGER NOT NULL REFERENCES commitments(commitment_id),
    status        TEXT NOT NULL CHECK (status IN ('not_started', 'in_progress', 'done')),
    updated_on    TEXT NOT NULL
)"""
STATUSES = ("not_started", "in_progress", "done")


def ensure_table(con: sqlite3.Connection) -> None:
    con.execute(SCHEMA)


def latest(con: sqlite3.Connection) -> dict[int, dict]:
    """commitment_id -> its newest later status and the day it was set."""
    return {r["commitment_id"]: {"status": r["status"], "on": r["updated_on"]} for r in con.execute(
        "SELECT commitment_id, status, updated_on FROM commitment_updates WHERE update_id IN "
        "(SELECT MAX(update_id) FROM commitment_updates GROUP BY commitment_id)")}


def brought(con: sqlite3.Connection) -> set[int]:
    """Commitments waiting in a running cycle's meeting draft: they move there when its record is confirmed."""
    return {r[0] for r in con.execute("SELECT k.commitment_id FROM carryovers k JOIN cycles c ON c.cycle_id = k.to_cycle_id "
                                      "WHERE k.choice='bring' AND c.status='active'")}


def update(con: sqlite3.Connection, team_id: str, commitment_id: object, status: object) -> str | None:
    """Add a later status. Returns why not, or None when it was added. The caller holds the transaction."""
    if status not in STATUSES:
        return "Choose a status."
    row = con.execute("SELECT c.commitment_id FROM commitments c JOIN cycles y USING (cycle_id) WHERE c.commitment_id=? AND "
                      "y.team_id=? AND y.status='closed' AND y.deleted_on IS NULL AND c.retired=0",
                      (commitment_id if type(commitment_id) is int else None, team_id)).fetchone()
    if row is None:
        return "This commitment is not in a finished cycle."
    if row["commitment_id"] in brought(con):
        return "This commitment was brought into the current cycle. Update it there."
    con.execute("INSERT INTO commitment_updates (commitment_id, status, updated_on) VALUES (?,?,?)",
                (row["commitment_id"], status, clock.today().isoformat()))
    return None
