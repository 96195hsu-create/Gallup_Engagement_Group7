"""Workflow state machine (SPEC 5). Only the actions in SPEC 5.2 change cycles.step.

`run_action` applies SPEC 5.3.8 for every action: (1) step after the allowed steps -> NOT_NOW;
(2) first unmet requirement -> MISSING_PREREQ; (3) step before the allowed steps -> the step map.
Nothing is written when an action is blocked. `use_new_survey` is the one action without
a body (no button calls it); it raises NotBuilt after these checks pass.

The strict flow (spec/tasks/07_STRICT_FLOW.md): an action runs only at its stage, so a later step can never work from
an earlier step that is still open. Edit on a finished step moves the cycle back to it; everything after it locks until
it is confirmed again, and confirming reconciles what came after (SPEC 15.3).
"""

from __future__ import annotations

import json
from decimal import Decimal
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

import config
from core import clock
from core.db import transaction
from core.messages import REQUIREMENTS, STEP_MAP, msg
from core.results import check_min_n, current_survey_id, team_results
from core.records import new_draft
from core import checkin, later_updates, team_check, team_input
from core.team_members import all_names, replace_names
from guard.input import validate_input
from tools.plan_check import CommitmentIn, check_plan
from tools.reminders import schedule as schedule_reminders
from pipeline import build_agent_db
from tools.ranking import rank_items


@dataclass(frozen=True)
class ActionSpec:
    first: int                 # allowed steps: first..last
    last: int
    not_now: str = ""          # NOT_NOW reason when pressed after the allowed steps (SPEC 6.3)


_MEETING_DONE = "The meeting is already recorded. To change it, use Edit on step 5."
_REVIEW_DONE = "This review is already confirmed. Choose what to do next on the Review screen."
_INPUT_DONE = "The meeting is already recorded, so the invitation and the team's form are closed."
_REVIEW_OPEN = "The review is open, so step 6 is read-only. To change a status, use Edit on step 6."

# Allowed stages (`stage()` below; SPEC 5.2 as tightened by task 07). Each action body sets its own stage change.
ACTIONS: dict[str, ActionSpec] = {
    "set_goal": ActionSpec(0, 0, "The goal is already set. Use Change goal to change it."),
    "use_new_survey": ActionSpec(1, 1, "Results are already loaded for this cycle. To use a newer survey, choose Finish this cycle after a review."),
    "change_goal": ActionSpec(1, 6),
    "redo_cards": ActionSpec(1, 6),  # the card explanations again, when they fell back (user request 2026-11-09)
    "generate_kit": ActionSpec(1, 6),
    "save_kit_edits": ActionSpec(2, 6),
    "regenerate_kit_part": ActionSpec(2, 6),  # one part or one question of the kit (OPEN_ITEMS #68)
    "move_agenda_part": ActionSpec(2, 6),  # the manager reorders the agenda (user request 2026-11-17); no model call
    "organize_notes": ActionSpec(2, 3, _MEETING_DONE),
    "fill_meeting_manually": ActionSpec(2, 3, _MEETING_DONE),  # step 5 without AI (judges, 2026-11-16)
    "save_meeting_draft": ActionSpec(3, 3, _MEETING_DONE),
    "confirm_meeting": ActionSpec(3, 3, _MEETING_DONE),
    "suggest_action_ideas": ActionSpec(3, 3, _MEETING_DONE),  # options for the Action field; the step stays
    "suggest_action_names": ActionSpec(3, 3, _MEETING_DONE),  # names for the commitments to choose from (2026-11-22)
    "explain_plan_check": ActionSpec(3, 3, _MEETING_DONE),
    "save_question_list": ActionSpec(2, 3, _MEETING_DONE),  # the meeting's question list (2026-11-16); step stays  # SPEC 15.3 plan_check_text; the step stays
    # optional steps 3 and 4 (SPEC 15.2, core/team_input.py): after the kit, until the meeting is recorded
    "draft_invite": ActionSpec(2, 3, _INPUT_DONE),
    "send_invite": ActionSpec(2, 3, _INPUT_DONE),
    "remind_invite": ActionSpec(2, 3, _INPUT_DONE),
    "record_replies": ActionSpec(2, 3, _INPUT_DONE),
    "open_form": ActionSpec(2, 3, _INPUT_DONE),
    "add_sample_responses": ActionSpec(2, 3, _INPUT_DONE),
    "group_form_questions": ActionSpec(2, 3, _INPUT_DONE),
    "add_form_questions": ActionSpec(2, 3, _INPUT_DONE),
    "set_start_topic": ActionSpec(2, 3, _INPUT_DONE),  # step 4: the topic to start with moves first (2026-11-17)
    "update_progress": ActionSpec(4, 4, _REVIEW_OPEN),
    "postpone_due": ActionSpec(4, 4, _REVIEW_OPEN),
    "restore_draft": ActionSpec(2, 6),  # Undo a regenerated draft; per kind below (2026-11-16)  # one late commitment, two more weeks (2026-11-16)
    "reminder_settings": ActionSpec(4, 4, _REVIEW_OPEN),
    "open_review": ActionSpec(4, 5),
    "reschedule_review": ActionSpec(4, 5, _REVIEW_DONE),
    "save_review_draft": ActionSpec(5, 5, _REVIEW_DONE),
    "draft_review_summary": ActionSpec(5, 5, _REVIEW_DONE),
    "confirm_review": ActionSpec(5, 5, _REVIEW_DONE),
    "plan_checkin": ActionSpec(4, 5, _REVIEW_DONE),  # the check-in meeting (user 2026-11-30, OPEN_ITEMS #108)
    "open_team_check": ActionSpec(5, 5, _REVIEW_DONE),  # the team's anonymous say on each status (judges, 2026-11-16)
    "close_team_check": ActionSpec(5, 5, _REVIEW_DONE),  # stops answers; the average shows from FORM_MIN_N anyway (#109)
    "add_sample_check_answers": ActionSpec(5, 5, _REVIEW_DONE),  # demo only
    "carryover_choice": ActionSpec(1, 3, _MEETING_DONE),
    # a commitment left in a finished cycle: the running cycle's stage does not matter and never changes (#107)
    "update_closed_commitment": ActionSpec(0, 6),
    "keep_going": ActionSpec(6, 6),
    "adjust_plan": ActionSpec(6, 6),
    "new_focus": ActionSpec(6, 6),
    # Edit on a finished step (task 07)
    "edit_meeting": ActionSpec(4, 6),
    "edit_tracking": ActionSpec(5, 6),
    "edit_review": ActionSpec(6, 6),
    "cancel_edit": ActionSpec(3, 5),
    # Ending a cycle at any point (team decision 2026-11-01). New focus is "Finish this cycle" on screen. Close this
    # cycle is SPEC 15.1 built early, for a cycle that stops before its review is confirmed.
    "close_cycle": ActionSpec(1, 5, "This review is confirmed. Use Finish this cycle on step 7."),
    "delete_cycle": ActionSpec(1, 6),
    "start_cycle": ActionSpec(0, 6),  # SPEC 15.1 Start a new cycle (Dashboard, any step)
}
# While a confirmed meeting record is being edited, the steps that fed it stay closed
_CLOSED_WHILE_EDITING = {*team_input.ACTIONS, "organize_notes", "carryover_choice"}


@dataclass
class ActionResult:
    ok: bool
    message: str | None = None
    go_to_screen: int | None = None
    step: int | None = None


class NotBuilt(Exception):
    """`use_new_survey` only: no button calls it and it has no body. A new cycle starts from the newest survey."""


# ---------------------------------------------------------------- cycle helpers
def stage(cycle: sqlite3.Row) -> int:
    """Where the cycle stands, on the one scale the flow rules use (frontend/lib/flow.ts reads it from the state):
    0 no goal · 1 goal set · 2 kit created · 3 notes organized · 4 tracking · 5 review open · 6 review confirmed.
    `cycles.step` keeps Demo 0 numbering (OPEN_ITEMS #46), where step 4 is both tracking and the open review."""
    step = cycle["step"]
    return 6 if step == 5 else 5 if step == 4 and cycle["review_opened"] else step


def _set_stage(con: sqlite3.Connection, cycle_id: int, value: int, reopened_from: int | None = None) -> None:
    con.execute("UPDATE cycles SET step=?, review_opened=?, reopened_from=? WHERE cycle_id=?",
                (5 if value == 6 else min(value, 4), int(value >= 5), reopened_from, cycle_id))


def active_cycles(con: sqlite3.Connection, team_id: str) -> list[sqlite3.Row]:
    """The team's active cycles, oldest first (SPEC 15.1: up to MAX_ACTIVE_CYCLES)."""
    return con.execute("SELECT * FROM cycles WHERE team_id=? AND status='active' ORDER BY cycle_id", (team_id,)).fetchall()


def active_cycle(con: sqlite3.Connection, team_id: str) -> sqlite3.Row:
    """The cycle every action and page works on: the active cycle the manager selected (SPEC 15.1 switcher), else the
    oldest active one. The first one is created at step 0 the first time the team is opened (SPEC 3.1)."""
    row = con.execute("SELECT * FROM cycles WHERE team_id=? AND status='active' ORDER BY selected DESC, cycle_id LIMIT 1",
                      (team_id,)).fetchone()
    if row:
        return row
    number = con.execute("SELECT COUNT(*) FROM cycles WHERE team_id=? AND deleted_on IS NULL", (team_id,)).fetchone()[0] + 1
    # one statement: if two first page loads race, the second one finds the first one's cycle and inserts nothing
    con.execute("INSERT INTO cycles (team_id, cycle_number, step, status, started_on, selected) SELECT ?,?,0,'active',?,1 "
                "WHERE NOT EXISTS (SELECT 1 FROM cycles WHERE team_id=? AND status='active')",
                (team_id, number, clock.today().isoformat(), team_id))
    return con.execute("SELECT * FROM cycles WHERE team_id=? AND status='active' ORDER BY selected DESC, cycle_id LIMIT 1",
                       (team_id,)).fetchone()


def select_cycle(con: sqlite3.Connection, team_id: str, cycle_id: int) -> bool:
    """Switch the cycle the manager works on (SPEC 15.1). It changes no cycle's state. False: not an active cycle of
    this team."""
    with transaction(con):
        if con.execute("SELECT 1 FROM cycles WHERE cycle_id=? AND team_id=? AND status='active'", (cycle_id, team_id)).fetchone() is None:
            return False
        con.execute("UPDATE cycles SET selected=(cycle_id=?) WHERE team_id=?", (cycle_id, team_id))
    return True


def _new_cycle(con: sqlite3.Connection, team_id: str) -> sqlite3.Row:
    """A new active cycle at step 0, selected (Start a new cycle, and the cycle that follows a closed one)."""
    number = con.execute("SELECT COUNT(*) FROM cycles WHERE team_id=? AND deleted_on IS NULL", (team_id,)).fetchone()[0] + 1
    cur = con.execute("INSERT INTO cycles (team_id, cycle_number, step, status, started_on) VALUES (?,?,0,'active',?)",
                      (team_id, number, clock.today().isoformat()))
    con.execute("UPDATE cycles SET selected=(cycle_id=?) WHERE team_id=?", (cur.lastrowid, team_id))
    return con.execute("SELECT * FROM cycles WHERE cycle_id=?", (cur.lastrowid,)).fetchone()


def _other_focus(con: sqlite3.Connection, cycle: sqlite3.Row) -> dict[str, sqlite3.Row]:
    """Focus items of the team's other active cycles -> that cycle (SPEC 15.1: an item is a focus item of one active
    cycle at a time)."""
    return {i: c for c in active_cycles(con, cycle["team_id"]) if c["cycle_id"] != cycle["cycle_id"]
            for i in json.loads(c["focus_item_ids_json"] or "[]")}


def _other_cycle(con: sqlite3.Connection, cycle: sqlite3.Row, cycle_id: object) -> sqlite3.Row | None:
    """Another active cycle of this team, by id, or None."""
    try:
        cid = int(cycle_id)
    except (TypeError, ValueError):
        return None
    return next((c for c in active_cycles(con, cycle["team_id"]) if c["cycle_id"] == cid != cycle["cycle_id"]), None)


def current_goal(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle_id,)).fetchone()


def current_ranking(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    """The cycle's ranking (`cycles.ranking_id`); rankings are shared by every cycle of the team (SPEC 3.1)."""
    return con.execute("SELECT r.* FROM rankings r JOIN cycles c USING (ranking_id) WHERE c.cycle_id=?",
                       (cycle_id,)).fetchone()


def latest_business_year(con: sqlite3.Connection, on: str) -> int | None:
    """SPEC 2.2: the latest business year available on `on` (its available_on <= on)."""
    row = con.execute("SELECT year FROM business_years WHERE available_on <= ? ORDER BY year DESC LIMIT 1",
                      (on,)).fetchone()
    return row["year"] if row else None


def log_event(con, team_id, cycle_id, screen, action, payload=None) -> None:
    con.execute("INSERT INTO ui_events (ts, team_id, cycle_id, screen, action, payload_json) VALUES "
                "(datetime('now'),?,?,?,?,?)", (team_id, cycle_id, screen, action, json.dumps(payload or {}, default=str)))


def _draft(con, cycle_id: int, kind: str, review_round: int | None = None) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM drafts WHERE cycle_id=? AND kind=? AND review_round IS ? ORDER BY version DESC LIMIT 1",
                       (cycle_id, kind, review_round)).fetchone()


def ranking_requirement(con: sqlite3.Connection, cycle: sqlite3.Row) -> str | None:
    """'ranking exists' (SPEC 6.3): which string applies when it is unmet (SPEC 5.3.5)."""
    if current_ranking(con, cycle["cycle_id"]):
        return None
    if current_goal(con, cycle["cycle_id"]) is None:
        return "ranking_exists"
    return "ranking_exists_min_n"


# ---------------------------------------------------------------- requirements (SPEC 5.2, in order)
def _brought_ids(con: sqlite3.Connection, cycle_id: int) -> set[int]:
    """Commitment ids the manager chose to bring into this cycle (server side; never trust the client's flag)."""
    from core.dispatch import _brought_carryovers
    return {int(c["commitment_id"]) for c in _brought_carryovers(con, cycle_id)}


def _is_brought(c: dict, brought: set[int]) -> bool:
    try:
        return bool(c.get("carried_over")) and int(c.get("commitment_id") or 0) in brought
    except (TypeError, ValueError):
        return False


def _team_owner(con: sqlite3.Connection, team_id: str, owner: object) -> tuple[int | None, bool]:
    """(member_id, is_manager) when the owner is a member of this team; (None, False) otherwise."""
    try:
        row = con.execute("SELECT member_id, is_manager FROM team_members WHERE member_id=? AND team_id=?",
                          (int(owner), team_id)).fetchone() if owner not in (None, "") else None
    except (TypeError, ValueError):
        row = None
    return (int(row["member_id"]), bool(row["is_manager"])) if row else (None, False)


def first_unmet(con: sqlite3.Connection, action: str, cycle: sqlite3.Row, body: dict) -> str | None:
    cid = cycle["cycle_id"]
    goal = current_goal(con, cid)
    commitments = body.get("commitments") or []
    open_commitments = con.execute("SELECT commitment_id FROM commitments WHERE cycle_id=? AND retired=0",
                                   (cid,)).fetchall()
    checks: list[tuple[str, Callable[[], bool]]] = {
        "set_goal": [("metric_selected", lambda: kpi_available(con, cycle["team_id"], body.get("metric_id")))],
        "use_new_survey": [
            ("no_ranking_in_cycle", lambda: current_ranking(con, cid) is None),
            ("current_survey_min_n", lambda: (s := current_survey_id(con, clock.today().isoformat())) is not None
             and check_min_n(con, cycle["team_id"], s)),
        ],
        "change_goal": [
            ("metric_selected", lambda: kpi_available(con, cycle["team_id"], body.get("metric_id"))),
            ("metric_differs", lambda: goal is None or body.get("metric_id") != goal["metric_id"]),
        ],
        "generate_kit": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            # SPEC 6.6 Step 2: one or two distinct opportunities of this cycle; the strength is ticked by default and
            # may be left out (include_strength, OPEN_ITEMS #67)
            ("opportunities_ticked", lambda: 1 <= len(o := body.get("opportunities") or []) <= 2 and len(set(o)) == len(o)
             and set(o) <= set(json.loads(cycle["linked_items_json"] or "[]")[1:])),
            ("meeting_length", lambda: body.get("minutes") in config.KIT_MINUTES_OPTIONS),
        ],
        "save_kit_edits": [("kit_exists", lambda: _draft(con, cid, "kit") is not None)],
        "move_agenda_part": [
            ("kit_exists", lambda: _draft(con, cid, "kit") is not None),
            ("kit_part", lambda: _agenda_move_ok(con, cid, body)),
        ],
        "regenerate_kit_part": [
            ("kit_exists", lambda: _draft(con, cid, "kit") is not None),
            ("kit_part", lambda: _kit_part_ok(con, cid, body)),
        ],
        "organize_notes": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            ("kit_exists", lambda: _draft(con, cid, "kit") is not None),
            ("notes_not_empty", lambda: bool((body.get("notes") or "").strip())),
        ],
        "save_meeting_draft": [("meeting_draft_exists", lambda: _draft(con, cid, "meeting_draft") is not None)],
        "fill_meeting_manually": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            ("kit_exists", lambda: _draft(con, cid, "kit") is not None),
        ],
        "suggest_action_names": [("has_commitment", lambda: any(str(c.get("text") or "").strip() for c in body.get("commitments") or []))],
        "suggest_action_ideas": [
            ("focus_items", lambda: 1 <= len(focus := body.get("focus_items") or []) <= config.MAX_FOCUS_ITEMS
             and set(focus) <= set(json.loads(cycle["linked_items_json"] or "[]"))),
        ],
        "confirm_meeting": [
            # F-25 (evaluation 2026-11-15): without organized notes the first thing missing is the notes, not a row
            ("meeting_draft_exists", lambda: stage(cycle) >= 3 or _draft(con, cid, "meeting_draft") is not None),
            # SPEC v1.7 5.2: a missing owner or due date is only a plan-check warning, never a block
            ("has_commitment", lambda: len(commitments) >= 1),
            ("focus_items", lambda: 1 <= len(focus := body.get("focus_items") or []) <= config.MAX_FOCUS_ITEMS
             and len(set(focus)) == len(focus)
             and set(focus) <= set(json.loads(cycle["linked_items_json"] or "[]"))),  # SPEC 5.3.10: this cycle's items
            # SPEC 5.2: every NEW commitment links to a focus item; brought carry-overs are exempt
            ("commitments_linked", lambda: all(c.get("item_id") in (body.get("focus_items") or [])
                                               for c in commitments if not _is_brought(c, _brought_ids(con, cid))
                                               and _row_cycle(c) in (None, cid))),
            # SPEC 5.2: no AI suggestion left unaccepted (a suggested row, due date or first review date)
            ("no_ai_suggestion", lambda: not any(c.get("ai_suggestion") or c.get("due_date_ai_suggestion")
                                                 for c in commitments) and not body.get("first_review_date_ai_suggestion")),
            ("first_review_date", lambda: bool(body.get("first_review_date"))),
        ],
        "carryover_choice": [
            ("carryover_choice", lambda: body.get("choice") in ("bring", "close_with_reason", "decide_later")
             and con.execute("SELECT 1 FROM carryovers WHERE carryover_id=? AND to_cycle_id=?",
                             (body.get("carryover_id"), cid)).fetchone() is not None),
            ("carryover_reason", lambda: body.get("choice") != "close_with_reason" or bool((body.get("reason") or "").strip())),
        ],
        "cancel_edit": [("editing", lambda: cycle["reopened_from"] is not None)],
        "redo_cards": [("RANKING", lambda: current_ranking(con, cid) is not None)],
        "close_cycle": [("close_reason", lambda: bool((body.get("reason") or "").strip()))],
        "reschedule_review": [("date_after_today", lambda: bool(body.get("date"))
                               and date.fromisoformat(body["date"]) > clock.today())],
        "plan_checkin": checkin.requirements(cycle, body),
        "open_team_check": [("non_retired_commitment", lambda: bool(open_commitments))],
        "explain_plan_check": [("plan_flags", lambda: bool((d := _draft(con, cid, "meeting_draft"))
                                                           and json.loads(d["json"]).get("plan_check", {}).get("warnings")))],
        "close_team_check": [("team_check_open", lambda: team_check.is_open(con, cycle))],
        "add_sample_check_answers": [("team_check_open", lambda: team_check.is_open(con, cycle))],
        "confirm_review": [
            ("both_answers", lambda: all((v or "").strip() for k, v in team_check.with_answers(con, cycle, body).items()
                                         if k in team_check.FIELDS.values()) and all(
                 f in team_check.with_answers(con, cycle, body) for f in team_check.FIELDS.values())),
            ("all_statuses", lambda: all(str(r["commitment_id"]) in (body.get("statuses") or {}) for r in open_commitments)),
        ],
    }.get(action, []) or team_input.requirements(con, action, cycle, body)
    for key, ok in checks:
        if not ok():
            return ranking_requirement(con, cycle) if key == "RANKING" else key
    return None


def _kit_part_ok(con: sqlite3.Connection, cid: int, body: dict) -> bool:
    """A part the kit has; indexes, when given, point at its items (or its "Last time" rows)."""
    from core.dispatch import KIT_PARTS
    row = _draft(con, cid, "kit")
    if row is None or body.get("part") not in KIT_PARTS:
        return False
    if body["part"] == "goal_framing":  # a single line: regenerated whole, never by index
        return body.get("indexes") is None
    items = json.loads(row["json"]).get("last_time" if body["part"] == "follow_ups" else body["part"]) or []
    chosen = body.get("indexes")
    if chosen is None:
        return bool(items) or body["part"] != "follow_ups"
    return isinstance(chosen, list) and bool(chosen) and all(isinstance(i, int) and 0 <= i < len(items) for i in chosen)


def _agenda_move_ok(con: sqlite3.Connection, cid: int, body: dict) -> bool:
    """An agenda part (`index`) and a different place for it (`to`), both in the agenda."""
    row = _draft(con, cid, "kit")
    if row is None:
        return False
    i, to, n = body.get("index"), body.get("to"), len(json.loads(row["json"]).get("agenda") or [])
    return isinstance(i, int) and isinstance(to, int) and 0 <= i < n and 0 <= to < n and i != to


# SPEC 9.1: free text the manager types and saves is checked with kind "text" (red team RT-03). Meeting notes are kind
# "notes" (never blocked); quotes and the AI extraction are the model's words from the notes, not typed.
_TEXT_CHECKED = {"save_kit_edits": ("kit", ()),
                 "save_meeting_draft": ("meeting", ("notes", "quotes", "extraction")),
                 "confirm_meeting": ("meeting", ("notes", "quotes", "extraction")),
                 "save_review_draft": ("review", ()),
                 "draft_review_summary": ("review", ()),
                 "confirm_review": ("review", ()),
                 "plan_checkin": ("track", ())}


def _texts(value, path: str = ""):
    """(field path, text) for every string in a request body."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _texts(v, f"{path}[{i}]")
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _texts(v, f"{path}.{k}" if path else str(k))


def blocked_input(action: str, body: dict) -> tuple[str, str] | None:
    """(field, hit) of the first typed text the input guard blocks, or None (SPEC 9.1, kind "text")."""
    if action not in _TEXT_CHECKED:
        return None
    skip = _TEXT_CHECKED[action][1]
    for field, text in _texts({k: v for k, v in body.items() if k not in skip}):
        check = validate_input(text, "text")
        if not check.ok:
            return field, check.hit or "injection"
    return None


def gate(action: str, at: int, unmet: str | None) -> ActionResult | None:
    """SPEC 5.3.8 requirement order, at stage `at`. A blocking result, or None when the action may run."""
    spec = ACTIONS[action]
    if at > spec.last and spec.not_now:
        return ActionResult(False, msg("NOT_NOW", reason=spec.not_now), step=at)
    if unmet:
        text, screen = REQUIREMENTS[unmet]
        return ActionResult(False, msg("MISSING_PREREQ", requirement=text), go_to_screen=screen, step=at)
    if at < spec.first:
        return ActionResult(False, msg("MISSING_PREREQ", requirement=STEP_MAP[at]), step=at)
    return None


def run_action(con: sqlite3.Connection, team_id: str, action: str, body: dict) -> ActionResult:
    cycle = active_cycle(con, team_id)
    # SPEC 5.2: default first review = meeting date + REVIEW_DEFAULT_DAYS. Organize notes sets its own default after the
    # notes were read, so a date stated in the notes can be used (SPEC_PATCH 7.4).
    if action in ("save_meeting_draft", "confirm_meeting") and body.get("meeting_date") \
            and not body.get("first_review_date"):
        try:
            held = date.fromisoformat(body["meeting_date"])
            body = {**body, "first_review_date": (held + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()}
        except (TypeError, ValueError):  # not a date: the same answer as no date (it crashed, 2026-11-30)
            body = {**body, "meeting_date": None}
    at = 4 if action in _CLOSED_WHILE_EDITING and cycle["reopened_from"] is not None else stage(cycle)
    blocked = gate(action, at, first_unmet(con, action, cycle, body))
    if blocked:
        log_event(con, team_id, cycle["cycle_id"], None, f"{action}_blocked", {"message": blocked.message})
        return blocked
    hit = blocked_input(action, body)
    if hit:  # nothing is saved; the hit is logged without the text (SPEC 9.1)
        log_event(con, team_id, cycle["cycle_id"], _TEXT_CHECKED[action][0], "input_blocked",
                  {"action": action, "field": hit[0], "hit": hit[1]})
        return ActionResult(False, msg("INPUT_BLOCKED"), step=at)
    if action == "set_goal":
        return _set_goal(con, cycle, body["metric_id"])
    if action == "change_goal":
        return _change_goal(con, cycle, body["metric_id"], body.get("same_discussion"))
    if action == "redo_cards":
        from core.dispatch import write_cards
        notice = write_cards(con, cycle["cycle_id"], team_id)
        log_event(con, team_id, cycle["cycle_id"], "results", "redo_cards", {"fell_back": notice is not None})
        return ActionResult(True, message=notice, step=cycle["step"])
    if action == "generate_kit":
        return _generate_kit(con, cycle, body)
    if action == "regenerate_kit_part":
        from core.dispatch import regenerate_kit_part
        unchanged = regenerate_kit_part(con, cycle, body)
        log_event(con, cycle["team_id"], cycle["cycle_id"], "kit", "regenerate_kit_part", {"part": body.get("part"), "indexes": body.get("indexes")})
        return ActionResult(True, message=unchanged, step=cycle["step"])
    if action == "move_agenda_part":
        return _move_agenda_part(con, cycle, body)
    if action == "organize_notes":
        return _organize_notes(con, cycle, body)
    if action == "fill_meeting_manually":
        from core.dispatch import fill_meeting_manually
        log_event(con, team_id, cycle["cycle_id"], "meeting", "fill_meeting_manually", {})
        return fill_meeting_manually(con, cycle, body)
    if action == "save_meeting_draft":
        return _save_meeting_draft(con, cycle, body)
    if action == "confirm_meeting":
        return _confirm_meeting(con, cycle, body)
    if action == "suggest_action_names":
        from core.dispatch import action_names
        log_event(con, team_id, cycle["cycle_id"], "meeting", "suggest_action_names", {"count": len(body.get("commitments") or [])})
        return action_names(con, cycle, body)
    if action == "suggest_action_ideas":
        from core.dispatch import action_ideas
        log_event(con, team_id, cycle["cycle_id"], "meeting", "suggest_action_ideas", {"focus_items": body.get("focus_items")})
        return action_ideas(con, cycle, body)
    if action == "explain_plan_check":
        from core.dispatch import explain_plan_check
        log_event(con, team_id, cycle["cycle_id"], "meeting", "explain_plan_check", {})
        return explain_plan_check(con, cycle)
    if action == "plan_checkin":
        with transaction(con):
            checkin.plan(con, cycle, body)
            schedule_reminders(con, cycle["cycle_id"])  # the review date may have moved (SPEC 4.15)
            log_event(con, team_id, cycle["cycle_id"], "track", action, {"date": body["meeting_date"], "repeats": body.get("repeats", "once")})
        build_agent_db.build()
        return ActionResult(True, step=cycle["step"])
    if action == "update_closed_commitment":
        with transaction(con):
            why = later_updates.update(con, team_id, body.get("commitment_id"), body.get("progress"))
            if why is None:
                log_event(con, team_id, cycle["cycle_id"], "done", action, {"progress": body.get("progress")})
        return ActionResult(why is None, message=why, step=cycle["step"])
    if action == "update_progress":
        return _update_progress(con, cycle, body)
    if action == "save_question_list":
        from core import question_list
        question_list.save(con, cycle, body.get("questions") or [])
        return ActionResult(True, step=cycle["step"])
    if action == "postpone_due":
        return _postpone_due(con, cycle, body)
    if action == "restore_draft":
        return _restore_draft(con, cycle, body)
    if action == "reminder_settings":
        return _reminder_settings(con, cycle, body)
    if action == "open_review":
        return _open_review(con, cycle)
    if action == "save_review_draft":
        return _save_review_draft(con, cycle, body)
    if action == "draft_review_summary":
        return _draft_review_summary(con, cycle, body)
    if action == "confirm_review":
        return _confirm_review(con, cycle, body)
    if action in ("open_team_check", "close_team_check", "add_sample_check_answers"):
        log_event(con, team_id, cycle["cycle_id"], "review", action, {})
        run = {"open_team_check": team_check.open_check, "close_team_check": team_check.close_check,
               "add_sample_check_answers": team_check.add_sample_answers}[action]
        return run(con, cycle, body)
    if action == "keep_going":
        return _keep_going(con, cycle)
    if action == "adjust_plan":
        return _adjust_plan(con, cycle)
    if action == "reschedule_review":
        return _reschedule_review(con, cycle, body["date"])
    if action == "new_focus":
        return _new_focus(con, cycle)
    if action == "close_cycle":
        return _close_cycle(con, cycle, body["reason"], _other_cycle(con, cycle, body.get("into_cycle_id")))
    if action == "start_cycle":
        return _start_cycle(con, team_id)
    if action == "delete_cycle":
        return _delete_cycle(con, cycle)
    if action == "carryover_choice":
        return _carryover_choice(con, cycle, body)
    if action == "edit_meeting":
        return _edit_meeting(con, cycle)
    if action == "edit_tracking":
        return _edit_tracking(con, cycle)
    if action == "edit_review":
        return _edit_review(con, cycle)
    if action == "cancel_edit":
        return _cancel_edit(con, cycle)
    if action in team_input.ACTIONS:
        result = team_input.ACTIONS[action](con, cycle, body)
        log_event(con, team_id, cycle["cycle_id"], None, action, {k: body.get(k) for k in ("meeting_date", "closes_at")})
        return result
    raise NotBuilt(action)


def _plan_text(value, names: list[str]) -> str | None:
    """An action name or "done when": trimmed, names replaced (AGENTS rule 20), None when empty."""
    value = str(value or "").strip()
    return replace_names(value, names) if value else None


def _plan_payload(con, cycle, body: dict) -> dict:
    """SPEC 4.11 plan check. An AI suggestion not accepted yet is not a commitment (#78), so it is not counted."""
    rows = [CommitmentIn(key=str(i), owner_member_id=(o := _team_owner(con, cycle["team_id"], c.get("owner_member_id")))[0],
                         owner_is_manager=o[1], due_date=c.get("due_date"))
            for i, c in enumerate(body.get("commitments") or [])
            if not (c.get("ai_suggestion") or c.get("is_suggestion"))]
    check = check_plan(rows, date.fromisoformat(body["first_review_date"]) if body.get("first_review_date") else None)
    from core.messages import msg
    values = {"PLAN.manager_count": str(check.manager_count), "PLAN.count": str(check.count)}
    warnings = []
    for flag in check.flags:
        template = msg(f"PLAN_FLAG_{flag.code}")
        for key, value in values.items():
            template = template.replace("{{" + key + "}}", value)
        warnings.append({"code": flag.code, "message": template, "key": flag.key})
    # a date preview, not a warning (2026-11-16): a commitment may run over several check-ins
    review, dated = body.get("first_review_date"), [r for r in rows if r.due_date]
    by_review = msg("PLAN_DUE_BY_REVIEW", n=str(sum(str(r.due_date) <= str(review) for r in dated)), count=str(len(dated))) \
        if review and dated and any(str(r.due_date) > str(review) for r in dated) else None
    return {"count": check.count, "manager_count": check.manager_count, "warnings": warnings, "by_review": by_review}


def _move_agenda_part(con, cycle, body):
    """Move one agenda part to another place; the rest of the kit stays. A new kit version (AGENTS rule 6)."""
    from core.records import new_draft
    row = _draft(con, cycle["cycle_id"], "kit")
    kit = json.loads(row["json"])
    kit["agenda"].insert(body["to"], kit["agenda"].pop(body["index"]))
    # `kit_source` keeps whether the kit itself was the model's or the template (as team_input's "Add to the meeting kit")
    new_draft(con, cycle["cycle_id"], "kit", "manager_edit", json.dumps({**kit, "kit_source": kit.get("kit_source", row["source"])}), {})
    log_event(con, cycle["team_id"], cycle["cycle_id"], "kit", "move_agenda_part", {"index": body["index"], "to": body["to"]})
    return ActionResult(True, step=cycle["step"])


def _generate_kit(con, cycle, body):
    """SPEC 5.2 Create the kit: step 1 -> 2 (internal step 1 -> 2); at later steps the step does not change."""
    from core.dispatch import write_kit
    write_kit(con, cycle, body)  # model call; the draft is written even on fallback
    if cycle["step"] < 2:
        con.execute("UPDATE cycles SET step=2 WHERE cycle_id=?", (cycle["cycle_id"],))
    log_event(con, cycle["team_id"], cycle["cycle_id"], "kit", "generate_kit",
              {"opportunities": body.get("opportunities"), "minutes": body.get("minutes")})
    return ActionResult(True, step=max(cycle["step"], 2))


def _organize_notes(con, cycle, body):
    from core.dispatch import organize_notes
    return organize_notes(con, cycle, body)


def _without_names(value, names: list[str]):
    """Every string in a saved meeting body, with listed names replaced (AGENTS rule 20)."""
    if isinstance(value, str):
        return replace_names(value, names)
    if isinstance(value, list):
        return [_without_names(v, names) for v in value]
    if isinstance(value, dict):
        return {k: _without_names(v, names) for k, v in value.items()}
    return value


def _edited_record_text(con, cycle, body: dict) -> dict:
    """The meeting body as stored: names replaced in every text, notes included (F-24, AGENTS rule 20). ENV-05: a
    quote stays only when it is the team's exact words from the notes, so an edited text is never shown as a quote."""
    out = _without_names(body, all_names(con, cycle["team_id"]))
    notes = out.get("notes") or ""
    if "key_points" in body:
        out["key_points"] = [str(k).strip() for k in out.get("key_points") or [] if str(k).strip()]
    if "quotes" in body:
        out["quotes"] = [q for q in out.get("quotes") or [] if isinstance(q, dict) and q.get("text") and q["text"] in notes]
    if isinstance(out.get("extraction"), dict):
        out["extraction"] = {**out["extraction"], **{k: out[k] for k in ("key_points", "quotes") if k in body}}
    return out


def _save_meeting_draft(con, cycle, body):
    body = _edited_record_text(con, cycle, body)
    payload = {**body, "plan_check": _plan_payload(con, cycle, body)}
    new_draft(con, cycle["cycle_id"], "meeting_draft", "manager_edit", json.dumps(payload), {})
    return ActionResult(True, step=3)


def _confirm_meeting(con, cycle, body):
    body = _edited_record_text(con, cycle, body)
    today = clock.today().isoformat()
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    brought = _brought_ids(con, cid)
    linked = json.loads(cycle["linked_items_json"] or "[]")
    focus = list(body.get("focus_items") or [])
    for c in body.get("commitments") or []:
        # SPEC 5.2 step 1: a brought carry-over's item becomes a focus item when it is one of this cycle's items and
        # fewer than MAX_FOCUS_ITEMS are set
        if _is_brought(c, brought) and c.get("item_id") in linked and c["item_id"] not in focus \
                and len(focus) < config.MAX_FOCUS_ITEMS:
            focus.append(c["item_id"])
    body = {**body, "focus_items": focus}
    clash = _other_focus(con, cycle)
    for item in focus:  # SPEC 15.1: one active cycle per focus item
        if item in clash:
            from core.cycle_names import label
            return ActionResult(False, msg("ITEM_IN_ACTIVE_CYCLE", item=item, cycle_name=label(con, clash[item])), step=3)
    # one meeting may cover several cycles: a row for another active cycle goes there, on one of its focus items
    elsewhere: dict[int, list[dict]] = {}
    for c in body.get("commitments") or []:
        target = _row_cycle(c)
        if target in (None, cid):
            continue
        other = _other_cycle(con, cycle, target)
        if other is None or stage(other) < 4 or c.get("item_id") not in json.loads(other["focus_item_ids_json"] or "[]"):
            return ActionResult(False, msg("MISSING_PREREQ", requirement=REQUIREMENTS["commitments_linked"][0]),
                                go_to_screen=3, step=3)
        elsewhere.setdefault(other["cycle_id"], []).append(c)
    here = [c for c in body.get("commitments") or [] if _row_cycle(c) in (None, cid)]
    body = {**body, "commitments": here}
    from core import question_list
    payload = {**body, "plan_check": _plan_payload(con, cycle, body), "questions": question_list.for_record(con, cycle)}
    names = all_names(con, team_id)
    with transaction(con):
        for other_id, rows in elsewhere.items():
            record = con.execute("SELECT record_id FROM records WHERE cycle_id=? AND kind='meeting' AND replaced_by IS NULL "
                                 "ORDER BY record_id DESC LIMIT 1", (other_id,)).fetchone()["record_id"]
            for c in rows:
                owner, manager = _team_owner(con, team_id, c.get("owner_member_id"))
                con.execute("INSERT INTO commitments (cycle_id,record_id,item_id,text,owner_member_id,owner_is_manager,due_date,answers_quote,"
                            "name,done_when) VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (other_id, record, c["item_id"], replace_names(c["text"], names), owner, manager, c.get("due_date"),
                             c.get("answers_quote"), _plan_text(c.get("name"), names), _plan_text(c.get("done_when"), names)))
            schedule_reminders(con, other_id)
        record_id = _new_record(con, cid, "meeting", payload, today)
        existing = {r["commitment_id"]: r for r in con.execute("SELECT * FROM commitments WHERE cycle_id=? AND retired=0", (cid,))}
        kept = set()
        for c in body.get("commitments") or []:
            owner, manager = _team_owner(con, team_id, c.get("owner_member_id"))
            if _is_brought(c, brought):
                # keeps its id, text, progress and status; moves to this cycle; owner and due date may be edited
                con.execute("UPDATE commitments SET cycle_id=?, record_id=?, owner_member_id=?, owner_is_manager=?, "
                            "due_date=? WHERE commitment_id=?",
                            (cid, record_id, owner, manager, c.get("due_date"), int(c["commitment_id"])))
                kept.add(int(c["commitment_id"]))
                continue
            text = replace_names(c["text"], names)
            name, done_when = _plan_text(c.get("name"), names), _plan_text(c.get("done_when"), names)
            old = existing.get(_row_id(c))
            if old is not None:  # Edit: reconcile with the row it came from (SPEC 15.3)
                kept.add(old["commitment_id"])
                if (old["item_id"], old["text"], old["owner_member_id"], old["due_date"], old["name"], old["done_when"]) == \
                        (c["item_id"], text, owner, c.get("due_date"), name, done_when):
                    con.execute("UPDATE commitments SET record_id=? WHERE commitment_id=?", (record_id, old["commitment_id"]))
                    continue
                con.execute("UPDATE commitments SET retired=1 WHERE commitment_id=?", (old["commitment_id"],))
            con.execute("INSERT INTO commitments (cycle_id,record_id,item_id,text,owner_member_id,owner_is_manager,due_date,answers_quote,progress,status,name,done_when) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (cid, record_id, c["item_id"], text, owner, manager, c.get("due_date"), c.get("answers_quote"),
                         old["progress"] if old is not None else "not_started", old["status"] if old is not None else "not_started",
                         name, done_when))
        con.executemany("UPDATE commitments SET retired=1 WHERE commitment_id=?", [(i,) for i in existing if i not in kept])
        _new_record(con, cid, "plan_check", payload["plan_check"], today)
        con.execute("UPDATE cycles SET focus_item_ids_json=?, next_review_date=? WHERE cycle_id=?",
                    (json.dumps(focus), body["first_review_date"], cid))
        _set_stage(con, cid, 4)
        schedule_reminders(con, cid)
    build_agent_db.build()
    return ActionResult(True, step=4)


def _row_cycle(c: dict) -> int | None:
    """The cycle a commitment row is for, when one meeting covers several cycles (SPEC 15.1); None: this cycle."""
    try:
        return int(c["cycle_id"]) if c.get("cycle_id") not in (None, "") else None
    except (TypeError, ValueError):
        return -1  # not a cycle: never accepted


def _row_id(c: dict) -> int:
    try:
        return int(c.get("commitment_id") or 0)
    except (TypeError, ValueError):
        return 0


def _new_record(con: sqlite3.Connection, cid: int, kind: str, payload: dict, today: str) -> int:
    """SPEC 3.2: nothing overwrites a record. The next version replaces the current one of its kind (reviews: of the
    same round, because each round has its own review)."""
    current = [r for r in con.execute("SELECT record_id, version, json FROM records WHERE cycle_id=? AND kind=? AND replaced_by IS NULL",
                                      (cid, kind))
               if kind != "review" or json.loads(r["json"]).get("review_round") == payload.get("review_round")]
    cur = con.execute("INSERT INTO records (cycle_id,kind,version,json,confirmed_on) VALUES (?,?,?,?,?)",
                      (cid, kind, max((r["version"] for r in current), default=0) + 1, json.dumps(payload), today))
    con.executemany("UPDATE records SET replaced_by=? WHERE record_id=?", [(cur.lastrowid, r["record_id"]) for r in current])
    return cur.lastrowid


def _current_record(con: sqlite3.Connection, cid: int, kind: str) -> dict | None:
    row = con.execute("SELECT json FROM records WHERE cycle_id=? AND kind=? AND replaced_by IS NULL ORDER BY record_id DESC LIMIT 1",
                      (cid, kind)).fetchone()
    return json.loads(row["json"]) if row else None


def _review_back_to_draft(con, cycle) -> None:
    """A confirmed review that opens again starts from what was confirmed."""
    new_draft(con, cycle["cycle_id"], "review_draft", "manager_edit", json.dumps(_current_record(con, cycle["cycle_id"], "review")),
              {}, cycle["review_round"])


def _edit_meeting(con, cycle):
    """Edit on step 5: back to the record as a draft. Steps 6 and 7 lock until it is confirmed again; Cancel returns
    to where the cycle was, because only drafts change until then."""
    cid, at = cycle["cycle_id"], stage(cycle)
    record = _current_record(con, cid, "meeting")
    brought = _brought_ids(con, cid)
    rows = con.execute("SELECT commitment_id, item_id, text, owner_member_id, due_date FROM commitments WHERE cycle_id=? AND retired=0 "
                       "ORDER BY commitment_id", (cid,)).fetchall()
    payload = {**record, "first_review_date": cycle["next_review_date"],
               "commitments": [{**dict(r), "carried_over": r["commitment_id"] in brought} for r in rows],
               "extraction": {"key_points": record.get("key_points", []), "quotes": record.get("quotes", []), "suggestions": []}}
    with transaction(con):
        if at == 6:
            _review_back_to_draft(con, cycle)
        new_draft(con, cid, "meeting_draft", "manager_edit", json.dumps(payload), {})
        _set_stage(con, cid, 3, reopened_from=at)
        log_event(con, cycle["team_id"], cid, "meeting", "edit_meeting", {"from_stage": at})
    return ActionResult(True, step=3)


def _edit_tracking(con, cycle):
    """Edit on step 6: statuses open again, and Open the review starts from them. Status changes apply at once, so
    there is nothing to cancel."""
    cid, at = cycle["cycle_id"], stage(cycle)
    with transaction(con):
        if at == 6:
            _review_back_to_draft(con, cycle)
        _set_stage(con, cid, 4)
        log_event(con, cycle["team_id"], cid, "track", "edit_tracking", {"from_stage": at})
    return ActionResult(True, step=4)


def _edit_review(con, cycle):
    """Edit on step 7: the confirmed review stands until the new version is confirmed."""
    cid = cycle["cycle_id"]
    with transaction(con):
        _review_back_to_draft(con, cycle)
        _set_stage(con, cid, 5, reopened_from=6)
        log_event(con, cycle["team_id"], cid, "review", "edit_review", {})
    return ActionResult(True, step=4)


def _cancel_edit(con, cycle):
    with transaction(con):
        _set_stage(con, cycle["cycle_id"], cycle["reopened_from"])
        log_event(con, cycle["team_id"], cycle["cycle_id"], None, "cancel_edit", {"to_stage": cycle["reopened_from"]})
    return ActionResult(True, step=cycle["reopened_from"])


_RESTORABLE = {"kit": (2, 6), "meeting_draft": (3, 3), "review_draft": (5, 5)}  # stages where that draft is edited


def _restore_draft(con, cycle, body):
    """Undo: the version before the latest becomes the newest version again. Nothing is deleted (AGENTS rule 6)."""
    kind = body.get("kind")
    if kind not in _RESTORABLE or not _RESTORABLE[kind][0] <= stage(cycle) <= _RESTORABLE[kind][1]:
        return ActionResult(False, message=msg("NOT_NOW", reason="There is no earlier version to go back to here."), step=cycle["step"])
    rows = con.execute("SELECT json, source, review_round, based_on_json FROM drafts WHERE cycle_id=? AND kind=? ORDER BY version DESC LIMIT 2",
                       (cycle["cycle_id"], kind)).fetchall()
    if len(rows) < 2:
        return ActionResult(False, message=msg("NOT_NOW", reason="There is no earlier version to go back to here."), step=cycle["step"])
    new_draft(con, cycle["cycle_id"], kind, rows[1]["source"], rows[1]["json"], json.loads(rows[1]["based_on_json"] or "{}"),
              review_round=rows[1]["review_round"])
    log_event(con, cycle["team_id"], cycle["cycle_id"], kind, "restore_draft", {"kind": kind})
    return ActionResult(True, step=cycle["step"], message=msg("RESTORED_PREVIOUS"))


def _postpone_due(con, cycle, body):
    """Two more weeks for one late commitment: the row is retired and a copy with the new due date is added, keeping
    its record, progress and status (AGENTS rule 6: a record changes only as a new version). `due_date` (optional) is
    the Undo: it sets the due date back to the one the screen remembers (2026-11-23)."""
    from datetime import timedelta

    old = con.execute("SELECT * FROM commitments WHERE commitment_id=? AND cycle_id=? AND retired=0",
                      (body.get("commitment_id"), cycle["cycle_id"])).fetchone()
    if old is None:
        return ActionResult(False, message=msg("NOT_NOW", reason="This commitment has changed. Reload the page."), step=cycle["step"])
    start = max(clock.today(), date.fromisoformat(old["due_date"])) if old["due_date"] else clock.today()
    new_due = (start + timedelta(days=14)).isoformat()
    if body.get("due_date"):
        try:
            new_due = date.fromisoformat(str(body["due_date"])).isoformat()
        except ValueError:
            return ActionResult(False, message=msg("NOT_NOW", reason="That date is not valid."), step=cycle["step"])
    with transaction(con):
        con.execute("UPDATE commitments SET retired=1 WHERE commitment_id=?", (old["commitment_id"],))
        con.execute("INSERT INTO commitments (cycle_id,record_id,item_id,text,owner_member_id,owner_is_manager,due_date,"
                    "answers_quote,progress,status,name,done_when) SELECT cycle_id,record_id,item_id,text,owner_member_id,owner_is_manager,?,"
                    "answers_quote,progress,status,name,done_when FROM commitments WHERE commitment_id=?",
                    (new_due, old["commitment_id"]))
        schedule_reminders(con, cycle["cycle_id"])
    log_event(con, cycle["team_id"], cycle["cycle_id"], "track", "postpone_due", {"commitment_id": old["commitment_id"]})
    build_agent_db.build()
    return ActionResult(True, step=cycle["step"])


def _update_progress(con, cycle, body):
    status = body.get("progress")
    if status not in {"not_started", "in_progress", "done"}:
        return ActionResult(False, message="Choose a status.", step=cycle["step"])
    with transaction(con):
        con.execute("UPDATE commitments SET progress=? WHERE commitment_id=? AND cycle_id=? AND retired=0",
                    (status, body.get("commitment_id"), cycle["cycle_id"]))
        schedule_reminders(con, cycle["cycle_id"])
    build_agent_db.build()
    return ActionResult(True, step=cycle["step"])


def _reminder_settings(con, cycle, body):
    with transaction(con):
        day = body.get("summary_weekday", cycle["summary_weekday"] if "summary_weekday" in cycle.keys() else 0)
        if not isinstance(day, int) or not 0 <= day <= 6:
            return ActionResult(False, message=msg("NOT_NOW", reason="Pick a day of the week."), step=cycle["step"])
        con.execute("UPDATE cycles SET owner_reminders_on=?, monday_summary_on=?, summary_weekday=? WHERE cycle_id=?",
                    (int(bool(body.get("owner_reminders_on", True))), int(bool(body.get("monday_summary_on", True))), day, cycle["cycle_id"]))
        schedule_reminders(con, cycle["cycle_id"])
    return ActionResult(True, step=cycle["step"])


def _open_review(con, cycle):
    """Statuses always start from step 6. A review that opens again keeps its answers and summary; a summary written
    before the statuses changed is marked for review."""
    if stage(cycle) == 5:  # already open (a second click, or another tab)
        return ActionResult(True, step=4)
    cid, rnd = cycle["cycle_id"], cycle["review_round"]
    statuses = {str(r["commitment_id"]): r["progress"] for r in con.execute("SELECT commitment_id,progress FROM commitments WHERE cycle_id=? AND retired=0", (cid,))}
    row = _draft(con, cid, "review_draft", rnd)
    before = json.loads(row["json"]) if row else {}
    with transaction(con):
        draft_id = new_draft(con, cid, "review_draft", "manager_edit",
                             json.dumps({**before, "statuses": statuses, "held_date": before.get("held_date") or clock.today().isoformat()}), {}, rnd)
        if before.get("summary_text") and before.get("statuses") != statuses:
            con.execute("UPDATE drafts SET needs_review=1 WHERE draft_id=?", (draft_id,))
        _set_stage(con, cid, 5)
    # Internal step 4 is the review screen; step 5 means its record is confirmed.
    return ActionResult(True, step=4)


def _save_review_draft(con, cycle, body):
    new_draft(con, cycle["cycle_id"], "review_draft", "manager_edit", json.dumps(body), {}, cycle["review_round"])
    return ActionResult(True, step=5)


def _draft_review_summary(con, cycle, body):
    from core.dispatch import draft_review_summary
    return draft_review_summary(con, cycle, body)


def _confirm_review(con, cycle, body):
    from api.views import review_evidence

    body = team_check.with_answers(con, cycle, body)
    if team_check.is_open(con, cycle):  # confirming ends the survey with the mean just recorded (owner, 2026-12-09)
        team_check.close_check(con, cycle, {})
    today = clock.today().isoformat()
    # SPEC 3.2: a record shows the values it was confirmed with, even if the goal changes later
    evidence = review_evidence(con, cycle["team_id"])
    with transaction(con):
        _new_record(con, cycle["cycle_id"], "review", {**body, "agreed": checkin.agreed_ids(body),
                                                       "review_round": cycle["review_round"], "evidence": evidence}, today)
        for key, status in (body.get("statuses") or {}).items():
            con.execute("UPDATE commitments SET status=? WHERE commitment_id=? AND cycle_id=?", (status, int(key), cycle["cycle_id"]))
        _set_stage(con, cycle["cycle_id"], 6)
        schedule_reminders(con, cycle["cycle_id"])  # SPEC 4.15: also at Confirm review
    build_agent_db.build()
    return ActionResult(True, step=5)


def kpi_available(con: sqlite3.Connection, team_id: str, metric_id: object) -> bool:
    """SPEC v1.7 2.2: a metric can be the goal only when this team has a value for it on the baseline year."""
    return metric_id in config.KPIS and _baseline(con, team_id, str(metric_id))[1] is not None


def suggested_next(statuses: list[str]) -> dict | None:
    """Step 7 default (user request 2026-11-16), from the team-confirmed statuses only (AGENTS rule 19): all done ->
    a new focus; any not started -> change the plan; otherwise keep going. Only marks one choice; the manager picks."""
    if not statuses:
        return None
    choice = "new_focus" if all(x == "done" for x in statuses) else "adjust_plan" if "not_started" in statuses else "keep_going"
    return {"choice": choice, "message": msg(f"NEXT_SUGGESTED_{choice}")}


def kpi_changes(con: sqlite3.Connection, team_id: str) -> dict[str, dict]:
    """Each available KPI's change from the year before the baseline year to the baseline year, as kpi_change gives it
    plus `size` (the relative change). KPIs with no value, or no non-zero earlier value, are left out. Shown in the
    Step 1 goal list (user request 2026-12-06) and used by suggested_goal, so the two always agree."""
    from tools.stats import kpi_change

    year = latest_business_year(con, clock.today().isoformat())
    out: dict[str, dict] = {}
    for metric_id in config.KPIS:
        _, now = _baseline(con, team_id, metric_id)
        if now is None:
            continue
        row = con.execute("SELECT value FROM kpi_values WHERE team_id=? AND year=? AND metric_id=?",
                          (team_id, year - 1, metric_id)).fetchone()
        if not row or Decimal(row["value"]) == 0:
            continue
        size = abs(Decimal(now) - Decimal(row["value"])) / abs(Decimal(row["value"]))
        out[metric_id] = {**kpi_change(metric_id, Decimal(now), Decimal(row["value"])), "size": size}
    return out


def suggested_goal(con: sqlite3.Connection, team_id: str) -> dict | None:
    """Step 1 default (user request 2026-11-16): the available KPI that got relatively worse the most from the year
    before the baseline year to the baseline year; if none got worse, the first available one. Only a pre-selection:
    the manager still presses Set goal, and the goal never affects the ranking (AGENTS rule 16)."""
    changes = kpi_changes(con, team_id)
    worse = [(c["size"], m) for m, c in changes.items() if c["verdict"] == "worse"]
    if worse:
        metric_id = max(worse, key=lambda w: w[0])[1]  # first in config.KPIS order on a tie, as before
        return {"metric_id": metric_id, "reason": msg("GOAL_SUGGESTED", change=changes[metric_id]["change"])}
    first = next((m for m in config.KPIS if _baseline(con, team_id, m)[1] is not None), None)
    return {"metric_id": first, "reason": msg("GOAL_SUGGESTED_FIRST")} if first else None


# ---------------------------------------------------------------- action bodies
def _baseline(con: sqlite3.Connection, team_id: str, metric_id: str) -> tuple[int | None, str | None]:
    """(year, value) of the latest business year available on today(): the goal's starting value."""
    year = latest_business_year(con, clock.today().isoformat())
    row = con.execute("SELECT value FROM kpi_values WHERE team_id=? AND year=? AND metric_id=?",
                      (team_id, year, metric_id)).fetchone() if year else None
    return year, row["value"] if row else None


def _change_goal(con: sqlite3.Connection, cycle: sqlite3.Row, metric_id: str, same: object) -> ActionResult:
    """SPEC 5.2 Change goal, after SAME_DISCUSSION_QUESTION. Yes: new goal row in this cycle, `replaced_on` on the
    old one, cards / kit / review_draft marked needs_review; the step does not change. No: write a decision record
    if at step 5, close the cycle, start a new one with the new goal and a new ranking (as Set goal) -> step 1.
    Without an answer nothing is written and the question is returned."""
    if not isinstance(same, bool):
        return ActionResult(False, msg("SAME_DISCUSSION_QUESTION"), step=cycle["step"])
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    today = clock.today().isoformat()
    if same:
        year, value = _baseline(con, team_id, metric_id)
        with transaction(con):
            old = current_goal(con, cid)
            if old is None or old["metric_id"] == metric_id:  # re-check inside the lock (double click)
                return ActionResult(False, msg("MISSING_PREREQ", requirement=REQUIREMENTS["metric_differs"][0]),
                                    go_to_screen=1, step=cycle["step"])
            con.execute("UPDATE goals SET replaced_on=? WHERE goal_id=?", (today, old["goal_id"]))
            con.execute("INSERT INTO goals (cycle_id, metric_id, baseline_year, baseline_value, set_on) VALUES (?,?,?,?,?)",
                        (cid, metric_id, year, value, today))
            con.execute("UPDATE drafts SET needs_review=1 WHERE cycle_id=? AND kind IN ('cards','kit','review_draft')", (cid,))
            log_event(con, team_id, cid, "results", "change_goal", {"metric_id": metric_id, "same_discussion": True})
        from core.dispatch import write_cards
        notice = write_cards(con, cid, team_id)  # the cards speak of the goal: a new version now, after the commit
        return ActionResult(True, message=notice, step=cycle["step"])

    return _close_and_start(con, cycle, "change_goal", "goal changed", metric_id)


def _close_and_start(con: sqlite3.Connection, cycle: sqlite3.Row, choice: str, reason: str, metric_id: str,
                     into: sqlite3.Row | None = None) -> ActionResult:
    """SPEC 5.2 Change goal "No" and New focus: write `decision` if a review is confirmed in this round, the
    `cycle_close` record, close the cycle (its reminders go), start a new cycle at step 1 with `metric_id` (as Set goal),
    and make the open commitments carry-overs into it. Each carry-over waits for the manager's Carry-over choice on
    step 1 ("Still open from Cycle n"); until then nothing is brought."""
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    today = clock.today().isoformat()
    with transaction(con):
        if con.execute("SELECT status FROM cycles WHERE cycle_id=?", (cid,)).fetchone()["status"] != "active":
            return ActionResult(False, step=cycle["step"])  # a second click already closed it
        if cycle["step"] == 5:
            con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?,?,1,?,?)",
                        (cid, "decision", json.dumps({"choice": choice, "on": today}), today))
        con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?,?,1,?,?)",
                    (cid, "cycle_close", json.dumps({"reason": reason, "on": today}), today))
        carried = [(r[0], cid) for r in con.execute(
            "SELECT commitment_id FROM commitments WHERE cycle_id=? AND retired=0 AND status != 'done' "
            "ORDER BY commitment_id", (cid,))]
        later = later_updates.latest(con)
        # still waiting here (never decided, or brought but not confirmed): they keep waiting in the next cycle
        carried += [tuple(r) for r in con.execute(
            "SELECT k.commitment_id, k.from_cycle_id FROM carryovers k JOIN commitments c USING (commitment_id) "
            "WHERE k.to_cycle_id=? AND k.choice != 'close_with_reason' AND c.cycle_id != ? ORDER BY k.carryover_id", (cid, cid))
            if later.get(r[0], {}).get("status") != "done"]  # finished since: nothing left to carry (#107)
        con.execute("UPDATE cycles SET status='closed', close_reason=?, closed_on=? WHERE cycle_id=?", (reason, today, cid))
        schedule_reminders(con, cid)  # SPEC 4.15: a closed cycle keeps no reminder rows
        log_event(con, team_id, cid, None, choice, {"metric_id": metric_id, "reason": reason})
    build_agent_db.build()  # SPEC 3.2: a confirmed record regenerates agent.db
    if into is not None:  # SPEC 15.1: the open commitments go to another active cycle the manager chose
        with transaction(con):
            _carry_over(con, carried, into["cycle_id"], today)
            con.execute("UPDATE cycles SET selected=(cycle_id=?) WHERE team_id=?", (into["cycle_id"], team_id))
        return ActionResult(True, step=into["step"])
    with transaction(con):
        new = _new_cycle(con, team_id)
    result = _set_goal(con, new, metric_id)  # the new cycle starts at step 0, then Set goal
    with transaction(con):
        _carry_over(con, carried, new["cycle_id"], today)
    return result


def _carry_over(con: sqlite3.Connection, carried: list[tuple[int, int]], to_cycle: int, today: str) -> None:
    con.executemany("INSERT INTO carryovers (commitment_id, from_cycle_id, to_cycle_id, choice, decided_on) "
                    "VALUES (?,?,?,'decide_later',?)", [(c, source, to_cycle, today) for c, source in carried])


def _close_cycle(con: sqlite3.Connection, cycle: sqlite3.Row, reason: str, into: sqlite3.Row | None = None) -> ActionResult:
    """Close this cycle: as New focus, for a cycle that stops before its review is confirmed. What was confirmed stays in
    Decision history; the reason is the manager's (SPEC 15.1), with names replaced like every other stored text."""
    goal = current_goal(con, cycle["cycle_id"])
    text = replace_names(reason.strip(), all_names(con, cycle["team_id"]))
    return _close_and_start(con, cycle, "close_cycle", text, goal["metric_id"], into)


def _start_cycle(con: sqlite3.Connection, team_id: str) -> ActionResult:
    """SPEC 15.1 Start a new cycle: a new cycle at step 0, selected, while the team has fewer than MAX_ACTIVE_CYCLES."""
    with transaction(con):
        count = len(active_cycles(con, team_id))
        if count >= config.MAX_ACTIVE_CYCLES:
            return ActionResult(False, msg("CYCLE_LIMIT", n=str(count)), step=None)
        new = _new_cycle(con, team_id)
        log_event(con, team_id, new["cycle_id"], None, "start_cycle", {"active": count + 1})
    return ActionResult(True, step=0)


def _delete_cycle(con: sqlite3.Connection, cycle: sqlite3.Row) -> ActionResult:
    """Delete this cycle: it leaves every screen, chat and agent.db, and the team starts again at step 0. Records are
    never deleted (AGENTS rule 6), so the rows stay, marked `deleted_on`. Commitments it brought in go back to the cycle
    they came from and wait in the new one."""
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    today = clock.today().isoformat()
    with transaction(con):
        con.execute("UPDATE commitments SET retired=0, cycle_id=(SELECT from_cycle_id FROM carryovers k WHERE "
                    "k.commitment_id=commitments.commitment_id AND k.to_cycle_id=?) WHERE cycle_id=? AND commitment_id IN "
                    "(SELECT commitment_id FROM carryovers WHERE to_cycle_id=?)", (cid, cid, cid))
        later = later_updates.latest(con)
        carried = [tuple(r) for r in con.execute(
            "SELECT k.commitment_id, k.from_cycle_id FROM carryovers k JOIN commitments c USING (commitment_id) "
            "WHERE k.to_cycle_id=? AND c.status != 'done' ORDER BY k.carryover_id", (cid,))
            if later.get(r[0], {}).get("status") != "done"]
        con.execute("UPDATE cycles SET status='closed', close_reason='deleted', closed_on=?, deleted_on=? WHERE cycle_id=?",
                    (today, today, cid))
        schedule_reminders(con, cid)  # SPEC 4.15: a closed cycle keeps no reminder rows
        log_event(con, team_id, cid, None, "delete_cycle", {"stage": stage(cycle)})
    build_agent_db.build()
    nxt = active_cycle(con, team_id)  # another active cycle, or a new one at step 0
    with transaction(con):
        _carry_over(con, carried, nxt["cycle_id"], today)
        con.execute("UPDATE cycles SET selected=(cycle_id=?) WHERE team_id=?", (nxt["cycle_id"], team_id))
    return ActionResult(True, step=nxt["step"])


def _keep_going(con: sqlite3.Connection, cycle: sqlite3.Row) -> ActionResult:
    """SPEC 5.2 Keep going: write `decision`; next review = the review's held date + REVIEW_DEFAULT_DAYS;
    `review_round` += 1; reminders regenerated; step 7 -> 6 (internal 5 -> 4). The same commitments go on."""
    cid, today = cycle["cycle_id"], clock.today().isoformat()
    review = con.execute("SELECT json FROM records WHERE cycle_id=? AND kind='review' AND replaced_by IS NULL "
                         "ORDER BY record_id DESC LIMIT 1", (cid,)).fetchone()
    held = (json.loads(review["json"]).get("held_date") if review else None) or today
    with transaction(con):
        if con.execute("SELECT step FROM cycles WHERE cycle_id=?", (cid,)).fetchone()["step"] != 5:
            return ActionResult(False, step=4)  # a second click already moved on
        con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?,?,1,?,?)",
                    (cid, "decision", json.dumps({"choice": "keep_going", "on": today,
                                                  "review_round": cycle["review_round"]}), today))
        nxt = (date.fromisoformat(held) + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()
        con.execute("UPDATE cycles SET next_review_date=?, review_round=review_round+1 WHERE cycle_id=?", (nxt, cid))
        _set_stage(con, cid, 4)
        schedule_reminders(con, cid)
        log_event(con, cycle["team_id"], cid, "review", "keep_going", {"next_review_date": nxt})
    build_agent_db.build()
    return ActionResult(True, step=4)


def _adjust_plan(con: sqlite3.Connection, cycle: sqlite3.Row) -> ActionResult:
    """SPEC 15.3 Adjust the plan: write `decision`; `review_round` += 1; step 7 -> 2. The kit is open again, and the
    next Organize notes starts from the commitments that are not retired, so Confirm reconciles them (SPEC 15.3)."""
    cid, today = cycle["cycle_id"], clock.today().isoformat()
    with transaction(con):
        if stage(con.execute("SELECT * FROM cycles WHERE cycle_id=?", (cid,)).fetchone()) != 6:
            return ActionResult(False, step=2)  # a second click already moved on
        con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?,?,1,?,?)",
                    (cid, "decision", json.dumps({"choice": "adjust_plan", "on": today,
                                                  "review_round": cycle["review_round"]}), today))
        con.execute("UPDATE cycles SET review_round=review_round+1 WHERE cycle_id=?", (cid,))
        _set_stage(con, cid, 2)
        # step 5 opens on the plan as it stands, never on the last round's draft
        from core.dispatch import _focus_so_far, _plan_rows
        rows = _plan_rows(con, cid)
        draft = {"meeting_date": None, "notes": "", "first_review_date": None, "first_review_date_is_suggestion": False,
                 "first_review_date_source": "default", "focus_items": _focus_so_far(cycle, []), "commitments": rows,
                 "extraction": None, "model_error": None}
        new_draft(con, cid, "meeting_draft", "manager_edit",
                  json.dumps({**draft, "plan_check": _plan_payload(con, cycle, {"commitments": rows})}), {})
        schedule_reminders(con, cid)
        log_event(con, cycle["team_id"], cid, "review", "adjust_plan", {})
    build_agent_db.build()
    return ActionResult(True, step=2)


def _reschedule_review(con: sqlite3.Connection, cycle: sqlite3.Row, on: str) -> ActionResult:
    """SPEC 15.3 Reschedule review (steps 6 and 7): a date after today(); the reminders follow it."""
    with transaction(con):
        con.execute("UPDATE cycles SET next_review_date=? WHERE cycle_id=?", (on, cycle["cycle_id"]))
        schedule_reminders(con, cycle["cycle_id"])
        log_event(con, cycle["team_id"], cycle["cycle_id"], "track", "reschedule_review", {"date": on})
    build_agent_db.build()
    return ActionResult(True, step=cycle["step"])


def _new_focus(con: sqlite3.Connection, cycle: sqlite3.Row) -> ActionResult:
    """SPEC 5.2 New focus: close this cycle (reason "new focus") and start the next one at step 1 with the same goal
    metric (a new goal row, baseline as of today()) on the team's ranking of the current survey."""
    goal = current_goal(con, cycle["cycle_id"])
    return _close_and_start(con, cycle, "new_focus", "new focus", goal["metric_id"])


def _carryover_choice(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict) -> ActionResult:
    """SPEC 5.2 Carry-over choice (step 1, "Still open from Cycle n"): bring it into this cycle (kit "Last time" and the
    meeting draft), close it with a reason, or decide later. Only rows carried into this cycle can be changed."""
    with transaction(con):
        con.execute("UPDATE carryovers SET choice=?, reason=?, decided_on=? WHERE carryover_id=? AND to_cycle_id=?",
                    (body["choice"], (body.get("reason") or "").strip() or None, clock.today().isoformat(),
                     body.get("carryover_id"), cycle["cycle_id"]))
        # "Bring" feeds the kit's "Last time" and the meeting draft (SPEC 5.2), so both were built on an older choice
        con.execute("UPDATE drafts SET needs_review=1 WHERE cycle_id=? AND kind IN ('kit','meeting_draft')", (cycle["cycle_id"],))
        log_event(con, cycle["team_id"], cycle["cycle_id"], "results", "carryover_choice",
                  {"choice": body["choice"]})
    return ActionResult(True, step=cycle["step"])


def _set_goal(con: sqlite3.Connection, cycle: sqlite3.Row, metric_id: str) -> ActionResult:
    """Write goal (baseline = latest business year available on today()). If MIN_N passes on the current
    survey: write ranking, run card_rationales -> cards draft. Step 0 -> 1 (SPEC 5.2, 5.3.5)."""
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    today = clock.today().isoformat()
    year, baseline = _baseline(con, team_id, metric_id)
    survey_id = current_survey_id(con, today)
    ranked = bool(survey_id and check_min_n(con, team_id, survey_id))

    with transaction(con):
        # Re-check inside the lock so a double click cannot set two goals.
        if con.execute("SELECT step FROM cycles WHERE cycle_id=?", (cid,)).fetchone()["step"] != 0:
            return ActionResult(False, msg("NOT_NOW", reason=ACTIONS["set_goal"].not_now), step=1)
        con.execute("INSERT INTO goals (cycle_id, metric_id, baseline_year, baseline_value, set_on) VALUES (?,?,?,?,?)",
                    (cid, metric_id, year, baseline, today))
        if ranked:
            results = team_results(con, team_id, survey_id)
            ranking = rank_items(list(results.items.values()), survey_id)  # the goal never enters ranking
            # once per team and survey (SPEC 3.1): a later cycle on the same survey reuses the row
            con.execute("INSERT OR IGNORE INTO rankings (team_id, survey_id, json, created_on) VALUES (?,?,?,?)",
                        (team_id, survey_id, ranking.model_dump_json(), today))
            rk = con.execute("SELECT ranking_id FROM rankings WHERE team_id=? AND survey_id=?",
                             (team_id, survey_id)).fetchone()["ranking_id"]
            linked = [p.item_id for p in ([ranking.strength] if ranking.strength else []) + ranking.opportunities]
            con.execute("UPDATE cycles SET ranking_id=?, linked_items_json=? WHERE cycle_id=?",
                        (rk, json.dumps(linked), cid))
        con.execute("UPDATE cycles SET step=1 WHERE cycle_id=?", (cid,))
        log_event(con, team_id, cid, "results", "set_goal", {"metric_id": metric_id})

    if ranked:  # model call after the commit; until the draft exists, cards show CARD_FALLBACK
        from core.dispatch import write_cards

        return ActionResult(True, message=write_cards(con, cid, team_id), step=1)
    return ActionResult(True, step=1)
