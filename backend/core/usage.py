"""Chat usage limits (SPEC 10): CHAT_LIMIT_PER_MANAGER_HOUR per rolling hour and CHAT_LIMIT_PER_TEAM_DAY per
calendar day. Both use the system clock (`chat_turns.ts`), not the demo date. Only messages that were sent to the
model count: core/chat_service.py stores every manager message in chat_turns with role "user" and sets the added
Part B column `counted` (1 = sent to the model, 0 = refused by the input check or by this limit). Step-screen buttons are
not counted [TBC].
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

PER_MANAGER_HOUR = 15  # [TBC] until the gw-sb-07 quota is known
PER_TEAM_DAY = 60  # [TBC]


def _limits() -> tuple[int, int]:
    try:
        import config
        return (getattr(config, "CHAT_LIMIT_PER_MANAGER_HOUR", PER_MANAGER_HOUR),
                getattr(config, "CHAT_LIMIT_PER_TEAM_DAY", PER_TEAM_DAY))
    except ImportError:
        return PER_MANAGER_HOUR, PER_TEAM_DAY


def limit_key(last_hour: int, today: int, per_hour: int | None = None, per_day: int | None = None) -> str | None:
    """Return USAGE_LIMIT_HOURLY / USAGE_LIMIT_DAILY when the next message would exceed a limit, else None."""
    h, d = _limits()
    if today >= (per_day if per_day is not None else d):
        return "USAGE_LIMIT_DAILY"
    if last_hour >= (per_hour if per_hour is not None else h):
        return "USAGE_LIMIT_HOURLY"
    return None


def check_usage(con: sqlite3.Connection, team_id: str, now: datetime | None = None) -> str | None:
    """Counts from chat_turns. Demo 0 has one signed-in manager (DEMO_MANAGER) who can switch between all teams, so
    the hourly count is across all teams; the daily count is per team. `ts` is compared through SQLite datetime(), so "YYYY-MM-DD HH:MM:SS" and ISO "T" forms both work; times are
    UTC (SQLite's datetime('now')), and the calendar day is the UTC day."""
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    hour_ago = (now - timedelta(hours=1)).isoformat(timespec="seconds")
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    ensure_counted_column(con)
    q = "SELECT COUNT(*) FROM chat_turns WHERE role='user' AND counted=1 AND datetime(ts) >= datetime(?)"
    last_hour = con.execute(q, (hour_ago,)).fetchone()[0]
    today = con.execute(q + " AND team_id=?", (day_start, team_id)).fetchone()[0]
    return limit_key(last_hour, today)


def ensure_counted_column(con: sqlite3.Connection) -> None:
    """Part B is app-owned and MAY gain columns (SPEC 3.1)."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(chat_turns)")}
    if "counted" not in cols:
        con.execute("ALTER TABLE chat_turns ADD COLUMN counted INTEGER NOT NULL DEFAULT 1")
