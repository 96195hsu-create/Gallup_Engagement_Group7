"""The check-in meeting (user 2026-11-30, OPEN_ITEMS #108): the team agrees together where each commitment stands.

The manager picks a day, a time and how often; the invitation opens in their own email app and the calendar file holds
the series, so the app sends nothing. One meeting is the review itself and moves the review date; a repeating one runs
until the review. No survey numbers, no owner names: the text lists the commitments as stored (names already replaced).
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime, timedelta

from core import clock
from core.calendar_export import _alarm, _escape
from core.team_members import all_names, replace_names

SCHEMA = """CREATE TABLE IF NOT EXISTS checkins (   -- append only: the newest row of a round is the plan
    checkin_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id     INTEGER NOT NULL REFERENCES cycles(cycle_id),
    review_round INTEGER NOT NULL,
    meeting_date TEXT NOT NULL,
    start_time   TEXT NOT NULL,
    length_min   INTEGER NOT NULL,
    place        TEXT NOT NULL DEFAULT '',
    repeats      TEXT NOT NULL,
    planned_on   TEXT NOT NULL
)"""
LENGTHS = (15, 30, 45)
REPEATS = {"once": None, "weekly": "FREQ=WEEKLY", "two_weeks": "FREQ=WEEKLY;INTERVAL=2", "monthly": "FREQ=MONTHLY"}
TIME = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")


def ensure_table(con: sqlite3.Connection) -> None:
    con.execute(SCHEMA)


def row(con: sqlite3.Connection, cycle: sqlite3.Row) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM checkins WHERE cycle_id=? AND review_round=? ORDER BY checkin_id DESC LIMIT 1",
                       (cycle["cycle_id"], cycle["review_round"])).fetchone()


def _day(value: object) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def requirements(cycle: sqlite3.Row, body: dict) -> list:
    day = _day(body.get("meeting_date"))
    return [("checkin_details", lambda: day is not None and day >= clock.today()
             and isinstance(body.get("start_time"), str) and TIME.fullmatch(body["start_time"]) is not None
             and body.get("length_min") in LENGTHS and body.get("repeats", "once") in REPEATS),
            ("checkin_repeat", lambda: body.get("repeats", "once") == "once" or not cycle["next_review_date"]
             or day.isoformat() < cycle["next_review_date"])]


def plan(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict) -> None:
    """Save the plan; a single meeting is the review, so the review date follows it. The caller holds the transaction."""
    place = replace_names(str(body.get("place") or "").strip()[:200], all_names(con, cycle["team_id"]))
    con.execute("INSERT INTO checkins (cycle_id, review_round, meeting_date, start_time, length_min, place, repeats, planned_on) "
                "VALUES (?,?,?,?,?,?,?,?)", (cycle["cycle_id"], cycle["review_round"], body["meeting_date"], body["start_time"],
                                             body["length_min"], place, body.get("repeats", "once"), clock.today().isoformat()))
    if body.get("repeats", "once") == "once":
        con.execute("UPDATE cycles SET next_review_date=? WHERE cycle_id=?", (body["meeting_date"], cycle["cycle_id"]))


def _commitments(con: sqlite3.Connection, cycle: sqlite3.Row) -> list[str]:
    return [r["text"] for r in con.execute("SELECT text FROM commitments WHERE cycle_id=? AND retired=0 ORDER BY commitment_id",
                                           (cycle["cycle_id"],))]


def text(con: sqlite3.Connection, cycle: sqlite3.Row, planned: sqlite3.Row) -> dict:
    """The invitation as the manager's email app opens it: fixed wording and the plan's own words."""
    day = date.fromisoformat(planned["meeting_date"])
    often = {"once": "", "weekly": ", then every week until the review", "two_weeks": ", then every two weeks until the review",
             "monthly": ", then every month until the review"}[planned["repeats"]]
    lines = ["Hi team,", "", f"Let's meet for {planned['length_min']} minutes on {day:%A}, {day:%B} {day.day}, at "
             f"{planned['start_time']}{often}" + (f" ({planned['place']})" if planned["place"] else "") + ".", "",
             "What we agreed:", *[f"- {c}" for c in _commitments(con, cycle)], "",
             "We decide together where each one stands: done, in progress or not started.",
             "Then two questions: did we do what we said, and did it make a difference?"]
    return {"subject": "Check-in: where are we with what we agreed?", "body": "\n".join(lines)}


def view(con: sqlite3.Connection, cycle: sqlite3.Row) -> dict:
    planned = row(con, cycle)
    review = cycle["next_review_date"]
    tomorrow = (clock.today() + timedelta(days=1)).isoformat()
    return {"planned": None if planned is None else {**{k: planned[k] for k in ("meeting_date", "start_time", "length_min", "place", "repeats", "planned_on")},
                                                     **text(con, cycle, planned)},
            "defaults": {"meeting_date": max(review, tomorrow) if review else tomorrow, "start_time": "10:00", "length_min": LENGTHS[0],
                         "place": planned["place"] if planned else "", "repeats": "once"},
            "lengths": list(LENGTHS), "review_date": review}


def ics(con: sqlite3.Connection, cycle: sqlite3.Row, team_name: str) -> str | None:
    planned = row(con, cycle)
    if planned is None:
        return None
    start = datetime.fromisoformat(f"{planned['meeting_date']}T{planned['start_time']}")
    rule = REPEATS[planned["repeats"]]
    until = (cycle["next_review_date"] or planned["meeting_date"]).replace("-", "")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EnvolAI//Check-in//EN", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
             f"UID:checkin-{cycle['cycle_id']}-{cycle['review_round']}@envolai", f"SEQUENCE:{planned['checkin_id']}",
             f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%SZ}", f"DTSTART:{start:%Y%m%dT%H%M%S}",
             f"DTEND:{start + timedelta(minutes=planned['length_min']):%Y%m%dT%H%M%S}",
             *([f"RRULE:{rule};UNTIL={until}T235959"] if rule else []),
             f"SUMMARY:{_escape(f'Check-in · {team_name}')}", f"DESCRIPTION:{_escape(text(con, cycle, planned)['body'])}",
             f"LOCATION:{_escape(planned['place'])}", *_alarm("-P1D", "Team check-in tomorrow"), "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def agreed_ids(body: dict) -> list[str]:
    """The commitments the team agreed on in the meeting: only ones this review records."""
    known = set(body.get("statuses") or {})
    return sorted({str(i) for i in body.get("agreed") or [] if str(i) in known}, key=int) if isinstance(body.get("agreed"), list) else []
