"""Workflow state machine (SPEC 5). Only the actions in SPEC 5.2 change cycles.step.

`run_action` applies SPEC 5.3.8 for every action: (1) step after the allowed steps -> NOT_NOW;
(2) first unmet requirement -> MISSING_PREREQ; (3) step before the allowed steps -> the step map.
Nothing is written when an action is blocked. Actions whose body is not built yet raise
NotBuilt only after these checks pass.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

import config
from core import clock
from core.db import transaction
from core.messages import REQUIREMENTS, STEP_MAP, msg
from core.results import check_min_n, current_survey_id, team_results
from tools.ranking import rank_items


@dataclass(frozen=True)
class ActionSpec:
    first: int                 # allowed steps: first..last
    last: int
    not_now: str = ""          # NOT_NOW reason when pressed after the allowed steps (SPEC 6.3)


_MEETING_DONE = "The meeting is already recorded. To change the plan, confirm a review and then choose Adjust the plan."
_REVIEW_DONE = "This review is already confirmed. Choose what to do next on the Review screen."

# SPEC 5.2 allowed steps. Each action body sets its own step change when it is built.
ACTIONS: dict[str, ActionSpec] = {
    "set_goal": ActionSpec(0, 0, "The goal is already set. Use Change goal to change it."),
    "use_new_survey": ActionSpec(1, 1, "Results are already loaded for this cycle. To use a newer survey, choose New focus after a review."),
    "change_goal": ActionSpec(1, 5),
    "generate_kit": ActionSpec(1, 5),
    "save_kit_edits": ActionSpec(2, 5),
    "organize_notes": ActionSpec(1, 3, _MEETING_DONE),
    "save_meeting_draft": ActionSpec(3, 3, _MEETING_DONE),
    "confirm_meeting": ActionSpec(3, 3, _MEETING_DONE),
    "reschedule_review": ActionSpec(4, 4, _REVIEW_DONE),
    "save_review_draft": ActionSpec(4, 4, _REVIEW_DONE),
    "draft_review_summary": ActionSpec(4, 4, _REVIEW_DONE),
    "confirm_review": ActionSpec(4, 4, _REVIEW_DONE),
    "keep_going": ActionSpec(5, 5),
    "adjust_plan": ActionSpec(5, 5),
    "new_focus": ActionSpec(5, 5),
}


RATINGS = ("good", "fair", "poor")  # the team's self-report; never averaged or totalled (ui_reference P)


@dataclass
class ActionResult:
    ok: bool
    message: str | None = None
    go_to_screen: int | None = None
    step: int | None = None


class NotBuilt(Exception):
    """An action from SPEC 5.2 whose body is not built yet; its step checks have passed."""


# ---------------------------------------------------------------- cycle helpers
def active_cycle(con: sqlite3.Connection, team_id: str) -> sqlite3.Row:
    """The team's active cycle, created at step 0 the first time the team is opened (SPEC 3.1)."""
    row = con.execute("SELECT * FROM cycles WHERE team_id=? AND status='active'", (team_id,)).fetchone()
    if row:
        return row
    number = con.execute("SELECT COUNT(*) FROM cycles WHERE team_id=?", (team_id,)).fetchone()[0] + 1
    # OR IGNORE + the unique index: if two requests race, the second one reads the first one's cycle
    con.execute("INSERT OR IGNORE INTO cycles (team_id, cycle_number, step, status, started_on) VALUES (?,?,0,'active',?)",
                (team_id, number, clock.today().isoformat()))
    return con.execute("SELECT * FROM cycles WHERE team_id=? AND status='active'", (team_id,)).fetchone()


def current_goal(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle_id,)).fetchone()


def current_ranking(con: sqlite3.Connection, cycle_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM rankings WHERE cycle_id=? ORDER BY ranking_id DESC LIMIT 1",
                       (cycle_id,)).fetchone()


def latest_kpi_period(con: sqlite3.Connection, on: str) -> str | None:
    row = con.execute("SELECT period_id FROM kpi_periods WHERE measured_to <= ? ORDER BY measured_to DESC LIMIT 1",
                      (on,)).fetchone()
    return row["period_id"] if row else None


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
def first_unmet(con: sqlite3.Connection, action: str, cycle: sqlite3.Row, body: dict) -> str | None:
    cid = cycle["cycle_id"]
    goal = current_goal(con, cid)
    commitments = body.get("commitments") or []
    open_commitments = con.execute("SELECT commitment_id FROM commitments WHERE cycle_id=? AND retired=0",
                                   (cid,)).fetchall()
    checks: list[tuple[str, Callable[[], bool]]] = {
        "set_goal": [("metric_selected", lambda: body.get("metric_id") in config.KPIS)],
        "use_new_survey": [
            ("no_ranking_in_cycle", lambda: current_ranking(con, cid) is None),
            ("current_survey_min_n", lambda: (s := current_survey_id(con, clock.today().isoformat())) is not None
             and check_min_n(con, cycle["team_id"], s)),
        ],
        "change_goal": [
            ("metric_selected", lambda: body.get("metric_id") in config.KPIS),
            ("metric_differs", lambda: goal is None or body.get("metric_id") != goal["metric_id"]),
        ],
        "generate_kit": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            ("focus_items", lambda: 1 <= len(body.get("focus_items") or []) <= 3),
        ],
        "save_kit_edits": [("kit_exists", lambda: _draft(con, cid, "kit") is not None)],
        "organize_notes": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            ("notes_not_empty", lambda: bool((body.get("notes") or "").strip())),
        ],
        "save_meeting_draft": [("meeting_draft_exists", lambda: _draft(con, cid, "meeting_draft") is not None)],
        "confirm_meeting": [
            ("has_commitment", lambda: len(commitments) >= 1),
            ("owners_and_dates", lambda: all((c.get("owner_name") or "").strip() and c.get("due_date") for c in commitments)),
            ("first_review_date", lambda: bool(body.get("first_review_date"))),
        ],
        "reschedule_review": [("date_after_today", lambda: bool(body.get("date"))
                               and date.fromisoformat(body["date"]) > clock.today())],
        "confirm_review": [
            ("both_answers", lambda: bool((body.get("answer_did_we_do_it") or "").strip())
             and bool((body.get("answer_did_it_help") or "").strip())),
            # ui_reference P (SPEC addition to confirm): the team's Good / Fair / Poor rating for both questions
            ("both_ratings", lambda: all(body.get(k) in RATINGS for k in ("rating_did_we_do_it", "rating_did_it_help"))),
            ("all_statuses", lambda: all(str(r["commitment_id"]) in (body.get("statuses") or {}) for r in open_commitments)),
        ],
    }.get(action, [])
    for key, ok in checks:
        if not ok():
            return ranking_requirement(con, cycle) if key == "RANKING" else key
    return None


def gate(action: str, step: int, unmet: str | None) -> ActionResult | None:
    """SPEC 5.3.8 requirement order. A blocking result, or None when the action may run."""
    spec = ACTIONS[action]
    if step > spec.last and spec.not_now:
        return ActionResult(False, msg("NOT_NOW", reason=spec.not_now), step=step)
    if unmet:
        text, screen = REQUIREMENTS[unmet]
        return ActionResult(False, msg("MISSING_PREREQ", requirement=text), go_to_screen=screen, step=step)
    if step < spec.first:
        return ActionResult(False, msg("MISSING_PREREQ", requirement=STEP_MAP[step]), step=step)
    return None


def run_action(con: sqlite3.Connection, team_id: str, action: str, body: dict) -> ActionResult:
    cycle = active_cycle(con, team_id)
    if action in ("organize_notes", "save_meeting_draft", "confirm_meeting") and body.get("meeting_date") \
            and not body.get("first_review_date"):  # SPEC 6.5: default = meeting date + REVIEW_DEFAULT_DAYS
        body = {**body, "first_review_date": (date.fromisoformat(body["meeting_date"])
                                               + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()}
    blocked = gate(action, cycle["step"], first_unmet(con, action, cycle, body))
    if blocked:
        log_event(con, team_id, cycle["cycle_id"], None, f"{action}_blocked", {"message": blocked.message})
        return blocked
    if action == "set_goal":
        return _set_goal(con, cycle, body["metric_id"])
    raise NotBuilt(action)


# ---------------------------------------------------------------- action bodies
def _set_goal(con: sqlite3.Connection, cycle: sqlite3.Row, metric_id: str) -> ActionResult:
    """Write goal (baseline = latest period available on today()). If MIN_N passes on the current
    survey: write ranking, run card_rationales -> cards draft. Step 0 -> 1 (SPEC 5.2, 5.3.5)."""
    team_id, cid = cycle["team_id"], cycle["cycle_id"]
    today = clock.today().isoformat()
    period = latest_kpi_period(con, today)
    baseline = con.execute("SELECT value FROM kpi_values WHERE team_id=? AND period_id=? AND metric_id=?",
                           (team_id, period, metric_id)).fetchone() if period else None
    survey_id = current_survey_id(con, today)
    ranked = bool(survey_id and check_min_n(con, team_id, survey_id))

    with transaction(con):
        # Re-check inside the lock so a double click cannot set two goals.
        if con.execute("SELECT step FROM cycles WHERE cycle_id=?", (cid,)).fetchone()["step"] != 0:
            return ActionResult(False, msg("NOT_NOW", reason=ACTIONS["set_goal"].not_now), step=1)
        con.execute("INSERT INTO goals (cycle_id, metric_id, baseline_period_id, baseline_value, set_on) VALUES (?,?,?,?,?)",
                    (cid, metric_id, period, baseline["value"] if baseline else None, today))
        if ranked:
            results = team_results(con, team_id, survey_id)
            ranking = rank_items(list(results.items.values()), survey_id)  # the goal never enters ranking
            con.execute("INSERT INTO rankings (cycle_id, survey_id, json, created_on) VALUES (?,?,?,?)",
                        (cid, survey_id, ranking.model_dump_json(), today))
        con.execute("UPDATE cycles SET step=1 WHERE cycle_id=?", (cid,))
        log_event(con, team_id, cid, "results", "set_goal", {"metric_id": metric_id})

    if ranked:  # model call after the commit; until the draft exists, cards show CARD_FALLBACK
        from core.dispatch import write_cards

        write_cards(con, cid, team_id)
    return ActionResult(True, step=1)
