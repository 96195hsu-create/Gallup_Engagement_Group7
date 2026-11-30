"""What waits for the manager right now, so a manager who was away sees it first (user 2026-11-30, OPEN_ITEMS #106).

Code only: dates against clock.today(), no model, no survey numbers, no owner names. Shown on Home, as a count in the
sidebar and in the browser tab's title. Most urgent first. `tone`: late (past its date), today, soon (within SOON_DAYS),
idle (a cycle nobody worked on for IDLE_DAYS).
"""

from __future__ import annotations

import sqlite3
from datetime import date

import config
from core import clock
from core.messages import msg


def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def _count(n: int, name: str = "commitment") -> str:
    return f"{n} {name}" if n == 1 else f"{n} {name}s"


def attention(con: sqlite3.Connection, cycle: sqlite3.Row) -> list[dict]:
    from core.state_machine import stage
    from core.team_input import invite_row
    from tools.reminders import open_commitments

    today, at, cid = clock.today(), stage(cycle), cycle["cycle_id"]
    out: list[dict] = []

    def add(kind: str, tone: str, key: str, screen: int, n: int = 1, **values: str) -> None:
        out.append({"kind": kind, "tone": tone, "text": msg(key, **values), "screen": screen, "count": n})

    if cycle["reopened_from"] is not None:
        add("edit", "soon", "ATTN_EDIT", {1: 1, 2: 2, 3: 5, 4: 6, 5: 7}.get(at, 7))
    if at in (4, 5):
        if cycle["next_review_date"]:
            left = (date.fromisoformat(cycle["next_review_date"]) - today).days
            if left < 0:
                add("review", "late", "ATTN_REVIEW_LATE", 6 if at == 4 else 7, days=_days(-left))
            elif left == 0:
                add("review", "today", "ATTN_REVIEW_TODAY", 6 if at == 4 else 7)
            elif left <= config.ATTENTION_SOON_DAYS:
                add("review", "soon", "ATTN_REVIEW_SOON", 6 if at == 4 else 7, days=_days(left))
    if at == 4:
        # the tracker's own rule (api/views.track): past its date and not done
        left = [(date.fromisoformat(c["due_date"]) - today).days for c in open_commitments(con, cid) if c["due_date"]]
        late, soon = sum(d < 0 for d in left), sum(0 <= d <= config.ATTENTION_SOON_DAYS for d in left)
        if late:
            add("commitments", "late", "ATTN_LATE", 6, late, count=_count(late))
        if soon:
            add("due", "soon", "ATTN_DUE_SOON", 6, soon, count=_count(soon))
    if at in (1, 2, 3) and (invite := invite_row(con, cid)) is not None and invite["sent_on"] and invite["meeting_date"]:
        left = (date.fromisoformat(invite["meeting_date"]) - today).days
        if left < 0:
            add("meeting", "late", "ATTN_MEETING_PAST", 5, days=_days(-left))
        elif left == 0:
            add("meeting", "today", "ATTN_MEETING_TODAY", 5)
        elif left <= config.ATTENTION_SOON_DAYS:
            add("meeting", "soon", "ATTN_MEETING_SOON", 5, days=_days(left))
    if not out and at in (0, 1, 2, 3, 6):
        row = con.execute("SELECT MAX(date(ts)) FROM ui_events WHERE cycle_id=?", (cid,)).fetchone()
        last = row[0] or cycle["started_on"]
        away = (today - date.fromisoformat(last[:10])).days if last else 0
        if away >= config.ATTENTION_IDLE_DAYS:
            add("idle", "idle", "ATTN_IDLE", {0: 1, 1: 1, 2: 2, 3: 5, 6: 7}[at], days=_days(away))
    order = {"late": 0, "today": 1, "soon": 2, "idle": 3}
    return sorted(out, key=lambda a: order[a["tone"]])
