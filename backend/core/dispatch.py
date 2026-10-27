"""Code that runs agent modes: builds their inputs from the database, passes a ModeCall,
validates nothing itself (the runner guards), and writes drafts from what comes back.

Agents never see the database (AGENTS rule 3). MIN_N: no agent is called with results of a
team-survey below the threshold (SPEC 4.9).
"""

from __future__ import annotations

import sqlite3

import config
from agents import results_analysis
from core import clock
from core.agent_runner import mode_caller
from core.records import new_draft
from core.results import team_results
from core.state_machine import current_ranking
from guard.output import GuardContext
from rag.retriever import search
from tools.chat_tools import AgentData
from tools.model_tools import Session, ranking_view
from tools.ranking import RankingResult


def session(con: sqlite3.Connection, team_id: str, cycle_id: int) -> Session:
    rk = current_ranking(con, cycle_id)
    ranking = RankingResult.model_validate_json(rk["json"]) if rk else None
    results = team_results(con, team_id, rk["survey_id"]) if rk else None
    goal = con.execute("SELECT * FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle_id,)).fetchone()
    return Session(con=con, team_id=team_id, cycle_id=cycle_id, results=results, ranking=ranking, goal=goal,
                   goal_latest_available=_goal_latest(con, team_id, goal) is not None)


def _goal_latest(con, team_id, goal) -> sqlite3.Row | None:
    """GOAL.latest (SPEC 9.3): the latest business year available on today() after the goal's baseline."""
    if goal is None:
        return None
    return con.execute(
        "SELECT v.year, v.value FROM kpi_values v JOIN business_years b USING (year) "
        "WHERE v.team_id=? AND v.metric_id=? AND b.available_on <= ? AND v.year > ? ORDER BY v.year DESC LIMIT 1",
        (team_id, goal["metric_id"], clock.today().isoformat(), goal["baseline_year"])).fetchone()


def guard_context(s: Session, mode: str, inputs: list[str]) -> GuardContext:
    """Session team name, other team names, Q12 texts and the non-statistical inputs (SPEC 9.2)."""
    con = s.con
    own = con.execute("SELECT team_name FROM teams WHERE team_id=?", (s.team_id,)).fetchone()["team_name"]
    others = [r["team_name"] for r in con.execute("SELECT team_name FROM teams WHERE team_id != ?", (s.team_id,))]
    q12 = [r["text"] for r in con.execute("SELECT text FROM items")]
    ranks = [format(v.normalize(), "f") for row in (s.ranking.rows if s.ranking else [])
             for v in (row.r_mean, row.r_pct, row.combined)]
    return GuardContext(mode=mode, session_team_name=own, other_team_names=others, q12_texts=q12,
                        ranking=s.ranking, goal_latest_available=s.goal_latest_available,
                        non_stat_inputs=inputs + ranks + ["12"])


def _agent_history(team_id: str) -> list[dict]:
    """The team's Decision History rows from agent.db; none when agent.db has not been built yet."""
    try:
        return AgentData(config.AGENT_DB, team_id).rows("history") if config.AGENT_DB.exists() else []
    except sqlite3.Error:
        return []


def write_cards(con: sqlite3.Connection, cycle_id: int, team_id: str) -> None:
    """Results Analysis card_rationales -> a `cards` draft (model or fallback)."""
    s = session(con, team_id, cycle_id)
    if s.ranking is None or s.results is None or s.results.hidden:
        return
    view = ranking_view(s)
    goal_label = config.KPIS[s.goal["metric_id"]][0] if s.goal else None
    picks = results_analysis.picks_from_view(view)
    item_text = {r["item_id"]: r["text"] for r in con.execute("SELECT item_id, text FROM items")}
    # SPEC 7.2: Gallup passages per pick (none when backend/rag/sources/ is empty) and the picks' Decision History
    # from agent.db: names replaced, recorded scores and organization means left out (SPEC 3.3)
    chunks = results_analysis.card_chunks(picks, search, item_text, k=config.RAG_K_CARD)
    history = results_analysis.history_for_model(_agent_history(team_id), [p["item_id"] for p in picks])
    ctx = guard_context(s, "card_rationales", [goal_label or ""] + results_analysis.history_texts(history))
    ctx.allowed_chunks = {c["chunk_id"]: c["text"] for c in chunks}
    result = results_analysis.card_rationales(
        mode_caller(con, team_id), ranking_view=view, goal_label=goal_label, chunks=chunks, decision_history=history,
        ctx=ctx)
    cards = result.output or results_analysis.card_fallback(view)
    rk_id = con.execute("SELECT ranking_id FROM cycles WHERE cycle_id=?", (cycle_id,)).fetchone()[0]
    goal_id = s.goal["goal_id"] if s.goal else None
    new_draft(con, cycle_id, "cards", result.source, cards.model_dump_json(), {"ranking_id": rk_id, "goal_id": goal_id})
