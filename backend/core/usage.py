"""Chat usage limits `check_usage` (SPEC v1.7 10; task 04 section 8), counted from `chat_turns`.

CHAT_LIMIT_PER_MANAGER_HOUR messages per manager per rolling hour, CHAT_LIMIT_PER_TEAM_DAY per team per calendar day
[TBC]. Each team has one manager in the app, so the manager's count is the team's. The limits protect the GW quota,
so they use the real clock (UTC, like `chat_turns.ts`), not the demo date. Buttons on step screens are not counted.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

import config


def check_usage(con: sqlite3.Connection, team_id: str, now: datetime | None = None) -> str | None:
    """None, or the fixed message key: USAGE_LIMIT_DAILY | USAGE_LIMIT_HOURLY."""
    now = now or datetime.now(timezone.utc)
    stamp = "%Y-%m-%d %H:%M:%S"

    def count(since: datetime) -> int:
        return con.execute("SELECT COUNT(*) FROM chat_turns WHERE team_id=? AND role='user' AND ts > ?",
                           (team_id, since.strftime(stamp))).fetchone()[0]

    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(microseconds=1)
    if count(day_start) >= config.CHAT_LIMIT_PER_TEAM_DAY:
        return "USAGE_LIMIT_DAILY"
    if count(now - timedelta(hours=1)) >= config.CHAT_LIMIT_PER_MANAGER_HOUR:
        return "USAGE_LIMIT_HOURLY"
    return None
