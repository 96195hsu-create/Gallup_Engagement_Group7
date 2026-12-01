"""Calendar file and chat message for the manager's own tools (judges' feedback, 2026-11-16).

No account is connected: the manager downloads an .ics file (iCalendar, RFC 5545) and imports it into Outlook or
Google Calendar, or copies a short message into Teams or Slack. Both hold only this cycle's plan: the team
conversation (from the invitation), the review date and each commitment's due date. No owner names (AGENTS rule 20:
owners are for reminders and the plan check only) and no survey numbers.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

import config
from core import clock


def _plan(con: sqlite3.Connection, cycle: sqlite3.Row) -> dict:
    from core.team_input import invite_row

    invite = invite_row(con, cycle["cycle_id"])
    meeting = None
    if invite is not None and invite["sent_on"]:
        meeting = {"date": invite["meeting_date"], "start": invite["start_time"], "minutes": invite["length_min"],
                   "place": invite["location"] or ""}
    commitments = [dict(r) for r in con.execute(
        "SELECT commitment_id, item_id, text, due_date FROM commitments WHERE cycle_id=? AND retired=0 ORDER BY due_date, "
        "commitment_id", (cycle["cycle_id"],))]
    return {"meeting": meeting, "review": cycle["next_review_date"], "commitments": commitments}


def _alarm(trigger: str, text: str) -> list[str]:
    """A reminder the calendar app shows itself (RFC 5545 VALARM), so the manager is reminded without the app sending
    anything (UX review item 23)."""
    return ["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:{trigger}", f"DESCRIPTION:{_escape(text)}", "END:VALARM"]


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _link(page: str, team_id: str) -> list[str]:
    """The page to come back to, as the event's link and in its text (some calendars show only one of them)."""
    url = f"{config.APP_URL}{page}?team={team_id}"  # opens the right team for an account with several
    return [f"URL:{url}", f"DESCRIPTION:{_escape('Open EnvolAI: ' + url)}"]


# the page and the words for "come back to this", by the cycle's stage (core/state_machine.stage)
BACK_TO = {0: ("/results", "Read the results"), 1: ("/results", "Read the results"), 2: ("/kit", "Prepare the team conversation"),
           3: ("/meeting", "Record what the team decided"), 4: ("/track", "Update the commitments"),
           5: ("/review", "Check in with the team"), 6: ("/review", "Finish the cycle or keep going")}


def remind_ics(cycle: sqlite3.Row, team_name: str, on: date) -> str:
    """One reminder at 9:00 on the chosen day, to pick the cycle up where it was left (user 2026-11-30). The manager's
    own calendar reminds them; the app sends nothing. No survey numbers, no names."""
    from core.state_machine import stage

    page, what = BACK_TO[stage(cycle)]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EnvolAI//Reminder//EN", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
             f"UID:back-{cycle['cycle_id']}-{on:%Y%m%d}@envolai", f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%SZ}",
             f"DTSTART:{on:%Y%m%d}T090000", f"DTEND:{on:%Y%m%d}T091500", f"SUMMARY:{_escape(f'{what} · {team_name}')}",
             *_link(page, cycle["team_id"]), *_alarm("PT0M", what), "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def ics(con: sqlite3.Connection, cycle: sqlite3.Row, team_name: str) -> str:
    plan = _plan(con, cycle)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%SZ")
    events = []

    def all_day(uid: str, day: str, summary: str, week_before: bool = False) -> None:
        start = date.fromisoformat(day)
        # reminder the working day before (all-day events start at midnight, so -P1D is 00:00 the day before; -PT15H
        # is 09:00 the day before)
        events.append(["BEGIN:VEVENT", f"UID:{uid}@envolai", f"DTSTAMP:{stamp}",
                       f"DTSTART;VALUE=DATE:{start:%Y%m%d}", f"DTEND;VALUE=DATE:{start + timedelta(days=1):%Y%m%d}",
                       f"SUMMARY:{_escape(summary)}", *_link("/track", cycle["team_id"]), *_alarm("-PT15H", summary),
                       *(_alarm("-P6DT15H", summary) if week_before else []), "END:VEVENT"])

    if plan["meeting"]:
        m = plan["meeting"]
        start = datetime.fromisoformat(f"{m['date']}T{m['start']}")
        events.append(["BEGIN:VEVENT", f"UID:meeting-{cycle['cycle_id']}@envolai", f"DTSTAMP:{stamp}",
                       f"DTSTART:{start:%Y%m%dT%H%M%S}", f"DTEND:{start + timedelta(minutes=m['minutes']):%Y%m%dT%H%M%S}",
                       f"SUMMARY:{_escape(f'Team conversation · {team_name}')}", f"LOCATION:{_escape(m['place'])}",
                       *_link("/kit", cycle["team_id"]), *_alarm("-P1D", "Team conversation tomorrow: open the kit in EnvolAI"),
                       "END:VEVENT"])
    if plan["review"]:
        all_day(f"review-{cycle['cycle_id']}-{cycle['review_round']}", plan["review"],
                f"Review the team's commitments · {team_name}", week_before=True)
        # a five-minute look every week until the review, on the day chosen for the weekly summary (user 2026-11-30)
        first, until = clock.today() + timedelta(days=1), date.fromisoformat(plan["review"])
        first += timedelta(days=((cycle["summary_weekday"] or 0) - first.weekday()) % 7)
        from core import checkin  # it imports this module

        meets = checkin.row(con, cycle)
        if cycle["monday_summary_on"] and plan["commitments"] and first < until and not (meets and meets["repeats"] != "once"):
            events.append(["BEGIN:VEVENT", f"UID:weekly-{cycle['cycle_id']}-{cycle['review_round']}@envolai",
                           f"DTSTAMP:{stamp}", f"DTSTART:{first:%Y%m%d}T090000", f"DTEND:{first:%Y%m%d}T091500",
                           f"RRULE:FREQ=WEEKLY;UNTIL={until:%Y%m%d}T000000",
                           f"SUMMARY:{_escape(f'Update the commitments · {team_name}')}", *_link("/track", cycle["team_id"]),
                           *_alarm("PT0M", "Five minutes: update the commitments"), "END:VEVENT"])
    for c in plan["commitments"]:
        if c["due_date"]:
            all_day(f"due-{c['commitment_id']}", c["due_date"], f"Due: {c['text']}")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EnvolAI//Team plan//EN", "CALSCALE:GREGORIAN"]
    lines += [line for e in events for line in e] + ["END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def meeting_ics(con: sqlite3.Connection, cycle: sqlite3.Row, team_name: str) -> str | None:
    """The team conversation alone, with the invitation text, for the manager to open in Outlook or Google Calendar
    and send to the team from there (step 3, user decision 2026-11-16). None until the invitation is sent."""
    import json

    from core.team_input import invite_row

    invite = invite_row(con, cycle["cycle_id"])
    if invite is None or not invite["sent_on"]:
        return None
    text = json.loads(invite["message"])
    start = datetime.fromisoformat(f"{invite['meeting_date']}T{invite['start_time']}")
    stamp = datetime.now().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EnvolAI//Team conversation//EN", "CALSCALE:GREGORIAN",
             "BEGIN:VEVENT", f"UID:meeting-{cycle['cycle_id']}@envolai", f"DTSTAMP:{stamp}",
             f"DTSTART:{start:%Y%m%dT%H%M%S}", f"DTEND:{start + timedelta(minutes=invite['length_min']):%Y%m%dT%H%M%S}",
             f"SUMMARY:{_escape(text.get('subject') or f'Team conversation · {team_name}')}",
             f"DESCRIPTION:{_escape(text.get('body') or '')}", f"LOCATION:{_escape(invite['location'] or '')}",
             *_alarm("-P1D", "Team conversation tomorrow"), "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def message(con: sqlite3.Connection, cycle: sqlite3.Row, team_name: str) -> str:
    """A short plain-text plan to paste into Teams or Slack."""
    plan = _plan(con, cycle)
    lines = [f"{team_name}: what we agreed"]
    lines += [f"• {c['text']}" + (f" (by {c['due_date']})" if c["due_date"] else "") for c in plan["commitments"]]
    if not plan["commitments"]:
        lines.append("• No commitments recorded yet.")
    if plan["review"]:
        lines.append(f"We review how it went on {plan['review']}.")
    lines.append(f"(From EnvolAI, {clock.today().isoformat()})")
    return "\n".join(lines)
