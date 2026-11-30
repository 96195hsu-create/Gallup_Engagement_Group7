"""Reminder previews (SPEC 4.15). Derived rows, never sent: the notifications module has only a no-op sender.

`schedule(con, cycle_id)` deletes the cycle's reminder rows and, if the cycle is still active, writes:
- for each open commitment (SPEC 5.3.9) WITH an owner and a due date: `due_7d` (due - 7 days), `due_1d` (due - 1 day)
  and `overdue` (the day after the due date), only if `cycles.owner_reminders_on`;
- `monday_summary` (the weekly summary) on each `cycles.summary_weekday` (0 = Monday, the default) from today() up to
  `next_review_date`, while the cycle has open commitments, only if `cycles.monday_summary_on`.

Run it at Confirm meeting record, Confirm review, every progress / due date / owner / toggle change, every today()
change and when a cycle closes (SPEC 4.15).
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from core import clock

OWNER_KINDS = (("due_7d", -7), ("due_1d", -1), ("overdue", 1))


def _review_confirmed(con: sqlite3.Connection, cycle_id: int) -> bool:
    try:
        return con.execute("SELECT 1 FROM records WHERE cycle_id=? AND kind='review' LIMIT 1", (cycle_id,)).fetchone() \
            is not None
    except sqlite3.OperationalError:  # no records table in this schema
        return False


def current_state(row: sqlite3.Row, reviewed: bool) -> str:
    """SPEC 5.3.9: the team-confirmed status once a review was confirmed for it, otherwise the tracked progress.
    A status other than not_started can only come from a confirmed review, so it is used even across cycles."""
    status, progress = row["status"], row["progress"]
    if reviewed or (status and status != "not_started"):
        return status or "not_started"
    return progress or "not_started"


def open_commitments(con: sqlite3.Connection, cycle_id: int) -> list[sqlite3.Row]:
    reviewed = _review_confirmed(con, cycle_id)
    rows = con.execute("SELECT * FROM commitments WHERE cycle_id=? AND COALESCE(retired, 0)=0 ORDER BY commitment_id",
                       (cycle_id,)).fetchall()
    return [r for r in rows if current_state(r, reviewed) != "done"]


def _weekdays(start: date, end: date, weekday: int = 0) -> list[date]:
    first = start + timedelta(days=(weekday - start.weekday()) % 7)
    return [first + timedelta(weeks=n) for n in range(((end - first).days // 7) + 1)] if first <= end else []


def _day(cycle) -> int:
    day = cycle["summary_weekday"] if "summary_weekday" in cycle.keys() else 0
    return day if isinstance(day, int) and 0 <= day <= 6 else 0


def schedule(con: sqlite3.Connection, cycle_id: int) -> None:
    """Replace the cycle's derived reminder rows; never sends anything."""
    cycle = con.execute("SELECT * FROM cycles WHERE cycle_id=?", (cycle_id,)).fetchone()
    con.execute("DELETE FROM reminders WHERE cycle_id=?", (cycle_id,))
    if cycle is None or ("status" in cycle.keys() and cycle["status"] != "active"):
        return
    rows = open_commitments(con, cycle_id)
    insert = "INSERT INTO reminders (cycle_id, commitment_id, recipient, kind, scheduled_on) VALUES (?,?,?,?,?)"
    if cycle["owner_reminders_on"]:
        for row in rows:
            if row["owner_member_id"] is None or not row["due_date"]:
                continue
            due = date.fromisoformat(row["due_date"])
            con.executemany(insert, [(cycle_id, row["commitment_id"], "owner", kind, (due + timedelta(days=d)).isoformat())
                                     for kind, d in OWNER_KINDS])
    if cycle["monday_summary_on"] and rows and cycle["next_review_date"]:
        end = date.fromisoformat(cycle["next_review_date"])
        con.executemany(insert, [(cycle_id, None, "manager", "monday_summary", m.isoformat())
                                 for m in _weekdays(clock.today(), end, _day(cycle))])
