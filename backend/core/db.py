"""SQLite access. Only code reads and writes the database; agents never do.

Autocommit (each statement is its own transaction) so no lock is held while a model call
runs; group writes that must land together with `transaction(con)`. WAL lets readers run
while one writer writes; busy_timeout makes concurrent writers wait instead of failing.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import config


# Columns added after the first build, so pulling a change does not reset a team's demo
_ADDED_COLUMNS = {"review_opened": "INTEGER NOT NULL DEFAULT 0", "reopened_from": "INTEGER", "deleted_on": "TEXT", "name": "TEXT",
                  "selected": "INTEGER NOT NULL DEFAULT 0"}
_upgraded: set[Path] = set()


def _upgrade(con: sqlite3.Connection, db: Path) -> None:
    if db in _upgraded:
        return
    have = {r[1] for r in con.execute("PRAGMA table_info(cycles)")}
    for column, kind in _ADDED_COLUMNS.items():
        if have and column not in have:
            con.execute(f"ALTER TABLE cycles ADD COLUMN {column} {kind}")
    if have:  # several active cycles per team (SPEC 15.1) replace the one-per-team index
        con.execute("DROP INDEX IF EXISTS one_active_cycle_per_team")
    if have:  # tables added after the first build
        from core import feedback, team_check

        feedback.ensure_table(con)
        team_check.ensure_table(con)
    _upgraded.add(db)


@contextmanager
def connect(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    db = path or config.APP_DB
    if not db.exists():
        raise FileNotFoundError(f"{db} not found. Run: uv run python pipeline/build_app_db.py")
    con = sqlite3.connect(db, timeout=30, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")  # WAL is set once at build time; it is stored in the file
    _upgrade(con, db)
    try:
        yield con
    finally:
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
