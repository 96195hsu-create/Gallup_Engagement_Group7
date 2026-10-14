"""Model-callable tools (SPEC 8.2).

They never take team_id or cycle_id (tools/executor.py injects the session) and never return
raw statistics: numbers are placeholder strings; ranks, bands and directions are qualitative facts.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import config
from core.results import TeamResults
from tools.history import read_decision_history
from tools.ranking import RankingResult
from tools.stats import change, fmt_rank, is_decline, percentile_band, round2


@dataclass
class Session:
    """What code knows about the current request. Never shown to a model."""

    con: sqlite3.Connection
    team_id: str
    cycle_id: int
    results: TeamResults | None       # the results survey (SPEC 4.9); None or hidden below MIN_N
    ranking: RankingResult | None
    goal: sqlite3.Row | None
    goal_latest_available: bool = False


def _direction(delta) -> str | None:
    if delta is None:
        return None
    return "flat" if round2(delta) == 0 else "up" if delta > 0 else "down"


def get_q12_item(s: Session, item_id: str) -> dict:
    row = s.con.execute("SELECT item_text, level, manager_driven FROM q12_items WHERE item_id=?", (item_id,)).fetchone()
    return {"item_id": item_id, "text": row["item_text"],
            "level": config.LEVELS[row["level"]][0] if row["level"] else None,
            "manager_driven": bool(row["manager_driven"])}


def get_item_view(s: Session, item_id: str) -> dict:
    stat = s.results.items[item_id]
    delta = change(stat.mean, stat.prev_mean)
    rank = next((r for r in (s.ranking.rows if s.ranking else []) if r.item_id == item_id), None)
    has_prev = stat.prev_mean is not None
    return {
        **get_q12_item(s, item_id),
        "mean": f"{{{{{item_id}.mean}}}}",
        "prev_mean": f"{{{{{item_id}.prev_mean}}}}" if has_prev else None,
        "change": f"{{{{{item_id}.change}}}}" if has_prev else None,
        "percentile": f"{{{{{item_id}.percentile}}}}",
        "band": percentile_band(stat.percentile) if stat.percentile is not None else None,
        "direction": _direction(delta),
        "decline_flag": item_id != "Q00" and is_decline(delta),
        "r_mean": fmt_rank(rank.r_mean) if rank else None,
        "r_pct": fmt_rank(rank.r_pct) if rank else None,
        "combined": fmt_rank(rank.combined) if rank else None,
    }


def get_level_view(s: Session, level: str) -> dict:
    lv = next(l for l in s.results.levels if l.level == level)
    has_prev = lv.prev_mean is not None
    return {"level": lv.name, "items": lv.items, "mean": f"{{{{{level}.mean}}}}",
            "prev_mean": f"{{{{{level}.prev_mean}}}}" if has_prev else None,
            "change": f"{{{{{level}.change}}}}" if has_prev else None,
            "direction": _direction(lv.change), "lowest_percentile_item": lv.lowest_percentile_item}


def get_goal_view(s: Session) -> dict | None:
    if s.goal is None:
        return None
    label, better, _ = config.KPIS[s.goal["metric_id"]]
    return {"label": label, "better": better, "baseline": "{{GOAL.baseline}}",
            "latest": "{{GOAL.latest}}" if s.goal_latest_available else None,
            "latest_status": "available" if s.goal_latest_available else "next_quarterly_update"}


def get_commitments(s: Session, status: str | None = None) -> list[dict]:
    q = "SELECT commitment_id, text, owner_name, due_date, status FROM commitments WHERE cycle_id=? AND retired=0"
    rows = [dict(r) for r in s.con.execute(q, (s.cycle_id,))]
    return [r for r in rows if status is None or r["status"] == status]


def read_history(s: Session, item_id: str | None = None) -> list[dict]:
    return [e.model_dump() for e in read_decision_history(s.con, s.team_id, item_id)]


def search_gallup_docs(s: Session, query: str, item_id: str | None = None, level: str | None = None,
                       doc: str | None = None) -> list[dict]:
    from rag.retriever import search

    return search(query=query, item_id=item_id, level=level, doc=doc)


def ranking_view(s: Session) -> list[dict]:
    """RankingView (SPEC 8.2): each pick with decided_by and tied_with, plus its item view."""
    r = s.ranking
    picks = ([("strength", r.strength)] if r.strength else []) + [("opportunity", p) for p in r.opportunities]
    return [{"role": role, "decided_by": p.decided_by, "tied_with": p.tied_with, **get_item_view(s, p.item_id)}
            for role, p in picks]
