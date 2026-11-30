"""Optional steps 3 Invite the team and 4 Gather input (SPEC 15.2, built early at the team's request: OPEN_ITEMS #60).

They never change `cycles.step` (internal Demo 0 numbering, OPEN_ITEMS #46), so step 5 does not wait for them; they
close once the meeting record is confirmed.

Step 3 goes out through the manager's own email app and calendar (user decision 2026-11-16): no account is connected
and the app sends nothing itself. Plan & Follow-up `invite_message` drafts the text (no survey numbers; template
fallback); Send records what the manager sent from their email app; the calendar file holds the meeting. Replies
arrive in the manager's calendar, and the manager records the counts here (Record replies). Remind records the date
the manager sent a reminder.
Step 4: one anonymous form per cycle (`input_forms`): a vote on which ticked topic to start with plus free questions,
stored with no identity, time or order. Below FORM_MIN_N responses nothing is shown (FORM_HIDDEN). Coach
`form_themes` groups the questions (fallback: the plain list); chosen questions go to the kit's "Questions from the
team".
"""

from __future__ import annotations

import hashlib
import json
import random
import sqlite3
from datetime import date, timedelta

import config
from core import clock
from core.agent_runner import mode_caller
from core.db import transaction
from core.messages import msg, unavailable
from core.records import new_draft
from core.team_members import all_names, replace_names

DEFAULT_START = "10:00"
MAX_QUESTIONS_PER_RESPONSE = 3
MAX_QUESTION_CHARS = 300


# ---------------------------------------------------------------- reading
def _latest_draft(con: sqlite3.Connection, cycle_id: int, kind: str) -> dict | None:
    row = con.execute("SELECT json, source FROM drafts WHERE cycle_id=? AND kind=? ORDER BY version DESC LIMIT 1",
                      (cycle_id, kind)).fetchone()
    return None if row is None else {**json.loads(row["json"]), "source": row["source"]}


def invite_row(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM invites WHERE cycle_id=? ORDER BY invite_id DESC LIMIT 1", (cycle_id,)).fetchone()


def form_row(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM input_forms WHERE cycle_id=? ORDER BY form_id DESC LIMIT 1", (cycle_id,)).fetchone()


def _kit(con, cycle_id) -> dict | None:
    return _latest_draft(con, cycle_id, "kit")


def _headcount(con, team_id: str) -> int:
    row = con.execute("SELECT headcount FROM teams WHERE team_id=?", (team_id,)).fetchone()
    return int(row["headcount"] or 0) if row else 0


def _seed(*parts: object) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def default_length(con, cycle_id: int) -> int:
    kit = _kit(con, cycle_id)
    minutes = kit.get("minutes") if kit else None
    return minutes if minutes in config.INVITE_LENGTH_OPTIONS else 30


def _form_options(con, cycle: sqlite3.Row) -> list[dict]:
    """The topics the team can vote to start with: the kit's ticked items (strength first)."""
    kit = _kit(con, cycle["cycle_id"])
    ids = (kit or {}).get("ticked_items") or []
    meta = {r["item_id"]: dict(r) for r in con.execute("SELECT item_id, short_name, text FROM items")}
    return [{"item_id": i, "short_name": meta[i]["short_name"], "text": meta[i]["text"]} for i in ids if i in meta]


def _form_is_open(form: sqlite3.Row | None, cycle: sqlite3.Row) -> bool:
    # the form closes at the meeting start (the demo clock has days only, so it accepts answers until the day before),
    # and at the latest when the meeting record is confirmed (internal step 4); editing that record does not reopen it
    return form is not None and cycle["step"] < 4 and cycle["reopened_from"] is None \
        and clock.today().isoformat() < (form["closes_at"] or "")[:10]


def form_view(con, cycle: sqlite3.Row) -> dict:
    form = form_row(con, cycle["cycle_id"])
    count = int(form["response_count"] or 0) if form else 0
    shown = count >= config.FORM_MIN_N
    votes = json.loads(form["votes_json"] or "{}") if form else {}
    questions = json.loads(form["questions_json"] or "[]") if form else []
    kit = _kit(con, cycle["cycle_id"])
    closes = form["closes_at"] if form else None
    return {
        "form": None if form is None else {"opened_on": form["opened_on"], "closes_at": closes, "open": _form_is_open(form, cycle),
                                           "response_count": count,
                                           "reminder_on": (date.fromisoformat(closes[:10]) - timedelta(days=1)).isoformat()},
        "options": _form_options(con, cycle),
        "min_n": config.FORM_MIN_N,
        "shown": shown,
        "hidden_message": None if shown else msg("FORM_HIDDEN", n=str(config.FORM_MIN_N)),
        "votes": votes if shown else None,
        "questions": questions if shown else None,  # stored in random order, never with names or times
        "themes": _latest_draft(con, cycle["cycle_id"], "form_themes") if shown else None,
        "kit_questions": (kit or {}).get("questions_from_team", []),
        "kit_exists": kit is not None,
    }


def invite_view(con, cycle: sqlite3.Row, day: str | None = None, start: str | None = None) -> dict:
    sent = invite_row(con, cycle["cycle_id"])
    draft = _latest_draft(con, cycle["cycle_id"], "invite")
    details = draft or {}
    day = day or (sent["meeting_date"] if sent else None) or details.get("meeting_date")
    start = start or (sent["start_time"] if sent else None) or details.get("start_time") or DEFAULT_START
    return {
        "draft": draft,
        "sent": None if sent is None else {
            "meeting_date": sent["meeting_date"], "start_time": sent["start_time"], "length_min": sent["length_min"],
            "location": sent["location"], "message": json.loads(sent["message"]), "sent_on": sent["sent_on"],
            "replies": json.loads(sent["replies_json"] or "{}")},
        "length_options": list(config.INVITE_LENGTH_OPTIONS),
        "defaults": {"meeting_date": day, "start_time": start, "length_min": details.get("length_min") or default_length(con, cycle["cycle_id"]),
                     "location": details.get("location") or ""},
        "headcount": _headcount(con, cycle["team_id"]),
    }


# ---------------------------------------------------------------- requirements (state_machine.first_unmet)
def requirements(con, action: str, cycle: sqlite3.Row, body: dict) -> list:
    cid = cycle["cycle_id"]
    details = [("invite_details", lambda: bool(body.get("meeting_date")) and bool(body.get("start_time"))
                and body.get("length_min") in config.INVITE_LENGTH_OPTIONS
                and body["meeting_date"] > clock.today().isoformat())]
    kit = [("kit_exists", lambda: _kit(con, cid) is not None)]
    return {
        "draft_invite": kit + details,
        "send_invite": kit + details + [("invite_message", lambda: bool((body.get("subject") or "").strip())
                                   and bool((body.get("body") or "").strip()))],
        "remind_invite": kit + [("invite_sent", lambda: invite_row(con, cid) is not None)],
        "record_replies": kit + [("invite_sent", lambda: invite_row(con, cid) is not None),
                                 ("reply_counts", lambda: _reply_counts(body, _headcount(con, cycle["team_id"])) is not None)],
        "open_form": [("kit_exists", lambda: _kit(con, cid) is not None),
                      ("form_closes", lambda: bool(body.get("closes_at"))
                       and body["closes_at"][:10] > clock.today().isoformat())],
        "add_sample_responses": kit + [("form_open", lambda: _form_is_open(form_row(con, cid), cycle))],
        "group_form_questions": kit + [("form_min_n", lambda: (f := form_row(con, cid)) is not None
                                  and int(f["response_count"] or 0) >= config.FORM_MIN_N)],
        "set_start_topic": [("kit_exists", lambda: _kit(con, cid) is not None),
                            ("start_topic", lambda: body.get("item_id") in ((_kit(con, cid) or {}).get("ticked_items") or []))],
        "add_form_questions": [("kit_exists", lambda: _kit(con, cid) is not None),
                               ("form_min_n", lambda: (f := form_row(con, cid)) is not None
                                and int(f["response_count"] or 0) >= config.FORM_MIN_N),
                               ("questions_chosen", lambda: isinstance(body.get("questions"), list))],
    }.get(action, [])


# ---------------------------------------------------------------- step 3 actions
def draft_invite(con, cycle: sqlite3.Row, body: dict):
    from agents import plan_followup
    from core.dispatch import guard_context, session
    from core.state_machine import ActionResult

    details = {k: body.get(k) for k in ("meeting_date", "start_time", "length_min", "location")}
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    when = date.fromisoformat(details["meeting_date"])
    # only the meeting date, time and length may appear in the text (SPEC 15.2); written out the ways a model would
    allowed = [details["meeting_date"], details["start_time"], str(details["length_min"]),
               f"{when:%B} {when.day}, {when.year}", str(when.day), str(when.year), details["location"] or ""]
    ctx = guard_context(s, "invite_message", allowed)
    result = plan_followup.invite_message(mode_caller(con, cycle["team_id"]), **details, ctx=ctx)
    invite = result.output.model_dump() if result.output else plan_followup.invite_template(**details)
    new_draft(con, cycle["cycle_id"], "invite", result.source, json.dumps({**details, **invite}), {})
    return ActionResult(True, step=cycle["step"], message=None if result.error is None else unavailable(result.error))


def send_invite(con, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult

    total = _headcount(con, cycle["team_id"])
    # sent from the manager's email app; nobody has replied yet
    replies = {"accepted": 0, "maybe": 0, "declined": 0, "no_reply": total, "recorded": False}
    names = all_names(con, cycle["team_id"])
    message = {"subject": replace_names(body["subject"].strip(), names), "body": replace_names(body["body"].strip(), names),
               "kit_minutes": _kit(con, cycle["cycle_id"])["minutes"]}  # the length may differ on purpose; a later change may not
    with transaction(con):
        con.execute("INSERT INTO invites (cycle_id, meeting_date, start_time, length_min, location, message, sent_on, "
                    "replies_json) VALUES (?,?,?,?,?,?,?,?)",
                    (cycle["cycle_id"], body["meeting_date"], body["start_time"], body["length_min"],
                     (body.get("location") or "").strip(), json.dumps(message), clock.today().isoformat(),
                     json.dumps(replies)))
    return ActionResult(True, step=cycle["step"])


REPLY_KINDS = ("accepted", "maybe", "declined")


def _reply_counts(body: dict, total: int) -> dict | None:
    """The counts the manager read in their calendar: whole numbers, at most the team's headcount together."""
    try:
        counts = {k: int(body.get(k) or 0) for k in REPLY_KINDS}
    except (TypeError, ValueError):
        return None
    if any(v < 0 for v in counts.values()) or sum(counts.values()) > total:
        return None
    return {**counts, "no_reply": total - sum(counts.values())}


def record_replies(con, cycle: sqlite3.Row, body: dict):
    """The replies the manager sees in their calendar, as counts (no names)."""
    from core.state_machine import ActionResult

    row = invite_row(con, cycle["cycle_id"])
    replies = {**json.loads(row["replies_json"] or "{}"), **_reply_counts(body, _headcount(con, cycle["team_id"])),
               "recorded": True}
    con.execute("UPDATE invites SET replies_json=? WHERE invite_id=?", (json.dumps(replies), row["invite_id"]))
    return ActionResult(True, step=cycle["step"])


def remind_invite(con, cycle: sqlite3.Row, body: dict):
    """The manager sent a reminder from their email app: the date is recorded."""
    from core.state_machine import ActionResult

    row = invite_row(con, cycle["cycle_id"])
    replies = json.loads(row["replies_json"] or "{}")
    replies["reminded_on"] = clock.today().isoformat()
    con.execute("UPDATE invites SET replies_json=? WHERE invite_id=?", (json.dumps(replies), row["invite_id"]))
    return ActionResult(True, step=cycle["step"])


# ---------------------------------------------------------------- step 4 actions
def open_form(con, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult

    if form_row(con, cycle["cycle_id"]) is not None:  # one form per cycle; opening again changes nothing
        return ActionResult(True, step=cycle["step"])
    con.execute("INSERT INTO input_forms (cycle_id, opened_on, closes_at, response_count, votes_json, questions_json) "
                "VALUES (?,?,?,0,'{}','[]')", (cycle["cycle_id"], clock.today().isoformat(), body["closes_at"]))
    return ActionResult(True, step=cycle["step"])


def submit_response(con, cycle: sqlite3.Row, vote: str | None, questions: list[str]) -> str | None:
    """One anonymous answer to the team's form. Returns an error text, or None when stored. Nothing about who
    answered or when is kept: votes are counts, and the questions list is shuffled after every answer."""
    form = form_row(con, cycle["cycle_id"])
    if not _form_is_open(form, cycle):
        return "This form is closed."
    options = {o["item_id"] for o in _form_options(con, cycle)}
    if vote is not None and vote not in options:
        return "Choose one of the topics."
    texts = [q.strip()[:MAX_QUESTION_CHARS] for q in questions if q and q.strip()][:MAX_QUESTIONS_PER_RESPONSE]
    if vote is None and not texts:
        return "Choose a topic or write a question."
    names = all_names(con, cycle["team_id"])
    texts = [replace_names(t, names) for t in texts]  # names on the team list never reach the manager or a model
    with transaction(con):
        votes = json.loads(form["votes_json"] or "{}")
        if vote:
            votes[vote] = votes.get(vote, 0) + 1
        stored = json.loads(form["questions_json"] or "[]") + texts
        random.shuffle(stored)
        con.execute("UPDATE input_forms SET response_count=response_count+1, votes_json=?, questions_json=? "
                    "WHERE form_id=?", (json.dumps(votes), json.dumps(stored), form["form_id"]))
    return None


SAMPLE_QUESTIONS = [
    "How do we decide which ideas from stand-ups get followed up?",
    "Who should we talk to when a request is blocked?",
    "Can we agree on one place to track suggestions?",
    "What would make our weekly meeting more useful?",
    "How can new people learn the unwritten rules faster?",
    "Which tasks could we stop doing to free up time?",
    "How do we share what each shift learned?",
    "What does a good week look like for this team?",
]


def add_sample_responses(con, cycle: sqlite3.Row, body: dict):
    """Demo only: five synthetic answers, so the presenter need not fill in the form five times."""
    from core.state_machine import ActionResult

    options = [o["item_id"] for o in _form_options(con, cycle)]
    rng = random.Random(_seed(cycle["cycle_id"], form_row(con, cycle["cycle_id"])["response_count"]))
    for _ in range(5):
        submit_response(con, cycle, rng.choice(options) if options else None, rng.sample(SAMPLE_QUESTIONS, rng.randint(0, 2)))
    return ActionResult(True, step=cycle["step"])


def group_form_questions(con, cycle: sqlite3.Row, body: dict):
    from agents import coach
    from core.dispatch import guard_context, session
    from core.state_machine import ActionResult

    questions = json.loads(form_row(con, cycle["cycle_id"])["questions_json"] or "[]")
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    ctx = guard_context(s, "form_themes", questions)
    topics = _form_options(con, cycle)
    result = coach.form_themes(mode_caller(con, cycle["team_id"]), questions=questions, topics=topics, ctx=ctx)
    themes = (result.output.model_dump() if result.output else {}).get("themes", [])
    # only the meeting's topics are groups, each named by the item's own short name (code, never the model's words);
    # anything else is left for "Other questions" on the page (user request 2026-11-17)
    names = {t["item_id"]: t["short_name"] for t in topics}
    themes = [{**t, "title": names[t["item_id"]]} for t in themes if t.get("item_id") in names]
    new_draft(con, cycle["cycle_id"], "form_themes", result.source,
              json.dumps({"themes": themes, "question_count": len(questions)}), {})
    return ActionResult(True, step=cycle["step"], message=None if result.error is None else unavailable(result.error))


def add_form_questions(con, cycle: sqlite3.Row, body: dict):
    """"Add to the meeting kit": the chosen questions become the kit's "Questions from the team" (a new kit version;
    only questions that are in the form can be added)."""
    from core.state_machine import ActionResult

    form_questions = json.loads(form_row(con, cycle["cycle_id"])["questions_json"] or "[]")
    chosen = [q for q in dict.fromkeys(body["questions"]) if q in form_questions]
    kit = _kit(con, cycle["cycle_id"])
    origin = kit.pop("source", None)
    # the new version is the manager's edit; `kit_source` keeps whether the kit itself was the model's or the template
    new_draft(con, cycle["cycle_id"], "kit", "manager_edit",
              json.dumps({**kit, "kit_source": kit.get("kit_source", origin), "questions_from_team": chosen}),
              {"from_form": True})
    return ActionResult(True, step=cycle["step"])


def _mentions(part: dict, item_id: str) -> bool:
    return item_id in f"{part.get('title', '')} {part.get('purpose', '')}"


def _topic_part(kit: dict | None, item_id) -> int | None:
    """The agenda part about a meeting topic (it names the item), or None when the item is not a topic or has no part."""
    if not kit or item_id not in (kit.get("ticked_items") or []):
        return None
    return next((i for i, a in enumerate(kit.get("agenda") or []) if _mentions(a, item_id)), None)


def set_start_topic(con, cycle: sqlite3.Row, body: dict):
    """The topic to start with (user request 2026-11-17; the team's vote is the page's default): its agenda part takes
    the place of the first topic part, so the opening stays first. A new kit version; nothing when already there."""
    from core.state_machine import ActionResult

    kit = _kit(con, cycle["cycle_id"])
    origin = kit.pop("source", None)
    agenda = kit["agenda"]
    j = _topic_part(kit, body["item_id"])
    if j is None:  # an agenda without a part naming it: nothing to move, and the confirm still goes through
        return ActionResult(True, step=cycle["step"])
    first = min(i for i, a in enumerate(agenda) if any(_mentions(a, t) for t in kit["ticked_items"]))
    if j != first:
        agenda.insert(first, agenda.pop(j))
        new_draft(con, cycle["cycle_id"], "kit", "manager_edit",
                  json.dumps({**kit, "kit_source": kit.get("kit_source", origin)}), {"start_topic": body["item_id"]})
    return ActionResult(True, step=cycle["step"])


ACTIONS = {
    "draft_invite": draft_invite,
    "send_invite": send_invite,
    "remind_invite": remind_invite,
    "record_replies": record_replies,
    "open_form": open_form,
    "add_sample_responses": add_sample_responses,
    "group_form_questions": group_form_questions,
    "add_form_questions": add_form_questions,
    "set_start_topic": set_start_topic,
}
