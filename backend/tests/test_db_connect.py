"""Opening and closing a database connection happen one at a time in the server (2026-11-16): with SQLite 3.51.0, two
threads closing connections at once deadlocked inside SQLite and every page stopped answering."""

import sqlite3
import threading

from core import db
from core.db import connect


def test_open_and_close_hold_the_one_lock(app_db, monkeypatch):
    held = []
    real_connect = sqlite3.connect

    class Watched(sqlite3.Connection):
        def close(self):
            held.append(("close", db._OPEN_CLOSE.locked()))
            super().close()

    def watched_connect(*a, **kw):
        held.append(("open", db._OPEN_CLOSE.locked()))
        return real_connect(*a, factory=Watched, **kw)

    monkeypatch.setattr(db.sqlite3, "connect", watched_connect)
    with connect() as con:
        con.execute("SELECT 1")
    assert held == [("open", True), ("close", True)]


def test_many_threads_open_and_close_without_hanging(app_db):
    def work():
        for _ in range(20):
            with connect() as con:
                con.execute("SELECT COUNT(*) FROM teams").fetchone()

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=20)
    assert not any(t.is_alive() for t in threads)
