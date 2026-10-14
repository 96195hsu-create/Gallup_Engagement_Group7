"""Code that runs agent modes: builds their inputs from the database, passes a ModeCall,
validates nothing itself (the runner guards), and writes drafts from what comes back.

Agents never see the database (AGENTS rule 3). MIN_N: no agent is called with results of a
team-survey below the threshold (SPEC 4.9).
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal

import config
from agents import results_analysis
from core import clock
from core.agent_runner import mode_caller
from core.records import new_draft
from core.results import team_results
from guard.output import GuardContext
from tools.model_tools import Session, get_item_view, ranking_view
from tools.placeholders import placeholder_values
from tools.ranking import RankingResult
from tools.stats import fmt_kpi


def session(con: sqlite3.Connection, team_id: str, cycle_id: int) -> Session:
    rk = con.execute("SELECT * FROM rankings WHERE cycle_id=? ORDER BY ranking_id DESC LIMIT 1", (cycle_id,)).fetchone()
    ranking = RankingResult.model_validate_json(rk["json"]) if rk else None
    results = team_results(con, team_id, rk["survey_id"]) if rk else None
    goal = con.execute("SELECT * FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle_id,)).fetchone()
    return Session(con=con, team_id=team_id, cycle_id=cycle_id, results=results, ranking=ranking, goal=goal,
                   goal_latest_available=_goal_latest(con, team_id, goal) is not None)


def _goal_latest(con, team_id, goal) -> sqlite3.Row | None:
    """GOAL.latest (SPEC 9.3): the latest period available on today() after the goal's baseline."""
    if goal is None:
        return None
    return con.execute(
        "SELECT v.period_id, v.value FROM kpi_values v JOIN kpi_periods p USING (period_id) "
        "WHERE v.team_id=? AND v.metric_id=? AND p.measured_to <= ? AND p.measured_to > "
        "(SELECT measured_to FROM kpi_periods WHERE period_id=?) ORDER BY p.measured_to DESC LIMIT 1",
        (team_id, goal["metric_id"], clock.today().isoformat(), goal["baseline_period_id"])).fetchone()


def display_values(s: Session) -> dict[str, str]:
    """Live placeholder values for the results survey and the current goal (fill_placeholders)."""
    extra: dict[str, str] = {}
    if s.goal is not None and s.goal["baseline_value"] is not None:
        extra["GOAL.baseline"] = fmt_kpi(s.goal["metric_id"], Decimal(s.goal["baseline_value"]))
        latest = _goal_latest(s.con, s.team_id, s.goal)
        if latest:
            extra["GOAL.latest"] = fmt_kpi(s.goal["metric_id"], Decimal(latest["value"]))
    return placeholder_values(s.results, extra) if s.results else extra


def guard_context(s: Session, mode: str, inputs: list[str]) -> GuardContext:
    """Session team name, other team names, Q12 texts and the non-statistical inputs (SPEC 9.2)."""
    con = s.con
    own = con.execute("SELECT team_name FROM teams WHERE team_id=?", (s.team_id,)).fetchone()["team_name"]
    others = [r["team_name"] for r in con.execute("SELECT team_name FROM teams WHERE team_id != ?", (s.team_id,))]
    q12 = [r["item_text"] for r in con.execute("SELECT item_text FROM q12_items")]
    ranks = [format(v.normalize(), "f") for row in (s.ranking.rows if s.ranking else [])
             for v in (row.r_mean, row.r_pct, row.combined)]
    return GuardContext(mode=mode, session_team_name=own, other_team_names=others, q12_texts=q12,
                        ranking=s.ranking, goal_latest_available=s.goal_latest_available,
                        non_stat_inputs=inputs + ranks + ["12"])


def write_cards(con: sqlite3.Connection, cycle_id: int, team_id: str) -> None:
    """Results Analysis card_rationales -> a `cards` draft (model or fallback)."""
    s = session(con, team_id, cycle_id)
    if s.ranking is None or s.results is None or s.results.hidden:
        return
    view = ranking_view(s)
    goal_label = config.KPIS[s.goal["metric_id"]][0] if s.goal else None
    # TODO(P5): chunks = search(item text, item_id, k=3) per pick; Decision History entries for the picks
    result = results_analysis.card_rationales(
        mode_caller(con, team_id), ranking_view=view, goal_label=goal_label, chunks=[], decision_history=[],
        ctx=guard_context(s, "card_rationales", [goal_label or ""]))
    cards = result.output or results_analysis.card_fallback(view)
    rk_id = con.execute("SELECT MAX(ranking_id) FROM rankings WHERE cycle_id=?", (cycle_id,)).fetchone()[0]
    goal_id = s.goal["goal_id"] if s.goal else None
    new_draft(con, cycle_id, "cards", result.source, cards.model_dump_json(), {"ranking_id": rk_id, "goal_id": goal_id})


def explain_card(con: sqlite3.Connection, team_id: str, cycle_id: int, item_id: str, question: str,
                 history: list[str]) -> str | None:
    """Answer text with placeholders filled, or None (caller replies MODEL_UNAVAILABLE)."""
    s = session(con, team_id, cycle_id)
    if s.results is None or s.results.hidden:
        return None
    result = results_analysis.explain_card(
        mode_caller(con, team_id), question=question, item_view=get_item_view(s, item_id), chat_history=history,
        ctx=guard_context(s, "explain_card", [question, *history]))
    if result.output is None:
        return None
    from tools.placeholders import fill_placeholders

    return fill_placeholders(result.output.text, display_values(s))
