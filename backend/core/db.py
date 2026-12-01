"""SQLite access. Only code reads and writes the database; agents never do.

Autocommit (each statement is its own transaction) so no lock is held while a model call
runs; group writes that must land together with `transaction(con)`. WAL lets readers run
while one writer writes; busy_timeout makes concurrent writers wait instead of failing.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import config


# Columns added after the first build, so pulling a change does not reset a team's demo
_ADDED_COLUMNS = {"review_opened": "INTEGER NOT NULL DEFAULT 0", "reopened_from": "INTEGER", "deleted_on": "TEXT", "name": "TEXT",
                  "selected": "INTEGER NOT NULL DEFAULT 0",
                  "summary_weekday": "INTEGER NOT NULL DEFAULT 0"}  # the manager's weekly summary day, 0 = Monday (2026-11-23)
_upgraded: set[Path] = set()
# Open and close one connection at a time: with SQLite 3.51.0 two threads closing WAL connections at once deadlocked
# inside SQLite and the whole server stopped answering (2026-11-16). Both take milliseconds.
_OPEN_CLOSE = threading.Lock()


_UPGRADE = threading.Lock()  # one thread upgrades a file; the others wait, then see it done (no ALTERs racing)


def _upgrade(con: sqlite3.Connection, db: Path) -> None:
    if db in _upgraded:
        return
    with _UPGRADE:
        if db not in _upgraded:
            _upgrade_now(con, db)


def _upgrade_now(con: sqlite3.Connection, db: Path) -> None:
    have = {r[1] for r in con.execute("PRAGMA table_info(cycles)")}
    for column, kind in _ADDED_COLUMNS.items():
        if have and column not in have:
            con.execute(f"ALTER TABLE cycles ADD COLUMN {column} {kind}")
    if have:  # several active cycles per team (SPEC 15.1) replace the one-per-team index
        con.execute("DROP INDEX IF EXISTS one_active_cycle_per_team")
    # a commitment's action-plan name and "done when" (user request 2026-11-22)
    commitment_cols = {r[1] for r in con.execute("PRAGMA table_info(commitments)")}
    for column in ("name", "done_when"):
        if commitment_cols and column not in commitment_cols:
            con.execute(f"ALTER TABLE commitments ADD COLUMN {column} TEXT")
    if have:  # tables added after the first build
        from core import checkin, feedback, later_updates, team_check

        feedback.ensure_table(con)
        team_check.ensure_table(con)
        later_updates.ensure_table(con)
        checkin.ensure_table(con)
    _upgraded.add(db)


@contextmanager
def connect(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    db = path or config.APP_DB
    if not db.exists():
        raise FileNotFoundError(f"{db} not found. Run: uv run python pipeline/build_app_db.py")
    with _OPEN_CLOSE:
        con = sqlite3.connect(db, timeout=30, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")  # WAL is set once at build time; it is stored in the file
    _upgrade(con, db)
    try:
        yield con
    finally:
        with _OPEN_CLOSE:
            con.close()


@contextmanager
def transaction(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Writes that must land together. Never call a model inside one."""
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    con.execute("COMMIT")
