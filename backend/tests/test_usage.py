"""Chat usage limits (SPEC 10, 13.3 #22): system clock, only counted messages."""

import sqlite3
from datetime import datetime, timedelta

from core.usage import check_usage, limit_key


def test_limit_key():
    assert limit_key(14, 14, 15, 60) is None
    assert limit_key(15, 15, 15, 60) == "USAGE_LIMIT_HOURLY"  # the 16th message in an hour
    assert limit_key(3, 60, 15, 60) == "USAGE_LIMIT_DAILY"  # the 61st in a day


def test_counts_only_messages_sent_to_the_model():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE chat_turns (turn_id INTEGER PRIMARY KEY, team_id TEXT, ts TEXT, role TEXT, text TEXT)")
    now = datetime(2026, 10, 26, 15, 0, 0)
    rows = [("T006", (now - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S"), "user", "q") for i in range(15)]
    con.executemany("INSERT INTO chat_turns (team_id, ts, role, text) VALUES (?,?,?,?)", rows)
    assert check_usage(con, "T006", now) == "USAGE_LIMIT_HOURLY"
    con.execute("UPDATE chat_turns SET counted=0 WHERE turn_id=1")  # a refused message does not count
    assert check_usage(con, "T006", now) is None
    assert check_usage(con, "T006", now + timedelta(hours=2)) is None
