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
from pipeline import build_agent_db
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
            # SPEC v1.7 6.6 Step 2: the strength is always included; the manager ticks one or two opportunities
            ("opportunities_ticked", lambda: 1 <= len(body.get("opportunities") or []) <= 2),
            ("meeting_length", lambda: body.get("minutes") in config.KIT_MINUTES_OPTIONS),
        ],
        "save_kit_edits": [("kit_exists", lambda: _draft(con, cid, "kit") is not None)],
        "organize_notes": [
            ("RANKING", lambda: current_ranking(con, cid) is not None),
            ("notes_not_empty", lambda: bool((body.get("notes") or "").strip())),
        ],
        "save_meeting_draft": [("meeting_draft_exists", lambda: _draft(con, cid, "meeting_draft") is not None)],
        "confirm_meeting": [
            # SPEC v1.7 5.2: a missing owner or due date is only a plan-check warning, never a block
            ("has_commitment", lambda: len(commitments) >= 1),
            ("focus_items", lambda: 1 <= len(focus := body.get("focus_items") or []) <= config.MAX_FOCUS_ITEMS
             and len(set(focus)) == len(focus)),
            ("commitments_linked", lambda: all(c.get("item_id") in (body.get("focus_items") or []) for c in commitments)),
            ("no_ai_suggestion", lambda: not any(c.get("ai_suggestion") for c in commitments)),
            ("first_review_date", lambda: bool(body.get("first_review_date"))),
        ],
        "reschedule_review": [("date_after_today", lambda: bool(body.get("date"))
                               and date.fromisoformat(body["date"]) > clock.today())],
        "confirm_review": [
            ("both_answers", lambda: bool((body.get("answer_did_we_do_it") or "").strip())
             and bool((body.get("answer_did_it_help") or "").strip())),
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
    if action == "change_goal":
        return _change_goal(con, cycle, body["metric_id"], body.get("same_discussion"))
    raise NotBuilt(action)


def kpi_available(con: sqlite3.Connection, team_id: str, metric_id: object) -> bool:
    """SPEC v1.7 2.2: a metric can be the goal only when this team has a value for it on the baseline year."""
    return metric_id in config.KPIS and _baseline(con, team_id, str(metric_id))[1] is not None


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
        return ActionResult(True, step=cycle["step"])

    with transaction(con):
        if con.execute("SELECT status FROM cycles WHERE cycle_id=?", (cid,)).fetchone()["status"] != "active":
            return ActionResult(False, step=cycle["step"])  # a second click already closed it
        if cycle["step"] == 5:
            con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?,?,1,?,?)",
                        (cid, "decision", json.dumps({"choice": "change_goal", "on": today}), today))
        con.execute("UPDATE cycles SET status='closed', closed_on=? WHERE cycle_id=?", (today, cid))
        log_event(con, team_id, cid, "results", "change_goal", {"metric_id": metric_id, "same_discussion": False})
    if cycle["step"] == 5:  # SPEC 3.2: a confirmed record regenerates agent.db
        build_agent_db.build()
    # Open commitments of the closed cycle keep their status. The new cycle starts at step 0, then Set goal runs.
    return _set_goal(con, active_cycle(con, team_id), metric_id)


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

        write_cards(con, cid, team_id)
    return ActionResult(True, step=1)
